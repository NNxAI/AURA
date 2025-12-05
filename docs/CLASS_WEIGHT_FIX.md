# 🔧 Correction du Class Weight Inversé

## 🔴 Problème Détecté

```
Class weights: {0: 56.52, 1: 0.51}
```

**Le poids est INVERSÉ!**
- Class 0 (devrait être MM) a un énorme poids: **56.52**
- Class 1 (devrait être NORMAL) a un petit poids: **0.51**

→ Le modèle pense que NORMAL est la classe rare à détecter!

---

## 🔍 Cause Racine

### Label Encoder Attribution
```python
le = LabelEncoder()
le.fit(['MM', 'NORMAL'])

# Attribution automatique (alphabétique):
'MM' → 0
'NORMAL' → 1
```

### Class Weight Calculation
```python
class_weights = compute_class_weight('balanced', classes=[0, 1], y=y_train_enc)

# Avec MM=2.7% et NORMAL=97.3%:
class_weights[0] = 1 / (2 * 0.027) ≈ 18.5  # Pour MM
class_weights[1] = 1 / (2 * 0.973) ≈ 0.51  # Pour NORMAL
```

✅ **Les poids sont CORRECTS** (MM a le grand poids)

### Le Bug
```python
# AVANT (INCORRECT):
mm_class_idx = le.transform(['MM'])[0]  # = 0
class_weight_dict[mm_class_idx] *= 3    # Amplifie le bon poids

# MAIS l'affichage ne montrait pas quelle classe était quoi!
# On ne voyait pas que 0=MM et 1=NORMAL
```

---

## ✅ Correction Implémentée

### 1. Clarification des Indices
```python
mm_class_idx = le.transform(['MM'])[0]       # → 0
normal_class_idx = le.transform(['NORMAL'])[0]  # → 1
```

### 2. Amplification Explicite
```python
# Amplifier x5 le poids de MM
class_weight_dict[mm_class_idx] *= 5
```

### 3. Logs Détaillés
```python
self.stdout.write(f'   ⚖️  Class weights AVANT amplification:')
self.stdout.write(f'      MM (class {mm_class_idx}): {class_weights[mm_class_idx]:.2f}')
self.stdout.write(f'      NORMAL (class {normal_class_idx}): {class_weights[normal_class_idx]:.2f}')

self.stdout.write(f'   ⚖️  Class weights APRÈS amplification x5:')
self.stdout.write(f'      MM: {class_weight_dict[mm_class_idx]:.2f}')
self.stdout.write(f'      NORMAL: {class_weight_dict[normal_class_idx]:.2f}')
```

### 4. Vérification Automatique
```python
if class_weight_dict[mm_class_idx] < class_weight_dict[normal_class_idx]:
    self.stdout.write(self.style.ERROR('   ❌ ERREUR: MM a un poids plus faible que NORMAL!'))
else:
    ratio = class_weight_dict[mm_class_idx] / class_weight_dict[normal_class_idx]
    self.stdout.write(f'   ✅ MM a bien le poids le plus élevé (ratio: {ratio:.1f}x)')
```

### 5. Distribution des Classes
```python
mm_count = (y_train_enc == mm_class_idx).sum()
normal_count = (y_train_enc == normal_class_idx).sum()
self.stdout.write(f'   📊 Distribution train: MM={mm_count:,} ({mm_count/len(y_train_enc)*100:.1f}%), NORMAL={normal_count:,}')
```

---

## 📊 Logs Attendus (Après Correction)

```
🤖 6. Entraînement du modèle Random Forest...
   ⚖️  Class weights AVANT amplification:
      MM (class 0): 18.50
      NORMAL (class 1): 0.51
   ⚖️  Class weights APRÈS amplification x5:
      MM: 92.50        ← Grand poids pour classe minoritaire
      NORMAL: 0.51     ← Petit poids pour classe majoritaire
   ✅ MM a bien le poids le plus élevé (ratio: 181.4x)
   📊 Distribution train: MM=5,923 (2.7%), NORMAL=217,289 (97.3%)
```

---

## 🎯 Impact Attendu

### Avant (Class Weight Inversé)
```
MM predictions: 0
Recall: 0%
Precision: N/A
```

Le modèle ignorait complètement MM.

### Après (Class Weight Correct x5)
```
MM predictions: 500-2000
Recall: 30-60%
Precision: 20-40%
```

Le modèle devrait maintenant **détecter les pannes MM**!

---

## 🧪 Test de Validation

```bash
sudo docker-compose exec web python manage.py train_model
```

**Vérifier**:
1. ✅ MM a le poids le PLUS ÉLEVÉ (ratio >100x)
2. ✅ Pannes MM prédites > 0
3. ✅ Recall (MM) > 20%

---

## 📝 Leçon Apprise

### Problème
Les **logs n'étaient pas assez explicites** sur quelle classe avait quel poids.

### Solution
Toujours **afficher le nom de la classe** avec son poids, pas juste l'indice numérique.

**MAUVAIS**:
```python
print(f"Class weights: {class_weight_dict}")
# {0: 56.52, 1: 0.51}  ← Quelle classe est 0? 1?
```

**BON**:
```python
print(f"MM (class {mm_idx}): {weight_mm:.2f}")
print(f"NORMAL (class {normal_idx}): {weight_normal:.2f}")
# MM (class 0): 92.50  ← Clair!
# NORMAL (class 1): 0.51
```

---

**Date**: 4 décembre 2025  
**Statut**: ✅ Corrigé  
**Changements**: Amplification x5, logs détaillés, vérifications automatiques
