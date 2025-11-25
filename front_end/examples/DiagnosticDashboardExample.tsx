// Example: DiagnosticDashboard with Real API Integration
// This is a reference implementation showing how to integrate the API

import React, { useState, useEffect } from 'react';
import api, { PredictionRequest, PredictionResponse } from '../utils/api';

interface SensorReading {
  currentIntensity: number;
  temperatureMotor: number;
  vibrationMotor: number;
  temperatureOpposite: number;
  vibrationOpposite: number;
  openingFlaps: number;
}

const DiagnosticDashboardExample = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null);
  
  // Example sensor data
  const [sensorData, setSensorData] = useState<SensorReading>({
    currentIntensity: 45.2,
    temperatureMotor: 72.5,
    vibrationMotor: 4.3,
    temperatureOpposite: 68.1,
    vibrationOpposite: 3.9,
    openingFlaps: 85.0,
  });

  // Function to make prediction API call
  const makePrediction = async () => {
    setLoading(true);
    setError(null);

    try {
      // Transform frontend data format to backend format
      const requestData: PredictionRequest = {
        current_intensity: sensorData.currentIntensity,
        temperature_motor: sensorData.temperatureMotor,
        vibration_motor: sensorData.vibrationMotor,
        temperature_opposite: sensorData.temperatureOpposite,
        vibration_opposite: sensorData.vibrationOpposite,
        opening_flaps: sensorData.openingFlaps,
      };

      // Make API call
      const result = await api.predictStatus(requestData);
      setPrediction(result);
      
      console.log('Prediction result:', result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to get prediction');
      console.error('Prediction error:', err);
    } finally {
      setLoading(false);
    }
  };

  // Auto-predict on mount
  useEffect(() => {
    makePrediction();
  }, []);

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-6">
      <h1 className="text-2xl font-bold">Diagnostic Dashboard (API Example)</h1>

      {/* Sensor Input Card */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold mb-4">Sensor Readings</h2>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium mb-1">Current Intensity</label>
            <input
              type="number"
              value={sensorData.currentIntensity}
              onChange={(e) => setSensorData({...sensorData, currentIntensity: parseFloat(e.target.value)})}
              className="w-full px-3 py-2 border rounded"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Temperature Motor (°C)</label>
            <input
              type="number"
              value={sensorData.temperatureMotor}
              onChange={(e) => setSensorData({...sensorData, temperatureMotor: parseFloat(e.target.value)})}
              className="w-full px-3 py-2 border rounded"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Vibration Motor (mm/s)</label>
            <input
              type="number"
              value={sensorData.vibrationMotor}
              onChange={(e) => setSensorData({...sensorData, vibrationMotor: parseFloat(e.target.value)})}
              className="w-full px-3 py-2 border rounded"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Temperature Opposite (°C)</label>
            <input
              type="number"
              value={sensorData.temperatureOpposite}
              onChange={(e) => setSensorData({...sensorData, temperatureOpposite: parseFloat(e.target.value)})}
              className="w-full px-3 py-2 border rounded"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Vibration Opposite (mm/s)</label>
            <input
              type="number"
              value={sensorData.vibrationOpposite}
              onChange={(e) => setSensorData({...sensorData, vibrationOpposite: parseFloat(e.target.value)})}
              className="w-full px-3 py-2 border rounded"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Opening Flaps (%)</label>
            <input
              type="number"
              value={sensorData.openingFlaps}
              onChange={(e) => setSensorData({...sensorData, openingFlaps: parseFloat(e.target.value)})}
              className="w-full px-3 py-2 border rounded"
            />
          </div>
        </div>
        <button
          onClick={makePrediction}
          disabled={loading}
          className="mt-4 px-6 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50"
        >
          {loading ? 'Analyzing...' : 'Run Prediction'}
        </button>
      </div>

      {/* Error Display */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-800 font-medium">Error: {error}</p>
        </div>
      )}

      {/* Prediction Result Card */}
      {prediction && (
        <div className={`rounded-lg shadow p-6 ${
          prediction.status === 'ANOMALY' 
            ? 'bg-red-50 border border-red-200' 
            : 'bg-green-50 border border-green-200'
        }`}>
          <h2 className="text-lg font-semibold mb-4">Prediction Result</h2>
          
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-medium">Status:</span>
              <span className={`px-3 py-1 rounded-full font-bold ${
                prediction.status === 'ANOMALY'
                  ? 'bg-red-600 text-white'
                  : 'bg-green-600 text-white'
              }`}>
                {prediction.status}
              </span>
            </div>

            <div className="flex items-center justify-between">
              <span className="font-medium">Confidence:</span>
              <span className="text-lg font-bold">{prediction.confidence}</span>
            </div>

            <div className="flex items-center justify-between">
              <span className="font-medium">Alert:</span>
              <span className={`px-2 py-1 rounded ${
                prediction.alert ? 'bg-red-200 text-red-800' : 'bg-gray-200 text-gray-800'
              }`}>
                {prediction.alert ? 'Yes' : 'No'}
              </span>
            </div>

            <div className="pt-3 border-t">
              <p className="font-medium mb-2">AI Diagnosis:</p>
              <p className="text-sm text-gray-700 dark:text-gray-300">
                {prediction.ai_diagnosis}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Loading State */}
      {loading && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <p className="text-blue-800">Analyzing sensor data...</p>
        </div>
      )}
    </div>
  );
};

export default DiagnosticDashboardExample;

/*
 * USAGE INSTRUCTIONS:
 * 
 * 1. Import this component in your App.tsx or use as reference
 * 2. The component shows how to:
 *    - Import the API service
 *    - Transform data between frontend and backend formats
 *    - Handle loading states
 *    - Handle errors
 *    - Display results
 * 
 * 3. Key patterns to follow:
 *    - Always use try/catch for API calls
 *    - Show loading states during API calls
 *    - Display user-friendly error messages
 *    - Transform camelCase (frontend) to snake_case (backend)
 * 
 * 4. To integrate into existing pages:
 *    - Replace mock data with API calls
 *    - Add loading and error states
 *    - Use the api service from utils/api.ts
 */
