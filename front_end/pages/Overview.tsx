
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
   Cpu
} from 'lucide-react';
import { Doughnut, Line } from 'react-chartjs-2';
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
   ArcElement,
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
   ArcElement,
   Filler
);

const Overview = () => {
   // --- HERO GAUGE CONFIG ---
   const healthScore = 92;
   const gaugeData: ChartData<'doughnut'> = {
      labels: ['Health', 'Loss'],
      datasets: [{
         data: [healthScore, 100 - healthScore],
         backgroundColor: ['#008541', '#e5e7eb'], // OCP Green
         borderWidth: 0,
         circumference: 260,
         rotation: 230,
      }],
   };

   const gaugeOptions: ChartOptions<'doughnut'> = {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '85%',
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
   };

   // --- MECHANICAL SPARKLINE CONFIG ---
   // Simulating vibration côté moteur trend
   const sparkData = [4.2, 4.1, 4.3, 4.5, 4.2, 4.8, 5.1, 4.9, 4.2, 4.1];
   const sparklineData: ChartData<'line'> = {
      labels: sparkData.map((_, i) => i),
      datasets: [{
         data: sparkData,
         borderColor: '#FDB913', // OCP Gold
         borderWidth: 2,
         tension: 0.4,
         pointRadius: 0,
         fill: {
            target: 'origin',
            above: 'rgba(253, 185, 19, 0.1)',
         }
      }],
   };

   const sparklineOptions: ChartOptions<'line'> = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
      scales: { x: { display: false }, y: { display: false, min: 0, max: 8 } },
   };

   // --- HELPER COMPONENTS ---
   const ProgressBar = ({ label, value, max, unit, colorClass }: any) => (
      <div className="mb-3 last:mb-0">
         <div className="flex justify-between text-xs mb-1 font-medium text-gray-600 dark:text-gray-300">
            <span>{label}</span>
            <span>{value} {unit}</span>
         </div>
         <div className="w-full bg-gray-100 dark:bg-gray-700 rounded-full h-2">
            <div
               className={`h-2 rounded-full ${colorClass}`}
               style={{ width: `${(value / max) * 100}%` }}
            ></div>
         </div>
      </div>
   );

   return (
      <div className="space-y-6 animate-fade-in pb-8">

         {/* --- SECTION 1: HERO STATUS --- */}
         <div className="bg-white dark:bg-ocp-cardDark rounded-2xl shadow-xl border border-gray-100 dark:border-gray-700 p-6 lg:p-8 relative overflow-hidden">
            {/* Background Accent */}
            <div className="absolute top-0 right-0 w-1/3 h-full bg-gradient-to-l from-gray-50 to-transparent dark:from-white/5 pointer-events-none"></div>

            <div className="flex flex-col lg:flex-row gap-8 items-center relative z-10">

               {/* Asset Profile */}
               <div className="flex-1 flex items-center gap-6">
                  <div className="w-32 h-32 bg-gray-100 dark:bg-gray-700 rounded-xl flex items-center justify-center shadow-inner border border-gray-200 dark:border-gray-600 shrink-0">
                     {/* Placeholder for 3D Render */}
                     <Cpu size={48} className="text-gray-400" />
                  </div>
                  <div>
                     <div className="flex items-center gap-3 mb-2">
                        <h1 className="text-3xl font-black text-gray-900 dark:text-white tracking-tight">
                           Ventilator C-07
                        </h1>
                        <span className="bg-green-100 text-green-700 border border-green-200 px-3 py-1 rounded-full text-xs font-black flex items-center gap-1.5">
                           <CheckCircle size={12} /> ONLINE
                        </span>
                     </div>
                     <p className="text-gray-500 dark:text-gray-400 max-w-md">
                        Industrial High-Capacity Ventilation Unit. Critical asset for Zone 4 air quality control.
                     </p>
                     <div className="mt-4 flex gap-4 text-sm">
                        <div>
                           <p className="text-xs text-gray-400 uppercase font-bold">Model</p>
                           <p className="font-mono font-bold text-gray-700 dark:text-gray-200">OCP-V2000-X</p>
                        </div>
                        <div>
                           <p className="text-xs text-gray-400 uppercase font-bold">Install Date</p>
                           <p className="font-mono font-bold text-gray-700 dark:text-gray-200">12/2018</p>
                        </div>
                     </div>
                  </div>
               </div>

               {/* The "Big Number" Gauge */}
               <div className="relative w-48 h-48 shrink-0">
                  <Doughnut data={gaugeData} options={gaugeOptions} />
                  <div className="absolute inset-0 flex flex-col items-center justify-center pt-4">
                     <span className="text-4xl font-black text-gray-900 dark:text-white">{healthScore}%</span>
                     <span className="text-xs font-bold text-gray-400 uppercase tracking-wider mt-1">Health Score</span>
                  </div>
               </div>

            </div>
         </div>

         {/* --- SECTION 2: SUBSYSTEM CARDS --- */}
         <div className="grid grid-cols-1 md:grid-cols-3 gap-6">

            {/* Card A: Vibrations */}
            <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-md border border-gray-100 dark:border-gray-700 p-5 flex flex-col">
               <div className="flex items-center gap-3 mb-4">
                  <div className="p-2 bg-amber-50 dark:bg-amber-900/20 rounded-lg text-amber-500">
                     <Activity size={20} />
                  </div>
                  <h3 className="font-bold text-gray-900 dark:text-white">Vibrations</h3>
               </div>

               <div className="grid grid-cols-2 gap-4 mb-4">
                  <div>
                     <p className="text-xs text-gray-500 uppercase">Côté Moteur</p>
                     <p className="text-xl font-bold text-gray-900 dark:text-white">4.2 <span className="text-xs font-normal text-gray-400">mm/s</span></p>
                  </div>
                  <div>
                     <p className="text-xs text-gray-500 uppercase">Côté Opposé</p>
                     <p className="text-xl font-bold text-gray-900 dark:text-white">0.5 <span className="text-xs font-normal text-gray-400">mm/s</span></p>
                  </div>
               </div>

               {/* Sparkline Area */}
               <div className="flex-1 min-h-[60px] relative">
                  <Line data={sparklineData} options={sparklineOptions} />
               </div>
               <div className="mt-2 text-xs text-amber-600 dark:text-amber-400 font-medium flex items-center gap-1">
                  <AlertTriangle size={10} /> Tendance de vibration en stabilisation
               </div>
            </div>

            {/* Card B: Températures */}
            <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-md border border-gray-100 dark:border-gray-700 p-5">
               <div className="flex items-center gap-3 mb-6">
                  <div className="p-2 bg-blue-50 dark:bg-blue-900/20 rounded-lg text-blue-500">
                     <Thermometer size={20} />
                  </div>
                  <h3 className="font-bold text-gray-900 dark:text-white">Températures</h3>
               </div>

               <div className="space-y-4">
                  <ProgressBar label="Température côté moteur" value={88} max={120} unit="°C" colorClass="bg-red-500" />
                  <ProgressBar label="Température côté opposé" value={40} max={120} unit="°C" colorClass="bg-orange-400" />
                  <ProgressBar label="Ouverture volets" value={100} max={100} unit="%" colorClass="bg-cyan-400" />
               </div>
            </div>

            {/* Card C: Électrique */}
            <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-md border border-gray-100 dark:border-gray-700 p-5 relative overflow-hidden">
               <div className="flex items-center gap-3 mb-6 relative z-10">
                  <div className="p-2 bg-red-50 dark:bg-red-900/20 rounded-lg text-red-500">
                     <Zap size={20} />
                  </div>
                  <h3 className="font-bold text-gray-900 dark:text-white">Électrique</h3>
               </div>

               <div className="flex items-center justify-between relative z-10">
                  <div className="space-y-4">
                     <div>
                        <p className="text-xs text-gray-500 uppercase">Ampérage Moteur</p>
                        <p className="text-2xl font-black text-gray-900 dark:text-white">25.4 <span className="text-sm font-normal text-gray-400">A</span></p>
                     </div>
                     <div>
                        <p className="text-xs text-gray-500 uppercase">Temp. Moteur</p>
                        <p className="text-2xl font-black text-gray-900 dark:text-white">88.2 <span className="text-sm font-normal text-gray-400">°C</span></p>
                     </div>
                  </div>

                  {/* Dynamic Thermometer Visual */}
                  <div className="h-24 w-12 bg-gray-100 dark:bg-gray-700 rounded-full relative flex justify-center overflow-hidden border border-gray-200 dark:border-gray-600">
                     <div
                        className="absolute bottom-0 w-full bg-gradient-to-t from-blue-500 via-orange-400 to-red-500 transition-all duration-1000"
                        style={{ height: '88%' }}
                     ></div>
                     {/* Glass reflection effect */}
                     <div className="absolute top-2 left-2 w-2 h-6 bg-white/40 rounded-full"></div>
                     <Thermometer className="absolute bottom-2 text-white mix-blend-overlay" size={20} />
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
                     <p className="text-sm font-bold text-gray-900 dark:text-white group-hover:text-ocp-green transition-colors">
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
                     <p className="text-sm font-bold text-gray-900 dark:text-white group-hover:text-ocp-green transition-colors">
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
