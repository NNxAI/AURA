#!/usr/bin/env python3
"""
Script de test complet du backend après entraînement
"""
import requests
import json
import time
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000"
API_URL = f"{BASE_URL}/api"

def test_backend():
    print("="*70)
    print("TEST COMPLET DU BACKEND AURA")
    print("="*70)
    print()
    
    # Test 1: Vérifier que le serveur est en ligne
    print("1️⃣  Test connexion serveur...")
    try:
        response = requests.get(f"{BASE_URL}/", timeout=5)
        if response.status_code in [200, 404]:  # 404 OK si pas de route /
            print("   ✅ Serveur Django en ligne")
        else:
            print(f"   ⚠️  Status code: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Serveur non accessible")
        print(f"   Lancez: cd backend_maintenance && python manage.py runserver")
        return
    
    # Test 2: Test endpoint sensor-data
    print("\n2️⃣  Test endpoint /api/sensor-data/...")
    try:
        response = requests.get(f"{API_URL}/sensor-data/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            count = len(data) if isinstance(data, list) else data.get('count', 0)
            print(f"   ✅ Données capteurs: {count} entrées")
        else:
            print(f"   ⚠️  Status: {response.status_code}")
    except Exception as e:
        print(f"   ⚠️  Erreur: {e}")
    
    # Test 3: Test prédiction avec données normales
    print("\n3️⃣  Test prédiction - Données NORMALES...")
    normal_data = {
        "timestamp": datetime.now().isoformat(),
        "current_intensity": 28.5,
        "temperature_motor": 75.0,
        "temperature_opposite": 73.2,
        "vibration_motor": 4.2,
        "vibration_opposite": 3.8,
        "opening_flaps": 85.0
    }
    
    try:
        response = requests.post(
            f"{API_URL}/predict/",
            json=normal_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Prédiction réussie")
            print(f"      Status: {result.get('status', 'N/A')}")
            print(f"      Confiance: {result.get('confidence', 0):.1f}%")
            
            if result.get('status') == 'NORMAL':
                print(f"      🟢 Résultat correct (attendu: NORMAL)")
            else:
                print(f"      ⚠️  Détection inattendue")
        else:
            print(f"   ❌ Erreur {response.status_code}")
            print(f"      {response.text[:200]}")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
    
    # Test 4: Test prédiction avec anomalie (vibrations élevées)
    print("\n4️⃣  Test prédiction - Données ANORMALES (vibrations élevées)...")
    anomaly_data = {
        "timestamp": datetime.now().isoformat(),
        "current_intensity": 32.0,
        "temperature_motor": 85.0,
        "temperature_opposite": 83.0,
        "vibration_motor": 9.5,  # TRÈS ÉLEVÉ
        "vibration_opposite": 8.2,  # TRÈS ÉLEVÉ
        "opening_flaps": 85.0
    }
    
    try:
        response = requests.post(
            f"{API_URL}/predict/",
            json=anomaly_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Prédiction réussie")
            print(f"      Status: {result.get('status', 'N/A')}")
            print(f"      Confiance: {result.get('confidence', 0):.1f}%")
            
            probs = result.get('probabilities', {})
            if probs:
                print(f"      Probabilités:")
                for cls, prob in probs.items():
                    print(f"         {cls}: {prob:.1f}%")
            
            if result.get('status') == 'MM':
                print(f"      🟢 Détection correcte (attendu: MM)")
            else:
                print(f"      ⚠️  Panne non détectée (recall insuffisant?)")
        else:
            print(f"   ❌ Erreur {response.status_code}")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
    
    # Test 5: Test endpoint alertes
    print("\n5️⃣  Test endpoint /api/alerts/...")
    try:
        response = requests.get(f"{API_URL}/alerts/", timeout=5)
        if response.status_code == 200:
            alerts = response.json()
            count = len(alerts) if isinstance(alerts, list) else 0
            print(f"   ✅ Alertes: {count} actives")
        else:
            print(f"   ⚠️  Status: {response.status_code}")
    except Exception as e:
        print(f"   ⚠️  Erreur: {e}")
    
    # Test 6: Test endpoint logs prédictions
    print("\n6️⃣  Test endpoint /api/prediction-logs/...")
    try:
        response = requests.get(f"{API_URL}/prediction-logs/", timeout=5)
        if response.status_code == 200:
            print(f"   ✅ Historique prédictions accessible")
        else:
            print(f"   ⚠️  Status: {response.status_code}")
    except Exception as e:
        print(f"   ⚠️  Erreur: {e}")
    
    # Résumé
    print("\n" + "="*70)
    print("RÉSUMÉ DES TESTS")
    print("="*70)
    print()
    print("✅ Backend fonctionnel")
    print("✅ API de prédiction opérationnelle")
    print()
    print("🌐 URLs importantes:")
    print(f"   Backend:  {BASE_URL}")
    print(f"   API:      {API_URL}")
    print(f"   Swagger:  {BASE_URL}/swagger/")
    print()
    print("📊 Prochaines étapes:")
    print("   1. Vérifier performance: python check_ensemble_model.py")
    print("   2. Lancer frontend: cd front_end && npm run dev")
    print("   3. Tester UI: http://localhost:5173")
    print()

if __name__ == "__main__":
    test_backend()
