#!/usr/bin/env python3
import os
import sys

# Setup Django
sys.path.insert(0, '/mnt/c/Users/L13/Desktop/AURA/backend_maintenance')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from core.models import SensorData, FailureEvent, NewFailureEvent

# Compter les données
sensor_count = SensorData.objects.count()
failure_count = FailureEvent.objects.count()
new_failure_count = NewFailureEvent.objects.count()

print(f"📊 État de la base de données:")
print(f"   - Données capteurs: {sensor_count:,} lignes")
print(f"   - Pannes historiques: {failure_count}")
print(f"   - Nouvelles pannes: {new_failure_count}")

if sensor_count == 0:
    print("\n⚠️  Aucune donnée capteur!")
    print("   Lancez: python manage.py ingest_full_data")
    sys.exit(1)
elif sensor_count < 1000:
    print(f"\n⚠️  Pas assez de données ({sensor_count} < 1000)")
    print("   Lancez: python manage.py ingest_full_data")
    sys.exit(1)
else:
    print("\n✅ Données suffisantes pour l'entraînement!")
    sys.exit(0)
