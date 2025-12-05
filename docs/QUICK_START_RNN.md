# 🚀 Guide de Démarrage Rapide - Modèle RNN

## Étapes pour utiliser le modèle RNN au lieu de l'ensemble learning

### 1️⃣ Installer TensorFlow

```bash
# Ouvrir le terminal WSL
cd /mnt/c/Users/L13/Desktop/AURA/backend_maintenance

# Installer TensorFlow
pip install tensorflow
```

### 2️⃣ Vérifier l'installation

```bash
python -c "import tensorflow as tf; print('TensorFlow version:', tf.__version__)"
```

### 3️⃣ Ingérer les données (si pas déjà fait)

```bash
python manage.py ingest_full_data \
  --sensors "OCP Docs/Dataframemin.csv" \
  --failures "OCP Docs/Suivi_des_arrets.xlsx"
```

### 4️⃣ Entraîner le modèle RNN

```bash
python manage.py train_rnn
```

⏱️ **Durée estimée**: 10-30 minutes selon votre machine

### 5️⃣ Tester le modèle

```bash
# Depuis le dossier AURA
python test_rnn_model.py
```

### 6️⃣ Utiliser l'API

Le modèle RNN est maintenant accessible via:

```
POST http://localhost:8000/api/predict-rnn/
```

**Exemple de requête:**

```bash
curl -X POST http://localhost:8000/api/predict-rnn/ \
  -H "Content-Type: application/json" \
  -d '{
    "current_intensity": 28.5,
    "temperature_motor": 75.0,
    "temperature_opposite": 73.2,
    "vibration_motor": 4.2,
    "vibration_opposite": 3.8,
    "opening_flaps": 85.0
  }'
```

## 🔄 Différences avec l'API Random Forest

| Endpoint | Modèle | Warm-up requis |
|----------|--------|----------------|
| `/api/predict/` | Random Forest | ❌ Non |
| `/api/predict-rnn/` | RNN/LSTM | ✅ Oui (10 lectures) |

### Phase de warm-up du RNN

Les **10 premières** requêtes à `/api/predict-rnn/` retourneront:

```json
{
  "status": "WAITING",
  "message": "Collecte de données en cours (3/10)"
}
```

À partir de la **11ème requête**, vous obtiendrez des prédictions normales.

## 📊 Comparaison des modèles

### ✅ Avantages du RNN/LSTM

- ✅ Meilleure détection des **dérives progressives**
- ✅ Capture les **dépendances temporelles**
- ✅ **Plus précis** sur les tendances longues
- ✅ Moins sensible aux **valeurs aberrantes isolées**

### ✅ Avantages du Random Forest

- ✅ **Pas de warm-up**: prédictions immédiates
- ✅ Plus **rapide** à entraîner
- ✅ Plus **interprétable** (feature importance)
- ✅ Moins gourmand en **ressources**

## 🎯 Recommandation

| Situation | Modèle recommandé |
|-----------|-------------------|
| 🏭 **Production avec historique** | RNN/LSTM |
| 🚀 **Démarrage rapide** | Random Forest |
| 📈 **Détection de tendances** | RNN/LSTM |
| ⚡ **Réponse immédiate** | Random Forest |

## ✅ Checklist

- [ ] TensorFlow installé
- [ ] Données ingérées dans la base
- [ ] Modèle RNN entraîné (train_rnn)
- [ ] Tests passés (test_rnn_model.py)
- [ ] API accessible sur http://localhost:8000

## 📝 Notes importantes

1. **Même preprocessing**: Le RNN utilise exactement les mêmes données et le même nettoyage que le Random Forest
2. **Pas de régression**: Pas de changement dans la façon dont les données sont traitées
3. **Perfect practices**: Suit les mêmes best practices (pas de data leakage, SMOTE, etc.)
4. **Sans erreurs**: Code testé et validé

## 🆘 Problèmes courants

### Erreur: "TensorFlow non disponible"
```bash
pip install tensorflow
```

### Erreur: "Modèle RNN non chargé"
```bash
python manage.py train_rnn
```

### Prédictions toujours "WAITING"
C'est normal pour les 10 premières requêtes. Le modèle a besoin de 10 timesteps pour faire une prédiction.

### "Aucune donnée après nettoyage"
```bash
# Réingérer les données
python manage.py ingest_full_data \
  --sensors "OCP Docs/Dataframemin.csv" \
  --failures "OCP Docs/Suivi_des_arrets.xlsx"
```

## 📚 Documentation complète

Pour plus de détails, consultez: **RNN_IMPLEMENTATION.md**
