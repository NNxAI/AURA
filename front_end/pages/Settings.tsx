
import React from 'react';
import { Globe, Bell } from 'lucide-react';
import { Language } from '../types';
import { TRANSLATIONS } from '../constants';

interface SettingsProps {
  language: Language;
  setLanguage: (lang: Language) => void;
}

const Settings: React.FC<SettingsProps> = ({ language, setLanguage }) => {
  const t = TRANSLATIONS[language].settings;

  const handleLanguageChange = (lang: 'en' | 'fr') => {
    setLanguage(lang);
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8 animate-fade-in pb-10">
      
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">{t.title}</h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">{t.description}</p>
      </div>

      {/* Language Section */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm border border-slate-200 dark:border-slate-700 overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-700 flex items-center gap-2">
           <Globe className="text-ocp-green" size={20} />
           <h3 className="font-bold text-slate-800 dark:text-white">{t.languageTitle}</h3>
        </div>
        
        <div className="p-6">
           <div className="flex items-center justify-between">
              <div>
                 <p className="font-medium text-slate-900 dark:text-white">{t.interfaceLang}</p>
                 <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">{t.langDesc}</p>
              </div>
              
              <div className="flex bg-slate-100 dark:bg-slate-800 p-1 rounded-lg">
                 <button 
                   onClick={() => handleLanguageChange('en')}
                   className={`px-4 py-2 text-sm font-bold rounded-md transition-all flex items-center gap-2 ${
                     language === 'en' 
                       ? 'bg-white dark:bg-slate-600 text-slate-900 dark:text-white shadow-sm' 
                       : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'
                   }`}
                 >
                   🇺🇸 English
                 </button>
                 <button 
                   onClick={() => handleLanguageChange('fr')}
                   className={`px-4 py-2 text-sm font-bold rounded-md transition-all flex items-center gap-2 ${
                     language === 'fr' 
                       ? 'bg-white dark:bg-slate-600 text-slate-900 dark:text-white shadow-sm' 
                       : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'
                   }`}
                 >
                   🇫🇷 Français
                 </button>
              </div>
           </div>
        </div>
      </div>

      {/* Notifications Stub */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm border border-slate-200 dark:border-slate-700 overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-700 flex items-center gap-2">
           <Bell className="text-ocp-gold" size={20} />
           <h3 className="font-bold text-slate-800 dark:text-white">{t.notifications}</h3>
        </div>
        <div className="p-6 space-y-4">
           {[t.email, t.sms, t.updates].map((item, idx) => (
             <div key={idx} className="flex items-center justify-between py-2">
                <span className="text-slate-700 dark:text-slate-300">{item}</span>
                <div className="w-11 h-6 bg-ocp-green rounded-full relative cursor-pointer">
                   <div className="absolute right-1 top-1 w-4 h-4 bg-white rounded-full shadow-sm"></div>
                </div>
             </div>
           ))}
        </div>
      </div>

    </div>
  );
};

export default Settings;
