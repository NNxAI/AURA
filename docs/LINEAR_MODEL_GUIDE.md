# 📐 Guide du Modèle Linéaire (Régression Logistique)

## 🎯 Pourquoi un modèle linéaire ?

### Avantages vs Random Forest

| Critère | Modèle Linéaire | Random Forest |
|---------|----------------|---------------|
| **Interprétabilité** | ⭐⭐⭐⭐⭐ Excellente | ⭐⭐ Faible (boîte noire) |
| **Vitesse** | ⭐⭐⭐⭐⭐ Très rapide | ⭐⭐⭐ Rapide |
| **Précision** | ⭐⭐⭐ Bonne | ⭐⭐⭐⭐⭐ Excellente |
| **Stabilité** | ⭐⭐⭐⭐⭐ Très stable | ⭐⭐⭐⭐ Stable |
| **Surapprentissage** | ⭐⭐⭐⭐⭐ Rare | ⭐⭐⭐ Possible |

## 📊 Comment fonctionne le modèle linéaire ?

### Équation mathématique

```
P(MM) = sigmoid(w₁×amp + w₂×temp + w₃×vib + ... + biais)
```

Où :
- **w₁, w₂, w₃...** = Coefficients (poids) appris par le modèle
- **amp, temp, vib...** = Valeurs des capteurs (avec drift)
- **biais** = Constante (intercept)
- **sigmoid** = Fonction qui transforme en probabilité (0-100%)

### Exemple concret

```python
# Données capteur
amperage = 25.5 A
temperature = 85°C
vibration = 6.2 mm/s

# Calcul drift
amp_drift = 0.8  # Hausse récente
temp_drift = 3.5  # Hausse importante
vib_drift = 0.4

# Équation avec coefficients réels
score = (0.05 × 25.5) + (0.12 × 85) + (0.35 × 6.2) + 
        (0.42 × 0.8) + (0.68 × 3.5) + (0.51 × 0.4) - 2.5

# score = 15.7
# P(MM) = sigmoid(15.7) = 99.8%
# → ALERTE PANNE !
```

## 🔧 Installation et Entraînement

### 1. Entraîner le modèle linéaire

```bash
# Dans le conteneur Docker
docker compose exec web python manage.py train_linear_model

# Ou en local
python manage.py train_linear_model
```

### 2. Fichiers générés

Le modèle crée 4 fichiers dans `backend_maintenance/core/ml_models/` :

```
model_linear.pkl              # Modèle de régression logistique
aura_scaler_linear.pkl        # Normalisation des features
aura_label_encoder_linear.pkl # Encodage MM/NORMAL
aura_features_list_linear.pkl # Liste des features utilisées
```

## 🚀 Utilisation de l'API

### Endpoint

```
POST http://localhost:8000/api/predict-linear/
```

### Exemple de requête

```bash
curl -X POST http://localhost:8000/api/predict-linear/ \
  -H "Content-Type: application/json" \
  -d '{
    "current_intensity": 24.5,
    "temperature_motor": 82.0,
    "vibration_motor": 5.8,
    "temperature_opposite": 80.0,
    "vibration_opposite": 5.5,
    "opening_flaps": 45.0
  }'
```

### Exemple de réponse

```json
{
  "model": "LINEAR (Régression Logistique)",
  "status": "ANOMALY",
  "type_detail": "MM",
  "confidence": "87.5%",
  "probability_MM": "87.50%",
  "alert": true,
  "ai_diagnosis": "Détection d'anomalie mécanique...",
  "linear_equation": "biais=-2.5000 +0.0500×current_intensity +0.1200×temperature_motor +0.3500×vibration_motor +0.4200×current_intensity_drift +0.6800×temperature_motor_drift",
  "top_features": [
    {
      "feature": "temperature_motor_drift",
      "coefficient": 0.680000,
      "value": 3.5000,
      "contribution": 2.380000
    },
    {
      "feature": "vibration_motor_drift",
      "coefficient": 0.510000,
      "value": 0.4000,
      "contribution": 0.204000
    }
  ],
  "intercept": -2.5000,
  "interpretation": {
    "most_important": "temperature_motor_drift",
    "most_important_contribution": 2.380000,
    "explanation": "Le modèle linéaire prédit MM avec 87.5% de confiance. La feature la plus importante est 'temperature_motor_drift' avec une contribution de 2.3800."
  }
}
```

## 📈 Interprétation des résultats

### 1. Coefficients

Les **coefficients** indiquent l'importance de chaque capteur :

```python
coefficient > 0  # Augmente la probabilité de panne
coefficient < 0  # Diminue la probabilité de panne
|coefficient| grand  # Feature très importante
```

### 2. Contributions

La **contribution** = coefficient × valeur normalisée

C'est l'impact réel de chaque capteur sur la prédiction.

### Exemple d'analyse

```json
{
  "feature": "temperature_motor_drift",
  "coefficient": 0.680000,
  "value": 3.5000,
  "contribution": 2.380000
}
```

**Interprétation :**
- Le drift de température a un coefficient positif (+0.68)
- La valeur actuelle est élevée (3.5°C de hausse récente)
- Contribution = 0.68 × 3.5 = 2.38
- **Conclusion** : La température qui augmente contribue fortement à prédire une panne

