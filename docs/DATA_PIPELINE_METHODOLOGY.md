# 📊 Méthodologie du Pipeline de Données AURA

## Vue d'ensemble

Ce document décrit la méthodologie complète du pipeline de gestion des données pour la maintenance prédictive du système AURA, incluant le nettoyage strict et la méthode de split innovante.

---

## 🧹 1. Nettoyage Strict des Données

### Objectif
Garantir la qualité des données en éliminant les valeurs aberrantes, manquantes ou non logiques.

### Étapes de Nettoyage

#### 1.1 Suppression des Valeurs Manquantes
- **Action** : Suppression de toutes les lignes contenant des `NaN` ou `Null`
- **Capteurs concernés** : Tous les capteurs (ampérage, température, vibration, volets)
- **Raison** : Les valeurs manquantes compromettent la qualité des prédictions

#### 1.2 Validation des Seuils Logiques
Chaque capteur possède des seuils physiques définis :

| Capteur | Unité | Min | Max | Raison |
|---------|-------|-----|-----|--------|
| `current_intensity` | A | 0 | 500 | L'ampérage ne peut pas être négatif ni dépasser 500A |
| `temperature_motor` | °C | -20 | 200 | Températures de fonctionnement réalistes |
| `temperature_opposite` | °C | -20 | 200 | Températures de fonctionnement réalistes |
| `vibration_motor` | mm/s | 0 | 50 | Les vibrations négatives n'existent pas |
| `vibration_opposite` | mm/s | 0 | 50 | Les vibrations négatives n'existent pas |
| `opening_flaps` | % | 0 | 100 | Pourcentage d'ouverture valide |

**Action** : Suppression de toutes les lignes avec des valeurs hors de ces seuils.

#### 1.3 Filtrage des Pannes Non Pertinentes
Les types de pannes suivants sont **exclus** de l'entraînement :

- `PROGRAMME` : Arrêts programmés, non prédictibles
- `PLANIFIE` : Maintenance planifiée
- `MAINTENANCE PREVENTIVE` : Arrêts prévus
- `TEST` : Arrêts de test
- `ARRET NORMAL` : Arrêts opérationnels normaux

**Raison** : Ces arrêts ne sont pas des défaillances à prédire, ils fausseraient le modèle.

#### 1.4 Suppression des Doublons
- **Action** : Élimination des timestamps en doublon
- **Règle** : Conserver uniquement la première occurrence

### Implémentation
Le nettoyage est effectué via la classe `SensorDataCleaner` dans `core/utils/data_cleaning.py` :

```python
cleaner = SensorDataCleaner(verbose=True)
df_clean = cleaner.clean_sensor_data(df)
```

### Statistiques de Nettoyage
Le système fournit un rapport détaillé :
- Lignes initiales
- Lignes supprimées (valeurs manquantes)
- Lignes supprimées (hors seuils)
- Lignes supprimées (doublons)
- Lignes finales
- **Taux de rétention** : % de données conservées

---

## ✂️ 2. Stratified Temporal Split (Split Stratifié Temporel)

### Nom de la Méthode
**Stratified Temporal Split** ou **Split Stratifié Temporel**

### Problématique
Les méthodes classiques de split (80/20 aléatoire ou temporel simple) présentent des limites :
- **Split aléatoire** : Perte de la structure temporelle des séries chronologiques
- **Split temporel simple** : Risque de sur-représentation d'une période spécifique

### Solution : Échantillonnage Représentatif

La méthode **Stratified Temporal Split** combine l'échantillonnage temporel stratifié et l'aléatoire pour garantir :
1. Une représentation des **données anciennes** (début)
2. Une représentation des **données intermédiaires** (milieu)
3. Une **diversité aléatoire** pour le reste

### Configuration

```
📊 Ratio Train/Test : 75% / 25%

Training Set (75%) composé de :
├── 5% du DÉBUT (données les plus anciennes)
├── 10% du MILIEU (période intermédiaire)
└── ~60% ALÉATOIRE (complément pour atteindre 75%)

Test Set (25%) :
└── Données restantes (non utilisées dans le train)
```

