"""
Django management command to train the LSTM Attention model for predictive maintenance.
"""
import os
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent
from predictive_core.model import LSTMattn
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Train LSTM with Attention model on sensor data for fault prediction'

    def add_arguments(self, parser):
        parser.add_argument(
            '--epochs',
            type=int,
            default=10,
            help='Number of training epochs'
        )
        parser.add_argument(
            '--seq-length',
            type=int,
            default=50,
            help='Sequence length for training'
        )

    def handle(self, *args, **options):
        epochs = options['epochs']
        seq_length = options['seq_length']
        
        self.stdout.write("🔧 Starting LSTM Model Training for Predictive Maintenance...")
        
        # Check if we have data
        sensor_count = SensorData.objects.count()
        failure_count = FailureEvent.objects.count()
        
        self.stdout.write(f"📊 Data available:")
        self.stdout.write(f"   - Sensor records: {sensor_count}")
        self.stdout.write(f"   - Failure events: {failure_count}")
        
        if sensor_count < seq_length:
            self.stdout.write(self.style.ERROR(f"❌ Insufficient data. Need at least {seq_length} sensor records."))
            return
        
        # Prepare training data
        self.stdout.write("📦 Preparing training data...")
        X_train, y_train = self.prepare_training_data(seq_length)
        
        if X_train is None or len(X_train) == 0:
            self.stdout.write(self.style.ERROR("❌ No training data could be prepared."))
            return
        
        self.stdout.write(f"✅ Prepared {len(X_train)} training sequences")
        
        # Initialize model
        self.stdout.write("🤖 Initializing LSTM model...")
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        model = LSTMattn(input_dim=9, hidden_dim=20, num_layers=1, output_dim=4)
        model = model.to(device)
        
        # Loss functions for each component (different number of classes)
        criterions = [
            nn.CrossEntropyLoss(),  # Cooler: 3 classes
            nn.CrossEntropyLoss(),  # Valve: 4 classes
            nn.CrossEntropyLoss(),  # Pump: 3 classes
            nn.CrossEntropyLoss(),  # Accumulator: 4 classes
        ]
        
        optimizer = optim.Adam(model.parameters(), lr=0.001)
        
        # Training loop
        self.stdout.write(f"🏋️ Training for {epochs} epochs...")
        model.train()
        
        for epoch in range(epochs):
            total_loss = 0
            
            # Shuffle data
            indices = np.random.permutation(len(X_train))
            
            for idx in indices:
                x = torch.FloatTensor(X_train[idx]).unsqueeze(0).to(device)
                y = [torch.LongTensor([y_train[idx][i]]).to(device) for i in range(4)]
                
                optimizer.zero_grad()
                outputs = model(x)
                
                # Calculate loss for each component
                losses = [criterions[i](outputs[i], y[i]) for i in range(4)]
                loss = sum(losses) / 4
                
                loss.backward()
                optimizer.step()
                
                total_loss += loss.item()
            
            avg_loss = total_loss / len(X_train)
            self.stdout.write(f"   Epoch {epoch+1}/{epochs} - Loss: {avg_loss:.4f}")
        
        # Save model
        checkpoint_dir = os.path.join(settings.BASE_DIR, 'predictive_core', 'checkpoints')
        os.makedirs(checkpoint_dir, exist_ok=True)
        checkpoint_path = os.path.join(checkpoint_dir, 'best_model.pth')
        
        torch.save(model.state_dict(), checkpoint_path)
        self.stdout.write(self.style.SUCCESS(f"✅ Model saved to: {checkpoint_path}"))
        
        # Test prediction
        self.stdout.write("\n🧪 Testing model with sample prediction...")
        model.eval()
        with torch.no_grad():
            test_x = torch.FloatTensor(X_train[0]).unsqueeze(0).to(device)
            test_outputs = model(test_x)
            
            components = ['Cooler', 'Valve', 'Pump', 'Accumulator']
            for i, name in enumerate(components):
                pred = torch.argmax(test_outputs[i], dim=1).item()
                self.stdout.write(f"   {name}: Predicted severity = {pred}")
        
        self.stdout.write(self.style.SUCCESS("\n✅ Training completed successfully!"))

    def prepare_training_data(self, seq_length=50):
        """
        Prepare sequences of sensor data with labels based on failures.
        Returns normalized sequences and corresponding labels.
        """
        # Get all sensor data ordered by timestamp
        all_sensors = list(SensorData.objects.order_by('timestamp').values(
            'timestamp', 'current_intensity', 'temperature_motor', 'vibration_motor',
            'temperature_opposite', 'vibration_opposite', 'opening_flaps', 'extra_data'
        ))
        
        if len(all_sensors) < seq_length:
            return None, None
        
        # Get failure events
        failures = list(FailureEvent.objects.all().values('start_time', 'end_time', 'failure_type'))
        
        X = []
        y = []
        
        # Create sequences
        for i in range(len(all_sensors) - seq_length):
            sequence = all_sensors[i:i+seq_length]
            
            # Extract features (skip timestamp)
            seq_data = []
            for record in sequence:
                extra = record.get('extra_data') or {}
                features = [
                    record.get('current_intensity') or 0.0,
                    record.get('temperature_motor') or 0.0,
                    record.get('vibration_motor') or 0.0,
                    record.get('temperature_opposite') or 0.0,
                    record.get('vibration_opposite') or 0.0,
                    record.get('opening_flaps') or 0.0,
                    extra.get('feature_7', 0.0),
                    extra.get('feature_8', 0.0),
                    extra.get('feature_9', 0.0),
                ]
                seq_data.append(features)
            
            # Check if this sequence overlaps with any failure
            seq_end_time = sequence[-1]['timestamp']
            
            # Initialize labels (0 = healthy for all components)
            labels = [0, 0, 0, 0]  # [Cooler, Valve, Pump, Accumulator]
            
            # Check for failures within prediction window (next hour)
            prediction_window = seq_end_time + timedelta(hours=1)
            
            for failure in failures:
                if failure['start_time'] <= prediction_window:
                    if failure['end_time'] is None or failure['end_time'] >= seq_end_time:
                        # Assign severity based on failure type
                        failure_type = failure['failure_type'].upper()
                        if 'COOLER' in failure_type or 'REFROID' in failure_type:
                            labels[0] = min(2, labels[0] + 1)  # Cooler has 3 classes (0,1,2)
                        elif 'VALVE' in failure_type or 'VANNE' in failure_type:
                            labels[1] = min(3, labels[1] + 1)  # Valve has 4 classes
                        elif 'PUMP' in failure_type or 'POMPE' in failure_type:
                            labels[2] = min(2, labels[2] + 1)  # Pump has 3 classes
                        elif 'ACCUM' in failure_type:
                            labels[3] = min(3, labels[3] + 1)  # Accumulator has 4 classes
            
            X.append(seq_data)
            y.append(labels)
        
        # Convert to numpy arrays
        X = np.array(X, dtype=np.float32)
        y = np.array(y, dtype=np.int64)
        
        # Normalize features (simple min-max normalization)
        X_flat = X.reshape(-1, X.shape[-1])
        X_min = X_flat.min(axis=0)
        X_max = X_flat.max(axis=0)
        X_range = X_max - X_min
        X_range[X_range == 0] = 1  # Avoid division by zero
        
        X = (X - X_min) / X_range
        
        self.stdout.write(f"   - Created {len(X)} sequences of length {seq_length}")
        self.stdout.write(f"   - Label distribution: Cooler={np.unique(y[:,0], return_counts=True)}")
        
        return X, y
