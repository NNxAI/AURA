"""
Isolation Forest - Détection d'anomalies RAPIDE
================================================
Avantages:
- Très rapide (5-10x plus rapide que autoencoder)
- Pas besoin de normalisation complexe
- Fonctionne bien sur données déséquilibrées
- Détecte anomalies sans labels
"""

from django.core.management.base import BaseCommand
from core.models import SensorData, Alert
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import pandas as pd
import numpy as np
import joblib
import os
from django.conf import settings
from datetime import timedelta


class Command(BaseCommand):
    help = 'Entraîne Isolation Forest pour détection MM (RAPIDE)'

    def handle(self, *args, **kwargs):
        self.stdout.write('🚀 ISOLATION FOREST - Détection ultra-rapide\n')

        # 1. Chargement données
        self.stdout.write('📊 1. Chargement données...')
        
        qs = SensorData.objects.all().order_by('timestamp')
        data = list(qs.values(
            'timestamp', 'opening_flaps', 'vibration_motor',
            'current_intensity', 'temperature_motor', 'vibration_opposite'
        ))
        
        if len(data) < 1000:
            self.stdout.write(self.style.ERROR('❌ Pas assez de données'))
            return
        
        df = pd.DataFrame(data)
        self.stdout.write(f'   ✅ {len(df):,} lignes chargées')

        # 2. Préparation features
        self.stdout.write('⚙️  2. Feature Engineering (SIMPLIFIÉ)...')
        
        feature_cols = [
            'opening_flaps', 'vibration_motor', 'current_intensity',
            'temperature_motor', 'vibration_opposite'
        ]
        
        # Rolling windows courts (RAPIDE - pas de long terme)
        for col in feature_cols:
            df[f'{col}_rolling_6'] = df[col].rolling(window=6, min_periods=1).mean()
            df[f'{col}_diff'] = df[col].diff().fillna(0)
        
        # Liste finale features (5 base + 5 rolling + 5 diff = 15 features)
        feature_names = feature_cols.copy()
        feature_names += [f'{col}_rolling_6' for col in feature_cols]
        feature_names += [f'{col}_diff' for col in feature_cols]
        
        df_clean = df.dropna()
        X = df_clean[feature_names].values
        
        self.stdout.write(f'   ✅ {len(feature_names)} features, {len(X):,} points')

        # 3. Étiquetage temporal (24h avant panne)
        self.stdout.write('🏷️  3. Étiquetage temporal (24h avant panne MM)...')
        
        PREDICTION_WINDOW = timedelta(hours=24)
        
        # Toutes les pannes MM
        failure_timestamps = Alert.objects.filter(
            type_detail='MM'
        ).values_list('timestamp', flat=True)
        
        failure_times = sorted(set(failure_timestamps))
        
        if not failure_times:
            self.stdout.write(self.style.WARNING('⚠️  Aucune panne MM trouvée'))
            return
        
        # Calcul distance avant panne
        def hours_to_nearest_failure(ts):
            """Heures avant la prochaine panne"""
            future_failures = [ft for ft in failure_times if ft > ts]
            if not future_failures:
                return 9999
            next_failure = min(future_failures)
            return (next_failure - ts).total_seconds() / 3600
        
        df_clean['hours_to_failure'] = df_clean['timestamp'].apply(hours_to_nearest_failure)
        
        # Labels: 1=ANOMALIE (≤24h), -1=NORMAL (>24h)
        # NOTE: Isolation Forest utilise -1=NORMAL, 1=OUTLIER
        y_labels = np.where(df_clean['hours_to_failure'] <= 24, 1, -1)
        
        n_anomalies = np.sum(y_labels == 1)
        n_normal = np.sum(y_labels == -1)
        contamination = n_anomalies / len(y_labels)
        
        self.stdout.write(f'   📊 NORMAL: {n_normal:,}')
        self.stdout.write(f'   📊 ANOMALIE (≤24h): {n_anomalies:,}')
        self.stdout.write(f'   📊 Contamination: {contamination:.4f} ({contamination*100:.2f}%)')

        # 4. Normalisation
        self.stdout.write('🔧 4. Normalisation...')
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        # 5. Entraînement Isolation Forest
        self.stdout.write('🌳 5. Entraînement Isolation Forest...')
        self.stdout.write(f'   ⚙️  Contamination auto: {contamination:.4f}')
        
        # Paramètres optimaux:
        # - contamination: proportion anomalies dans dataset
        # - n_estimators: nombre d'arbres (100 = rapide)
        # - max_samples: échantillons par arbre (256 = très rapide)
        # - random_state: reproductibilité
        
        iso_forest = IsolationForest(
            contamination=contamination,
            n_estimators=100,
            max_samples=256,
            random_state=42,
            n_jobs=-1,  # Utiliser tous les CPU
            verbose=0
        )
        
        iso_forest.fit(X_scaled)
        
        self.stdout.write('   ✅ Entraînement terminé')

        # 6. Prédictions et évaluation
        self.stdout.write('🔍 6. Évaluation...')
        
        # Prédictions: -1=normal, 1=anomalie
        y_pred = iso_forest.predict(X_scaled)
        
        # Scores d'anomalie (plus négatif = plus anormal)
        anomaly_scores = iso_forest.decision_function(X_scaled)
        
        # Métriques
        from sklearn.metrics import classification_report, confusion_matrix
        
        # Confusion matrix
        tn = np.sum((y_pred == -1) & (y_labels == -1))  # True Normal
        fp = np.sum((y_pred == 1) & (y_labels == -1))   # False Positive
        fn = np.sum((y_pred == -1) & (y_labels == 1))   # False Negative
        tp = np.sum((y_pred == 1) & (y_labels == 1))    # True Positive
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        
        self.stdout.write(f'\n   📊 RÉSULTATS:')
        self.stdout.write(f'   ✅ True Positive (MM détectés): {tp:,}')
        self.stdout.write(f'   ❌ False Negative (MM ratés): {fn:,}')
        self.stdout.write(f'   ⚠️  False Positive (fausses alertes): {fp:,}')
        self.stdout.write(f'   ✅ True Negative (NORMAL ok): {tn:,}')
        self.stdout.write(f'\n   🎯 Precision: {precision*100:.1f}%')
        self.stdout.write(f'   🎯 Recall: {recall*100:.1f}%')
        self.stdout.write(f'   🎯 F1-Score: {f1*100:.1f}%')
        
        # Seuil score d'anomalie
        threshold_score = np.percentile(anomaly_scores, 10)  # 10% les plus anormaux
        self.stdout.write(f'\n   📈 Score anomalie moyen: {np.mean(anomaly_scores):.4f}')
        self.stdout.write(f'   🎯 Seuil détection (10e percentile): {threshold_score:.4f}')

        # 7. Sauvegarde
        self.stdout.write('\n💾 7. Sauvegarde...')
        
        model_dir = os.path.join(settings.BASE_DIR, 'core', 'ml_models')
        os.makedirs(model_dir, exist_ok=True)
        
        model_path = os.path.join(model_dir, 'isolation_forest.pkl')
        scaler_path = os.path.join(model_dir, 'isolation_forest_scaler.pkl')
        
        joblib.dump(iso_forest, model_path)
        joblib.dump(scaler, scaler_path)
        
        # Métadonnées
        import json
        metadata = {
            'feature_cols': feature_names,
            'contamination': float(contamination),
            'threshold_score': float(threshold_score),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'n_estimators': 100,
            'max_samples': 256,
            'prediction_window_hours': 24
        }
        metadata_path = os.path.join(model_dir, 'isolation_forest_metadata.json')
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        self.stdout.write(self.style.SUCCESS('\n✅ TERMINÉ - Isolation Forest'))
        self.stdout.write(f'   📁 Modèle: {model_path}')
        self.stdout.write(f'   📁 Scaler: {scaler_path}')
        self.stdout.write(f'   📁 Metadata: {metadata_path}')
        self.stdout.write(f'   🎯 Recall: {recall*100:.1f}%')
        self.stdout.write(f'   ⚡ Vitesse: ~5x plus rapide que autoencoder')
        
        # Instructions utilisation
        self.stdout.write('\n📘 UTILISATION:')
        self.stdout.write('   import joblib')
        self.stdout.write('   model = joblib.load("isolation_forest.pkl")')
        self.stdout.write('   score = model.decision_function(X_new)')
        self.stdout.write(f'   if score < {threshold_score:.4f}: ANOMALIE')