### Algorithme

```python
1. Trier les données par timestamp (ordre chronologique)

2. Sélectionner 5% du DÉBUT
   - Prendre les N premières lignes
   - Ex: Si 100,000 lignes → 5,000 du début

3. Sélectionner 10% du MILIEU
   - Calculer l'index central
   - Prendre 10% autour du centre
   - Ex: Si 100,000 lignes → 10,000 du milieu (lignes 45,000 à 55,000)

4. Pool restant pour échantillonnage aléatoire
   - Exclure les indices déjà sélectionnés
   - Calculer combien il manque pour atteindre 75%
   - Échantillonner aléatoirement (avec seed pour reproductibilité)

5. Test Set = Toutes les lignes NON utilisées dans le train
```

### Avantages

| Avantage | Explication |
|----------|-------------|
| **Représentativité temporelle** | Couvre les anciennes données (comportement initial du système) |
| **Capture des évolutions** | Inclut les données intermédiaires (usure progressive) |
| **Diversité** | L'échantillonnage aléatoire évite les biais d'une période unique |
| **Reproductibilité** | `random_state=42` garantit le même split à chaque exécution |
| **Balance** | Maintient le ratio 75/25 souhaité |

### Exemple Visuel

```
Timeline des données : [============================================]
                         ↓         ↓                    ↓
                       Début     Milieu               Fin

Training Set (75%) :
[####]................[#########]........[#].[#]..[#].[#]...[#]
 5%                    10%              ~60% aléatoire

Test Set (25%) :
......[##########].................[##########]...........
      Données non utilisées dans le train
```

### Implémentation

```python
from core.utils.data_cleaning import StratifiedTemporalSplitter

splitter = StratifiedTemporalSplitter(
    train_ratio=0.75,      # 75% train
    early_portion=0.05,    # 5% du début
    middle_portion=0.10,   # 10% du milieu
    random_state=42,       # Reproductibilité
    verbose=True           # Logs détaillés
)

train_df, test_df = splitter.split(df)
```

### Logs Exemple

```
📊 Stratified Temporal Split (Méthode)
   Total: 100,000 lignes
   Train: 75,000 lignes (75%)
   Test:  25,000 lignes (25%)

🔵 Début (anciennes données): 5,000 lignes (5%)
   Période: 2019-01-01 → 2019-02-15

🟡 Milieu (période intermédiaire): 10,000 lignes (10%)
   Période: 2019-06-01 → 2019-08-15

🟢 Aléatoire (complément): 60,000 lignes
   Sélectionné aléatoirement dans le pool restant

✅ Split terminé:
   Train: 75,000 lignes
   - Début:    5,000
   - Milieu:   10,000
   - Aléatoire: 60,000
   Test:  25,000 lignes
   Période test: 2019-09-01 → 2019-12-31
```

---

## 🔄 3. Pipeline Complet

### Flux d'Exécution

```
1. INGESTION (ingest_full_data)
   ├── Lecture des pannes Excel
   ├── Filtrage des pannes non pertinentes
   ├── Lecture des données capteurs CSV
   ├── Nettoyage post-ingestion (NaN, seuils)
   └── Stockage en base de données

2. ENTRAÎNEMENT (train_model)
   ├── Chargement depuis la base de données
   ├── Nettoyage strict (SensorDataCleaner)
   ├── Feature Engineering (drift, rolling)
   ├── Étiquetage des pannes (MM uniquement)
   ├── Split Stratifié Temporel (75/25)
   ├── Encodage et normalisation
   ├── Entraînement Random Forest
   └── Sauvegarde des modèles
```

### Commandes

```bash
# 1. Ingestion avec nettoyage
python manage.py ingest_full_data

# 2. Entraînement avec Stratified Temporal Split
python manage.py train_model
```

