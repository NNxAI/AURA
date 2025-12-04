# 📝 Exemple Pratique d'Utilisation du Modèle RNN

## Scénario: Simulation d'une journée de surveillance

Cet exemple montre comment utiliser le modèle RNN pour surveiller un ventilateur pendant une journée complète.

## 1. Setup Initial

```python
import requests
import time
from datetime import datetime

# Configuration
API_URL = "http://localhost:8000/api/predict-rnn/"

# Données de base (valeurs normales)
normal_data = {
    "current_intensity": 28.5,
    "temperature_motor": 75.0,
    "temperature_opposite": 73.2,
    "vibration_motor": 4.2,
    "vibration_opposite": 3.8,
    "opening_flaps": 85.0
}

print("🚀 Démarrage de la surveillance...")
print(f"⏰ {datetime.now().strftime('%H:%M:%S')}\n")
```

## 2. Phase de Warm-up (10 premières lectures)

```python
print("=" * 60)
print("PHASE 1: WARM-UP (10 lectures)")
print("=" * 60)

for i in range(10):
    response = requests.post(API_URL, json=normal_data)
    result = response.json()
    
    print(f"\n📊 Lecture {i+1}/10:")
    print(f"   Statut: {result.get('status')}")
    print(f"   Message: {result.get('message', 'N/A')}")
    
    # Simulation: une lecture toutes les 10 minutes
    time.sleep(1)  # En production: time.sleep(600)

print("\n✅ Warm-up terminé! Le modèle est prêt pour les prédictions.")
```

**Sortie attendue:**
```
📊 Lecture 1/10:
   Statut: WAITING
   Message: Collecte de données en cours (1/10)

📊 Lecture 2/10:
   Statut: WAITING
   Message: Collecte de données en cours (2/10)

...

📊 Lecture 10/10:
   Statut: WAITING
   Message: Collecte de données en cours (10/10)
```

## 3. Surveillance Normale (8h00 - 12h00)

```python
print("\n" + "=" * 60)
print("PHASE 2: SURVEILLANCE NORMALE (4 heures)")
print("=" * 60)

# Simulation de 4 heures (24 lectures toutes les 10 min)
for i in range(24):
    # Petites variations normales
    data = normal_data.copy()
    data['temperature_motor'] += (i % 3) * 0.5  # Variation ±1.5°C
    data['vibration_motor'] += (i % 2) * 0.1    # Variation ±0.2mm/s
    
    response = requests.post(API_URL, json=data)
    result = response.json()
    
    hour = 8 + (i * 10) // 60
    minute = (i * 10) % 60
    
    print(f"\n⏰ {hour:02d}:{minute:02d}")
    print(f"   Statut: {result['status']}")
    print(f"   Confiance: {result['confidence']}")
    
    if result.get('alert'):
        print(f"   ⚠️  ALERTE: {result.get('type_detail')}")
    
    time.sleep(1)  # En production: time.sleep(600)
```

**Sortie attendue:**
```
⏰ 08:00
   Statut: NORMAL
   Confiance: 95.2%

⏰ 08:10
   Statut: NORMAL
   Confiance: 94.8%

⏰ 08:20
   Statut: NORMAL
   Confiance: 95.1%

...
```

## 4. Détection d'une Anomalie (12h00 - 13h00)

