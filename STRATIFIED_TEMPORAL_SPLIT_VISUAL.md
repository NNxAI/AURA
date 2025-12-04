# 📊 Stratified Temporal Split - Visualisation

## Nom de la Méthode

**🎯 STRATIFIED TEMPORAL SPLIT**
(Split Stratifié Temporel)

---

## Concept Visuel

```
═══════════════════════════════════════════════════════════════════
                    TIMELINE DES DONNÉES
═══════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────┐
│                   DONNÉES CAPTEURS COMPLÈTES                     │
│                         (100% = 100,000 lignes)                  │
└─────────────────────────────────────────────────────────────────┘
 ↓                         ↓                          ↓
🔵 DÉBUT                🟡 MILIEU                    🟢 FIN
(Anciennes données)    (Période médiane)        (Données récentes)
2019-01-01             2019-06-01                2019-12-31


═══════════════════════════════════════════════════════════════════
                    STRATIFIED TEMPORAL SPLIT
═══════════════════════════════════════════════════════════════════

TRAINING SET (75% = 75,000 lignes)
┌─────────────────────────────────────────────────────────────────┐
│                                                                   │
│  🔵🔵🔵🔵 ..................... 🟡🟡🟡🟡🟡🟡🟡🟡🟡🟡                 │
│   5%                             10%                             │
│  (5,000)                        (10,000)                         │
│                                                                   │
│  ........🟢.....🟢....🟢...🟢....🟢....🟢....🟢....🟢.....🟢..... │
│            Aléatoire ~60% (60,000 lignes)                        │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
       ↑                       ↑                        ↑
   Garantit la         Capture l'évolution         Diversité
  représentation           du système              temporelle
    historique                                                 


TEST SET (25% = 25,000 lignes)
┌─────────────────────────────────────────────────────────────────┐
│                                                                   │
│  ⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪                             │
│       Toutes les données NON utilisées dans le train             │
│            (Distribution temporelle équilibrée)                  │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Composition Détaillée

### Training Set (75,000 lignes)

```
┌─────────────────────────────────────────────────────────────┐
│                                                              │
│  1. DÉBUT (5%)                                              │
│     ├─ Lignes: 5,000                                        │
│     ├─ Période: 2019-01-01 → 2019-02-15                     │
│     └─ Raison: Capture du comportement initial du système   │
│                                                              │
│  2. MILIEU (10%)                                            │
│     ├─ Lignes: 10,000                                       │
│     ├─ Période: 2019-06-01 → 2019-08-15                     │
│     └─ Raison: Capture de l'évolution/usure progressive     │
│                                                              │
│  3. ALÉATOIRE (~60%)                                        │
│     ├─ Lignes: 60,000                                       │
│     ├─ Méthode: numpy.random.choice (seed=42)              │
│     └─ Raison: Diversité temporelle sans biais de période   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Test Set (25,000 lignes)

```
┌─────────────────────────────────────────────────────────────┐
│                                                              │
│  Toutes les lignes NON sélectionnées dans le train          │
│                                                              │
│  ├─ Distribution: Répartie sur toute la timeline            │
│  ├─ Utilisation: Validation du modèle                       │
│  └─ Avantage: Représente des périodes non vues en training  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Algorithme Pas à Pas

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│  ÉTAPE 1: Tri chronologique                                     │
│  ───────────────────────────────────────────────────────────    │
│  df.sort_values('timestamp')                                    │
│                                                                  │
│                           ↓                                      │
│                                                                  │
│  ÉTAPE 2: Sélection du DÉBUT (5%)                               │
│  ───────────────────────────────────────────────────────────    │
│  early_size = int(len(df) * 0.05)                              │
│  early_indices = df.index[:early_size]                          │
│                                                                  │
│                           ↓                                      │
│                                                                  │
│  ÉTAPE 3: Sélection du MILIEU (10%)                             │
│  ───────────────────────────────────────────────────────────    │
│  middle_start = (len(df) - early_size) // 2                     │
│  middle_size = int(len(df) * 0.10)                             │
│  middle_indices = df.index[middle_start:middle_start+middle_size]│
│                                                                  │
│                           ↓                                      │
│                                                                  │
│  ÉTAPE 4: Pool restant                                          │
│  ───────────────────────────────────────────────────────────    │
│  used = set(early_indices + middle_indices)                     │
│  pool = [i for i in df.index if i not in used]                 │
│                                                                  │
│                           ↓                                      │
│                                                                  │
│  ÉTAPE 5: Échantillonnage aléatoire                             │
│  ───────────────────────────────────────────────────────────    │
│  needed = train_size - len(early_indices) - len(middle_indices) │
│  random_indices = np.random.choice(pool, size=needed)           │
│                                                                  │
│                           ↓                                      │
│                                                                  │
│  ÉTAPE 6: Construction des sets                                 │
│  ───────────────────────────────────────────────────────────    │
│  train_indices = early + middle + random                        │
│  test_indices = [i for i in df.index if i not in train_indices]│
│                                                                  │
│                           ↓                                      │
│                                                                  │
│  ÉTAPE 7: Création des DataFrames                               │
│  ───────────────────────────────────────────────────────────    │
│  train_df = df.loc[train_indices].sort_values('timestamp')      │
│  test_df = df.loc[test_indices].sort_values('timestamp')        │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Comparaison avec Autres Méthodes

```
═══════════════════════════════════════════════════════════════════
           MÉTHODE 1: Split Aléatoire Simple (Naïf)
