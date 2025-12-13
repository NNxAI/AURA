# AURA System Architecture

This document describes the complete architecture of the AURA predictive maintenance system.

---

## 🎯 System Overview

AURA is a **real-time predictive maintenance platform** that:
1. Ingests sensor data from industrial equipment (conveyor belt motors)
2. Processes data through a machine learning pipeline
3. Generates alerts when anomalies are detected
4. Provides a real-time dashboard for maintenance teams

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           AURA ARCHITECTURE                              │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌──────────┐     ┌──────────────┐     ┌──────────────┐                 │
│  │  Sensor  │────▶│   Django     │────▶│   React      │                 │
│  │   Data   │     │   Backend    │     │   Frontend   │                 │
│  │  (Excel) │     │   (API)      │     │  (Dashboard) │                 │
│  └──────────┘     └──────┬───────┘     └──────────────┘                 │
│                          │                                               │
│                    ┌─────▼─────┐                                        │
│                    │    ML     │                                        │
│                    │  Pipeline │                                        │
│                    │ (Linear)  │                                        │
│                    └───────────┘                                        │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 🏛️ Component Architecture

### 1. Backend Services (Docker Compose)

```
docker-compose.yml
├── web (Django + Daphne)     Port: 8000
├── db (PostgreSQL 15)        Port: 5432
├── redis                     Port: 6379
├── celery_worker             (Background tasks)
└── celery_beat               (Scheduled tasks)
```

### 2. Django Application Structure

```
backend/
├── config/                   # Project configuration
│   ├── settings.py           # Django settings
│   ├── urls.py               # Root URL routing
│   ├── celery.py             # Celery configuration
│   └── asgi.py               # ASGI for WebSocket
│
├── core/                     # Main application
│   ├── models.py             # Database models
│   ├── views.py              # REST API endpoints
│   ├── serializers.py        # DRF serializers
│   ├── consumers.py          # WebSocket handlers
│   ├── tasks.py              # Celery background tasks
│   ├── signals.py            # Django signals
│   │
│   ├── services/             # Business logic
│   │   ├── prediction_service.py   # ML inference
│   │   └── simple_predictor.py     # Prediction utilities
│   │
│   ├── ml_models/            # Model artifacts
│   │   ├── linear_model.pkl        # Trained classifier
│   │   ├── linear_scaler.pkl       # Feature scaler
│   │   ├── linear_features.pkl     # Feature names
│   │   └── cutoff_date.txt         # Train/test split
│   │
│   └── management/commands/  # CLI commands
│       ├── train_linear_model.py   # Model training
│       ├── ingest_full_data.py     # Data ingestion
│       └── simulate_stream.py      # Real-time simulation
│
├── tags_mapping.json         # Column mapping configuration
├── Dataframemin.csv          # Sensor data (user-provided)
└── Suivi_des_arrets.xlsx     # Failure history (user-provided)
```

---

## 📊 Data Models

### Core Entities

```python
# SensorData - Time-series sensor readings
class SensorData(models.Model):
    timestamp: DateTimeField
    current_intensity: FloatField      # Ampérage (A)
    temperature_motor: FloatField      # Température moteur (°C)
    vibration_motor: FloatField        # Vibration moteur (mm/s)
    temperature_opposite: FloatField   # Température côté opposé (°C)
    vibration_opposite: FloatField     # Vibration côté opposé (mm/s)
    opening_flaps: FloatField          # Ouverture volets (%)

# FailureEvent - Historical breakdowns
class FailureEvent(models.Model):
    start_time: DateTimeField
    end_time: DateTimeField
    failure_type: CharField
    equipment: CharField
    description: TextField

# Alert - Generated predictions
class Alert(models.Model):
    timestamp: DateTimeField
    anomaly_score: FloatField          # 0-100%
    status: CharField                  # pending/acknowledged/resolved
    ai_diagnosis: TextField            # OpenRouter AI explanation
    technician_name: CharField
    technician_role: CharField

# NewFailureEvent - Manual failure entries
class NewFailureEvent(models.Model):
    timestamp: DateTimeField
    failure_type: CharField
    description: TextField
    source: CharField                  # 'manual'
    is_true_positive: BooleanField
```

---

## 🔄 Data Flow

### 1. Training Pipeline

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Excel Files   │────▶│   Data Loader   │────▶│  Feature        │
│ (Sensors/Fails) │     │  (ingest_full)  │     │  Engineering    │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                        ┌─────────────────┐     ┌────────▼────────┐
                        │   Model Files   │◀────│   Logistic      │
                        │   (.pkl)        │     │   Regression    │
                        └─────────────────┘     └─────────────────┘
```

### 2. Inference Pipeline

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Sensor Data   │────▶│   Scaler        │────▶│   Classifier    │
│   (Real-time)   │     │ (linear_scaler) │     │ (linear_model)  │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                        ┌─────────────────┐     ┌────────▼────────┐
                        │   WebSocket     │◀────│   Alert         │
                        │   Broadcast     │     │   Generation    │
                        └─────────────────┘     └─────────────────┘
```

