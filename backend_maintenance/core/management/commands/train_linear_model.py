"""
Linear Regression Model for Failure Prediction
==============================================
Predicts failures based on vibration and temperature sensor trends.

KEY DATA INSIGHT:
- Sensor data has gaps - we DON'T have data during actual failures
- But we DO have data BEFORE some failures
- Strategy: Label data 6-24h before known failures as "pre-failure"
"""

import os
import pandas as pd
import joblib
import numpy as np
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent

from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report


class Command(BaseCommand):
    help = 'Train a simple Linear Regression model for failure prediction based on vibration/temperature'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('>>> Training Linear Model for Failure Prediction...'))
        
        # ====================================================
        # 1. LOAD DATA
        # ====================================================
        self.stdout.write('\n📦 1. Loading sensor data...')
        
        base_cols = [
            'current_intensity',
            'temperature_motor',
            'temperature_opposite', 
            'vibration_motor',
            'vibration_opposite',
        ]
        
        qs = SensorData.objects.all().values('timestamp', *base_cols)
        df = pd.DataFrame(list(qs))
        
        if df.empty:
            self.stdout.write(self.style.ERROR('No data found. Run ingest_full_data first.'))
            return
        
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        # Remove timezone info for easier comparison
        if df['timestamp'].dt.tz is not None:
            df['timestamp'] = df['timestamp'].dt.tz_localize(None)
        df = df.sort_values('timestamp').reset_index(drop=True)
        
        # Convert to numeric
        for col in base_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Drop rows with missing critical sensors
        df = df.dropna(subset=['vibration_motor', 'temperature_motor', 'current_intensity'])
        
        self.stdout.write(f'   → Loaded {len(df):,} rows')
        self.stdout.write(f'   → Date range: {df["timestamp"].min()} to {df["timestamp"].max()}')
        
        # ====================================================
        # 2. IDENTIFY FAILURES WITH DATA BEFORE THEM
        # ====================================================
        self.stdout.write('\n🏷️  2. Identifying failures with pre-failure data...')
        
        failures = FailureEvent.objects.filter(failure_type='MM').order_by('start_time')
        
        # Only include MM failures (mechanical failures)
        valid_failures = []
        for f in failures:
            start = pd.Timestamp(f.start_time).tz_localize(None)
            
            # Check if we have data 6-24h before this failure
            # (We want to train on data that exists BEFORE the failure)
            window_start = start - pd.Timedelta(hours=24)
            window_end = start - pd.Timedelta(hours=1)  # Stop 1h before failure
            
            mask = (df['timestamp'] >= window_start) & (df['timestamp'] <= window_end)
            prefail_data = df[mask]
            
            if len(prefail_data) >= 60:  # At least 1 hour of data before
                valid_failures.append({
                    'start': start,
                    'type': f.failure_type,
                    'data_points': len(prefail_data)
                })
                self.stdout.write(f'   ✓ Failure {start.strftime("%Y-%m-%d %H:%M")}: {len(prefail_data)} data points before')
        
        self.stdout.write(f'   → Found {len(valid_failures)} failures with pre-failure data')
        
        if len(valid_failures) < 2:
            self.stdout.write(self.style.WARNING('Not enough failures with data. Need at least 2.'))
            return
        
        # ====================================================
        # 3. CREATE LABELED DATASET
        # ====================================================
        self.stdout.write('\n⚙️  3. Creating labeled dataset...')
        
        # Label: 1 = pre-failure (6h before failure), 0 = normal
        df['will_fail'] = 0
        
        for failure in valid_failures:
            # Mark 6h before failure as "will_fail"
            danger_start = failure['start'] - pd.Timedelta(hours=6)
            danger_end = failure['start'] - pd.Timedelta(hours=1)
            
            mask = (df['timestamp'] >= danger_start) & (df['timestamp'] < danger_end)
            df.loc[mask, 'will_fail'] = 1
        
        fail_count = df['will_fail'].sum()
        normal_count = len(df) - fail_count
        self.stdout.write(f'   → Pre-failure samples (6h before): {fail_count:,}')
        self.stdout.write(f'   → Normal samples: {normal_count:,}')
        
        if fail_count < 100:
            self.stdout.write(self.style.WARNING(f'Only {fail_count} pre-failure samples. Model may not be accurate.'))
        
        # ====================================================
        # 4. FEATURE ENGINEERING (SIMPLE)
        # ====================================================
        self.stdout.write('\n🔧 4. Feature engineering...')
        
        # Features: current values + short-term rolling stats
        WINDOW = 60  # 1 hour rolling window (assuming 1-min data)
        
        # Key sensors for failure prediction
        key_sensors = ['vibration_motor', 'vibration_opposite', 'temperature_motor', 'temperature_opposite']
        
        feature_cols = []
        
        for col in key_sensors:
            # Current value
            feature_cols.append(col)
            
            # Rolling mean (1h)
            df[f'{col}_mean_1h'] = df[col].rolling(window=WINDOW, min_periods=1).mean()
            feature_cols.append(f'{col}_mean_1h')
            
            # Rolling max (1h) - important for detecting spikes
            df[f'{col}_max_1h'] = df[col].rolling(window=WINDOW, min_periods=1).max()
            feature_cols.append(f'{col}_max_1h')
            
            # Rolling std (1h) - variability
            df[f'{col}_std_1h'] = df[col].rolling(window=WINDOW, min_periods=1).std().fillna(0)
            feature_cols.append(f'{col}_std_1h')
        
        # Also include amperage as a feature
        df['amp_mean_1h'] = df['current_intensity'].rolling(window=WINDOW, min_periods=1).mean()
        feature_cols.append('current_intensity')
        feature_cols.append('amp_mean_1h')
        
        self.stdout.write(f'   → Created {len(feature_cols)} features')
        
        # Drop NaN rows from rolling
        df = df.dropna(subset=feature_cols)
        
        # ====================================================
        # 5. TRAIN/TEST SPLIT
        # ====================================================
        self.stdout.write('\n✂️  5. Splitting data (75% train / 25% test)...')
        
        # Split by time: first 75% of data for training
        split_idx = int(len(df) * 0.75)
        train_df = df.iloc[:split_idx].copy()
        test_df = df.iloc[split_idx:].copy()
        
        self.stdout.write(f'   → Train samples: {len(train_df):,} (pre-fail: {train_df["will_fail"].sum():,})')
        self.stdout.write(f'   → Test samples: {len(test_df):,} (pre-fail: {test_df["will_fail"].sum():,})')
        
        # ====================================================
        # 6. TRAIN LOGISTIC REGRESSION
        # ====================================================
        self.stdout.write('\n🤖 6. Training Logistic Regression model...')
        
        X_train = train_df[feature_cols]
        y_train = train_df['will_fail']
        X_test = test_df[feature_cols]
        y_test = test_df['will_fail']
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Balance classes with class_weight
        model = LogisticRegression(
            class_weight='balanced',  # Handle imbalanced data
            max_iter=1000,
            random_state=42
        )
        model.fit(X_train_scaled, y_train)
        
        # ====================================================
        # 7. EVALUATE
        # ====================================================
        self.stdout.write('\n📊 7. Evaluation...')
        
        y_pred = model.predict(X_test_scaled)
        
        self.stdout.write('\nClassification Report:')
        print(classification_report(y_test, y_pred, target_names=['Normal', 'Pre-Failure']))
        
        # Feature importance (coefficients)
        self.stdout.write('\n🎯 Feature Importance (Top 10):')
        coef_df = pd.DataFrame({
            'feature': feature_cols,
            'coefficient': model.coef_[0]
        }).sort_values('coefficient', key=abs, ascending=False)
        
        for _, row in coef_df.head(10).iterrows():
            sign = '+' if row['coefficient'] > 0 else ''
            self.stdout.write(f'   {row["feature"]}: {sign}{row["coefficient"]:.4f}')
        
        # ====================================================
        # 8. SAVE MODEL
        # ====================================================
        self.stdout.write('\n💾 8. Saving model...')
        
        models_dir = os.path.join(settings.BASE_DIR, 'core/ml_models')
        os.makedirs(models_dir, exist_ok=True)
        
        # Save as linear model
        joblib.dump(model, os.path.join(models_dir, 'linear_model.pkl'))
        joblib.dump(scaler, os.path.join(models_dir, 'linear_scaler.pkl'))
        joblib.dump(feature_cols, os.path.join(models_dir, 'linear_features.pkl'))
        
        # Also save as the main model (replacing RF)
        joblib.dump(model, os.path.join(models_dir, 'model.pkl'))
        joblib.dump(scaler, os.path.join(models_dir, 'aura_scaler.pkl'))
        joblib.dump(feature_cols, os.path.join(models_dir, 'aura_features_list.pkl'))
        
        # Create simple label encoder for NORMAL/ANOMALY output
        from sklearn.preprocessing import LabelEncoder
        le = LabelEncoder()
        le.fit(['NORMAL', 'MM'])
        joblib.dump(le, os.path.join(models_dir, 'aura_label_encoder.pkl'))
        
        self.stdout.write(self.style.SUCCESS('\n✅ Linear Model Training Complete!'))
        self.stdout.write(f'   📁 Models saved to: {models_dir}')
        self.stdout.write(f'   📈 Features: {len(feature_cols)}')
        self.stdout.write(f'   🎯 Model: Logistic Regression (binary classification)')
        self.stdout.write(f'   ⚡ Prediction: will_fail (0=Normal, 1=Pre-Failure)')
