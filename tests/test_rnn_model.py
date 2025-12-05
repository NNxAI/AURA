"""
Script de test pour le modèle RNN/LSTM
"""

import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend_maintenance'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.utils.rnn_predictor import get_rnn_predictor
from core.models import SensorData
import pandas as pd

def test_rnn_loading():
    """Test 1: Vérifier que le modèle se charge correctement."""
    print("=" * 60)
    print("TEST 1: Chargement du modèle RNN")
    print("=" * 60)
    
    predictor = get_rnn_predictor()
    
    if predictor.is_loaded:
        print("✅ Modèle RNN chargé avec succès!")
        print(f"   - Séquence length: {predictor.metadata['sequence_length']}")
        print(f"   - Features: {predictor.metadata['n_features']}")
        print(f"   - Classes: {predictor.metadata['classes']}")
        return True
    else:
        print("❌ Échec du chargement du modèle RNN")
        print("   Assurez-vous d'avoir exécuté: python manage.py train_rnn")
        return False

def test_feature_preparation():
    """Test 2: Vérifier la préparation des features."""
    print("\n" + "=" * 60)
    print("TEST 2: Préparation des features")
    print("=" * 60)
    
    predictor = get_rnn_predictor()
    
    if not predictor.is_loaded:
        print("❌ Modèle non chargé, test ignoré")
        return False
    
    # Données capteurs de test
    sensor_data = {
        'current_intensity': 28.5,
        'temperature_motor': 75.0,
        'temperature_opposite': 73.2,
        'vibration_motor': 4.2,
        'vibration_opposite': 3.8,
        'opening_flaps': 85.0
    }
    
    # Récupérer l'historique
    base_cols = [
        'current_intensity', 'temperature_motor', 'temperature_opposite',
        'vibration_motor', 'vibration_opposite', 'opening_flaps'
    ]
    
    historical_qs = SensorData.objects.all().order_by('-timestamp')[:200].values('timestamp', *base_cols)
    historical_df = pd.DataFrame(list(historical_qs))
    
    if historical_df.empty:
        print("⚠️  Pas de données historiques dans la base")
        print("   Exécutez: python manage.py ingest_full_data")
        return False
    
    historical_df = historical_df.sort_values('timestamp')
    
    # Préparer les features
    features, warnings = predictor.prepare_features(sensor_data, historical_df)
    
    if features is not None:
        print(f"✅ Features préparées avec succès!")
        print(f"   - Nombre de features: {len(features)}")
        print(f"   - Shape: {features.shape}")
        if warnings:
            print(f"   - Warnings: {len(warnings)}")
            for w in warnings[:3]:
                print(f"     • {w}")
        return True
    else:
        print("❌ Échec de la préparation des features")
        if warnings:
            for w in warnings:
                print(f"   • {w}")
        return False

def test_prediction():
    """Test 3: Faire une prédiction complète."""
    print("\n" + "=" * 60)
    print("TEST 3: Prédiction RNN")
    print("=" * 60)
    
    predictor = get_rnn_predictor()
    
    if not predictor.is_loaded:
        print("❌ Modèle non chargé, test ignoré")
        return False
    
    # Données capteurs NORMALES
    normal_data = {
        'current_intensity': 28.5,
        'temperature_motor': 75.0,
        'temperature_opposite': 73.2,
        'vibration_motor': 4.2,
        'vibration_opposite': 3.8,
        'opening_flaps': 85.0
    }
    
    # Données capteurs ANORMALES (vibration élevée)
    anomaly_data = {
        'current_intensity': 32.0,
        'temperature_motor': 85.0,
        'temperature_opposite': 83.0,
        'vibration_motor': 8.5,  # TRÈS ÉLEVÉ
        'vibration_opposite': 7.2,  # TRÈS ÉLEVÉ
        'opening_flaps': 85.0
    }
    
    # Récupérer l'historique
    base_cols = [
        'current_intensity', 'temperature_motor', 'temperature_opposite',
        'vibration_motor', 'vibration_opposite', 'opening_flaps'
    ]
    
    historical_qs = SensorData.objects.all().order_by('-timestamp')[:200].values('timestamp', *base_cols)
    historical_df = pd.DataFrame(list(historical_qs))
    
    if historical_df.empty:
        print("⚠️  Pas de données historiques dans la base")
        return False
    
    historical_df = historical_df.sort_values('timestamp')
    
    # Test 1: Données normales
    print("\n🔹 Test avec données NORMALES:")
    result = predictor.predict(normal_data, historical_df)
    
    if result.get('status') == 'WAITING':
        print(f"   ⏳ {result.get('message')}")
        print("   Note: Le modèle nécessite 10 lectures pour faire une prédiction")
    elif result.get('status') == 'ERROR':
        print(f"   ❌ Erreur: {result.get('error')}")
        return False
    else:
        print(f"   ✅ Statut prédit: {result['status']}")
        print(f"   📊 Confiance: {result['confidence']:.1f}%")
        print(f"   📈 Probabilités:")
        for cls, prob in result.get('probabilities', {}).items():
            print(f"      • {cls}: {prob:.1f}%")
    
    # Test 2: Données anormales
    print("\n🔹 Test avec données ANORMALES (vibration élevée):")
    predictor.reset_buffer()  # Reset pour test indépendant
    result = predictor.predict(anomaly_data, historical_df)
    
    if result.get('status') == 'WAITING':
        print(f"   ⏳ {result.get('message')}")
    elif result.get('status') == 'ERROR':
        print(f"   ❌ Erreur: {result.get('error')}")
        return False
    else:
        print(f"   ✅ Statut prédit: {result['status']}")
        print(f"   📊 Confiance: {result['confidence']:.1f}%")
        print(f"   📈 Probabilités:")
        for cls, prob in result.get('probabilities', {}).items():
            print(f"      • {cls}: {prob:.1f}%")
    
    return True

