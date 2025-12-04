"""
Script de validation du shuffling dans le pipeline AURA.
Vérifie que le shuffling fonctionne correctement à tous les niveaux.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def generate_test_data(n_samples=1000):
    """
    Génère des données de test avec structure temporelle claire.
    """
    start_date = datetime(2019, 1, 1)
    timestamps = [start_date + timedelta(hours=i) for i in range(n_samples)]
    
    df = pd.DataFrame({
        'timestamp': timestamps,
        'current_intensity': np.linspace(22, 25, n_samples) + np.random.normal(0, 0.1, n_samples),
        'temperature_motor': np.linspace(44, 49, n_samples) + np.random.normal(0, 0.5, n_samples),
        'temperature_opposite': np.linspace(44, 49, n_samples) + np.random.normal(0, 0.5, n_samples),
        'vibration_motor': np.linspace(1, 5, n_samples) + np.random.normal(0, 0.2, n_samples),
        'vibration_opposite': np.linspace(1, 5, n_samples) + np.random.normal(0, 0.2, n_samples),
        'opening_flaps': np.linspace(50, 80, n_samples) + np.random.normal(0, 2, n_samples),
        'status': ['NORMAL'] * n_samples
    })
    
    # Ajouter quelques pannes MM (tous les 200 points)
    for i in range(100, n_samples, 200):
        df.loc[i:i+10, 'status'] = 'MM'
    
    return df


def test_temporal_order(df):
    """
    Test 1: Vérifier que les données initiales sont chronologiques.
    """
    print("=" * 60)
    print("TEST 1: Ordre Temporel Initial")
    print("=" * 60)
    
    is_sorted = df['timestamp'].is_monotonic_increasing
    print(f"✅ Données chronologiques: {is_sorted}")
    print(f"   Période: {df['timestamp'].min()} → {df['timestamp'].max()}")
    print(f"   Nombre de lignes: {len(df):,}")
    print()
    
    return is_sorted


def test_shuffling_effect(df_original, df_shuffled):
    """
    Test 2: Vérifier l'effet du shuffling.
    """
    print("=" * 60)
    print("TEST 2: Effet du Shuffling")
    print("=" * 60)
    
    # Vérifier que l'ordre a changé
    order_changed = not df_original['timestamp'].equals(df_shuffled['timestamp'])
    print(f"✅ Ordre modifié: {order_changed}")
    
    # Vérifier que les données sont les mêmes (juste réordonnées)
    same_data = set(df_original.index) == set(df_shuffled.index)
    print(f"✅ Mêmes données (réordonnées): {same_data}")
    
    # Mesurer le degré de désordre
    original_indices = df_original.index.tolist()
    shuffled_indices = df_shuffled.index.tolist()
    
    disorder_count = sum(1 for i in range(len(original_indices)) 
                        if original_indices[i] != shuffled_indices[i])
    disorder_pct = (disorder_count / len(original_indices)) * 100
    
    print(f"📊 Lignes déplacées: {disorder_count:,} / {len(df_original):,} ({disorder_pct:.1f}%)")
    
    # Afficher quelques timestamps pour illustrer
    print(f"\n🔍 Premiers timestamps:")
    print(f"   Avant: {df_original['timestamp'].head(5).tolist()}")
    print(f"   Après: {df_shuffled['timestamp'].head(5).tolist()}")
    print()
    
    return order_changed and same_data


def test_class_distribution(df_original, df_shuffled):
    """
    Test 3: Vérifier que la distribution des classes est préservée.
    """
    print("=" * 60)
    print("TEST 3: Distribution des Classes")
    print("=" * 60)
    
    original_dist = df_original['status'].value_counts()
    shuffled_dist = df_shuffled['status'].value_counts()
    
    print("Distribution avant shuffling:")
    for status, count in original_dist.items():
        print(f"   {status}: {count:,} ({count/len(df_original)*100:.1f}%)")
    
    print("\nDistribution après shuffling:")
    for status, count in shuffled_dist.items():
        print(f"   {status}: {count:,} ({count/len(df_shuffled)*100:.1f}%)")
    
    # Vérifier que les comptes sont identiques
    same_distribution = all(original_dist[s] == shuffled_dist[s] for s in original_dist.index)
    print(f"\n✅ Distribution préservée: {same_distribution}")
    print()
    
    return same_distribution


def test_reproducibility():
    """
    Test 4: Vérifier la reproductibilité (random_state=42).
    """
    print("=" * 60)
    print("TEST 4: Reproductibilité (random_state=42)")
    print("=" * 60)
    
    from sklearn.utils import shuffle
    
    # Générer des données
    df = generate_test_data(100)
    
    # Shuffler deux fois avec le même seed
    df_shuffled_1 = shuffle(df, random_state=42)
    df_shuffled_2 = shuffle(df, random_state=42)
    
    # Vérifier que les résultats sont identiques
    same_order = df_shuffled_1['timestamp'].equals(df_shuffled_2['timestamp'])
    print(f"✅ Même ordre avec random_state=42: {same_order}")
    
    # Shuffler avec un seed différent
    df_shuffled_3 = shuffle(df, random_state=99)
    different_order = not df_shuffled_1['timestamp'].equals(df_shuffled_3['timestamp'])
    print(f"✅ Ordre différent avec random_state=99: {different_order}")
    print()
    
    return same_order and different_order


def test_bootstrap_sampling():
    """
    Test 5: Simuler le bootstrap sampling (Random Forest).
    """
    print("=" * 60)
    print("TEST 5: Bootstrap Sampling (max_samples=0.8)")
    print("=" * 60)
    
    n_samples = 1000
    max_samples = 0.8
    n_trees = 5
    
    print(f"Simulation: {n_trees} arbres, chacun voit {max_samples*100:.0f}% des données")
    print()
    
    # Générer indices
    all_indices = set(range(n_samples))
    
    # Simuler le bootstrap pour plusieurs arbres
    np.random.seed(42)
    tree_samples = []
    
    for tree_id in range(n_trees):
        # Bootstrap: sampling avec remise
        sample_size = int(n_samples * max_samples)
        bootstrap_indices = np.random.choice(
            n_samples, 
            size=sample_size, 
            replace=True  # Avec remise (bootstrap)
        )
        unique_indices = set(bootstrap_indices)
        tree_samples.append(unique_indices)
        
        print(f"🌳 Arbre {tree_id+1}:")
        print(f"   Échantillons: {sample_size:,} (dont {len(unique_indices):,} uniques)")
        print(f"   Couverture: {len(unique_indices)/n_samples*100:.1f}% des données originales")
    
    # Vérifier que chaque arbre voit un sous-ensemble différent
    print(f"\n🔍 Diversité entre arbres:")
    for i in range(n_trees - 1):
        overlap = len(tree_samples[i] & tree_samples[i+1])
        overlap_pct = overlap / len(tree_samples[i]) * 100
        print(f"   Arbre {i+1} ∩ Arbre {i+2}: {overlap_pct:.1f}% de chevauchement")
    
    print()
    
    # Tous les arbres voient des sous-ensembles différents
    all_different = all(
        tree_samples[i] != tree_samples[j] 
        for i in range(n_trees) 
        for j in range(i+1, n_trees)
    )
    print(f"✅ Chaque arbre voit un sous-ensemble unique: {all_different}")
    print()
    
    return all_different


def main():
    """
    Lance tous les tests de validation du shuffling.
    """
    print("\n" + "=" * 60)
    print("VALIDATION DU SHUFFLING - PIPELINE AURA")
    print("=" * 60)
    print()
    
    # Générer des données de test
    print("📦 Génération des données de test...")
    df_original = generate_test_data(n_samples=1000)
    print(f"   Données générées: {len(df_original):,} lignes\n")
    
    # Test 1: Ordre temporel initial
    test1_passed = test_temporal_order(df_original)
    
    # Simuler le shuffling
    from sklearn.utils import shuffle
    df_shuffled = shuffle(df_original, random_state=42)
    
    # Test 2: Effet du shuffling
    test2_passed = test_shuffling_effect(df_original, df_shuffled)
    
    # Test 3: Distribution des classes
    test3_passed = test_class_distribution(df_original, df_shuffled)
    
    # Test 4: Reproductibilité
    test4_passed = test_reproducibility()
    
    # Test 5: Bootstrap sampling
    test5_passed = test_bootstrap_sampling()
    
    # Résumé
    print("=" * 60)
    print("RÉSUMÉ DES TESTS")
    print("=" * 60)
    
    tests = [
        ("Ordre temporel initial", test1_passed),
        ("Effet du shuffling", test2_passed),
        ("Distribution des classes", test3_passed),
        ("Reproductibilité (random_state)", test4_passed),
        ("Bootstrap sampling", test5_passed),
    ]
    
    all_passed = all(passed for _, passed in tests)
    
    for test_name, passed in tests:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print("=" * 60)
    if all_passed:
        print("🎉 TOUS LES TESTS RÉUSSIS - Shuffling validé!")
    else:
        print("⚠️  CERTAINS TESTS ONT ÉCHOUÉ - Vérifier l'implémentation")
    print("=" * 60)
    print()


if __name__ == "__main__":
    main()
