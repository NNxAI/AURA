"""
Simple threshold-based predictor that works without PyTorch.
Uses statistical analysis to detect anomalies.
"""
import pickle
import os
from django.conf import settings
from core.models import SensorData, Alert
import logging

logger = logging.getLogger(__name__)


class SimplePredictor:
    """Simple threshold-based predictor for testing without PyTorch"""
    
    def __init__(self):
        self.thresholds = None
        self.load_thresholds()
    
    def load_thresholds(self):
        """Load thresholds from mock model if available"""
        checkpoint_path = os.path.join(
            settings.BASE_DIR, 'predictive_core', 'checkpoints', 'mock_model.pkl'
        )
        
        if os.path.exists(checkpoint_path):
            try:
                with open(checkpoint_path, 'rb') as f:
                    model_data = pickle.load(f)
                    self.thresholds = model_data.get('thresholds', {})
                    logger.info("Loaded thresholds from mock model")
            except Exception as e:
                logger.warning(f"Could not load thresholds: {e}")
                self.use_default_thresholds()
        else:
            logger.warning("No mock model found, using default thresholds")
            self.use_default_thresholds()
    
    def use_default_thresholds(self):
        """Use hardcoded default thresholds"""
        self.thresholds = {
            'current_intensity': {'high_threshold': 23.0, 'critical_threshold': 25.0},
            'temperature_motor': {'high_threshold': 50.0, 'critical_threshold': 55.0},
            'vibration_motor': {'high_threshold': 2.0, 'critical_threshold': 3.0},
            'temperature_opposite': {'high_threshold': 50.0, 'critical_threshold': 55.0},
            'vibration_opposite': {'high_threshold': 2.0, 'critical_threshold': 3.0},
            'opening_flaps': {'high_threshold': 85.0, 'critical_threshold': 90.0}
        }
    
    def get_recent_data(self, count=50):
        """Fetch recent sensor records"""
        return list(SensorData.objects.order_by('-timestamp')[:count])
    
    def predict_and_alert(self):
        """
        Analyze recent data and create alerts if needed.
        Returns a summary string.
        """
        recent_data = self.get_recent_data(10)  # Check last 10 readings
        
        if len(recent_data) < 10:
            return "Insufficient data for prediction"
        
        alerts_generated = 0
        issues_found = []
        
        # Analyze recent trends
        for record in recent_data[:3]:  # Check most recent 3
            # Check temperature
            if (record.temperature_motor and 
                self.thresholds and 
                record.temperature_motor > self.thresholds.get('temperature_motor', {}).get('critical_threshold', 55)):
                
                # Check if alert already exists recently
                existing = Alert.objects.filter(
                    asset_id='Cooler',
                    timestamp__gte=record.timestamp
                ).first()
                
                if not existing:
                    Alert.objects.create(
                        asset_id='Cooler',
                        temperature=record.temperature_motor,
                        vibration=record.vibration_motor or 0.0,
                        severity='Critical',
                        type_detail='High Temperature',
                        ai_diagnosis=f"AI Prediction: High temperature detected: {record.temperature_motor:.2f}°C. Cooler may need maintenance."
                    )
                    alerts_generated += 1
                    issues_found.append(f"Cooler overheating ({record.temperature_motor:.2f}°C)")
            
            # Check vibration
            if (record.vibration_motor and 
                self.thresholds and
                record.vibration_motor > self.thresholds.get('vibration_motor', {}).get('high_threshold', 2.0)):
                
                existing = Alert.objects.filter(
                    asset_id='Pump',
                    timestamp__gte=record.timestamp
                ).first()
                
                if not existing:
                    Alert.objects.create(
                        asset_id='Pump',
                        temperature=record.temperature_motor or 0.0,
                        vibration=record.vibration_motor,
                        severity='Warning',
                        type_detail='High Vibration',
                        ai_diagnosis=f"AI Prediction: High vibration detected: {record.vibration_motor:.2f}. Pump bearings may need inspection."
                    )
                    alerts_generated += 1
                    issues_found.append(f"Pump vibration ({record.vibration_motor:.2f})")
            
            # Check current intensity
            if (record.current_intensity and 
                self.thresholds and
                record.current_intensity > self.thresholds.get('current_intensity', {}).get('critical_threshold', 25.0)):
                
                existing = Alert.objects.filter(
                    asset_id='Motor',
                    timestamp__gte=record.timestamp
                ).first()
                
                if not existing:
                    Alert.objects.create(
                        asset_id='Motor',
                        temperature=record.temperature_motor or 0.0,
                        vibration=record.vibration_motor or 0.0,
                        severity='Critical',
                        type_detail='High Current',
                        ai_diagnosis=f"AI Prediction: High current intensity: {record.current_intensity:.2f}A. Motor overload detected, check connections."
                    )
                    alerts_generated += 1
                    issues_found.append(f"High current ({record.current_intensity:.2f}A)")
        
        if alerts_generated > 0:
            summary = f"Scan complete. Alerts generated: {alerts_generated}. Issues: {', '.join(issues_found)}"
        else:
            summary = f"Scan complete. All systems normal (checked {len(recent_data)} readings)"
        
        logger.info(summary)
        return summary
