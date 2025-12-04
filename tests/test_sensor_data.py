#!/usr/bin/env python3
"""
Test script to check sensor data availability for real-time graph testing
"""

import sys
import os
import django

# Add the backend directory to the path
sys.path.append('/home/root-user/Desktop/AURA/backend_maintenance')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models import Alert, SensorData
from datetime import datetime, timedelta
import json

print("=" * 60)
print("SENSOR DATA & ALERT TIMELINE ANALYSIS")
print("=" * 60)

# Get alert info
latest_alert = Alert.objects.order_by('-timestamp').first()
if latest_alert:
    print(f"\n📍 LATEST ALERT:")
    print(f"   ID: {latest_alert.id}")
    print(f"   Asset: {latest_alert.asset_id}")
    print(f"   Timestamp: {latest_alert.timestamp}")
    print(f"   Temperature: {latest_alert.temperature}°C")
    print(f"   Vibration: {latest_alert.vibration} mm/s")
    
    # Check for sensor data 1 hour before alert
    alert_time = latest_alert.timestamp
    one_hour_before = alert_time - timedelta(hours=1)
    
    print(f"\n🔍 LOOKING FOR SENSOR DATA:")
    print(f"   Alert time: {alert_time}")
    print(f"   1 hour before: {one_hour_before}")
    
    sensors_in_range = SensorData.objects.filter(
        timestamp__gte=one_hour_before,
        timestamp__lte=alert_time + timedelta(hours=1)
    ).order_by('timestamp')
    
    print(f"   Found {sensors_in_range.count()} sensor records in this time range")
else:
    print("\n⚠️  No alerts found in database!")

# Get sensor data info
print(f"\n📊 SENSOR DATA STATISTICS:")
total_sensors = SensorData.objects.count()
print(f"   Total records: {total_sensors:,}")

if total_sensors > 0:
    oldest_sensor = SensorData.objects.order_by('timestamp').first()
    newest_sensor = SensorData.objects.order_by('-timestamp').first()
    
    print(f"   Oldest record: {oldest_sensor.timestamp}")
    print(f"   Newest record: {newest_sensor.timestamp}")
    
    # Show sample data
    print(f"\n📈 SAMPLE SENSOR DATA (last 10 records):")
    recent_sensors = SensorData.objects.order_by('-timestamp')[:10]
    for sensor in recent_sensors:
        print(f"   {sensor.timestamp} | Temp: {sensor.temperature_motor:.1f}°C | Vib: {sensor.vibration_motor:.2f} mm/s")

# Check for time mismatch
print(f"\n⚠️  TIME MISMATCH ANALYSIS:")
if latest_alert and total_sensors > 0:
    alert_year = latest_alert.timestamp.year
    sensor_year = newest_sensor.timestamp.year
    
    if alert_year != sensor_year:
        print(f"   ❌ PROBLEM DETECTED!")
        print(f"   Alerts are from year: {alert_year}")
        print(f"   Sensor data is from year: {sensor_year}")
        print(f"   This means the real-time graph won't show data for recent alerts.")
        print(f"\n💡 SOLUTION:")
        print(f"   Option 1: Generate new sensor data with current timestamps")
        print(f"   Option 2: Use the 'Simulate AI Alert' button which creates matching data")
        print(f"   Option 3: Update sensor data timestamps to match current year")
    else:
        print(f"   ✅ Timestamps match! Graph should work correctly.")

print("\n" + "=" * 60)
