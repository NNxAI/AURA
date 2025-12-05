"""
Script de comparaison : Modèle Linéaire vs Random Forest

Compare les performances et l'interprétabilité des deux modèles.
"""

import requests
import json
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000/api"

# Données de test (simulant différents scénarios)
test_scenarios = [
    {
        "name": "Normal - Fonctionnement optimal",
        "data": {
            "current_intensity": 24.0,
            "temperature_motor": 75.0,
            "vibration_motor": 4.5,
            "temperature_opposite": 73.0,
            "vibration_opposite": 4.2,
            "opening_flaps": 50.0
        },
        "expected": "NORMAL"
    },
    {
        "name": "Anomalie - Température élevée",
        "data": {
            "current_intensity": 25.5,
            "temperature_motor": 92.0,
            "vibration_motor": 5.0,
            "temperature_opposite": 90.0,
            "vibration_opposite": 4.8,
            "opening_flaps": 50.0
        },
        "expected": "ANOMALY"
    },
    {
        "name": "Anomalie - Vibrations excessives",
        "data": {
            "current_intensity": 24.5,
            "temperature_motor": 78.0,
            "vibration_motor": 7.5,
            "temperature_opposite": 76.0,
            "vibration_opposite": 7.2,
            "opening_flaps": 50.0
        },
        "expected": "ANOMALY"
    },
    {
        "name": "Anomalie - Ampérage en hausse",
        "data": {
            "current_intensity": 27.0,
            "temperature_motor": 82.0,
            "vibration_motor": 5.8,
            "temperature_opposite": 80.0,
            "vibration_opposite": 5.5,
            "opening_flaps": 45.0
        },
        "expected": "ANOMALY"
    },
    {
        "name": "Machine arrêtée",
        "data": {
            "current_intensity": 0.0,
            "temperature_motor": 25.0,
            "vibration_motor": 0.0,
            "temperature_opposite": 25.0,
            "vibration_opposite": 0.0,
            "opening_flaps": 0.0
        },
        "expected": "OFFLINE"
    }
]

def test_model(endpoint, scenario):
    """Teste un modèle avec un scénario donné."""
    try:
        response = requests.post(
            f"{BASE_URL}/{endpoint}/",
            json=scenario["data"],
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": f"HTTP {response.status_code}", "details": response.text}
    except Exception as e:
        return {"error": str(e)}

def print_comparison(scenario, rf_result, linear_result):
    """Affiche une comparaison claire des deux modèles."""
    print(f"\n{'='*80}")
    print(f"📊 SCÉNARIO: {scenario['name']}")
    print(f"{'='*80}")
    
    print(f"\n🎯 RÉSULTAT ATTENDU: {scenario['expected']}")
    
    # Random Forest
    print(f"\n🌳 RANDOM FOREST:")
    if "error" in rf_result:
        print(f"   ❌ Erreur: {rf_result['error']}")
    else:
        print(f"   Status: {rf_result.get('status', 'N/A')}")
        print(f"   Type: {rf_result.get('type_detail', 'N/A')}")
        print(f"   Confiance: {rf_result.get('confidence', 'N/A')}")
        if rf_result.get('status') == scenario['expected']:
            print(f"   ✅ Prédiction correcte")
        else:
            print(f"   ❌ Prédiction incorrecte")
    
    # Modèle Linéaire
    print(f"\n📐 MODÈLE LINÉAIRE:")
    if "error" in linear_result:
        print(f"   ❌ Erreur: {linear_result['error']}")
    else:
        print(f"   Status: {linear_result.get('status', 'N/A')}")
        print(f"   Type: {linear_result.get('type_detail', 'N/A')}")
        print(f"   Confiance: {linear_result.get('confidence', 'N/A')}")
        print(f"   Probabilité MM: {linear_result.get('probability_MM', 'N/A')}")
        
        if linear_result.get('status') == scenario['expected']:
            print(f"   ✅ Prédiction correcte")
        else:
            print(f"   ❌ Prédiction incorrecte")
        
        # Afficher l'équation linéaire
        if "linear_equation" in linear_result:
            print(f"\n   📝 Équation: {linear_result['linear_equation'][:100]}...")
        
        # Top 3 features importantes
        if "top_features" in linear_result and len(linear_result['top_features']) > 0:
            print(f"\n   🔝 Top 3 features importantes:")
            for i, feat in enumerate(linear_result['top_features'][:3], 1):
                print(f"      {i}. {feat['feature']:30s} : coef={feat['coefficient']:+.4f}, contrib={feat['contribution']:+.4f}")
        
        # Interprétation
        if "interpretation" in linear_result:
            interp = linear_result['interpretation']
            print(f"\n   💡 Interprétation:")
            print(f"      {interp.get('explanation', 'N/A')}")

def main():
    print(f"\n{'#'*80}")
    print(f"# COMPARAISON MODÈLES: Random Forest vs Régression Logistique")
    print(f"# Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'#'*80}")
    
    results = []
    
    for scenario in test_scenarios:
        print(f"\n⏳ Test en cours: {scenario['name']}...")
        
        # Tester Random Forest
        rf_result = test_model("predict", scenario)
        
        # Tester Modèle Linéaire
        linear_result = test_model("predict-linear", scenario)
        
        # Afficher la comparaison
        print_comparison(scenario, rf_result, linear_result)
        
        # Stocker les résultats
        results.append({
            "scenario": scenario['name'],
            "expected": scenario['expected'],
            "rf_prediction": rf_result.get('status', 'ERROR'),
            "linear_prediction": linear_result.get('status', 'ERROR'),
            "rf_confidence": rf_result.get('confidence', 'N/A'),
            "linear_confidence": linear_result.get('confidence', 'N/A'),
            "linear_prob_mm": linear_result.get('probability_MM', 'N/A')
        })
    
    # Résumé final
    print(f"\n\n{'='*80}")
    print(f"📊 RÉSUMÉ COMPARATIF")
    print(f"{'='*80}")
    
    rf_correct = sum(1 for r in results if r['rf_prediction'] == r['expected'])
    linear_correct = sum(1 for r in results if r['linear_prediction'] == r['expected'])
    total = len(results)
    
    print(f"\n🌳 Random Forest:")
    print(f"   Prédictions correctes: {rf_correct}/{total} ({rf_correct/total*100:.1f}%)")
    
    print(f"\n📐 Modèle Linéaire:")
    print(f"   Prédictions correctes: {linear_correct}/{total} ({linear_correct/total*100:.1f}%)")
    
    print(f"\n🏆 GAGNANT:")
    if rf_correct > linear_correct:
        print(f"   🌳 Random Forest (+{rf_correct - linear_correct} prédictions)")
    elif linear_correct > rf_correct:
        print(f"   📐 Modèle Linéaire (+{linear_correct - rf_correct} prédictions)")
    else:
        print(f"   🤝 Égalité parfaite!")
    
    print(f"\n💡 RECOMMANDATION:")
    print(f"   - Random Forest : Pour la PRODUCTION (précision maximale)")
    print(f"   - Modèle Linéaire : Pour l'ANALYSE (interprétabilité)")
    print(f"   - Utilisez les deux en parallèle pour le meilleur des deux mondes!")
    
    # Sauvegarder les résultats
    output_file = f"comparison_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Résultats sauvegardés dans: {output_file}")
    print(f"\n{'#'*80}\n")

if __name__ == "__main__":
    main()
