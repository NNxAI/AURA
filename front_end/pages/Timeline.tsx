
import React, { useState, useMemo, useRef, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Chart } from 'react-chartjs-2';
import { SensorData } from '../types';
import { Clock, Activity, Zap, Droplets, MapPin, AlertCircle, CheckCircle, Thermometer, Gauge, Wind, FileText, TrendingUp, History, Play, Pause, Radio, Smile, Moon } from 'lucide-react';
import { getSensorData } from '../utils/api';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler,
  ChartData,
  ChartOptions,
  ScriptableContext,
  ChartDataset
} from 'chart.js';

// Register ChartJS components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

// --- Zone Configuration ---
type ChartTab = 'mechanical' | 'process' | 'electrical';

// Tab descriptions for user guidance
const TAB_INFO = {
  mechanical: {
    title: 'Vibrations',
    description: 'Surveillance des vibrations côté moteur et côté opposé',
    icon: Activity,
    color: 'text-blue-600'
  },
  process: {
    title: 'Températures',
    description: 'Surveillance des températures côté moteur et côté opposé',
    icon: Thermometer,
    color: 'text-cyan-600'
  },
  electrical: {
    title: 'Ampérage & Volets',
    description: 'Surveillance de l\'ampérage du moteur et ouverture des volets',
    icon: Zap,
    color: 'text-orange-600'
  }
};

// Extended SensorData type to match backend
interface ExtendedSensorData {
  timestamp: number;
  relativeTime: number;
  VI_4002: number;  // vibration_motor
  VI_4003: number;  // vibration_opposite
  SI_4002: number;  // speed (calculated/mock)
  FY_4002: number;  // damper_opening (0-100%)
  PI_4002: number;  // temperature_opposite
  LT_4002: number;  // level (mock)
  II_4002: number;  // current_intensity
  TI_4002: number;  // temperature_motor
  prediction: 0 | 1;
}

interface AlertEvent {
  timestamp: number;
  type: 'anomaly' | 'normal' | 'warning';
  message: string;
}

type TimeRange = '1H' | '6H' | '24H' | '7D';

