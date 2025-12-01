
import React, { useState, useMemo, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { 
  Activity, 
  Thermometer, 
  AlertCircle, 
  CheckCircle, 
  Clock, 
  ChevronRight, 
  ArrowUpRight,
  ClipboardList
} from 'lucide-react';

// --- Types ---
type StatusLevel = 'Critical' | 'Warning' | 'Optimal';

interface LogEntry {
  id: string;
  assetId: string;
  timestamp: string; // ISO string for sorting, relative for display
  temp: number;      // 307TI178B
  vibration: number; // 307VI746B
}

// --- Logic Helper ---
const determineStatus = (temp: number, vib: number): { status: StatusLevel; color: string; bg: string; text: string } => {
  if (temp > 90 || vib > 8) {
    return { status: 'Critical', color: 'bg-red-500', bg: 'bg-red-50', text: 'text-red-700' };
  }
  if (temp > 75 || vib > 5) {
    return { status: 'Warning', color: 'bg-amber-500', bg: 'bg-amber-50', text: 'text-amber-700' };
  }
  return { status: 'Optimal', color: 'bg-emerald-500', bg: 'bg-emerald-50', text: 'text-emerald-700' };
};

// --- Mock Data Generator ---
const generateMockData = (): LogEntry[] => [
  { id: '1', assetId: 'Ventilator C-07', timestamp: '10 mins ago', temp: 92.4, vibration: 8.5 },
  { id: '2', assetId: 'Ventilator C-07', timestamp: '2 hours ago', temp: 88.1, vibration: 6.2 },
  { id: '3', assetId: 'Ventilator C-07', timestamp: '5 hours ago', temp: 72.0, vibration: 3.1 },
  { id: '4', assetId: 'Ventilator C-07', timestamp: '1 day ago', temp: 71.5, vibration: 2.8 },
  { id: '5', assetId: 'Ventilator C-07', timestamp: '2 days ago', temp: 78.4, vibration: 5.5 },
  { id: '6', assetId: 'Ventilator C-07', timestamp: '3 days ago', temp: 68.2, vibration: 2.4 },
];

const DiagnosticDashboard = () => {
  const [searchParams] = useSearchParams();
  const data = useMemo(() => generateMockData(), []);
  const [selectedLog, setSelectedLog] = useState<LogEntry>(data[0]);

  const currentStatus = determineStatus(selectedLog.temp, selectedLog.vibration);

  // Scroll to specific subsystem section when URL parameter is present
  useEffect(() => {
    const subsystem = searchParams.get('subsystem');
    if (subsystem) {
      // Smooth scroll to the relevant metric card
      setTimeout(() => {
        // Map subsystem names to section IDs
        let sectionId = `${subsystem}-section`;
        // For electrical, scroll to temperature section (as proxy until electrical section is added)
        if (subsystem === 'electrical') {
          sectionId = 'temperature-section';
        }
        
        const element = document.getElementById(sectionId);
        if (element) {
          element.scrollIntoView({ behavior: 'smooth', block: 'center' });
          // Add a brief highlight effect based on subsystem color
          const colorClass = subsystem === 'vibration' ? 'ring-purple-400' : 
                            subsystem === 'temperature' ? 'ring-blue-400' : 'ring-amber-400';
          element.classList.add('ring-2', colorClass, 'ring-offset-2');
          setTimeout(() => {
            element.classList.remove('ring-2', colorClass, 'ring-offset-2');
          }, 2000);
        }
      }, 300);
    }
  }, [searchParams]);

  // Helper to generate dynamic recommendations
  const getRecommendation = (status: StatusLevel) => {
    switch (status) {
      case 'Critical': return 'Immediate shutdown required. Inspect bearing assembly and cooling intake.';
      case 'Warning': return 'Schedule maintenance window within 24h. Monitor vibration trend closely.';
      case 'Optimal': return 'System operating within normal parameters. No action required.';
    }
  };

  const getIssueLabel = (status: StatusLevel) => {
    switch (status) {
      case 'Critical': return 'Overheating & High Vibration';
      case 'Warning': return 'Elevated Thermal Load';
      case 'Optimal': return 'Routine Log';
    }
  };

  return (
    <div className="max-w-6xl mx-auto space-y-8 pb-12 animate-fade-in">
      
      {/* Page Header - Time moved to top right */}
      <div className="flex items-center justify-end">
        <div className="flex items-center gap-2 text-sm font-medium text-slate-500 dark:text-slate-400 bg-white dark:bg-white/5 px-3 py-1.5 rounded-full border border-slate-200 dark:border-slate-700 shadow-sm">
           <Clock size={14} /> Last synced: Just now
        </div>
      </div>

      {/* --- DETAIL VIEW (Top Card) --- */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm border border-slate-100 dark:border-slate-700/50 overflow-hidden transition-all duration-300">
        
        {/* Card Header */}
        <div className="px-6 py-5 border-b border-slate-50 dark:border-slate-700/50 flex flex-wrap justify-between items-start gap-4">
          <div>
            <div className="flex items-center gap-3">
              <h2 className="text-xl font-bold text-slate-900 dark:text-white">{selectedLog.assetId}</h2>
              <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold border flex items-center gap-1.5 ${currentStatus.bg} ${currentStatus.text} border-transparent`}>
                <span className={`w-1.5 h-1.5 rounded-full ${currentStatus.color}`}></span>
                {currentStatus.status.toUpperCase()}
              </span>
            </div>
            <p className="text-sm text-slate-400 mt-1 font-mono">{selectedLog.id} • {selectedLog.timestamp}</p>
          </div>
          
          <button className="text-sm font-medium text-blue-600 hover:text-blue-700 dark:text-blue-400 flex items-center gap-1 bg-blue-50 dark:bg-blue-900/20 px-3 py-1.5 rounded-lg transition-colors">
            Generate Report <ArrowUpRight size={14} />
          </button>
        </div>

        {/* Card Body */}
        <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-8 lg:gap-12">
          
          {/* Left: Root Cause */}
          <div className="space-y-4">
            <div>
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Primary Diagnosis</h3>
              <p className="text-lg font-medium text-slate-800 dark:text-slate-200 leading-relaxed">
                {currentStatus.status === 'Optimal' 
                  ? "All sensors reporting values within standard operating deviations."
                  : `Detected anomaly in ${selectedLog.temp > 90 ? 'Thermal Control' : 'Kinetic'} subsystem. Correlation indicates potential bearing fatigue.`
                }
              </p>
            </div>
            
            <div className={`p-4 rounded-lg border ${currentStatus.status === 'Optimal' ? 'bg-slate-50 border-slate-100 dark:bg-slate-800 dark:border-slate-700' : 'bg-red-50 border-red-100 dark:bg-red-900/10 dark:border-red-900/30'}`}>
               <div className="flex items-start gap-3">
                  <ClipboardList className={currentStatus.status === 'Optimal' ? 'text-slate-400' : 'text-red-500'} size={20} />
                  <div>
                    <h4 className={`text-sm font-bold mb-1 ${currentStatus.status === 'Optimal' ? 'text-slate-700 dark:text-slate-300' : 'text-red-800 dark:text-red-300'}`}>Recommended Action</h4>
                    <p className={`text-sm ${currentStatus.status === 'Optimal' ? 'text-slate-500 dark:text-slate-400' : 'text-red-700 dark:text-red-400'}`}>
                      {getRecommendation(currentStatus.status)}
                    </p>
                  </div>
               </div>
            </div>
          </div>

          {/* Right: Sensor Metrics */}
          <div>
            <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">Telemetry Snapshot</h3>
            <div className="grid grid-cols-2 gap-4">
              {/* Temp Sensor */}
              <div id="temperature-section" className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-700 transition-all duration-300">
                 <div className="flex items-center gap-2 mb-2 text-slate-500 dark:text-slate-400">
                    <Thermometer size={16} />
                    <span className="text-xs font-medium">Motor Temp</span>
                 </div>
                 <div className="flex items-baseline gap-1">
                    <span className={`text-2xl font-bold ${selectedLog.temp > 75 ? 'text-amber-600' : 'text-slate-700 dark:text-white'}`}>
                      {selectedLog.temp}
                    </span>
                    <span className="text-xs font-medium text-slate-400">°C</span>
                 </div>
                 <div className="mt-2 h-1.5 w-full bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                    <div 
                      className={`h-full rounded-full ${selectedLog.temp > 75 ? 'bg-amber-500' : 'bg-blue-500'}`} 
                      style={{ width: `${Math.min((selectedLog.temp / 100) * 100, 100)}%` }}
                    />
                 </div>
              </div>

              {/* Vibration Sensor */}
              <div id="vibration-section" className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-700 transition-all duration-300">
                 <div className="flex items-center gap-2 mb-2 text-slate-500 dark:text-slate-400">
                    <Activity size={16} />
                    <span className="text-xs font-medium">Vibration</span>
                 </div>
                 <div className="flex items-baseline gap-1">
                    <span className={`text-2xl font-bold ${selectedLog.vibration > 5 ? 'text-amber-600' : 'text-slate-700 dark:text-white'}`}>
                      {selectedLog.vibration}
                    </span>
                    <span className="text-xs font-medium text-slate-400">mm/s</span>
                 </div>
                 <div className="mt-2 h-1.5 w-full bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                    <div 
                      className={`h-full rounded-full ${selectedLog.vibration > 5 ? 'bg-amber-500' : 'bg-emerald-500'}`} 
                      style={{ width: `${Math.min((selectedLog.vibration / 10) * 100, 100)}%` }}
                    />
                 </div>
              </div>
            </div>
            <p className="text-xs text-slate-400 mt-3 text-right">Sensor IDs: 307TI178B, 307VI746B</p>
          </div>
        </div>
      </div>

      {/* --- MASTER VIEW (Table) --- */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm border border-slate-100 dark:border-slate-700/50 overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-50 dark:border-slate-700/50">
           <h3 className="font-bold text-slate-800 dark:text-white">Telemetry Log History</h3>
        </div>
        
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50/50 dark:bg-slate-800/30 text-slate-500 dark:text-slate-400 font-medium border-b border-slate-100 dark:border-slate-700/50">
              <tr>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4">Asset ID</th>
                <th className="px-6 py-4">Detected Issue</th>
                <th className="px-6 py-4">Severity</th>
                <th className="px-6 py-4">Time</th>
                <th className="px-6 py-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50 dark:divide-slate-700/30">
              {data.map((log) => {
                const status = determineStatus(log.temp, log.vibration);
                const isSelected = selectedLog.id === log.id;
                
                return (
                  <tr 
                    key={log.id}
                    onClick={() => setSelectedLog(log)}
                    className={`
                      cursor-pointer transition-colors duration-200 group
                      ${isSelected 
                        ? 'bg-blue-50/60 dark:bg-blue-900/20' 
                        : 'hover:bg-slate-50 dark:hover:bg-slate-800/50'
                      }
                    `}
                  >
                    <td className="px-6 py-4 align-middle">
                       {/* Status Indicator */}
                       <div className="flex items-center gap-2.5">
                          <span className={`w-2.5 h-2.5 rounded-full ${status.color}`}></span>
                          <span className={`font-medium ${status.status === 'Optimal' ? 'text-slate-600 dark:text-slate-400' : 'text-slate-900 dark:text-white'}`}>
                            {status.status}
                          </span>
                       </div>
                    </td>
                    <td className="px-6 py-4 align-middle font-medium text-slate-700 dark:text-slate-200">
                      {log.assetId}
                    </td>
                    <td className="px-6 py-4 align-middle text-slate-600 dark:text-slate-400">
                      {getIssueLabel(status.status)}
                    </td>
                    <td className="px-6 py-4 align-middle">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold ${status.bg} ${status.text}`}>
                        {status.status.toUpperCase()}
                      </span>
                    </td>
                    <td className="px-6 py-4 align-middle text-slate-400 tabular-nums">
                      {log.timestamp}
                    </td>
                    <td className="px-6 py-4 align-middle text-right">
                      <span className={`
                        inline-flex p-1.5 rounded-md transition-colors
                        ${isSelected ? 'text-blue-600 bg-blue-100 dark:bg-blue-800 dark:text-blue-300' : 'text-slate-300 group-hover:text-slate-500'}
                      `}>
                        <ChevronRight size={18} />
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

    </div>
  );
};

export default DiagnosticDashboard;
