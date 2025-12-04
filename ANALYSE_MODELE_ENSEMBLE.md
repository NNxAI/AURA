# 📊 ANALYSE DU MODÈLE ENSEMBLE ACTUEL

## Configuration actuelle (dans ensemble_metadata.json)

### Métriques de Performance
- **Recall MM**: **41.5%** ⚠️ INSUFFISANT
- **Features totales**: 27 (18 originales + 8 latentes + 1 reconstruction error)
- **Date de coupure**: 2019-09-21
- **Encoding dimension**: 8

## ❌ Problèmes Identifiés

### 1. Recall MM trop faible (41.5%)
Le modèle ne détecte que **4 pannes MM sur 10**, ce qui est inacceptable pour un système de maintenance prédictive.

### 2. Configuration actuelle (AVANT optimisation)
```python
# Autoencoder
- Architecture: input → 16 → 8 → 16 → output
- Epochs: 100
- Batch: 32
- Pas de régularisation

# SMOTE  
- Ratio: 2:1 (2 MM pour 1 NORMAL)
- k_neighbors: 5

# Random Forest
- n_estimators: 200
- max_depth: 10
- class_weight MM: x3
```

## ✅ Optimisations Appliquées

### 1. Autoencoder Amélioré
```python
# Architecture plus profonde avec régularisation
input → 32 → 16 → 8 → 16 → 32 → output
- Dropout: 0.2
- L2 regularization: 0.001
- Learning rate adaptatif
- Epochs: 200 (au lieu de 100)
- Batch: 64 (au lieu de 32)
- Early stopping patience: 15
- ReduceLROnPlateau
```

**Avantages**:
- Plus de capacité pour capturer patterns complexes
- Régularisation évite overfitting
- Training plus long = meilleur apprentissage

### 2. SMOTE Plus Agressif
```python
# Ratio augmenté
Ratio: 3:1 (3 MM pour 1 NORMAL) au lieu de 2:1
k_neighbors: 7 (au lieu de 5)
```

**Avantages**:
- Plus d'exemples synthétiques MM
- Meilleure diversité avec k=7

### 3. Random Forest Optimisé
```python
n_estimators: 500 (au lieu de 200)
max_depth: 20 (au lieu de 10)
min_samples_split: 5 (au lieu de 10)
min_samples_leaf: 2 (au lieu de 5)
max_samples: 0.9 (au lieu de 0.8)
class_weight MM: x5 (au lieu de x3)
max_features: 'sqrt'
```

**Avantages**:
- 500 arbres = meilleure généralisation
- Profondeur 20 = capture patterns complexes
- Poids MM x5 = force détection maximale
- Paramètres moins restrictifs

## 🎯 Résultats Attendus

Avec ces optimisations, on devrait atteindre:

| Métrique | Avant | Objectif | Amélioration |
|----------|-------|----------|--------------|
| Recall MM | 41.5% | **>80%** | +38.5 points |
| Precision | ? | >70% | Équilibrée |
| F1-Score MM | ? | >75% | Optimale |

## 📋 Plan de Test

### 1. Vérifier le Split 75/25
- Train: 75% des données
- Test: 25% des données
- **Important**: Garantir présence de pannes MM dans test set

### 2. Métriques à Surveiller
```
✅ Recall MM: >80% (détection des pannes)
✅ Precision MM: >70% (éviter fausses alarmes)
✅ F1-Score MM: >75% (équilibre)
✅ Matrice de confusion détaillée
```

### 3. Analyse des Erreurs
- False Negatives: MM manquées (CRITIQUE)
- False Positives: Fausses alarmes (Acceptable)
- Distribution de confiance

## 🚀 Commandes pour Tester

### Option 1: Réentraîner (recommandé)
```bash
cd backend_maintenance
python manage.py train_ensemble
```

### Option 2: Tester modèle existant
```bash
python test_ensemble_predictions.py
```

## 📈 Interprétation des Résultats

### Recall MM > 80%: ✅ EXCELLENT
Le modèle détecte la majorité des pannes MM

### Recall MM 60-80%: 🟡 BON
Acceptable mais peut être amélioré

### Recall MM < 60%: ❌ INSUFFISANT
Nécessite ajustements:
- Augmenter class_weight à x7 ou x10
- Ratio SMOTE à 4:1 ou 5:1
- Plus de features temporelles
- Analyse des features importantes

## 🔧 Ajustements Fins Possibles

Si recall toujours insuffisant après optimisations:

### 1. Class Weight encore plus agressif
```python
class_weight_dict[mm_idx] *= 10.0  # x10 au lieu de x5
```

### 2. SMOTE ultra-agressif
```python
target_mm_count = normal_before * 5  # 5:1 au lieu de 3:1
```

### 3. Threshold de décision personnalisé
```python
# Au lieu de predict(), utiliser predict_proba() avec threshold bas
threshold = 0.3  # Au lieu de 0.5 par défaut
y_pred = (y_pred_proba[:, mm_idx] > threshold).astype(int)
```

### 4. Features additionnelles
```python
# Ajouter:
- Rolling std (en plus de rolling mean)
- Lag features (t-1, t-2, t-3)
- Interactions entre features
- Rate of change
```

## 📊 Métriques de Production

Pour le déploiement, viser:
- **Recall MM**: >85% (on détecte 85 pannes sur 100)
- **Precision MM**: >65% (65% des alarmes sont vraies)
- **F1-Score MM**: >75%

Privilégier le **Recall** (détection) car:
- Manquer une panne = COÛTEUX
- Fausse alarme = Inspection inutile (moins grave)

## 🎓 Conclusions

Le modèle actuel avec 41.5% de recall est **INSUFFISANT**.

Les optimisations appliquées devraient permettre d'atteindre **>80% de recall**.

**Prochaine étape**: Réentraîner et valider les résultats.
