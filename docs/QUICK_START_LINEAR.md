# 🚀 Démarrage Rapide - Modèle Linéaire AURA

## ⚡ En 3 commandes

```bash
# 1. Entraîner le modèle linéaire
docker compose exec web python manage.py train_linear_model

# 2. Redémarrer le serveur
docker compose restart web

# 3. Tester l'API
curl -X POST http://localhost:8000/api/predict-linear/ \
  -H "Content-Type: application/json" \
  -d '{"current_intensity":24.5,"temperature_motor":82,"vibration_motor":5.8,"temperature_opposite":80,"vibration_opposite":5.5,"opening_flaps":45}'
```

## 📊 Résultat attendu

```json
{
  "model": "LINEAR (Régression Logistique)",
  "status": "ANOMALY",
  "probability_MM": "87.50%",
  "confidence": "87.5%",
  "linear_equation": "biais=-2.5 +0.68×temp_drift +0.51×vib_drift",
  "top_features": [
    {"feature": "temperature_motor_drift", "contribution": 2.38}
  ]
}
```

## 🔍 Comparer avec Random Forest

```bash
# Random Forest
curl -X POST http://localhost:8000/api/predict/ \
  -H "Content-Type: application/json" \
  -d '{"current_intensity":24.5,"temperature_motor":82,"vibration_motor":5.8,"temperature_opposite":80,"vibration_opposite":5.5,"opening_flaps":45}'

# Modèle Linéaire
curl -X POST http://localhost:8000/api/predict-linear/ \
  -H "Content-Type: application/json" \
  -d '{"current_intensity":24.5,"temperature_motor":82,"vibration_motor":5.8,"temperature_opposite":80,"vibration_opposite":5.5,"opening_flaps":45}'
```

## 🧪 Test automatisé

```bash
cd tests
python compare_models.py
```

## 📚 Documentation complète

- **Guide utilisateur** : `docs/MODELE_LINEAIRE_EXPLICATION.md`
- **Guide technique** : `docs/LINEAR_MODEL_GUIDE.md`
- **Code source** : `backend_maintenance/core/management/commands/train_linear_model.py`

## ✅ C'est fait !

Vous avez maintenant :
- ✅ Un modèle linéaire entraîné
- ✅ Une API pour l'utiliser (`/api/predict-linear/`)
- ✅ Des explications détaillées sur chaque prédiction
- ✅ La possibilité de comparer avec Random Forest

**🎯 Prochaine étape :** Lire `docs/MODELE_LINEAIRE_EXPLICATION.md` pour comprendre comment interpréter les résultats.
