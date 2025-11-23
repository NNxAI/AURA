# 🔗 AURA Frontend-Backend Connection Setup

## ✅ COMPLETED FIXES

### 1. Backend Configuration (Django)

#### ✅ Added CORS Support
- Installed `django-cors-headers`
- Configured CORS to accept requests from `http://localhost:3000`
- Allows credentials and all necessary HTTP methods

#### ✅ Removed Authentication Requirements
- Changed API endpoints from `@permission_classes([IsAuthenticated])` to open access
- Set REST Framework default permission to `AllowAny` for development

#### ✅ Updated Settings
- Added `ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']`
- Configured REST Framework authentication classes
- Added CORS headers and methods

#### ✅ Created requirements.txt
```txt
Django==5.2.8
djangorestframework==3.14.0
django-cors-headers==4.3.1
drf-yasg==1.21.7
psycopg2-binary==2.9.9
openai==1.12.0
numpy==1.26.3
scikit-learn==1.4.0
joblib==1.3.2
```

### 2. Frontend Configuration (React + Vite)

#### ✅ Created API Service Layer
- New file: `front_end/utils/api.ts`
- Centralized API communication
- TypeScript interfaces for type safety
- Error handling included

#### ✅ Added Vite Proxy
- Configured proxy in `vite.config.ts` to forward `/api` requests to Django
- Prevents CORS issues during development

#### ✅ Environment Configuration
- Created `.env` file with `VITE_API_URL=http://localhost:8000/api`
- Created `vite-env.d.ts` for TypeScript support
- Added `.gitignore` for environment files

#### ✅ Updated TypeScript Types
- Added `@types/react` and `@types/react-dom` to devDependencies

### 3. Startup Scripts

#### ✅ Linux/Mac: `start.sh` & `stop.sh`
**Features:**
- Automatic dependency installation (Python & Node.js)
- Database migration
- Virtual environment setup
- Port conflict checking
- Process monitoring
- Log file creation
- Color-coded output

**Usage:**
```bash
chmod +x start.sh stop.sh
./start.sh    # Start both servers
./stop.sh     # Stop both servers
```

#### ✅ Windows: `start.bat` & `stop.bat`
**Features:**
- Same functionality as Linux scripts
- Opens separate command windows for each server
- Automatic dependency installation
- Database setup

**Usage:**
```cmd
start.bat     # Start both servers
stop.bat      # Stop both servers
```

### 4. Documentation

#### ✅ Created CONNECTION_GUIDE.md
Comprehensive guide covering:
- API endpoint documentation
- Data format specifications
- CORS configuration
- Frontend API integration examples
- Troubleshooting guide
- Security notes
- Environment variables

---

## 📋 CURRENT API ENDPOINTS

### Backend (Port 8000)

| Endpoint | Method | Description | Auth |
|----------|--------|-------------|------|
| `/api/predict/` | POST | ML prediction | ❌ |
| `/api/team/` | GET | List technicians | ❌ |
| `/api/team/` | POST | Create technician | ❌ |
| `/api/team/{id}/` | GET | Get technician | ❌ |
| `/api/team/{id}/` | PATCH | Update technician | ❌ |
| `/api/team/{id}/` | DELETE | Delete technician | ❌ |
| `/swagger/` | GET | API documentation | ❌ |
| `/admin/` | GET | Admin panel | ✅ |

---

## 🎯 HOW TO USE

### Quick Start

**Option 1: Automated (Recommended)**
```bash
# Linux/Mac
./start.sh

# Windows
start.bat
```

**Option 2: Manual**

**Terminal 1 - Backend:**
```bash
cd backend_maintenance
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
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

### Access Points
- **Frontend:** http://localhost:3000
- **Backend:** http://localhost:8000
- **API Docs:** http://localhost:8000/swagger/
- **Admin:** http://localhost:8000/admin/

---

## 🔌 USING THE API IN FRONTEND

### Example 1: Make a Prediction
```typescript
import api from './utils/api';

const handlePredict = async () => {
  try {
    const result = await api.predictStatus({
      current_intensity: 45.2,
      temperature_motor: 72.5,
      vibration_motor: 4.3,
      temperature_opposite: 68.1,
      vibration_opposite: 3.9,
      opening_flaps: 85.0
    });
    
    console.log('Status:', result.status);
    console.log('Confidence:', result.confidence);
    console.log('AI Diagnosis:', result.ai_diagnosis);
  } catch (error) {
    console.error('Prediction failed:', error);
  }
};
```

### Example 2: Manage Technicians
```typescript
import api from './utils/api';

// Get all technicians
const technicians = await api.getTechnicians();

// Create a new technician
const newTech = await api.createTechnician({
  first_name: "Ahmed",
  last_name: "Hassan",
  specialization: "MECANIQUE",
  phone_number: "+212 600-123456",
  email: "ahmed@example.com"
});

