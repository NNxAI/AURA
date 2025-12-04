import os
import pandas as pd
import joblib
import numpy as np
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent, NewFailureEvent
from core.utils.data_cleaning import SensorDataCleaner, StratifiedTemporalSplitter

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report

class Command(BaseCommand):
    help = 'Entraînement OPTIMISÉ (Focus MM + Drift Detection + Split Intelligent)'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('>>> Démarrage du pipeline IA AURA (Stratified Temporal Split)...'))

        # ✅ TOUS LES CAPTEURS DISPONIBLES (à partir d'avril 2019, ligne ~50k)
        base_cols = [
            'current_intensity',      # ✅ Disponible dès mars 2019
            'temperature_motor',      # ✅ Disponible dès mars 2019
            'temperature_opposite',   # ✅ Disponible à partir d'avril 2019
            'vibration_motor',        # ✅ Disponible à partir d'avril 2019
            'vibration_opposite',     # ✅ Disponible à partir d'avril 2019
            'opening_flaps',          # ✅ Disponible à partir d'avril 2019
        ]
        
        self.stdout.write(self.style.SUCCESS(f'✅ Mode données complètes : {len(base_cols)}/6 capteurs disponibles'))

        # ====================================================
        # 1. CHARGEMENT & NETTOYAGE
        # ====================================================
        self.stdout.write('\n📦 1. Chargement et nettoyage des données...')
        qs = SensorData.objects.all().values('timestamp', *base_cols)
        df = pd.DataFrame(list(qs))

        if df.empty:
            self.stdout.write(self.style.ERROR('Aucune donnée. Lancez ingest_full_data d\'abord.'))
            return

        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        
        # 🔥 NOUVEAU: Nettoyage strict
        cleaner = SensorDataCleaner(verbose=True)
        df = cleaner.clean_sensor_data(df)
        
        if df.empty:
            self.stdout.write(self.style.ERROR('Aucune donnée après nettoyage.'))
            return
        
        # ====================================================
        # 2. FEATURE ENGINEERING AVANCÉ (DRIFT)
        # ====================================================
        self.stdout.write('⚙️  2. Calcul du "Drift" (Dérive)...')
        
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
        self.stdout.write('🏷️  3. Étiquetage des pannes...')
        df['status'] = 'NORMAL' 
        # ON NE PREND QUE LES PANNES MÉCANIQUES (MM)
        # On ignore PROGRAMME, etc. (déjà filtré lors de l'ingestion)
        failures = FailureEvent.objects.filter(failure_type__in=['MM'])
        
        NewFailureEvents = NewFailureEvent.objects.filter(failure_type__in=['MM'])

        all_failures = list(failures) + list(NewFailureEvents)
        self.stdout.write(f"   → {len(failures)} pannes historiques (Excel)")
        self.stdout.write(f"   → {len(NewFailureEvents)} nouvelles pannes signalées (Retraining)")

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

        self.stdout.write(f"   → {count_mm} pannes MM balisées")

        # Get sensor data time range for reference
        sensor_min_time = df['timestamp'].min()
        sensor_max_time = df['timestamp'].max()
        self.stdout.write(f"   → Données capteurs: {sensor_min_time} → {sensor_max_time}\n")

        # ====================================================
        # 4. SPLIT STRATIFIÉ TEMPOREL
        # ====================================================
        self.stdout.write('✂️  4. Split Stratifié Temporel (Stratified Temporal Split)...')
        
        splitter = StratifiedTemporalSplitter(
            train_ratio=0.75,
            early_portion=0.05,   # 5% du début
            middle_portion=0.10,  # 10% du milieu
            random_state=42,
            verbose=True
        )
        
        train_df, test_df = splitter.split(df)
        
        # Sauvegarde de la date de coupure (timestamp min du test set)
        cutoff_date = test_df['timestamp'].min()
        cutoff_path = os.path.join(settings.BASE_DIR, 'core/ml_models/cutoff_date.txt')
        if not os.path.exists(os.path.dirname(cutoff_path)):
            os.makedirs(os.path.dirname(cutoff_path))
        with open(cutoff_path, 'w') as f:
            f.write(str(cutoff_date))
        
        self.stdout.write(f"📅 Date de coupure: {cutoff_date}")
        
        # Statistiques sur les classes
        mm_train = len(train_df[train_df['status'] == 'MM'])
        mm_test = len(test_df[test_df['status'] == 'MM'])
        self.stdout.write(f"   → MM in train: {mm_train} | MM in test: {mm_test}\n")

        X_train = train_df[final_features]
        y_train = train_df['status']
        X_test = test_df[final_features]
        y_test = test_df['status']

        # ====================================================
        # 5. ENCODAGE ET SCALING
        # ====================================================
        self.stdout.write('🔧 5. Encodage et Normalisation...')
        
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
        self.stdout.write('🤖 6. Entraînement du modèle Random Forest...')
        model = RandomForestClassifier(
            n_estimators=100, 
            random_state=42,
            class_weight='balanced',
            n_jobs=-1
        )
        model.fit(X_train_scaled, y_train_enc)

        # Rapport
        if len(X_test_scaled) > 0:
            try:
                predictions = model.predict(X_test_scaled)
                self.stdout.write('\n📊 Classification Report:')
                print(classification_report(
                    y_test_enc, 
                    predictions, 
                    target_names=le.classes_, 
                    labels=range(len(le.classes_)),
                    zero_division=0
                ))
            except Exception as e:
                self.stdout.write(f"Info: Pas de rapport détaillé ({e})")

        # Sauvegarde
        self.stdout.write(self.style.SUCCESS('\n💾 Sauvegarde des modèles...'))
        models_dir = os.path.join(settings.BASE_DIR, 'core/ml_models')
        joblib.dump(model, os.path.join(models_dir, 'model.pkl'))
        joblib.dump(scaler, os.path.join(models_dir, 'aura_scaler.pkl'))
        joblib.dump(le, os.path.join(models_dir, 'aura_label_encoder.pkl'))
        # IMPORTANT: On sauvegarde la nouvelle liste de features
        joblib.dump(final_features, os.path.join(models_dir, 'aura_features_list.pkl'))
        
        self.stdout.write(self.style.SUCCESS('\n✅ TERMINÉ - Pipeline avec Stratified Temporal Split'))
        self.stdout.write(f'   📁 Modèles sauvegardés dans: {models_dir}')
        self.stdout.write(f'   📈 Features: {len(final_features)} (avec drift)')
        self.stdout.write(f'   🎯 Méthode: Stratified Temporal Split (5% début + 10% milieu + aléatoire)')
        self.stdout.write(f'   🔢 Train: {len(train_df):,} | Test: {len(test_df):,}\n')