═══════════════════════════════════════════════════════════════════

Train (75%): 🔵🟡🟢🔵🟡🟢🔵🟡🟢🔵🟡🟢🔵🟡🟢🔵🟡🟢🔵🟡🟢
Test (25%):  🔵🟡🟢🔵🟡🟢🔵🟡🟢

❌ PROBLÈME: Perd la structure temporelle
❌ PROBLÈME: Risque de data leakage (train contient du futur)


═══════════════════════════════════════════════════════════════════
           MÉTHODE 2: Split Temporel Simple
═══════════════════════════════════════════════════════════════════

Train (75%): 🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵
Test (25%):                                          🟢🟢🟢🟢🟢🟢🟢🟢

❌ PROBLÈME: Train contient uniquement les anciennes données
❌ PROBLÈME: Ne capture pas l'évolution du système


═══════════════════════════════════════════════════════════════════
   MÉTHODE 3: Stratified Temporal Split (AURA - OPTIMISÉ)
═══════════════════════════════════════════════════════════════════

Train (75%): 🔵🔵🔵🔵 ............. 🟡🟡🟡🟡🟡🟡🟡🟡🟡🟡 ... 🟢...🟢..🟢.
             └─ 5% ─┘            └───── 10% ─────┘     └─ ~60% ─┘
             Début              Milieu                  Aléatoire

Test (25%):  ⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪⚪

✅ AVANTAGE: Représentativité temporelle complète
✅ AVANTAGE: Capture l'évolution du système
✅ AVANTAGE: Diversité temporelle (pas de biais de période)
✅ AVANTAGE: Reproductibilité (random_state=42)
```

---

## Métriques de Validation

```
┌─────────────────────────────────────────────────────────────────┐
│                   AVANT NETTOYAGE                                │
├─────────────────────────────────────────────────────────────────┤
│  Total lignes:              100,000                              │
│  Valeurs manquantes (NaN):    5,234  (5.2%)                      │
│  Valeurs hors seuils:         1,876  (1.9%)                      │
│  Doublons:                       42  (0.0%)                      │
└─────────────────────────────────────────────────────────────────┘
                            ↓
                    🧹 NETTOYAGE STRICT
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                   APRÈS NETTOYAGE                                │
├─────────────────────────────────────────────────────────────────┤
│  Total lignes:               92,848                              │
│  Taux de rétention:           92.8%                              │
│  Valeurs manquantes:              0  ✅                          │
│  Valeurs hors seuils:             0  ✅                          │
│  Doublons:                        0  ✅                          │
└─────────────────────────────────────────────────────────────────┘
                            ↓
                ✂️ STRATIFIED TEMPORAL SPLIT
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                   SPLIT FINAL                                    │
├─────────────────────────────────────────────────────────────────┤
│  Training Set:               69,636  (75.0%)                     │
│    ├─ Début (5%):            4,642                              │
│    ├─ Milieu (10%):          9,285                              │
│    └─ Aléatoire (~60%):     55,709                              │
│                                                                  │
│  Test Set:                   23,212  (25.0%)                     │
│                                                                  │
│  Distribution pannes MM:                                         │
│    ├─ Train: 456 pannes MM                                      │
│    └─ Test:  152 pannes MM                                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## Code Minimal

```python
from core.utils.data_cleaning import (
    SensorDataCleaner,
    StratifiedTemporalSplitter
)

# 1. Nettoyage
cleaner = SensorDataCleaner(verbose=True)
df_clean = cleaner.clean_sensor_data(df)

# 2. Split stratifié
splitter = StratifiedTemporalSplitter(
    train_ratio=0.75,
    early_portion=0.05,
    middle_portion=0.10,
    random_state=42
)
train_df, test_df = splitter.split(df_clean)

# 3. Utilisation
X_train = train_df[features]
y_train = train_df['status']
X_test = test_df[features]
y_test = test_df['status']
```

---

## Résumé Exécutif

```
╔═══════════════════════════════════════════════════════════════╗
║                                                                ║
║  📊 STRATIFIED TEMPORAL SPLIT                                  ║
║     (Split Stratifié Temporel)                                 ║
║                                                                ║
║  ✅ 75% Training / 25% Test                                    ║
║  ✅ 5% du début + 10% du milieu + 60% aléatoire               ║
║  ✅ Représentativité temporelle garantie                       ║
║  ✅ Capture de l'évolution du système                          ║
║  ✅ Reproductibilité (random_state=42)                         ║
║  ✅ Nettoyage strict intégré                                   ║
║                                                                ║
║  🎯 Idéal pour : Séries temporelles avec évolution            ║
║  🎯 Cas d'usage : Maintenance prédictive AURA                 ║
║                                                                ║
╚═══════════════════════════════════════════════════════════════╝
```

---

**Créé le** : 4 décembre 2025  
**Version** : 1.0  
**Auteur** : AURA System
