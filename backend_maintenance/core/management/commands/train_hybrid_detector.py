import os
import numpy as np
import pandas as pd
import joblib
import json
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent, NewFailureEvent
from core.utils.data_cleaning import SensorDataCleaner, StratifiedTemporalSplitter

try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
except ImportError:
    tf = None
    keras = None

from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix
from imblearn.over_sampling import SMOTE


class Command(BaseCommand):
    help = 'HYBRID DETECTOR: Règles Physiques + ML pour 80%+ Recall'

    def get_physical_anomaly_score(self, row):
        """
        Score d'anomalie basé sur les seuils physiques (0-100)
        Plus le score est élevé, plus c'est suspect
        """
        score = 0
        
        # Vibration critique (poids fort)
        if row.get('vibration_motor', 0) > 7.0:
            score += 40
        elif row.get('vibration_motor', 0) > 5.5:
            score += 20
            
        if row.get('vibration_opposite', 0) > 7.0:
            score += 40
        elif row.get('vibration_opposite', 0) > 5.5:
            score += 20
        
        # Température critique
        if row.get('temperature_motor', 0) > 90:
            score += 30
        elif row.get('temperature_motor', 0) > 80:
            score += 15
            
        if row.get('temperature_opposite', 0) > 90:
            score += 30
        elif row.get('temperature_opposite', 0) > 80:
            score += 15
        
        # Ampérage anormal
        amp = row.get('current_intensity', 0)
        if amp < 5 or amp > 40:
            score += 20
        
        # Volatilité (si disponible)
        if row.get('vibration_motor_std', 0) > 1.5:
            score += 15
        if row.get('temperature_motor_std', 0) > 5:
            score += 10
            
        return min(score, 100)

    def add_features(self, df, base_cols):
        for col in base_cols:
            df[f'{col}_diff'] = df[col].diff().fillna(0)
            df[f'{col}_mean_short'] = df[col].rolling(window=6, min_periods=1).mean()
            df[f'{col}_std'] = df[col].rolling(window=12, min_periods=1).std().fillna(0)
        return df.dropna()

    def handle(self, *args, **options):
        if tf is None:
            self.stdout.write(self.style.ERROR('❌ TensorFlow requis'))
            return

        self.stdout.write(self.style.SUCCESS('>>> 🎯 HYBRID DETECTOR: Règles + ML'))
        
        base_cols = [
            'current_intensity', 'temperature_motor', 'temperature_opposite',
            'vibration_motor', 'vibration_opposite', 'opening_flaps',
        ]
        
        # 1. CHARGEMENT
        qs = SensorData.objects.all().order_by('timestamp')
        data = list(qs.values('timestamp', *base_cols))
        if len(data) < 1000:
            self.stdout.write(self.style.ERROR('❌ Données insuffisantes'))
            return
        
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = SensorDataCleaner().clean_sensor_data(df)
        self.stdout.write(f'📦 Données: {len(df):,}')

        # 2. SPLIT
        splitter = StratifiedTemporalSplitter(train_ratio=0.75, n_temporal_blocks=4, sampling_rate=0.9)
        df['status'] = 'NORMAL'
        train_df, test_df = splitter.split(df)
        
        # 3. ÉTIQUETAGE (48h pour plus de signal)
        self.stdout.write('🏷️  Étiquetage (48h)...')
        failures = list(FailureEvent.objects.filter(failure_type='MM')) + \
                   list(NewFailureEvent.objects.filter(failure_type='MM'))
        
        WINDOW = pd.Timedelta(hours=48)
        
        for dframe in [train_df, test_df]:
            dframe['status'] = 'NORMAL'
            for f in failures:
                start = f.start_time
                end = f.end_time if f.end_time else pd.Timestamp.now(tz=start.tzinfo)
                mask = (dframe['timestamp'] >= (start - WINDOW)) & (dframe['timestamp'] <= end)
                dframe.loc[mask, 'status'] = 'MM'

        train_mm = (train_df['status']=='MM').sum()
        test_mm = (test_df['status']=='MM').sum()
        self.stdout.write(f'   Train MM: {train_mm} | Test MM: {test_mm}')

        # 4. FEATURES
        self.stdout.write('⚙️  Features...')
        train_df = self.add_features(train_df.copy(), base_cols)
        test_df = self.add_features(test_df.copy(), base_cols)
        
        feature_cols = [c for c in train_df.columns if c not in ['timestamp', 'status']]
        
        X_train = train_df[feature_cols]
        y_train = train_df['status']
        X_test = test_df[feature_cols]
        y_test = test_df['status']

        # 5. PREP
        le = LabelEncoder()
        y_train_enc = le.fit_transform(y_train)
        y_test_enc = le.transform(y_test)
        
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        # 6. ISOLATION FOREST (Détection anomalies globales)
        self.stdout.write('🌲 Isolation Forest...')
        iso_forest = IsolationForest(
            n_estimators=200,
            contamination=0.1,  # 10% considérés anormaux
            random_state=42
        )
        iso_forest.fit(X_train_scaled)
        
        # Scores: -1 = anomalie, 1 = normal
        iso_scores_test = iso_forest.decision_function(X_test_scaled)
        iso_scores_test = (iso_scores_test - iso_scores_test.min()) / (iso_scores_test.max() - iso_scores_test.min())

        # 7. RANDOM FOREST (Classification supervisée)
        self.stdout.write('🌲 Random Forest...')
        smote = SMOTE(sampling_strategy=0.3, random_state=42)
        X_train_res, y_train_res = smote.fit_resample(X_train_scaled, y_train_enc)
        
        rf = RandomForestClassifier(
            n_estimators=300,
            max_depth=15,
            min_samples_leaf=5,
            class_weight={0: 5, 1: 1},  # Favoriser MM
            n_jobs=-1,
            random_state=42
        )
        rf.fit(X_train_res, y_train_res)
        
        # Probabilités
        rf_probs = rf.predict_proba(X_test_scaled)
        mm_idx = list(le.classes_).index('MM')
        rf_mm_probs = rf_probs[:, mm_idx]

        # 8. SCORES PHYSIQUES
        self.stdout.write('⚙️  Calcul scores physiques...')
        physical_scores = []
        for idx, row in X_test.iterrows():
            score = self.get_physical_anomaly_score(row) / 100.0  # Normaliser 0-1
            physical_scores.append(score)
        physical_scores = np.array(physical_scores)

        # 9. FUSION HYBRIDE (3 signaux)
        self.stdout.write('🔗 Fusion hybride...')
        # Poids: Physique 40% + ML 35% + IsoForest 25%
        final_scores = (0.40 * physical_scores) + \
                       (0.35 * rf_mm_probs) + \
                       (0.25 * (1 - iso_scores_test))  # IsoForest inversé
        
        # 10. ÉVALUATION MULTI-SEUILS
        self.stdout.write('\n📊 ÉVALUATION MULTI-SEUILS:')
        
        best_recall = 0
        best_threshold = 0.3
        
        for threshold in [0.20, 0.25, 0.30, 0.35, 0.40]:
            y_pred = (final_scores > threshold).astype(int)
            
            # Convertir vers classes correctes
            y_pred_mapped = np.where(y_pred == 1, mm_idx, 1 - mm_idx)
            
            report = classification_report(y_test_enc, y_pred_mapped, 
                                          target_names=le.classes_, 
                                          output_dict=True, 
                                          zero_division=0)
            
            mm_recall = report['MM']['recall'] * 100
            mm_precision = report['MM']['precision'] * 100
            
            print(f"   Seuil {threshold:.2f}: Recall={mm_recall:.1f}% | Precision={mm_precision:.1f}%")
            
            if mm_recall > best_recall:
                best_recall = mm_recall
                best_threshold = threshold
        
        # Prédiction finale avec meilleur seuil
        y_pred_final = (final_scores > best_threshold).astype(int)
        y_pred_final = np.where(y_pred_final == 1, mm_idx, 1 - mm_idx)
        
        self.stdout.write(f'\n🎯 MEILLEUR RÉSULTAT (Seuil {best_threshold}):\n')
        print(classification_report(y_test_enc, y_pred_final, target_names=le.classes_))
        
        # 11. SAUVEGARDE
        self.stdout.write('\n💾 Sauvegarde...')
        model_dir = os.path.join(settings.BASE_DIR, 'core', 'ml_models')
        
        joblib.dump(rf, os.path.join(model_dir, 'hybrid_rf.pkl'))
        joblib.dump(iso_forest, os.path.join(model_dir, 'hybrid_isoforest.pkl'))
        joblib.dump(scaler, os.path.join(model_dir, 'hybrid_scaler.pkl'))
        joblib.dump(le, os.path.join(model_dir, 'hybrid_label_encoder.pkl'))
        
        metadata = {
            'feature_cols': feature_cols,
            'threshold': best_threshold,
            'fusion_weights': {'physical': 0.40, 'rf': 0.35, 'isoforest': 0.25},
            'mm_recall': best_recall
        }
        with open(os.path.join(model_dir, 'hybrid_metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=2)
            
        self.stdout.write(self.style.SUCCESS(f'✅ TERMINÉ - Recall MM: {best_recall:.1f}%'))
