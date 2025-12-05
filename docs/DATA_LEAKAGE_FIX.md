# 🚨 Correction du Data Leakage (Fuite de Données)

## Problème Identifié

### Symptôme
```
Accuracy: 100% sur le test set
Precision: 1.00
Recall: 1.00
F1-Score: 1.00
```

**🔴 C'EST ANORMAL!** Un modèle parfait (100%) indique un **data leakage** (fuite de données).

---

## 🔍 Cause Racine: Rolling Windows AVANT le Split

### Ancien Code (INCORRECT ❌)
```python
# 1. Feature Engineering (rolling windows)
for col in base_cols:
    df[f'{col}_short'] = df[col].rolling(window=6).mean()
    df[f'{col}_long'] = df[col].rolling(window=144).mean()
    df[f'{col}_drift'] = df[f'{col}_short'] - df[f'{col}_long']

# 2. PUIS split train/test
train_df, test_df = splitter.split(df)
```

### Pourquoi c'est un problème?

**Le rolling window utilise des informations du FUTUR!**

Exemple avec `window=144` (24 heures):
```
Ligne 1000 (dans TRAIN):
  - Sa feature `temp_long` est calculée avec les lignes 857-1000
  
Ligne 1050 (dans TEST):
  - Mais la ligne 1000 (TRAIN) a déjà "vu" une partie des données 
    qui seront dans le TEST via le rolling window!
```

**Résultat**: Le modèle a indirectement accès aux données du test pendant l'entraînement.

---

## ✅ Solution: Feature Engineering APRÈS le Split

### Nouveau Code (CORRECT ✅)
```python
# 1. Split SANS features (juste colonnes brutes + labels)
train_df, test_df = splitter.split(df)

# 2. Feature Engineering séparément
def add_drift_features(df_input, base_columns):
    df_copy = df_input.copy()
    for col in base_columns:
        df_copy[f'{col}_short'] = df_copy[col].rolling(window=6).mean()
        df_copy[f'{col}_long'] = df_copy[col].rolling(window=144).mean()
        df_copy[f'{col}_drift'] = df_copy[f'{col}_short'] - df_copy[f'{col}_long']
    return df_copy

# Appliquer indépendamment
train_df = add_drift_features(train_df, base_cols)
test_df = add_drift_features(test_df, base_cols)
```

### Pourquoi ça marche?

Maintenant:
```
TRAIN set (lignes 0-75,000):
  - Rolling windows calculés UNIQUEMENT sur les lignes 0-75,000
  
TEST set (lignes 75,001-100,000):
  - Rolling windows calculés UNIQUEMENT sur les lignes 75,001-100,000
  - AUCUNE information du TRAIN n'est utilisée
```

**Isolation complète** entre train et test!

---

## 📊 Résultats Attendus APRÈS Correction

### Performance Réaliste
```
Accuracy: 85-95% (plus 100%!)
Precision (MM): 0.30-0.50
Recall (MM): 0.70-0.90
F1-Score (MM): 0.45-0.65
```

### Pourquoi c'est normal?
- **Classes déséquilibrées**: MM (5%) vs NORMAL (95%)
- **Prédiction difficile**: Les pannes sont rares et subtiles
- **Faux positifs acceptables**: Mieux alerter à tort que rater une panne

---

## 🔄 Pipeline Corrigé (Ordre Correct)

```
┌────────────────────────────────────────────┐
│ 1. Chargement des données brutes          │
│    (timestamp + 6 capteurs + status)      │
└────────────────────────────────────────────┘
                   ↓
┌────────────────────────────────────────────┐
│ 2. Étiquetage des pannes                  │
│    (Ajouter 'MM' ou 'NORMAL')             │
└────────────────────────────────────────────┘
                   ↓
┌────────────────────────────────────────────┐
│ 3. Split Train/Test (75/25)               │
│    🔀 Shuffling aléatoire                  │
│    ⚠️ PAS DE FEATURES ENCORE!             │
└────────────────────────────────────────────┘
                   ↓
┌────────────────────────────────────────────┐
│ 4. Feature Engineering (séparé)           │
│    ✅ TRAIN: rolling sur TRAIN only        │
│    ✅ TEST: rolling sur TEST only          │
└────────────────────────────────────────────┘
                   ↓
┌────────────────────────────────────────────┐
│ 5. Shuffling du Training Set              │
│    (randomisation supplémentaire)          │
└────────────────────────────────────────────┘
                   ↓
┌────────────────────────────────────────────┐
│ 6. Encodage + Scaling                      │
│    (fit sur TRAIN, transform sur TEST)     │
└────────────────────────────────────────────┘
                   ↓
┌────────────────────────────────────────────┐
│ 7. Entraînement Random Forest              │
│    (bootstrap 80% par arbre)               │
└────────────────────────────────────────────┘
```