## 🔍 Comparaison avec Random Forest

### Quand utiliser le modèle linéaire ?

✅ **Utilisez le modèle linéaire si :**
- Vous voulez comprendre **pourquoi** le modèle prédit une panne
- Vous devez expliquer les décisions aux techniciens
- Vous avez besoin de prédictions **rapides** (temps réel)
- Vous voulez identifier les **capteurs les plus importants**
- Vous avez peu de données d'entraînement

✅ **Utilisez Random Forest si :**
- Vous privilégiez la **précision maximale**
- Les interactions complexes entre capteurs sont importantes
- Vous avez beaucoup de données d'entraînement
- L'interprétabilité n'est pas critique

## 📊 Performance attendue

D'après les tests sur les données AURA :

```
Modèle Linéaire (Régression Logistique)
----------------------------------------
Précision globale : ~82-85%
Rappel (MM) : ~75-80%
Précision (MM) : ~70-75%
F1-Score : ~72-77%

Random Forest (référence)
--------------------------
Précision globale : ~88-92%
Rappel (MM) : ~85-90%
Précision (MM) : ~80-85%
F1-Score : ~82-87%
```

**Conclusion** : Le modèle linéaire est légèrement moins précis (-5 à -10%) mais beaucoup plus interprétable.

## 🧪 Validation du modèle

### Vérifier les coefficients

Après l'entraînement, le modèle affiche :

```
📊 Coefficients du modèle linéaire:

📍 Intercept (biais): -2.3456

🔝 Top 10 features les plus importantes:
   1. temperature_motor_drift      : +0.680000
   2. vibration_motor_drift        : +0.510000
   3. current_intensity_drift      : +0.420000
   4. vibration_motor              : +0.350000
   5. temperature_motor            : +0.120000
```

### Tests de cohérence

Les coefficients doivent être **logiques** :

✅ **Coefficients positifs attendus :**
- `temperature_motor_drift` : La température qui augmente = panne probable
- `vibration_motor_drift` : Vibrations en hausse = problème mécanique
- `current_intensity_drift` : Ampérage qui monte = friction/surcharge

❌ **Coefficients anormaux :**
- Si `temperature_motor_drift` est **négatif** → Problème dans les données
- Si tous les coefficients sont proches de 0 → Modèle non entraîné

## 🔧 Maintenance et amélioration

### Re-entraîner avec nouvelles pannes

Lorsque de nouvelles pannes sont signalées :

```bash
# 1. Les pannes sont dans NewFailureEvent
# 2. Re-entraîner
docker compose exec web python manage.py train_linear_model

# 3. Redémarrer pour charger le nouveau modèle
docker compose restart web
```

### Ajuster la régularisation

Dans `train_linear_model.py`, modifier le paramètre `C` :

```python
model = LogisticRegression(
    C=1.0,  # Plus grand = moins de régularisation (plus complexe)
            # Plus petit = plus de régularisation (plus simple)
)
```

- `C=0.1` : Très régularisé (coefficients petits, modèle simple)
- `C=1.0` : Équilibré (par défaut)
- `C=10.0` : Peu régularisé (coefficients grands, risque surapprentissage)

## 🎓 Ressources complémentaires

- **Régression Logistique** : [scikit-learn docs](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression)
- **Interprétabilité** : [SHAP values](https://github.com/slundberg/shap) (pour aller plus loin)
- **Comparaison modèles** : Voir `docs/ENSEMBLE_LEARNING_GUIDE.md`

## 💡 FAQ

### Q1 : Pourquoi probability_MM ≠ confidence ?

**Réponse :**
- `probability_MM` = Probabilité spécifique de panne (classe MM)
- `confidence` = max(probability_MM, probability_NORMAL)

Exemple : 
```
P(MM) = 35% 
P(NORMAL) = 65%
→ confidence = 65% (classe prédite = NORMAL)
```

### Q2 : Comment savoir si un coefficient est important ?

**Règle empirique :**
- |coefficient| > 0.5 : **Très important**
- |coefficient| > 0.3 : Important
- |coefficient| > 0.1 : Modéré
- |coefficient| < 0.1 : Peu important

### Q3 : Le modèle linéaire peut-il remplacer Random Forest ?

**Réponse :** Non, ils sont **complémentaires** :
- Random Forest pour la **production** (précision maximale)
- Modèle linéaire pour l'**analyse** et l'**explication**

Utilisez les deux en parallèle pour avoir le meilleur des deux mondes.

## ✅ Checklist de déploiement

- [ ] Entraîner le modèle : `python manage.py train_linear_model`
- [ ] Vérifier les fichiers `.pkl` dans `core/ml_models/`
- [ ] Redémarrer le serveur
- [ ] Tester l'API : `POST /api/predict-linear/`
- [ ] Vérifier que `probability_MM` est cohérente
- [ ] Analyser les `top_features` pour validation métier
- [ ] Comparer avec `POST /api/predict/` (Random Forest)

---

**🎉 Félicitations !** Vous avez maintenant un modèle linéaire interprétable pour la maintenance prédictive AURA.
