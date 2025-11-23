# 🚀 AURA - Frontend & Backend Connection Complete

## ✅ Project Status: READY TO USE

Your Frontend (React + TypeScript) and Backend (Django + REST API) are now fully connected and configured.

---

## 📂 Project Structure

```
AURA/
├── 🔧 backend_maintenance/          # Django Backend (Port 8000)
│   ├── config/                      # ✅ CORS enabled, REST configured
│   ├── core/                        # ✅ API endpoints ready
│   ├── requirements.txt             # ✅ All dependencies listed
│   └── manage.py
│
├── ⚛️  front_end/                   # React Frontend (Port 3000)
│   ├── utils/api.ts                 # ✅ API service layer created
│   ├── vite.config.ts               # ✅ Proxy configured
│   ├── .env                         # ✅ Environment variables
│   └── examples/                    # ✅ Integration examples
│
├── 📜 Scripts
│   ├── start.sh / start.bat         # ✅ Automated startup
│   └── stop.sh / stop.bat           # ✅ Automated shutdown
│
└── 📚 Documentation
    ├── FRONTEND_BACKEND_README.md   # This file
    ├── SETUP_SUMMARY.md             # Complete setup details
    ├── CONNECTION_GUIDE.md          # API integration guide
    └── QUICK_REFERENCE.txt          # Quick commands
```

---

## 🎯 Quick Start (Choose Your Platform)

### Linux / Mac
```bash
./start.sh
```

### Windows
```cmd
start.bat
```

### Manual (Any Platform)

**Terminal 1 - Backend:**
```bash
cd backend_maintenance
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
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

---

## 🌐 Access URLs

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend** | http://localhost:3000 | React application |
| **Backend** | http://localhost:8000 | Django REST API |
| **API Docs** | http://localhost:8000/swagger/ | Interactive API documentation |
| **Admin** | http://localhost:8000/admin/ | Django admin panel |

---

## 🔌 API Endpoints

All endpoints are prefixed with `/api/`

### Prediction API
```
POST /api/predict/
```
**Request:**
```json
{
  "current_intensity": 45.2,
  "temperature_motor": 72.5,
  "vibration_motor": 4.3,
  "temperature_opposite": 68.1,
  "vibration_opposite": 3.9,
  "opening_flaps": 85.0
}
```

**Response:**
```json
{
  "status": "NORMAL" | "ANOMALY",
  "confidence": "89%",
  "alert": true | false,
  "ai_diagnosis": "AI analysis text..."
}
```

### Personnel API
```
GET    /api/team/           # List all technicians
POST   /api/team/           # Create technician
GET    /api/team/{id}/      # Get specific technician
PATCH  /api/team/{id}/      # Update technician
DELETE /api/team/{id}/      # Delete technician
```

---

## 💻 Using the API in Your Frontend

### Step 1: Import the API Service
```typescript
import api from './utils/api';
```

### Step 2: Make API Calls

**Example: Prediction**
```typescript
const makePrediction = async () => {
  try {
    const result = await api.predictStatus({
      current_intensity: 45.2,
      temperature_motor: 72.5,
      vibration_motor: 4.3,
      temperature_opposite: 68.1,
      vibration_opposite: 3.9,
      opening_flaps: 85.0
    });
    
    console.log(result.status);        // "NORMAL" or "ANOMALY"
    console.log(result.confidence);    // "89%"
    console.log(result.ai_diagnosis);  // AI text
  } catch (error) {
    console.error('Prediction failed:', error);
  }
};
```

**Example: Get Technicians**
```typescript
const loadTeam = async () => {
  try {
    const technicians = await api.getTechnicians();
    console.log(technicians);
  } catch (error) {
    console.error('Failed to load team:', error);
  }
};
```

### Step 3: Check Examples
See complete implementation examples in:
- `front_end /examples/DiagnosticDashboardExample.tsx`
- `front_end /examples/HumanResourcesExample.tsx`

---

## ✅ What Was Fixed

### Backend Changes
- ✅ Added `requirements.txt` with all dependencies
- ✅ Installed and configured `django-cors-headers`
- ✅ Updated `ALLOWED_HOSTS` for development
- ✅ Removed authentication requirements (for easier testing)
- ✅ Configured REST Framework with proper settings
- ✅ Added CORS allowed origins for localhost:3000

### Frontend Changes
- ✅ Created `utils/api.ts` - API service layer
- ✅ Added TypeScript type definitions (`vite-env.d.ts`)
- ✅ Configured Vite proxy for API calls
- ✅ Created `.env` file with API URL
- ✅ Added React types to devDependencies
- ✅ Created integration examples

### Scripts & Documentation
- ✅ `start.sh` / `start.bat` - Automated startup
- ✅ `stop.sh` / `stop.bat` - Automated shutdown
- ✅ `CONNECTION_GUIDE.md` - Detailed API guide
- ✅ `SETUP_SUMMARY.md` - Complete setup documentation
- ✅ `QUICK_REFERENCE.txt` - Quick command reference

---

## 🐛 Troubleshooting

### Problem: Port Already in Use
```bash
# Linux/Mac
lsof -ti:8000 | xargs kill -9
lsof -ti:3000 | xargs kill -9

