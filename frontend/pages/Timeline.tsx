
import React, { useState, useMemo, useRef, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Chart } from 'react-chartjs-2';
import { SensorData } from '../types';
import { Clock, Activity, Zap, Droplets, MapPin, AlertCircle, CheckCircle, Thermometer, Gauge, Wind, FileText, TrendingUp, History, Play, Pause, Radio, Smile, Moon, Fan, Cpu } from 'lucide-react';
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
import annotationPlugin from 'chartjs-plugin-annotation';

// Register ChartJS components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler,
  annotationPlugin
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
  
  // Timeline slider states
  const [historicalCache, setHistoricalCache] = useState<ExtendedSensorData[]>([]);
  const [sliderPosition, setSliderPosition] = useState<number>(100); // 0-100, where 100 is live
  const [isHistoricalMode, setIsHistoricalMode] = useState<boolean>(false);
  const [loadingHistory, setLoadingHistory] = useState<boolean>(false);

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

  // Load historical data into cache
  useEffect(() => {
    const loadHistoricalData = async () => {
      try {
        const histData = await getSensorData(240); // Get 4 hours of history
        const transformed: ExtendedSensorData[] = histData.map((item: any) => ({
          timestamp: new Date(item.timestamp).getTime(),
          relativeTime: 0,
          VI_4002: item.vibration_motor || 0,
          VI_4003: item.vibration_opposite || 0,
          SI_4002: item.speed || 0,
          FY_4002: item.damper_opening || 0,
          PI_4002: item.temperature_opposite || 0,
          LT_4002: item.level || 0,
          II_4002: item.current_intensity || 0,
          TI_4002: item.temperature_motor || 0,
          prediction: item.prediction || 0,
        }));
        setHistoricalCache(transformed);
      } catch (err) {
        console.error('Failed to load historical data:', err);
      }
    };
    loadHistoricalData();
  }, []);

  // Handle slider change
  const handleSliderChange = (newPosition: number) => {
    setSliderPosition(newPosition);
    if (newPosition < 100) {
      setIsHistoricalMode(true);
      setIsPaused(true);
    } else {
      setIsHistoricalMode(false);
      setIsPaused(false);
    }
  };

  // Calculate data to display based on slider position
  const getDisplayDataForSlider = (): ExtendedSensorData[] => {
    if (sliderPosition >= 100) {
      return isPaused ? frozenData : data;
    }
    
    const allData = [...historicalCache, ...data];
    if (allData.length === 0) return [];
    
    // Map slider position to data index
    const dataIndex = Math.floor((sliderPosition / 100) * allData.length);
    const startIndex = Math.max(0, dataIndex - 50);
    const endIndex = Math.min(allData.length, dataIndex + 1);
    
    return allData.slice(startIndex, endIndex);
  };

  // Get timestamp for current slider position
  const getSliderTimestamp = (): string => {
    const displayData = getDisplayDataForSlider();
    if (displayData.length === 0) return 'Now';
    const lastPoint = displayData[displayData.length - 1];
    if (!lastPoint) return 'Now';
    
    const diff = Date.now() - lastPoint.timestamp;
    const minutes = Math.floor(diff / 60000);
    if (minutes === 0) return 'Now';
    if (minutes < 60) return `${minutes}min ago`;
    const hours = Math.floor(minutes / 60);
    const remainingMins = minutes % 60;
    return `${hours}h ${remainingMins}min ago`;
  };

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
          FY_4002: (item as any).damper_opening || (75 + Math.random() * 15),  // Damper opening % (0-100)
          PI_4002: item.temperature_opposite || (item.temperature_motor ? item.temperature_motor * 0.88 : 0), // Opposite side cooler
          LT_4002: 60 + Math.random() * 2,    // Mock level
          II_4002: item.current_intensity || 0,
          TI_4002: item.temperature_motor || 0,
          prediction: (isAnomaly ? 1 : 0) as 0 | 1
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
                FY_4002: (sensorData as any).damper_opening || (75 + Math.random() * 15),
                PI_4002: sensorData.temperature_opposite || (sensorData.temperature_motor * 0.88),
                LT_4002: 60 + Math.random() * 2,
                II_4002: sensorData.current_intensity || 0,
                TI_4002: sensorData.temperature_motor || 0,
                prediction: (isAnomaly ? 1 : 0) as 0 | 1
              };
              
              // Track alerts
              if (isAnomaly) {
                setAlertHistory(prev => [{
                  timestamp,
                  type: 'anomaly' as const,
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

  // Display data: slider position > frozen when paused > live when active
  const displayData = isHistoricalMode ? getDisplayDataForSlider() : (isPaused ? frozenData : data);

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
        value: 6.0,
        label: 'Seuil Critique (6.0 mm/s)',
        color: '#dc2626'
      };
    } else if (activeTab === 'process') {
      return {
        value: 90,
        label: 'Seuil Critique (90°C)',
        color: '#dc2626'
      };
    } else {
      return {
        value: 35,
        label: 'Seuil Critique (35A)',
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
          font: { family: 'Inter, sans-serif', size: 12, weight: 500 }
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
              position: 'start',
              yAdjust: -10,
              backgroundColor: 'rgba(220, 38, 38, 0.9)',
              color: '#ffffff',
              font: {
                size: 11,
                weight: 'bold'
              },
              padding: 6,
              borderRadius: 4
            }
          },
          ...(isCritical && {
            dangerZone: {
              type: 'box',
              yMin: threshold.value,
              yMax: activeTab === 'mechanical' ? 12 : activeTab === 'process' ? 110 : 45,
              backgroundColor: 'rgba(220, 38, 38, 0.08)',
              borderWidth: 0,
            }
          })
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
        <p className={`text-xl font-bold ${isDanger ? 'text-red-600' : 'text-gray-900 dark:text-white'}`}>
          {value} <span className="text-xs font-normal text-gray-400">{unit}</span>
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
      
      {/* 1. Equipment Information Header */}
      <div className="bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700">
        <div className="p-6">
          {/* Header with aligned layout */}
          <div className="flex items-start gap-6">
            <div className="w-20 h-20 bg-gradient-to-br from-green-500 to-emerald-600 rounded-xl flex items-center justify-center flex-shrink-0 shadow-lg">
              <Fan size={40} className="text-white" strokeWidth={2} />
            </div>
            <div className="flex-1">
              <h1 className="text-2xl font-semibold text-slate-900 dark:text-white mb-4">
                Ventilateur C07
              </h1>
              
              {/* Equipment Details Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {/* Unité */}
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <Cpu size={16} className="text-slate-400" />
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider">Unité</p>
              </div>
              <p className="text-sm font-semibold text-slate-900 dark:text-white">JFC V</p>
            </div>

            {/* Zone */}
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <Wind size={16} className="text-slate-400" />
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider">Zone</p>
              </div>
              <p className="text-sm font-semibold text-slate-900 dark:text-white">Section Lavage des Gaz</p>
            </div>

            {/* Fonction */}
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <Activity size={16} className="text-slate-400" />
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider">Fonction</p>
              </div>
              <p className="text-sm font-semibold text-slate-900 dark:text-white">Aspiration des gaz</p>
            </div>

            {/* Installation */}
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <Clock size={16} className="text-slate-400" />
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider">Date Installation</p>
              </div>
              <p className="text-sm font-semibold text-slate-900 dark:text-white">15 Mars 2018</p>
            </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 2. Analyse Détaillée des Capteurs */}
      <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-6">
        <div className="flex items-center justify-between mb-5">
          <div>
            <h3 className="font-semibold text-lg text-slate-900 dark:text-white">
              Analyse Détaillée des Capteurs
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              {new Date(contextData.timestamp).toLocaleString('fr-FR')}
            </p>
          </div>
          {contextData.prediction === 1 && (
            <span className="bg-red-50 text-red-700 dark:bg-red-900/30 dark:text-red-400 px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
              Anomalie Détectée
            </span>
          )}
        </div>
        
        {/* AI Analysis Banner */}
        <div className={`p-4 rounded-xl mb-6 border ${contextData.prediction === 1 ? 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800/50' : 'bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-700/50'}`}>
          <div className="flex items-start gap-3">
            <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${contextData.prediction === 1 ? 'bg-red-100 dark:bg-red-900/40' : 'bg-green-100 dark:bg-green-800/50'}`}>
              <svg className={`w-5 h-5 ${contextData.prediction === 1 ? 'text-red-600 dark:text-red-400' : 'text-green-600 dark:text-green-400'}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                {contextData.prediction === 1 ? (
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                ) : (
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                )}
              </svg>
            </div>
            <div>
              <p className="text-sm font-semibold text-slate-900 dark:text-white mb-1">
                {contextData.prediction === 1 ? 'Diagnostic IA: Anomalie' : 'Diagnostic IA: Fonctionnement Normal'}
              </p>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                {contextData.prediction === 1 
                  ? "Les paramètres dépassent les seuils critiques. Une inspection immédiate est recommandée pour éviter une défaillance." 
                  : "Tous les paramètres sont dans les plages acceptables. Le système fonctionne de manière optimale."}
              </p>
            </div>
          </div>
        </div>

        {/* Sensors Grid */}
        <div className="space-y-4">
          <h4 className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-3">
            Paramètres des Capteurs
          </h4>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {/* Vibration Moteur */}
            <div className="relative p-4 bg-white dark:bg-slate-800 rounded-xl hover:shadow-lg transition-all duration-200 border border-slate-200 dark:border-slate-700">
              <div className="flex items-center gap-3 mb-3">
                <div className="w-10 h-10 rounded-lg bg-purple-50 dark:bg-purple-900/20 flex items-center justify-center">
                  <svg className="w-5 h-5 text-purple-600 dark:text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">Vibration Moteur</p>
                </div>
              </div>
              <p className="text-2xl font-bold text-slate-900 dark:text-white">
                {contextData.VI_4002.toFixed(2)}
                <span className="text-sm font-normal text-slate-600 dark:text-slate-400 ml-1">mm/s</span>
              </p>
              {contextData.VI_4002 > 6.0 && (
                <span className="absolute top-3 right-3 w-2 h-2 bg-red-500 rounded-full animate-pulse"></span>
              )}
            </div>

            {/* Vibration Opposé */}
            <div className="relative p-4 bg-white dark:bg-slate-800 rounded-xl hover:shadow-lg transition-all duration-200 border border-slate-200 dark:border-slate-700">
              <div className="flex items-center gap-3 mb-3">
                <div className="w-10 h-10 rounded-lg bg-purple-50 dark:bg-purple-900/20 flex items-center justify-center">
                  <svg className="w-5 h-5 text-purple-600 dark:text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">Vibration Opposé</p>
                </div>
              </div>
              <p className="text-2xl font-bold text-slate-900 dark:text-white">
                {contextData.SI_4002.toFixed(2)}
                <span className="text-sm font-normal text-slate-600 dark:text-slate-400 ml-1">mm/s</span>
              </p>
            </div>

            {/* Température Moteur */}
            <div className="relative p-4 bg-white dark:bg-slate-800 rounded-xl hover:shadow-lg transition-all duration-200 border border-slate-200 dark:border-slate-700">
              <div className="flex items-center gap-3 mb-3">
                <div className="w-10 h-10 rounded-lg bg-orange-50 dark:bg-orange-900/20 flex items-center justify-center">
                  <svg className="w-5 h-5 text-orange-600 dark:text-orange-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">Température Moteur</p>
                </div>
              </div>
              <p className="text-2xl font-bold text-slate-900 dark:text-white">
                {contextData.TI_4002.toFixed(1)}
                <span className="text-sm font-normal text-slate-600 dark:text-slate-400 ml-1">°C</span>
              </p>
              {contextData.TI_4002 > 90 && (
                <span className="absolute top-3 right-3 w-2 h-2 bg-red-500 rounded-full animate-pulse"></span>
              )}
            </div>

            {/* Température Opposé */}
            <div className="relative p-4 bg-white dark:bg-slate-800 rounded-xl hover:shadow-lg transition-all duration-200 border border-slate-200 dark:border-slate-700">
              <div className="flex items-center gap-3 mb-3">
                <div className="w-10 h-10 rounded-lg bg-orange-50 dark:bg-orange-900/20 flex items-center justify-center">
                  <svg className="w-5 h-5 text-orange-600 dark:text-orange-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">Température Opposé</p>
                </div>
              </div>
              <p className="text-2xl font-bold text-slate-900 dark:text-white">
                {contextData.PI_4002.toFixed(1)}
                <span className="text-sm font-normal text-slate-600 dark:text-slate-400 ml-1">°C</span>
              </p>
            </div>

            {/* Ampérage */}
            <div className="relative p-4 bg-white dark:bg-slate-800 rounded-xl hover:shadow-lg transition-all duration-200 border border-slate-200 dark:border-slate-700">
              <div className="flex items-center gap-3 mb-3">
                <div className="w-10 h-10 rounded-lg bg-blue-50 dark:bg-blue-900/20 flex items-center justify-center">
                  <svg className="w-5 h-5 text-blue-600 dark:text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">Ampérage Moteur</p>
                </div>
              </div>
              <p className="text-2xl font-bold text-slate-900 dark:text-white">
                {contextData.II_4002.toFixed(1)}
                <span className="text-sm font-normal text-slate-600 dark:text-slate-400 ml-1">A</span>
              </p>
              {contextData.II_4002 > 35 && (
                <span className="absolute top-3 right-3 w-2 h-2 bg-red-500 rounded-full animate-pulse"></span>
              )}
            </div>

            {/* Ouverture Volets */}
            <div className="relative p-4 bg-white dark:bg-slate-800 rounded-xl hover:shadow-lg transition-all duration-200 border border-slate-200 dark:border-slate-700">
              <div className="flex items-center gap-3 mb-3">
                <div className="w-10 h-10 rounded-lg bg-green-50 dark:bg-green-900/20 flex items-center justify-center">
                  <svg className="w-5 h-5 text-green-600 dark:text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4" />
                  </svg>
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">Ouverture Volets</p>
                </div>
              </div>
              <p className="text-2xl font-bold text-slate-900 dark:text-white">
                {contextData.FY_4002.toFixed(0)}
                <span className="text-sm font-normal text-slate-600 dark:text-slate-400 ml-1">%</span>
              </p>
            </div>
          </div>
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
      {isCritical && (
        <div className="flex items-center justify-between gap-4 px-4 py-3 rounded border-l-4 bg-red-50 dark:bg-red-900/10 border-red-500">
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <AlertCircle size={18} className="text-red-600 dark:text-red-400 flex-shrink-0" />
            
            <div className="flex items-center gap-2 flex-wrap text-sm min-w-0">
              <span className="font-semibold text-red-900 dark:text-red-300">
                Anomalie
              </span>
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
            </div>
          </div>
        </div>
      )}

      {/* 3. Timeline Chart */}
      <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
        
        {/* Header with Tabs */}
        <div className="bg-gradient-to-r from-gray-50 to-gray-100 dark:from-gray-800 dark:to-gray-900 border-b-2 border-gray-200 dark:border-gray-700 p-4">
          <div className="flex items-center justify-between gap-3 mb-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-green-600 rounded-lg shadow-md">
                <TrendingUp size={20} className="text-white" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-gray-900 dark:text-white">Dashboard</h3>
                <p className="text-xs text-gray-500 dark:text-gray-400">Surveillance en temps réel - Ventilateur C07</p>
              </div>
            </div>
            
            {/* Live/Pause Controls */}
            <div className="flex items-center gap-2">
              <button
                onClick={handleTogglePause}
                className={`text-sm font-medium flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition-all border ${
                  !isPaused
                    ? 'bg-gradient-to-r from-green-500 to-green-600 text-white border-green-600 shadow-sm'
                    : 'bg-slate-50 dark:bg-slate-800 text-slate-600 hover:text-slate-700 dark:text-slate-400 border-slate-200 dark:border-slate-700'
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
                className={`text-sm font-medium flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition-all border ${
                  isPaused
                    ? 'bg-gradient-to-r from-amber-500 to-orange-600 text-white border-orange-600 shadow-sm'
                    : 'bg-slate-50 dark:bg-slate-800 text-slate-600 hover:text-slate-700 dark:text-slate-400 border-slate-200 dark:border-slate-700'
                }`}
              >
                <Pause size={14} />
                <span>PAUSE</span>
              </button>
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
        <div className="p-4 h-[280px] relative">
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

      {/* Timeline Scroll */}
      <div 
        className="mt-4 overflow-x-auto"
        onScroll={(e) => {
          const target = e.currentTarget;
          const scrollPercentage = (target.scrollLeft / (target.scrollWidth - target.clientWidth)) * 100;
          handleSliderChange(100 - scrollPercentage);
        }}
      >
        <div style={{ width: '400%', height: '8px', background: 'linear-gradient(to right, #a855f7, #22c55e)' }} />
      </div>
      
      {isHistoricalMode && (
        <div className="mt-2 text-center">
          <button
            onClick={() => handleSliderChange(100)}
            className="text-xs text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200"
          >
            {getSliderTimestamp()} • Click to return live
          </button>
        </div>
      )}

    </div>
  );
};

export default Timeline;
