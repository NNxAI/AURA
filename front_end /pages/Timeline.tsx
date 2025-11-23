
import React, { useState, useMemo, useRef } from 'react';
import { Chart } from 'react-chartjs-2';
import { SensorData } from '../types';
import { Clock, Activity, Zap, Droplets, MapPin, AlertCircle, CheckCircle, Thermometer, Gauge, Wind } from 'lucide-react';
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

// --- Mock Data Generator (Simulating CSV) ---
const generateData = (): SensorData[] => {
  const data: SensorData[] = [];
  const now = Date.now();
  const totalPoints = 100;
  
  for (let i = 0; i < totalPoints; i++) {
    const relTime = -(totalPoints - i) / 2; // 0.5 hour steps
    
    // Simulate a "Failure Event" around -10h to -5h
    const isFailure = i > 75 && i < 85 ? 1 : 0;
    
    data.push({
      timestamp: now + (relTime * 3600 * 1000),
      relativeTime: relTime,
      
      // Mechanical
      VI_4002: 4 + Math.random() * 0.5 + (isFailure * 3), // Vibration (Normal ~4.2)
      SI_4002: 1450 + Math.random() * 20 - (isFailure * 200), // Speed (Normal ~1450)
      
      // Process
      FY_4002: 800 + Math.random() * 50, // Flow
      PI_4002: 12 + Math.random() * 0.5 - (isFailure * 2), // Pressure (Normal ~12)
      LT_4002: 60 + Math.random() * 2, // Level
      
      // Electrical
      II_4002: 25 + Math.random() + (isFailure * 10), // Current
      TI_4002: 85 + Math.random() * 2 + (isFailure * 15), // Temp (Normal ~88)
      
      prediction: isFailure as 0 | 1
    });
  }
  return data;
};