# Windows
netstat -ano | findstr :8000
taskkill /F /PID <PID>
```

### Problem: CORS Error
- Verify backend is running on port 8000
- Check `django-cors-headers` is installed: `pip list | grep cors`
- Verify `CORS_ALLOWED_ORIGINS` in `backend_maintenance/config/settings.py`

### Problem: Module Not Found
```bash
# Python
cd backend_maintenance
source venv/bin/activate
pip install -r requirements.txt

# Node
cd "front_end "
npm install
```

---

## 📊 Data Format Reference

### Backend Expects (snake_case)
```python
current_intensity       # Float
temperature_motor       # Float
vibration_motor        # Float
temperature_opposite   # Float
vibration_opposite     # Float
opening_flaps          # Float
```

### Frontend Uses (camelCase)
```typescript
currentIntensity       // number
temperatureMotor       // number
vibrationMotor        // number
temperatureOpposite   // number
vibrationOpposite     // number
openingFlaps          // number
```

The API service (`utils/api.ts`) handles conversion automatically.

---

## 🔐 Security Notes

⚠️ **IMPORTANT: Current configuration is for DEVELOPMENT ONLY**

For production, you **MUST**:
1. Enable authentication on API endpoints
2. Use HTTPS (not HTTP)
3. Set `DEBUG = False` in Django settings
4. Use strong SECRET_KEY
5. Configure proper CORS origins (no wildcards)
6. Use PostgreSQL instead of SQLite
7. Set up environment variables properly
8. Enable CSRF protection
9. Add rate limiting
10. Use secure session cookies

---

## 📝 View Logs

```bash
# Backend logs
tail -f logs/backend.log

# Frontend logs
tail -f logs/frontend.log
```

---

## 🎓 Next Steps

Now that everything is connected, you can:

1. **Integrate API into existing pages:**
   - Update `pages/Overview.tsx` to fetch real data
   - Update `pages/DiagnosticDashboard.tsx` to use prediction API
   - Update `pages/HumanResources.tsx` to use team API

2. **Add features:**
   - Real-time updates (WebSocket or polling)
   - Loading states and skeletons
   - Error boundaries
   - Toast notifications
   - Data caching

3. **Deploy:**
   - Set up production environment
   - Configure CI/CD
   - Add monitoring and logging

---

## 🆘 Need Help?

1. **Check API Documentation:** http://localhost:8000/swagger/
2. **Check Logs:** `cat logs/backend.log` or `cat logs/frontend.log`
3. **Test Backend:** `curl http://localhost:8000/api/team/`
4. **Check Browser Console:** Open DevTools (F12)

---

## ✨ Summary

✅ Backend running on port 8000  
✅ Frontend running on port 3000  
✅ CORS configured correctly  
✅ API service layer created  
✅ Authentication disabled for development  
✅ Startup scripts ready  
✅ Documentation complete  
✅ Examples provided  

**🎉 Your project is ready to use!**

Start the servers with `./start.sh` (or `start.bat` on Windows) and begin developing!

---

**Made with ❤️ for AURA Project**
