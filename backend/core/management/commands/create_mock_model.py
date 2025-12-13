"""
Simple mock/test version without PyTorch dependency for demonstration
"""
import os
import numpy as np
import pickle
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent
from datetime import timedelta


class Command(BaseCommand):
    help = 'Create a simple mock predictive model for testing (no PyTorch required)'

    def handle(self, *args, **options):
        self.stdout.write("🔧 Creating Mock Predictive Model (No PyTorch)...")
        
        # Check if we have data
        sensor_count = SensorData.objects.count()
        failure_count = FailureEvent.objects.count()
        
        self.stdout.write(f"📊 Data available:")
        self.stdout.write(f"   - Sensor records: {sensor_count}")
        self.stdout.write(f"   - Failure events: {failure_count}")
        
        if sensor_count < 50:
            self.stdout.write(self.style.ERROR(f"❌ Insufficient data. Need at least 50 sensor records."))
            return
        
        # Create statistics from data
        self.stdout.write("📊 Analyzing sensor data patterns...")
        
        # Get sample of data for statistics
        sample_sensors = SensorData.objects.order_by('timestamp')[:1000]
        
        stats = {
            'current_intensity': [],
            'temperature_motor': [],
            'vibration_motor': [],
            'temperature_opposite': [],
            'vibration_opposite': [],
            'opening_flaps': []
        }
        
        for sensor in sample_sensors:
            stats['current_intensity'].append(sensor.current_intensity or 0)
            stats['temperature_motor'].append(sensor.temperature_motor or 0)
            stats['vibration_motor'].append(sensor.vibration_motor or 0)
            stats['temperature_opposite'].append(sensor.temperature_opposite or 0)
            stats['vibration_opposite'].append(sensor.vibration_opposite or 0)
            stats['opening_flaps'].append(sensor.opening_flaps or 0)
        
        # Calculate thresholds
        thresholds = {}
        for key, values in stats.items():
            arr = np.array(values)
            thresholds[key] = {
                'mean': float(np.mean(arr)),
                'std': float(np.std(arr)),
                'high_threshold': float(np.percentile(arr, 90)),
                'critical_threshold': float(np.percentile(arr, 95))
            }
        
        self.stdout.write(f"✅ Calculated thresholds:")
        for key, val in thresholds.items():
            self.stdout.write(f"   {key}: mean={val['mean']:.2f}, high={val['high_threshold']:.2f}")
        
        # Create checkpoint directory
        checkpoint_dir = os.path.join(settings.BASE_DIR, 'predictive_core', 'checkpoints')
        os.makedirs(checkpoint_dir, exist_ok=True)
        
        # Save mock model (simple threshold-based model)
        model_data = {
            'type': 'threshold_based_mock',
            'thresholds': thresholds,
            'version': '1.0',
            'trained_on': sensor_count
        }
        
        checkpoint_path = os.path.join(checkpoint_dir, 'mock_model.pkl')
        with open(checkpoint_path, 'wb') as f:
            pickle.dump(model_data, f)
        
        self.stdout.write(self.style.SUCCESS(f"✅ Mock model saved to: {checkpoint_path}"))
        
        # Test the model
        self.stdout.write("\n🧪 Testing mock model predictions...")
        
        # Get recent data
        recent = list(SensorData.objects.order_by('-timestamp')[:10])
        
        if recent:
            test_sensor = recent[0]
            self.stdout.write(f"\n   Testing on latest sensor data:")
            self.stdout.write(f"   - Current Intensity: {test_sensor.current_intensity}")
            self.stdout.write(f"   - Temperature Motor: {test_sensor.temperature_motor}")
            self.stdout.write(f"   - Vibration Motor: {test_sensor.vibration_motor}")
            
            # Simple threshold-based prediction
            alerts = []
            
            if test_sensor.temperature_motor and test_sensor.temperature_motor > thresholds['temperature_motor']['critical_threshold']:
                alerts.append("🔴 Cooler: High temperature detected")
            
            if test_sensor.vibration_motor and test_sensor.vibration_motor > thresholds['vibration_motor']['high_threshold']:
                alerts.append("🟡 Pump: High vibration detected")
            
            if test_sensor.current_intensity and test_sensor.current_intensity > thresholds['current_intensity']['critical_threshold']:
                alerts.append("🔴 Motor: High current intensity")
            
            if alerts:
                self.stdout.write("\n   Predicted alerts:")
                for alert in alerts:
                    self.stdout.write(f"   {alert}")
            else:
                self.stdout.write("\n   ✅ All systems normal")
        
        self.stdout.write(self.style.SUCCESS("\n✅ Mock model creation completed!"))
        self.stdout.write("\nℹ️  To use PyTorch model, install torch and run: python manage.py train_lstm_model")
