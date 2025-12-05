# Implémentation du Modèle RNN/LSTM

## 🎯 Vue d'ensemble

Ce document explique comment utiliser le modèle RNN (Réseau de Neurones Récurrent) avec LSTM au lieu de l'ensemble learning, tout en conservant les mêmes pratiques de traitement des données.

## 🏗️ Architecture

### Modèle LSTM
```
Input → LSTM(128) → Dropout → BatchNorm →
        LSTM(64) → Dropout → BatchNorm →
        LSTM(32) → Dropout → BatchNorm →
        Dense(64) → Dropout →
        Dense(32) → Dropout →
        Dense(2, softmax) → Output
```

### Caractéristiques
- **Séquences temporelles**: 10 pas de temps (timesteps)
- **Features**: 18 features par timestep (6 capteurs + drift + short)
- **Classes**: 2 (NORMAL, MM)
- **Optimiseur**: Adam (learning_rate=0.001)
- **Loss**: Categorical Crossentropy avec class weights
- **Régularisation**: Dropout (0.2-0.3) + BatchNormalization

## 📦 Installation

### 1. Installer TensorFlow

```bash
# Dans le terminal WSL
cd /mnt/c/Users/L13/Desktop/AURA/backend_maintenance
pip install tensorflow
```

### 2. Vérifier l'installation

```python
python -c "import tensorflow as tf; print(tf.__version__)"
```

## 🚀 Entraînement du Modèle

### 1. Ingestion des données (si pas déjà fait)

```bash
python manage.py ingest_full_data --sensors "OCP Docs/Dataframemin.csv" --failures "OCP Docs/Suivi_des_arrets.xlsx"
```

### 2. Entraîner le modèle RNN

```bash
python manage.py train_rnn
```

### Sortie attendue:
```
>>> Démarrage du pipeline RNN/LSTM...
✅ Utilisation de 6/6 capteurs

📦 1. Chargement et nettoyage des données...
   → Données avant nettoyage: XXX,XXX lignes
   → Supprimé XX,XXX lignes invalides
   → Données finales: XXX,XXX lignes

🏷️  2. Étiquetage des pannes...
   → XX pannes historiques (Excel)
   → X nouvelles pannes signalées (Retraining)
   → XX pannes MM balisées

✂️  3. Split Hybride (Temporal + Stratified Shuffling)...
   → MM in train: XXX | MM in test: XX

⚙️  4. Calcul du "Drift" (Dérive)...
   ✓ Features: 18 (base + drift + short)

⚖️  5.5 Application SMOTE...
   Après SMOTE: MM=XX,XXX, NORMAL=XX,XXX

🔄 6. Création des séquences temporelles...
   ✓ Train sequences: (XXX, 10, 18)
   ✓ Test sequences: (XXX, 10, 18)

🧠 7. Construction du modèle LSTM...

🚀 8. Entraînement...
Epoch 1/100
...

📊 9. Évaluation...
Classification Report:
              precision    recall  f1-score   support
      MM         0.XX      0.XX      0.XX       XXX
  NORMAL         0.XX      0.XX      0.XX      XXXX

💾 10. Sauvegarde des modèles...
✅ TERMINÉ
```

## 🔧 Utilisation de l'API

### Endpoint RNN
```
POST /api/predict-rnn/
```

### Différences avec l'endpoint Random Forest

| Caractéristique | Random Forest (`/api/predict/`) | RNN/LSTM (`/api/predict-rnn/`) |
|-----------------|--------------------------------|--------------------------------|
| Type de modèle | Ensemble Learning (RF) | Deep Learning (LSTM) |
| Données requises | 1 point à la fois | Séquence de 10 points |
| Cold start | Immédiat | Nécessite 10 lectures |
| Mémoire | Sans état (stateless) | Avec mémoire (stateful buffer) |
| Précision | Bonne | Excellente sur tendances |
| Latence | Très rapide | Rapide |

### Exemple d'utilisation

```python
import requests

# Données capteurs
data = {
    "current_intensity": 28.5,
    "temperature_motor": 75.0,
    "temperature_opposite": 73.2,
    "vibration_motor": 4.2,
    "vibration_opposite": 3.8,
    "opening_flaps": 85.0
}

# Appel API RNN
response = requests.post(
    "http://localhost:8000/api/predict-rnn/",
    json=data
)

result = response.json()
print(result)
```

