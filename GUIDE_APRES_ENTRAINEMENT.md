# 🎯 GUIDE RAPIDE - APRÈS ENTRAÎNEMENT

## ⏳ État Actuel

Le script `setup_and_train.sh` est **EN COURS D'EXÉCUTION**:
- ✅ Environnement virtuel créé
- 🔄 Installation des dépendances en cours (pip install)
- ⏰ Temps estimé: 10-15 minutes

## 📝 Ce qui va se passer

### 1️⃣ Installation Dépendances (EN COURS)
```
Packages à installer:
├─ Django 5.2.8
├─ TensorFlow 2.13+ (volumineux, ~500MB)
├─ scikit-learn
├─ pandas, numpy
├─ daphne, channels, channels-redis
└─ Autres dépendances ML
```

### 2️⃣ Entraînement Modèle Ensemble (À VENIR)
```
Étapes:
├─ Chargement données (155k lignes)
├─ Nettoyage données
├─ Feature engineering (6 → 18 features)
├─ Split 75/25
├─ Entraînement Autoencoder (~15 min)
├─ SMOTE ratio 3:1
└─ Random Forest 500 arbres (~45 min)

Durée totale: ~60 minutes
```

### 3️⃣ Sauvegarde Modèles
```
Fichiers créés:
├─ ensemble_autoencoder.keras
├─ ensemble_encoder.keras
├─ ensemble_random_forest.pkl (~850 MB)
├─ ensemble_scaler.pkl
├─ ensemble_label_encoder.pkl
└─ ensemble_metadata.json
```

## 🧪 Tests à Effectuer Après Entraînement

### Test 1: Vérifier Performance du Modèle
```bash
cd /mnt/c/Users/L13/Desktop/AURA
source .venv/bin/activate
python check_ensemble_model.py
```

**Résultat attendu:**
```
Recall MM: >80% ✅ OBJECTIF ATTEINT
Features: 27
Random Forest: 500 arbres, depth=20
```

### Test 2: Test Rapide du Modèle
```bash
bash test_model_quick.sh
```

### Test 3: Lancer le Backend
```bash
cd backend_maintenance
python manage.py runserver
```

Serveur accessible sur: http://localhost:8000

### Test 4: Tester l'API
```bash
# Dans un nouveau terminal
python test_backend_api.py
```

**Tests effectués:**
- ✅ Connexion serveur
- ✅ Endpoint sensor-data
- ✅ Prédiction données normales
- ✅ Prédiction données anormales (vibrations élevées)
- ✅ Alertes
- ✅ Logs prédictions

### Test 5: Test Manuel de Prédiction
```bash
curl -X POST http://localhost:8000/api/predict/ \
  -H 'Content-Type: application/json' \
  -d '{
    "timestamp": "2024-01-01T10:00:00",
    "current_intensity": 28.5,
    "temperature_motor": 75.0,
    "temperature_opposite": 73.2,
    "vibration_motor": 4.2,
    "vibration_opposite": 3.8,
    "opening_flaps": 85.0
  }'
```

**Réponse attendue:**
```json
{
  "status": "NORMAL",
  "confidence": 94.3,
  "probabilities": {
    "NORMAL": 94.3,
    "MM": 5.7
  },
  "ai_diagnosis": "Système fonctionne normalement...",
  "recommendations": [...]
}
```

## 🚀 Lancer le Frontend

### Étape 1: Installer Dépendances Node
```bash
cd front_end
npm install
```

### Étape 2: Lancer le Serveur Dev
```bash
npm run dev
```

Frontend accessible sur: http://localhost:5173

## 📊 Métriques à Surveiller

### Modèle Ensemble
| Métrique | Objectif | Critique |
|----------|----------|----------|
| Recall MM | **>80%** | Si <60%, réentraîner |
| Precision MM | >60% | Fausses alarmes acceptables |
| F1-Score MM | >70% | Équilibre global |
| Temps prédiction | <100ms | Performance API |

