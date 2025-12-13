<img width="1600" height="900" alt="image" src="https://github.com/user-attachments/assets/e162772a-6c0c-4171-9937-3b7cfb7a6b2c" />


**AURA** is an AI powered predictive maintenance platform for industrial equipment, specifically designed for Industrial exhaust fan monitoring in phosphate mining operations.

## ▶️ Demo

[![AURA Demo](https://img.youtube.com/vi/l4eQ-mApxoY/hqdefault.jpg)](https://www.youtube.com/watch?v=l4eQ-mApxoY)

Demo: AURA predictive maintenance platform — watch on YouTube

## 🏗️ Project Structure

```
AURA/
├── backend_maintenance/     # Django API + ML Pipeline
│   ├── config/              # Django settings, ASGI, Celery
│   ├── core/                # Main application (models, views, ML)
│   │   ├── management/commands/    # CLI commands (training, simulation)
│   │   ├── ml_models/              # Trained model artifacts (.pkl)
│   │   ├── services/               # Prediction services
│   │   └── utils/                  # Data cleaning utilities
│   ├── OCP_Docs/            # OCP sensor documentation
│   └── docker-compose.yml   # Full stack deployment
├── front_end/               # React/TypeScript dashboard
│   ├── components/          # Reusable UI components
│   ├── pages/               # Application pages
│   └── utils/               # API client utilities
├── ARCHITECTURE.md          # System architecture documentation
└── MODEL_EVOLUTION.md       # ML model development history
```

---

## 🚀 Quick Start

### Prerequisites

- **Docker** & **Docker Compose** (for backend)
- **Node.js 18+** & **npm** (for frontend)

---

## 1️⃣ Backend Setup (Docker)

```bash
# Navigate to backend directory
cd backend_maintenance

# Build and start all services
docker compose up --build -d
```

This starts:
| Service | Port | Description |
|---------|------|-------------|
| **web** | 8000 | Django API + WebSocket (Daphne) |
| **db** | 5432 | PostgreSQL database |
| **redis** | 6379 | Message broker |
| **celery_worker** | - | Async task processor |
| **celery_beat** | - | Scheduled tasks |

### Verify Backend

```bash
# Check container status
docker compose ps

# View logs
docker compose logs -f web

# Test API
curl http://localhost:8000/api/status/
```

---

## 2️⃣ Load Initial Data

```bash
# Ingest historical sensor data and failure events
docker compose exec web python manage.py ingest_full_data
```

This command:
- Loads sensor readings from `OCP_Docs/Capteur_CourrieA.xlsx`
- Loads failure events from `Suivi_des_arrets.xlsx`
- Prepares training data

---

## 3️⃣ Train the ML Model

```bash
# Train the Linear (Logistic Regression) model
docker compose exec web python manage.py train_linear_model
```

**Output files** (in `core/ml_models/`):
- `linear_model.pkl` - Trained classifier
- `linear_scaler.pkl` - Feature scaler
- `linear_features.pkl` - Feature names list
- `cutoff_date.txt` - Train/test split date

---

## 4️⃣ Frontend Setup

```bash
# Navigate to frontend directory
cd front_end

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend runs at: **http://localhost:5173**

---

## 5️⃣ Real-Time Simulation

```bash
# Start streaming sensor data simulation
docker compose exec web python manage.py simulate_stream

# Optional: faster simulation (0.1s intervals)
docker compose exec web python manage.py simulate_stream --speed 0.1
```

---

## 📊 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/status/` | GET | System status |
| `/api/sensors/` | GET | Sensor readings |
| `/api/alerts/` | GET/POST | Alert management |
| `/api/alerts/<id>/` | PATCH | Update alert status |
| `/api/failures/` | GET | Historical failures |
| `/api/all-failures/` | GET | Combined failure data |
| `/api/personnel/` | GET | Maintenance staff |
| `/api/predict/` | POST | Manual prediction |
| `/api/retrain/` | POST | Trigger model retraining |

### WebSocket Endpoints

| Path | Description |
|------|-------------|
| `ws://localhost:8000/ws/sensors/` | Real-time sensor updates |
| `ws://localhost:8000/ws/alerts/` | Live alert notifications |

---

## 🛠️ Management Commands

| Command | Description |
|---------|-------------|
| `ingest_full_data` | Load sensor + failure data from Excel |
| `train_linear_model` | Train the predictive model |
| `simulate_stream` | Stream test data in real-time |
| `incremental_retrain` | Retrain with new feedback |
| `create_mock_model` | Generate placeholder model |
| `get_sample_failure` | Extract sample failure event |

---

## 🔧 Configuration

### Environment Variables

Create `.env` in `backend_maintenance/`:

```env
DEBUG=True
SECRET_KEY=your-secret-key
DATABASE_URL=postgres://aura:aura@db:5432/aura
REDIS_URL=redis://redis:6379/0
GEMINI_API_KEY=your-gemini-key  # For AI diagnostics
```

### Docker Compose Services

```yaml
services:
  web:
    ports: ["8000:8000"]
  db:
    environment:
      POSTGRES_DB: aura
      POSTGRES_USER: aura
      POSTGRES_PASSWORD: aura
  redis: ...
  celery_worker: ...
  celery_beat: ...
```

---

## 📖 Additional Documentation

- **[ARCHITECTURE.md](./ARCHITECTURE.md)** - System design & data flow
- **[MODEL_EVOLUTION.md](./MODEL_EVOLUTION.md)** - ML model development history
- **[LINEAR_MODEL_DOCUMENTATION.md](./backend_maintenance/LINEAR_MODEL_DOCUMENTATION.md)** - Detailed model specification

---

## 🧪 Testing

```bash
# Backend tests
docker compose exec web python manage.py test

# Frontend tests
cd front_end && npm test
```

---

## 🛑 Shutdown

```bash
# Stop all services
cd backend_maintenance
docker compose down

# Stop and remove volumes (⚠️ deletes database)
docker compose down -v
```

---

## 📜 License

MIT License - Built for OCP (Office Chérifien des Phosphates)