### Réponse pendant la phase de warm-up:
```json
{
  "status": "WAITING",
  "message": "Collecte de données en cours (3/10)",
  "warnings": []
}
```

### Réponse après warm-up:
```json
{
  "status": "NORMAL",
  "type_detail": "NORMAL",
  "confidence": "95.2%",
  "alert": false,
  "ai_diagnosis": "STATUT: [OK] Fonctionnement normal...",
  "technician_alert": null,
  "probabilities": {
    "MM": 4.8,
    "NORMAL": 95.2
  },
  "warnings": [],
  "model_type": "RNN/LSTM"
}
```

### Réponse en cas d'anomalie:
```json
{
  "status": "MM",
  "type_detail": "MM",
  "confidence": "87.3%",
  "alert": true,
  "ai_diagnosis": "OBSERVATION: Vibration moteur en hausse...",
  "technician_alert": {
    "name": "Mohammed Alami",
    "role": "Mechanical Specialist",
    "contact": "+212-600-123-456"
  },
  "probabilities": {
    "MM": 87.3,
    "NORMAL": 12.7
  },
  "warnings": [],
  "model_type": "RNN/LSTM"
}
```

## 📊 Traitement des Données

### 1. Nettoyage (identique à Random Forest)
- Suppression des valeurs manquantes
- Suppression des valeurs hors seuils
- Conservation uniquement des pannes MM

### 2. Feature Engineering (identique à Random Forest)
```python
# Fenêtres temporelles
SHORT_WINDOW = 6   # ~1 heure
LONG_WINDOW = 144  # ~24 heures

# Features calculées pour chaque capteur:
- Valeur brute
- Moyenne courte (short)
- Dérive (drift) = short - long
```

### 3. Split Hybride (identique à Random Forest)
- Split temporal 75/25
- Stratified shuffling par blocs temporels
- Aucune fuite de données (data leakage)

### 4. SMOTE (identique à Random Forest)
- Équilibrage synthétique 1:1
- Application uniquement sur le training set

### 5. Séquences LSTM (NOUVEAU)
```python
# Transformation en séquences
X = [[t-9], [t-8], ..., [t-1], [t]]  # 10 timesteps
y = [label_at_t]                      # Label au temps t
```

## 🆚 Comparaison: RNN vs Ensemble Learning

### Avantages du RNN/LSTM

✅ **Mémoire temporelle**: Capture les dépendances à long terme
✅ **Détection de tendances**: Excellent pour détecter les dérives progressives
✅ **Robustesse**: Moins sensible aux valeurs aberrantes isolées
✅ **Généralisation**: Meilleure sur des patterns non vus pendant l'entraînement

### Avantages du Random Forest

✅ **Rapidité**: Entraînement et inférence très rapides
✅ **Interprétabilité**: Feature importance claire
✅ **Cold start**: Fonctionne immédiatement (pas de warm-up)
✅ **Robustesse**: Moins de risque d'overfitting

### Quand utiliser quel modèle?

| Scénario | Recommandation |
|----------|----------------|
| Production temps-réel avec historique | **RNN/LSTM** |
| Démarrage à froid sans historique | **Random Forest** |
| Détection de dérives lentes | **RNN/LSTM** |
| Détection de seuils critiques | **Random Forest** |
| Interprétabilité requise | **Random Forest** |
| Précision maximale | **RNN/LSTM** |

## 🔍 Debugging

### Vérifier que le modèle est chargé

```python
from core.utils.rnn_predictor import get_rnn_predictor

predictor = get_rnn_predictor()
if predictor.is_loaded:
    print("✅ Modèle RNN chargé")
    print(f"Séquence length: {predictor.metadata['sequence_length']}")
    print(f"Features: {predictor.metadata['n_features']}")
else:
    print("❌ Modèle RNN non chargé")
```

### Fichiers générés par l'entraînement

```
backend_maintenance/core/ml_models/
├── rnn_model.keras           # Modèle LSTM
├── rnn_scaler.pkl            # StandardScaler
├── rnn_label_encoder.pkl     # LabelEncoder
├── rnn_features_list.pkl     # Liste des features
├── rnn_metadata.json         # Métadonnées
└── rnn_cutoff_date.txt       # Date de split train/test
```