### Backend
| Endpoint | Temps Réponse | Status |
|----------|---------------|--------|
| /api/predict/ | <100ms | 200 OK |
| /api/sensor-data/ | <50ms | 200 OK |
| /api/alerts/ | <30ms | 200 OK |

## ⚠️ Problèmes Potentiels

### Si Recall MM < 80%

**Solution 1: Augmenter Class Weight**
```python
# Dans train_ensemble.py, ligne ~275
class_weight_dict[mm_idx] *= 7.0  # Augmenter de x5 à x7
```

**Solution 2: SMOTE Plus Agressif**
```python
# Ligne ~254
target_mm_count = normal_before * 4  # Augmenter de 3:1 à 4:1
```

**Solution 3: Plus d'Arbres**
```python
# Ligne ~282
n_estimators=800,  # Augmenter de 500 à 800
```

Puis réentraîner:
```bash
python manage.py train_ensemble
```

### Si Erreur "Module Not Found"

```bash
# Réinstaller dépendances
source .venv/bin/activate
pip install -r backend_maintenance/requirements.txt
```

### Si Backend Ne Démarre Pas

```bash
# Vérifier migrations
python manage.py migrate

# Vérifier données
python manage.py shell
>>> from core.models import SensorData
>>> SensorData.objects.count()
```

Si 0, lancer:
```bash
python manage.py ingest_full_data
```

## 📁 Structure Finale

```
AURA/
├── .venv/                          ✅ Environnement virtuel
├── backend_maintenance/
│   ├── core/
│   │   ├── ml_models/              ✅ Modèles entraînés
│   │   │   ├── ensemble_*.keras
│   │   │   ├── ensemble_*.pkl
│   │   │   └── ensemble_metadata.json
│   │   └── ...
│   ├── db.sqlite3                  ✅ Base de données
│   └── manage.py
├── front_end/
│   ├── node_modules/
│   └── src/
├── check_ensemble_model.py         ✅ Test performance
├── test_backend_api.py             ✅ Test API
├── test_model_quick.sh             ✅ Test rapide
└── PIPELINE_COMPLET_AURA.md        ✅ Documentation
```

## ✅ Checklist Finale

Après entraînement, vérifier:

- [ ] Recall MM >80% (check_ensemble_model.py)
- [ ] Backend démarre (manage.py runserver)
- [ ] API répond (test_backend_api.py)
- [ ] Prédictions cohérentes (test manuel)
- [ ] Frontend se lance (npm run dev)
- [ ] Dashboard affiche données
- [ ] WebSocket fonctionne
- [ ] Alertes s'affichent
- [ ] Export PDF fonctionne

## 🎓 Commandes Utiles

```bash
# Voir logs en temps réel
tail -f backend_maintenance/logs/django.log

# Vérifier processus
ps aux | grep python

# Tuer processus si bloqué
pkill -f "manage.py runserver"

# Nettoyer __pycache__
find . -type d -name __pycache__ -exec rm -rf {} +

# Backup modèle
tar -czf ensemble_model_backup.tar.gz backend_maintenance/core/ml_models/

# Restaurer backup
tar -xzf ensemble_model_backup.tar.gz
```

## 🎯 Prochaines Étapes

Une fois tout testé:

1. **Déploiement Production**
   - Migrer vers PostgreSQL
   - Configurer Nginx + Gunicorn
   - Activer HTTPS
   - Configurer monitoring (Sentry, Prometheus)

2. **Optimisations Avancées**
   - Ajouter features temporelles (lag, rolling std)
   - Tester autres modèles (XGBoost, LightGBM)
   - Optimiser hyperparamètres (GridSearch)
   - A/B testing différentes configurations

3. **Fonctionnalités Supplémentaires**
   - RUL Prediction (Remaining Useful Life)
   - Détection anomalies multi-variables
   - Recommandations maintenance automatiques
   - Rapports périodiques automatisés

---

**Temps total estimé du setup au test final: ~90 minutes**

Le script d'entraînement est en cours. Patience! ☕