def test_buffer_management():
    """Test 4: Vérifier la gestion du buffer de séquences."""
    print("\n" + "=" * 60)
    print("TEST 4: Gestion du buffer de séquences")
    print("=" * 60)
    
    predictor = get_rnn_predictor()
    
    if not predictor.is_loaded:
        print("❌ Modèle non chargé, test ignoré")
        return False
    
    # Reset buffer
    predictor.reset_buffer()
    initial_size = len(predictor.sequence_buffer)
    print(f"   Buffer initial: {initial_size} éléments")
    
    # Récupérer l'historique
    base_cols = [
        'current_intensity', 'temperature_motor', 'temperature_opposite',
        'vibration_motor', 'vibration_opposite', 'opening_flaps'
    ]
    
    historical_qs = SensorData.objects.all().order_by('-timestamp')[:200].values('timestamp', *base_cols)
    historical_df = pd.DataFrame(list(historical_qs))
    
    if historical_df.empty:
        print("⚠️  Pas de données historiques")
        return False
    
    historical_df = historical_df.sort_values('timestamp')
    
    # Simuler 15 lectures
    sensor_data = {
        'current_intensity': 28.5,
        'temperature_motor': 75.0,
        'temperature_opposite': 73.2,
        'vibration_motor': 4.2,
        'vibration_opposite': 3.8,
        'opening_flaps': 85.0
    }
    
    for i in range(15):
        result = predictor.predict(sensor_data, historical_df)
        buffer_size = len(predictor.sequence_buffer)
        max_size = predictor.metadata['sequence_length']
        
        if result.get('status') == 'WAITING':
            print(f"   Lecture {i+1}: Buffer = {buffer_size}/{max_size} (WAITING)")
        else:
            print(f"   Lecture {i+1}: Buffer = {buffer_size}/{max_size} (PRÉDICTION)")
            if i >= max_size - 1:  # Devrait faire des prédictions maintenant
                print(f"      → Statut: {result['status']} ({result['confidence']:.1f}%)")
    
    # Vérifier que le buffer ne dépasse pas la taille max
    final_size = len(predictor.sequence_buffer)
    max_size = predictor.metadata['sequence_length']
    
    if final_size <= max_size:
        print(f"\n✅ Buffer géré correctement (taille finale: {final_size}/{max_size})")
        return True
    else:
        print(f"\n❌ Buffer trop grand (taille finale: {final_size}/{max_size})")
        return False

def run_all_tests():
    """Exécute tous les tests."""
    print("\n" + "=" * 60)
    print("TESTS DU MODÈLE RNN/LSTM")
    print("=" * 60 + "\n")
    
    results = []
    
    # Test 1
    results.append(("Chargement du modèle", test_rnn_loading()))
    
    # Test 2 (seulement si Test 1 réussi)
    if results[0][1]:
        results.append(("Préparation des features", test_feature_preparation()))
        results.append(("Prédiction RNN", test_prediction()))
        results.append(("Gestion du buffer", test_buffer_management()))
    
    # Résumé
    print("\n" + "=" * 60)
    print("RÉSUMÉ DES TESTS")
    print("=" * 60)
    
    for name, success in results:
        status = "✅ RÉUSSI" if success else "❌ ÉCHOUÉ"
        print(f"{status} - {name}")
    
    total = len(results)
    passed = sum(1 for _, success in results if success)
    
    print(f"\nRésultat: {passed}/{total} tests réussis")
    
    if passed == total:
        print("\n🎉 Tous les tests sont passés!")
        print("\nVous pouvez maintenant utiliser l'API RNN:")
        print("   POST http://localhost:8000/api/predict-rnn/")
    else:
        print("\n⚠️  Certains tests ont échoué")
        print("\nActions recommandées:")
        if not results[0][1]:
            print("   1. Exécuter: python manage.py train_rnn")
        print("   2. Vérifier que TensorFlow est installé: pip install tensorflow")
        print("   3. Vérifier que les données sont ingérées: python manage.py ingest_full_data")

if __name__ == '__main__':
    run_all_tests()
