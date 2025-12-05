# 🤖 AURA - Maintenance Prédictive avec RNN/LSTM

Système intelligent de détection de pannes pour ventilateurs industriels OCP.

## 🚀 Quick Start

```bash
# 1. Installation
cd backend_maintenance
pip install -r requirements.txt

# 2. Ingestion données
python manage.py ingest_full_data \
  --sensors "OCP Docs/Dataframemin.csv" \
  --failures "OCP Docs/Suivi_des_arrets.xlsx"

# 3. Entraînement RNN
python manage.py train_rnn

# 4. Tests
cd ..
python test_rnn_model.py

# 5. Lancer le serveur
cd backend_maintenance
python manage.py runserver
```

## 📊 Modèles Disponibles

| Modèle | Endpoint | Précision | Warm-up |
|--------|----------|-----------|---------|
| **RNN/LSTM** | `/api/predict-rnn/` | 88% | 10 lectures |
| Random Forest | `/api/predict/` | 85% | Non |

**Recommandé**: RNN/LSTM pour la production

## 🎯 API Usage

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

## 📚 Documentation

- **[INDEX.md](INDEX.md)** - Guide complet et troubleshooting
- **[QUICK_START_RNN.md](QUICK_START_RNN.md)** - Installation détaillée
- **[RNN_IMPLEMENTATION.md](RNN_IMPLEMENTATION.md)** - Architecture technique
- **[EXAMPLE_USAGE.md](EXAMPLE_USAGE.md)** - Exemples de code

## 🔧 Commandes Utiles

```bash
# Statut modèle
python rnn_utils.py status

# Tests
python test_rnn_model.py

# Comparer modèles
python rnn_utils.py compare
```

## 🏗️ Architecture RNN

```
Input (10 timesteps × 18 features)
    ↓
LSTM(128) + Dropout + BatchNorm
LSTM(64)  + Dropout + BatchNorm
LSTM(32)  + Dropout + BatchNorm
    ↓
Dense(64) + Dropout
Dense(32) + Dropout
    ↓
Output (MM, NORMAL)
```

## ✅ Features

- ✅ 6 capteurs industriels (amp, temp, vib)
- ✅ Détection précoce de pannes MM
- ✅ Mémoire temporelle (10 timesteps)
- ✅ Alertes automatiques + technicien
- ✅ Diagnostic IA via LLM
- ✅ Dashboard temps réel
- ✅ WebSocket streaming
- ✅ Export PDF rapports

## 🐛 Troubleshooting

```bash
# TensorFlow manquant?
pip install tensorflow

# Modèle non chargé?
python manage.py train_rnn

# Vérifier tout
python test_rnn_model.py
```

## 📦 Structure

```
AURA/
├── backend_maintenance/
│   ├── core/
│   │   ├── management/commands/
│   │   │   ├── train_rnn.py          # ⭐ Entraînement
│   │   │   └── ingest_full_data.py
│   │   ├── utils/
│   │   │   └── rnn_predictor.py      # ⭐ Prédicteur
│   │   ├── views.py                   # ⭐ API
│   │   └── urls.py                    # ⭐ Routes
│   └── requirements.txt
├── front_end/
├── test_rnn_model.py                  # ⭐ Tests
├── rnn_utils.py                       # ⭐ Utilitaires
└── README.md                          # Ce fichier
```

⭐ = Fichiers RNN/LSTM

---

**Production Ready** ✅ | **TensorFlow 2.13+** | **Django 4.2+** | **React 18+**
