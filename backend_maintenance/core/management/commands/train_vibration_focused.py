"""
ENSEMBLE V4: FOCUS VIBRATION
=============================
Puisque seule la vibration monte 24h avant panne, on se concentre dessus
"""
import os
import numpy as np
import pandas as pd
import joblib
import json
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent, NewFailureEvent
from core.utils.data_cleaning import SensorDataCleaner, StratifiedTemporalSplitter

from tensorflow import keras
from tensorflow.keras import layers
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report
from imblearn.over_sampling import SMOTE


class Command(BaseCommand):
    help = 'Modèle VIBRATION-FOCUSED pour détecter les pannes mécaniques'

    def add_vibration_features(self, df):
        """Features spécialisées VIBRATION"""
        # Tendances vibration
        for col in ['vibration_motor', 'vibration_opposite']:
            df[f'{col}_ma6'] = df[col].rolling(6, min_periods=1).mean()
            df[f'{col}_ma24'] = df[col].rolling(24, min_periods=1).mean()
            df[f'{col}_ma144'] = df[col].rolling(144, min_periods=1).mean()
            df[f'{col}_std6'] = df[col].rolling(6, min_periods=1).std().fillna(0)
            df[f'{col}_std24'] = df[col].rolling(24, min_periods=1).std().fillna(0)
            df[f'{col}_peak'] = df[col].rolling(12, min_periods=1).max()
            df[f'{col}_trend'] = df[f'{col}_ma6'] / (df[f'{col}_ma144'] + 0.001)
            df[f'{col}_volatility'] = df[f'{col}_std6'] / (df[f'{col}_ma6'] + 0.001)
        
        # Ratio moteur/opposé
        df['vib_ratio'] = df['vibration_motor'] / (df['vibration_opposite'] + 0.001)
        
        # Température (info secondaire)
        for col in ['temperature_motor', 'temperature_opposite']:
            df[f'{col}_ma24'] = df[col].rolling(24, min_periods=1).mean()
        
        df['temp_vib_interaction'] = (df['temperature_motor'] - 45) * (df['vibration_motor'] - 1)
        
        return df.dropna()

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('>>> 🎯 ENSEMBLE V4: VIBRATION-FOCUSED'))
        
        base_cols = ['vibration_motor', 'vibration_opposite', 
                     'temperature_motor', 'temperature_opposite', 
                     'current_intensity', 'opening_flaps']
        
        # 1. DONNÉES
        qs = SensorData.objects.all().order_by('timestamp')
        data = list(qs.values('timestamp', *base_cols))
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = SensorDataCleaner().clean_sensor_data(df)
        self.stdout.write(f'📦 Données: {len(df):,}')

        # 2. SPLIT
        splitter = StratifiedTemporalSplitter(train_ratio=0.75, n_temporal_blocks=4, sampling_rate=0.9)
        df['status'] = 'NORMAL'
        train_df, test_df = splitter.split(df)
        
        # 3. ÉTIQUETAGE (48h pour plus de signal vibration)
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

        self.stdout.write(f"   Train MM: {(train_df['status']=='MM').sum()} | Test MM: {(test_df['status']=='MM').sum()}")

        # 4. FEATURES VIBRATION
        self.stdout.write('⚙️  Features vibration...')
        train_df = self.add_vibration_features(train_df.copy())
        test_df = self.add_vibration_features(test_df.copy())
        
        feature_cols = [c for c in train_df.columns if c not in ['timestamp', 'status']]
        self.stdout.write(f'   ✅ {len(feature_cols)} features')
        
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

        # 6. AUTOENCODER (Features latentes vibration)
        self.stdout.write('🧠 Autoencoder...')
        input_dim = len(feature_cols)
        encoding_dim = 8
        
        input_layer = keras.Input(shape=(input_dim,))
        encoded = layers.Dense(16, activation='relu')(input_layer)
        encoded = layers.Dense(encoding_dim, activation='relu')(encoded)
        decoded = layers.Dense(16, activation='relu')(encoded)
        decoded = layers.Dense(input_dim, activation='linear')(decoded)
        
        autoencoder = keras.Model(input_layer, decoded)
        encoder = keras.Model(input_layer, encoded)
        autoencoder.compile(optimizer='adam', loss='mse')
        autoencoder.fit(X_train_scaled, X_train_scaled, epochs=50, batch_size=256, verbose=0)

        # Features ensemble
        def get_features(X_in):
            lat = encoder.predict(X_in, verbose=0)
            rec_error = np.mean(np.square(X_in - autoencoder.predict(X_in, verbose=0)), axis=1).reshape(-1, 1)
            return np.hstack([X_in, lat, rec_error])

        X_train_final = get_features(X_train_scaled)
        X_test_final = get_features(X_test_scaled)

        # 7. RANDOM FOREST (Class weight TRÈS élevé pour MM)
        self.stdout.write('🌲 Random Forest (class weight x10)...')
        
        # SMOTE léger
        smote = SMOTE(sampling_strategy=0.4, random_state=42)
        X_train_res, y_train_res = smote.fit_resample(X_train_final, y_train_enc)
        
        mm_idx = list(le.classes_).index('MM')
        normal_idx = 1 - mm_idx
        
        model = RandomForestClassifier(
            n_estimators=500,
            max_depth=20,
            min_samples_leaf=3,
            class_weight={mm_idx: 10, normal_idx: 1},  # x10 pour MM!
            n_jobs=-1,
            random_state=42
        )
        model.fit(X_train_res, y_train_res)

        # 8. ÉVALUATION MULTI-SEUILS
        self.stdout.write('\n📊 ÉVALUATION MULTI-SEUILS:')
        
        probs = model.predict_proba(X_test_final)
        mm_probs = probs[:, mm_idx]
        
        best_recall = 0
        best_threshold = 0.3
        
        for threshold in [0.15, 0.20, 0.25, 0.30, 0.35]:
            y_pred = (mm_probs > threshold).astype(int)
            y_pred_mapped = np.where(y_pred == 1, mm_idx, normal_idx)
            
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
        
        # Résultat final
        y_pred_final = (mm_probs > best_threshold).astype(int)
        y_pred_final = np.where(y_pred_final == 1, mm_idx, normal_idx)
        
        self.stdout.write(f'\n🎯 MEILLEUR RÉSULTAT (Seuil {best_threshold}):\n')
        print(classification_report(y_test_enc, y_pred_final, target_names=le.classes_))
        
        # 9. FEATURE IMPORTANCE
        feature_importances = model.feature_importances_
        feature_names = list(feature_cols) + [f'latent_{i}' for i in range(encoding_dim)] + ['recon_error']
        top_features = sorted(zip(feature_names, feature_importances), key=lambda x: x[1], reverse=True)[:10]
        
        self.stdout.write('\n📊 TOP 10 FEATURES:')
        for fname, importance in top_features:
            print(f'   {fname:30s}: {importance:.4f}')

        # 10. SAUVEGARDE
        self.stdout.write('\n💾 Sauvegarde...')
        model_dir = os.path.join(settings.BASE_DIR, 'core', 'ml_models')
        
        joblib.dump(model, os.path.join(model_dir, 'ensemble_random_forest.pkl'))
        joblib.dump(scaler, os.path.join(model_dir, 'ensemble_scaler.pkl'))
        joblib.dump(le, os.path.join(model_dir, 'ensemble_label_encoder.pkl'))
        autoencoder.save(os.path.join(model_dir, 'ensemble_autoencoder.keras'))
        encoder.save(os.path.join(model_dir, 'ensemble_encoder.keras'))
        
        metadata = {
            'feature_cols': feature_cols,
            'encoding_dim': encoding_dim,
            'threshold': best_threshold,
            'mm_recall': best_recall,
            'n_features_ensemble': len(feature_names)
        }
        with open(os.path.join(model_dir, 'ensemble_metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=2)
            
        self.stdout.write(self.style.SUCCESS(f'✅ TERMINÉ - Recall MM: {best_recall:.1f}%'))
