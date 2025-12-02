import os
import pandas as pd
import joblib
import numpy as np
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent
from core.models import SensorData, FailureEvent, NewFailureEvent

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
        
        NewFailureEvents = NewFailureEvent.objects.filter(failure_type__in=['MM'])

        all_failures = list(failures) + list(NewFailureEvents)
        self.stdout.write(f"   -> {len(failures)} pannes historiques (Excel).")
        self.stdout.write(f"   -> {len(NewFailureEvents)} nouvelles pannes signalées (Retraining).")

        PREDICTION_WINDOW = pd.Timedelta(hours=24)

        count_mm = 0
        for failure in all_failures:
            start = failure.start_time
            end = failure.end_time if failure.end_time else pd.Timestamp.now(tz=start.tzinfo)
            # 24h avant -> Fin panne
            danger_start = start - PREDICTION_WINDOW
            danger_end = end
            mask_danger = (df['timestamp'] >= danger_start) & (df['timestamp'] <= danger_end)
            df.loc[mask_danger, 'status'] = 'MM'
            count_mm += 1

        self.stdout.write(f"   -> {count_mm} pannes MM balisées.")

        # Get sensor data time range for reference
        sensor_min_time = df['timestamp'].min()
        sensor_max_time = df['timestamp'].max()
        self.stdout.write(f"   -> Données capteurs: {sensor_min_time} → {sensor_max_time}")

        # ====================================================
        # 4. SPLIT INTELLIGENT (Trouve une panne AVEC données capteurs)
        # ====================================================
        # Get all MM failures ordered by time (most recent first)
        all_failures = FailureEvent.objects.filter(
            failure_type__in=['MM', 'MECANIQUE']
        ).order_by('-start_time')
        
        split_method = "CLASSIC"
        target_failure = None

        # Find the LAST failure that has corresponding sensor data
        for failure in all_failures:
            # Check if this failure's time range overlaps with sensor data
            failure_start = failure.start_time
            cutoff_candidate = failure_start - pd.Timedelta(days=2)
            
            # We need sensor data AFTER the cutoff (to have a test set)
            # AND sensor data that covers the 24h before failure (to have MM labels)
            danger_zone_start = failure_start - pd.Timedelta(hours=24)
            
            has_test_data = df[df['timestamp'] >= cutoff_candidate].shape[0] > 50
            has_mm_data = df[(df['timestamp'] >= danger_zone_start) & (df['timestamp'] <= failure_start)].shape[0] > 0
            
            if has_test_data and has_mm_data:
                target_failure = failure
                self.stdout.write(self.style.SUCCESS(f"🎯 Panne cible trouvée : {failure_start}"))
                break
            else:
                self.stdout.write(f"   ⏭️  Panne {failure_start} ignorée (pas de données capteurs correspondantes)")

        if target_failure:
            cutoff_date = target_failure.start_time - pd.Timedelta(days=2)
            
            train_df = df[df['timestamp'] < cutoff_date]
            test_df = df[df['timestamp'] >= cutoff_date]
            
            mm_in_test = len(test_df[test_df['status'] == 'MM'])
            mm_in_train = len(train_df[train_df['status'] == 'MM'])
            
            if mm_in_test > 0:
                split_method = "SMART"
                self.stdout.write(f"   -> MM in train: {mm_in_train} | MM in test: {mm_in_test}")
            else:
                self.stdout.write(self.style.WARNING(f"⚠️ Pas de MM dans le test set malgré la panne."))

        if split_method == "CLASSIC":
            self.stdout.write(self.style.WARNING("⚠️ Aucune panne avec données capteurs. Utilisation du découpage 80/20."))
            split_index = int(len(df) * 0.80)
            train_df = df.iloc[:split_index]
            test_df = df.iloc[split_index:]
            cutoff_date = test_df['timestamp'].min()
            
            mm_train = len(train_df[train_df['status'] == 'MM'])
            mm_test = len(test_df[test_df['status'] == 'MM'])
            self.stdout.write(f"   -> MM in train: {mm_train} | MM in test: {mm_test}")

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
                print(classification_report(
                    y_test_enc, 
                    predictions, 
                    target_names=le.classes_, 
                    labels=range(len(le.classes_)),
                    zero_division=0  # Suppress warnings for missing classes
                ))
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