# Manual Alerts Implementation

## Overview
This implementation allows operators to manually report alerts that the AI system didn't detect. When a manual alert is created, it automatically captures the current sensor data and creates both an Alert record and a corresponding FailureEvent.

## Architecture

### Backend Changes

#### 1. Updated Alert Model (`backend_maintenance/core/models.py`)
Added new fields to the Alert model:
- `is_manual` (BooleanField): Flag to distinguish manual alerts from AI-detected ones
- `current_intensity` (FloatField): Ampérage Moteur (II_4002)
- `temperature_motor` (FloatField): Température Moteur (TI_4002)
- `vibration_motor` (FloatField): Vibration Moteur (VI_4002)
- `temperature_opposite` (FloatField): Température Opposé (PI_4002)
- `vibration_opposite` (FloatField): Vibration Opposé (VI_4003)
- `opening_flaps` (FloatField): Ouverture Volets (FY_4002)

#### 2. New API Endpoint (`backend_maintenance/core/views.py`)
Added custom action to AlertViewSet:
- **Endpoint**: `POST /api/alerts/create_manual/`
- **Functionality**:
  - Accepts manual alert data (type, description, severity)
  - Automatically fetches latest sensor data from SensorData table
  - Creates Alert record with full sensor snapshot
  - Creates corresponding FailureEvent record
  - Returns both alert and failure_event_id

**Request Payload**:
```json
{
  "type": "Bruit anormal",
  "description": "Bruit inhabituel détecté lors de l'inspection",
  "severity": "Warning",
  "asset_id": "Ventilateur C-07"
}
```

**Response**:
```json
{
  "alert": { /* Alert object with all fields */ },
  "failure_event_id": 123,
  "message": "Alerte manuelle créée avec succès"
}
```

#### 3. Database Migration
Created migration file: `0013_alert_current_intensity_alert_is_manual_and_more.py`
- Adds 7 new fields to Alert model
- Run with: `python3 manage.py migrate`

### Frontend Changes

#### 1. API Client (`front_end/utils/api.ts`)
Added new function:
```typescript
export interface ManualAlertRequest {
  type: string;
  description: string;
  severity?: string;
  asset_id?: string;
}

export async function createManualAlert(data: ManualAlertRequest): Promise<any>
```

#### 2. Overview Dashboard (`front_end/pages/Overview.tsx`)
Replaced "Journal d'Activité Récente" section with manual alert submission system:

**Features**:
- **Add Alert Button** (Purple + icon): Opens form to create manual alert
- **Form Fields**:
  - Type d'Alerte (text input)
  - Description (textarea)
  - Submit/Cancel buttons
- **Display**: Shows 3 most recent manual alerts by default
- **Expand View**: "Voir Tout" button appears when > 3 alerts exist
- **Delete**: Each alert has delete button (X icon)
- **Auto-load**: Fetches manual alerts from API on component mount
- **Real-time**: Updates local state after successful submission

**Visual Design**:
- Purple theme matching AURA brand
- Purple dot indicator for manual alerts
- Loading state on submit button
- Empty state message when no alerts

## Data Flow

### Creating a Manual Alert:

1. **User Action**: Operator clicks + button, fills form with alert details
2. **Frontend**: Calls `createManualAlert()` API function
3. **Backend**: 
   - Receives manual alert request
   - Queries SensorData table for latest readings
   - Creates Alert record with:
     - Manual alert details (type, description)
     - Full sensor snapshot (all 6 variables)
     - `is_manual = True` flag
   - Creates FailureEvent record with same timestamp
4. **Response**: Returns alert object and failure_event_id
5. **Frontend**: Updates UI with new alert in list

### Viewing Manual Alerts:

1. **On Page Load**: Frontend fetches all alerts via `getAlerts()`
2. **Filter**: Filters for `is_manual = true` alerts only
3. **Display**: Shows 3 most recent in dashboard
4. **Expand**: "Voir Tout" shows complete list

## Benefits

1. **Human Oversight**: Operators can supplement AI detection with human observations
2. **Complete Data**: Every manual alert captures full sensor context at time of observation
3. **Traceable**: Creates FailureEvent for historical analysis and pattern recognition
4. **Integrated**: Manual alerts appear alongside AI alerts in unified system
5. **Minimal Friction**: Simple 2-field form, auto-captures sensor data

## Usage Example

**Scenario**: Operator hears unusual noise but AI shows "NORMAL" status

1. Click purple + button on Overview dashboard
2. Enter:
   - Type: "Bruit anormal"
   - Description: "Sifflement aigu pendant rotation, absent ce matin"
3. Click "Ajouter"
4. System automatically:
   - Records: VI_4002=4.2, VI_4003=3.8, TI_4002=82, etc.
   - Creates Alert with is_manual=true
   - Creates FailureEvent for future reference
5. Alert appears in dashboard with purple indicator

## Database Schema

### Alert Table (Updated)
```
- asset_id: VARCHAR
- timestamp: DATETIME (auto)
- temperature: FLOAT (for compatibility)
- vibration: FLOAT (for compatibility)
- severity: VARCHAR (Critical/Warning/Optimal)
- status: VARCHAR (pending/assigned/resolved)
- type_detail: VARCHAR (alert type)
- ai_diagnosis: TEXT (description)
- is_manual: BOOLEAN ✨ NEW
- current_intensity: FLOAT ✨ NEW
- temperature_motor: FLOAT ✨ NEW
- vibration_motor: FLOAT ✨ NEW
- temperature_opposite: FLOAT ✨ NEW
- vibration_opposite: FLOAT ✨ NEW
- opening_flaps: FLOAT ✨ NEW
```

### FailureEvent Table (Existing)
```
- start_time: DATETIME
- end_time: DATETIME (nullable)
- failure_type: VARCHAR
- description: TEXT
```

## Future Enhancements

1. **Severity Selection**: Add dropdown for Critical/Warning in form
2. **Subsystem Tagging**: Let operator specify affected subsystem
3. **Photo Upload**: Allow operators to attach images
4. **Push Notifications**: Alert supervisors of manual entries
5. **Analytics**: Track correlation between manual alerts and subsequent AI detections
6. **Technician Assignment**: Auto-assign based on alert type

## Testing

To test the implementation:

1. Start backend: `cd backend_maintenance && python3 manage.py runserver`
2. Start frontend: `cd front_end && npm run dev`
3. Navigate to Overview page
4. Click purple + button
5. Fill form and submit
6. Verify alert appears with purple dot
7. Check database: `SELECT * FROM core_alert WHERE is_manual = true;`
8. Verify FailureEvent created: `SELECT * FROM core_failureevent;`

## Notes

- Migration must be run when database is accessible
- All sensor data fields are nullable to handle edge cases
- Frontend gracefully handles API errors with user feedback
- Manual alerts persist across page reloads
- Delete is local-only (can add API endpoint later if needed)
