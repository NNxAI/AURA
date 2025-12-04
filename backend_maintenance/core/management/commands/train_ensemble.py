"""
ENSEMBLE LEARNING: Autoencoder + Random Forest
================================================
Architecture hybride pour maximiser la détection MM:

1. Autoencoder: Extrait features latentes (8D) + reconstruction error
2. Random Forest: Classifie avec features originales + features autoencoder
3. SMOTE: Équilibrage des classes
4. Résultat: Meilleure détection grâce aux 2 modèles combinés
"""
import os
import numpy as np
import pandas as pd
import joblib
import json
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent, NewFailureEvent, AutoencoderModel
from core.utils.data_cleaning import SensorDataCleaner, StratifiedTemporalSplitter

try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
except ImportError:
    tf = None
    keras = None

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report
from sklearn.utils import shuffle
from imblearn.over_sampling import SMOTE
from sklearn.utils.class_weight import compute_class_weight


class Command(BaseCommand):
    help = 'Entraîne un modèle ENSEMBLE (Autoencoder + Random Forest) pour détection MM optimale'

    def add_drift_features(self, df, base_cols):
        """Calcul des features de dérive (identique à train_model.py)"""
        for col in base_cols:
            df[f'{col}_diff'] = df[col].diff()
            df[f'{col}_short'] = df[col].rolling(window=6, min_periods=1).mean()
        return df.dropna()

    def handle(self, *args, **options):
        if tf is None or keras is None:
            self.stdout.write(self.style.ERROR('❌ TensorFlow/Keras requis. Run: pip install tensorflow>=2.13.0'))
            return

        self.stdout.write(self.style.SUCCESS('>>> 🎯 ENSEMBLE LEARNING: Autoencoder + Random Forest'))
        
        # Configuration
        base_cols = [
            'current_intensity',
            'temperature_motor',
            'temperature_opposite',
            'vibration_motor',
            'vibration_opposite',
            'opening_flaps',
        ]
        
        # ====================================================
        # 1. CHARGEMENT DONNÉES
        # ====================================================
        self.stdout.write('\n📦 1. Chargement des données...')
        
        qs = SensorData.objects.all().order_by('timestamp')
        data = list(qs.values('timestamp', *base_cols))
        
        if len(data) < 1000:
            self.stdout.write(self.style.ERROR('❌ Données insuffisantes'))
            return
        
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        self.stdout.write(f'   📊 {len(df):,} lignes chargées')
        
        # Nettoyage
        cleaner = SensorDataCleaner()
        df = cleaner.clean_sensor_data(df)
        self.stdout.write(f'   ✅ {len(df):,} lignes propres')
        
        # ====================================================
        # 2. ÉTIQUETAGE (AVANT SPLIT pour distribution équilibrée)
        # ====================================================
        self.stdout.write('\n🏷️  2. Étiquetage des pannes...')
        
        df['status'] = 'NORMAL'
        
        # ON NE PREND QUE LES PANNES MÉCANIQUES (MM)
        historical_failures = FailureEvent.objects.filter(failure_type='MM')
        new_failures = NewFailureEvent.objects.filter(failure_type='MM')
        
        all_failures = list(historical_failures) + list(new_failures)
        
        self.stdout.write(f'   → {len(historical_failures)} pannes historiques (Excel)')
        self.stdout.write(f'   → {len(new_failures)} nouvelles pannes signalées (Retraining)')
        
        # FENÊTRE DE PRÉDICTION : 24h AVANT la panne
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
        
        self.stdout.write(f'   → {count_mm} pannes MM balisées')
        
        mm_count = (df['status'] == 'MM').sum()
        normal_count = (df['status'] == 'NORMAL').sum()
        self.stdout.write(f'   → MM: {mm_count:,} | NORMAL: {normal_count:,}')
        
        # ====================================================
        # 3. SPLIT TEMPORAL (avec status pour stratification)
        # ====================================================
        self.stdout.write('\n✂️  3. Split Temporal...')
        
        splitter = StratifiedTemporalSplitter(train_ratio=0.75, n_temporal_blocks=4, sampling_rate=0.9)
        train_df, test_df = splitter.split(df)
        
        cutoff_date = test_df['timestamp'].min()
        self.stdout.write(f'   📅 Date coupure: {cutoff_date}')
        
        # Afficher distribution MM après split
        mm_train = (train_df['status'] == 'MM').sum()
        mm_test = (test_df['status'] == 'MM').sum()
        self.stdout.write(f'   → Train: {len(train_df):,} ({mm_train:,} MM)')
        self.stdout.write(f'   → Test: {len(test_df):,} ({mm_test:,} MM)')
        
        # ====================================================
        # 4. FEATURE ENGINEERING (APRÈS SPLIT)
        # ====================================================
        self.stdout.write('\n⚙️  4. Feature Engineering...')
        
        train_df = self.add_drift_features(train_df.copy(), base_cols)
        test_df = self.add_drift_features(test_df.copy(), base_cols)
        
        feature_cols = base_cols + [f'{c}_diff' for c in base_cols] + [f'{c}_short' for c in base_cols]
        self.stdout.write(f'   ✅ {len(feature_cols)} features créées')
        
        # Séparation X et y
        X_train = train_df[feature_cols]
        y_train = train_df['status']
        X_test = test_df[feature_cols]
        y_test = test_df['status']
        
        # ====================================================
        # 5. ENCODAGE ET SCALING
        # ====================================================
        self.stdout.write('\n🔧 5. Encodage et Normalisation...')
        
        le = LabelEncoder()
        le.fit(df['status'])
        y_train_enc = le.transform(y_train)
        y_test_enc = le.transform(y_test)
        
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # ====================================================
        # 6. AUTOENCODER - EXTRACTION FEATURES LATENTES
        # ====================================================
        self.stdout.write('\n🧠 6. Entraînement Autoencoder...')
        
        input_dim = len(feature_cols)
        encoding_dim = 8
        
        # Architecture OPTIMISÉE: Plus de capacité pour mieux capturer patterns
        input_layer = keras.Input(shape=(input_dim,))
        encoded = layers.Dense(32, activation='relu', kernel_regularizer=keras.regularizers.l2(0.001))(input_layer)
        encoded = layers.Dropout(0.2)(encoded)
        encoded = layers.Dense(16, activation='relu', kernel_regularizer=keras.regularizers.l2(0.001))(encoded)
        encoded = layers.Dense(encoding_dim, activation='relu')(encoded)
        
        decoded = layers.Dense(16, activation='relu')(encoded)
        decoded = layers.Dense(32, activation='relu')(decoded)
        decoded = layers.Dense(input_dim, activation='linear')(decoded)
        
        autoencoder = keras.Model(input_layer, decoded)
        encoder = keras.Model(input_layer, encoded)  # Extracteur de features
        
        # Optimizer amélioré avec learning rate adaptatif
        optimizer = keras.optimizers.Adam(learning_rate=0.001)
        autoencoder.compile(optimizer=optimizer, loss='mse')
        
        self.stdout.write(f'   📐 Architecture OPTIMISÉE: {input_dim} → 32 → 16 → {encoding_dim} → 16 → 32 → {input_dim}')
        
        # Entraînement PROLONGÉ avec callbacks optimisés
        history = autoencoder.fit(
            X_train_scaled, X_train_scaled,
            epochs=200,
            batch_size=64,
            validation_split=0.15,
            verbose=0,
            callbacks=[
                keras.callbacks.EarlyStopping(monitor='val_loss', patience=15, restore_best_weights=True),
                keras.callbacks.ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=7, min_lr=1e-6)
            ]
        )
        
        self.stdout.write(f'   ✅ Loss: {history.history["loss"][-1]:.6f} | Val Loss: {history.history["val_loss"][-1]:.6f}')
        
        # ====================================================
        # 7. EXTRACTION FEATURES LATENTES + RECONSTRUCTION ERROR
        # ====================================================
        self.stdout.write('\n🔍 7. Extraction features Autoencoder...')
        
        # Features latentes (8D)
        latent_train = encoder.predict(X_train_scaled, verbose=0)
        latent_test = encoder.predict(X_test_scaled, verbose=0)
        
        # Reconstruction error (1D)
        reconstructed_train = autoencoder.predict(X_train_scaled, verbose=0)
        reconstructed_test = autoencoder.predict(X_test_scaled, verbose=0)
        
        recon_error_train = np.mean(np.square(X_train_scaled - reconstructed_train), axis=1).reshape(-1, 1)
        recon_error_test = np.mean(np.square(X_test_scaled - reconstructed_test), axis=1).reshape(-1, 1)
        
        self.stdout.write(f'   ✅ Features latentes: {latent_train.shape[1]}D')
        self.stdout.write(f'   ✅ Reconstruction error: 1D')
        
        # ====================================================
        # 8. FUSION FEATURES: Originales + Latentes + Error
        # ====================================================
        self.stdout.write('\n🔗 8. Fusion des features...')
        
        X_train_ensemble = np.hstack([X_train_scaled, latent_train, recon_error_train])
        X_test_ensemble = np.hstack([X_test_scaled, latent_test, recon_error_test])
        
        self.stdout.write(f'   📊 Features originales: {X_train_scaled.shape[1]}')
        self.stdout.write(f'   📊 Features latentes: {latent_train.shape[1]}')
        self.stdout.write(f'   📊 Reconstruction error: 1')
        self.stdout.write(f'   ✅ TOTAL: {X_train_ensemble.shape[1]} features pour Random Forest')
        
        # ====================================================
        # 9. SMOTE SUR FEATURES ENSEMBLE
        # ====================================================
        self.stdout.write('\n⚖️  9. Application SMOTE (ratio 1:1)...')
        
        mm_before = np.sum(y_train_enc == le.transform(['MM'])[0])
        normal_before = np.sum(y_train_enc == le.transform(['NORMAL'])[0])
        self.stdout.write(f'   Avant SMOTE: MM={mm_before:,}, NORMAL={normal_before:,}')
        
        # SMOTE AGRESSIF: créer 3x plus de MM que de NORMAL pour forcer l'apprentissage
        mm_idx = le.transform(['MM'])[0]
        target_mm_count = normal_before * 3  # 3 MM pour 1 NORMAL - AGRESSIF
        
        # SMOTE avec plus de voisins pour meilleure diversité synthétique
        smote = SMOTE(sampling_strategy={mm_idx: target_mm_count}, random_state=42, k_neighbors=7)
        X_train_resampled, y_train_resampled = smote.fit_resample(X_train_ensemble, y_train_enc)
        
        mm_after = np.sum(y_train_resampled == le.transform(['MM'])[0])
        normal_after = np.sum(y_train_resampled == le.transform(['NORMAL'])[0])
        self.stdout.write(f'   Après SMOTE: MM={mm_after:,}, NORMAL={normal_after:,}')
        self.stdout.write(f'   ✅ {mm_after - mm_before:,} exemples MM synthétiques (ratio 3:1 AGRESSIF)')
        self.stdout.write(f'   📊 Ratio final: {mm_after/normal_after:.2f}:1 (MM:NORMAL)')
        
        # ====================================================
        # 10. ENTRAÎNEMENT RANDOM FOREST
        # ====================================================
        self.stdout.write('\n🌲 10. Entraînement Random Forest...')
        
        class_weights = compute_class_weight('balanced', classes=np.unique(y_train_resampled), y=y_train_resampled)
        class_weight_dict = dict(enumerate(class_weights))
        
        mm_idx = le.transform(['MM'])[0]
        normal_idx = le.transform(['NORMAL'])[0]
        
        # Amplifier x5 le poids MM pour FORCER détection maximale
        class_weight_dict[mm_idx] *= 5.0
        
        self.stdout.write(f'   ⚖️  Class weights (après amplification x5 - AGRESSIF):')
        self.stdout.write(f'      MM: {class_weight_dict[mm_idx]:.2f}')
        self.stdout.write(f'      NORMAL: {class_weight_dict[normal_idx]:.2f}')
        
        # Random Forest OPTIMISÉ pour détection maximale
        model = RandomForestClassifier(
            n_estimators=500,         # Plus d'arbres = meilleure généralisation
            random_state=42,
            class_weight=class_weight_dict,
            max_samples=0.9,          # Utiliser plus de données par arbre
            bootstrap=True,
            max_depth=20,             # Plus profond pour capturer patterns complexes
            min_samples_split=5,      # Moins restrictif
            min_samples_leaf=2,       # Moins restrictif
            max_features='sqrt',      # Diversité entre arbres
            min_impurity_decrease=0.0,
            criterion='gini',
            n_jobs=-1
        )
        
        model.fit(X_train_resampled, y_train_resampled)
        self.stdout.write('   ✅ Random Forest entraîné')
        
        # ====================================================
        # 11. ÉVALUATION
        # ====================================================
        self.stdout.write('\n📊 11. Évaluation sur test set...')
        
        y_pred = model.predict(X_test_ensemble)
        
        report = classification_report(y_test_enc, y_pred, target_names=le.classes_, zero_division=0)
        self.stdout.write('\n' + report)
        
        # Analyse MM
        mm_test_idx = le.transform(['MM'])[0]
        mm_real = np.sum(y_test_enc == mm_test_idx)
        mm_pred = np.sum(y_pred == mm_test_idx)
        
        self.stdout.write(f'\n🔍 Analyse MM:')
        self.stdout.write(f'   Pannes MM réelles: {mm_real}')
        self.stdout.write(f'   Pannes MM prédites: {mm_pred}')
        
        mm_recall = 0.0
        if mm_pred > 0:
            mm_recall = np.sum((y_test_enc == mm_test_idx) & (y_pred == mm_test_idx)) / mm_real * 100
            self.stdout.write(f'   ✅ Recall MM: {mm_recall:.1f}%')
        else:
            self.stdout.write('   ⚠️  Aucune prédiction MM')
        
        # Feature importance (top 10)
        feature_names = (
            feature_cols + 
            [f'latent_{i}' for i in range(encoding_dim)] + 
            ['reconstruction_error']
        )
        
        importances = model.feature_importances_
        indices = np.argsort(importances)[::-1][:10]
        
        self.stdout.write(f'\n🎯 Top 10 features importantes:')
        for idx in indices:
            self.stdout.write(f'   {feature_names[idx]}: {importances[idx]:.4f}')
        
        # ====================================================
        # 12. SAUVEGARDE
        # ====================================================
        self.stdout.write('\n💾 12. Sauvegarde des modèles...')
        
        model_dir = os.path.join(settings.BASE_DIR, 'core', 'ml_models')
        os.makedirs(model_dir, exist_ok=True)
        
        # Sauvegarder tous les composants
        autoencoder_path = os.path.join(model_dir, 'ensemble_autoencoder.keras')
        encoder_path = os.path.join(model_dir, 'ensemble_encoder.keras')
        rf_path = os.path.join(model_dir, 'ensemble_random_forest.pkl')
        scaler_path = os.path.join(model_dir, 'ensemble_scaler.pkl')
        le_path = os.path.join(model_dir, 'ensemble_label_encoder.pkl')
        
        autoencoder.save(autoencoder_path)
        encoder.save(encoder_path)
        joblib.dump(model, rf_path)
        joblib.dump(scaler, scaler_path)
        joblib.dump(le, le_path)
        
        # Sauvegarder métadonnées
        metadata = {
            'feature_cols': feature_cols,
            'encoding_dim': encoding_dim,
            'n_features_ensemble': X_train_ensemble.shape[1],
            'cutoff_date': str(cutoff_date),
            'mm_recall': mm_recall
        }
        
        metadata_path = os.path.join(model_dir, 'ensemble_metadata.json')
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        # Mettre à jour DB
        AutoencoderModel.objects.update(is_active=False)
        ae_model = AutoencoderModel.objects.create(
            name='ensemble_autoencoder_v1',
            input_dim=input_dim,
            encoding_dim=encoding_dim,
            epochs=len(history.history['loss']),
            reconstruction_error_threshold=0.0,  # Non utilisé dans ensemble
            model_path=autoencoder_path,
            is_active=True
        )
        
        self.stdout.write(self.style.SUCCESS('\n✅ TERMINÉ - ENSEMBLE MODEL'))
        self.stdout.write(f'   📁 Autoencoder: {autoencoder_path}')
        self.stdout.write(f'   📁 Encoder: {encoder_path}')
        self.stdout.write(f'   📁 Random Forest: {rf_path}')
        self.stdout.write(f'   📁 Scaler: {scaler_path}')
        self.stdout.write(f'   📁 Label Encoder: {le_path}')
        self.stdout.write(f'   📁 Metadata: {metadata_path}')
        self.stdout.write(f'   🆔 AutoencoderModel ID: {ae_model.id}')
        self.stdout.write(f'   🎯 Features totales: {X_train_ensemble.shape[1]} ({input_dim} orig + {encoding_dim} latent + 1 error)')
        self.stdout.write(f'   🌲 Random Forest OPTIMISÉ: {model.n_estimators} arbres, depth={model.max_depth}')
        self.stdout.write(f'   📊 SMOTE ratio: 3:1 (3 MM pour 1 NORMAL - TRÈS AGRESSIF)')
        self.stdout.write(f'   ⚖️  Class weight MM: x5 amplification')
        self.stdout.write(f'   🎓 Configuration: MAXIMUM DÉTECTION MM')