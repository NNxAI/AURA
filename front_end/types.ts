
export interface SensorData {
  timestamp: number; // Unix timestamp
  relativeTime: number; // -12h, etc.
  
  // Vibrations
  VI_4002: number; // Vibration côté moteur
  SI_4002: number; // Vibration côté opposé (or Speed for mock data)
  
  // Températures  
  TI_4002: number; // Température côté moteur
  PI_4002: number; // Température côté opposé (or Pressure for mock data)
  
  // Électrique
  II_4002: number; // Ampérage du moteur
  FY_4002: number; // Ouverture volets (or Flow for mock data)
  LT_4002: number; // Level (unused)
  
  // AI Prediction
  prediction: 0 | 1; // 0 = Normal, 1 = Anomalie détectée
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
