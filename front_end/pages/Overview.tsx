
import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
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

const Overview = () => {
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
         <div className="bg-white dark:bg-ocp-cardDark rounded-2xl shadow-xl border border-gray-100 dark:border-gray-700 p-6 lg:p-8">
            <div className="flex flex-col lg:flex-row gap-8 items-center">

               {/* Left: Asset Profile */}
               <div className="flex-1 flex items-center gap-6">
                  <div className="w-20 h-20 bg-slate-100 dark:bg-slate-700 rounded-xl flex items-center justify-center shadow-sm border border-slate-200 dark:border-slate-600 shrink-0">
                     <Fan size={36} className="text-slate-400" strokeWidth={1.5} />
                  </div>
                  <div>
                     <div className="flex items-center gap-3">
                        <h1 className="text-3xl font-black text-gray-900 dark:text-white tracking-tight">
                           Ventilator C-07
                        </h1>
                        <span className="bg-green-100 text-green-700 border border-green-200 px-2.5 py-1 rounded-full text-xs font-bold flex items-center gap-1.5">
                           <CheckCircle size={12} /> ONLINE
                        </span>
                     </div>
                  </div>
               </div>

               {/* Right: Quick Stats Grid (replacing health gauge) */}
               <div className="grid grid-cols-3 gap-6 shrink-0">
                  <div className="text-center">
                     <p className="text-xs text-gray-400 uppercase font-bold mb-1">Uptime</p>
                     <p className="text-2xl font-black text-gray-900 dark:text-white">24h</p>
                     <p className="text-xs text-gray-500 mt-0.5">12m</p>
                  </div>
                  <div className="text-center border-x border-gray-200 dark:border-gray-700 px-4">
                     <p className="text-xs text-gray-400 uppercase font-bold mb-1">Efficiency</p>
                     <p className="text-2xl font-black text-green-600 dark:text-green-400">98%</p>
                     <p className="text-xs text-green-600 dark:text-green-400 mt-0.5">+2%</p>
                  </div>
                  <div className="text-center">
                     <p className="text-xs text-gray-400 uppercase font-bold mb-1">Maintenance</p>
                     <p className="text-2xl font-black text-gray-900 dark:text-white">12</p>
                     <p className="text-xs text-gray-500 mt-0.5">Dec</p>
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
                     <h3 className="text-sm font-black text-gray-900 dark:text-white uppercase tracking-wider">Vibrations</h3>
                     <p className="text-xs text-gray-400 truncate">Critical Mechanical Monitoring</p>
                  </div>
                  <ChevronRight size={18} className="text-gray-300 group-hover:text-purple-600 dark:group-hover:text-purple-400 transition-colors" />
               </div>
               {/* Sparkline to show trend */}
               <div className="h-16 mb-3 pointer-events-none">
                  <Line data={sparklineData} options={sparklineOptions} />
               </div>
               <div className="space-y-3">
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">Côté Moteur</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">4.2 <span className="text-sm text-gray-400">mm/s</span></span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-purple-500 dark:bg-purple-400 h-1 rounded-full" style={{ width: '52%' }}></div>
                     </div>
                  </div>
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">Côté Opposé</span>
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
                     <h3 className="text-sm font-black text-gray-900 dark:text-white uppercase tracking-wider">Températures</h3>
                     <p className="text-xs text-gray-400 truncate">Thermal Overview</p>
                  </div>
                  <ChevronRight size={18} className="text-gray-300 group-hover:text-blue-600 dark:group-hover:text-blue-400 transition-colors" />
               </div>

               <div className="space-y-4">
                  {/* Motor */}
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">Moteur</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">82°C</span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-blue-500 dark:bg-blue-400 h-1 rounded-full" style={{ width: '68%' }}></div>
                     </div>
                  </div>

                  {/* Opposite Side Temperature */}
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">Côté Opposé</span>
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
                     <h3 className="text-sm font-black text-gray-900 dark:text-white uppercase tracking-wider">Électrique</h3>
                     <p className="text-xs text-gray-400 truncate">Power & Load Metrics</p>
                  </div>
                  <ChevronRight size={18} className="text-gray-300 group-hover:text-amber-600 dark:group-hover:text-amber-400 transition-colors" />
               </div>

               <div className="space-y-4">
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">Ampérage Moteur</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">28.5 <span className="text-sm text-gray-400">A</span></span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-amber-500 dark:bg-amber-400 h-1 rounded-full" style={{ width: '71%' }}></div>
                     </div>
                  </div>
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">Ouverture Volets</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">85 <span className="text-sm text-gray-400">%</span></span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-amber-500 dark:bg-amber-400 h-1 rounded-full" style={{ width: '85%' }}></div>
                     </div>
                  </div>
               </div>
            </Link>
         </div>

         {/* --- SECTION 3: MANUAL ALERTS SUBMISSION --- */}
         <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-lg border border-gray-100 dark:border-gray-700 overflow-hidden">
            <div className="p-4 border-b border-gray-100 dark:border-gray-700 flex items-center justify-between bg-red-50 dark:bg-red-900/20">
               <h3 className="font-bold text-red-700 dark:text-red-300 flex items-center gap-2">
                  <Clock size={18} /> Alertes Manuelles
               </h3>
               <div className="flex items-center gap-2">
                  {manualAlerts.length > 3 && (
                     <button
                        onClick={() => setShowAllAlerts(!showAllAlerts)}
                        className="text-xs font-bold text-ocp-green hover:text-green-700 dark:hover:text-green-500 transition-colors"
                     >
                        {showAllAlerts ? 'Masquer' : 'Voir Tout'}
                     </button>
                  )}
                  <button
                     onClick={() => setShowAddForm(!showAddForm)}
                     className="p-1.5 rounded-lg bg-red-600 hover:bg-red-700 text-white transition-colors"
                     title="Ajouter une alerte manuelle"
                  >
                     {showAddForm ? <X size={16} /> : <Plus size={16} />}
                  </button>
               </div>
            </div>

            {/* Add Alert Form */}
            {showAddForm && (
               <div className="p-4 bg-red-50 dark:bg-red-900/10 border-b border-gray-100 dark:border-gray-700">
                  <div className="space-y-3">
                     <div>
                        <label className="block text-xs font-semibold text-gray-700 dark:text-gray-300 mb-1">
                           Failure Type <span className="text-red-500">*</span>
                        </label>
                        <input
                           type="text"
                           value={newFailureType}
                           onChange={(e) => setNewFailureType(e.target.value)}
                           placeholder="ex: MECANIQUE, ELECTRIQUE, HYDRAULIQUE..."
                           className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-400 focus:ring-2 focus:ring-red-500 focus:border-transparent"
                        />
                     </div>
                     <div>
                        <label className="block text-xs font-semibold text-gray-700 dark:text-gray-300 mb-1">
                           Description
                        </label>
                        <textarea
                           value={newFailureDesc}
                           onChange={(e) => setNewFailureDesc(e.target.value)}
                           placeholder="Describe the failure in detail..."
                           rows={2}
                           className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-400 focus:ring-2 focus:ring-red-500 focus:border-transparent resize-none"
                        />
                     </div>
                     <div className="grid grid-cols-2 gap-3">
                        <div>
                           <label className="block text-xs font-semibold text-gray-700 dark:text-gray-300 mb-1">
                              Start Time
                           </label>
                           <input
                              type="datetime-local"
                              value={newStartTime}
                              onChange={(e) => setNewStartTime(e.target.value)}
                              className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-red-500 focus:border-transparent"
                           />
                        </div>
                        <div>
                           <label className="block text-xs font-semibold text-gray-700 dark:text-gray-300 mb-1">
                              End Time
                           </label>
                           <input
                              type="datetime-local"
                              value={newEndTime}
                              onChange={(e) => setNewEndTime(e.target.value)}
                              className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-red-500 focus:border-transparent"
                           />
                        </div>
                     </div>
                     <div className="flex gap-2">
                        <button
                           onClick={handleAddAlert}
                           disabled={!newFailureType.trim() || !newStartTime || isSubmitting}
                           className="flex-1 px-4 py-2 bg-red-600 hover:bg-red-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white text-sm font-semibold rounded-lg transition-colors"
                        >
                           {isSubmitting ? 'Création...' : 'Ajouter'}
                        </button>
                        <button
                           onClick={() => {
                              setShowAddForm(false);
                              setNewFailureType('');
                              setNewStartTime('');
                              setNewEndTime('');
                              setNewFailureDesc('');
                           }}
                           className="px-4 py-2 bg-gray-200 hover:bg-gray-300 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 text-sm font-semibold rounded-lg transition-colors"
                        >
                           Annuler
                        </button>
                     </div>
                  </div>
               </div>
            )}

            {/* Manual Alerts List */}
            <div className="space-y-3 p-4">
               {manualAlerts.length === 0 ? (
                  <div className="p-8 text-center text-gray-500 dark:text-gray-400">
                     <p className="text-sm font-semibold">Aucune alerte manuelle ajoutée</p>
                     <p className="text-xs mt-1">Cliquez sur + pour ajouter une alerte</p>
                  </div>
               ) : (
                  (showAllAlerts ? manualAlerts : manualAlerts.slice(0, 3)).map((alert) => (
                     <div
                        key={alert.id}
                        className="bg-white dark:bg-slate-800/50 border border-gray-100 dark:border-gray-700 rounded-xl p-4 hover:shadow-md hover:border-green-300 dark:hover:border-green-600 transition-all duration-200 flex items-start gap-3"
                     >
                        <div className="w-2 h-2 rounded-full bg-green-500 flex-shrink-0 mt-2"></div>
                        <div className="flex-1 min-w-0">
                           <div className="flex items-start justify-between gap-2 mb-2">
                              <p className="text-sm font-black text-gray-900 dark:text-white uppercase tracking-wide">
                                 {alert.type}
                              </p>
                              <span className="text-xs font-mono text-gray-400 bg-gray-100 dark:bg-gray-700 px-2 py-1 rounded flex-shrink-0">
                                 {alert.timestamp.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}
                              </span>
                           </div>
                           {alert.description && (
                              <p className="text-xs text-gray-600 dark:text-gray-400 line-clamp-2 mb-2">
                                 {alert.description}
                              </p>
                           )}
                           <div className="flex items-center gap-2">
                              <span className="text-xs text-green-600 dark:text-green-400 font-bold bg-green-50 dark:bg-green-900/20 px-2 py-0.5 rounded">
                                 MANUEL
                              </span>
                              {alert.start_time && (
                                 <span className="text-xs text-gray-500 dark:text-gray-400">
                                    {new Date(alert.start_time).toLocaleDateString('fr-FR')}
                                 </span>
                              )}
                           </div>
                        </div>
                        <button
                           onClick={() => setManualAlerts(manualAlerts.filter(a => a.id !== alert.id))}
                           className="p-1.5 hover:bg-red-100 dark:hover:bg-red-900/20 rounded-lg text-red-500 hover:text-red-700 dark:hover:text-red-400 transition-colors flex-shrink-0"
                           title="Supprimer"
                        >
                           <X size={16} />
                        </button>
                     </div>
                  ))
               )}
            </div>
         </div>

      </div>
   );
};

export default Overview;
