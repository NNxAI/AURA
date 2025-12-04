"""
Entraînement d'un Autoencoder pour:
1. Détection d'anomalies (reconstruction error)
2. Prédiction RUL (Remaining Useful Life) - durée avant panne
"""
import os
import numpy as np
import pandas as pd
import joblib
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent, AutoencoderModel

try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
except ImportError:
    tf = None
    keras = None

from sklearn.preprocessing import StandardScaler


class Command(BaseCommand):
    help = 'Entraîne un Autoencoder pour détection d\'anomalies et prédiction RUL'

    def handle(self, *args, **options):
        if tf is None or keras is None:
            self.stdout.write(self.style.ERROR('❌ TensorFlow/Keras non installé. Run: pip install tensorflow>=2.13.0'))
            return

        self.stdout.write(self.style.SUCCESS('>>> Démarrage entraînement Autoencoder...'))

        # 1. Chargement des données
        self.stdout.write('📦 1. Chargement des données capteurs...')
        
        base_cols = [
            'current_intensity',
            'temperature_motor',
            'temperature_opposite',
            'vibration_motor',
            'vibration_opposite',
            'opening_flaps',
        ]
        
        qs = SensorData.objects.all().order_by('timestamp')
        data = list(qs.values('timestamp', *base_cols))
        
        if not data:
            self.stdout.write(self.style.ERROR('❌ Aucune donnée capteur trouvée'))
            return
        
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        self.stdout.write(f'   📊 {len(df):,} lignes chargées')
        
        # 2. Nettoyage
        self.stdout.write('🧹 2. Nettoyage...')
        df_clean = df.dropna(subset=base_cols)
        self.stdout.write(f'   ✅ {len(df_clean):,} lignes propres ({len(df_clean)/len(df)*100:.1f}%)')
        
        # 3. Feature Engineering (comme train_model.py)
        self.stdout.write('⚙️  3. Feature Engineering...')
        
        for col in base_cols:
            df_clean[f'{col}_diff'] = df_clean[col].diff()
            df_clean[f'{col}_short'] = df_clean[col].rolling(window=6, min_periods=1).mean()
        
        df_clean = df_clean.dropna()
        
        feature_cols = base_cols + [f'{c}_diff' for c in base_cols] + [f'{c}_short' for c in base_cols]
        self.stdout.write(f'   ✅ {len(feature_cols)} features créées')
        
        # 4. Labélisation (NORMAL vs proche panne)
        self.stdout.write('🏷️  4. Étiquetage temporal (distance avant panne)...')
        
        failures = list(FailureEvent.objects.filter(failure_type='MM').values('start_time', 'end_time'))
        
        df_clean['hours_to_failure'] = 999999.0  # Infini par défaut
        
        for failure in failures:
            start = pd.to_datetime(failure['start_time'])
            # Fenêtre de 72h avant la panne
            window_start = start - pd.Timedelta(hours=72)
            
            mask = (df_clean['timestamp'] >= window_start) & (df_clean['timestamp'] < start)
            
            # Pour chaque point dans la fenêtre, calculer heures restantes
            df_clean.loc[mask, 'hours_to_failure'] = (
                (start - df_clean.loc[mask, 'timestamp']).dt.total_seconds() / 3600
            )
        
        normal_count = (df_clean['hours_to_failure'] > 72).sum()
        degrading_count = (df_clean['hours_to_failure'] <= 72).sum()
        
        self.stdout.write(f'   📊 NORMAL: {normal_count:,} points (>72h avant panne)')
        self.stdout.write(f'   📊 DÉGRADATION: {degrading_count:,} points (≤72h avant panne)')
        
        # 5. Normalisation
        self.stdout.write('🔧 5. Normalisation...')
        
        X = df_clean[feature_cols].values
        
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # 6. Construction du modèle Autoencoder
        self.stdout.write('🏗️  6. Construction Autoencoder...')
        
        input_dim = len(feature_cols)
        encoding_dim = 8  # Compression à 8 dimensions
        
        # Encoder
        input_layer = keras.Input(shape=(input_dim,))
        encoded = layers.Dense(16, activation='relu')(input_layer)
        encoded = layers.Dense(encoding_dim, activation='relu')(encoded)
        
        # Decoder
        decoded = layers.Dense(16, activation='relu')(encoded)
        decoded = layers.Dense(input_dim, activation='linear')(decoded)
        
        autoencoder = keras.Model(input_layer, decoded)
        autoencoder.compile(optimizer='adam', loss='mse')
        
        self.stdout.write(f'   ✅ Architecture: {input_dim} → 16 → {encoding_dim} → 16 → {input_dim}')
        
        # 7. Entraînement
        self.stdout.write('🤖 7. Entraînement...')
        
        history = autoencoder.fit(
            X_scaled, X_scaled,
            epochs=50,
            batch_size=32,
            validation_split=0.2,
            verbose=0,
            callbacks=[
                keras.callbacks.EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True)
            ]
        )
        
        self.stdout.write(f'   ✅ Loss finale: {history.history["loss"][-1]:.6f}')
        self.stdout.write(f'   ✅ Val Loss: {history.history["val_loss"][-1]:.6f}')
        
        # 8. Calcul du seuil d'anomalie
        self.stdout.write('📊 8. Calcul du seuil d\'anomalie...')
        
        # Reconstruction des données NORMALES (>72h avant panne)
        normal_mask = df_clean['hours_to_failure'] > 72
        X_normal = X_scaled[normal_mask]
        
        reconstructed = autoencoder.predict(X_normal, verbose=0)
        reconstruction_errors = np.mean(np.square(X_normal - reconstructed), axis=1)
        
        threshold = np.percentile(reconstruction_errors, 95)  # 95e percentile
        mean_error = np.mean(reconstruction_errors)
        
        self.stdout.write(f'   📈 Erreur moyenne (NORMAL): {mean_error:.6f}')
        self.stdout.write(f'   🎯 Seuil anomalie (95e percentile): {threshold:.6f}')
        
        # 9. Sauvegarde
        self.stdout.write('💾 9. Sauvegarde...')
        
        model_dir = os.path.join(settings.BASE_DIR, 'core', 'ml_models')
        os.makedirs(model_dir, exist_ok=True)
        
        autoencoder_path = os.path.join(model_dir, 'autoencoder_model.keras')
        scaler_path = os.path.join(model_dir, 'autoencoder_scaler.pkl')
        
        autoencoder.save(autoencoder_path)
        joblib.dump(scaler, scaler_path)
        
        # Sauvegarder dans la DB
        AutoencoderModel.objects.update(is_active=False)  # Désactiver les anciens
        
        ae_model = AutoencoderModel.objects.create(
            name='autoencoder_v1',
            input_dim=input_dim,
            encoding_dim=encoding_dim,
            epochs=len(history.history['loss']),
            reconstruction_error_threshold=float(threshold),
            mean_reconstruction_error=float(mean_error),
            model_path=autoencoder_path,
            is_active=True
        )
        
        self.stdout.write(self.style.SUCCESS(f'\n✅ TERMINÉ - Autoencoder entraîné'))
        self.stdout.write(f'   📁 Modèle: {autoencoder_path}')
        self.stdout.write(f'   📁 Scaler: {scaler_path}')
        self.stdout.write(f'   🆔 Model ID: {ae_model.id}')
        self.stdout.write(f'   🎯 Seuil anomalie: {threshold:.6f}')
