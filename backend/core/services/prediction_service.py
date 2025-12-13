import torch
import numpy as np
import os
from django.conf import settings
from core.models import SensorData, Alert
from predictive_core.model import LSTMattn

class MaintenancePredictor:
    def __init__(self):
        self.model = LSTMattn(input_dim=9, hidden_dim=20)
        # Load weights (Ensure 'best_model.pth' exists in this path)
        checkpoint_path = os.path.join(settings.BASE_DIR, 'predictive_core', 'checkpoints', 'best_model.pth')
        if os.path.exists(checkpoint_path):
            self.model.load_state_dict(torch.load(checkpoint_path, map_location=torch.device('cpu')))
            self.model.eval()
        else:
            print(f"Warning: Model checkpoint not found at {checkpoint_path}")

    def get_data_tensor(self):
        # Fetch last 50 records
        qs = SensorData.objects.order_by('-timestamp')[:50]
        if len(qs) < 50: return None
        
        # Convert to numpy array (Reverse to get chronological order)
        # Using actual SensorData model fields (6 fields) + 3 extras = 9 total
        data = [[
            d.current_intensity or 0.0,
            d.temperature_motor or 0.0, 
            d.vibration_motor or 0.0,
            d.temperature_opposite or 0.0,
            d.vibration_opposite or 0.0,
            d.opening_flaps or 0.0,
            # Add 3 more features from extra_data if available, else 0
            d.extra_data.get('feature_7', 0.0) if d.extra_data else 0.0,
            d.extra_data.get('feature_8', 0.0) if d.extra_data else 0.0,
            d.extra_data.get('feature_9', 0.0) if d.extra_data else 0.0
        ] for d in reversed(qs)]
        
        # Convert to Tensor (Batch=1, Seq=50, Channels=9)
        return torch.tensor(np.array(data), dtype=torch.float32).unsqueeze(0)

    def predict_and_alert(self):
        input_tensor = self.get_data_tensor()
        if input_tensor is None: return "Insufficient Data"

        with torch.no_grad():
            outputs = self.model(input_tensor) # Tuple of 4 outputs
            
        components = ['Cooler', 'Valve', 'Pump', 'Accumulator']
        alerts_generated = 0
        
        for i, name in enumerate(components):
            severity = torch.argmax(outputs[i], dim=1).item()
            if severity > 0: # 0 = Healthy
                Alert.objects.create(
                    component=name, 
                    severity=str(severity),
                    message=f"Predictive Fault Detected: {name} (Severity {severity})"
                )
                alerts_generated += 1
        
        return f"Scan complete. Alerts generated: {alerts_generated}"