const Timeline = () => {
  const [searchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState<ChartTab>('mechanical');
  const [timeRange, setTimeRange] = useState<TimeRange>('1H');
  const [data, setData] = useState<ExtendedSensorData[]>([]);
  const [pausedData, setPausedData] = useState<ExtendedSensorData[]>([]); // Store data while paused
  const [isPaused, setIsPaused] = useState<boolean>(false);
  const [alertHistory, setAlertHistory] = useState<AlertEvent[]>([]);
  const [selectedPoint, setSelectedPoint] = useState<ExtendedSensorData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const chartRef = useRef<any>(null);
  const wsRef = useRef<WebSocket | null>(null);

  // Set active tab based on URL parameter
  useEffect(() => {
    const subsystem = searchParams.get('subsystem');
    if (subsystem === 'vibration') {
      setActiveTab('mechanical');
    } else if (subsystem === 'temperature') {
      setActiveTab('process');
    } else if (subsystem === 'electrical') {
      setActiveTab('electrical');
    }
  }, [searchParams]);

  // Fetch real sensor data from backend
  const fetchRealData = async () => {
    try {
      setLoading(true);
      const sensorData = await getSensorData(100); // Get last 100 points
      
      // Transform backend data to chart format
      const transformedData: ExtendedSensorData[] = sensorData.map((item, index) => {
        const timestamp = new Date(item.timestamp).getTime();
        const now = Date.now();
        const relativeTime = (timestamp - now) / (3600 * 1000); // Convert to hours
        
        // Detect anomalies based on thresholds
        const isAnomaly = 
          (item.vibration_motor && item.vibration_motor > 6) ||
          (item.temperature_motor && item.temperature_motor > 90) ||
          (item.current_intensity && item.current_intensity > 35);
        
        return {
          timestamp,
          relativeTime,
          VI_4002: item.vibration_motor || 0,
          VI_4003: item.vibration_opposite || (item.vibration_motor ? item.vibration_motor * 0.92 : 0), // Opposite side typically 8% lower
          SI_4002: 1450 + Math.random() * 20, // Mock speed (could be calculated)
          FY_4002: item.damper_opening || (75 + Math.random() * 15),  // Damper opening % (0-100)
          PI_4002: item.temperature_opposite || (item.temperature_motor ? item.temperature_motor * 0.88 : 0), // Opposite side cooler
          LT_4002: 60 + Math.random() * 2,    // Mock level
          II_4002: item.current_intensity || 0,
          TI_4002: item.temperature_motor || 0,
          prediction: isAnomaly ? 1 : 0
        };
      }).reverse(); // Reverse to show oldest first
      
      setData(transformedData);
      setError(null);
    } catch (err) {
      console.error('Error fetching sensor data:', err);
      setError('Failed to load sensor data. Using mock data.');
      // Fallback to empty or keep existing data
    } finally {
      setLoading(false);
    }
  };

  // WebSocket connection for real-time updates
  useEffect(() => {
    // Initial fetch
    fetchRealData();
    
    // Setup WebSocket connection
    const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws/sensors/';
    let reconnectTimeout: NodeJS.Timeout;
    
    const connectWebSocket = () => {
      try {
        const ws = new WebSocket(wsUrl);
        wsRef.current = ws;
        
        ws.onopen = () => {
          console.log('✅ WebSocket connected to AURA sensor stream');
          setError(null);
        };
        
        ws.onmessage = (event) => {
          try {
            const message = JSON.parse(event.data);
            
            if (message.type === 'sensor_data') {
              // Add new sensor data point to the chart
              const sensorData = message.data;
              const timestamp = new Date(sensorData.timestamp).getTime();
              const now = Date.now();
              const relativeTime = (timestamp - now) / (3600 * 1000);
              
              const isAnomaly = 
                (sensorData.vibration_motor && sensorData.vibration_motor > 6) ||
                (sensorData.temperature_motor && sensorData.temperature_motor > 90) ||
                (sensorData.current_intensity && sensorData.current_intensity > 35);
              
              const newPoint: ExtendedSensorData = {
                timestamp,
                relativeTime,
                VI_4002: sensorData.vibration_motor || 0,
                VI_4003: sensorData.vibration_opposite || (sensorData.vibration_motor * 0.92),
                SI_4002: 1450 + Math.random() * 20,
                FY_4002: sensorData.damper_opening || (75 + Math.random() * 15),
                PI_4002: sensorData.temperature_opposite || (sensorData.temperature_motor * 0.88),
                LT_4002: 60 + Math.random() * 2,
                II_4002: sensorData.current_intensity || 0,
                TI_4002: sensorData.temperature_motor || 0,
                prediction: isAnomaly ? 1 : 0
              };
              
              // Track alerts
              if (isAnomaly) {
                setAlertHistory(prev => [{
                  timestamp,
                  type: 'anomaly',
                  message: 'Anomalie détectée - Paramètres hors limites'
                }, ...prev].slice(0, 10)); // Keep last 10 alerts
              }
              
              // Update data array - only if NOT paused
              if (!isPaused) {
                setData(prev => {
                  const updated = [...prev, newPoint];
                  return updated.slice(-100);
                });
              } else {
                // Store data while paused for later
                setPausedData(prev => {
                  const updated = [...prev, newPoint];
                  return updated.slice(-100);
                });
              }
            } else if (message.type === 'prediction') {
              // Handle prediction updates if needed
              console.log('Prediction:', message.data);
            }
          } catch (err) {
            console.error('Error parsing WebSocket message:', err);
          }
        };
        
        ws.onerror = (error) => {
          console.error('WebSocket error:', error);
          setError('WebSocket connection error. Retrying...');
        };
        
        ws.onclose = () => {
          console.log('WebSocket disconnected. Reconnecting in 3s...');
          reconnectTimeout = setTimeout(connectWebSocket, 3000);
        };
      } catch (err) {
        console.error('Failed to connect WebSocket:', err);
        reconnectTimeout = setTimeout(connectWebSocket, 3000);
      }
    };
    
    connectWebSocket();
    
    // Cleanup on unmount
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
      if (reconnectTimeout) {
        clearTimeout(reconnectTimeout);
      }
    };
  }, [isPaused]);

  // Handle pause/resume toggle
  const handleTogglePause = () => {
    if (isPaused) {
      // Resume: merge paused data into main data
      setData(prev => {
        const merged = [...prev, ...pausedData];
        return merged.slice(-100); // Keep last 100 points
      });
      setPausedData([]);
      setIsPaused(false);
    } else {
      // Pause: freeze current data
      setIsPaused(true);
      setPausedData([]);
    }
  };

  // Use frozen data when paused, live data when active
  const [frozenData, setFrozenData] = useState<ExtendedSensorData[]>([]);
  
  // When pause is clicked, freeze the current data
  useEffect(() => {
    if (isPaused && frozenData.length === 0) {
      setFrozenData([...data]);
    } else if (!isPaused) {
      setFrozenData([]);
    }
  }, [isPaused]);

  // Display data: frozen when paused, live when active
  const displayData = isPaused ? frozenData : data;

  // Get latest status for Zone A
  const latest = data.length > 0 ? data[data.length - 1] : null;
  const isCritical = latest ? (latest.prediction === 1 || latest.VI_4002 > 6) : false;

  // Smooth data using simple moving average
  const smoothData = (dataPoints: number[], windowSize: number = 3): number[] => {
    if (dataPoints.length < windowSize) return dataPoints;
    return dataPoints.map((_, idx, arr) => {
      const start = Math.max(0, idx - Math.floor(windowSize / 2));
      const end = Math.min(arr.length, idx + Math.ceil(windowSize / 2));
      const slice = arr.slice(start, end);
      return slice.reduce((sum, val) => sum + val, 0) / slice.length;
    });
  };

  // --- Zone B: Chart Configuration ---
  const chartData: ChartData<'line'> = {
    labels: displayData.map(d => new Date(d.timestamp).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })),
    datasets: [
      // --- VIBRATIONS TAB ---
      ...(activeTab === 'mechanical' ? [
        {
          label: 'Vibration côté moteur',
          data: smoothData(displayData.map(d => d.VI_4002)),
          borderColor: '#1e3a8a', // Navy Blue
          backgroundColor: '#1e3a8a',
          borderWidth: 2.5,
          yAxisID: 'y_main',
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 7,
          pointHoverBackgroundColor: '#1e3a8a',
        },
        {
          label: 'Vibration côté opposé',
          data: smoothData(displayData.map(d => d.VI_4003)),
          borderColor: '#0d9488', // Teal
          backgroundColor: '#0d9488',
          borderWidth: 2.5,
          yAxisID: 'y_main',
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 7,
          pointHoverBackgroundColor: '#0d9488',
        }
      ] : []),

      // --- TEMPÉRATURES TAB ---
      ...(activeTab === 'process' ? [
        {
          label: 'Température côté moteur',
          data: smoothData(displayData.map(d => d.TI_4002)),
          borderColor: '#dc2626', // Red
          backgroundColor: '#dc2626',
          borderWidth: 2.5,
          yAxisID: 'y_main',
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 7,
        },
        {
          label: 'Température côté opposé',
          data: smoothData(displayData.map(d => d.PI_4002)),
          borderColor: '#f59e0b', // Amber
          backgroundColor: '#f59e0b',
          borderWidth: 2.5,
          yAxisID: 'y_main',
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 7,
        }
      ] : []),

      // --- AMPÉRAGE & VOLETS TAB ---
      ...(activeTab === 'electrical' ? [
        {
          label: 'Ampérage du moteur',
          data: smoothData(displayData.map(d => d.II_4002)),
          borderColor: '#4f46e5', // Indigo
          backgroundColor: '#4f46e5',
          borderWidth: 2.5,
          yAxisID: 'y_main',
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 7,
        },
        {
          label: 'Ouverture volets',
          data: smoothData(displayData.map(d => d.FY_4002)),
          borderColor: '#06b6d4', // Cyan
          backgroundColor: '#06b6d4',
          borderWidth: 2.5,
          yAxisID: 'y_secondary',
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 7,
        }
      ] : [])
    ]
  };

  // Define thresholds and annotations
  const getThresholdConfig = () => {
    if (activeTab === 'mechanical') {
      return {
        value: 10.0,
        label: 'Seuil Critique (10.0 mm/s)',
        color: '#dc2626'
      };
    } else if (activeTab === 'process') {
      return {
        value: 95,
        label: 'Seuil Critique (95°C)',
        color: '#dc2626'
      };
    } else {
      return {
        value: 40,
        label: 'Seuil Critique (40A)',
        color: '#dc2626'
      };
    }
  };

  const threshold = getThresholdConfig();

  const options: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      mode: 'index',
      intersect: false,
    },
    onHover: (event, elements, chart) => {
      // Change cursor to pointer when hovering over data points
      const canvas = chart.canvas;
      if (elements.length > 0) {
        canvas.style.cursor = 'pointer';
      } else {
        canvas.style.cursor = 'default';
      }
    },
    onClick: (e, elements, chart) => {
      if (elements && elements.length > 0) {
        const index = elements[0].index;
        setSelectedPoint(displayData[index]);
      }
    },
    plugins: {
      legend: {
        position: 'top',
        align: 'start',
        labels: { 
          usePointStyle: true, 
          boxWidth: 10,
          padding: 15,
          font: { family: 'Inter, sans-serif', size: 12, weight: '500' }
        }
      },
      tooltip: {
        enabled: true,
        backgroundColor: 'rgba(17, 24, 39, 0.98)',
        titleColor: '#fff',
        bodyColor: '#e5e7eb',
        borderColor: '#60a5fa',
        borderWidth: 2,
        padding: 16,
        displayColors: true,
        titleFont: {
          size: 13,
          weight: 'bold'
        },
        bodyFont: {
          size: 12
        },
        callbacks: {
          title: (items) => {
            const idx = items[0].dataIndex;
            const timestamp = new Date(displayData[idx].timestamp);
            return `📊 ${timestamp.toLocaleDateString('fr-FR')} à ${timestamp.toLocaleTimeString('fr-FR')}`;
          },
          label: (context) => {
            const idx = context.dataIndex;
            const point = displayData[idx];
            let label = context.dataset.label || '';
            
            if (label) {
              label += ': ';
            }
            
            // Add value with unit
            if (activeTab === 'mechanical') {
              label += `${context.parsed.y.toFixed(2)} mm/s`;
            } else if (activeTab === 'process') {
              label += `${context.parsed.y.toFixed(1)}°C`;
            } else {
              label += context.datasetIndex === 0 
                ? `${context.parsed.y.toFixed(1)} A` 
                : `${context.parsed.y.toFixed(0)}%`;
            }
            
            return label;
          },
          afterBody: (items) => {
            const idx = items[0].dataIndex;
            const point = displayData[idx];
            const lines = [];
            
            // Add prediction status
            if (point.prediction === 1) {
              lines.push('');
              lines.push('⚠️  ANOMALIE DÉTECTÉE');
            }
            
            return lines;
          }
        }
      },
      annotation: {
        annotations: {
          threshold: {
            type: 'line',
            yMin: threshold.value,
            yMax: threshold.value,
            borderColor: threshold.color,
            borderWidth: 2,
            borderDash: [8, 4],
            label: {
              display: true,
              content: threshold.label,
              position: 'end',
              backgroundColor: 'rgba(220, 38, 38, 0.1)',
              color: threshold.color,
              font: {
                size: 11,
                weight: 'bold'
              },
              padding: 4
            }
          },
          dangerZone: {
            type: 'box',
            yMin: threshold.value,
            yMax: activeTab === 'mechanical' ? 15 : activeTab === 'process' ? 120 : 50,
            backgroundColor: 'rgba(220, 38, 38, 0.05)',
            borderWidth: 0,
          }
        }
      }
    },
    scales: {
      x: {
        grid: { 
          display: true,
          color: 'rgba(229, 231, 235, 0.5)',
          drawTicks: false
        },
        border: {
          display: true,
          color: '#e5e7eb'
        },
        ticks: { 
          maxRotation: 0,
          autoSkipPadding: 20,
          font: { size: 11 },
          color: '#6b7280'
        }
      },
      y_main: {
        type: 'linear',
        display: true,
        position: 'left',
        grid: {
          color: 'rgba(229, 231, 235, 0.5)',
        },
        border: {
          display: true,
          color: '#e5e7eb'
        },
        ticks: {
          font: { size: 11 },
          color: '#6b7280'
        },
        title: { 
          display: true, 
          text: activeTab === 'mechanical' ? 'Vibration (mm/s)' : activeTab === 'process' ? 'Température (°C)' : 'Ampérage (A)',
          font: { size: 12, weight: 'bold' },
          color: '#374151'
        }
      },
      y_secondary: {
        type: 'linear',
        display: activeTab === 'electrical',
        position: 'right',
        grid: { display: false },
        border: {
          display: true,
          color: '#e5e7eb'
        },
        ticks: {
          font: { size: 11 },
          color: '#6b7280'
        },
        title: { 
          display: true, 
          text: 'Ouverture (%)',
          font: { size: 12, weight: 'bold' },
          color: '#374151'
        }
      }
    }
  };

  // Helper for Vitals Card with pulsing red border for alerts
  const VitalCard = ({ title, value, unit, icon: Icon, isDanger = false }: any) => (
    <div className={`relative flex items-center gap-4 p-5 rounded-xl border-2 transition-all ${
      isDanger 
        ? 'bg-red-50 border-red-500 dark:bg-red-900/20 dark:border-red-600 shadow-lg shadow-red-200' 
        : 'bg-white border-gray-200 dark:bg-gray-800 dark:border-gray-700 shadow-sm'
    }`}>
      {isDanger && (
        <div className="absolute -top-1 -right-1 w-3 h-3 bg-red-500 rounded-full animate-pulse"></div>
      )}
      <div className={`p-3 rounded-xl ${isDanger ? 'bg-red-100 text-red-600' : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300'}`}>
        <Icon size={22} />
      </div>
      <div>
        <p className="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold tracking-wide">{title}</p>
        <p className={`text-2xl font-bold ${isDanger ? 'text-red-600' : 'text-gray-900 dark:text-white'}`}>
          {value} <span className="text-sm font-normal text-gray-400">{unit}</span>
        </p>
      </div>
    </div>
  );

  // Data to display in Zone C (Context)
  const contextData = selectedPoint || latest;

  // Show loading state
  if (loading && data.length === 0) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-ocp-green mx-auto mb-4"></div>
          <p className="text-gray-600 dark:text-gray-400">Loading sensor data...</p>
        </div>
      </div>
    );
  }

  // Show error state
  if (!latest) {
    return (
      <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg p-6">
        <div className="flex items-center gap-3">
          <AlertCircle className="text-yellow-600" size={24} />
          <div>
            <h3 className="font-bold text-yellow-800 dark:text-yellow-200">No Data Available</h3>
            <p className="text-sm text-yellow-700 dark:text-yellow-300">
              {error || 'No sensor data found. Please check if data ingestion is running.'}
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in pb-10">
      
      {/* Top Action Bar - Professional Control Layout */}
      <div className="flex items-center justify-between gap-4">
        {/* Date Display - Left Side */}
        <div className="flex items-center gap-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-white dark:bg-white/5 px-4 py-2 rounded-lg border border-gray-200 dark:border-gray-700 shadow-sm">
          <Clock size={16} />
          <span>{new Date().toLocaleDateString('fr-FR')}</span>
        </div>
        
        {/* Control Column - Right Side (aligns with chart header controls below) */}
        <div className="flex items-center gap-3">
          {/* Live/Pause Toggle */}
          <button
            onClick={handleTogglePause}
            className={`text-sm font-medium flex items-center gap-1 px-3 py-1.5 rounded-lg transition-all border min-w-[120px] justify-center ${
              !isPaused
                ? 'bg-gradient-to-r from-green-500 to-green-600 text-white border-green-600 shadow-sm'
                : 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 hover:text-blue-700 dark:text-blue-400 border-blue-200 dark:border-blue-800'
            }`}
          >
            {!isPaused ? (
              <>
                <Radio size={14} className="animate-pulse" />
                <span>EN DIRECT</span>
              </>
            ) : (
              <>
                <Play size={14} />
                <span>REPRENDRE</span>
              </>
            )}
          </button>
          
          <button
            onClick={handleTogglePause}
            className={`text-sm font-medium flex items-center gap-1 px-3 py-1.5 rounded-lg transition-all border min-w-[100px] justify-center ${
              isPaused
                ? 'bg-gradient-to-r from-amber-500 to-orange-600 text-white border-orange-600 shadow-sm'
                : 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 hover:text-blue-700 dark:text-blue-400 border-blue-200 dark:border-blue-800'
            }`}
          >
            <Pause size={14} />
            <span>PAUSE</span>
          </button>
        </div>
      </div>

      {/* Error Banner (if any) */}
      {error && (
        <div className="bg-yellow-50 dark:bg-yellow-900/20 border-l-4 border-yellow-400 p-4 rounded-r">
          <div className="flex items-center gap-2">
            <AlertCircle size={16} className="text-yellow-600" />
            <p className="text-sm text-yellow-700 dark:text-yellow-300">{error}</p>
          </div>
        </div>
      )}

      {/* Status Banner - Compact Notification */}
      <div className={`flex items-center justify-between gap-4 px-4 py-3 rounded border-l-4 ${
        isCritical 
          ? 'bg-red-50 dark:bg-red-900/10 border-red-500' 
          : 'bg-green-50 dark:bg-green-900/10 border-green-500'
      }`}>
        <div className="flex items-center gap-3 flex-1 min-w-0">
          {isCritical ? (
            <AlertCircle size={18} className="text-red-600 dark:text-red-400 flex-shrink-0" />
          ) : (
            <CheckCircle size={18} className="text-green-600 dark:text-green-400 flex-shrink-0" />
          )}
          
          <div className="flex items-center gap-2 flex-wrap text-sm min-w-0">
            <span className={`font-semibold ${isCritical ? 'text-red-900 dark:text-red-300' : 'text-green-900 dark:text-green-300'}`}>
              {isCritical ? 'Anomalie' : 'Normal'}
            </span>
            
            {isCritical ? (
              <>
                <span className="text-gray-400">:</span>
                {latest.VI_4002 > 6 && (
                  <>
                    <span className="text-gray-700 dark:text-gray-300">
                      Vibration <strong className="text-red-700 dark:text-red-400">{latest.VI_4002.toFixed(1)} mm/s</strong>
                    </span>
                    <span className="text-gray-400">•</span>
                    <span className="text-xs text-gray-500">seuil dépassé de {(latest.VI_4002 - 6).toFixed(1)}</span>
                  </>
                )}
                {latest.TI_4002 > 90 && (
                  <>
                    {latest.VI_4002 > 6 && <span className="text-gray-400">•</span>}
                    <span className="text-gray-700 dark:text-gray-300">
                      Température <strong className="text-red-700 dark:text-red-400">{latest.TI_4002.toFixed(1)}°C</strong>
                    </span>
                    <span className="text-gray-400">•</span>
                    <span className="text-xs text-gray-500">+{(latest.TI_4002 - 90).toFixed(1)}°C</span>
                  </>
                )}
                {latest.II_4002 > 35 && (
                  <>
                    {(latest.VI_4002 > 6 || latest.TI_4002 > 90) && <span className="text-gray-400">•</span>}
                    <span className="text-gray-700 dark:text-gray-300">
                      Ampérage <strong className="text-red-700 dark:text-red-400">{latest.II_4002.toFixed(1)} A</strong>
                    </span>
                    <span className="text-gray-400">•</span>
                    <span className="text-xs text-gray-500">+{(latest.II_4002 - 35).toFixed(1)}A</span>
                  </>
                )}
              </>
            ) : (
              <span className="text-gray-600 dark:text-gray-400">
                Tous les paramètres sont normaux
              </span>
            )}
            
            <span className="text-gray-400">•</span>
            <span className="text-xs text-gray-500">
              {new Date(latest.timestamp).toLocaleTimeString('fr-FR')}
            </span>
          </div>
        </div>
      </div>

      {/* --- CHART SECTION --- */}
      <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
        
        {/* Header with Tabs */}
        <div className="bg-gradient-to-r from-gray-50 to-gray-100 dark:from-gray-800 dark:to-gray-900 border-b-2 border-gray-200 dark:border-gray-700 p-4">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-2 bg-green-600 rounded-lg shadow-md">
              <TrendingUp size={20} className="text-white" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-gray-900 dark:text-white">Analyse des Paramètres</h3>
              <p className="text-xs text-gray-500 dark:text-gray-400">Surveillance en temps réel - Ventilateur C-07</p>
            </div>
          </div>
          
          {/* Modern Tab Pills */}
          <div className="flex gap-2">
            {Object.entries(TAB_INFO).map(([key, info]) => (
              <button
                key={key}
                onClick={() => setActiveTab(key as ChartTab)}
                className={`flex-1 py-3 px-4 rounded-xl text-sm font-bold flex items-center justify-center gap-2 transition-all shadow-sm ${
                  activeTab === key
                    ? 'bg-gradient-to-r from-green-600 to-emerald-600 text-white shadow-lg scale-105'
                    : 'bg-white dark:bg-gray-800 text-gray-600 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-700 hover:scale-102'
                }`}
              >
                <info.icon size={18} className={activeTab === key ? 'animate-pulse' : ''} /> 
                <span className="hidden sm:inline">{info.title}</span>
                {activeTab === key && (
                  <span className="ml-1 px-2 py-0.5 bg-white/20 rounded-full text-xs">Actif</span>
                )}
              </button>
            ))}
          </div>
          
          {/* Tab description with icon */}
          <div className="mt-3 flex items-start gap-2 p-3 bg-green-50 dark:bg-green-900/20 rounded-lg border border-green-100 dark:border-green-800">
            <div className={`p-1.5 rounded ${TAB_INFO[activeTab].color} bg-white dark:bg-gray-800`}>
              {React.createElement(TAB_INFO[activeTab].icon, { size: 16 })}
            </div>
            <p className="text-xs text-gray-700 dark:text-gray-300 leading-relaxed">
              {TAB_INFO[activeTab].description}
            </p>
          </div>
        </div>

        {/* Chart Area */}
        <div className="p-4 h-[400px] relative">
           <Chart type='line' data={chartData} options={options} ref={chartRef} />
           
           {/* Paused Badge */}
           {isPaused && (
             <div className="absolute top-2 right-2">
               <div className="bg-amber-500 text-white px-3 py-1.5 rounded-lg shadow-lg flex items-center gap-2">
                 <Pause size={16} />
                 <span className="text-sm font-semibold">Pause</span>
               </div>
             </div>
           )}
        </div>
        
        {/* Pause Info */}
        {isPaused && (
          <div className="border-t border-amber-200 dark:border-amber-800 bg-amber-50 dark:bg-amber-900/20 px-4 py-3">
            <div className="flex items-center justify-between">
              <p className="text-sm text-gray-700 dark:text-gray-300">
                Graphique en pause • Survolez pour voir les détails
              </p>
              <span className="text-sm font-semibold text-amber-700 dark:text-amber-400">
                {pausedData.length} points en attente
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Analyse Détaillée */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow border border-gray-200 dark:border-gray-700 p-5">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="font-semibold text-base text-gray-900 dark:text-white">
              Analyse Détaillée
            </h3>
            <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
              {new Date(contextData.timestamp).toLocaleString('fr-FR')}
            </p>
          </div>
          {contextData.prediction === 1 && (
            <span className="bg-red-50 text-red-700 dark:bg-red-900/30 dark:text-red-400 px-3 py-1 rounded text-xs font-medium border border-red-200 dark:border-red-800">
              Anomalie
            </span>
          )}
        </div>
        
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
          <div className="p-3 bg-gray-50 dark:bg-gray-900/50 rounded border border-gray-200 dark:border-gray-700">
            <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Vibration</p>
            <p className="font-semibold text-base text-gray-900 dark:text-white">
              {contextData.VI_4002.toFixed(2)} <span className="text-xs font-normal text-gray-500">mm/s</span>
            </p>
          </div>
          <div className="p-3 bg-gray-50 dark:bg-gray-900/50 rounded border border-gray-200 dark:border-gray-700">
            <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Température</p>
            <p className="font-semibold text-base text-gray-900 dark:text-white">
              {contextData.TI_4002.toFixed(1)} <span className="text-xs font-normal text-gray-500">°C</span>
            </p>
          </div>
          <div className="p-3 bg-gray-50 dark:bg-gray-900/50 rounded border border-gray-200 dark:border-gray-700">
            <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Ouverture</p>
            <p className="font-semibold text-base text-gray-900 dark:text-white">
              {contextData.FY_4002.toFixed(0)} <span className="text-xs font-normal text-gray-500">%</span>
            </p>
          </div>
          <div className="p-3 bg-gray-50 dark:bg-gray-900/50 rounded border border-gray-200 dark:border-gray-700">
            <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Ampérage</p>
            <p className="font-semibold text-base text-gray-900 dark:text-white">
              {contextData.II_4002.toFixed(1)} <span className="text-xs font-normal text-gray-500">A</span>
            </p>
          </div>
        </div>

        <div className={`p-3 rounded border ${contextData.prediction === 1 ? 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800' : 'bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800'}`}>
          <p className="text-xs font-semibold text-gray-700 dark:text-gray-300 mb-1">
            Analyse IA
          </p>
          <p className="text-sm text-gray-600 dark:text-gray-400">
            {contextData.prediction === 1 
              ? "Anomalie détectée. Les paramètres dépassent les seuils normaux. Inspection recommandée." 
              : "Fonctionnement normal. Tous les paramètres sont dans les plages acceptables."}
          </p>
        </div>
      </div>

    </div>
  );
};

export default Timeline;
