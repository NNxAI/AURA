
export interface SensorData {
  timestamp: number; // Unix timestamp
  relativeTime: number; // -12h, etc.
  
  // Mechanical
  VI_4002: number; // Vibration
  SI_4002: number; // Speed (RPM)
  
  // Process
  FY_4002: number; // Flow
  PI_4002: number; // Pressure
  LT_4002: number; // Level
  
  // Electrical
  II_4002: number; // Current
  TI_4002: number; // Temp
  
  // AI Prediction
  prediction: 0 | 1; // 0 = Normal, 1 = Failure Predicted
}

export interface Alert {
  id: string;
  severity: 'medium' | 'high';
  title: string;
  ventilatorId: string;
  reason: string;
  action: string;
  confidence: string;
}

export interface ChatMessage {
  id: string;
  sender: 'user' | 'system';
  text: string;
  type?: 'normal' | 'warning'; // Added to support critical alerts
  meta?: string;
}

export type Language = 'en' | 'fr';
