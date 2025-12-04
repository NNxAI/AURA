"""
Script de test pour visualiser les prédictions du modèle Ensemble
"""
import os
import sys
import django
import joblib
import json
import numpy as np
import pandas as pd

# Setup Django
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend_maintenance'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models import SensorData, FailureEvent, NewFailureEvent
from core.utils.data_cleaning import SensorDataCleaner, StratifiedTemporalSplitter
from sklearn.metrics import confusion_matrix, classification_report

try:
    from tensorflow import keras
    KERAS_AVAILABLE = True
except ImportError:
    KERAS_AVAILABLE = False
    print("⚠️ TensorFlow non disponible")

def add_drift_features(df, base_cols):
    """Calcul des features de dérive"""
    for col in base_cols:
        df[f'{col}_diff'] = df[col].diff()
        df[f'{col}_short'] = df[col].rolling(window=6, min_periods=1).mean()
    return df.dropna()

def main():
    print("="*70)
    print("TEST DU MODÈLE ENSEMBLE - ANALYSE DÉTAILLÉE DES PRÉDICTIONS")
    print("="*70)
    
    # Chemins
    model_dir = os.path.join('backend_maintenance', 'core', 'ml_models')
    
    # Vérifier existence des fichiers
    required_files = [
        'ensemble_encoder.keras',
        'ensemble_autoencoder.keras',
        'ensemble_random_forest.pkl',
        'ensemble_scaler.pkl',
        'ensemble_label_encoder.pkl',
        'ensemble_metadata.json'
    ]
    
    for f in required_files:
        path = os.path.join(model_dir, f)
        if not os.path.exists(path):
            print(f"❌ Fichier manquant: {f}")
            return
    
    print("\n✅ Tous les fichiers du modèle sont présents\n")
    
    # Charger les modèles
    print("📦 Chargement des modèles...")
    
    if not KERAS_AVAILABLE:
        print("❌ TensorFlow requis")
        return
    
    encoder = keras.models.load_model(os.path.join(model_dir, 'ensemble_encoder.keras'))
    autoencoder = keras.models.load_model(os.path.join(model_dir, 'ensemble_autoencoder.keras'))
    rf_model = joblib.load(os.path.join(model_dir, 'ensemble_random_forest.pkl'))
    scaler = joblib.load(os.path.join(model_dir, 'ensemble_scaler.pkl'))
    le = joblib.load(os.path.join(model_dir, 'ensemble_label_encoder.pkl'))
    
    with open(os.path.join(model_dir, 'ensemble_metadata.json'), 'r') as f:
        metadata = json.load(f)
    
    print(f"   ✅ Encoder: {encoder.input_shape} -> {encoder.output_shape}")
    print(f"   ✅ Random Forest: {rf_model.n_estimators} arbres")
    print(f"   ✅ Features: {metadata['n_features_ensemble']}")
    print(f"   ✅ Recall MM (entraînement): {metadata['mm_recall']:.1f}%")
    
    # Configuration
    base_cols = [
        'current_intensity',
        'temperature_motor',
        'temperature_opposite',
        'vibration_motor',
        'vibration_opposite',
        'opening_flaps',
    ]
    
    # Charger données
    print("\n📊 Chargement des données...")
    qs = SensorData.objects.all().order_by('timestamp')
    data = list(qs.values('timestamp', *base_cols))
    
    if len(data) < 1000:
        print("❌ Données insuffisantes")
        return
    
    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Nettoyage
    cleaner = SensorDataCleaner()
    df = cleaner.clean_sensor_data(df)
    
    print(f"   ✅ {len(df):,} lignes chargées")
    
    # Étiquetage
    print("\n🏷️  Étiquetage des pannes...")
    df['status'] = 'NORMAL'
    
    historical_failures = FailureEvent.objects.filter(failure_type='MM')
    new_failures = NewFailureEvent.objects.filter(failure_type='MM')
    all_failures = list(historical_failures) + list(new_failures)
    
    PREDICTION_WINDOW = pd.Timedelta(hours=24)
    
    for failure in all_failures:
        start = failure.start_time
        end = failure.end_time if failure.end_time else pd.Timestamp.now(tz=start.tzinfo)
        danger_start = start - PREDICTION_WINDOW
        danger_end = end
        mask_danger = (df['timestamp'] >= danger_start) & (df['timestamp'] <= danger_end)
        df.loc[mask_danger, 'status'] = 'MM'
    
    mm_total = (df['status'] == 'MM').sum()
    normal_total = (df['status'] == 'NORMAL').sum()
    print(f"   ✅ MM: {mm_total:,} | NORMAL: {normal_total:,}")
    
    # Split
    print("\n✂️  Split Temporal (75/25)...")
    splitter = StratifiedTemporalSplitter(train_ratio=0.75, n_temporal_blocks=4, sampling_rate=0.9)
    train_df, test_df = splitter.split(df)
    
    cutoff_date = test_df['timestamp'].min()
    print(f"   📅 Date coupure: {cutoff_date}")
    
    mm_train = (train_df['status'] == 'MM').sum()
    mm_test = (test_df['status'] == 'MM').sum()
    print(f"   → Train: {len(train_df):,} ({mm_train:,} MM = {mm_train/len(train_df)*100:.1f}%)")
    print(f"   → Test: {len(test_df):,} ({mm_test:,} MM = {mm_test/len(test_df)*100:.1f}%)")
    
    if mm_test == 0:
        print("\n⚠️  ATTENTION: Aucune panne MM dans le test set!")
        print("   Le modèle ne peut pas être évalué correctement.")
        return
    
    # Feature Engineering
    print("\n⚙️  Feature Engineering...")
    train_df = add_drift_features(train_df.copy(), base_cols)
    test_df = add_drift_features(test_df.copy(), base_cols)
    
    feature_cols = metadata['feature_cols']
    
    X_train = train_df[feature_cols]
    y_train = train_df['status']
    X_test = test_df[feature_cols]
    y_test = test_df['status']
    
    # Encodage
    y_train_enc = le.transform(y_train)
    y_test_enc = le.transform(y_test)
    
    # Scaling
    X_train_scaled = scaler.transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Features Autoencoder
    print("\n🧠 Extraction features Autoencoder...")
    latent_test = encoder.predict(X_test_scaled, verbose=0)
    reconstructed_test = autoencoder.predict(X_test_scaled, verbose=0)
    recon_error_test = np.mean(np.square(X_test_scaled - reconstructed_test), axis=1).reshape(-1, 1)
    
    # Fusion
    X_test_ensemble = np.hstack([X_test_scaled, latent_test, recon_error_test])
    
    print(f"   ✅ Features ensemble: {X_test_ensemble.shape[1]}")
    
    # PRÉDICTION
    print("\n🎯 PRÉDICTION SUR TEST SET...")
    y_pred = rf_model.predict(X_test_ensemble)
    y_pred_proba = rf_model.predict_proba(X_test_ensemble)
    
    # Rapport de classification
    print("\n" + "="*70)
    print("RAPPORT DE CLASSIFICATION")
    print("="*70)
    report = classification_report(y_test_enc, y_pred, target_names=le.classes_, zero_division=0)
    print(report)
    
    # Matrice de confusion
    print("\n" + "="*70)
    print("MATRICE DE CONFUSION")
    print("="*70)
    cm = confusion_matrix(y_test_enc, y_pred)
    print(f"\n                Prédit NORMAL    Prédit MM")
    print(f"Réel NORMAL     {cm[0][0]:10d}    {cm[0][1]:10d}")
    print(f"Réel MM         {cm[1][0]:10d}    {cm[1][1]:10d}")
    
    # Analyse détaillée MM
    mm_idx = le.transform(['MM'])[0]
    mm_real = np.sum(y_test_enc == mm_idx)
    mm_pred = np.sum(y_pred == mm_idx)
    mm_correct = np.sum((y_test_enc == mm_idx) & (y_pred == mm_idx))
    
    print("\n" + "="*70)
    print("ANALYSE DÉTAILLÉE - PANNES MM")
    print("="*70)
    print(f"Pannes MM réelles dans test:     {mm_real:,}")
    print(f"Pannes MM prédites:              {mm_pred:,}")
    print(f"Pannes MM correctement prédites: {mm_correct:,}")
    print(f"\n📊 RECALL MM (Sensibilité):      {mm_correct/mm_real*100:.2f}%")
    print(f"📊 PRECISION MM:                 {mm_correct/mm_pred*100:.2f}% (si mm_pred > 0)")
    
    # Analyse des erreurs
    print("\n" + "="*70)
    print("ANALYSE DES ERREURS")
    print("="*70)
    
    # False Negatives (MM manquées)
    fn_mask = (y_test_enc == mm_idx) & (y_pred != mm_idx)
    fn_count = np.sum(fn_mask)
    print(f"\n❌ False Negatives (MM non détectées): {fn_count:,}")
    
    if fn_count > 0:
        fn_indices = np.where(fn_mask)[0][:5]  # 5 premiers exemples
        print("\n   Exemples de MM manquées (5 premiers):")
        for idx in fn_indices:
            confidence_normal = y_pred_proba[idx][0] * 100
            print(f"   - Index {idx}: Confiance NORMAL = {confidence_normal:.1f}%")
    
    # False Positives (Fausses alarmes)
    fp_mask = (y_test_enc != mm_idx) & (y_pred == mm_idx)
    fp_count = np.sum(fp_mask)
    print(f"\n⚠️  False Positives (Fausses alarmes): {fp_count:,}")
    
    # Statistiques de confiance
    print("\n" + "="*70)
    print("STATISTIQUES DE CONFIANCE")
    print("="*70)
    
    mm_proba = y_pred_proba[:, mm_idx]
    mm_real_mask = y_test_enc == mm_idx
    
    print(f"\nConfiance moyenne sur vraies pannes MM:    {mm_proba[mm_real_mask].mean()*100:.2f}%")
    print(f"Confiance moyenne sur NORMAL:              {mm_proba[~mm_real_mask].mean()*100:.2f}%")
    print(f"Confiance max sur MM réelles:              {mm_proba[mm_real_mask].max()*100:.2f}%")
    print(f"Confiance min sur MM réelles:              {mm_proba[mm_real_mask].min()*100:.2f}%")
    
    # Recommandations
    print("\n" + "="*70)
    print("RECOMMANDATIONS POUR AMÉLIORATION")
    print("="*70)
    
    recall_mm = mm_correct/mm_real*100
    
    if recall_mm < 50:
        print("\n🔴 RECALL TRÈS FAIBLE (<50%)")
        print("   Solutions:")
        print("   1. Augmenter class_weight MM (actuellement x5, essayer x7 ou x10)")
        print("   2. Augmenter ratio SMOTE (actuellement 3:1, essayer 4:1 ou 5:1)")
        print("   3. Augmenter n_estimators (actuellement 500, essayer 800)")
        print("   4. Réduire max_depth pour éviter overfitting")
        print("   5. Ajouter plus de features temporelles (rolling mean, std)")
    elif recall_mm < 70:
        print("\n🟡 RECALL MOYEN (50-70%)")
        print("   Solutions:")
        print("   1. Fine-tuner class_weight MM")
        print("   2. Ajuster threshold de décision")
        print("   3. Analyser features les plus importantes")
    elif recall_mm < 90:
        print("\n🟢 BON RECALL (70-90%)")
        print("   Continuer l'optimisation pour atteindre >90%")
    else:
        print("\n🟢 EXCELLENT RECALL (>90%)")
        print("   Modèle performant!")
    
    print("\n" + "="*70)
    print("FIN DE L'ANALYSE")
    print("="*70)

if __name__ == '__main__':
    main()
