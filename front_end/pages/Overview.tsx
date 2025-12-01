
import React from 'react';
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
   Fan
} from 'lucide-react';
import { Line } from 'react-chartjs-2';
import { ALERTS_DATA, CHART_COLORS } from '../constants';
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

const Overview = () => {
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
                     <div className="flex items-center gap-3 mb-2">
                        <h1 className="text-3xl font-black text-gray-900 dark:text-white tracking-tight">
                           Ventilator C-07
                        </h1>
                        <span className="bg-green-100 text-green-700 border border-green-200 px-2.5 py-1 rounded-full text-xs font-bold flex items-center gap-1.5">
                           <CheckCircle size={12} /> ONLINE
                        </span>
                     </div>
                     <div className="mt-3 flex gap-6 text-sm">
                        <div>
                           <p className="text-xs text-gray-400 uppercase font-bold mb-0.5">Model</p>
                           <p className="font-mono font-bold text-gray-700 dark:text-gray-200">OCP-V2000-X</p>
                        </div>
                        <div>
                           <p className="text-xs text-gray-400 uppercase font-bold mb-0.5">Install Date</p>
                           <p className="font-mono font-bold text-gray-700 dark:text-gray-200">12/2018</p>
                        </div>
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
            <div className="bg-white dark:bg-ocp-cardDark rounded-xl border border-gray-100 dark:border-gray-700 p-6 hover:shadow-lg transition-shadow duration-200">
               <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 bg-purple-50 dark:bg-purple-900/20 rounded-lg flex items-center justify-center shrink-0">
                     <Activity size={20} className="text-purple-600 dark:text-purple-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                     <h3 className="text-sm font-black text-gray-900 dark:text-white uppercase tracking-wider">Vibrations</h3>
                     <p className="text-xs text-gray-400 truncate">Critical Mechanical Monitoring</p>
                  </div>
               </div>
               {/* Sparkline to show trend */}
               <div className="h-16 mb-2">
                  <Line data={sparklineData} options={sparklineOptions} />
               </div>
               <div className="flex items-baseline gap-2 mb-1">
                  <span className="text-3xl font-black text-gray-900 dark:text-white">5.2</span>
                  <span className="text-lg font-bold text-gray-400">mm/s</span>
               </div>
               <p className="text-xs text-gray-400 mt-1 uppercase font-bold">RMS Vibration Level</p>
            </div>

            {/* Card 2: Températures */}
            <div className="bg-white dark:bg-ocp-cardDark rounded-xl border border-gray-100 dark:border-gray-700 p-6 hover:shadow-lg transition-shadow duration-200">
               <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 bg-blue-50 dark:bg-blue-900/20 rounded-lg flex items-center justify-center shrink-0">
                     <Thermometer size={20} className="text-blue-600 dark:text-blue-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                     <h3 className="text-sm font-black text-gray-900 dark:text-white uppercase tracking-wider">Températures</h3>
                     <p className="text-xs text-gray-400 truncate">Thermal Overview</p>
                  </div>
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

                  {/* Bearing */}
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">Palier</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">68°C</span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-blue-500 dark:bg-blue-400 h-1 rounded-full" style={{ width: '55%' }}></div>
                     </div>
                  </div>

                  {/* Ambient */}
                  <div>
                     <div className="flex justify-between items-baseline mb-1.5">
                        <span className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wide">Ambiance</span>
                        <span className="text-2xl font-black text-gray-900 dark:text-white">24°C</span>
                     </div>
                     <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                        <div className="bg-blue-500 dark:bg-blue-400 h-1 rounded-full" style={{ width: '20%' }}></div>
                     </div>
                  </div>
               </div>
            </div>

            {/* Card 3: Électrique */}
            <div className="bg-white dark:bg-ocp-cardDark rounded-xl border border-gray-100 dark:border-gray-700 p-6 hover:shadow-lg transition-shadow duration-200">
               <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 bg-amber-50 dark:bg-amber-900/20 rounded-lg flex items-center justify-center shrink-0">
                     <Zap size={20} className="text-amber-600 dark:text-amber-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                     <h3 className="text-sm font-black text-gray-900 dark:text-white uppercase tracking-wider">Électrique</h3>
                     <p className="text-xs text-gray-400 truncate">Power & Load Metrics</p>
                  </div>
               </div>

               <div className="space-y-4">
                  <div>
                     <p className="text-xs text-gray-400 uppercase font-bold mb-1">Courant</p>
                     <p className="text-3xl font-black text-gray-900 dark:text-white">28.5 <span className="text-lg text-amber-600 dark:text-amber-400 font-bold">A</span></p>
                  </div>
                  <div>
                     <p className="text-xs text-gray-400 uppercase font-bold mb-1">Tension</p>
                     <p className="text-3xl font-black text-gray-900 dark:text-white">401 <span className="text-lg text-amber-600 dark:text-amber-400 font-bold">V</span></p>
                  </div>
                  <div>
                     <p className="text-xs text-gray-400 uppercase font-bold mb-1">Puissance</p>
                     <p className="text-3xl font-black text-gray-900 dark:text-white">11.4 <span className="text-lg text-amber-600 dark:text-amber-400 font-bold">kW</span></p>
                  </div>
               </div>
            </div>
         </div>

         {/* --- SECTION 3: RECENT EVENTS LOG --- */}
         <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-lg border border-gray-100 dark:border-gray-700 overflow-hidden">
            <div className="p-4 border-b border-gray-100 dark:border-gray-700 flex items-center justify-between bg-gray-50 dark:bg-white/5">
               <h3 className="font-bold text-gray-700 dark:text-white flex items-center gap-2">
                  <Clock size={18} /> Journal d'Activité Récente
               </h3>
               <Link to="/alerts" className="text-xs font-bold text-ocp-green hover:text-green-700">
                  Voir Toutes les Alertes
               </Link>
            </div>

            <div className="divide-y divide-gray-100 dark:divide-gray-700">
               {/* Log Item 1 */}
               <Link to="/timeline" className="flex items-center gap-4 p-4 hover:bg-gray-50 dark:hover:bg-white/5 transition-colors group">
                  <div className="w-2 h-2 rounded-full bg-red-500 shrink-0"></div>
                  <span className="text-xs font-mono text-gray-400 shrink-0">10:42 AM</span>
                  <div className="flex-1">
                     <p className="text-sm font-bold text-gray-800 dark:text-gray-100 group-hover:text-ocp-green transition-colors">
                        Anomalie de Vibration Détectée (Prédiction IA)
                     </p>
                     <p className="text-xs text-gray-500">Confiance: 98% • Système de Vibrations</p>
                  </div>
                  <ChevronRight size={16} className="text-gray-300 group-hover:text-ocp-green" />
               </Link>

               {/* Log Item 2 */}
               <Link to="/timeline" className="flex items-center gap-4 p-4 hover:bg-gray-50 dark:hover:bg-white/5 transition-colors group">
                  <div className="w-2 h-2 rounded-full bg-amber-500 shrink-0"></div>
                  <span className="text-xs font-mono text-gray-400 shrink-0">08:15 AM</span>
                  <div className="flex-1">
                     <p className="text-sm font-bold text-gray-800 dark:text-gray-100 group-hover:text-ocp-green transition-colors">
                        Variabilité de Température {'>'} 5%
                     </p>
                     <p className="text-xs text-gray-500">Système de Températures</p>
                  </div>
                  <ChevronRight size={16} className="text-gray-300 group-hover:text-ocp-green" />
               </Link>

               {/* Log Item 3 */}
               <div className="flex items-center gap-4 p-4 hover:bg-gray-50 dark:hover:bg-white/5 transition-colors opacity-60">
                  <div className="w-2 h-2 rounded-full bg-green-500 shrink-0"></div>
                  <span className="text-xs font-mono text-gray-400 shrink-0">Hier</span>
                  <div className="flex-1">
                     <p className="text-sm font-bold text-gray-900 dark:text-white">
                        Cycle de Diagnostic de Routine Terminé
                     </p>
                     <p className="text-xs text-gray-500">Système Sain</p>
                  </div>
               </div>
            </div>
         </div>

      </div>
   );
};

export default Overview;
