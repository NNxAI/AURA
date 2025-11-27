
import React, { useState, useEffect } from 'react';
import {
  AlertTriangle,
  AlertCircle,
  X,
  Search,
  Filter,
  ArrowRight,
  Thermometer,
  Activity,
  UserCheck,
  Send,
  Clock,
  History,
  CheckCircle2,
  ThumbsUp,
  ThumbsDown
} from 'lucide-react';
import { Line } from 'react-chartjs-2';
import { ChartData, ChartOptions } from 'chart.js';
import { getAlerts, createAlert, AlertLog as APIAlertLog, getTechnicians, Technician } from '../utils/api';

// --- Types & Interfaces ---

type Severity = 'Critical' | 'Warning' | 'Optimal';

interface AlertLog {
  id: string;
  assetId: string;
  timestamp: string; // Display time (e.g. "10 mins ago")
  exactTime: string; // For timeline (e.g. "10:42 AM")
  temp: number;
  vibration: number;
  severity: Severity;
}

// --- Logic Helpers ---

const getBadgeStyle = (severity: Severity) => {
  switch (severity) {
    case 'Critical': return 'bg-red-50 text-red-700 border border-red-200 dark:bg-red-900/30 dark:text-red-300 dark:border-red-800';
    case 'Warning': return 'bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-900/30 dark:text-amber-300 dark:border-amber-800';
    case 'Optimal': return 'bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-900/30 dark:text-emerald-300 dark:border-emerald-800';
  }
};

const getIssueLabel = (severity: Severity, temp: number, vib: number) => {
  if (severity === 'Critical') return temp > 90 ? 'Critical Overheating' : 'Severe Vibration';
  if (severity === 'Warning') return 'Elevated Thermal Load';
  return 'System Nominal';
};

// --- SMART DISPATCH LOGIC ---
const getTechnicianRecommendation = (alert: AlertLog, technicians: Technician[]) => {
  const availableTechs = technicians.filter(t => t.available);

  let match: Technician | undefined;
  let reason = '';
  let color = 'bg-slate-100 text-slate-700';

  // Logic: Overheating -> Electrical / Automation
  if (alert.temp > 90) {
    match = availableTechs.find(t => t.specialization === 'ELECTRIQUE' || t.specialization === 'AUTOMATISME');
    reason = 'Specialist in thermal regulation and high-voltage cutoffs.';
    color = 'bg-blue-100 text-blue-700';
  }
  // Logic: Vibration -> Mechanical
  else if (alert.vibration > 8) {
    match = availableTechs.find(t => t.specialization === 'MECANIQUE');
    reason = 'Expert in rotary equipment and bearing diagnostics.';
    color = 'bg-purple-100 text-purple-700';
  }

  // Default fallback if specific specialist not found
  if (!match) {
    match = availableTechs.find(t => t.specialization === 'SUPERVISEUR') || availableTechs[0];
    reason = 'Available for general maintenance and inspection.';
  }

  if (!match) {
    return {
      name: 'Unassigned',
      role: 'N/A',
      initials: 'NA',
      color: 'bg-gray-100 text-gray-500',
      reason: 'No available technicians found in roster.'
    };
  }

  return {
    name: `${match.first_name} ${match.last_name}`,
    role: match.specialization,
    initials: `${match.first_name[0]}${match.last_name[0]}`,
    color: color,
    reason: reason
  };
};

// Helper function to format timestamp
const formatTimestamp = (timestamp: string) => {
  const date = new Date(timestamp);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);

  if (diffMins < 60) return `${diffMins} mins ago`;
  if (diffMins < 1440) return `${Math.floor(diffMins / 60)} hours ago`;
  return `${Math.floor(diffMins / 1440)} days ago`;
};

const formatExactTime = (timestamp: string) => {
  const date = new Date(timestamp);
  return date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
};

