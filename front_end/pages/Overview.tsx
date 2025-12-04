
import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Language } from '../types';
import { TRANSLATIONS } from '../constants';
import {
   Activity,
   Wind,
   Droplets,
   Zap,
   Thermometer,
   Gauge,
   CheckCircle,
   AlertTriangle,
   ChevronRight,
   Clock,
   Cpu,
   Fan,
   Plus,
   X
} from 'lucide-react';
import { Line } from 'react-chartjs-2';
import { ALERTS_DATA, CHART_COLORS } from '../constants';
import { createManualAlert, getAlerts } from '../utils/api';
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
   ChartOptions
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

interface ManualAlert {
   id: string;
   timestamp: Date;
   description: string;
   type: string;
   failure_type?: string;
   start_time?: string;
   end_time?: string;
}

interface OverviewProps {
   language: Language;
}

// Professional Gauge Component with Visible Threshold
const RadialGauge: React.FC<{
   value: number;
   max: number;
   unit: string;
   thresholds: { value: number; color: string; label: string }[];
   criticalLimit?: number;
}> = ({ value, max, unit, thresholds, criticalLimit }) => {
   const percentage = Math.min((value / max) * 100, 100);
   const size = 130;
   const center = size / 2;
   const radius = 50;
   const strokeWidth = 10;
   const circumference = 2 * Math.PI * radius;

   // Determine current zone
   let currentZone = thresholds[0];
   for (const threshold of thresholds) {
      if (value >= threshold.value) {
         currentZone = threshold;
      }
   }

   // Calculate zone segments with visible colors
   const zoneSegments = thresholds.map((threshold, idx) => {
      const startPercent = idx === 0 ? 0 : (thresholds[idx - 1].value / max) * 100;
      const endPercent = (threshold.value / max) * 100;
      return {
         color: threshold.color,
         startPercent,
         endPercent
      };
   });

   // Calculate critical limit marker position
   const criticalPercent = criticalLimit ? (criticalLimit / max) * 100 : null;
   const criticalAngle = criticalPercent ? (criticalPercent / 100) * 360 - 90 : null;

   return (
      <div className="flex flex-col items-center gap-3">
         <div className="relative" style={{ width: size, height: size }}>
            <svg width={size} height={size} className="transform -rotate-90">
               {/* Zone background track - more visible */}
               {zoneSegments.map((segment, idx) => {
                  const segmentLength = ((segment.endPercent - segment.startPercent) / 100) * circumference;
                  const offset = circumference - (segment.startPercent / 100) * circumference;
                  
                  return (
                     <circle
                        key={idx}
                        cx={center}
                        cy={center}
                        r={radius}
                        fill="none"
                        stroke={segment.color}
                        strokeWidth={strokeWidth}
                        strokeDasharray={`${segmentLength} ${circumference}`}
                        strokeDashoffset={-offset}
                        opacity={0.25}
                     />
                  );
               })}

               {/* Active progress arc */}
               <circle
                  cx={center}
                  cy={center}
                  r={radius}
                  fill="none"
                  stroke={currentZone.color}
                  strokeWidth={strokeWidth}
                  strokeDasharray={`${(percentage / 100) * circumference} ${circumference}`}
                  strokeLinecap="round"
                  className="transition-all duration-500 ease-out"
               />

               {/* Critical limit marker - more prominent */}
               {criticalAngle !== null && (
                  <g transform={`rotate(${criticalAngle} ${center} ${center})`}>
                     <line
                        x1={center}
                        y1={center - radius - 6}
                        x2={center}
                        y2={center - radius + 6}
                        stroke="#dc2626"
                        strokeWidth="3"
                        strokeLinecap="round"
                     />
                  </g>
               )}
            </svg>

            {/* Center value */}
            <div className="absolute inset-0 flex flex-col items-center justify-center">
               <div className="text-2xl font-semibold leading-none text-slate-900 dark:text-white">
                  {value.toFixed(1)}
               </div>
               <div className="text-xs font-medium text-slate-500 dark:text-slate-400 mt-1">
                  {unit}
               </div>
            </div>
         </div>

         {/* Threshold info below gauge */}
         {criticalLimit && (
            <div className="text-center">
               <div className="text-[10px] font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider">
                  Seuil Critique
               </div>
               <div className="text-sm font-semibold text-red-600 dark:text-red-400 mt-0.5">
                  {criticalLimit} {unit}
               </div>
            </div>
         )}
      </div>
   );
};

