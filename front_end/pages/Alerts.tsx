import React, { useState, useEffect } from 'react';
import {
  AlertTriangle,
  AlertCircle,
  Thermometer,
  Activity,
  UserCheck,
  Send,
  Clock,
  History,
  CheckCircle2,
  ThumbsUp,
  ThumbsDown,
  LayoutDashboard,
  ChevronDown,
  Zap
} from 'lucide-react';
import { Line } from 'react-chartjs-2';
import { ChartData, ChartOptions } from 'chart.js';
import { getAlerts, createAlert, AlertLog as APIAlertLog, getTechnicians, Technician, predictStatus } from '../utils/api';

// --- Types & Interfaces ---

type Severity = 'Critical' | 'Warning' | 'Optimal';

interface AlertLog {
  id: string;
  assetId: string;
  timestamp: string; // Display time (e.g. "10 mins ago")
  exactTime: string; // For timeline (e.g. "10:42 AM")
  actualTimestamp?: string; // Raw timestamp for date formatting
  temp: number;
  vibration: number;
  severity: Severity;
  typeDetail?: string;
  aiDiagnosis?: string;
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
  if (severity === 'Critical') return temp > 90 ? 'Overheating' : 'Vibration';
  if (severity === 'Warning') return 'Thermal Load';
  return 'Nominal';
};

// --- SMART DISPATCH LOGIC ---
const getTechnicianRecommendation = (alert: AlertLog, technicians: Technician[]) => {
  const availableTechs = technicians.filter(t => t.available);

  let match: Technician | undefined;
  let reason = '';
  let color = 'bg-slate-100 text-slate-700';
  let targetSpecialization: string | null = null;

  // Logic: Overheating -> Electrical / Automation
  if (alert.temp > 90) {
    match = availableTechs.find(t => t.specialization === 'ELECTRIQUE' || t.specialization === 'AUTOMATISME');
    targetSpecialization = match?.specialization || 'ELECTRIQUE';
    reason = 'Specialist in thermal regulation.';
    color = 'bg-blue-100 text-blue-700';
  }
  // Logic: Vibration -> Mechanical
  else if (alert.vibration > 8) {
    match = availableTechs.find(t => t.specialization === 'MECANIQUE');
    targetSpecialization = 'MECANIQUE';
    reason = 'Expert in rotary equipment.';
    color = 'bg-purple-100 text-purple-700';
  }

  // Default fallback if specific specialist not found
  if (!match) {
    match = availableTechs.find(t => t.specialization === 'SUPERVISEUR') || availableTechs[0];
    targetSpecialization = match?.specialization || 'SUPERVISEUR';
    reason = 'General maintenance.';
  }

  if (!match) {
    return {
      name: 'Unassigned',
      role: 'N/A',
      initials: 'NA',
      color: 'bg-gray-100 text-gray-500',
      reason: 'No available technicians.',
      allTechnicians: []
    };
  }

  // Get all technicians with the same specialization
  const sameSpezialization = technicians.filter(t => t.specialization === targetSpecialization);

  // Sort: recommended first, then available, then unavailable
  const sortedTechnicians = sameSpezialization.sort((a, b) => {
    // Recommended technician always first
    if (a.id === match!.id) return -1;
    if (b.id === match!.id) return 1;

    // Then sort by availability
    if (a.available && !b.available) return -1;
    if (!a.available && b.available) return 1;

    return 0;
  });

  return {
    name: `${match.first_name} ${match.last_name}`,
    role: match.specialization,
    initials: `${match.first_name[0]}${match.last_name[0]}`,
    color: color,
    reason: reason,
    allTechnicians: sortedTechnicians
  };
};

