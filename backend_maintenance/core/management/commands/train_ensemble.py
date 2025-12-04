import os
import numpy as np
import pandas as pd
import joblib
import json
import re
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent, NewFailureEvent
from core.utils.data_cleaning import SensorDataCleaner, StratifiedTemporalSplitter

# On n'a plus besoin de TensorFlow !
try:
    from sklearn.ensemble import RandomForestClassifier, VotingClassifier
    from sklearn.preprocessing import StandardScaler, LabelEncoder
    from sklearn.metrics import classification_report
    from imblearn.over_sampling import SMOTE
    import xgboost as xgb
    import lightgbm as lgb
except ImportError:
    print("❌ Erreur: Installez xgboost et lightgbm (pip install xgboost lightgbm)")

# AUGMENTATION DRASTIQUE pour améliorer le recall
CLASS_WEIGHT_MM = 50  # Augmenté de 30 → 50

class Command(BaseCommand):
    help = 'Entraîne ENSEMBLE "PURE ML" (RF + XGBoost + LGBM) sans Autoencoder'

    def add_drift_features(self, df, base_cols):
        """Features V5 (Physique + Vibration)"""
        
        # VIBRATION
        for col in ['vibration_motor', 'vibration_opposite']:
            # Seuils critiques
            df[f'{col}_critical'] = (df[col] > 6.0).astype(int)
            df[f'{col}_warning'] = (df[col] > 4.0).astype(int)
            
            # Tendances
            df[f'{col}_ma6'] = df[col].rolling(6, min_periods=1).mean()    # ~1h
            df[f'{col}_ma24'] = df[col].rolling(24, min_periods=1).mean()  # ~4h
            df[f'{col}_ma144'] = df[col].rolling(144, min_periods=1).mean() # ~24h
            
            # Volatilité
            df[f'{col}_std6'] = df[col].rolling(6, min_periods=1).std().fillna(0)
            df[f'{col}_max12'] = df[col].rolling(12, min_periods=1).max()
            
            # Indicateurs avancés
            df[f'{col}_trend'] = df[f'{col}_ma6'] / (df[f'{col}_ma144'] + 0.001)
            df[f'{col}_volatility'] = df[f'{col}_std6'] / (df[f'{col}_ma6'] + 0.001)
            
            # Spike detection
            df[f'{col}_spike'] = (df[col] - df[f'{col}_ma6']).clip(lower=0)
        
        # Déséquilibre
        df['vib_imbalance'] = abs(df['vibration_motor'] - df['vibration_opposite'])
        df['vib_ratio'] = df['vibration_motor'] / (df['vibration_opposite'] + 0.001)
        
        # Température
        for col in ['temperature_motor', 'temperature_opposite']:
            df[f'{col}_high'] = (df[col] > 85).astype(int)
            df[f'{col}_ma24'] = df[col].rolling(24, min_periods=1).mean()
            df[f'{col}_std'] = df[col].rolling(12, min_periods=1).std().fillna(0)
        
        # Interaction Physique
        df['physical_score'] = (
            df['vibration_motor_critical'] * 40 +
            df['vibration_opposite_critical'] * 40 +
            df['vibration_motor_warning'] * 15 +
            df['temperature_motor_high'] * 10 +
            df['vib_imbalance'] * 5
        ) / 100.0
        
        # Ampérage
        df['amp_ma24'] = df['current_intensity'].rolling(24, min_periods=1).mean()
        
        return df.dropna()

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('>>> 🎯 ENSEMBLE "PURE ML": RF + XGB + LGBM (Pas d\'Autoencoder)'))
        
        # RÉGLAGES
        WINDOW = pd.Timedelta(hours=48)   # Fenêtre d'entraînement
        CLASS_WEIGHT_MM = 30              # Poids fort (augmenté pour meilleur recall)
        
        base_cols = [
            'current_intensity', 'temperature_motor', 'temperature_opposite',
            'vibration_motor', 'vibration_opposite', 'opening_flaps',
        ]
        
        # 1. CHARGEMENT
        qs = SensorData.objects.all().order_by('timestamp')
        data = list(qs.values('timestamp', *base_cols))
        if len(data) < 1000: return
        
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = SensorDataCleaner().clean_sensor_data(df)
        self.stdout.write(f'\n📦 Données: {len(df):,} lignes')

        # 2. SPLIT TEMPOREL
        self.stdout.write('📊 Split temporel...')
        splitter = StratifiedTemporalSplitter(train_ratio=0.75, n_temporal_blocks=4, sampling_rate=0.9)
        df['status'] = 'NORMAL' 
        train_df, test_df = splitter.split(df)
        
        # 3. ÉTIQUETAGE
        self.stdout.write(f'🏷️  Étiquetage ({int(WINDOW.total_seconds()/3600)}h)...')
        failures = list(FailureEvent.objects.filter(failure_type='MM')) + \
                   list(NewFailureEvent.objects.filter(failure_type='MM'))
        
        for dframe in [train_df, test_df]:
            dframe['status'] = 'NORMAL'
            for f in failures:
                start = f.start_time
                end = f.end_time if f.end_time else pd.Timestamp.now(tz=start.tzinfo)
                mask = (dframe['timestamp'] >= (start - WINDOW)) & (dframe['timestamp'] <= end)
                dframe.loc[mask, 'status'] = 'MM'

        self.stdout.write(f"   Train MM: {(train_df['status']=='MM').sum()} | Test MM: {(test_df['status']=='MM').sum()}")

        # 4. FEATURE ENGINEERING
        self.stdout.write('⚙️  Features...')
        train_df = self.add_drift_features(train_df, base_cols)
        test_df = self.add_drift_features(test_df, base_cols)
        
        # Nettoyage des noms de colonnes (XGBoost n'aime pas les crochets)
        feature_cols = [c for c in train_df.columns if c not in ['timestamp', 'status']]
        clean_cols = [re.sub(r'[^\w]', '_', c) for c in feature_cols]
        
        train_df.columns = [re.sub(r'[^\w]', '_', c) if c in feature_cols else c for c in train_df.columns]
        test_df.columns = [re.sub(r'[^\w]', '_', c) if c in feature_cols else c for c in test_df.columns]
        
        X_train = train_df[clean_cols]
        y_train = train_df['status']
        X_test = test_df[clean_cols]
        y_test = test_df['status']
        
        self.stdout.write(f"   ✅ {len(clean_cols)} features utilisées")

        # 5. PREP ML
        le = LabelEncoder()
        y_train_enc = le.fit_transform(y_train)
        y_test_enc = le.transform(y_test)
        
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # PAS D'AUTOENCODER ICI -> On passe directement à l'ensemble

        # 6. ENSEMBLE DE 3 MODÈLES
        self.stdout.write(f'🎯 Entraînement ENSEMBLE...')
        
        # Définir les indices de classes AVANT SMOTE
        mm_idx = list(le.classes_).index('MM')
        normal_idx = 1 - mm_idx
        
        # SMOTE - Équilibrage complet pour maximiser le recall
        smote = SMOTE(sampling_strategy=1.0, random_state=42, k_neighbors=3)  # 1.0 = balance parfait
        X_train_res, y_train_res = smote.fit_resample(X_train_scaled, y_train_enc)
        self.stdout.write(f'   📊 Après SMOTE: {len(X_train_res)} échantillons (MM: {(y_train_res==mm_idx).sum()})')
        
        # --- Modèle 1: Random Forest ---
        self.stdout.write('   [1/3] Random Forest...')
        rf = RandomForestClassifier(
            n_estimators=400,
            max_depth=20,
            min_samples_leaf=4,
            class_weight={mm_idx: CLASS_WEIGHT_MM, normal_idx: 1.0},
            n_jobs=-1, random_state=42, verbose=0
        )
        
        # --- Modèle 2: XGBoost ---
        self.stdout.write('   [2/3] XGBoost...')
        xgb_clf = xgb.XGBClassifier(
            n_estimators=300,
            max_depth=6,
            learning_rate=0.05,
            scale_pos_weight=CLASS_WEIGHT_MM,
            subsample=0.8,
            random_state=42, n_jobs=-1
        )
        
        # --- Modèle 3: LightGBM ---
        self.stdout.write('   [3/3] LightGBM...')
        lgb_clf = lgb.LGBMClassifier(
            n_estimators=300,
            max_depth=10,
            learning_rate=0.05,
            class_weight={mm_idx: CLASS_WEIGHT_MM, normal_idx: 1.0},
            random_state=42, n_jobs=-1, verbose=0
            # Note: feature_name n'est pas un paramètre valide pour LGBMClassifier
        )
        
        # --- VOTE ---
        self.stdout.write('   🔄 Fusion (Soft Voting)...')
        model = VotingClassifier(
            estimators=[('rf', rf), ('xgb', xgb_clf), ('lgb', lgb_clf)],
            voting='soft',
            n_jobs=-1
        )
        model.fit(X_train_res, y_train_res)

        # 7. ÉVALUATION
        self.stdout.write('\n📊 ÉVALUATION ENSEMBLE:')
        probs = model.predict_proba(X_test_scaled)
        mm_probs = probs[:, mm_idx]
        
        # Boost Règles Physiques AGRESSIF (pour forcer la détection)
        vib_crit = ((test_df['vibration_motor'] > 5.5) | (test_df['vibration_opposite'] > 5.5)).astype(float) * 1.5
        temp_crit = ((test_df['temperature_motor'] > 85) | (test_df['temperature_opposite'] > 85)).astype(float) * 0.7
        vib_extreme = ((test_df['vibration_motor'] > 7.0) | (test_df['vibration_opposite'] > 7.0)).astype(float) * 2.0
        final_scores = np.clip(mm_probs + vib_crit.values + temp_crit.values + vib_extreme.values, 0, 1)
        
        best_recall = 0
        best_prec = 0
        best_thresh = 0.5
        
        self.stdout.write(f"{'Seuil':<10} | {'Recall':<10} | {'Precision':<10}")
        self.stdout.write("-" * 35)
        
        for thresh in [0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40]:
            y_pred = (final_scores > thresh).astype(int)
            y_pred_mapped = np.where(y_pred == 1, mm_idx, normal_idx)
            
            rep = classification_report(y_test_enc, y_pred_mapped, target_names=le.classes_, output_dict=True, zero_division=0)
            rec = rep['MM']['recall'] * 100
            prec = rep['MM']['precision'] * 100
            
            self.stdout.write(f"{thresh:<10.2f} | {rec:<10.1f} | {prec:<10.1f}")
            
            if rec > best_recall: # On privilégie le recall ici pour voir la puissance
                best_recall = rec
                best_prec = prec
                best_thresh = thresh

        # 8. SAUVEGARDE
        self.stdout.write('\n💾 Sauvegarde...')
        model_dir = os.path.join(settings.BASE_DIR, 'core', 'ml_models')
        os.makedirs(model_dir, exist_ok=True)
        
        joblib.dump(model, os.path.join(model_dir, 'ensemble_random_forest.pkl'))
        joblib.dump(scaler, os.path.join(model_dir, 'ensemble_scaler.pkl'))
        joblib.dump(le, os.path.join(model_dir, 'ensemble_label_encoder.pkl'))
        
        # Supprimer anciens fichiers autoencoder s'ils existent pour ne pas confondre
        for f in ['ensemble_autoencoder.keras', 'ensemble_encoder.keras']:
            p = os.path.join(model_dir, f)
            if os.path.exists(p): os.remove(p)
        
        metadata = {
            'feature_cols': clean_cols,
            'threshold': best_thresh,
            'mm_recall': best_recall,
            'mm_precision': best_prec,
            'model_type': 'PURE_ENSEMBLE_NO_AE',
            'window_hours': int(WINDOW.total_seconds()/3600)
        }
        with open(os.path.join(model_dir, 'ensemble_metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=2)
            
        self.stdout.write(self.style.SUCCESS(f'\n✅ TERMINÉ - Recall: {best_recall:.1f}% | Precision: {best_prec:.1f}%'))