// API Configuration and Service Layer
// Last updated: 2025-11-23 22:34:00 - Fixed DELETE 204 handling

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

// Helper function for making API calls
async function fetchAPI(endpoint: string, options: RequestInit = {}) {
  const url = `${API_BASE_URL}${endpoint}`;

  const config: RequestInit = {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  };

  try {
    const response = await fetch(url, config);

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Network error' }));
      throw new Error(error.detail || `HTTP error! status: ${response.status}`);
    }

    // Handle 204 No Content (DELETE responses)
    if (response.status === 204 || response.headers.get('content-length') === '0') {
      return null;
    }

    return await response.json();
  } catch (error) {
    console.error('API Error:', error);
    throw error;
  }
}

// Prediction API
export interface PredictionRequest {
  current_intensity: number;
  temperature_motor: number;
  vibration_motor: number;
  temperature_opposite: number;
  vibration_opposite: number;
  opening_flaps: number;
}

export interface PredictionResponse {
  status: 'NORMAL' | 'ANOMALY' | 'OFFLINE';
  confidence: string;
  alert: boolean;
  ai_diagnosis: string;
  type_detail?: string;
  technician_alert?: {
    found: boolean;
    name: string;
    phone?: string;
    message: string;
  };
}

export async function predictStatus(data: PredictionRequest): Promise<PredictionResponse> {
  return fetchAPI('/predict/', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

// Personnel API
export interface Technician {
  id?: number;
  first_name: string;
  last_name: string;
  specialization: 'MECANIQUE' | 'ELECTRIQUE' | 'HYDRAULIQUE' | 'AUTOMATISME' | 'SUPERVISEUR';
  phone_number: string;
  email?: string;
  available?: boolean;
  created_at?: string;
}

export async function getTechnicians(): Promise<Technician[]> {
  return fetchAPI('/personnel/');
}

export async function createTechnician(data: Technician): Promise<Technician> {
  return fetchAPI('/personnel/', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updateTechnician(id: number, data: Partial<Technician>): Promise<Technician> {
  return fetchAPI(`/personnel/${id}/`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  });
}

export async function deleteTechnician(id: number): Promise<void> {
  console.log(`Attempting to delete technician with ID: ${id}`);
  try {
    const response = await fetchAPI(`/personnel/${id}/`, {
      method: 'DELETE',
    });
    console.log(`Successfully deleted technician ${id}`, response);
    return response;
  } catch (error) {
    console.error(`Failed to delete technician ${id}:`, error);
    throw error;
  }
}

// Alert API
export interface AlertLog {
  id?: number;
  asset_id: string;
  timestamp?: string;
  temperature: number;
  vibration: number;
  severity: 'Critical' | 'Warning' | 'Optimal';
  status?: 'pending' | 'assigned' | 'resolved';
  type_detail?: string;
  ai_diagnosis?: string;
  technician_name?: string;
  technician_role?: string;
}

export async function getAlerts(): Promise<AlertLog[]> {
  return fetchAPI('/alerts/');
}

export async function createAlert(data: AlertLog): Promise<AlertLog> {
  return fetchAPI('/alerts/', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function deleteAlert(id: number): Promise<void> {
  return fetchAPI(`/alerts/${id}/`, {
    method: 'DELETE',
  });
}

export async function updateAlert(id: number, data: Partial<AlertLog>): Promise<AlertLog> {
  return fetchAPI(`/alerts/${id}/`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  });
}

export interface ManualAlertRequest {
  type: string;
  description: string;
  severity?: string;
  asset_id?: string;
  failure_type: string;
  start_time?: string;
  end_time?: string;
  failure_description?: string;
}

export async function createManualAlert(data: ManualAlertRequest): Promise<any> {
  return fetchAPI('/alerts/create_manual/', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

// Sensor Data API
export interface SensorData {
  id?: number;
  timestamp: string;
  current_intensity: number | null;
  temperature_motor: number | null;
  vibration_motor: number | null;
  temperature_opposite: number | null;
  vibration_opposite: number | null;
  opening_flaps: number | null;
}

export async function getSensorData(limit: number = 50): Promise<SensorData[]> {
  return fetchAPI(`/sensors/?limit=${limit}`);
}

// Live Dashboard Data API
export interface LiveDataPoint {
  time: string;
  temperature: number;
  vibration: number;
  amp: number;
  confidence: number;
  diagnosis: string;
  status: string;
}

export async function getLiveData(): Promise<LiveDataPoint[]> {
  return fetchAPI('/live-data/');
}

// Report Data API
export interface ReportData {
  id: number;
  asset_id: string;
  timestamp: string;
  temperature: number;
  vibration: number;
  severity: 'Critical' | 'Warning' | 'Optimal';
  status: 'pending' | 'assigned' | 'resolved';
  type_detail: string;
  ai_diagnosis: string;
  technician_name: string | null;
  technician_role: string | null;
  confidence: string;
}

export async function getReportData(): Promise<ReportData> {
  return fetchAPI('/report-data/');
}

// Email API
export interface SendEmailPayload {
  to_email: string;
  subject: string;
  body: string;
  tech_name: string;
  alert_details: {
    asset_id: string;
    severity: string;
    temperature: number;
    vibration: number;
    issue: string;
  };
}

export async function sendEmail(payload: SendEmailPayload): Promise<{ success: boolean; message: string }> {
  return fetchAPI('/send-email/', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export default {
  predictStatus,
  getTechnicians,
  createTechnician,
  updateTechnician,
  deleteTechnician,
  getAlerts,
  createAlert,
  createManualAlert,
  updateAlert,
  deleteAlert,
  getSensorData,
  getLiveData,
  getReportData,
  sendEmail,
};
