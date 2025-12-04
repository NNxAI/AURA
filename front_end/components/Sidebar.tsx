import React from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Activity, AlertTriangle, X, Users, BookOpen, History } from 'lucide-react';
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
      {/* Brand Header - Taller (h-24) for better balance */}
      <div className="h-24 flex items-center justify-center border-b border-slate-100 dark:border-slate-700/50 shrink-0 bg-white dark:bg-[#1a2035] relative">
        
        {/* Mobile Close Button */}
        <button 
          onClick={onClose} 
          className="md:hidden absolute top-1/2 -translate-y-1/2 right-4 text-slate-400 hover:text-slate-600 p-1"
        >
          <X size={24} />
        </button>

        <NavLink to="/" onClick={onClose} className="block w-full px-8 flex items-center justify-center h-full">
          {/* Logo Image - Added 'mt-4' to push it down significantly */}
          <img 
            src="/logo.png" 
            alt="OCP AURA Logo" 
            className="w-auto h-auto max-h-14 max-w-full object-contain mt-4" 
          />
        </NavLink>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 px-4 py-6 space-y-1.5 overflow-y-auto">
        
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

        <NavLink 
          to="/hr" 
          onClick={onClose}
          className={({ isActive }) => `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${isActive ? activeClass : inactiveClass}`}
        >
          <Users size={18} />
          <span>{t.technicians}</span>
        </NavLink>

        <NavLink 
          to="/breakdown-history" 
          onClick={onClose}
          className={({ isActive }) => `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${isActive ? activeClass : inactiveClass}`}
        >
          <History size={18} />
          <span>{t.breakdownHistory}</span>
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