---

## 🧪 Vérifications Post-Correction

### 1. Vérifier l'Accuracy
```bash
python manage.py train_model
```

**Attendu**: 
- Accuracy globale: 85-95%
- Recall (MM): > 70% (on veut détecter les pannes)
- Precision (MM): 30-50% (acceptable pour éviter les pannes)

### 2. Vérifier les Shapes
```python
print(f"Train shape: {train_df.shape}")
print(f"Test shape: {test_df.shape}")
print(f"Features: {final_features}")
```

**Attendu**:
- Train: ~248,000 lignes × 18 features
- Test: ~82,000 lignes × 18 features
- Aucune intersection entre train et test

### 3. Vérifier les Timestamps
```python
print(f"Train timestamps: {train_df['timestamp'].min()} → {train_df['timestamp'].max()}")
print(f"Test timestamps: {test_df['timestamp'].min()} → {test_df['timestamp'].max()}")
```

**Important**: Les périodes peuvent se chevaucher (c'est normal avec le shuffling), mais les LIGNES elles-mêmes ne se chevauchent pas.

---

## 📚 Théorie: Pourquoi le Data Leakage est Dangereux?

### En Production
```
Modèle entraîné avec leakage (100% accuracy):
  → Déployé en production
  → Performance réelle: 60% accuracy
  → ❌ ÉCHEC! Le modèle ne fonctionne pas
```

### Causes Courantes de Data Leakage

1. **Rolling Windows avant split** (notre cas)
2. **Normalisation avant split**
   ```python
   # ❌ MAL
   scaler.fit(df)  # Fit sur TOUT le dataset
   train, test = split(df)
   
   # ✅ BON
   train, test = split(df)
   scaler.fit(train)  # Fit sur TRAIN seulement
   ```

3. **Feature Selection avant split**
   ```python
   # ❌ MAL
   best_features = select_features(df)  # Voit le test set
   train, test = split(df[best_features])
   
   # ✅ BON
   train, test = split(df)
   best_features = select_features(train)  # Voit TRAIN seulement
   ```

4. **Target Encoding avant split**
   ```python
   # ❌ MAL
   df['encoded'] = df.groupby('category')['target'].transform('mean')
   train, test = split(df)
   
   # ✅ BON
   train, test = split(df)
   encoding = train.groupby('category')['target'].mean()
   train['encoded'] = train['category'].map(encoding)
   test['encoded'] = test['category'].map(encoding)
   ```

---

## 🎯 Règle d'Or

> **"Le test set ne doit JAMAIS influencer le training set"**

**Principe**:
1. Split FIRST (séparer train/test)
2. Tout le reste AFTER (feature engineering, scaling, etc.)
3. Fit sur TRAIN, Transform sur TEST

---

## ✅ Checklist de Correction

- [x] Feature Engineering déplacé APRÈS le split
- [x] Rolling windows calculés séparément sur train et test
- [x] Scaler fit sur train uniquement
- [x] Label Encoder fit sur train+test (pour connaître toutes les classes)
- [x] Shuffling du training set pour randomisation
- [x] Bootstrap activé dans Random Forest

---

## 📝 Modifications Apportées

### Fichier: `train_model.py`

**Avant**:
```
1. Chargement
2. Feature Engineering (rolling) ❌ AVANT SPLIT
3. Étiquetage
4. Split
5. Encodage
6. Entraînement
```

**Après**:
```
1. Chargement
2. Étiquetage
3. Split
4. Feature Engineering (rolling) ✅ APRÈS SPLIT
5. Shuffling du train
6. Encodage
7. Entraînement
```

---

## 🚀 Prochaines Étapes

1. **Relancer l'entraînement**:
   ```bash
   python manage.py train_model
   ```

2. **Vérifier les métriques**:
   - Accuracy: 85-95%
   - Recall (MM): > 70%
   - Si toujours 100% → Chercher d'autres sources de leakage

3. **Valider en production**:
   - Tester sur de nouvelles données
   - Comparer avec les performances d'entraînement

---

**Date de correction**: 4 décembre 2025  
**Statut**: ✅ Corrigé  
**Impact**: Élimine le data leakage, performances réalistes attendues