---

## 📈 4. Métriques de Qualité

### Indicateurs de Nettoyage
- **Taux de rétention** : % de données conservées après nettoyage
- **Valeurs supprimées par type** : NaN, hors seuils, doublons

### Indicateurs de Split
- **Distribution temporelle** : Vérifier la couverture des périodes
- **Balance des classes** : MM vs NORMAL dans train et test
- **Taille des sets** : Respecter le ratio 75/25

### Validation du Modèle
- **Classification Report** : Precision, Recall, F1-Score
- **Distribution des prédictions** : Éviter les biais de classe
- **Performance sur test set** : Généralisation du modèle

---

## 🎯 5. Bonnes Pratiques

### ✅ À Faire
- Toujours nettoyer les données avant le split
- Vérifier les statistiques de nettoyage
- Utiliser le même `random_state` pour reproductibilité
- Documenter les seuils de capteurs
- Vérifier la présence de MM dans le test set

### ❌ À Éviter
- Inclure les pannes "PROGRAMME" dans l'entraînement
- Accepter des valeurs hors seuils physiques
- Split aléatoire simple pour des séries temporelles
- Oublier de sauvegarder la date de coupure (cutoff_date.txt)

---

## 📚 6. Références Techniques

### Classes Principales

| Classe | Fichier | Responsabilité |
|--------|---------|----------------|
| `SensorDataCleaner` | `core/utils/data_cleaning.py` | Nettoyage des données |
| `StratifiedTemporalSplitter` | `core/utils/data_cleaning.py` | Split stratifié temporel |
| `Command (ingest_full_data)` | `core/management/commands/ingest_full_data.py` | Ingestion + nettoyage |
| `Command (train_model)` | `core/management/commands/train_model.py` | Pipeline ML complet |

### Modèles Django
- `SensorData` : Données capteurs (6 champs + timestamp)
- `FailureEvent` : Pannes historiques (Excel 2019)
- `NewFailureEvent` : Pannes signalées par opérateurs

---

## 📝 7. Notes de Maintenance

### Ajuster les Seuils
Modifier `SENSOR_THRESHOLDS` dans `SensorDataCleaner` si les équipements changent.

### Modifier le Ratio de Split
Ajuster les paramètres de `StratifiedTemporalSplitter` :
- `train_ratio` : 0.75 par défaut
- `early_portion` : 0.05 par défaut
- `middle_portion` : 0.10 par défaut

### Ajouter des Types de Pannes à Exclure
Modifier `IRRELEVANT_FAILURE_TYPES` dans `SensorDataCleaner`.

---

## 🔍 8. Diagnostic et Dépannage

### Problème : Trop de données supprimées
- **Cause** : Seuils trop stricts ou données de mauvaise qualité
- **Solution** : Vérifier les seuils dans `SENSOR_THRESHOLDS`, inspecter les données brutes

### Problème : Pas de MM dans le test set
- **Cause** : Split temporel défavorable ou manque de pannes récentes
- **Solution** : Ajuster `early_portion` et `middle_portion`, vérifier la période des pannes

### Problème : Modèle biaisé vers NORMAL
- **Cause** : Déséquilibre des classes
- **Solution** : Utiliser `class_weight='balanced'` dans RandomForest, augmenter la fenêtre de prédiction (PREDICTION_WINDOW)

---

## ✨ Conclusion

Le pipeline de données AURA utilise une approche **stricte** et **innovante** :

1. **Nettoyage rigoureux** : Garantit la qualité des données d'entrée
2. **Stratified Temporal Split** : Assure un échantillonnage représentatif et équilibré
3. **Reproductibilité** : Seed fixe et logs détaillés
4. **Traçabilité** : Rapports de nettoyage et statistiques de split

Cette méthodologie permet d'entraîner des modèles robustes et fiables pour la maintenance prédictive.

---

**Document créé le** : 4 décembre 2025  
**Version** : 1.0  
**Auteur** : AURA System