### 3. Real-Time Communication

```
┌─────────────┐                              ┌─────────────┐
│   Browser   │◀──────── WebSocket ─────────▶│   Daphne    │
│  (React)    │          /ws/sensors/        │   (ASGI)    │
│             │          /ws/alerts/         │             │
└─────────────┘                              └─────────────┘
       │                                            │
       │ HTTP REST                                  │
       │ /api/*                                     │
       └────────────────────────────────────────────┘
```

---

## 🤖 ML Model: Logistic Regression

### Model Specification

| Property | Value |
|----------|-------|
| **Algorithm** | Logistic Regression (sklearn) |
| **Features** | 18 engineered features |
| **Target** | Binary (normal=0, failure=1) |
| **Class Weight** | Balanced (auto-computed) |
| **Threshold** | 0.5 (configurable) |

### Feature Engineering

```python
# Base sensor features (6)
['current_intensity', 'vibration_motor', 'vibration_opposite',
 'temperature_motor', 'temperature_opposite', 'amp_mean_1h']

# Rolling statistics per sensor (16) - 1h window
# For each of: vibration_motor, vibration_opposite, temperature_motor, temperature_opposite
['<sensor>_mean_1h', '<sensor>_max_1h', '<sensor>_std_1h']
```

**Total: 18 features**

### Training Process

1. **Data Loading**: Read sensor CSV + failure Excel
2. **Labeling**: Mark samples within 60min of failure as positive
3. **Splitting**: Temporal split at 2019-09-22 (no data leakage)
4. **Scaling**: StandardScaler on training data
5. **Training**: Balanced Logistic Regression
6. **Persistence**: Save model, scaler, features to .pkl

---

## 🌐 API Architecture

### REST Endpoints

| Endpoint | Method | Handler |
|----------|--------|---------|
| `/api/sensors/` | GET | `SensorDataViewSet` |
| `/api/alerts/` | GET, POST | `AlertViewSet` |
| `/api/alerts/<id>/` | PATCH, DELETE | `AlertViewSet` |
| `/api/failures/` | GET | `FailureEventViewSet` |
| `/api/all-failures/` | GET | `all_failures_api` |
| `/api/personnel/` | GET | `MaintenancePersonnelViewSet` |
| `/api/predict/` | POST | `predict_view` |
| `/api/live-data/` | GET | `live_dashboard_data` |
| `/api/chat/` | POST | `chat_api` |
| `/api/report-data/` | GET | `get_report_data` |
| `/api/alerts/<id>/validate/` | POST | `validate_alert` |

### WebSocket Channels

| Channel | Purpose |
|---------|---------|
| `ws/sensors/` | Real-time sensor broadcasts & alerts |

---

## 🖥️ Frontend Architecture

### Technology Stack

- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **Styling**: TailwindCSS
- **State**: React hooks
- **API Client**: Axios
- **WebSocket**: Native WebSocket API

### Page Structure

```
frontend/
├── pages/
│   ├── DiagnosticDashboard.tsx  # Main monitoring view
│   ├── Alerts.tsx               # Alert management
│   ├── BreakdownHistory.tsx     # Failure history
│   ├── HumanResources.tsx       # Team management
│   ├── Timeline.tsx             # Timeline view
│   └── Guide.tsx                # User guide
│
├── components/
│   ├── Sidebar.tsx              # Navigation
│   ├── AssistantWidget.tsx      # AI chat assistant
│   ├── StatCard.tsx             # Statistics cards
│   ├── Table.tsx                # Data tables
│   └── Toast.tsx                # Notifications
│
└── utils/
    ├── api.ts                   # Axios client
    └── pdfGenerator.ts          # PDF report generation
```

---

## 🔐 Security Considerations

1. **CORS**: Configured for frontend origin
2. **CSRF**: Django middleware enabled
3. **WebSocket**: Origin validation
4. **Database**: Credentials via environment variables
5. **API Keys**: OpenRouter key via environment variable

---

## 📈 Scalability

### Current Design
- Single Django instance with Daphne
- PostgreSQL for persistence
- Redis for channel layer
- Celery for async processing

### Future Scaling Options
- Horizontal scaling with Kubernetes
- Read replicas for database
- Redis cluster for high availability
- Load balancer for multiple web instances

---

## 🧪 Testing Strategy

| Layer | Tool | Location |
|-------|------|----------|
| Unit Tests | pytest | `core/tests.py` |
| API Tests | Django Test Client | `core/tests.py` |
| Integration | docker-compose | Manual |
| Frontend | Jest | `frontend/` |

---

## 📚 Related Documentation

- [README.md](./README.md) - Quick start guide
- [LINEAR_MODEL_DOCUMENTATION.md](./backend/LINEAR_MODEL_DOCUMENTATION.md) - Detailed ML model docs
