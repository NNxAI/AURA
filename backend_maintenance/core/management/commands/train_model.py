import os
import pandas as pd
import joblib
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report

class Command(BaseCommand):
    help = 'Entraînement OPTIMISÉ (Focus MM + Drift Detection)'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('>>> Démarrage du pipeline IA AURA (Optimized)...'))

        base_cols = [
            'current_intensity', 'temperature_motor', 'vibration_motor',
            'temperature_opposite', 'vibration_opposite', 'opening_flaps'
        ]

        # ====================================================
        # 1. CHARGEMENT
        # ====================================================
        self.stdout.write('1. Chargement des données...')
        qs = SensorData.objects.all().values('timestamp', *base_cols)
        df = pd.DataFrame(list(qs))

        if df.empty:
            self.stdout.write(self.style.ERROR('Aucune donnée.'))
            return

        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        
        # ====================================================
        # 2. FEATURE ENGINEERING AVANCÉ (DRIFT)
        # ====================================================
        self.stdout.write('2. Calcul du "Drift" (Dérive)...')
        
        # Court terme (ex: 1 heure si 1 point = 10min)
        SHORT_WINDOW = 6 
        # Long terme (ex: 24 heures)
        LONG_WINDOW = 144
        
        final_features = [] + base_cols

        for col in ['vibration_motor', 'temperature_motor', 'current_intensity']:
            # Moyenne Court Terme
            df[f'{col}_short'] = df[col].rolling(window=SHORT_WINDOW).mean()
            
            # Moyenne Long Terme
            df[f'{col}_long'] = df[col].rolling(window=LONG_WINDOW).mean()
            
            # **LA MAGIE : Le Drift**
            # C'est la différence entre maintenant et la moyenne de la journée.
            # Si Drift > 0, ça chauffe/vibre plus que d'habitude.
            df[f'{col}_drift'] = df[f'{col}_short'] - df[f'{col}_long']
            
            final_features.append(f'{col}_drift')
            final_features.append(f'{col}_short')

        # Nettoyage des NaN générés par le rolling
        df = df.dropna()

        # ====================================================
        # 3. ÉTIQUETAGE (FOCUS SUR MM UNIQUEMENT)
        # ====================================================
        df['status'] = 'NORMAL' 
        
        # ON NE PREND QUE LES PANNES MÉCANIQUES (MM)
        # On ignore PROGRAMME, ELECTRIQUE, etc pour l'instant
        failures = FailureEvent.objects.filter(failure_type__in=['MM'])
        
        PREDICTION_WINDOW = pd.Timedelta(hours=24)

        count_mm = 0
        for failure in failures:
            start = failure.start_time
            end = failure.end_time if failure.end_time else pd.Timestamp.now(tz=start.tzinfo)
            
            # 24h avant -> Fin panne
            danger_start = start - PREDICTION_WINDOW
            danger_end = end
            
            mask_danger = (df['timestamp'] >= danger_start) & (df['timestamp'] <= danger_end)
            df.loc[mask_danger, 'status'] = 'MM' # On normalise le nom
            count_mm += 1

        self.stdout.write(f"   -> {count_mm} pannes MM balisées.")

        # ====================================================
        # 4. SPLIT VALIDATION
        # ====================================================
        # On reprend la logique du dernier test : trouver la dernière panne MM valide
        max_date = df['timestamp'].max()
        min_date = df['timestamp'].min()
        
        last_failure = FailureEvent.objects.filter(
            start_time__lte=max_date,
            start_time__gte=min_date,
            failure_type__in=['MM', 'MECANIQUE']
        ).order_by('-start_time').first()

        if not last_failure:
            self.stdout.write(self.style.ERROR("Pas de panne MM dans la plage des capteurs."))
            return

        cutoff_date = last_failure.start_time - pd.Timedelta(days=7)
        
        train_df = df[df['timestamp'] < cutoff_date]
        test_df = df[df['timestamp'] >= cutoff_date]

        self.stdout.write(f'   -> Train : {len(train_df)} | Test : {len(test_df)}')
        self.stdout.write(f'   -> Classes Test : {test_df["status"].value_counts().to_dict()}')

        X_train = train_df[final_features]
        y_train = train_df['status']
        X_test = test_df[final_features]
        y_test = test_df['status']

        le = LabelEncoder()
        le.fit(df['status']) # Devrait être juste ['MM', 'NORMAL']
        y_train_enc = le.transform(y_train)
        y_test_enc = le.transform(y_test)

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        # ====================================================
        # 5. ENTRAINEMENT & VALIDATION
        # ====================================================
        model = RandomForestClassifier(
            n_estimators=100, 
            random_state=42,
            class_weight='balanced',
            n_jobs=-1
        )
        model.fit(X_train_scaled, y_train_enc)

        predictions = model.predict(X_test_scaled)
        
        self.stdout.write(self.style.SUCCESS('>>> RÉSULTATS (Focus MM + Drift) :'))
        print(classification_report(y_test_enc, predictions, target_names=le.classes_))

        # Sauvegarde
        models_dir = os.path.join(settings.BASE_DIR, 'core/ml_models')
        joblib.dump(model, os.path.join(models_dir, 'model.pkl'))
        joblib.dump(scaler, os.path.join(models_dir, 'aura_scaler.pkl'))
        joblib.dump(le, os.path.join(models_dir, 'aura_label_encoder.pkl'))
        # IMPORTANT: On sauvegarde la nouvelle liste de features
        joblib.dump(final_features, os.path.join(models_dir, 'aura_features_list.pkl'))