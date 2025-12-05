# 🎯 Solutions pour la Classe Minoritaire (MM = 0% Détection)

## 🔴 Problème Diagnostiqué

```
Classification Report:
              precision    recall  f1-score   support

          MM       0.00      0.00      0.00      5296  ← AUCUNE détection!
      NORMAL       0.94      1.00      0.97     77287

    accuracy                           0.94     82583
```

**Le modèle prédit TOUT comme NORMAL** → Classe MM complètement ignorée!

---

## 🔍 Causes Possibles

### 1. Déséquilibre Extrême
```
Train: 5,923 MM / 223,212 total = 2.7% MM
Test:  5,296 MM / 82,583 total = 6.4% MM
```

**Ratio**: 1 MM pour 37 NORMAL → Le modèle favorise massivement NORMAL

### 2. Distribution Temporelle des Pannes
```
Train: Mars → Septembre 2019 (5,923 MM)
Test:  Septembre 2019 → Février 2020 (5,296 MM)
```

Si les pannes MM du test ont des patterns différents de celles du train → Le modèle ne généralise pas

### 3. Features Non Discriminantes
Les 18 features (drift + short) ne capturent peut-être pas assez bien les patterns de panne

---

## ✅ Solutions Implémentées

### Solution 1: Class Weight Amplifiée (DÉJÀ FAIT ✅)

**Avant**:
```python
class_weight='balanced'  # Poids automatique
```

**Après**:
```python
# Calcul optimal + amplification x3 pour MM
class_weights = compute_class_weight('balanced', classes=classes, y=y_train_enc)
class_weight_dict[mm_class_idx] *= 3  # Triple le poids!
```

**Impact**: Force le modèle à donner **3x plus d'importance** aux pannes MM

---

### Solution 2: Augmentation du Nombre d'Arbres (DÉJÀ FAIT ✅)

**Avant**:
```python
n_estimators=100
```

**Après**:
```python
n_estimators=200  # Plus d'arbres → meilleure détection classe minoritaire
```

---

### Solution 3: Régularisation Ajustée (DÉJÀ FAIT ✅)

```python
max_depth=15,            # Limite profondeur (évite overfitting sur NORMAL)
min_samples_split=10,    # Minimum pour split (stabilité)
min_samples_leaf=5,      # Minimum par feuille (évite feuilles avec 1 seul MM)
```

---

## 🚀 Solutions Avancées à Tester

### Solution 4: SMOTE (Sur-échantillonnage Synthétique)

**Installation**:
```bash
pip install imbalanced-learn
```

**Code à ajouter APRÈS le feature engineering**:
```python
from imblearn.over_sampling import SMOTE

# Sur-échantillonnage de la classe MM
smote = SMOTE(random_state=42, k_neighbors=5)
X_train_resampled, y_train_resampled = smote.fit_resample(X_train_scaled, y_train_enc)

# Entraîner sur les données rééquilibrées
model.fit(X_train_resampled, y_train_resampled)
```

**Impact**: Crée des exemples synthétiques de MM pour équilibrer le dataset

**Attention**: Ne pas appliquer sur le test set!

---

### Solution 5: Ajustement du Seuil de Décision

**Après l'entraînement**:
```python
# Obtenir les probabilités au lieu des prédictions binaires
proba = model.predict_proba(X_test_scaled)
mm_class_idx = le.transform(['MM'])[0]

# Ajuster le seuil (par défaut 0.5)
threshold = 0.3  # Plus bas = plus sensible aux MM
predictions = (proba[:, mm_class_idx] > threshold).astype(int)
```

**Impact**: Prédire MM même avec probabilité faible (30% au lieu de 50%)

---

### Solution 6: Features Engineering Plus Agressif

**Ajouter des features spécifiques aux pannes**:
```python
# Variations brusques (indicateurs de panne)
df['temp_delta'] = df['temperature_motor'].diff()
df['vib_spike'] = (df['vibration_motor'] > df['vibration_motor'].rolling(10).mean() * 1.5).astype(int)

# Combinaisons de capteurs
df['temp_vib_ratio'] = df['temperature_motor'] / (df['vibration_motor'] + 1)
df['anomaly_score'] = df['current_drift'] + df['temp_drift'] + df['vib_drift']
```

---

### Solution 7: Ensemble avec Modèles Spécialisés

**Créer 2 modèles**:
```python
# Modèle 1: Détection d'anomalies (focus sur MM)
isolation_forest = IsolationForest(contamination=0.03)  # 3% anomalies

# Modèle 2: Random Forest classique
rf = RandomForestClassifier(...)

# Prédiction combinée
anomaly_score = isolation_forest.predict(X_test)
rf_pred = rf.predict(X_test)

# Si anomalie OU RF prédit MM → prédire MM
final_pred = (anomaly_score == -1) | (rf_pred == mm_class_idx)
```

---

## 🧪 Tests Recommandés (Par Ordre de Priorité)

### Test 1: Vérifier l'Impact du Class Weight (Actuel)

```bash
python manage.py train_model
```

**Attendu**:
- Recall (MM) > 0% (au moins 10-30%)
- Precision (MM) > 0%

Si toujours 0% → Passer à Test 2

---

### Test 2: Ajouter SMOTE

**Modifier `train_model.py`**:
```python
# Après scaling, AVANT entraînement
from imblearn.over_sampling import SMOTE

smote = SMOTE(random_state=42, sampling_strategy=0.3)  # MM = 30% du dataset
X_train_resampled, y_train_resampled = smote.fit_resample(X_train_scaled, y_train_enc)

self.stdout.write(f'   📈 SMOTE: {len(X_train_scaled)} → {len(X_train_resampled)} lignes')
model.fit(X_train_resampled, y_train_resampled)
```