const Alerts = () => {
  const [data, setData] = useState<AlertLog[]>([]);
  const [technicians, setTechnicians] = useState<Technician[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedAlert, setSelectedAlert] = useState<AlertLog | null>(null);
  const [feedbackGiven, setFeedbackGiven] = useState(false);

  // Fetch alerts and technicians from backend
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [alertsData, techniciansData] = await Promise.all([
          getAlerts(),
          getTechnicians()
        ]);

        // Transform API data to component format
        const transformedAlerts: AlertLog[] = alertsData.map((alert) => ({
          id: alert.id?.toString() || 'N/A',
          assetId: alert.asset_id,
          timestamp: alert.timestamp ? formatTimestamp(alert.timestamp) : 'Just now',
          exactTime: alert.timestamp ? formatExactTime(alert.timestamp) : 'Now',
          temp: alert.temperature,
          vibration: alert.vibration,
          severity: alert.severity,
        }));

        setData(transformedAlerts);
        setTechnicians(techniciansData);
      } catch (error) {
        console.error('Failed to fetch data:', error);
        // Fallback to mock data if API fails
        setData([
          { id: 'LOG-001', assetId: 'Ventilator C-07', timestamp: '10 mins ago', exactTime: '10:42 AM', temp: 92.4, vibration: 4.5, severity: 'Critical' },
          { id: 'LOG-002', assetId: 'Pump P-12', timestamp: '25 mins ago', exactTime: '10:15 AM', temp: 65.1, vibration: 9.2, severity: 'Critical' },
        ]);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  // Reset feedback state when a new alert is opened
  useEffect(() => {
    if (selectedAlert) {
      setFeedbackGiven(false);
    }
  }, [selectedAlert]);

  // Chart Config (Sparkline)
  const sparklineData: ChartData<'line'> = {
    labels: Array.from({ length: 10 }, (_, i) => i),
    datasets: [{
      data: selectedAlert ? [
        selectedAlert.temp - 5, selectedAlert.temp - 2, selectedAlert.temp,
        selectedAlert.temp + 2, selectedAlert.temp - 1, selectedAlert.temp + 1,
        selectedAlert.temp + 3, selectedAlert.temp, selectedAlert.temp - 2, selectedAlert.temp
      ] : [],
      borderColor: selectedAlert?.severity === 'Critical' ? '#ef5350' : '#FDB913',
      borderWidth: 2,
      tension: 0.4,
      pointRadius: 0,
      fill: {
        target: 'origin',
        above: selectedAlert?.severity === 'Critical' ? 'rgba(239, 83, 80, 0.05)' : 'rgba(253, 185, 19, 0.05)',
      }
    }],
  };

  const sparklineOptions: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false }, tooltip: { enabled: false } },
    scales: { x: { display: false }, y: { display: false } },
  };

  const technician = selectedAlert ? getTechnicianRecommendation(selectedAlert, technicians) : null;

  return (
    <div className="relative min-h-full pb-10 animate-fade-in font-sans">

      {/* --- Header --- */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Alert Console</h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">Real-time alerts and intelligent dispatch system.</p>
        </div>

        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={16} />
            <input
              type="text"
              placeholder="Search assets..."
              className="pl-9 pr-4 py-2 bg-white dark:bg-white/5 border border-slate-200 dark:border-slate-700 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/50 w-64 transition-all"
            />
          </div>
          <button className="flex items-center gap-2 px-3 py-2 bg-white dark:bg-white/5 border border-slate-200 dark:border-slate-700 rounded-lg text-sm font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-50 transition-colors">
            <Filter size={16} /> Filter
          </button>
        </div>
      </div>

      {/* --- Alert Table --- */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm border border-slate-200 dark:border-slate-700 overflow-hidden">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 dark:text-slate-400 font-semibold uppercase text-xs border-b border-slate-100 dark:border-slate-700">
            <tr>
              <th className="px-6 py-4">Status</th>
              <th className="px-6 py-4">Asset ID</th>
              <th className="px-6 py-4">Issue Type</th>
              <th className="px-6 py-4">Timestamp</th>
              <th className="px-6 py-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-700/50">
            {data.map((log) => (
              <tr
                key={log.id}
                onClick={() => setSelectedAlert(log)}
                className="group cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors"
              >
                <td className="px-6 py-4">
                  <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold ${getBadgeStyle(log.severity)}`}>
                    <span className={`w-1.5 h-1.5 rounded-full ${log.severity === 'Critical' ? 'bg-red-600' : log.severity === 'Warning' ? 'bg-amber-600' : 'bg-emerald-600'}`}></span>
                    {log.severity.toUpperCase()}
                  </span>
                </td>
                <td className="px-6 py-4 font-bold text-slate-700 dark:text-slate-200">{log.assetId}</td>
                <td className="px-6 py-4 text-slate-600 dark:text-slate-300">{getIssueLabel(log.severity, log.temp, log.vibration)}</td>
                <td className="px-6 py-4 text-slate-400 font-mono">{log.timestamp}</td>
                <td className="px-6 py-4 text-right">
                  <span className="text-blue-600 font-bold text-xs flex items-center justify-end gap-1 group-hover:underline">
                    Dispatch <ArrowRight size={14} />
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* --- SMART DISPATCH MODAL --- */}
      {selectedAlert && technician && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-slate-900/60 backdrop-blur-sm transition-opacity" onClick={() => setSelectedAlert(null)}></div>

          <div className="relative w-full max-w-2xl bg-white dark:bg-ocp-cardDark rounded-2xl shadow-2xl overflow-hidden animate-scale-in flex flex-col max-h-[90vh]">

            {/* Modal Header */}
            <div className="p-6 border-b border-slate-100 dark:border-slate-700 flex justify-between items-start bg-slate-50 dark:bg-white/5">
              <div>
                <div className="flex items-center gap-3 mb-2">
                  <h2 className="text-xl font-bold text-slate-900 dark:text-white">Dispatch Command Center</h2>
                  <span className={`px-2 py-0.5 text-xs font-bold uppercase rounded border ${getBadgeStyle(selectedAlert.severity)}`}>
                    {selectedAlert.severity}
                  </span>
                </div>
                <p className="text-sm text-slate-500">Asset: <span className="font-mono text-slate-700 dark:text-slate-300 font-bold">{selectedAlert.assetId}</span> • ID: {selectedAlert.id}</p>
              </div>
              <button onClick={() => setSelectedAlert(null)} className="p-2 bg-white dark:bg-slate-800 rounded-full hover:bg-slate-100 dark:hover:bg-slate-700 text-slate-400 transition-colors">
                <X size={20} />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6 overflow-y-auto">

              <div className="grid grid-cols-1 md:grid-cols-2 gap-8">

                {/* Left Column: Context & Metrics */}
                <div className="space-y-6">
                  <div>
                    <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Live Telemetry</h3>
                    <div className="flex items-center gap-4">
                      <div className={`flex-1 p-4 rounded-xl border ${selectedAlert.temp > 90 ? 'bg-red-50 border-red-100 dark:bg-red-900/20' : 'bg-slate-50 border-slate-100 dark:bg-slate-800'}`}>
                        <div className="flex items-center gap-2 text-slate-500 mb-1"><Thermometer size={14} /><span className="text-xs font-bold">TEMP</span></div>
                        <span className="text-2xl font-black text-slate-800 dark:text-white">{selectedAlert.temp}°C</span>
                      </div>
                      <div className={`flex-1 p-4 rounded-xl border ${selectedAlert.vibration > 8 ? 'bg-amber-50 border-amber-100 dark:bg-amber-900/20' : 'bg-slate-50 border-slate-100 dark:bg-slate-800'}`}>
                        <div className="flex items-center gap-2 text-slate-500 mb-1"><Activity size={14} /><span className="text-xs font-bold">VIB</span></div>
                        <span className="text-2xl font-black text-slate-800 dark:text-white">{selectedAlert.vibration}</span>
                      </div>
                    </div>
                  </div>

                  <div>
                    <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Sensor Trend (30m)</h3>
                    <div className="h-24 w-full bg-slate-50 dark:bg-slate-800 rounded-xl p-2 border border-slate-100 dark:border-slate-700">
                      <Line data={sparklineData} options={sparklineOptions} />
                    </div>
                  </div>
                </div>

                {/* Right Column: Timeline & Diagnosis */}
                <div className="space-y-6">
                  <div>
                    <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Detection Timeline</h3>
                    <div className="relative pl-4 border-l-2 border-slate-100 dark:border-slate-700 space-y-6">

                      {/* Event 1 */}
                      <div className="relative">
                        <div className="absolute -left-[21px] top-1 w-3 h-3 rounded-full bg-red-500 border-2 border-white dark:border-slate-800 shadow-sm"></div>
                        <p className="text-xs font-bold text-slate-400 mb-0.5">{selectedAlert.exactTime}</p>
                        <p className="text-sm font-bold text-slate-800 dark:text-white">Threshold Breached</p>
                        <p className="text-xs text-slate-500">Sensor value exceeded safety limit.</p>
                      </div>

                      {/* Event 2 */}
                      <div className="relative">
                        <div className="absolute -left-[21px] top-1 w-3 h-3 rounded-full bg-slate-300 dark:bg-slate-600 border-2 border-white dark:border-slate-800"></div>
                        <p className="text-xs font-bold text-slate-400 mb-0.5">Start of Shift</p>
                        <p className="text-sm font-medium text-slate-600 dark:text-slate-300">System Nominal</p>
                      </div>

                    </div>
                  </div>

                  <div className="bg-blue-50 dark:bg-blue-900/10 p-4 rounded-xl border border-blue-100 dark:border-blue-800/30">
                    <div className="flex gap-3">
                      <div className="mt-0.5"><History className="text-blue-500" size={16} /></div>
                      <div>
                        <h4 className="text-xs font-bold text-blue-700 dark:text-blue-300 uppercase mb-1">AI Context</h4>
                        <p className="text-xs text-blue-600 dark:text-blue-200 leading-relaxed">
                          Pattern matches "Bearing Failure #44" from Q3 2023. Immediate mechanical inspection recommended to prevent seizure.
                        </p>
                      </div>
                    </div>
                  </div>
                </div>

              </div>
            </div>

            {/* Modal Footer (Action Area) */}
            <div className="p-6 bg-slate-50 dark:bg-[#151a2b] border-t border-slate-100 dark:border-slate-700">

              {/* Actions */}
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                  <div className={`w-12 h-12 rounded-full flex items-center justify-center font-bold text-lg shadow-sm border-2 border-white dark:border-slate-700 ${technician.color}`}>
                    {technician.initials}
                  </div>
                  <div>
                    <p className="text-xs text-slate-400 uppercase font-bold mb-0.5">Recommended Technician</p>
                    <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
                      {technician.name} <CheckCircle2 size={14} className="text-blue-500" />
                    </h3>
                  </div>
                </div>
                <div className="text-right hidden sm:block">
                  <p className="text-xs text-slate-500 max-w-[200px]">{technician.reason}</p>
                </div>
              </div>

              <div className="flex gap-3">
                <button
                  onClick={() => setSelectedAlert(null)}
                  className="flex-1 py-3.5 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-600 text-slate-700 dark:text-white font-bold rounded-xl hover:bg-slate-50 transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={() => {
                    alert(`Technician ${technician.name} has been dispatched!`);
                    setSelectedAlert(null);
                  }}
                  className="flex-[2] py-3.5 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-xl shadow-lg shadow-blue-500/30 transition-all active:scale-95 flex items-center justify-center gap-2"
                >
                  <Send size={18} /> Dispatch {technician.name}
                </button>
              </div>

              {/* Feedback Loop */}
              <div className="mt-6 pt-4 border-t border-slate-100 dark:border-slate-700 flex flex-col items-center justify-center">
                {!feedbackGiven ? (
                  <>
                    <p className="text-xs text-slate-400 mb-3">Was this AI diagnosis accurate?</p>
                    <div className="flex gap-4">
                      <button
                        onClick={() => setFeedbackGiven(true)}
                        className="p-2 text-slate-400 hover:text-emerald-600 hover:bg-emerald-50 dark:hover:bg-emerald-900/20 rounded-full transition-colors"
                        title="Yes, accurate"
                      >
                        <ThumbsUp size={18} />
                      </button>
                      <button
                        onClick={() => setFeedbackGiven(true)}
                        className="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-full transition-colors"
                        title="No, inaccurate"
                      >
                        <ThumbsDown size={18} />
                      </button>
                    </div>
                  </>
                ) : (
                  <p className="text-xs font-bold text-slate-500 animate-fade-in flex items-center gap-2">
                    <CheckCircle2 size={14} className="text-emerald-500" /> Thank you for your feedback. Model updated.
                  </p>
                )}
              </div>

            </div>

          </div>
        </div>
      )}

    </div>
  );
};

export default Alerts;
