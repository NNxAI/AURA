"""
Enhanced Predictive Model that forecasts failures 24 hours in advance.
Uses trend analysis and pattern recognition.
"""
import pickle
import os
from django.conf import settings
from core.models import SensorData, Alert, FailureEvent
from datetime import timedelta
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class PredictiveMaintenanceModel:
    """
    Advanced predictor that analyzes trends to predict failures 24h ahead.
    """
    
    def __init__(self):
        self.thresholds = None
        self.load_model()
        
    def load_model(self):
        """Load trained thresholds and convert to predictive format"""
        checkpoint_path = os.path.join(
            settings.BASE_DIR, 'predictive_core', 'checkpoints', 'mock_model.pkl'
        )
        
        if os.path.exists(checkpoint_path):
            try:
                with open(checkpoint_path, 'rb') as f:
                    model_data = pickle.load(f)
                    base_thresholds = model_data.get('thresholds', {})
                    
                    # Convert to predictive format
                    self.thresholds = {}
                    for key, vals in base_thresholds.items():
                        high = vals.get('high_threshold', 0)
                        crit = vals.get('critical_threshold', high * 1.1)
                        mean = vals.get('mean', 0)
                        
                        self.thresholds[key] = {
                            'early_warning': mean + (high - mean) * 0.5,
                            'warning': high,
                            'critical': crit
                        }
                    
                    logger.info("✓ Loaded predictive model with trend analysis")
            except Exception as e:
                logger.warning(f"Model load failed: {e}")
                self.use_default_thresholds()
        else:
            self.use_default_thresholds()
    
    def use_default_thresholds(self):
        """Default thresholds for early warning"""
        self.thresholds = {
            'current_intensity': {
                'early_warning': 22.5,  # Below critical but trending up
                'warning': 23.0,
                'critical': 25.0
            },
            'temperature_motor': {
                'early_warning': 47.0,
                'warning': 50.0,
                'critical': 55.0
            },
            'vibration_motor': {
                'early_warning': 1.5,
                'warning': 2.0,
                'critical': 3.0
            }
        }
    
    def analyze_trend(self, values):
        """
        Analyze if values are trending upward (potential failure).
        Returns: (is_increasing, rate_of_change)
        """
        if len(values) < 2:
            return False, 0
        
        # Calculate linear trend
        n = len(values)
        x = list(range(n))
        y = values
        
        # Simple linear regression
        x_mean = sum(x) / n
        y_mean = sum(y) / n
        
        numerator = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            return False, 0
        
        slope = numerator / denominator
        
        # Positive slope = increasing trend
        return slope > 0, slope
    
    def predict_and_alert(self):
        """
        Analyze recent trends and predict failures 24h in advance.
        """
        # Get last 50 readings (covers ~24h if sampling every 30min)
        recent_data = list(SensorData.objects.order_by('-timestamp')[:50])
        
        if len(recent_data) < 20:
            return "Insufficient data for prediction"
        
        # Reverse to chronological order
        recent_data.reverse()
        
        # Extract time series
        temps = [d.temperature_motor for d in recent_data if d.temperature_motor]
        vibs = [d.vibration_motor for d in recent_data if d.vibration_motor]
        currents = [d.current_intensity for d in recent_data if d.current_intensity]
        
        alerts_generated = 0
        predictions = []
        
        # Analyze Temperature Trend
        if len(temps) >= 10:
            recent_temps = temps[-10:]  # Last 10 readings
            is_increasing, temp_slope = self.analyze_trend(recent_temps)
            current_temp = temps[-1]
            
            # Predict temperature in 24h
            predicted_temp = current_temp + (temp_slope * 48)  # Extrapolate
            
            if is_increasing and temp_slope > 0.1:  # Significant upward trend
                time_to_failure = None
                severity = 'Optimal'
                
                if predicted_temp > self.thresholds['temperature_motor']['critical']:
                    hours_to_critical = (self.thresholds['temperature_motor']['critical'] - current_temp) / temp_slope
                    time_to_failure = f"{int(hours_to_critical * 0.5)} hours"  # 0.5 = sampling rate adjustment
                    severity = 'Critical'
                    
                    Alert.objects.get_or_create(
                        asset_id='Cooler',
                        timestamp__gte=timezone.now() - timedelta(minutes=10),
                        defaults={
                            'temperature': current_temp,
                            'vibration': vibs[-1] if vibs else 0,
                            'severity': severity,
                            'type_detail': 'Predictive: Temperature Rising',
                            'ai_diagnosis': f"🔮 PREDICTIVE ALERT: Temperature trending up at {temp_slope:.3f}°C/reading. Current: {current_temp:.1f}°C. Predicted in 24h: {predicted_temp:.1f}°C. Estimated time to critical: {time_to_failure}. Recommend immediate cooler inspection."
                        }
                    )
                    alerts_generated += 1
                    predictions.append(f"Cooler failure predicted in {time_to_failure}")
                
                elif predicted_temp > self.thresholds['temperature_motor']['warning']:
                    severity = 'Warning'
                    Alert.objects.get_or_create(
                        asset_id='Cooler',
                        timestamp__gte=timezone.now() - timedelta(minutes=10),
                        defaults={
                            'temperature': current_temp,
                            'vibration': vibs[-1] if vibs else 0,
                            'severity': severity,
                            'type_detail': 'Predictive: Early Warning',
                            'ai_diagnosis': f"⚠️ EARLY WARNING: Temperature increasing ({temp_slope:.3f}°C/reading). Current: {current_temp:.1f}°C. Predicted: {predicted_temp:.1f}°C in 24h. Schedule maintenance check."
                        }
                    )
                    alerts_generated += 1
                    predictions.append(f"Cooler warning: temp rising to {predicted_temp:.1f}°C")
        
        # Analyze Vibration Trend
        if len(vibs) >= 10:
            recent_vibs = vibs[-10:]
            is_increasing, vib_slope = self.analyze_trend(recent_vibs)
            current_vib = vibs[-1]
            
            predicted_vib = current_vib + (vib_slope * 48)
            
            if is_increasing and vib_slope > 0.05:
                if predicted_vib > self.thresholds['vibration_motor']['critical']:
                    hours_to_failure = (self.thresholds['vibration_motor']['critical'] - current_vib) / vib_slope * 0.5
                    
                    Alert.objects.get_or_create(
                        asset_id='Pump',
                        timestamp__gte=timezone.now() - timedelta(minutes=10),
                        defaults={
                            'temperature': temps[-1] if temps else 0,
                            'vibration': current_vib,
                            'severity': 'Critical',
                            'type_detail': 'Predictive: Vibration Escalating',
                            'ai_diagnosis': f"🔮 PREDICTIVE ALERT: Vibration increasing rapidly ({vib_slope:.3f}/reading). Current: {current_vib:.2f}. Predicted: {predicted_vib:.2f} in 24h. Pump bearing failure likely in ~{int(hours_to_failure)}h. URGENT: Inspect bearings."
                        }
                    )
                    alerts_generated += 1
                    predictions.append(f"Pump failure in ~{int(hours_to_failure)}h")
                
                elif predicted_vib > self.thresholds['vibration_motor']['warning']:
                    Alert.objects.get_or_create(
                        asset_id='Pump',
                        timestamp__gte=timezone.now() - timedelta(minutes=10),
                        defaults={
                            'temperature': temps[-1] if temps else 0,
                            'vibration': current_vib,
                            'severity': 'Warning',
                            'type_detail': 'Predictive: Vibration Trend',
                            'ai_diagnosis': f"⚠️ EARLY WARNING: Vibration trending up. Current: {current_vib:.2f}. Predicted: {predicted_vib:.2f}. Check pump alignment and bearings within 12 hours."
                        }
                    )
                    alerts_generated += 1
                    predictions.append(f"Pump vibration rising to {predicted_vib:.2f}")
        
        # Analyze Current Intensity Trend
        if len(currents) >= 10:
            recent_currents = currents[-10:]
            is_increasing, current_slope = self.analyze_trend(recent_currents)
            current_amp = currents[-1]
            
            predicted_amp = current_amp + (current_slope * 48)
            
            if is_increasing and current_slope > 0.05:
                if predicted_amp > self.thresholds['current_intensity']['critical']:
                    hours_to_overload = (self.thresholds['current_intensity']['critical'] - current_amp) / current_slope * 0.5
                    
                    Alert.objects.get_or_create(
                        asset_id='Motor',
                        timestamp__gte=timezone.now() - timedelta(minutes=10),
                        defaults={
                            'temperature': temps[-1] if temps else 0,
                            'vibration': vibs[-1] if vibs else 0,
                            'severity': 'Critical',
                            'type_detail': 'Predictive: Current Overload',
                            'ai_diagnosis': f"🔮 PREDICTIVE ALERT: Current draw increasing ({current_slope:.3f}A/reading). Current: {current_amp:.1f}A. Predicted: {predicted_amp:.1f}A in 24h. Motor overload expected in ~{int(hours_to_overload)}h. Check load and connections."
                        }
                    )
                    alerts_generated += 1
                    predictions.append(f"Motor overload in ~{int(hours_to_overload)}h")
        
        if alerts_generated > 0:
            summary = f"🔮 Predictive scan: {alerts_generated} future failures detected. {' | '.join(predictions)}"
        else:
            summary = f"✓ Predictive scan: All systems stable. No failures predicted in next 24h (analyzed {len(recent_data)} readings)"
        
        logger.info(summary)
        return summary