**Attendu**:
- Recall (MM) > 40%
- Precision (MM) > 15%

---

### Test 3: Ajuster le Seuil de Décision

**Après entraînement**:
```python
# Test plusieurs seuils
for threshold in [0.2, 0.3, 0.4, 0.5]:
    predictions = (proba[:, mm_idx] > threshold).astype(int)
    recall = recall_score(y_test, predictions)
    precision = precision_score(y_test, predictions)
    print(f"Seuil {threshold}: Recall={recall:.2f}, Precision={precision:.2f}")
```

**Choisir le seuil optimal** (trade-off recall/precision)

---

### Test 4: Analyser la Distribution Temporelle des MM

**Vérifier si les pannes sont concentrées**:
```python
import matplotlib.pyplot as plt

# Distribution des MM dans le temps
mm_train = train_df[train_df['status'] == 'MM']
mm_test = test_df[test_df['status'] == 'MM']

plt.figure(figsize=(12, 4))
plt.hist(mm_train['timestamp'], bins=50, alpha=0.5, label='Train MM')
plt.hist(mm_test['timestamp'], bins=50, alpha=0.5, label='Test MM')
plt.legend()
plt.title('Distribution temporelle des pannes MM')
plt.show()
```

Si très concentrées → Problème de représentativité

---

## 📊 Métriques Cibles (Objectifs Réalistes)

### Scénario Pessimiste (Acceptable)
```
Recall (MM): 30-50%    ← Détecter 3-5 pannes sur 10
Precision (MM): 15-25% ← 1 vraie panne sur 5-7 alertes
F1-Score (MM): 20-30%
```

### Scénario Optimiste (Idéal)
```
Recall (MM): 60-75%    ← Détecter 6-7 pannes sur 10
Precision (MM): 30-40% ← 1 vraie panne sur 3 alertes
F1-Score (MM): 40-50%
```

### Pourquoi ces chiffres?

**En maintenance prédictive**:
- ✅ **Recall élevé** (60-75%) = Priorité #1
  - Mieux vaut 10 fausses alertes que rater 1 vraie panne
  
- ⚠️ **Precision modérée** (30-40%) = Acceptable
  - 1 vraie panne sur 3 alertes reste rentable
  - Coût d'une inspection préventive << Coût d'une panne non détectée

---

## 🎯 Plan d'Action Recommandé

### Étape 1: Relancer avec Class Weight x3 (ACTUEL)
```bash
python manage.py train_model
```

**Si Recall (MM) > 20%** → ✅ Succès partiel, passer à ajustement seuil

**Si Recall (MM) = 0%** → Passer à Étape 2

---

### Étape 2: Ajouter SMOTE
```bash
pip install imbalanced-learn
# Modifier train_model.py (voir code ci-dessus)
python manage.py train_model
```

**Si Recall (MM) > 40%** → ✅ Succès, optimiser avec seuil

**Si Recall (MM) < 20%** → Passer à Étape 3

---

### Étape 3: Analyser les Features
```python
# Voir quelles features sont importantes
importances = model.feature_importances_
for feat, imp in zip(final_features, importances):
    if imp > 0.05:
        print(f"{feat}: {imp:.4f}")
```

Si aucune feature > 0.05 → Problème de features

---

### Étape 4: Ajouter Features Spécifiques Pannes
- Variations brusques (diff, spikes)
- Seuils physiques (temp > 70°C, vib > 5mm/s)
- Durée dans zone dangereuse

---

## 📚 Ressources et Références

### Papers

1. **Chawla et al. (2002)** - "SMOTE: Synthetic Minority Over-sampling Technique"
2. **He & Garcia (2009)** - "Learning from Imbalanced Data"
3. **Provost (2000)** - "Machine Learning from Imbalanced Data Sets"

### Techniques

- **SMOTE**: Sur-échantillonnage synthétique
- **Class Weighting**: Pénalisation asymétrique
- **Threshold Adjustment**: Optimisation du seuil
- **Ensemble Methods**: Combinaison de modèles

---

## ✅ Checklist de Débugging

- [x] Class weight calculé et amplifié (x3)
- [x] Nombre d'arbres augmenté (200)
- [x] Régularisation ajustée
- [ ] SMOTE testé
- [ ] Seuil de décision optimisé
- [ ] Distribution temporelle MM analysée
- [ ] Features engineering amélioré
- [ ] Isolation Forest testé

---

## 🚨 Red Flags à Surveiller

### Si Recall (MM) = 0% même avec SMOTE
```
⚠️ Problème: Les features ne capturent PAS les patterns de panne
→ Solution: Revoir complètement le feature engineering
```

### Si Precision (MM) < 5% mais Recall > 50%
```
⚠️ Problème: Trop de fausses alertes
→ Solution: Ajuster le seuil ou ajouter features discriminantes
```

### Si Train Recall = 80% mais Test Recall = 0%
```
⚠️ Problème: Overfitting ou patterns MM du test très différents
→ Solution: Plus de régularisation ou revoir le split
```

---

**Date**: 4 décembre 2025  
**Statut**: ⚠️ En cours (MM non détectée)  
**Prochaine étape**: Tester class_weight x3 → SMOTE si nécessaire  
**Objectif**: Recall (MM) > 50%, Precision (MM) > 25%