const Timeline = () => {
  const [activeTab, setActiveTab] = useState<ChartTab>('mechanical');
  const [data] = useState<SensorData[]>(generateData());
  const [selectedPoint, setSelectedPoint] = useState<SensorData | null>(null);
  const chartRef = useRef<any>(null);

  // Get latest status for Zone A
  const latest = data[data.length - 1];
  const isCritical = latest.prediction === 1 || latest.VI_4002 > 6;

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
      
      // --- MECHANICAL TAB ---
      ...(activeTab === 'mechanical' ? [
        {
          label: 'Vibration (VI_4002)',
          data: data.map(d => d.VI_4002),
          borderColor: '#FDB913', // OCP Gold
          backgroundColor: '#FDB913',
          yAxisID: 'y_main',
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 6,
        },
        {
          label: 'Speed (SI_4002)',
          data: data.map(d => d.SI_4002),
          borderColor: '#008541', // OCP Green
          backgroundColor: '#008541',
          yAxisID: 'y_secondary',
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 6,
        }
      ] : []),

      // --- PROCESS TAB ---
      ...(activeTab === 'process' ? [
        {
          label: 'Pressure (PI_4002)',
          data: data.map(d => d.PI_4002),
          borderColor: '#00bcd4', // Cyan
          yAxisID: 'y_main',
          pointRadius: 0,
        },
        {
          label: 'Flow (FY_4002)',
          data: data.map(d => d.FY_4002),
          borderColor: '#3f51b5', // Indigo
          yAxisID: 'y_secondary',
          pointRadius: 0,
        }
      ] : []),

      // --- ELECTRICAL TAB ---
      ...(activeTab === 'electrical' ? [
        {
          label: 'Temp (TI_4002)',
          data: data.map(d => d.TI_4002),
          borderColor: '#ef5350', // Red
          yAxisID: 'y_main',
          pointRadius: 0,
        },
        {
          label: 'Current (II_4002)',
          data: data.map(d => d.II_4002),
          borderColor: '#ff9800', // Orange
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

  return (
    <div className="space-y-6 animate-fade-in pb-10">
      
      {/* --- ZONE A: HEADER & VITALS --- */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm p-5 border border-gray-100 dark:border-gray-700">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          
          {/* Title & Status */}
          <div>
             <div className="flex items-center gap-3 mb-1">
               <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Digital Twin: Ventilator C-07</h2>
               <span className={`px-3 py-1 rounded-full text-xs font-bold flex items-center gap-1.5 ${
                 isCritical 
                   ? 'bg-red-100 text-red-700 animate-pulse border border-red-200' 
                   : 'bg-green-100 text-green-700 border border-green-200'
               }`}>
                 {isCritical ? <AlertCircle size={12} /> : <CheckCircle size={12} />}
                 {isCritical ? 'CRITICAL FAILURE' : 'SYSTEM HEALTHY'}
               </span>
             </div>
             <p className="text-sm text-gray-500 dark:text-gray-400 flex items-center gap-1">
               <Clock size={14} /> Data synced: {new Date(latest.timestamp).toLocaleTimeString()}
             </p>
          </div>

          {/* Vitals Strip */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 w-full lg:w-auto">
            <VitalCard 
              title="Vibration" 
              value={latest.VI_4002.toFixed(1)} 
              unit="mm/s" 
              icon={Activity} 
              isDanger={latest.VI_4002 > 6}
            />
            <VitalCard 
              title="Temp" 
              value={latest.TI_4002.toFixed(1)} 
              unit="°C" 
              icon={Thermometer}
              isDanger={latest.TI_4002 > 90}
            />
            <VitalCard 
              title="Pressure" 
              value={latest.PI_4002.toFixed(1)} 
              unit="Bar" 
              icon={Gauge}
            />
            <VitalCard 
              title="Speed" 
              value={latest.SI_4002.toFixed(0)} 
              unit="RPM" 
              icon={Wind}
            />
          </div>
        </div>
      </div>

      {/* --- ZONE B: MASTER CHART --- */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-lg border border-gray-100 dark:border-gray-700 overflow-hidden">
        
        {/* Tabs */}
        <div className="flex border-b border-gray-100 dark:border-gray-700">
          {[
            { id: 'mechanical', label: 'Mechanical', icon: Activity },
            { id: 'process', label: 'Process', icon: Droplets },
            { id: 'electrical', label: 'Electrical', icon: Zap },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as ChartTab)}
              className={`flex-1 py-4 text-sm font-bold flex items-center justify-center gap-2 transition-colors ${
                activeTab === tab.id
                  ? 'bg-gray-50 dark:bg-white/5 text-ocp-green border-b-2 border-ocp-green'
                  : 'text-gray-500 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-white/5'
              }`}
            >
              <tab.icon size={16} /> {tab.label}
            </button>
          ))}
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
                 <div className="flex justify-between items-start">
                   <h3 className="font-bold text-lg text-gray-900 dark:text-white">
                     Analysis Point: {new Date(contextData.timestamp).toLocaleTimeString()}
                   </h3>
                   {contextData.prediction === 1 && (
                     <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded text-xs font-bold border border-red-200">
                        AI FLAGGED EVENT
                     </span>
                   )}
                 </div>
                 
                 <div className="mt-4 grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div>
                       <p className="text-xs text-gray-500 uppercase">Vibration (VI)</p>
                       <p className="font-mono font-bold">{contextData.VI_4002.toFixed(2)}</p>
                    </div>
                    <div>
                       <p className="text-xs text-gray-500 uppercase">Temp (TI)</p>
                       <p className="font-mono font-bold">{contextData.TI_4002.toFixed(1)}°C</p>
                    </div>
                    <div>
                       <p className="text-xs text-gray-500 uppercase">Flow (FY)</p>
                       <p className="font-mono font-bold">{contextData.FY_4002.toFixed(0)}</p>
                    </div>
                    <div>
                       <p className="text-xs text-gray-500 uppercase">Current (II)</p>
                       <p className="font-mono font-bold">{contextData.II_4002.toFixed(1)}A</p>
                    </div>
                 </div>

                 <p className="mt-4 text-sm text-gray-600 dark:text-gray-300">
                   {contextData.prediction === 1 
                     ? "The AI model detected a distinct pattern correlation between rising vibration and temperature levels here. This signature matches previous bearing failures." 
                     : "Sensor readings appear within normal operating thresholds. No anomalies detected by the predictive model."}
                 </p>
              </div>
           </div>
        </div>

    </div>
  );
};

export default Timeline;