```python
print("\n" + "=" * 60)
print("PHASE 3: DÉTECTION D'ANOMALIE")
print("=" * 60)

# Simulation d'une dérive progressive
print("\n⚠️  SIMULATION: Vibration en augmentation progressive\n")

for i in range(6):  # 1 heure
    data = normal_data.copy()
    
    # Augmentation progressive de la vibration
    vibration_increase = i * 0.8  # +0.8mm/s toutes les 10min
    data['vibration_motor'] += vibration_increase
    data['vibration_opposite'] += vibration_increase * 0.9
    
    # Légère augmentation de température
    data['temperature_motor'] += i * 2
    data['temperature_opposite'] += i * 1.5
    
    response = requests.post(API_URL, json=data)
    result = response.json()
    
    hour = 12
    minute = i * 10
    
    print(f"\n⏰ {hour:02d}:{minute:02d}")
    print(f"   Vibration moteur: {data['vibration_motor']:.1f} mm/s")
    print(f"   Température moteur: {data['temperature_motor']:.1f}°C")
    print(f"   Statut: {result['status']}")
    print(f"   Confiance: {result['confidence']}")
    
    if result.get('alert'):
        print(f"\n   🚨 ALERTE DÉTECTÉE!")
        print(f"   Type: {result.get('type_detail')}")
        
        if result.get('technician_alert'):
            tech = result['technician_alert']
            print(f"   Technicien assigné: {tech['name']}")
            print(f"   Rôle: {tech['role']}")
            print(f"   Contact: {tech['contact']}")
        
        print(f"\n   Diagnostic IA:")
        diagnosis = result.get('ai_diagnosis', '').split('\n')
        for line in diagnosis[:3]:  # 3 premières lignes
            print(f"   {line}")
    
    time.sleep(1)
```

**Sortie attendue:**
```
⏰ 12:00
   Vibration moteur: 4.2 mm/s
   Température moteur: 75.0°C
   Statut: NORMAL
   Confiance: 93.5%

⏰ 12:10
   Vibration moteur: 5.0 mm/s
   Température moteur: 77.0°C
   Statut: NORMAL
   Confiance: 88.2%

⏰ 12:20
   Vibration moteur: 5.8 mm/s
   Température moteur: 79.0°C
   Statut: NORMAL
   Confiance: 81.3%

⏰ 12:30
   Vibration moteur: 6.6 mm/s
   Température moteur: 81.0°C
   Statut: MM
   Confiance: 82.5%

   🚨 ALERTE DÉTECTÉE!
   Type: MM
   Technicien assigné: Mohammed Alami
   Rôle: Mechanical Specialist
   Contact: +212-600-123-456

   Diagnostic IA:
   OBSERVATION: Vibration moteur en hausse progressive
   CAUSE: Désalignement probable ou roulement endommagé
   ACTION: Inspection mécanique urgente recommandée
```

## 5. Analyse des Probabilités

```python
print("\n" + "=" * 60)
print("PHASE 4: ANALYSE DÉTAILLÉE")
print("=" * 60)

# Envoyer une donnée anormale
anomaly_data = {
    "current_intensity": 32.0,
    "temperature_motor": 85.0,
    "temperature_opposite": 83.0,
    "vibration_motor": 7.5,
    "vibration_opposite": 6.8,
    "opening_flaps": 85.0
}

response = requests.post(API_URL, json=anomaly_data)
result = response.json()

print("\n📊 Analyse des probabilités:")
print(f"   Données capteurs:")
for key, value in anomaly_data.items():
    print(f"      {key}: {value}")

print(f"\n   Prédiction:")
print(f"      Statut: {result['status']}")
print(f"      Confiance: {result['confidence']}")

if result.get('probabilities'):
    print(f"\n   Distribution des probabilités:")
    for classe, prob in result['probabilities'].items():
        bar = "█" * int(prob / 2)  # Barre visuelle
        print(f"      {classe:10s}: {prob:5.1f}% {bar}")

print(f"\n   Warnings:")
if result.get('warnings'):
    for warning in result['warnings']:
        print(f"      ⚠️  {warning}")
else:
    print(f"      ✅ Aucun warning")
```

**Sortie attendue:**
```
📊 Analyse des probabilités:
   Données capteurs:
      current_intensity: 32.0
      temperature_motor: 85.0
      temperature_opposite: 83.0
      vibration_motor: 7.5
      vibration_opposite: 6.8
      opening_flaps: 85.0

   Prédiction:
      Statut: MM
      Confiance: 87.3%

   Distribution des probabilités:
      MM        : 87.3% ███████████████████████████████████████████
      NORMAL    : 12.7% ██████

   Warnings:
      ✅ Aucun warning
```

## 6. Comparaison avec Random Forest

