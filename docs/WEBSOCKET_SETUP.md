# 🚀 Real-Time WebSocket Integration Guide

## Overview
Your AURA predictive maintenance system now has **real-time WebSocket streaming** that connects your simulation, backend, and frontend. The Digital Twin graph updates automatically without page refresh!

## 🏗️ Architecture

```
┌─────────────────┐         ┌──────────────────┐         ┌─────────────────┐
│   Simulation    │ ─HTTP─> │  Django Backend  │ ─WS───> │   React Frontend│
│  (simulate_     │         │   + Daphne +     │         │   (Timeline)    │
│   stream.py)    │         │   Channels       │         │                 │
└─────────────────┘         └──────────────────┘         └─────────────────┘
                                    │
                                    ▼
                            ┌──────────────┐
                            │    Redis     │
                            │ Channel Layer│
                            └──────────────┘
```

## 📦 Components Added

### Backend

1. **channels** - Django WebSocket support
2. **channels-redis** - Redis-backed channel layer for message broadcasting
3. **daphne** - ASGI server with WebSocket support (replaces runserver)

### Files Created/Modified

#### Created:
- `core/consumers.py` - WebSocket consumer handling connections
- `core/routing.py` - WebSocket URL routing

#### Modified:
- `config/settings.py` - Added Channels configuration
- `config/asgi.py` - ASGI application with WebSocket routing
- `core/views.py` - Added WebSocket broadcasting to `predict_status_api`
- `docker-compose.yml` - Changed from `runserver` to `daphne`
- `front_end/pages/Timeline.tsx` - Added WebSocket client connection
- `front_end/utils/api.ts` - Added live data API types

## 🔌 WebSocket Endpoints

### Connection URL
```
ws://localhost:8000/ws/sensors/
```

### Message Types

#### 1. Connection Confirmation
```json
{
  "type": "connection",
  "message": "Connected to AURA sensor stream"
}
```

#### 2. Sensor Data Update
```json
{
  "type": "sensor_data",
  "data": {
    "timestamp": "2025-11-30T12:00:00Z",
    "current_intensity": 25.5,
    "temperature_motor": 85.3,
    "vibration_motor": 4.2,
    "temperature_opposite": 40.0,
    "vibration_opposite": 0.5,
    "opening_flaps": 100
  }
}
```

#### 3. Prediction Update
```json
{
  "type": "prediction",
  "data": {
    "timestamp": "2025-11-30T12:00:00Z",
    "status": "NORMAL",
    "type_detail": "NORMAL",
    "confidence": 99.5,
    "ai_diagnosis": "All parameters within normal range...",
    "alert": false,
    "sensor_data": {
      "vibration": 4.2,
      "temperature": 85.3,
      "current": 25.5
    }
  }
}
```

## 🚦 How It Works

### 1. Data Flow

1. **Simulation sends data** → `POST /api/predict/`
2. **Backend processes** → ML prediction + save to DB
3. **Backend broadcasts** → WebSocket message to all connected clients
4. **Frontend receives** → Updates chart in real-time
5. **Chart updates** → No page refresh needed!

### 2. Frontend Auto-Reconnection

The frontend automatically:
- Connects to WebSocket on page load
- Reconnects if connection drops (every 3 seconds)
- Shows connection status with green pulsing dot
- Updates chart with new data points (keeps last 100)

### 3. Backend Broadcasting

Every time new sensor data arrives:
```python
channel_layer = get_channel_layer()
async_to_sync(channel_layer.group_send)(
    'sensor_stream',
    {
        'type': 'sensor_update',
        'data': { ... }
    }
)
```

## 🎮 Usage

### Start Everything

1. **Backend (Docker):**
```bash
cd backend_maintenance
docker compose up -d --build
```

2. **Frontend:**
```bash
cd front_end
npm run dev
```

3. **Simulation:**
```bash
# Run in Docker container
docker compose exec web python manage.py simulate_stream --speed 2 --mode anomaly

# Or normal mode
docker compose exec web python manage.py simulate_stream --speed 1 --mode normal
```

### Monitor Real-Time Updates

1. Open browser to http://localhost:3001
2. Navigate to "Digital Twin" page
3. You'll see:
   - ✅ Green "Live" indicator
   - 📊 Chart updating every time simulation sends data
   - 🔄 No page refresh needed!

### Check WebSocket Connection

Open browser console (F12) and look for:
```
✅ WebSocket connected to AURA sensor stream
Prediction: {status: "NORMAL", ...}
```

## 🐛 Troubleshooting

### WebSocket won't connect

1. **Check backend is using Daphne:**
```bash
docker compose logs web | grep "Starting server"
# Should see: "Starting server at tcp:port=8000"
```

2. **Check Redis is running:**
```bash
docker compose ps redis
# Should show: Up
```

3. **Check browser console:**
- Open DevTools (F12) → Console
- Look for WebSocket errors

### Chart not updating

1. **Verify simulation is running:**
```bash
docker compose logs web --tail=50
# Should see prediction API calls
```

2. **Check WebSocket messages in browser:**
- DevTools → Network → WS tab
- Click on "sensors" connection
- See messages flowing

### Common Issues

**"Channel layer error"**
- Make sure Redis container is running
- Check `CHANNEL_LAYERS` config in settings.py

**"Port 8000 already in use"**
```bash
docker compose down
docker compose up -d
```

**Frontend shows "No Data Available"**
- Run: `docker compose exec web python manage.py ingest_full_data`
- Data needs to exist in database first

## 🎯 Performance

- **WebSocket:** Near-instant updates (<100ms)
- **Chart rendering:** Smooth (using React state updates)
- **Data retention:** Last 100 points in memory
- **Auto-reconnect:** 3 second intervals on disconnect

## 🔐 Security Notes (Production)

Current setup is for **development only**:

```python
# settings.py
ALLOWED_HOSTS = ['*']  # ⚠️ Change in production
CORS_ALLOW_ALL_ORIGINS = True  # ⚠️ Restrict in production
```

For production:
1. Set specific `ALLOWED_HOSTS`
2. Configure proper CORS origins
3. Add authentication to WebSocket consumer
4. Use SSL/TLS (wss:// instead of ws://)

## 📚 Learn More

- [Django Channels Docs](https://channels.readthedocs.io/)
- [WebSocket API (MDN)](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket)
- [Daphne Server](https://github.com/django/daphne)

## ✨ Features Added

✅ Real-time sensor data streaming
✅ Automatic chart updates (no refresh)
✅ WebSocket auto-reconnection
✅ Live connection indicator
✅ Anomaly detection in real-time
✅ Prediction broadcasting
✅ Professional architecture
✅ Production-ready foundation

---

**Now your AURA system is truly real-time! 🚀**