// Update a technician
await api.updateTechnician(1, {
  available: false
});

// Delete a technician
await api.deleteTechnician(1);
```

---

## 🐛 TROUBLESHOOTING

### Issue: CORS Error
**Symptom:** Browser console shows CORS policy error  
**Solution:** 
1. Check Django backend is running
2. Verify `django-cors-headers` is installed: `pip list | grep cors`
3. Check `CORS_ALLOWED_ORIGINS` in `backend_maintenance/config/settings.py`

### Issue: Connection Refused
**Symptom:** `ERR_CONNECTION_REFUSED` in browser  
**Solution:**
```bash
# Check if backend is running
lsof -i :8000  # Linux/Mac
netstat -ano | findstr :8000  # Windows

# Restart backend
cd backend_maintenance
python manage.py runserver 0.0.0.0:8000
```

### Issue: Module Not Found
**Symptom:** Python import errors  
**Solution:**
```bash
cd backend_maintenance
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Issue: Port Already in Use
**Solution:**
```bash
# Linux/Mac
lsof -ti:8000 | xargs kill -9
lsof -ti:3000 | xargs kill -9

# Windows
netstat -ano | findstr :8000
taskkill /F /PID <PID>
```

---

## 🔒 SECURITY NOTES

⚠️ **Current configuration is for DEVELOPMENT ONLY**

For production:
1. ✅ Enable authentication on API endpoints
2. ✅ Use HTTPS
3. ✅ Set `DEBUG = False`
4. ✅ Configure proper CORS origins (no wildcards)
5. ✅ Use environment variables for all secrets
6. ✅ Use PostgreSQL instead of SQLite
7. ✅ Add rate limiting
8. ✅ Enable CSRF protection

---

## 📊 DATA FORMATS

### Prediction Request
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

### Prediction Response
```json
{
  "status": "ANOMALY",
  "confidence": "89%",
  "alert": true,
  "ai_diagnosis": "Critical overheating detected..."
}
```

### Technician Object
```json
{
  "id": 1,
  "first_name": "Ahmed",
  "last_name": "Hassan",
  "specialization": "MECANIQUE",
  "phone_number": "+212 600-123456",
  "email": "ahmed@example.com",
  "available": true,
  "created_at": "2025-11-23T10:30:00Z"
}
```

---

## 📁 FILES MODIFIED/CREATED

### Backend
- ✅ `backend_maintenance/requirements.txt` (created)
- ✅ `backend_maintenance/config/settings.py` (modified - CORS, REST Framework)
- ✅ `backend_maintenance/core/views.py` (modified - removed auth)

### Frontend
- ✅ `front_end /utils/api.ts` (created)
- ✅ `front_end /.env` (created)
- ✅ `front_end /vite-env.d.ts` (created)
- ✅ `front_end /.gitignore` (created)
- ✅ `front_end /vite.config.ts` (modified - proxy)
- ✅ `front_end /package.json` (modified - types)

### Scripts & Docs
- ✅ `start.sh` (Linux/Mac startup script)
- ✅ `stop.sh` (Linux/Mac stop script)
- ✅ `start.bat` (Windows startup script)
- ✅ `stop.bat` (Windows stop script)
- ✅ `CONNECTION_GUIDE.md` (comprehensive guide)
- ✅ `SETUP_SUMMARY.md` (this file)

---

## 🚀 NEXT STEPS

Now that the connection is established, you can:

1. **Integrate API calls in UI pages:**
   - Update `pages/Overview.tsx` to fetch real sensor data
   - Update `pages/DiagnosticDashboard.tsx` to use prediction API
   - Update `pages/HumanResources.tsx` to use team API

2. **Add real-time features:**
   - Implement WebSocket for live sensor updates
   - Add polling for periodic data refresh
   - Create notification system for alerts

3. **Enhance UX:**
   - Add loading states while API calls are in progress
   - Show error messages when API calls fail
   - Add success notifications

4. **Deploy:**
   - Set up production environment
   - Configure environment variables
   - Enable authentication
   - Set up HTTPS

---

## 💡 TESTING THE CONNECTION

### Test 1: Backend Health Check
```bash
curl http://localhost:8000/api/team/
```

### Test 2: API Documentation
Visit: http://localhost:8000/swagger/

### Test 3: Frontend Network Tab
1. Open http://localhost:3000
2. Open Browser DevTools (F12)
3. Go to Network tab
4. Trigger an API call from the UI
5. Check for successful requests (status 200)

---

## 📞 SUPPORT

If you encounter issues:
1. Check logs: `tail -f logs/backend.log` or `cat logs/frontend.log`
2. Verify both servers are running: `lsof -i :8000` and `lsof -i :3000`
3. Check browser console for errors (F12)
4. Review `CONNECTION_GUIDE.md` for detailed troubleshooting

---

**✅ Your Frontend and Backend are now connected and ready to communicate!**
