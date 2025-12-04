
import React from 'react';
import { Bell } from 'lucide-react';
import { TRANSLATIONS } from '../constants';

const Settings: React.FC = () => {
  const t = TRANSLATIONS['fr'].settings; // Fixed to French

  return (
    <div className="max-w-4xl mx-auto space-y-8 animate-fade-in pb-10">
      
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">{t.title}</h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">{t.description}</p>
      </div>

      {/* Notifications Section */}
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
