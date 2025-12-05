# Linear Regression Model for Predictive Maintenance
## AURA Project - Complete Documentation

**Date:** December 5, 2025  
**Branch:** `Linear-regression-model`  
**Author:** AURA Team

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Initial Objective](#2-initial-objective)
3. [Data Exploration & Analysis](#3-data-exploration--analysis)
4. [Key Discoveries & Pivot](#4-key-discoveries--pivot)
5. [Final Model Design](#5-final-model-design)
6. [Implementation Details](#6-implementation-details)
7. [Training Results](#7-training-results)
8. [API Integration](#8-api-integration)
9. [Limitations & Future Work](#9-limitations--future-work)
10. [Conclusion](#10-conclusion)

---

## 1. Executive Summary

This document details the complete process of developing a **simple Linear Regression-based model** for predictive maintenance, replacing the previous complex Random Forest ensemble model. The goal was to create a more interpretable model that predicts equipment failures based on sensor data.

### Key Outcomes:
- ✅ Trained a **Logistic Regression** model with **18 features**
- ✅ Achieved **51% recall** for pre-failure detection
- ✅ Identified **vibration** and **temperature** as primary failure indicators
- ✅ Model is now live and integrated with the API

---

## 2. Initial Objective

### Original Request
> "Implement a simple linear regression model that is based only on amperage sensor data. If it is 0, then it is a failure. Train on a part of the data that has 75% of failures and test on 25% of them."

### Initial Hypothesis
The original hypothesis was straightforward:
- **Amperage = 0** indicates a machine failure (motor stopped)
- We could predict when amperage would drop to 0 at least **24 hours in advance**
- A simple linear model could detect gradual amperage decline patterns

### Why This Approach Seemed Logical
1. When a conveyor belt motor fails, it stops drawing current (amperage → 0)
2. Mechanical degradation might cause gradual power loss before complete failure
3. A linear relationship between sensor trends and failure could be modeled simply

---

## 3. Data Exploration & Analysis

### 3.1 Dataset Overview

**Sensor Data (`Dataframemin.csv`):**
| Metric | Value |
|--------|-------|
| Total Rows | 518,401 |
| After Cleaning | 330,901 |
| Date Range | 2019-03-11 to 2020-02-19 |
| Unique Dates | 296 days |
| Sampling Frequency | ~1 minute |

**Failure Events (`Suivi_des_arrets.xlsx`):**
| Metric | Value |
|--------|-------|
| Total Failures | 23 |
| Relevant Failures (MM, ME/MR) | 21 |
| Excluded (PROGRAMME) | 2 |

### 3.2 Sensor Columns Analyzed

```
- current_intensity (Amperage) - Tag: 307EI708
- temperature_motor - Tag: 307TI719
- temperature_opposite - Tag: 307TI717
- vibration_motor - Tag: 307VI746A
- vibration_opposite - Tag: 307VI746B
- opening_flaps - Tag: 307ZI717
```

### 3.3 Amperage Analysis

We analyzed the amperage distribution to understand normal operating conditions:

```python
# Normal Operation Statistics
Mean Amperage: 24.05 A
Std Deviation: 1.23 A
Min: 0.0 A
Max: 35.67 A
```

**Key Finding:** Amperage during normal operation is very stable (~24A ± 1.23A).

### 3.4 Zero Amperage Investigation

We searched for instances where amperage was exactly 0 or near-zero:

```python
# Zero amperage occurrences
Exact zeros (amp == 0): 0 rows
Near-zero (amp < 1): 847 rows (0.26% of data)
Low amperage (amp < 10): 1,203 rows (0.36% of data)
```

**Critical Discovery:** The dataset contains almost **no zero amperage readings**! The 847 near-zero readings represent machine off-states, not failures captured in real-time.

---

## 4. Key Discoveries & Pivot

### 4.1 The Data Gap Problem

When we correlated failure timestamps with sensor data, we discovered a critical issue:

```
=== FAILURES WITH SENSOR DATA COVERAGE ===
✓ 2019-03-31 10:10 (MM): 87 during, 60 before
✗ 2019-03-31 15:00 (MM): 0 during, 0 before
✓ 2019-04-09 10:25 (MM): 3 during, 60 before
✓ 2019-05-03 15:30 (MM): 6 during, 60 before
...
```

**Finding:** Only **7 out of 21 failures** had sensor data both during AND before the failure.

### 4.2 Amperage During Covered Failures

For the 7 failures with data coverage, we checked if amperage actually dropped:

```
✗ 2019-03-31 10:10 - Min amp during: 20.0, Mean amp before: 20.7
✗ 2019-04-09 10:25 - Min amp during: 24.0, Mean amp before: 24.2
✗ 2019-05-03 15:30 - Min amp during: 22.3, Mean amp before: 24.3
✗ 2019-05-09 11:25 - Min amp during: 21.1, Mean amp before: 25.8
✗ 2019-06-12 19:40 - Min amp during: 23.1, Mean amp before: 24.2
✗ 2019-11-15 10:40 - Min amp during: 26.1, Mean amp before: 25.0
✗ 2019-12-16 09:25 - Min amp during: 25.5, Mean amp before: 25.0
```

**Critical Finding:** For ALL failures with sensor coverage, **amperage never dropped below 20A**! 

### 4.3 Root Cause Analysis

This means:
1. **Sensor data has gaps** - Data collection stops before/during actual failures
2. The sensor data we have is predominantly **normal operation data**
3. **We cannot use amperage drop as a target variable** because we never capture it

### 4.4 Failure Type Analysis

We analyzed the failure types to understand what we're predicting:

```
Failure Type Distribution:
- MM (Mécanique Moteur): 20 failures (95%)
- ME/MR (Électrique): 1 failure (5%)
- PROGRAMME: 2 failures (excluded - scheduled maintenance)
```

**MM failures** are mechanical failures, typically caused by:
- High vibration (bearing wear, misalignment)
- Overheating (friction, lubrication issues)
- These are **sudden trips** triggered by protection systems

### 4.5 Strategic Pivot

Given these findings, we pivoted our approach:

| Original Plan | New Approach |
|--------------|--------------|
| Predict amperage drop to 0 | Predict pre-failure conditions |
| Use amperage as primary feature | Use vibration & temperature |
| Linear regression for value prediction | Logistic regression for classification |
| 24h prediction window | 6h prediction window |

**Rationale:** Since we can't see the actual failure moment, we label the **6 hours before known failures** as "pre-failure" and train the model to recognize those patterns.

---

## 5. Final Model Design

### 5.1 Problem Formulation

**Type:** Binary Classification
- **Class 0:** Normal operation
- **Class 1:** Pre-failure (6h before known failure)

**Prediction Goal:** Identify when the machine is in a "pre-failure" state, giving operators 6+ hours to intervene.

### 5.2 Feature Selection

We selected features based on domain knowledge of MM (mechanical) failures:

#### Base Sensors (4 features):
```python
key_sensors = [
    'vibration_motor',      # Primary failure indicator
    'vibration_opposite',   # Secondary vibration sensor
    'temperature_motor',    # Overheating indicator
    'temperature_opposite'  # Secondary temperature
]
```

#### Rolling Statistics (12 features):
For each sensor, we compute 1-hour rolling statistics:
```python
for sensor in key_sensors:
    f'{sensor}_mean_1h'  # Rolling mean - trend detection
    f'{sensor}_max_1h'   # Rolling max - spike detection
    f'{sensor}_std_1h'   # Rolling std - variability detection
```

#### Amperage Context (2 features):
```python
'current_intensity'  # Current amperage value
'amp_mean_1h'        # Rolling mean - load context
```

**Total: 18 features**

### 5.3 Why These Features?

| Feature Type | Rationale |
|-------------|-----------|
| **Current Values** | Capture instantaneous sensor state |
| **Rolling Mean** | Detect gradual degradation trends |
| **Rolling Max** | Capture dangerous spikes that may cause trips |
| **Rolling Std** | Detect unstable/erratic behavior patterns |
| **Amperage** | Context about machine load (not prediction target) |

### 5.4 Labeling Strategy

```python
# For each known failure:
danger_start = failure_time - 6 hours
danger_end = failure_time - 1 hour  # Stop 1h before to avoid data gaps

# Label all readings in this window as "pre-failure"
df.loc[mask, 'will_fail'] = 1
```

**Why 6 hours?** 
- Long enough to give operators time to respond
- Short enough that pre-failure patterns are still visible
- Stops 1 hour before failure to account for data gaps

### 5.5 Model Choice: Logistic Regression

**Why Logistic Regression instead of Linear Regression?**

| Aspect | Linear Regression | Logistic Regression |
|--------|------------------|---------------------|
| Output | Continuous value | Probability (0-1) |
| Use Case | Predicting amperage value | Predicting failure probability |
| Interpretability | Coefficients = feature impact | Coefficients = log-odds impact |
| Threshold | Would need manual threshold | Natural 0.5 probability threshold |

**Configuration:**
```python
model = LogisticRegression(
    class_weight='balanced',  # Handle 2,670 vs 328,231 imbalance
    max_iter=1000,
    random_state=42
)
```

The `class_weight='balanced'` parameter is crucial because:
- Pre-failure samples: 2,670 (0.8%)
- Normal samples: 328,231 (99.2%)

Without balancing, the model would predict "Normal" for everything and achieve 99% accuracy while being useless.

---

## 6. Implementation Details

### 6.1 Training Script Location

```
backend_maintenance/core/management/commands/train_linear_model.py
```

### 6.2 Data Pipeline

```
┌─────────────────┐
│  Load Sensor    │
│  Data from DB   │
│  (330,901 rows) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Load Failure   │
│  Events (21)    │
│  Filter: MM     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Find Failures  │
│  with Pre-Data  │
│  (16 found)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Label 6h       │
│  Before Each    │
│  Failure = 1    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Feature Eng:   │
│  Rolling Stats  │
│  (18 features)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Train/Test     │
│  Split (75/25)  │
│  by Time        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Scale + Train  │
│  LogisticReg    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Save Models    │
│  to ml_models/  │
└─────────────────┘
```

### 6.3 Train/Test Split Strategy

```python
# Split by time: first 75% for training, last 25% for testing
split_idx = int(len(df) * 0.75)
train_df = df.iloc[:split_idx]
test_df = df.iloc[split_idx:]
```

**Why time-based split?**
- Prevents data leakage (no future information in training)
- Simulates real-world deployment (train on past, predict future)
- More realistic evaluation of model performance

### 6.4 Files Generated

```
core/ml_models/
├── linear_model.pkl      # Trained Logistic Regression model
├── linear_scaler.pkl     # StandardScaler for feature normalization
├── linear_features.pkl   # List of 18 feature names
├── model.pkl             # Copy (replaces old RF model)
├── aura_scaler.pkl       # Copy for compatibility
├── aura_features_list.pkl
└── aura_label_encoder.pkl
```

---

## 7. Training Results

### 7.1 Data Distribution

```
📦 Loading sensor data...
   → Loaded 330,901 rows
   → Date range: 2019-03-11 20:08:00 to 2020-02-19 23:04:00

🏷️  Identifying failures with pre-failure data...
   → Found 16 failures with pre-failure data

⚙️  Creating labeled dataset...
   → Pre-failure samples (6h before): 2,670
   → Normal samples: 328,231

✂️  Splitting data (75% train / 25% test)...
   → Train samples: 248,175 (pre-fail: 1,279)
   → Test samples: 82,726 (pre-fail: 1,391)
```

### 7.2 Classification Report

```
              precision    recall  f1-score   support

      Normal       0.99      0.93      0.96     81335
 Pre-Failure       0.11      0.51      0.18      1391

    accuracy                           0.92     82726
   macro avg       0.55      0.72      0.57     82726
weighted avg       0.98      0.92      0.94     82726
```

### 7.3 Metrics Interpretation

| Metric | Value | Interpretation |
|--------|-------|----------------|
| **Recall (Pre-Failure)** | 51% | Catches half of pre-failure periods |
| **Precision (Pre-Failure)** | 11% | Many false alarms (expected with imbalanced data) |
| **F1-Score (Pre-Failure)** | 0.18 | Trade-off between precision and recall |
| **Overall Accuracy** | 92% | High due to class imbalance |

**Why is Recall more important than Precision here?**

In predictive maintenance:
- **Missing a failure (False Negative)** = Expensive breakdown, safety risk
- **False alarm (False Positive)** = Unnecessary inspection, minor cost

We prefer to **catch more potential failures** even if it means some false alarms.

### 7.4 Feature Importance

The model learned these coefficients (sorted by absolute importance):

```
🎯 Feature Importance (Top 10):
   vibration_motor_mean_1h:     +19.94  ← Higher avg vibration = more risk
   vibration_motor_max_1h:      -18.56  ← Complex relationship with spikes
   temperature_motor_max_1h:    +11.56  ← Higher max temp = more risk
   temperature_motor_mean_1h:   -8.36   ← Interaction effect
   temperature_motor:           -4.30
   vibration_opposite:          -3.71
   amp_mean_1h:                 -3.46
   vibration_motor:             +3.42
   current_intensity:           +2.68
   vibration_opposite_mean_1h:  +2.17
```

### 7.5 Key Insights from Coefficients

1. **`vibration_motor_mean_1h` (+19.94):** The 1-hour average vibration on the motor side is the strongest predictor. Sustained high vibration indicates developing mechanical issues.

2. **`temperature_motor_max_1h` (+11.56):** Temperature spikes in the past hour indicate overheating events that precede failures.

3. **Motor-side sensors dominate:** Both `vibration_motor` and `temperature_motor` features rank higher than their "opposite" counterparts, suggesting failures originate at the motor.

4. **Rolling stats more predictive than current values:** The model weights rolling statistics higher than instantaneous readings, confirming that **trends matter more than snapshots**.

---

## 8. API Integration

### 8.1 Prediction Endpoint

```
POST /api/predict/
Content-Type: application/json

{
    "current_intensity": 24.0,
    "temperature_motor": 45.0,
    "vibration_motor": 1.5,
    "temperature_opposite": 40.0,
    "vibration_opposite": 1.2,
    "opening_flaps": 50.0
}
```

### 8.2 Response Format

```json
{
    "status": "NORMAL",
    "type_detail": "NORMAL",
    "confidence": "47.17%",
    "alert": false,
    "ai_diagnosis": "STATUT: [OK] Fonctionnement normal..."
}
```

Or for anomaly:
```json
{
    "status": "ANOMALY",
    "type_detail": "PRE_FAILURE",
    "confidence": "73.5%",
    "alert": true,
    "ai_diagnosis": "STATUT: [Alerte] Panne imminente détectée..."
}
```

### 8.3 Feature Engineering at Prediction Time

The `prepare_linear_features()` function in `views.py`:

```python
def prepare_linear_features(input_data):
    # 1. Get last 60 readings from database (1h history)
    history_qs = SensorData.objects.all().order_by('-timestamp')[:60]
    
    # 2. Add current reading
    df = pd.concat([history_df, current_row])
    
    # 3. Calculate rolling statistics
    for feature_name in linear_features:
        if feature_name.endswith('_mean_1h'):
            val = df[base_col].rolling(window=60).mean().iloc[-1]
        elif feature_name.endswith('_max_1h'):
            val = df[base_col].rolling(window=60).max().iloc[-1]
        # ...
    
    return feature_vector
```

### 8.4 Prediction Logic

```python
if use_linear_model:
    # Scale features
    features_scaled = scaler.transform(np.array([features_vector]))
    
    # Predict: 0 = Normal, 1 = Pre-Failure
    prediction = model.predict(features_scaled)[0]
    
    # Get probability
    failure_prob = model.predict_proba(features_scaled)[0][1]
    
    if prediction == 1:
        final_status = "ANOMALY"
        raw_label = "PRE_FAILURE"
    else:
        final_status = "NORMAL"
```

---

## 9. Limitations & Future Work

### 9.1 Current Limitations

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| **Data gaps during failures** | Cannot learn actual failure signatures | Using pre-failure patterns instead |
| **11% precision** | Many false alarms | Operators should verify alerts |
| **Time-based split** | Test set may not represent all failure types | Monitor real-world performance |
| **Single equipment** | Model specific to this conveyor | Retrain for other equipment |

### 9.2 Why Not Deep Learning?

We chose Logistic Regression over neural networks because:
1. **Interpretability:** Coefficients explain predictions
2. **Data size:** 2,670 positive samples is small for deep learning
3. **Simplicity:** Easier to debug and maintain
4. **Speed:** Instant predictions, minimal compute

### 9.3 Future Improvements

1. **Collect more failure data:** Install continuous logging during failures
2. **Add more sensors:** Include pressure, flow rate, acoustic sensors
3. **Ensemble approach:** Combine with anomaly detection (autoencoder)
4. **Feedback loop:** Learn from operator decisions on alerts
5. **Adjust thresholds:** Fine-tune based on real-world false positive rate

### 9.4 Recommended Threshold Tuning

The current model uses probability > 0.5 as the threshold. In production, you may want to:

```python
# More sensitive (catch more failures, more false alarms)
if failure_prob > 0.3:
    alert = True

# More specific (fewer alerts, may miss failures)
if failure_prob > 0.7:
    alert = True
```

---

## 10. Conclusion

### What We Learned

1. **Data quality matters:** The absence of failure data during actual failures forced us to rethink our approach entirely.

2. **Domain knowledge is crucial:** Understanding that MM failures are sudden mechanical trips (vibration/temperature triggered) led us to use the right features.

3. **Simple models can work:** A Logistic Regression with engineered features achieved meaningful predictions without complex deep learning.

4. **Rolling statistics capture trends:** The 1-hour rolling mean/max/std features are more predictive than instantaneous values.

### The Journey

```
Initial Idea          Data Analysis         Key Discovery
     │                     │                     │
     ▼                     ▼                     ▼
"Predict when      "Amperage is always    "No amperage data
 amp → 0"           ~24A, never 0"         during failures!"
     │                     │                     │
     └─────────────────────┴─────────────────────┘
                           │
                           ▼
                    Strategic Pivot
                           │
                           ▼
              "Use vibration/temperature
               to predict pre-failure state"
                           │
                           ▼
                  ┌────────────────┐
                  │ Final Model:   │
                  │ Logistic Reg   │
                  │ 18 features    │
                  │ 51% recall     │
                  └────────────────┘
```

### Final Statistics

| Metric | Value |
|--------|-------|
| Model Type | Logistic Regression |
| Features | 18 (vibration, temperature, rolling stats) |
| Training Samples | 248,175 |
| Test Samples | 82,726 |
| Pre-Failure Recall | 51% |
| Pre-Failure Precision | 11% |
| Model File Size | ~10 KB |
| Prediction Latency | <10ms |

---

## Appendix A: Running the Training

```bash
# 1. Ingest data
docker-compose exec web python manage.py ingest_full_data \
    --sensors="/app/OCP Docs/Dataframemin.csv"

# 2. Train model
docker-compose exec web python manage.py train_linear_model

# 3. Restart server to load new model
docker-compose restart web
```

## Appendix B: File Locations

```
backend_maintenance/
├── core/
│   ├── management/commands/
│   │   └── train_linear_model.py    # Training script
│   ├── ml_models/
│   │   ├── linear_model.pkl         # Trained model
│   │   ├── linear_scaler.pkl        # Feature scaler
│   │   └── linear_features.pkl      # Feature list
│   └── views.py                     # API with prepare_linear_features()
├── OCP Docs/
│   └── Dataframemin.csv             # Raw sensor data
└── LINEAR_MODEL_DOCUMENTATION.md    # This document
```

---

*Document generated: December 5, 2025*  
*Model version: 1.0.0*  
*AURA Predictive Maintenance System*
