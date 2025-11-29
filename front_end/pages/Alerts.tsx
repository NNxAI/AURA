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
  Zap,
  Sparkles,
  Award,
  TrendingDown,
  Shield
} from 'lucide-react';
import { Line } from 'react-chartjs-2';
import { ChartData, ChartOptions } from 'chart.js';
import { getAlerts, createAlert, AlertLog as APIAlertLog, getTechnicians, Technician, predictStatus, getSensorData, SensorData, updateAlert } from '../utils/api';
import Toast from '../components/Toast';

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
  technicianName?: string;
  technicianRole?: string;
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
  let color = 'bg-blue-100 text-blue-700';
  let targetSpecialization: string | null = null;

  // PRIORITY 1: Use AI-assigned technician if available
  if (alert.technicianName && alert.technicianName !== 'Non assigné') {
    match = technicians.find(t => 
      `${t.first_name} ${t.last_name}` === alert.technicianName
    );
    
    if (match) {
      targetSpecialization = match.specialization;
      reason = 'Selected expert';
      color = 'bg-gradient-to-r from-blue-500 to-purple-500 text-white';
    }
  }

  // PRIORITY 2: Use AI-assigned role if technician not found but role exists
  if (!match && alert.technicianRole) {
    targetSpecialization = alert.technicianRole;
    match = availableTechs.find(t => t.specialization === alert.technicianRole);
    reason = `Recommended ${alert.technicianRole} specialist`;
    color = 'bg-blue-100 text-blue-700';
  }

  // PRIORITY 3: Fallback to frontend logic based on alert type
  if (!match && alert.typeDetail) {
    const type = alert.typeDetail.toUpperCase();
    
    if (type.includes('SURCHAUFFE') || type.includes('ELECTRIQUE')) {
      targetSpecialization = 'ELECTRIQUE';
      match = availableTechs.find(t => t.specialization === 'ELECTRIQUE' || t.specialization === 'AUTOMATISME');
      reason = 'Specialist in electrical/thermal issues';
    } else if (type.includes('VIBRATION') || type.includes('MECANIQUE')) {
      targetSpecialization = 'MECANIQUE';
      match = availableTechs.find(t => t.specialization === 'MECANIQUE');
      reason = 'Expert in mechanical/vibration issues';
    } else if (type.includes('HYDRAULIQUE')) {
      targetSpecialization = 'HYDRAULIQUE';
      match = availableTechs.find(t => t.specialization === 'HYDRAULIQUE');
      reason = 'Hydraulic systems specialist';
    }
  }

  // PRIORITY 4: Legacy logic based on sensor values
  if (!match) {
    if (alert.temp > 90) {
      match = availableTechs.find(t => t.specialization === 'ELECTRIQUE' || t.specialization === 'AUTOMATISME');
      targetSpecialization = match?.specialization || 'ELECTRIQUE';
      reason = 'Specialist in thermal regulation';
      color = 'bg-blue-100 text-blue-700';
    } else if (alert.vibration > 8) {
      match = availableTechs.find(t => t.specialization === 'MECANIQUE');
      targetSpecialization = 'MECANIQUE';
      reason = 'Expert in rotary equipment';
      color = 'bg-purple-100 text-purple-700';
    }
  }

  // PRIORITY 5: Default fallback to supervisor
  if (!match) {
    match = availableTechs.find(t => t.specialization === 'SUPERVISEUR') || availableTechs[0];
    targetSpecialization = match?.specialization || 'SUPERVISEUR';
    reason = 'General maintenance supervisor';
  }

  if (!match) {
    return {
      id: 0,
      name: 'Unassigned',
      role: 'N/A',
      initials: 'NA',
      color: 'bg-gray-100 text-gray-500',
      reason: 'No available technicians.',
      allTechnicians: []
    };
  }

  // Get all technicians with the same specialization
  const sameSpecialization = technicians.filter(t => t.specialization === targetSpecialization);

  // Sort: AI-recommended first, then available, then unavailable
  const sortedTechnicians = sameSpecialization.sort((a, b) => {
    // AI-recommended technician always first
    if (a.id === match!.id) return -1;
    if (b.id === match!.id) return 1;

    // Then sort by availability
    if (a.available && !b.available) return -1;
    if (!a.available && b.available) return 1;

    return 0;
  });

  return {
    id: match.id,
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
  const [sensorHistory, setSensorHistory] = useState<SensorData[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedAlert, setSelectedAlert] = useState<AlertLog | null>(null);
  const [feedbackGiven, setFeedbackGiven] = useState(false);
  const [showTechnicianList, setShowTechnicianList] = useState(false);
  const [selectedTechnicianId, setSelectedTechnicianId] = useState<number | null>(null);
  const [simulating, setSimulating] = useState(false);
  const [showFeedbackModal, setShowFeedbackModal] = useState(false);
  const [feedbackComment, setFeedbackComment] = useState('');
  const [feedbackRating, setFeedbackRating] = useState<'helpful' | 'not-helpful' | null>(null);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null);

  // Fetch alerts, technicians, and sensor data from backend
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [alertsData, techniciansData, sensorData] = await Promise.all([
          getAlerts(),
          getTechnicians(),
          getSensorData(30) // Get last 30 sensor readings for chart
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
          technicianName: alert.technician_name,
          technicianRole: alert.technician_role,
        }));

        setData(transformedAlerts);
        setTechnicians(techniciansData);
        setSensorHistory(sensorData);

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
        console.log('Anomaly detected! Waiting for backend to save...');

        // Store current latest alert ID to check for updates
        const currentLatestId = data.length > 0 ? data[0].id : null;

        // Wait for the backend to finish creating the alert (increased to 2s)
        await new Promise(resolve => setTimeout(resolve, 2000));

        console.log('Refreshing alerts list...');
        let updatedAlerts = await getAlerts();

        // Retry logic: If the latest alert hasn't changed, wait a bit more and try again
        // This handles cases where the DB write is slower than expected
        if (updatedAlerts.length > 0 && updatedAlerts[0].id?.toString() === currentLatestId) {
          console.log('New alert not found yet, retrying fetch...');
          await new Promise(resolve => setTimeout(resolve, 2000));
          updatedAlerts = await getAlerts();
        }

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
          aiDiagnosis: alert.ai_diagnosis,
          technicianName: alert.technician_name,
          technicianRole: alert.technician_role,
        }));

        setData(transformedAlerts);

        // Select the newest alert (first in the list)
        if (transformedAlerts.length > 0) {
          console.log('Selecting new alert:', transformedAlerts[0]);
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

  // Chart Config (Sparkline) - Using REAL sensor data
  // Determine which sensor data to show based on alert type
  const isTemperatureAlert = selectedAlert?.typeDetail?.includes('SURCHAUFFE') || 
                              (selectedAlert?.temp && selectedAlert.temp > 80);
  const isVibrationAlert = selectedAlert?.typeDetail?.includes('VIBRATION') || 
                           (selectedAlert?.vibration && selectedAlert.vibration > 6);
  
  // Build datasets based on alert type
  const datasets = [];
  
  if (isTemperatureAlert) {
    datasets.push({
      label: 'Temperature Motor (°C)',
      data: sensorHistory.slice(0, 20).reverse().map(s => s.temperature_motor || 0),
      borderColor: '#ef5350',
      backgroundColor: 'rgba(239, 83, 80, 0.1)',
      borderWidth: 2.5,
      tension: 0.4,
      pointRadius: 2,
      pointBackgroundColor: '#ef5350',
      fill: true,
    });
  }
  
  if (isVibrationAlert) {
    datasets.push({
      label: 'Vibration Motor (mm/s)',
      data: sensorHistory.slice(0, 20).reverse().map(s => s.vibration_motor || 0),
      borderColor: '#8b5cf6',
      backgroundColor: 'rgba(139, 92, 246, 0.1)',
      borderWidth: 2.5,
      tension: 0.4,
      pointRadius: 2,
      pointBackgroundColor: '#8b5cf6',
      fill: true,
    });
  }
  
  // If neither condition met, show temperature by default
  if (datasets.length === 0) {
    datasets.push({
      label: 'Temperature Motor (°C)',
      data: sensorHistory.slice(0, 20).reverse().map(s => s.temperature_motor || 0),
      borderColor: '#FDB913',
      backgroundColor: 'rgba(253, 185, 19, 0.1)',
      borderWidth: 2.5,
      tension: 0.4,
      pointRadius: 2,
      pointBackgroundColor: '#FDB913',
      fill: true,
    });
  }

  const sparklineData: ChartData<'line'> = {
    labels: sensorHistory.slice(0, 20).reverse().map((s, i) => {
      const date = new Date(s.timestamp);
      return `${date.getHours()}:${date.getMinutes().toString().padStart(2, '0')}`;
    }),
    datasets: datasets,
  };

  const sparklineOptions: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { 
        display: true,
        position: 'top',
        labels: {
          color: '#94a3b8',
          font: { size: 10 },
          usePointStyle: true,
          boxWidth: 6
        }
      },
      tooltip: { 
        enabled: true,
        callbacks: {
          label: (context) => {
            let label = context.dataset.label || '';
            if (label) {
              label += ': ';
            }
            if (context.parsed.y !== null) {
              if (context.dataset.label?.includes('Vibration')) {
                label += context.parsed.y.toFixed(2) + ' mm/s';
              } else {
                label += context.parsed.y.toFixed(1) + '°C';
              }
            }
            return label;
          }
        }
      }
    },
    scales: {
      x: {
        display: true,
        grid: { display: false },
        ticks: {
          color: '#94a3b8',
          font: { size: 9 },
          maxRotation: 45,
          minRotation: 0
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
        },
        title: {
          display: true,
          text: isVibrationAlert && !isTemperatureAlert ? 'Vibration (mm/s)' : 'Temperature (°C)',
          color: '#94a3b8',
          font: { size: 10 }
        }
      }
    },
  };

  // Get AI recommendation (now handles backend AI assignment automatically)
  let aiRecommendation = selectedAlert ? getTechnicianRecommendation(selectedAlert, technicians) : null;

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
        id: manuallySelected.id,
        name: `${manuallySelected.first_name} ${manuallySelected.last_name}`,
        role: manuallySelected.specialization,
        initials: `${manuallySelected.first_name[0]}${manuallySelected.last_name[0]}`,
        color: aiRecommendation.color,
        reason: 'Selected expert',
        allTechnicians: reorderedTechnicians
      };
    }
  }

  return (
    <div className="relative min-h-full pb-10 animate-fade-in font-sans">

      {/* --- Header --- */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Alert Console</h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">Real-time alert and intelligent dispatch system.</p>
      </div>

      {/* --- Alert Details Card (Centered) --- */}
      <div className="max-w-5xl mx-auto">
        {selectedAlert && technician ? (
          <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-lg border border-slate-200 dark:border-slate-700 overflow-hidden animate-fade-in">

            {/* Card Header */}
            <div className="p-6 border-b border-slate-100 dark:border-slate-700 bg-slate-50 dark:bg-white/5">
              <div className="flex items-center justify-between mb-4">
                <p className="text-sm text-slate-500">
                  Asset: <span className="font-mono text-slate-700 dark:text-slate-300 font-bold">{selectedAlert.assetId}</span>
                </p>
                
                {/* Close Alert Button */}
                <button
                  onClick={() => setShowFeedbackModal(true)}
                  className="px-4 py-2 text-sm font-semibold text-green-700 bg-green-50 hover:bg-green-100 dark:bg-green-900/30 dark:text-green-300 dark:hover:bg-green-900/50 rounded-lg transition-colors flex items-center gap-2"
                >
                  <CheckCircle2 size={16} />
                  Close Alert
                </button>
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
                    <div className="flex items-center justify-between mb-2">
                      <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                        {isTemperatureAlert && !isVibrationAlert ? '🌡️ Temperature History' : 
                         isVibrationAlert && !isTemperatureAlert ? '📊 Vibration History' : 
                         '📈 Sensor History'}
                      </h3>
                      <span className="text-[9px] font-bold px-2 py-0.5 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded">
                        {sensorHistory.length} readings
                      </span>
                    </div>
                    <div className="h-48 w-full bg-slate-50 dark:bg-slate-800 rounded-xl p-3 border border-slate-100 dark:border-slate-700">
                      {sensorHistory.length > 0 ? (
                        <Line data={sparklineData} options={sparklineOptions} />
                      ) : (
                        <div className="h-full flex items-center justify-center text-slate-400 text-xs">
                          Loading sensor data...
                        </div>
                      )}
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
                  <div className={`w-12 h-12 rounded-full flex items-center justify-center font-bold text-lg shadow-lg border-2 border-white dark:border-slate-700 ${technician.color}`}>
                    {technician.initials}
                  </div>
                  <div>
                    <p className="text-xs text-slate-400 uppercase font-bold mb-0.5">
                      Assigned Technician
                    </p>
                    <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
                      {technician.name}
                      <CheckCircle2 size={14} className="text-blue-500" />
                    </h3>
                    <p className="text-[10px] text-slate-500 mt-0.5">
                      {technician.role} Specialist
                    </p>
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
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center gap-2">
                      <span>All {technician.role} Specialists</span>
                      <span className="text-[10px] font-normal bg-slate-100 dark:bg-slate-800 px-2 py-0.5 rounded">
                        {technician.allTechnicians.length} available
                      </span>
                    </h4>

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
                              <p className="font-bold text-sm text-slate-900 dark:text-white">
                                {tech.first_name} {tech.last_name}
                              </p>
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

                    // Create simple urgent message
                    const message = `URGENT

${selectedAlert.assetId} needs immediate attention.

Ventilator Area - Section C-07

Please come as soon as possible.`;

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
          // All Clear - Motivational State
          <div className="relative overflow-hidden bg-gradient-to-br from-emerald-50 via-blue-50 to-purple-50 dark:from-emerald-950/20 dark:via-blue-950/20 dark:to-purple-950/20 rounded-xl border-2 border-emerald-200 dark:border-emerald-800/30 shadow-xl">
            {/* Animated background elements */}
            <div className="absolute inset-0 overflow-hidden">
              <div className="absolute top-10 left-10 w-32 h-32 bg-emerald-200/30 dark:bg-emerald-500/10 rounded-full blur-3xl animate-pulse"></div>
              <div className="absolute bottom-10 right-10 w-40 h-40 bg-blue-200/30 dark:bg-blue-500/10 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '1s' }}></div>
              <div className="absolute top-1/2 left-1/2 w-36 h-36 bg-purple-200/30 dark:bg-purple-500/10 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '2s' }}></div>
            </div>

            <div className="relative z-10 flex flex-col items-center justify-center text-center p-12 min-h-[500px]">
              {/* Success Badge */}
              <div className="relative mb-6">
                <div className="absolute inset-0 bg-emerald-400/20 dark:bg-emerald-500/20 rounded-full blur-2xl animate-pulse"></div>
                <div className="relative w-24 h-24 bg-gradient-to-br from-emerald-400 to-green-500 rounded-full flex items-center justify-center shadow-2xl transform hover:scale-110 transition-transform duration-300">
                  <CheckCircle2 size={48} className="text-white" strokeWidth={2.5} />
                </div>
                <div className="absolute -top-2 -right-2 w-8 h-8 bg-yellow-400 rounded-full flex items-center justify-center shadow-lg animate-bounce">
                  <Sparkles size={16} className="text-yellow-900" />
                </div>
              </div>

              {/* Main Message */}
              <h2 className="text-4xl font-black text-transparent bg-clip-text bg-gradient-to-r from-emerald-600 via-blue-600 to-purple-600 dark:from-emerald-400 dark:via-blue-400 dark:to-purple-400 mb-3">
                All Clear!
              </h2>
              <p className="text-xl font-bold text-slate-700 dark:text-slate-200 mb-2">
                Outstanding Work!
              </p>
              <p className="text-slate-600 dark:text-slate-400 max-w-md mb-8 leading-relaxed">
                No active alerts detected. Your ventilation system is running smoothly. 
                Great job keeping everything under control!
              </p>

              {/* Stats Cards */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 w-full max-w-2xl mb-8">
                <div className="bg-white/80 dark:bg-slate-800/80 backdrop-blur-sm rounded-xl p-5 border border-emerald-200 dark:border-emerald-800/30 shadow-lg hover:shadow-xl transition-shadow">
                  <div className="flex items-center justify-center mb-3">
                    <div className="w-12 h-12 bg-emerald-100 dark:bg-emerald-900/30 rounded-full flex items-center justify-center">
                      <Shield size={24} className="text-emerald-600 dark:text-emerald-400" />
                    </div>
                  </div>
                  <p className="text-2xl font-black text-emerald-600 dark:text-emerald-400 mb-1">100%</p>
                  <p className="text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wide">System Health</p>
                </div>

                <div className="bg-white/80 dark:bg-slate-800/80 backdrop-blur-sm rounded-xl p-5 border border-blue-200 dark:border-blue-800/30 shadow-lg hover:shadow-xl transition-shadow">
                  <div className="flex items-center justify-center mb-3">
                    <div className="w-12 h-12 bg-blue-100 dark:bg-blue-900/30 rounded-full flex items-center justify-center">
                      <TrendingDown size={24} className="text-blue-600 dark:text-blue-400" />
                    </div>
                  </div>
                  <p className="text-2xl font-black text-blue-600 dark:text-blue-400 mb-1">0</p>
                  <p className="text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wide">Active Issues</p>
                </div>

                <div className="bg-white/80 dark:bg-slate-800/80 backdrop-blur-sm rounded-xl p-5 border border-purple-200 dark:border-purple-800/30 shadow-lg hover:shadow-xl transition-shadow">
                  <div className="flex items-center justify-center mb-3">
                    <div className="w-12 h-12 bg-purple-100 dark:bg-purple-900/30 rounded-full flex items-center justify-center">
                      <Award size={24} className="text-purple-600 dark:text-purple-400" />
                    </div>
                  </div>
                  <p className="text-2xl font-black text-purple-600 dark:text-purple-400 mb-1">{data.length}</p>
                  <p className="text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wide">Resolved Today</p>
                </div>
              </div>

              {/* Motivational Message */}
              <div className="bg-gradient-to-r from-emerald-100 to-blue-100 dark:from-emerald-900/20 dark:to-blue-900/20 rounded-xl p-6 border border-emerald-300 dark:border-emerald-700/30 max-w-lg">
                <p className="text-sm font-semibold text-slate-700 dark:text-slate-300 leading-relaxed">
                  <span className="text-emerald-600 dark:text-emerald-400 font-black">Pro Tip:</span> Your proactive maintenance is preventing downtime and saving resources. 
                  The AI system is continuously monitoring for any anomalies.
                </p>
              </div>

              {/* Action Button */}
              <button
                onClick={async () => {
                  setSimulating(true);
                  try {
                    const result = await predictStatus({
                      current_intensity: Math.random() * 10 + 5,
                      temperature_motor: Math.random() * 30 + 80,
                      vibration_motor: Math.random() * 5 + 8,
                      temperature_opposite: Math.random() * 20 + 70,
                      vibration_opposite: Math.random() * 3 + 4,
                      opening_flaps: Math.random() * 50 + 50
                    });
                    await new Promise(resolve => setTimeout(resolve, 1000));
                    const alertsData = await getAlerts();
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
                      technicianName: alert.technician_name,
                      technicianRole: alert.technician_role,
                    }));
                    setData(transformedAlerts);
                    if (transformedAlerts.length > 0) {
                      setSelectedAlert(transformedAlerts[0]);
                    }
                  } catch (error) {
                    console.error('Simulation failed:', error);
                  } finally {
                    setSimulating(false);
                  }
                }}
                className="mt-6 px-6 py-3 bg-gradient-to-r from-emerald-500 to-blue-500 hover:from-emerald-600 hover:to-blue-600 text-white font-bold rounded-lg shadow-lg hover:shadow-xl transform hover:scale-105 transition-all duration-200 flex items-center gap-2"
              >
                <Zap size={18} className={simulating ? 'animate-pulse' : ''} />
                {simulating ? 'Running Test...' : 'Test Alert System'}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Feedback Modal - Shown when closing alert */}
      {showFeedbackModal && selectedAlert && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-2xl border border-slate-200 dark:border-slate-700 max-w-md w-full animate-fade-in">
            <div className="p-6 border-b border-slate-100 dark:border-slate-700">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Close Alert & Feedback</h3>
              <p className="text-sm text-slate-500 mt-1">Before closing alert {selectedAlert.assetId}, please provide feedback</p>
            </div>
            
            <div className="p-6 space-y-4">
              <div>
                <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-2">
                  Was the AI diagnosis helpful?
                </label>
                <div className="flex gap-3">
                  <button
                    onClick={() => setFeedbackRating('helpful')}
                    className={`flex-1 py-3 px-4 rounded-lg border-2 transition-all flex items-center justify-center gap-2 font-semibold ${
                      feedbackRating === 'helpful'
                        ? 'bg-green-50 border-green-500 text-green-700 dark:bg-green-900/30 dark:border-green-500 dark:text-green-300'
                        : 'bg-slate-50 border-slate-200 text-slate-600 hover:border-slate-300 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-400'
                    }`}
                  >
                    <ThumbsUp size={18} />
                    Good
                  </button>
                  <button
                    onClick={() => setFeedbackRating('not-helpful')}
                    className={`flex-1 py-3 px-4 rounded-lg border-2 transition-all flex items-center justify-center gap-2 font-semibold ${
                      feedbackRating === 'not-helpful'
                        ? 'bg-red-50 border-red-500 text-red-700 dark:bg-red-900/30 dark:border-red-500 dark:text-red-300'
                        : 'bg-slate-50 border-slate-200 text-slate-600 hover:border-slate-300 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-400'
                    }`}
                  >
                    <ThumbsDown size={18} />
                    Not Good
                  </button>
                </div>
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-2">
                  Additional Comments (Optional)
                </label>
                <textarea
                  value={feedbackComment}
                  onChange={(e) => setFeedbackComment(e.target.value)}
                  placeholder="Share your thoughts on the AI diagnosis, technician recommendation, or sensor data..."
                  rows={4}
                  className="w-full px-4 py-3 border border-slate-200 dark:border-slate-700 rounded-lg bg-white dark:bg-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all resize-none"
                />
              </div>
            </div>

            <div className="p-6 bg-slate-50 dark:bg-slate-800/50 border-t border-slate-100 dark:border-slate-700 flex gap-3">
              <button
                onClick={() => {
                  setShowFeedbackModal(false);
                  setFeedbackComment('');
                  setFeedbackRating(null);
                }}
                className="flex-1 py-2.5 px-4 text-sm font-semibold text-slate-700 bg-white hover:bg-slate-50 dark:bg-slate-700 dark:text-slate-300 dark:hover:bg-slate-600 border border-slate-200 dark:border-slate-600 rounded-lg transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={async () => {
                  if (!feedbackRating) {
                    setToast({ message: 'Please select Good or Not Good before closing the alert.', type: 'error' });
                    return;
                  }
                  
                  try {
                    // Log feedback
                    console.log('Feedback submitted:', {
                      alertId: selectedAlert.id,
                      rating: feedbackRating,
                      comment: feedbackComment,
                      aiDiagnosis: selectedAlert.aiDiagnosis,
                    });
                    
                    // Close the alert
                    if (selectedAlert.id) {
                      await updateAlert(parseInt(selectedAlert.id), { status: 'resolved' });
                    }
                    
                    // Refresh alerts list
                    const alertsData = await getAlerts();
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
                      technicianName: alert.technician_name,
                      technicianRole: alert.technician_role,
                    }));
                    setData(transformedAlerts);
                    
                    // Close modal and reset
                    setShowFeedbackModal(false);
                    setFeedbackComment('');
                    setFeedbackRating(null);
                    setSelectedAlert(null);
                    setFeedbackGiven(true);
                    
                    setToast({ message: 'Alert closed successfully. Thank you for your feedback!', type: 'success' });
                  } catch (error) {
                    console.error('Error closing alert:', error);
                    setToast({ message: 'Failed to close alert. Please try again.', type: 'error' });
                  }
                }}
                disabled={!feedbackRating}
                className={`flex-1 py-2.5 px-4 text-sm font-semibold rounded-lg transition-colors ${
                  feedbackRating
                    ? 'bg-green-600 hover:bg-green-700 text-white'
                    : 'bg-slate-300 dark:bg-slate-700 text-slate-500 dark:text-slate-500 cursor-not-allowed'
                }`}
              >
                Close Alert
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Toast Notification */}
      {toast && (
        <Toast
          message={toast.message}
          type={toast.type}
          onClose={() => setToast(null)}
        />
      )}
    </div>
  );
};

export default Alerts;