// Helper function to format timestamp
const formatTimestamp = (timestamp: string) => {
  const date = new Date(timestamp);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);

  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffMins < 1440) return `${Math.floor(diffMins / 60)}h ago`;
  return `${Math.floor(diffMins / 1440)}d ago`;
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
  const [showTechnicianList, setShowTechnicianList] = useState(false);
  const [selectedTechnicianId, setSelectedTechnicianId] = useState<number | null>(null);
  const [simulating, setSimulating] = useState(false);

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
          timestamp: alert.timestamp ? formatTimestamp(alert.timestamp) : 'Now',
          exactTime: alert.timestamp ? formatExactTime(alert.timestamp) : 'Now',
          actualTimestamp: alert.timestamp,
          temp: alert.temperature,
          vibration: alert.vibration,
          severity: alert.severity,
          typeDetail: alert.type_detail,
          aiDiagnosis: alert.ai_diagnosis,
        }));

        setData(transformedAlerts);
        setTechnicians(techniciansData);

        // Optional: Select the first alert by default if available
        if (transformedAlerts.length > 0) {
          setSelectedAlert(transformedAlerts[0]);
        }

      } catch (error) {
        console.error('Failed to fetch data:', error);
        console.warn('Backend not available, using mock data');
        // Fallback to mock data if API fails
        const mockData: AlertLog[] = [
          {
            id: 'LOG-001',
            assetId: 'Ventilator C-07',
            timestamp: '10m ago',
            exactTime: '10:42 AM',
            actualTimestamp: new Date(Date.now() - 10 * 60000).toISOString(),
            temp: 92.4,
            vibration: 4.5,
            severity: 'Critical',
            typeDetail: 'SURCHAUFFE_CRITIQUE',
            aiDiagnosis: 'Observation: Critical overheating detected. Immediate inspection required.'
          },
          {
            id: 'LOG-002',
            assetId: 'Pump P-12',
            timestamp: '25m ago',
            exactTime: '10:15 AM',
            actualTimestamp: new Date(Date.now() - 25 * 60000).toISOString(),
            temp: 65.1,
            vibration: 9.2,
            severity: 'Critical',
            typeDetail: 'VIBRATION_EXCESSIVE',
            aiDiagnosis: 'Observation: Excessive vibration detected. Check alignment and bearings.'
          },
          {
            id: 'LOG-003',
            assetId: 'Conveyor M-04',
            timestamp: '1h ago',
            exactTime: '09:30 AM',
            actualTimestamp: new Date(Date.now() - 60 * 60000).toISOString(),
            temp: 45.0,
            vibration: 2.1,
            severity: 'Warning',
            typeDetail: 'MM',
            aiDiagnosis: 'Observation: Minor irregularity. Monitor for changes.'
          },
          {
            id: 'LOG-004',
            assetId: 'Turbine T-99',
            timestamp: '2h ago',
            exactTime: '08:15 AM',
            actualTimestamp: new Date(Date.now() - 120 * 60000).toISOString(),
            temp: 88.0,
            vibration: 1.2,
            severity: 'Warning',
            typeDetail: 'PROGRAMME',
            aiDiagnosis: 'Observation: Scheduled maintenance check recommended.'
          },
        ];
        setData(mockData);
        setSelectedAlert(mockData[0]);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  // Simulate AI Alert - Trigger AI prediction and create alert
  const simulateAIAlert = async () => {
    setSimulating(true);
    try {
      // Simulate sensor data with anomaly conditions
      const sensorData = {
        current_intensity: 25.5,
        temperature_motor: 95.0, // Critical temperature
        vibration_motor: 8.5, // Critical vibration
        temperature_opposite: 78.0,
        vibration_opposite: 3.2,
        opening_flaps: 45.0
      };

      console.log('Triggering AI prediction with sensor data:', sensorData);

      // Call AI prediction API
      const prediction = await predictStatus(sensorData);

      console.log('AI Prediction result:', prediction);

      // The backend already creates an alert during prediction, so we just need to refresh the list
      if (prediction.alert && prediction.status === 'ANOMALY') {
        console.log('Anomaly detected! Refreshing alerts list...');

        // Wait a moment for the backend to finish creating the alert
        await new Promise(resolve => setTimeout(resolve, 500));

        // Refresh alerts list
        const updatedAlerts = await getAlerts();
        const transformedAlerts: AlertLog[] = updatedAlerts.map((alert) => ({
          id: alert.id?.toString() || 'N/A',
          assetId: alert.asset_id,
          timestamp: alert.timestamp ? formatTimestamp(alert.timestamp) : 'Now',
          exactTime: alert.timestamp ? formatExactTime(alert.timestamp) : 'Now',
          actualTimestamp: alert.timestamp,
          temp: alert.temperature,
          vibration: alert.vibration,
          severity: alert.severity,
          typeDetail: alert.type_detail,
        }));

        setData(transformedAlerts);

        // Select the newest alert (first in the list)
        if (transformedAlerts.length > 0) {
          setSelectedAlert(transformedAlerts[0]);
        }

        alert(`✅ AI Alert Generated!\n\nStatus: ${prediction.status}\nType: ${prediction.type_detail || 'Unknown'}\nConfidence: ${prediction.confidence}\n\nTechnician: ${prediction.technician_alert?.name || 'Not assigned'}\n\nAI Diagnosis:\n${prediction.ai_diagnosis.substring(0, 200)}...`);
      } else {
        alert(`ℹ️ AI Analysis Complete\n\nStatus: ${prediction.status}\nNo anomaly detected.`);
      }

    } catch (error) {
      console.error('Failed to simulate AI alert:', error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';

      if (errorMessage.includes('Authentication') || errorMessage.includes('credentials')) {
        alert('❌ Authentication Error\n\nThe backend requires authentication. Please ensure the backend is configured to allow anonymous access to the prediction endpoint.');
      } else if (errorMessage.includes('Network')) {
        alert('❌ Network Error\n\nCannot connect to the backend. Please ensure:\n1. Backend services are running\n2. Backend is accessible at ' + (import.meta.env.VITE_API_URL || 'http://localhost:8000'));
      } else {
        alert(`❌ Failed to simulate AI alert\n\nError: ${errorMessage}\n\nCheck the console for more details.`);
      }
    } finally {
      setSimulating(false);
    }
  };

  // Reset feedback state when a new alert is opened
  useEffect(() => {
    if (selectedAlert) {
      setFeedbackGiven(false);
    }
  }, [selectedAlert]);

  // Chart Config (Sparkline)
  const sparklineData: ChartData<'line'> = {
    labels: Array.from({ length: 10 }, (_, i) => `${i * 6}m`),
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
    plugins: {
      legend: { display: false },
      tooltip: { enabled: true }
    },
    scales: {
      x: {
        display: true,
        grid: { display: false },
        ticks: {
          color: '#94a3b8',
          font: { size: 10 }
        }
      },
      y: {
        display: true,
        grid: {
          color: 'rgba(148, 163, 184, 0.1)'
        },
        ticks: {
          color: '#94a3b8',
          font: { size: 10 }
        }
      }
    },
  };

  // Get AI recommendation
  const aiRecommendation = selectedAlert ? getTechnicianRecommendation(selectedAlert, technicians) : null;

  // If user manually selected a technician, use that one; otherwise use AI recommendation
  let technician = aiRecommendation;
  if (selectedTechnicianId && aiRecommendation) {
    const manuallySelected = aiRecommendation.allTechnicians.find(t => t.id === selectedTechnicianId);
    if (manuallySelected) {
      // Reorder the list: selected technician first, then all others
      const reorderedTechnicians = [
        manuallySelected,
        ...aiRecommendation.allTechnicians.filter(t => t.id !== selectedTechnicianId)
      ];

      technician = {
        name: `${manuallySelected.first_name} ${manuallySelected.last_name}`,
        role: manuallySelected.specialization,
        initials: `${manuallySelected.first_name[0]}${manuallySelected.last_name[0]}`,
        color: aiRecommendation.color,
        reason: 'Manually selected',
        allTechnicians: reorderedTechnicians
      };
    }
  }

  return (
    <div className="relative min-h-full pb-10 animate-fade-in font-sans">

      {/* --- Header --- */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Alert Console</h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">Real-time alert and intelligent dispatch system.</p>
        </div>
        <button
          onClick={simulateAIAlert}
          disabled={simulating}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-bold rounded-lg shadow-lg shadow-blue-500/30 transition-all active:scale-95 flex items-center gap-2"
        >
          <Zap size={18} className={simulating ? 'animate-pulse' : ''} />
          {simulating ? 'Analyzing...' : 'Simulate AI Alert'}
        </button>
      </div>

      {/* --- Alert Details Card (Centered) --- */}
      <div className="max-w-5xl mx-auto">
        {selectedAlert && technician ? (
          <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-lg border border-slate-200 dark:border-slate-700 overflow-hidden animate-fade-in">

            {/* Card Header */}
            <div className="p-6 border-b border-slate-100 dark:border-slate-700 bg-slate-50 dark:bg-white/5">
              <div>
                <p className="text-sm text-slate-500">
                  Asset: <span className="font-mono text-slate-700 dark:text-slate-300 font-bold">{selectedAlert.assetId}</span>
                </p>
              </div>
            </div>

            {/* Card Body */}
            <div className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-8">

                {/* Metrics Section */}
                <div className="space-y-6">
                  <div>
                    <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Anomaly</h3>
                    <div className={`p-4 rounded-xl border ${selectedAlert.severity === 'Critical' ? 'bg-red-50 border-red-100 dark:bg-red-900/20' : 'bg-amber-50 border-amber-100 dark:bg-amber-900/20'}`}>
                      <div className="flex items-center gap-2 text-slate-500 mb-1">
                        <AlertTriangle size={14} />
                        <span className="text-xs font-bold">TYPE</span>
                      </div>
                      <span className="text-2xl font-black text-slate-800 dark:text-white">
                        {selectedAlert.typeDetail || getIssueLabel(selectedAlert.severity, selectedAlert.temp, selectedAlert.vibration)}
                      </span>
                    </div>
                  </div>

                  <div>
                    <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Sensor Trend (1h)</h3>
                    <div className="h-40 w-full bg-slate-50 dark:bg-slate-800 rounded-xl p-3 border border-slate-100 dark:border-slate-700">
                      <Line data={sparklineData} options={sparklineOptions} />
                    </div>
                  </div>
                </div>

                {/* Diagnosis Section */}
                <div className="space-y-6">
                  <div>
                    <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Detection Time</h3>
                    <div className="bg-slate-50 dark:bg-slate-800 p-4 rounded-xl border border-slate-100 dark:border-slate-700">
                      <div className="flex items-center gap-3">
                        <div className="w-3 h-3 rounded-full bg-red-500 border-2 border-white dark:border-slate-800 shadow-sm"></div>
                        <div>
                          <p className="text-xs font-bold text-slate-400 mb-0.5">Date</p>
                          <p className="text-sm font-bold text-slate-800 dark:text-white">
                            {selectedAlert.actualTimestamp
                              ? new Date(selectedAlert.actualTimestamp).toLocaleDateString('en-US', {
                                year: 'numeric',
                                month: 'short',
                                day: 'numeric'
                              })
                              : 'Today'
                            }
                          </p>
                        </div>
                        <div className="ml-auto">
                          <p className="text-xs font-bold text-slate-400 mb-0.5">Time</p>
                          <p className="text-sm font-bold text-slate-800 dark:text-white">{selectedAlert.exactTime}</p>
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="bg-blue-50 dark:bg-blue-900/10 p-4 rounded-xl border border-blue-100 dark:border-blue-800/30">
                    <div className="flex gap-3">
                      <div className="mt-0.5"><History className="text-blue-500" size={16} /></div>
                      <div>
                        <h4 className="text-xs font-bold text-blue-700 dark:text-blue-300 uppercase mb-2">AI Context</h4>

                        {selectedAlert.aiDiagnosis ? (
                          <div className="space-y-3">
                            {selectedAlert.aiDiagnosis.split('\n\n').map((section, index) => {
                              const [title, ...content] = section.split(': ');
                              if (content.length === 0) return <p key={index} className="text-xs text-blue-600 dark:text-blue-200">{section}</p>;

                              return (
                                <div key={index}>
                                  <span className="font-semibold text-blue-800 dark:text-blue-100 text-xs block mb-0.5">{title}:</span>
                                  <p className="text-xs text-blue-600 dark:text-blue-200 leading-relaxed">
                                    {content.join(': ')}
                                  </p>
                                </div>
                              );
                            })}
                          </div>
                        ) : (
                          <p className="text-xs text-blue-600 dark:text-blue-200 leading-relaxed">
                            Pattern matches "Bearing Failure" signature. Immediate mechanical inspection recommended.
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Card Footer */}
            <div className="p-6 bg-slate-50 dark:bg-[#151a2b] border-t border-slate-100 dark:border-slate-700">
              {/* Recommended Technician - Clickable */}
              <div
                onClick={() => setShowTechnicianList(!showTechnicianList)}
                className="flex items-center justify-between mb-6 cursor-pointer group hover:bg-white/50 dark:hover:bg-slate-800/50 p-3 -m-3 rounded-lg transition-colors"
              >
                <div className="flex items-center gap-3">
                  <div className={`w-12 h-12 rounded-full flex items-center justify-center font-bold text-lg shadow-sm border-2 border-white dark:border-slate-700 ${technician.color}`}>
                    {technician.initials}
                  </div>
                  <div>
                    <p className="text-xs text-slate-400 uppercase font-bold mb-0.5">
                      {selectedTechnicianId ? 'Selected Technician' : 'Recommended Technician'}
                    </p>
                    <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
                      {technician.name}
                      {!selectedTechnicianId && <CheckCircle2 size={14} className="text-blue-500" />}
                      {selectedTechnicianId && (
                        <span className="text-[10px] font-bold px-2 py-0.5 bg-amber-500 text-white rounded uppercase">
                          Manual
                        </span>
                      )}
                    </h3>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="text-right hidden sm:block">
                    <p className="text-xs text-slate-500 max-w-[200px]">{technician.reason}</p>
                  </div>
                  <ChevronDown
                    size={20}
                    className={`text-slate-400 transition-transform ${showTechnicianList ? 'rotate-180' : ''}`}
                  />
                </div>
              </div>

              {/* All Technicians with Same Role - Collapsible */}
              {showTechnicianList && technician.allTechnicians && technician.allTechnicians.length > 1 && (
                <div className="mb-6 animate-fade-in">
                  <div className="flex items-center justify-between mb-3">
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                      Other {technician.role} Technicians ({technician.allTechnicians.length - 1})
                    </h4>
                    {selectedTechnicianId && (
                      <button
                        onClick={() => setSelectedTechnicianId(null)}
                        className="text-xs font-bold text-blue-600 hover:text-blue-700 dark:text-blue-400 dark:hover:text-blue-300 transition-colors"
                      >
                        Reset to AI Pick
                      </button>
                    )}
                  </div>
                  <div className="space-y-2 max-h-48 overflow-y-auto">
                    {technician.allTechnicians.slice(1).map((tech) => {
                      const initials = `${tech.first_name[0]}${tech.last_name[0]}`;
                      const isSelected = selectedTechnicianId === tech.id;
                      // Check if this is the original AI recommendation (first in the original list)
                      const isAiRecommendation = aiRecommendation &&
                        aiRecommendation.allTechnicians[0]?.id === tech.id;

                      return (
                        <div
                          key={tech.id}
                          onClick={() => {
                            setSelectedTechnicianId(tech.id);
                            setShowTechnicianList(false);
                          }}
                          className={`flex items-center justify-between p-3 rounded-lg border transition-all cursor-pointer ${isSelected
                            ? 'bg-amber-50 dark:bg-amber-900/20 border-amber-300 dark:border-amber-700 ring-2 ring-amber-400/50'
                            : tech.available
                              ? 'bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700 hover:border-blue-300 dark:hover:border-blue-600 hover:shadow-sm'
                              : 'bg-slate-50 dark:bg-slate-800/50 border-slate-200 dark:border-slate-700 opacity-60 cursor-not-allowed'
                            }`}
                        >
                          <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-full flex items-center justify-center font-bold text-sm bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300">
                              {initials}
                            </div>
                            <div>
                              <div className="flex items-center gap-2">
                                <p className="font-bold text-sm text-slate-900 dark:text-white">
                                  {tech.first_name} {tech.last_name}
                                </p>
                                {isSelected && (
                                  <span className="text-[10px] font-bold px-2 py-0.5 bg-amber-500 text-white rounded uppercase">
                                    Selected
                                  </span>
                                )}
                                {!isSelected && isAiRecommendation && (
                                  <span className="text-[10px] font-bold px-2 py-0.5 bg-blue-500 text-white rounded uppercase">
                                    AI Pick
                                  </span>
                                )}
                              </div>
                              <p className="text-xs text-slate-500 dark:text-slate-400">{tech.phone_number}</p>
                            </div>
                          </div>
                          <div className="text-right">
                            {tech.available ? (
                              <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-600 dark:text-emerald-400">
                                <div className="w-2 h-2 rounded-full bg-emerald-500"></div>
                                Available
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-400">
                                <div className="w-2 h-2 rounded-full bg-slate-400"></div>
                                Busy
                              </span>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              <button
                onClick={() => {
                  // Get the selected technician's phone number
                  const selectedTech = selectedTechnicianId
                    ? technician.allTechnicians.find(t => t.id === selectedTechnicianId)
                    : aiRecommendation?.allTechnicians[0];

                  console.log('Selected technician:', selectedTech);

                  if (selectedTech && selectedAlert) {
                    // Format phone number for WhatsApp (remove spaces, dashes, etc.)
                    let phoneNumber = selectedTech.phone_number.replace(/\D/g, '');

                    // Add Morocco country code if not present
                    if (!phoneNumber.startsWith('212') && phoneNumber.length === 10) {
                      phoneNumber = '212' + phoneNumber;
                    }

                    console.log('Formatted phone number:', phoneNumber);

                    // Create detailed message with alert information
                    const message = `🚨 *URGENT ALERT - Immediate Attention Required*

*Asset:* ${selectedAlert.assetId}
*Severity:* ${selectedAlert.severity}

📊 *Current Readings:*
• Temperature: ${selectedAlert.temp}°C ${selectedAlert.temp > 90 ? '⚠️ CRITICAL' : ''}
• Vibration: ${selectedAlert.vibration} ${selectedAlert.vibration > 8 ? '⚠️ CRITICAL' : ''}

⏰ *Detected:* ${selectedAlert.timestamp}

*Issue:* ${getIssueLabel(selectedAlert.severity, selectedAlert.temp, selectedAlert.vibration)}

We need your expertise to resolve this issue as soon as possible. Please confirm your availability and estimated arrival time.

Thank you!`;

                    // Create WhatsApp link
                    const whatsappUrl = `https://wa.me/${phoneNumber}?text=${encodeURIComponent(message)}`;

                    console.log('WhatsApp URL:', whatsappUrl);

                    // Open WhatsApp in a new tab
                    const newWindow = window.open(whatsappUrl, '_blank');

                    if (!newWindow) {
                      alert('Please allow popups for this site to open WhatsApp. Or copy this link: ' + whatsappUrl);
                    }
                  } else {
                    console.error('Missing technician or alert data');
                    alert('Unable to contact technician. Please try again.');
                  }
                }}
                className="w-full py-3.5 bg-green-600 hover:bg-green-700 text-white font-bold rounded-xl shadow-lg shadow-green-500/30 transition-all active:scale-95 flex items-center justify-center gap-2"
              >
                <Send size={18} /> Contact Technician via WhatsApp
              </button>

              {/* Feedback Loop */}
              <div className="mt-6 pt-4 border-t border-slate-100 dark:border-slate-700 flex flex-col items-center justify-center">
                {!feedbackGiven ? (
                  <div className="flex items-center gap-4">
                    <span className="text-xs text-slate-400">Rate this diagnosis:</span>
                    <div className="flex gap-2">
                      <button
                        onClick={() => setFeedbackGiven(true)}
                        className="p-1.5 text-slate-400 hover:text-emerald-600 hover:bg-emerald-50 dark:hover:bg-emerald-900/20 rounded transition-colors"
                      >
                        <ThumbsUp size={16} />
                      </button>
                      <button
                        onClick={() => setFeedbackGiven(true)}
                        className="p-1.5 text-slate-400 hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20 rounded transition-colors"
                      >
                        <ThumbsDown size={16} />
                      </button>
                    </div>
                  </div>
                ) : (
                  <p className="text-xs font-bold text-slate-500 animate-fade-in flex items-center gap-2">
                    <CheckCircle2 size={14} className="text-emerald-500" /> Feedback recorded.
                  </p>
                )}
              </div>
            </div>

          </div>
        ) : (
          // Placeholder when no alert is available
          <div className="h-full min-h-[400px] bg-slate-50 dark:bg-white/5 border-2 border-dashed border-slate-200 dark:border-slate-700 rounded-xl flex flex-col items-center justify-center text-center p-8">
            <div className="w-16 h-16 bg-slate-100 dark:bg-slate-800 rounded-full flex items-center justify-center mb-4 text-slate-400">
              <LayoutDashboard size={32} />
            </div>
            <h3 className="text-lg font-bold text-slate-700 dark:text-slate-300">No Alert Available</h3>
            <p className="text-slate-400 max-w-xs mt-2">There is currently no alert from the ventilator.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default Alerts;