```python
print("\n" + "=" * 60)
print("PHASE 5: COMPARAISON RNN vs RF")
print("=" * 60)

# Envoyer la même donnée aux deux endpoints
test_data = anomaly_data

# RNN
rnn_response = requests.post(
    "http://localhost:8000/api/predict-rnn/", 
    json=test_data
)
rnn_result = rnn_response.json()

# Random Forest
rf_response = requests.post(
    "http://localhost:8000/api/predict/", 
    json=test_data
)
rf_result = rf_response.json()

print("\n📊 Résultats de comparaison:")
print(f"\n   RNN/LSTM:")
print(f"      Statut: {rnn_result['status']}")
print(f"      Confiance: {rnn_result['confidence']}")
print(f"      Alerte: {'Oui' if rnn_result.get('alert') else 'Non'}")

print(f"\n   Random Forest:")
print(f"      Statut: {rf_result['status']}")
print(f"      Confiance: {rf_result['confidence']}")
print(f"      Alerte: {'Oui' if rf_result.get('alert') else 'Non'}")

print(f"\n   Conclusion:")
if rnn_result['status'] == rf_result['status']:
    print(f"      ✅ Les deux modèles sont d'accord: {rnn_result['status']}")
else:
    print(f"      ⚠️  Divergence détectée!")
    print(f"      RNN: {rnn_result['status']} | RF: {rf_result['status']}")
```

## 7. Réinitialisation du Buffer

```python
print("\n" + "=" * 60)
print("PHASE 6: RÉINITIALISATION")
print("=" * 60)

# Le buffer RNN peut être réinitialisé via l'utilitaire
import subprocess

result = subprocess.run(
    ["python", "rnn_utils.py", "reset"],
    capture_output=True,
    text=True
)

print(result.stdout)
print("\n✅ Buffer réinitialisé. Le modèle nécessitera un nouveau warm-up.")
```

## Script Complet

Le script complet est disponible ici:

```bash
# Sauvegarder dans un fichier
cat > demo_rnn_surveillance.py << 'EOF'
# [Insérer tout le code ci-dessus]
EOF

# Exécuter
python demo_rnn_surveillance.py
```

## Points Clés

### 1. Warm-up obligatoire
Les **10 premières lectures** retournent `WAITING`. C'est normal!

### 2. Buffer persistant
Le buffer est maintenu entre les requêtes. Pas besoin de tout renvoyer.

### 3. Détection progressive
Le RNN **excelle** à détecter les **dérives progressives** (vibration qui monte lentement).

### 4. Comparaison utile
Comparer RNN et RF permet de valider les alertes et réduire les faux positifs.

### 5. Production-ready
L'API gère automatiquement:
- ✅ Enregistrement des données
- ✅ Broadcast WebSocket
- ✅ Création d'alertes
- ✅ Assignment de techniciens
- ✅ Diagnostic IA

## Cas d'Usage Réels

### 1. Surveillance Continue
```python
# Boucle infinie pour monitoring 24/7
while True:
    data = read_sensors()  # Lire les capteurs réels
    result = predict(data)
    if result['alert']:
        send_notification(result)
    time.sleep(600)  # 10 minutes
```

### 2. Analyse Batch
```python
# Analyser un fichier de données historiques
for row in historical_data:
    result = predict(row)
    if result['status'] == 'MM':
        print(f"Anomalie détectée à {row['timestamp']}")
```

### 3. Dashboard Temps Réel
```python
# Utiliser avec WebSocket pour dashboard live
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer

class SensorConsumer(AsyncWebsocketConsumer):
    async def receive(self, text_data):
        data = json.loads(text_data)
        result = await predict_async(data)
        await self.send(json.dumps(result))
```

## Conclusion

Le modèle RNN/LSTM offre une **surveillance intelligente** avec:
- ✅ Détection précoce des dérives
- ✅ Mémoire temporelle (10 timesteps)
- ✅ Précision élevée (>85% sur MM)
- ✅ Intégration complète avec alertes
- ✅ Production-ready

**Prochaine étape**: Lancez votre propre simulation!
```bash
python demo_rnn_surveillance.py
```
