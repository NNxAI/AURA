#!/usr/bin/env python3
"""Script pour ajouter des pannes de test via l'API"""

import requests
import json
from datetime import datetime, timedelta

API_URL = "http://localhost:8000/api/failures/"

# Exemples de pannes
failures = [
    {
        "failure_type": "MM",
        "description": "Défaillance du roulement côté moteur",
        "start_time": (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%S"),
        "end_time": (datetime.now() - timedelta(days=5, hours=-2)).strftime("%Y-%m-%dT%H:%M:%S")
    },
    {
        "failure_type": "MP",
        "description": "Surchauffe du moteur détectée",
        "start_time": (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%S"),
        "end_time": (datetime.now() - timedelta(days=3, hours=-4)).strftime("%Y-%m-%dT%H:%M:%S")
    },
    {
        "failure_type": "ME",
        "description": "Problème électrique sur le circuit principal",
        "start_time": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S"),
        "end_time": (datetime.now() - timedelta(days=1, hours=-1)).strftime("%Y-%m-%dT%H:%M:%S")
    },
    {
        "failure_type": "MI",
        "description": "Vibration anormale détectée",
        "start_time": (datetime.now() - timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%S"),
        "end_time": None  # Panne en cours
    }
]

print("🔧 Ajout de pannes de test...")
for i, failure in enumerate(failures, 1):
    try:
        response = requests.post(API_URL, json=failure, headers={"Content-Type": "application/json"})
        if response.status_code in [200, 201]:
            print(f"✅ {i}. Panne '{failure['failure_type']}' ajoutée avec succès")
        else:
            print(f"❌ {i}. Erreur: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ {i}. Exception: {e}")

print("\n✨ Terminé ! Vérifiez http://localhost:5173")
