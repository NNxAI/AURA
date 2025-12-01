import React, { useState, useEffect, useRef } from 'react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Overview from './pages/Overview';
import Timeline from './pages/Timeline';
import Alerts from './pages/Alerts';
import HumanResources from './pages/HumanResources';
import Settings from './pages/Settings';
import Guide from './pages/Guide';
import AssistantWidget from './components/AssistantWidget';
import { Sun, Moon, Menu, FileText, Loader2, ChevronDown, Download } from 'lucide-react';
import { generatePDFReport } from './utils/pdfGenerator';
import { TRANSLATIONS } from './constants';
import { Language } from './types';
import { getReportData } from './utils/api';

const AppContent = () => {
  const [darkMode, setDarkMode] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [showReportMenu, setShowReportMenu] = useState(false);
  const [language, setLanguage] = useState<Language>('en');
  
  const reportMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (reportMenuRef.current && !reportMenuRef.current.contains(event.target as Node)) {
        setShowReportMenu(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleGenerateReport = async (reportLanguage: Language) => {
    setShowReportMenu(false);
    setIsGenerating(true);
    
    try {
      // Récupérer les données réelles du backend
      const reportData = await getReportData();
      
      // Convertir les données backend au format attendu par le générateur PDF
      const alertData = {
        id: `ALT-${String(reportData.id).padStart(4, '0')}`,
        severity: reportData.severity === 'Critical' ? 'high' as const : 'medium' as const,
        title: `${reportData.type_detail} - ${reportData.asset_id}`,
        ventilatorId: reportData.asset_id,
        reason: reportData.ai_diagnosis || 'Diagnostic analysis in progress...',
        action: reportData.status === 'resolved' ? 'Resolved' :
                reportData.status === 'assigned' ? 'Assigned to technician' : 'Pending assignment',
        confidence: reportData.confidence
      };
      
      // Générer le PDF avec le même design mais les données réelles
      await generatePDFReport(alertData, reportLanguage);
      
    } catch (error) {
      console.error('Failed to generate report:', error);
      alert('Failed to generate report. Please try again.');
    } finally {
      setIsGenerating(false);
    }
  };

  const t = TRANSLATIONS[language];

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-[#111521] transition-colors duration-300 flex relative overflow-hidden font-sans text-slate-900 dark:text-slate-100">
      
      {/* Backdrop Overlay */}
      {sidebarOpen && (
        <div 
          className="fixed inset-0 bg-black/50 backdrop-blur-sm z-40 transition-opacity duration-300 md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}
      
      {/* Sidebar Component */}
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} language={language} />

      {/* Main Content Area */}
      <main 
        id="main-content"
        className="flex-1 p-4 md:p-8 md:ml-64 relative overflow-x-hidden h-screen overflow-y-auto flex flex-col"
      >
        {/* Inner Content Wrapper */}
        <div className="flex-1 flex flex-col w-full max-w-7xl mx-auto">
          
          {/* Header Bar */}
          <header className="flex justify-between items-center mb-8 shrink-0">
             
             {/* Mobile Menu Button */}
             <div className="flex items-center gap-4">
               <button 
                 className="md:hidden text-slate-600 dark:text-white p-2 bg-white dark:bg-slate-800 rounded-lg shadow-sm hover:shadow-md transition-all active:scale-95"
                 onClick={() => setSidebarOpen(true)}
                 aria-label="Open Menu"
               >
                 <Menu size={24} />
               </button>
             </div>
             
             {/* Right: Controls Group */}
             <div className="flex items-center gap-3 ml-auto">
               
               {/* Generate Report Dropdown */}
               <div className="relative" ref={reportMenuRef}>
                 <button 
                   onClick={() => !isGenerating && setShowReportMenu(!showReportMenu)}
                   disabled={isGenerating}
                   className={`
                     flex items-center gap-2 bg-ocp-green hover:bg-green-700 text-white px-4 py-2 rounded-lg shadow-sm hover:shadow-md transition-all font-medium text-sm whitespace-nowrap w-full justify-between
                     ${isGenerating ? 'opacity-80 cursor-wait' : ''}
                   `}
                 >
                   {isGenerating ? (
                     <>
                       <div className="flex items-center gap-2">
                         <Loader2 size={18} className="animate-spin" />
                         <span className="hidden sm:inline">Generating...</span>
                       </div>
                     </>
                   ) : (
                     <>
                       <div className="flex items-center gap-2">
                         <FileText size={18} />
                         <span className="hidden sm:inline">{t.actions.generateReport}</span>
                       </div>
                       <ChevronDown size={16} className={`transition-transform duration-200 ${showReportMenu ? 'rotate-180' : ''}`} />
                     </>
                   )}
                 </button>

                 {/* Dropdown Menu - Changed width to w-full to match parent button */}
                 {showReportMenu && (
                   <div className="absolute right-0 top-full mt-2 w-full bg-white dark:bg-ocp-cardDark border border-slate-200 dark:border-slate-700 rounded-xl shadow-xl z-50 overflow-hidden animate-scale-in origin-top-right">
                     <div className="px-4 py-2 bg-slate-50 dark:bg-slate-800/50 border-b border-slate-100 dark:border-slate-700">
                       <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Language</span>
                     </div>
                     
                     <button 
                       onClick={() => handleGenerateReport('en')}
                       className="w-full text-left px-4 py-3 text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-700 flex items-center gap-3 transition-colors"
                     >
                       <span className="text-lg">🇺🇸</span> English
                     </button>
                     
                     <button 
                       onClick={() => handleGenerateReport('fr')}
                       className="w-full text-left px-4 py-3 text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-700 flex items-center gap-3 transition-colors"
                     >
                       <span className="text-lg">🇫🇷</span> Français
                     </button>
                   </div>
                 )}
               </div>

               {/* Theme Toggle */}
               <button 
                 onClick={() => setDarkMode(!darkMode)}
                 className="p-2 rounded-full bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-500 dark:text-yellow-400 shadow-sm hover:shadow-md transition-all"
                 aria-label="Toggle Theme"
               >
                 {darkMode ? <Sun size={20} /> : <Moon size={20} />}
               </button>
             </div>
          </header>

          {/* Page Routes */}
          <div className="flex-1 w-full">
            <Routes>
              <Route path="/" element={<Overview />} />
              <Route path="/timeline" element={<Timeline />} />
              <Route path="/alerts" element={<Alerts />} />
              <Route path="/hr" element={<HumanResources />} />
              <Route path="/settings" element={<Settings language={language} setLanguage={setLanguage} />} />
              <Route path="/guide" element={<Guide language={language} />} />
            </Routes>
          </div>

          {/* Footer */}
          <footer className="mt-12 py-6 border-t border-slate-200 dark:border-slate-800/50 shrink-0 transition-colors duration-300 pr-0 md:pr-20">
            <div className="flex flex-col lg:flex-row items-center justify-between gap-4 text-xs">
              
              {/* Left: Product Identity */}
              <div className="text-slate-500 dark:text-slate-400 text-center lg:text-left">
                <span className="whitespace-nowrap">
                  &copy; 2025 <span className="font-black text-slate-700 dark:text-slate-200 tracking-wide">AURA</span>
                </span>
                <span className="hidden sm:inline mx-2 text-slate-300 dark:text-slate-600">|</span>
                <span className="font-medium block sm:inline mt-1 sm:mt-0">
                  Anomaly Understanding & Risk Assessment
                </span>
              </div>

              {/* Right: Team & Tech Credit */}
              <div className="flex flex-col sm:flex-row items-center gap-3 sm:gap-5">
                
                {/* Tech Stack Tag */}
                <div className="flex items-center gap-1.5 text-slate-400 dark:text-slate-500">
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></div>
                  <span>Powered by Predictive AI</span>
                </div>

                {/* Team Badge */}
                <div className="flex items-center gap-1 bg-slate-100 dark:bg-slate-800/80 px-3 py-1.5 rounded-full border border-slate-200 dark:border-slate-700 shadow-sm">
                  <span className="text-slate-500 dark:text-slate-400">Built by</span>
                  <span className="font-black text-transparent bg-clip-text bg-gradient-to-r from-[#db2777] to-[#9d174d] tracking-tight">
                    NNxAI
                  </span>
                  <span className="text-[10px] text-slate-400 dark:text-slate-500 ml-0.5">(Neural NexAI)</span>
                </div>

              </div>
              
            </div>
          </footer>
          
        </div>
      </main>

      {/* Assistant Widget */}
      <AssistantWidget />
    </div>
  );
};

const App = () => {
  return (
    <MemoryRouter>
      <AppContent />
    </MemoryRouter>
  );
};

export default App;