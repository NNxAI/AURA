import os
import pandas as pd
import joblib
import numpy as np
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report

class Command(BaseCommand):
    help = 'Entraînement OPTIMISÉ (Focus MM + Drift Detection + Split Intelligent)'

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
            self.stdout.write(self.style.ERROR('Aucune donnée. Lancez ingest_full_data d\'abord.'))
            return

        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        
        # ====================================================
        # 2. FEATURE ENGINEERING AVANCÉ (DRIFT)
        # ====================================================
        self.stdout.write('2. Calcul du "Drift" (Dérive)...')
        
		# Court terme (ex: 1 heure si 1 point = 10min)
        SHORT_WINDOW = 6 
		# Long terme (ex: 24 heures si 1 point = 10min)
        LONG_WINDOW = 144
        
        final_features = [] + base_cols

        for col in base_cols:
            # Conversion en numérique pour éviter les erreurs
            series = pd.to_numeric(df[col], errors='coerce')
            series = series.interpolate(method='linear').bfill()
            
            # Moyenne Court Terme
            df[f'{col}_short'] = series.rolling(window=SHORT_WINDOW).mean()
            # Moyenne Long Terme
            df[f'{col}_long'] = series.rolling(window=LONG_WINDOW).mean()
            
            # **LA MAGIE : Le Drift**
            # C'est la différence entre maintenant et la moyenne de la journée.
            # Si Drift > 0, ça chauffe/vibre plus que d'habitude.
            df[f'{col}_drift'] = df[f'{col}_short'] - df[f'{col}_long']
            
            final_features.append(f'{col}_drift')
            final_features.append(f'{col}_short')

        # Nettoyage des NaN résultant des rolling
        df = df.dropna()

        # ====================================================
        # 3. ÉTIQUETAGE (FOCUS SUR MM UNIQUEMENT)
        # ====================================================
        df['status'] = 'NORMAL' 
        # ON NE PREND QUE LES PANNES MÉCANIQUES (MM)
        # On ignore PROGRAMME, etc.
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
            df.loc[mask_danger, 'status'] = 'MM'
            count_mm += 1

        self.stdout.write(f"   -> {count_mm} pannes MM balisées.")

        # ====================================================
        # 4. SPLIT INTELLIGENT (Avec Fallback de Sécurité)
        # ====================================================
        last_failure = FailureEvent.objects.filter(failure_type__in=['MM', 'MECANIQUE']).order_by('start_time').last()
        
        split_method = "CLASSIC" # Par défaut

        if last_failure:
            cutoff_date = last_failure.start_time - pd.Timedelta(days=7)
            
            # Vérification : Est-ce qu'on a des données après cette date ?
            test_data_check = df[df['timestamp'] >= cutoff_date]
            
            if len(test_data_check) > 50: # Il faut au moins 50 points pour que ça vaille le coup
                split_method = "SMART"
                self.stdout.write(self.style.SUCCESS(f"🎯 Panne cible trouvée pour la démo : {last_failure.start_time}"))
                
                train_df = df[df['timestamp'] < cutoff_date]
                # Test set: 7 jours avant la panne jusqu'à la fin des données
                test_df = df[df['timestamp'] >= cutoff_date]
            else:
                self.stdout.write(self.style.WARNING("⚠️ Panne trouvée mais pas assez de données capteurs correspondantes."))

        if split_method == "CLASSIC":
            self.stdout.write(self.style.WARNING("⚠️ Utilisation du découpage standard (80% Passé / 20% Futur)."))
            split_index = int(len(df) * 0.80)
            train_df = df.iloc[:split_index]
            test_df = df.iloc[split_index:]
            cutoff_date = test_df['timestamp'].min()

        self.stdout.write(f"✂️  COUPURE : {cutoff_date}")
        self.stdout.write(f"   -> Train : {len(train_df)} | Test : {len(test_df)}")

        # Sauvegarde date coupure
        cutoff_path = os.path.join(settings.BASE_DIR, 'core/ml_models/cutoff_date.txt')
        if not os.path.exists(os.path.dirname(cutoff_path)):
            os.makedirs(os.path.dirname(cutoff_path))
        with open(cutoff_path, 'w') as f:
            f.write(str(cutoff_date))

        X_train = train_df[final_features]
        y_train = train_df['status']
        X_test = test_df[final_features]
        y_test = test_df['status']

        # ====================================================
        # 5. ENCODAGE ET SCALING (C'est ici que tu avais l'erreur)
        # ====================================================
        self.stdout.write('5. Encodage et Normalisation...')
        
        le = LabelEncoder()
        # On fit sur tout le dataset pour connaitre toutes les classes possibles
        le.fit(df['status']) 
        y_train_enc = le.transform(y_train)
        y_test_enc = le.transform(y_test)

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        # Si le test set n'est pas vide, on le scale aussi
        if not X_test.empty:
            X_test_scaled = scaler.transform(X_test)
        else:
            X_test_scaled = []

        # ====================================================
        # 6. ENTRAINEMENT
        # ====================================================
        self.stdout.write('6. Entraînement du modèle...')
        model = RandomForestClassifier(
            n_estimators=100, 
            random_state=42,
            class_weight='balanced',
            n_jobs=-1
        )
        model.fit(X_train_scaled, y_train_enc)

        # Rapport (Optionnel, dans un try/except pour ne pas bloquer)
        if len(X_test_scaled) > 0:
            try:
                predictions = model.predict(X_test_scaled)
                print(classification_report(y_test_enc, predictions, target_names=le.classes_, labels=range(len(le.classes_))))
            except Exception as e:
                self.stdout.write(f"Info: Pas de rapport détaillé ({e})")

        # Sauvegarde
        self.stdout.write(self.style.SUCCESS('>>> SAUVEGARDE...'))
        models_dir = os.path.join(settings.BASE_DIR, 'core/ml_models')
        joblib.dump(model, os.path.join(models_dir, 'model.pkl'))
        joblib.dump(scaler, os.path.join(models_dir, 'aura_scaler.pkl'))
        joblib.dump(le, os.path.join(models_dir, 'aura_label_encoder.pkl'))
        # IMPORTANT: On sauvegarde la nouvelle liste de features
        joblib.dump(final_features, os.path.join(models_dir, 'aura_features_list.pkl'))
        
        self.stdout.write(self.style.SUCCESS('✅ TERMINÉ.'))