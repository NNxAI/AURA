import React, { useState, useEffect } from 'react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Overview from './pages/Overview';
import Timeline from './pages/Timeline';
import Alerts from './pages/Alerts';
import HumanResources from './pages/HumanResources';
import Settings from './pages/Settings';
import Guide from './pages/Guide';
import AssistantWidget from './components/AssistantWidget';
import { Sun, Moon, Menu, FileText, Loader2 } from 'lucide-react';
import { generatePDFReport } from './utils/pdfGenerator';
import { ALERTS_DATA, TRANSLATIONS } from './constants';
import { Language } from './types';

const AppContent = () => {
  const [darkMode, setDarkMode] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [language, setLanguage] = useState<Language>('en');

  // Apply dark mode class to html element
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  const handleGenerateReport = async () => {
    setIsGenerating(true);
    // Simulate processing time
    await new Promise(resolve => setTimeout(resolve, 800));
    
    // For demo purposes, we generate a report for the High Severity alert (index 1)
    const targetAlert = ALERTS_DATA.find(a => a.severity === 'high') || ALERTS_DATA[0];
    generatePDFReport(targetAlert);
    
    setIsGenerating(false);
  };

  const t = TRANSLATIONS[language];

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-[#111521] transition-colors duration-300 flex relative overflow-hidden font-sans text-slate-900 dark:text-slate-100">
      
      {/* Backdrop Overlay - Visible whenever sidebar is open (mobile only) */}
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
               {/* Generate Report Button */}
               <button 
                 onClick={handleGenerateReport}
                 disabled={isGenerating}
                 className="flex items-center gap-2 bg-ocp-green hover:bg-green-700 text-white px-4 py-2 rounded-lg shadow-sm hover:shadow-md transition-all font-medium text-sm disabled:opacity-70 disabled:cursor-wait whitespace-nowrap"
               >
                 {isGenerating ? (
                   <Loader2 size={18} className="animate-spin" />
                 ) : (
                   <FileText size={18} />
                 )}
                 <span className="hidden sm:inline">
                   {t.actions.generateReport}
                 </span>
               </button>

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
              {/* Note: In a complete implementation, Overview, Timeline, etc., would also accept the language prop */}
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
                {/* Added 'block sm:inline mt-1 sm:mt-0' to force new line on mobile, same line on desktop */}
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