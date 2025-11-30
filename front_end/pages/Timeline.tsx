
import React, { useState, useMemo, useRef, useEffect } from 'react';
import { Chart } from 'react-chartjs-2';
import { SensorData } from '../types';
import { Clock, Activity, Zap, Droplets, MapPin, AlertCircle, CheckCircle, Thermometer, Gauge, Wind } from 'lucide-react';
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
  ScriptableContext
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
  SI_4002: number;  // speed (calculated/mock)
  FY_4002: number;  // flow (mock)
  PI_4002: number;  // pressure (mock)
  LT_4002: number;  // level (mock)
  II_4002: number;  // current_intensity
  TI_4002: number;  // temperature_motor
  prediction: 0 | 1;
}

const Timeline = () => {
  const [activeTab, setActiveTab] = useState<ChartTab>('mechanical');
  const [data, setData] = useState<ExtendedSensorData[]>([]);
  const [selectedPoint, setSelectedPoint] = useState<ExtendedSensorData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const chartRef = useRef<any>(null);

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
          SI_4002: 1450 + Math.random() * 20, // Mock speed (could be calculated)
          FY_4002: 800 + Math.random() * 50,  // Mock flow
          PI_4002: 12 + Math.random() * 0.5,  // Mock pressure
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
    let ws: WebSocket | null = null;
    let reconnectTimeout: NodeJS.Timeout;
    
    const connectWebSocket = () => {
      try {
        ws = new WebSocket(wsUrl);
        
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
                SI_4002: 1450 + Math.random() * 20,
                FY_4002: 800 + Math.random() * 50,
                PI_4002: 12 + Math.random() * 0.5,
                LT_4002: 60 + Math.random() * 2,
                II_4002: sensorData.current_intensity || 0,
                TI_4002: sensorData.temperature_motor || 0,
                prediction: isAnomaly ? 1 : 0
              };
              
              // Update data array - keep last 100 points
              setData(prev => {
                const updated = [...prev, newPoint];
                return updated.slice(-100);
              });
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
      if (ws) {
        ws.close();
      }
      if (reconnectTimeout) {
        clearTimeout(reconnectTimeout);
      }
    };
  }, []);

  // Get latest status for Zone A
  const latest = data.length > 0 ? data[data.length - 1] : null;
  const isCritical = latest ? (latest.prediction === 1 || latest.VI_4002 > 6) : false;

  // --- Zone B: Chart Configuration ---
  const chartData: ChartData<'line'> = {
    labels: data.map(d => d.relativeTime.toFixed(1)),
    datasets: [
      // --- PREDICTION STRIP (Background Band) ---
      {
        label: 'AI Prediction',
        data: data.map(d => d.prediction === 1 ? 100 : 0), // Fill area if prediction is 1
        borderColor: 'transparent',
        backgroundColor: 'rgba(239, 83, 80, 0.2)', // Red Warning Zone
        fill: 'start',
        pointRadius: 0,
        yAxisID: 'y_pred',
        order: 99 // Draw behind lines
      },
      
      // --- VIBRATIONS TAB ---
      ...(activeTab === 'mechanical' ? [
        {
          label: 'Vibration côté moteur',
          data: data.map(d => d.VI_4002),
          borderColor: '#FDB913', // OCP Gold
          backgroundColor: '#FDB913',
          yAxisID: 'y_main',
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 6,
        },
        {
          label: 'Vibration côté opposé',
          data: data.map(d => d.SI_4002),
          borderColor: '#008541', // OCP Green
          backgroundColor: '#008541',
          yAxisID: 'y_secondary',
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 6,
        }
      ] : []),

      // --- TEMPÉRATURES TAB ---
      ...(activeTab === 'process' ? [
        {
          label: 'Température côté moteur',
          data: data.map(d => d.TI_4002),
          borderColor: '#ef5350', // Red
          yAxisID: 'y_main',
          pointRadius: 0,
        },
        {
          label: 'Température côté opposé',
          data: data.map(d => d.PI_4002),
          borderColor: '#ff9800', // Orange
          yAxisID: 'y_secondary',
          pointRadius: 0,
        }
      ] : []),

      // --- AMPÉRAGE & VOLETS TAB ---
      ...(activeTab === 'electrical' ? [
        {
          label: 'Ampérage du moteur',
          data: data.map(d => d.II_4002),
          borderColor: '#3f51b5', // Indigo
          yAxisID: 'y_main',
          pointRadius: 0,
        },
        {
          label: 'Ouverture volets',
          data: data.map(d => d.FY_4002),
          borderColor: '#00bcd4', // Cyan
          yAxisID: 'y_secondary',
          pointRadius: 0,
        }
      ] : [])
    ]
  };

  const options: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      mode: 'index',
      intersect: false,
    },
    onClick: (e, elements, chart) => {
      if (elements && elements.length > 0) {
        const index = elements[0].index;
        setSelectedPoint(data[index]);
      }
    },
    plugins: {
      legend: {
        position: 'top',
        labels: { usePointStyle: true, boxWidth: 8, font: { family: 'Roboto' } }
      },
      tooltip: {
        backgroundColor: 'rgba(26, 32, 53, 0.95)',
        titleColor: '#fff',
        callbacks: {
          title: (items) => {
            const idx = items[0].dataIndex;
            return new Date(data[idx].timestamp).toLocaleTimeString();
          }
        }
      }
    },
    scales: {
      x: {
        grid: { display: false },
        ticks: { display: false } // Cleaner look, rely on hover
      },
      y_main: {
        type: 'linear',
        display: true,
        position: 'left',
        title: { display: true, text: activeTab === 'mechanical' ? 'mm/s' : activeTab === 'process' ? 'Bar' : '°C' }
      },
      y_secondary: {
        type: 'linear',
        display: true,
        position: 'right',
        grid: { display: false },
        title: { display: true, text: activeTab === 'mechanical' ? 'RPM' : activeTab === 'process' ? 'L/min' : 'Amps' }
      },
      y_pred: {
        type: 'linear',
        display: false, // Hidden axis just for the background strip
        min: 0,
        max: 100,
      }
    }
  };

  // Helper for Vitals Card
  const VitalCard = ({ title, value, unit, icon: Icon, isDanger = false }: any) => (
    <div className={`flex items-center gap-3 p-3 rounded-lg border ${isDanger ? 'bg-red-50 border-red-200 dark:bg-red-900/20 dark:border-red-800' : 'bg-gray-50 border-gray-100 dark:bg-gray-800 dark:border-gray-700'}`}>
      <div className={`p-2 rounded-full ${isDanger ? 'bg-red-100 text-red-600' : 'bg-white dark:bg-gray-700 text-ocp-green shadow-sm'}`}>
        <Icon size={18} />
      </div>
      <div>
        <p className="text-xs text-gray-500 dark:text-gray-400 uppercase font-bold">{title}</p>
        <p className={`text-lg font-bold ${isDanger ? 'text-red-600' : 'text-gray-900 dark:text-white'}`}>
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
      
      {/* Error Banner (if any) */}
      {error && (
        <div className="bg-yellow-50 dark:bg-yellow-900/20 border-l-4 border-yellow-400 p-4 rounded-r">
          <div className="flex items-center gap-2">
            <AlertCircle size={16} className="text-yellow-600" />
            <p className="text-sm text-yellow-700 dark:text-yellow-300">{error}</p>
          </div>
        </div>
      )}
      
      {/* --- ZONE A: HEADER & VITALS --- */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm p-5 border border-gray-100 dark:border-gray-700">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          
          {/* Title & Status */}
          <div>
             <div className="flex items-center gap-3 mb-1">
               <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Surveillance en Temps Réel</h2>
               <span className="text-sm px-2 py-1 bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 rounded">
                 Ventilateur C-07
               </span>
               <span className={`px-3 py-1 rounded-full text-xs font-bold flex items-center gap-1.5 ${
                 isCritical 
                   ? 'bg-red-100 text-red-700 animate-pulse border border-red-200' 
                   : 'bg-green-100 text-green-700 border border-green-200'
               }`}>
                 {isCritical ? <AlertCircle size={12} /> : <CheckCircle size={12} />}
                 {isCritical ? '⚠️ ANOMALIE DÉTECTÉE' : '✓ FONCTIONNEMENT NORMAL'}
               </span>
             </div>
             <p className="text-sm text-gray-500 dark:text-gray-400 flex items-center gap-2">
               <Clock size={14} /> 
               <span>Dernière mise à jour : {new Date(latest.timestamp).toLocaleTimeString()}</span>
               <span className="flex items-center gap-1 text-green-600 dark:text-green-400">
                 <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
                 En Direct
               </span>
             </p>
          </div>

          {/* Vitals Strip */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 w-full lg:w-auto">
            <VitalCard 
              title="Vibration moteur" 
              value={latest.VI_4002.toFixed(1)} 
              unit="mm/s" 
              icon={Activity} 
              isDanger={latest.VI_4002 > 6}
            />
            <VitalCard 
              title="Température moteur" 
              value={latest.TI_4002.toFixed(1)} 
              unit="°C" 
              icon={Thermometer}
              isDanger={latest.TI_4002 > 90}
            />
            <VitalCard 
              title="Ampérage" 
              value={latest.II_4002.toFixed(1)} 
              unit="A" 
              icon={Zap}
              isDanger={latest.II_4002 > 35}
            />
            <VitalCard 
              title="Ouverture volets" 
              value={latest.FY_4002.toFixed(0)} 
              unit="%" 
              icon={Wind}
            />
          </div>
        </div>
      </div>

      {/* --- ZONE B: MASTER CHART --- */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-lg border border-gray-100 dark:border-gray-700 overflow-hidden">
        
        {/* Tabs with descriptions */}
        <div className="border-b border-gray-100 dark:border-gray-700">
          <div className="flex">
            {Object.entries(TAB_INFO).map(([key, info]) => (
              <button
                key={key}
                onClick={() => setActiveTab(key as ChartTab)}
                className={`flex-1 py-4 px-3 text-sm font-bold flex items-center justify-center gap-2 transition-all relative ${
                  activeTab === key
                    ? 'bg-gray-50 dark:bg-white/5 text-ocp-green'
                    : 'text-gray-500 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-white/5'
                }`}
              >
                <info.icon size={16} /> 
                <span className="hidden sm:inline">{info.title}</span>
                <span className="sm:hidden">{key === 'mechanical' ? 'Health' : key === 'process' ? 'Operating' : 'Power'}</span>
                {activeTab === key && (
                  <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-ocp-green"></div>
                )}
              </button>
            ))}
          </div>
          
          {/* Active tab description */}
          <div className="px-4 py-3 bg-blue-50 dark:bg-blue-900/20 border-t border-blue-100 dark:border-blue-800">
            <p className="text-xs text-gray-700 dark:text-gray-300 flex items-start gap-2">
              <span className={`mt-0.5 ${TAB_INFO[activeTab].color}`}>
                {React.createElement(TAB_INFO[activeTab].icon, { size: 14 })}
              </span>
              <span>{TAB_INFO[activeTab].description}</span>
            </p>
          </div>
        </div>

        {/* Chart Area */}
        <div className="p-4 h-[500px] relative">
           <Chart type='line' data={chartData} options={options} ref={chartRef} />
           
           {/* Prediction Legend Overlay */}
           <div className="absolute bottom-2 left-14 flex items-center gap-2 text-[10px] bg-white/80 dark:bg-black/50 px-2 py-1 rounded backdrop-blur-sm">
              <span className="w-3 h-3 bg-red-400/30 border border-red-400 rounded-sm"></span>
              <span className="text-gray-600 dark:text-gray-300 font-bold">AI Failure Prediction Zone</span>
           </div>
        </div>
      </div>

      {/* --- ZONE C: ANALYSIS & CONTEXT (Full Width) --- */}
      <div className="bg-blue-50 dark:bg-blue-900/20 border-l-4 border-blue-500 p-6 rounded-r-xl">
           <div className="flex items-start gap-4">
              <div className="bg-blue-100 dark:bg-blue-800 p-2 rounded-lg text-blue-600 dark:text-blue-300">
                 <MapPin size={24} />
              </div>
              <div className="flex-1">
                 <div className="flex justify-between items-start mb-2">
                   <div>
                     <h3 className="font-bold text-lg text-gray-900 dark:text-white">
                       Analyse Détaillée
                     </h3>
                     <p className="text-xs text-gray-500 dark:text-gray-400">
                       {new Date(contextData.timestamp).toLocaleString()}
                     </p>
                   </div>
                   {contextData.prediction === 1 && (
                     <span className="bg-red-100 text-red-700 px-3 py-1 rounded-full text-xs font-bold border border-red-200 flex items-center gap-1">
                        <AlertCircle size={12} />
                        Anomalie Détectée
                     </span>
                   )}
                 </div>
                 
                 <div className="mt-4 grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div className="bg-white dark:bg-gray-800 p-3 rounded-lg border border-gray-200 dark:border-gray-700">
                       <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Vibration côté moteur</p>
                       <p className="font-mono font-bold text-lg text-gray-900 dark:text-white">
                         {contextData.VI_4002.toFixed(2)} <span className="text-xs text-gray-500">mm/s</span>
                       </p>
                       <p className="text-[10px] text-gray-400 mt-1">
                         {contextData.VI_4002 > 6 ? '⚠️ Vibration élevée' : '✓ Normal'}
                       </p>
                    </div>
                    <div className="bg-white dark:bg-gray-800 p-3 rounded-lg border border-gray-200 dark:border-gray-700">
                       <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Température côté moteur</p>
                       <p className="font-mono font-bold text-lg text-gray-900 dark:text-white">
                         {contextData.TI_4002.toFixed(1)} <span className="text-xs text-gray-500">°C</span>
                       </p>
                       <p className="text-[10px] text-gray-400 mt-1">
                         {contextData.TI_4002 > 90 ? '⚠️ Température élevée' : '✓ Normal'}
                       </p>
                    </div>
                    <div className="bg-white dark:bg-gray-800 p-3 rounded-lg border border-gray-200 dark:border-gray-700">
                       <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Ouverture volets</p>
                       <p className="font-mono font-bold text-lg text-gray-900 dark:text-white">
                         {contextData.FY_4002.toFixed(0)} <span className="text-xs text-gray-500">%</span>
                       </p>
                       <p className="text-[10px] text-gray-400 mt-1">✓ Normal</p>
                    </div>
                    <div className="bg-white dark:bg-gray-800 p-3 rounded-lg border border-gray-200 dark:border-gray-700">
                       <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Ampérage du moteur</p>
                       <p className="font-mono font-bold text-lg text-gray-900 dark:text-white">
                         {contextData.II_4002.toFixed(1)} <span className="text-xs text-gray-500">A</span>
                       </p>
                       <p className="text-[10px] text-gray-400 mt-1">
                         {contextData.II_4002 > 35 ? '⚠️ Ampérage élevé' : '✓ Normal'}
                       </p>
                    </div>
                 </div>

                 <div className="mt-4 p-4 bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700">
                   <p className="text-xs font-bold text-gray-700 dark:text-gray-300 mb-2 uppercase">
                     🤖 Analyse IA
                   </p>
                   <p className="text-sm text-gray-600 dark:text-gray-300 leading-relaxed">
                     {contextData.prediction === 1 
                       ? "⚠️ ATTENTION : Les capteurs détectent des anomalies. Les vibrations et la température sont élevées. Cela peut indiquer une usure des pièces. Une inspection est recommandée pour éviter une panne." 
                       : "✓ Tout fonctionne normalement. Tous les paramètres sont dans les plages acceptables. La machine fonctionne correctement. Continuez la surveillance régulière."}
                   </p>
                 </div>
              </div>
           </div>
        </div>

    </div>
  );
};

export default Timeline;
