# AURA Project - Frontend & Backend Connection Guide

## 🎯 Overview

This guide explains how the Frontend and Backend are connected in the AURA project.

## 📋 Project Structure

```
AURA/
├── backend_maintenance/     # Django REST API Backend
│   ├── config/             # Django settings & URLs
│   ├── core/               # Main API app
│   │   ├── models.py       # Database models
│   │   ├── serializers.py  # Data serializers
│   │   ├── views.py        # API endpoints
│   │   └── urls.py         # API routes
│   ├── requirements.txt    # Python dependencies
│   └── manage.py
│
├── front_end/              # React + TypeScript Frontend
│   ├── pages/              # UI pages
│   ├── components/         # Reusable components
│   ├── utils/
│   │   └── api.ts          # API service layer
│   ├── package.json        # Node dependencies
│   └── vite.config.ts      # Vite configuration
│
├── start.sh                # Startup script
└── stop.sh                 # Stop script
```

## 🔌 API Endpoints

### Backend (Django) - Port 8000

| Endpoint | Method | Description | Auth Required |
|----------|--------|-------------|---------------|
| `/api/predict/` | POST | ML prediction for sensor data | No |
| `/api/team/` | GET | List all technicians | No |
| `/api/team/` | POST | Create new technician | No |
| `/api/team/{id}/` | GET | Get specific technician | No |
| `/api/team/{id}/` | PATCH | Update technician | No |
| `/api/team/{id}/` | DELETE | Delete technician | No |
| `/swagger/` | GET | API documentation | No |
| `/admin/` | GET | Django admin panel | Yes |

## 🔄 Data Format Mapping

### Prediction API

**Backend expects (Django serializer):**
```python
{
  "current_intensity": float,
  "temperature_motor": float,
  "vibration_motor": float,
  "temperature_opposite": float,
  "vibration_opposite": float,
  "opening_flaps": float
}
```

**Backend returns:**
```python
{
  "status": "NORMAL" | "ANOMALY",
  "confidence": "89%",
  "alert": true | false,
  "ai_diagnosis": "AI-generated diagnosis text"
}
```

### Personnel API

**Backend expects (Django model):**
```python
{
  "first_name": string,
  "last_name": string,
  "specialization": "MECANIQUE" | "ELECTRIQUE" | "HYDRAULIQUE" | "AUTOMATISME" | "SUPERVISEUR",
  "phone_number": string,
  "email": string (optional),
  "available": boolean (optional)
}
```

**Backend returns:**
```python
{
  "id": number,
  "first_name": string,
  "last_name": string,
  "specialization": string,
  "phone_number": string,
  "email": string,
  "available": boolean,
  "created_at": "ISO date string"
}
```

## 🌐 CORS Configuration

The backend has been configured to accept requests from the frontend:

```python
# backend_maintenance/config/settings.py
CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',
    'http://127.0.0.1:3000',
]
```

## 🔧 Frontend API Integration

All API calls go through `front_end/utils/api.ts`:

```typescript
import api from './utils/api';

// Example: Make a prediction
const result = await api.predictStatus({
  current_intensity: 45.2,
  temperature_motor: 72.5,
  vibration_motor: 4.3,
  temperature_opposite: 68.1,
  vibration_opposite: 3.9,
  opening_flaps: 85.0
});

// Example: Get technicians
const technicians = await api.getTechnicians();

// Example: Create a technician
const newTech = await api.createTechnician({
  first_name: "John",
  last_name: "Doe",
  specialization: "MECANIQUE",
  phone_number: "+212 600-123456"
});
```

## 🚀 How to Run

### Method 1: Using Startup Script (Recommended)

```bash
# Make scripts executable
chmod +x start.sh stop.sh

# Start both servers
./start.sh

# Stop both servers
./stop.sh
```

### Method 2: Manual Start

**Terminal 1 - Backend:**
```bash
cd backend_maintenance
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

**Terminal 2 - Frontend:**
```bash
cd "front_end "
npm install
npm run dev
```

## 🔍 Testing the Connection

1. **Check Backend Health:**
   ```bash
   curl http://localhost:8000/api/team/
   ```

2. **Check API Documentation:**
   - Visit: http://localhost:8000/swagger/

3. **Test from Frontend:**
   - Open browser console on http://localhost:3000
   - Check for any CORS errors
   - API calls should appear in Network tab

## 🐛 Troubleshooting

### CORS Errors
- **Problem:** Browser console shows CORS errors
- **Solution:** Verify `django-cors-headers` is installed and configured in `settings.py`

### Connection Refused
- **Problem:** Frontend can't reach backend
- **Solution:** Ensure backend is running on port 8000: `lsof -i :8000`

### 404 Not Found
- **Problem:** API endpoint not found
- **Solution:** Check URLs match exactly (`/api/predict/` not `/api/predict`)

### Authentication Errors
- **Problem:** 401/403 errors
- **Solution:** Authentication is disabled for development in `settings.py`

## 📊 Environment Variables

**Frontend (.env):**
```bash
VITE_API_URL=http://localhost:8000/api
```

**Backend (docker-compose.yml or .env):**
```bash
DB_ENGINE=django.db.backends.postgresql
POSTGRES_DB=aura_db
POSTGRES_USER=aura_user
POSTGRES_PASSWORD=aura_password
POSTGRES_HOST=db
```

## 🔐 Security Notes

⚠️ **Current Configuration is for DEVELOPMENT ONLY**

For production, you must:
1. Enable authentication on API endpoints
2. Use HTTPS
3. Set `DEBUG = False` in Django settings
4. Configure proper CORS origins
5. Use environment variables for secrets
6. Set up proper database (not SQLite)

## 📝 Logs

Logs are stored in `logs/` directory:
- `logs/backend.log` - Django backend logs
- `logs/frontend.log` - Vite frontend logs

View logs in real-time:
```bash
tail -f logs/backend.log
tail -f logs/frontend.log
```

## 🎓 Next Steps

1. Integrate API calls in frontend pages (Overview, DiagnosticDashboard, etc.)
2. Add error handling and loading states
3. Implement real-time updates (WebSocket or polling)
4. Add authentication (JWT or OAuth)
5. Deploy to production environment

---

**Need Help?**
- Backend API Docs: http://localhost:8000/swagger/
- Django Admin: http://localhost:8000/admin/
- Check logs: `cat logs/backend.log` or `cat logs/frontend.log`