### Logs d'entraînement

Les logs sont affichés dans la console pendant l'entraînement:
- Distribution des classes
- Loss et accuracy par epoch
- Early stopping (si convergence)
- Métriques finales (precision, recall, F1)

## 🎛️ Hyperparamètres

### Modèle LSTM

```python
# Architecture
LSTM_UNITS = [128, 64, 32]
DENSE_UNITS = [64, 32]
DROPOUT_RATE = [0.3, 0.3, 0.3, 0.3, 0.2]

# Entraînement
LEARNING_RATE = 0.001
BATCH_SIZE = 64
MAX_EPOCHS = 100
EARLY_STOPPING_PATIENCE = 15
```

### Séquences

```python
SEQUENCE_LENGTH = 10  # Nombre de timesteps
```

Pour modifier ces paramètres, éditez le fichier:
```
backend_maintenance/core/management/commands/train_rnn.py
```

## 📈 Métriques de Performance

### Métriques calculées automatiquement:
- **Accuracy**: Précision globale
- **Precision**: Vrais positifs / (Vrais positifs + Faux positifs)
- **Recall**: Vrais positifs / (Vrais positifs + Faux négatifs)
- **F1-Score**: Moyenne harmonique de Precision et Recall
- **Matrice de confusion**: Détail des prédictions

### Interprétation:
- **Recall élevé pour MM**: Le modèle détecte bien les pannes (important!)
- **Precision élevée pour MM**: Peu de fausses alertes (confort)
- **F1-Score équilibré**: Bon compromis global

## 🔄 Réentraînement

### Quand réentraîner?

1. **Nouvelles pannes signalées**: Après plusieurs nouvelles pannes MM
2. **Performance dégradée**: Si recall MM < 70%
3. **Changement de comportement**: Si les patterns changent

### Commande:

```bash
python manage.py train_rnn
```

Le modèle précédent sera écrasé. Pour conserver l'ancien:

```bash
# Backup
cp core/ml_models/rnn_model.keras core/ml_models/rnn_model_backup.keras

# Réentraîner
python manage.py train_rnn
```

## 🚨 Troubleshooting

### Erreur: "TensorFlow non disponible"
```bash
pip install tensorflow
```

### Erreur: "Modèle RNN non chargé"
- Vérifier que `train_rnn` a été exécuté
- Vérifier que les fichiers existent dans `core/ml_models/`

### Prédictions toujours "WAITING"
- Le modèle nécessite 10 lectures consécutives
- Envoyer au moins 10 requêtes avant d'obtenir une prédiction

### Recall MM très faible
- Augmenter le ratio SMOTE (actuellement 1.0)
- Augmenter les class_weights
- Collecter plus de données de pannes MM

## 📚 Références

- **LSTM**: [Understanding LSTM Networks](http://colah.github.io/posts/2015-08-Understanding-LSTMs/)
- **TensorFlow/Keras**: [Official Documentation](https://www.tensorflow.org/api_docs/python/tf/keras)
- **Time Series Classification**: [Best Practices](https://arxiv.org/abs/1809.04356)

## ✅ Best Practices

1. ✅ **Même preprocessing que Random Forest**: Pas de régression
2. ✅ **Pas de data leakage**: Split avant feature engineering
3. ✅ **Équilibrage SMOTE**: Ratio 1:1 pour MM/NORMAL
4. ✅ **Régularisation**: Dropout + BatchNorm
5. ✅ **Early Stopping**: Évite l'overfitting
6. ✅ **Validation sur test set**: Métriques fiables
7. ✅ **Warm-up transparent**: L'API gère le buffer automatiquement

## 🎓 Conclusion

Le modèle RNN/LSTM offre une alternative puissante à l'ensemble learning pour la prédiction de pannes, particulièrement efficace pour:
- Détecter les dérives progressives
- Capturer les dépendances temporelles
- Améliorer la précision sur des patterns complexes

Il utilise exactement les mêmes données et le même preprocessing que le modèle Random Forest, garantissant une compatibilité totale et des résultats comparables.