const Overview: React.FC<OverviewProps> = ({ language }) => {
   const t = TRANSLATIONS[language].overview;
   const [manualAlerts, setManualAlerts] = useState<ManualAlert[]>([]);
   const [showAddForm, setShowAddForm] = useState(false);
   const [newFailureType, setNewFailureType] = useState('');
   const [newStartTime, setNewStartTime] = useState('');
   const [newEndTime, setNewEndTime] = useState('');
   const [newFailureDesc, setNewFailureDesc] = useState('');
   const [showAllAlerts, setShowAllAlerts] = useState(false);
   const [isSubmitting, setIsSubmitting] = useState(false);

   // Load manual alerts from API on mount
   useEffect(() => {
      const loadManualAlerts = async () => {
         try {
            const alerts = await getAlerts();
            const manualOnly = alerts
               .filter((alert: any) => alert.is_manual)
               .map((alert: any) => ({
                  id: alert.id.toString(),
                  timestamp: new Date(alert.timestamp),
                  description: alert.ai_diagnosis || '',
                  type: alert.type_detail || 'Alerte Manuelle'
               }));
            setManualAlerts(manualOnly);
         } catch (error) {
            console.error('Error loading manual alerts:', error);
         }
      };
      loadManualAlerts();
   }, []);

   const handleAddAlert = async () => {
      if (newFailureType.trim() && newStartTime && !isSubmitting) {
         setIsSubmitting(true);
         try {
            // Send to API - it will automatically capture current sensor data
            const response = await createManualAlert({
               type: newFailureType,
               description: newFailureDesc || newFailureType,
               severity: 'Warning',
               failure_type: newFailureType,
               start_time: newStartTime,
               end_time: newEndTime,
               failure_description: newFailureDesc
            });

            // Add to local state
            const newAlert: ManualAlert = {
               id: response.alert.id.toString(),
               timestamp: new Date(response.alert.timestamp),
               description: newFailureDesc || newFailureType,
               type: newFailureType,
               failure_type: newFailureType,
               start_time: newStartTime,
               end_time: newEndTime
            };
            setManualAlerts([newAlert, ...manualAlerts]);
            setNewFailureType('');
            setNewStartTime('');
            setNewEndTime('');
            setNewFailureDesc('');
            setShowAddForm(false);
         } catch (error) {
            console.error('Error creating manual alert:', error);
            alert('Erreur lors de la création de l\'alerte. Veuillez réessayer.');
         } finally {
            setIsSubmitting(false);
         }
      }
   };

   // --- MECHANICAL SPARKLINE CONFIG ---
   // Simulating vibration côté moteur trend
   const sparkData = [4.2, 4.1, 4.3, 4.5, 4.2, 4.8, 5.1, 4.9, 4.2, 4.1];
   const sparklineData: ChartData<'line'> = {
      labels: sparkData.map((_, i) => i),
      datasets: [{
         data: sparkData,
         borderColor: '#9333ea', // Purple/Magenta matching AURA brand
         borderWidth: 2,
         tension: 0.4,
         pointRadius: 0,
         fill: {
            target: 'origin',
            above: 'rgba(147, 51, 234, 0.1)',
         }
      }],
   };

   const sparklineOptions: ChartOptions<'line'> = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
      scales: { x: { display: false }, y: { display: false, min: 0, max: 8 } },
   };

   return (
      <div className="space-y-6 animate-fade-in pb-8">

         {/* --- SENSOR SUBSYSTEM CARDS --- */}
         <div className="grid grid-cols-1 md:grid-cols-3 gap-6">

            {/* Card 1: Vibrations */}
            <Link 
               to="/timeline?subsystem=vibration"
               className="bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 p-5 hover:border-slate-300 dark:hover:border-slate-600 transition-colors cursor-pointer group block"
            >
               <div className="flex items-center justify-between mb-5">
                  <div className="flex items-center gap-2">
                     <Activity size={16} className="text-slate-600 dark:text-slate-400" />
                     <h3 className="text-sm font-medium text-slate-900 dark:text-white uppercase tracking-wide">{t.vibrations}</h3>
                  </div>
                  <ChevronRight size={16} className="text-slate-400 group-hover:text-slate-600 dark:group-hover:text-slate-300 transition-colors" />
               </div>
               <div className="space-y-4">
                  <div>
                     <div className="mb-2">
                        <span className="text-xs font-medium text-slate-600 dark:text-slate-400 uppercase tracking-wider">{t.motor}</span>
                     </div>
                     <RadialGauge
                        value={4.2}
                        max={8}
                        unit="mm/s"
                        criticalLimit={6.0}
                        thresholds={[
                           { value: 0, color: '#16a34a', label: 'Optimal' },
                           { value: 4.5, color: '#f59e0b', label: 'Attention' },
                           { value: 6, color: '#dc2626', label: 'Critique' }
                        ]}
                     />
                  </div>
                  <div>
                     <div className="flex items-center justify-between mb-3">
                        <span className="text-xs font-medium text-slate-600 dark:text-slate-400 uppercase tracking-wider">{t.opposite}</span>
                     </div>
                     <RadialGauge
                        value={3.8}
                        max={8}
                        unit="mm/s"
                        criticalLimit={6.0}
                        thresholds={[
                           { value: 0, color: '#16a34a', label: 'Optimal' },
                           { value: 4.5, color: '#f59e0b', label: 'Attention' },
                           { value: 6, color: '#dc2626', label: 'Critique' }
                        ]}
                     />
                  </div>
               </div>
            </Link>

            {/* Card 2: Températures */}
            <Link 
               to="/timeline?subsystem=temperature"
               className="bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 p-5 hover:border-slate-300 dark:hover:border-slate-600 transition-colors cursor-pointer group block"
            >
               <div className="flex items-center justify-between mb-5">
                  <div className="flex items-center gap-2">
                     <Thermometer size={16} className="text-slate-600 dark:text-slate-400" />
                     <h3 className="text-sm font-medium text-slate-900 dark:text-white uppercase tracking-wide">{t.temperatures}</h3>
                  </div>
                  <ChevronRight size={16} className="text-slate-400 group-hover:text-slate-600 dark:group-hover:text-slate-300 transition-colors" />
               </div>

               <div className="space-y-4">
                  {/* Motor */}
                  <div>
                     <div className="flex items-center justify-between mb-2">
                        <span className="text-xs font-medium text-slate-600 dark:text-slate-400 uppercase tracking-wider">{t.motor}</span>
                        {82 > 80 && (
                           <AlertTriangle size={14} className="text-red-500" />
                        )}
                     </div>
                     <RadialGauge
                        value={82}
                        max={120}
                        unit="°C"
                        criticalLimit={90}
                        thresholds={[
                           { value: 0, color: '#16a34a', label: 'Optimal' },
                           { value: 60, color: '#f59e0b', label: 'Attention' },
                           { value: 80, color: '#dc2626', label: 'Critique' }
                        ]}
                     />
                  </div>

                  {/* Opposite Side Temperature */}
                  <div>
                     <div className="flex items-center justify-between mb-3">
                        <span className="text-xs font-medium text-slate-600 dark:text-slate-400 uppercase tracking-wider">{t.opposite}</span>
                     </div>
                     <RadialGauge
                        value={68}
                        max={120}
                        unit="°C"
                        criticalLimit={90}
                        thresholds={[
                           { value: 0, color: '#16a34a', label: 'Optimal' },
                           { value: 60, color: '#f59e0b', label: 'Attention' },
                           { value: 80, color: '#dc2626', label: 'Critique' }
                        ]}
                     />
                  </div>
               </div>
            </Link>

            {/* Card 3: Électrique */}
            <Link 
               to="/timeline?subsystem=electrical"
               className="bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 p-5 hover:border-slate-300 dark:hover:border-slate-600 transition-colors cursor-pointer group block"
            >
               <div className="flex items-center justify-between mb-5">
                  <div className="flex items-center gap-2">
                     <Zap size={16} className="text-slate-600 dark:text-slate-400" />
                     <h3 className="text-sm font-medium text-slate-900 dark:text-white uppercase tracking-wide">{t.electrical}</h3>
                  </div>
                  <ChevronRight size={16} className="text-slate-400 group-hover:text-slate-600 dark:group-hover:text-slate-300 transition-colors" />
               </div>

               <div className="space-y-4">
                  <div>
                     <div className="flex items-center justify-between mb-3">
                        <span className="text-xs font-medium text-slate-600 dark:text-slate-400 uppercase tracking-wide">{t.motorCurrent}</span>
                     </div>
                     <RadialGauge
                        value={28.5}
                        max={40}
                        unit="A"
                        criticalLimit={35}
                        thresholds={[
                           { value: 0, color: '#16a34a', label: 'Optimal' },
                           { value: 30, color: '#f59e0b', label: 'Attention' },
                           { value: 35, color: '#dc2626', label: 'Critique' }
                        ]}
                     />
                  </div>
                  <div>
                     <div className="flex items-center justify-between mb-3">
                        <span className="text-xs font-medium text-slate-600 dark:text-slate-400 uppercase tracking-wide">{t.damperOpening}</span>
                     </div>
                     <RadialGauge
                        value={85}
                        max={100}
                        unit="%"
                        criticalLimit={95}
                        thresholds={[
                           { value: 0, color: '#16a34a', label: 'Normal' },
                           { value: 90, color: '#f59e0b', label: 'Élevé' },
                           { value: 95, color: '#dc2626', label: 'Maximum' }
                        ]}
                     />
                  </div>
               </div>
            </Link>
         </div>

      </div>
   );
};

export default Overview;
