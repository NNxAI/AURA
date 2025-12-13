
import React from 'react';
import { Eye, Cpu, Wrench, BookOpen, Activity, ArrowRight, HelpCircle } from 'lucide-react';
import { Language } from '../types';
import { TRANSLATIONS } from '../constants';

interface GuideProps {
  language: Language;
}

const Guide: React.FC<GuideProps> = ({ language }) => {
  const t = TRANSLATIONS[language].guide;
  const common = TRANSLATIONS[language].common;

  return (
    <div className="max-w-5xl mx-auto space-y-8 animate-fade-in pb-12">

      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight flex items-center gap-3">
          <BookOpen className="text-ocp-green" size={28} />
          {t.title}
        </h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1 max-w-2xl">
          {t.subtitle}
        </p>
      </div>

      {/* Guide Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">

        {/* Card 1: Monitor */}
        <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm border border-slate-200 dark:border-slate-700 overflow-hidden group hover:shadow-md transition-all duration-300">
          <div className="h-1 bg-ocp-green w-full"></div>
          <div className="p-6">
            <div className="w-12 h-12 bg-green-50 dark:bg-green-900/20 rounded-lg flex items-center justify-center text-ocp-green mb-4 group-hover:scale-110 transition-transform">
              <Eye size={24} />
            </div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-white mb-2">{t.cards.monitor.title}</h3>
            <p className="text-slate-500 dark:text-slate-400 text-sm leading-relaxed mb-4">
              {t.cards.monitor.desc}
            </p>
            <div className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center gap-2">
              <Activity size={12} /> Live Telemetry
            </div>
          </div>
        </div>

        {/* Card 2: AI Diagnostics */}
        <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm border border-slate-200 dark:border-slate-700 overflow-hidden group hover:shadow-md transition-all duration-300">
          <div className="h-1 bg-ocp-gold w-full"></div>
          <div className="p-6">
            <div className="w-12 h-12 bg-amber-50 dark:bg-amber-900/20 rounded-lg flex items-center justify-center text-ocp-gold mb-4 group-hover:scale-110 transition-transform">
              <Cpu size={24} />
            </div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-white mb-2">{t.cards.diagnostics.title}</h3>
            <p className="text-slate-500 dark:text-slate-400 text-sm leading-relaxed mb-4">
              {t.cards.diagnostics.desc}
            </p>
            <div className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center gap-2">
              <Activity size={12} /> Predictive Models
            </div>
          </div>
        </div>

        {/* Card 3: Action */}
        <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm border border-slate-200 dark:border-slate-700 overflow-hidden group hover:shadow-md transition-all duration-300">
          <div className="h-1 bg-blue-500 w-full"></div>
          <div className="p-6">
            <div className="w-12 h-12 bg-blue-50 dark:bg-blue-900/20 rounded-lg flex items-center justify-center text-blue-500 mb-4 group-hover:scale-110 transition-transform">
              <Wrench size={24} />
            </div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-white mb-2">{t.cards.action.title}</h3>
            <p className="text-slate-500 dark:text-slate-400 text-sm leading-relaxed mb-4">
              {t.cards.action.desc}
            </p>
            <div className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center gap-2">
              <Activity size={12} /> Work Orders
            </div>
          </div>
        </div>

      </div>

      {/* Detailed Workflow Section */}
      <div className="bg-slate-50 dark:bg-white/5 rounded-2xl p-8 border border-slate-200 dark:border-slate-700/50">
        <h2 className="text-xl font-bold text-slate-900 dark:text-white mb-6">{t.workflow.title}</h2>

        <div className="space-y-6">
          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 rounded-full bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 flex items-center justify-center font-bold text-slate-700 dark:text-white shadow-sm">
              1
            </div>
            <div>
              <h4 className="font-bold text-slate-900 dark:text-white">{t.workflow.step1.title}</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                {t.workflow.step1.desc}
              </p>
            </div>
          </div>

          <div className="hidden md:block w-px h-6 bg-slate-300 dark:bg-slate-600 ml-4"></div>

          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 rounded-full bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 flex items-center justify-center font-bold text-slate-700 dark:text-white shadow-sm">
              2
            </div>
            <div>
              <h4 className="font-bold text-slate-900 dark:text-white">{t.workflow.step2.title}</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                {t.workflow.step2.desc}
              </p>
            </div>
          </div>

          <div className="hidden md:block w-px h-6 bg-slate-300 dark:bg-slate-600 ml-4"></div>

          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 rounded-full bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 flex items-center justify-center font-bold text-slate-700 dark:text-white shadow-sm">
              3
            </div>
            <div>
              <h4 className="font-bold text-slate-900 dark:text-white">{t.workflow.step3.title}</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                {t.workflow.step3.desc}
              </p>
            </div>
          </div>
        </div>

      </div>

      {/* Excel Format Guide */}
      <div id="excel-format" className="bg-white dark:bg-ocp-cardDark rounded-2xl p-8 border border-slate-200 dark:border-slate-700 shadow-sm">
        <h2 className="text-xl font-bold text-slate-900 dark:text-white mb-4">{t.excelGuide.title}</h2>
        <p className="text-slate-600 dark:text-slate-400 mb-4">
          {t.excelGuide.desc}
        </p>
        <div className="bg-slate-100 dark:bg-slate-800 p-4 rounded-lg font-mono text-sm text-slate-700 dark:text-slate-300 mb-4">
          {t.excelGuide.format}
        </div>
        <div className="space-y-2 text-sm">
          <p className="text-slate-500 dark:text-slate-400">
            <span className="font-bold text-slate-700 dark:text-slate-300">Example:</span> {t.excelGuide.example}
          </p>
          <p className="text-slate-500 dark:text-slate-400">
            <span className="font-bold text-slate-700 dark:text-slate-300">Example:</span> {t.excelGuide.example}
          </p>
        </div>
      </div>

      {/* Help Footer */}
      <div className="flex flex-col sm:flex-row items-center justify-between bg-ocp-green text-white p-6 rounded-xl shadow-lg">
        <div>
          <h3 className="font-bold text-lg flex items-center gap-2"><HelpCircle size={20} /> Need technical support?</h3>
          <p className="text-green-100 text-sm opacity-90 mt-1">Contact the OCP IT Helpdesk for system issues.</p>
        </div>
        <button className="mt-4 sm:mt-0 px-6 py-2.5 bg-white text-ocp-green font-bold rounded-lg hover:bg-green-50 transition-colors shadow-sm flex items-center gap-2">
          {common.support} <ArrowRight size={16} />
        </button>
      </div>

    </div>
  );
};

export default Guide;
