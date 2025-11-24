import React from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Activity, AlertTriangle, X, Settings, Users, BookOpen } from 'lucide-react';
import { Language } from '../types';
import { TRANSLATIONS } from '../constants';

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
  language: Language;
}

const Sidebar: React.FC<SidebarProps> = ({ isOpen, onClose, language }) => {
  const t = TRANSLATIONS[language].sidebar;

  const activeClass = "bg-ocp-green text-white shadow-md";
  const inactiveClass = "text-slate-600 dark:text-gray-400 hover:bg-slate-100 dark:hover:bg-white/10 dark:hover:text-white";

  return (
    <aside
      className={`
        fixed top-0 left-0 z-50 h-full w-64 transition-transform duration-300 ease-in-out
        md:top-0 md:left-0 md:h-screen md:rounded-none
        bg-white dark:bg-[#1a2035]
        border-r border-slate-200 dark:border-slate-700
        shadow-2xl md:shadow-none
        flex flex-col
        ${isOpen ? 'translate-x-0' : '-translate-x-full'} md:translate-x-0
      `}
    >
      {/* Brand Header */}
      <div className="py-6 px-2 border-b border-slate-100 dark:border-slate-700/50 shrink-0 bg-white dark:bg-[#1a2035] relative flex flex-col items-center justify-center">
        
        {/* Mobile Close Button */}
        <button 
          onClick={onClose} 
          className="md:hidden absolute top-2 right-2 text-slate-400 hover:text-slate-600 p-2"
        >
          <X size={24} />
        </button>

        <NavLink to="/" onClick={onClose} className="flex flex-col items-center w-full group">
          {/* Logo Image - Removed bottom margin */}
          <img 
            src="/logo.png" 
            alt="OCP AURA Logo" 
            className="w-full max-w-[200px] h-auto object-contain mb-0" 
          />
          
          {/* Slogan - Single line, No Pink, Tighter spacing (-mt-1) */}
          <div className="text-center leading-none whitespace-nowrap -mt-1">
            <p className="text-[10px] font-bold text-slate-500 dark:text-slate-400 tracking-tight">
              Anomaly Understanding & Risk Assessment
            </p>
          </div>
        </NavLink>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 px-4 py-6 space-y-1.5 overflow-y-auto">
        
        <div className="px-4 mb-2 text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
          {t.mainMenu}
        </div>

        <NavLink 
          to="/" 
          onClick={onClose}
          className={({ isActive }) => `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${isActive ? activeClass : inactiveClass}`}
        >
          <LayoutDashboard size={18} />
          <span>{t.dashboard}</span>
        </NavLink>

        <NavLink 
          to="/timeline" 
          onClick={onClose}
          className={({ isActive }) => `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${isActive ? activeClass : inactiveClass}`}
        >
          <Activity size={18} />
          <span>{t.digitalTwin}</span>
        </NavLink>
        
        <NavLink 
          to="/alerts" 
          onClick={onClose}
          className={({ isActive }) => `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${isActive ? activeClass : inactiveClass}`}
        >
          <AlertTriangle size={18} />
          <span>{t.alerts}</span>
        </NavLink>

        <div className="px-4 mt-8 mb-2 text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
          {t.management}
        </div>

        <NavLink 
          to="/hr" 
          onClick={onClose}
          className={({ isActive }) => `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${isActive ? activeClass : inactiveClass}`}
        >
          <Users size={18} />
          <span>{t.technicians}</span>
        </NavLink>

        <NavLink 
          to="/settings" 
          onClick={onClose}
          className={({ isActive }) => `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${isActive ? activeClass : inactiveClass}`}
        >
          <Settings size={18} />
          <span>{t.settings}</span>
        </NavLink>

      </nav>

      {/* Bottom Pinned Section */}
      <div className="p-4 border-t border-slate-100 dark:border-slate-700/50 bg-slate-50/50 dark:bg-white/5">
        <NavLink 
          to="/guide" 
          onClick={onClose}
          className={({ isActive }) => `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${isActive ? activeClass : inactiveClass}`}
        >
          <BookOpen size={18} />
          <span>{t.guide}</span>
        </NavLink>
      </div>

    </aside>
  );
};

export default Sidebar;