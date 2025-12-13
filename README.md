<img width="1600" height="900" alt="image" src="https://github.com/user-attachments/assets/e162772a-6c0c-4171-9937-3b7cfb7a6b2c" />


**AURA** is an AI powered predictive maintenance platform for industrial equipment, specifically designed for Industrial exhaust fan monitoring in phosphate mining operations.

> 🏆 This project was built during **PHOS4CODE**, a hackathon organized by [OCP Group](https://www.ocpgroup.ma/) and [1337 Coding School](https://1337.ma/).

> ⚠️ **Project Status:** This is a hackathon prototype demonstrating the architecture of a predictive maintenance system. The ML model accuracy depends on training data quality and may require tuning for production use.

## ▶️ Demo

[![AURA Demo](https://img.youtube.com/vi/l4eQ-mApxoY/hqdefault.jpg)](https://www.youtube.com/watch?v=l4eQ-mApxoY)

Demo: AURA predictive maintenance platform — watch on YouTube

> **Note:** The demo was trained on proprietary OCP sensor data. The HR/personnel page displays randomly generated placeholder data — no real individuals are represented.

## 🏗️ Project Structure

```
AURA/
├── backend/                 # Django API + ML Pipeline
│   ├── config/              # Django settings, ASGI, Celery
│   ├── core/                # Main application (models, views, ML)
│   │   ├── management/commands/    # CLI commands (training, simulation)
│   │   ├── ml_models/              # Trained model artifacts (.pkl)
│   │   ├── services/               # Prediction services
│   │   └── utils/                  # Data cleaning utilities
│   ├── tags_mapping.json    # Sensor column mapping configuration
│   └── docker-compose.yml   # Full stack deployment
├── frontend/                # React/TypeScript dashboard
│   ├── components/          # Reusable UI components
│   ├── pages/               # Application pages
│   └── utils/               # API client utilities
├── ARCHITECTURE.md          # System architecture documentation
└── docs/                    # Additional documentation
```

---

## 🚀 Quick Start

### Prerequisites

- **Docker** & **Docker Compose** (for backend)
- **Node.js 18+** & **npm** (for frontend)
- **Your own sensor dataset** (see [Data Format](#-data-format) section)

---

## 📊 Data Format

AURA expects two data files to be placed in the `backend/` directory:

### 1. Sensor Data CSV (`Dataframemin.csv`)

A CSV file with timestamped sensor readings. The columns should be mapped via `tags_mapping.json`.

**Example structure:**

```csv
Date,307II546,307TI178A,307TI178B,307VI746A,307VI746B,307ZI717
2024-01-15 08:00:00,45.2,52.3,58.1,2.1,2.4,75.0
2024-01-15 08:01:00,45.8,52.5,58.3,2.2,2.5,75.5
2024-01-15 08:02:00,46.1,52.8,58.6,2.3,2.6,76.0
```

**Required sensor fields (after mapping):**

| Field | Description | Unit | Example Range |
|-------|-------------|------|---------------|
| `current_intensity` | Motor current draw | Amperes | 30-80 A |
| `temperature_motor` | Motor temperature | °C | 40-90 °C |
| `temperature_opposite` | Opposite side temperature | °C | 35-70 °C |
| `vibration_motor` | Motor side vibration | mm/s | 0-10 mm/s |
| `vibration_opposite` | Opposite side vibration | mm/s | 0-10 mm/s |
| `opening_flaps` | Flap opening percentage | % | 0-100% |

### 2. Failure Events Excel (`Suivi_des_arrets.xlsx`)

An Excel file documenting historical equipment failures.

**Required columns:**

| Column | Description | Example |
|--------|-------------|---------|
| `Date de debut` | Failure start date | 2024-01-15 |
| `Heure de debut` | Failure start time | 14:30 |
| `Date de fin` | Failure end date | 2024-01-15 |
| `Heure de fin` | Failure end time | 16:45 |
| `Type d'arret` | Failure type (MM, MC, etc.) | MM |
| `Déscription` | Description of the failure | Bearing replacement |

### 3. Tags Mapping (`tags_mapping.json`)

Configure column name mapping from your raw sensor data to AURA's expected field names:

```json
{
    "YOUR_CURRENT_COLUMN": "current_intensity",
    "YOUR_TEMP_MOTOR_COL": "temperature_motor",
    "YOUR_VIB_MOTOR_COL": "vibration_motor",
    "YOUR_TEMP_OPP_COL": "temperature_opposite",
    "YOUR_VIB_OPP_COL": "vibration_opposite",
    "YOUR_FLAPS_COL": "opening_flaps"
}
```

---

## 1️⃣ Backend Setup (Docker)

```bash
# Navigate to backend directory
cd backend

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

## 2️⃣ Apply Database Migrations

```bash
# Run database migrations
docker compose exec web python manage.py migrate
```

---

## 3️⃣ Load Initial Data

```bash
# Ingest historical sensor data and failure events (using default paths)
docker compose exec web python manage.py ingest_full_data

# OR specify custom file paths:
docker compose exec web python manage.py ingest_full_data \
    --sensors /path/to/your/sensor_data.csv \
    --failures /path/to/your/failures.xlsx \
    --mapping /path/to/your/tags_mapping.json
```

**Available arguments:**

| Argument | Default | Description |
|----------|---------|-------------|
| `--sensors` | `Dataframemin.csv` | Path to sensor data CSV |
| `--failures` | `Suivi_des_arrets.xlsx` | Path to failure events Excel |
| `--mapping` | `tags_mapping.json` | Path to column mapping JSON |

This command:
- Loads sensor readings from your CSV file
- Loads failure events from your Excel file
- Cleans and validates the data
- Prepares training data

---

## 4️⃣ Train the ML Model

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

## 5️⃣ Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend runs at: **http://localhost:5173**

---

## 6️⃣ Real-Time Simulation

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
| `ingest_full_data` | Load sensor + failure data (supports `--sensors`, `--failures`, `--mapping` args) |
| `train_linear_model` | Train the predictive model |
| `simulate_stream` | Stream test data in real-time (supports `--speed` arg) |
| `incremental_retrain` | Retrain with new feedback |
| `create_mock_model` | Generate placeholder model |
| `get_sample_failure` | Extract sample failure event |

---

## 🔧 Configuration

### Environment Variables

Set the API key before starting Docker:

```bash
export OPENROUTER_API_KEY=your-openrouter-api-key
docker compose up --build -d
```

Or edit `docker-compose.yml` directly and replace `${OPENROUTER_API_KEY:-your-api-key-here}` with your key.

> **Note:** The `OPENROUTER_API_KEY` is required for the AI assistant feature. Get one at [openrouter.ai](https://openrouter.ai/).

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
- **[LINEAR_MODEL_DOCUMENTATION.md](./backend/LINEAR_MODEL_DOCUMENTATION.md)** - Detailed ML model specification

---

## 🧪 Testing

```bash
# Backend tests
docker compose exec web python manage.py test

# Frontend tests
cd frontend && npm test
```

---

## 🛑 Shutdown

```bash
# Stop all services
cd backend
docker compose down

# Stop and remove volumes (⚠️ deletes database)
docker compose down -v
```

---

## 📜 License

MIT License





