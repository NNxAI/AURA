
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

         {/* --- SECTION 1: HERO STATUS --- */}
         <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700">
            <div className="p-6">
               {/* Header */}
               <div className="flex items-center gap-4 mb-6 pb-6 border-b border-slate-200 dark:border-slate-700">
                  <div className="w-14 h-14 bg-slate-100 dark:bg-slate-700 rounded-lg flex items-center justify-center flex-shrink-0">
                     <Fan size={28} className="text-slate-600 dark:text-slate-400" strokeWidth={1.5} />
                  </div>
                  <div>
                     <h1 className="text-2xl font-semibold text-slate-900 dark:text-white">
                        Ventilateur C07
                     </h1>
                  </div>
               </div>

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

         {/* --- SECTION 2: SUBSYSTEM CARDS --- */}
         <div className="grid grid-cols-1 md:grid-cols-3 gap-6">

            {/* Card 1: Vibrations */}
            <Link 
               to="/timeline?subsystem=vibration"
               className="bg-white dark:bg-ocp-cardDark rounded-xl border border-gray-100 dark:border-gray-700 p-6 hover:shadow-lg hover:border-purple-300 dark:hover:border-purple-600 transition-all duration-200 cursor-pointer group block"
            >
               <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 bg-purple-50 dark:bg-purple-900/20 rounded-lg flex items-center justify-center shrink-0">
                     <Activity size={20} className="text-purple-600 dark:text-purple-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                     <h3 className="text-sm font-black text-gray-900 dark:text-white uppercase tracking-wider">{t.vibrations}</h3>
                     <p className="text-xs text-gray-400 truncate">{t.criticalMechanical}</p>
                  </div>
                  <ChevronRight size={18} className="text-gray-300 group-hover:text-purple-600 dark:group-hover:text-purple-400 transition-colors" />
               </div>
               <div className="space-y-3">
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">{t.motor}</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">4.2 <span className="text-sm text-gray-400">mm/s</span></span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-purple-500 dark:bg-purple-400 h-1 rounded-full" style={{ width: '52%' }}></div>
                     </div>
                  </div>
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">{t.opposite}</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">3.8 <span className="text-sm text-gray-400">mm/s</span></span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-purple-500 dark:bg-purple-400 h-1 rounded-full" style={{ width: '48%' }}></div>
                     </div>
                  </div>
               </div>
            </Link>

            {/* Card 2: Températures */}
            <Link 
               to="/timeline?subsystem=temperature"
               className="bg-white dark:bg-ocp-cardDark rounded-xl border border-gray-100 dark:border-gray-700 p-6 hover:shadow-lg hover:border-blue-300 dark:hover:border-blue-600 transition-all duration-200 cursor-pointer group block"
            >
               <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 bg-blue-50 dark:bg-blue-900/20 rounded-lg flex items-center justify-center shrink-0">
                     <Thermometer size={20} className="text-blue-600 dark:text-blue-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                     <h3 className="text-sm font-black text-gray-900 dark:text-white uppercase tracking-wider">{t.temperatures}</h3>
                     <p className="text-xs text-gray-400 truncate">{t.thermalOverview}</p>
                  </div>
                  <ChevronRight size={18} className="text-gray-300 group-hover:text-blue-600 dark:group-hover:text-blue-400 transition-colors" />
               </div>

               <div className="space-y-4">
                  {/* Motor */}
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">{t.motor}</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">82°C</span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-blue-500 dark:bg-blue-400 h-1 rounded-full" style={{ width: '68%' }}></div>
                     </div>
                  </div>

                  {/* Opposite Side Temperature */}
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">{t.opposite}</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">68°C</span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-blue-500 dark:bg-blue-400 h-1 rounded-full" style={{ width: '55%' }}></div>
                     </div>
                  </div>
               </div>
            </Link>

            {/* Card 3: Électrique */}
            <Link 
               to="/timeline?subsystem=electrical"
               className="bg-white dark:bg-ocp-cardDark rounded-xl border border-gray-100 dark:border-gray-700 p-6 hover:shadow-lg hover:border-amber-300 dark:hover:border-amber-600 transition-all duration-200 cursor-pointer group block"
            >
               <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 bg-amber-50 dark:bg-amber-900/20 rounded-lg flex items-center justify-center shrink-0">
                     <Zap size={20} className="text-amber-600 dark:text-amber-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                     <h3 className="text-sm font-black text-gray-900 dark:text-white uppercase tracking-wider">{t.electrical}</h3>
                     <p className="text-xs text-gray-400 truncate">{t.powerMetrics}</p>
                  </div>
                  <ChevronRight size={18} className="text-gray-300 group-hover:text-amber-600 dark:group-hover:text-amber-400 transition-colors" />
               </div>

               <div className="space-y-4">
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">{t.motorCurrent}</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">28.5 <span className="text-sm text-gray-400">A</span></span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-amber-500 dark:bg-amber-400 h-1 rounded-full" style={{ width: '71%' }}></div>
                     </div>
                  </div>
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">{t.damperOpening}</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">85 <span className="text-sm text-gray-400">%</span></span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-amber-500 dark:bg-amber-400 h-1 rounded-full" style={{ width: '85%' }}></div>
                     </div>
                  </div>
               </div>
            </Link>
         </div>

         {/* --- SECTION 3: ALERTS NOTIFICATION --- */}
         {manualAlerts.length > 0 && (
            <Link 
               to="/alerts"
               className="block"
            >
               <div className="bg-gradient-to-r from-red-50 to-orange-50 dark:from-red-900/20 dark:to-orange-900/20 border-l-4 border-red-600 rounded-xl shadow-lg p-6 hover:shadow-xl transition-all duration-200 cursor-pointer group">
                  <div className="flex items-start gap-4">
                     <div className="w-12 h-12 bg-red-600 rounded-full flex items-center justify-center flex-shrink-0 group-hover:scale-110 transition-transform">
                        <AlertTriangle size={24} className="text-white" />
                     </div>
                     <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between mb-2">
                           <h3 className="text-lg font-bold text-red-900 dark:text-red-100 flex items-center gap-2">
                              {manualAlerts.length} {manualAlerts.length === 1 ? 'Alert Active' : 'Alerts Active'}
                           </h3>
                           <ChevronRight size={20} className="text-red-600 dark:text-red-400 group-hover:translate-x-1 transition-transform" />
                        </div>
                        <p className="text-sm text-red-700 dark:text-red-300 mb-3">
                           {manualAlerts.length === 1 
                              ? 'There is an active alert requiring attention.' 
                              : `There are ${manualAlerts.length} active alerts requiring attention.`}
                        </p>
                        <div className="flex items-center gap-2">
                           <span className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-red-600 text-white rounded-full text-xs font-bold">
                              <AlertTriangle size={12} />
                              View All Alerts
                           </span>
                           <span className="text-xs text-red-600 dark:text-red-400 font-medium">
                              Latest: {manualAlerts[0].timestamp.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}
                           </span>
                        </div>
                     </div>
                  </div>
               </div>
            </Link>
         )}

      </div>
   );
};

export default Overview;
