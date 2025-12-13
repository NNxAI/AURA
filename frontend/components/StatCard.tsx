import React, { ReactNode } from 'react';

interface StatCardProps {
  icon: ReactNode;
  iconColor: string; // Tailwind gradient classes e.g., "from-blue-600 to-blue-400"
  title: string;
  value: string | number;
  footer?: ReactNode;
}

const StatCard: React.FC<StatCardProps> = ({ icon, iconColor, title, value, footer }) => {
  return (
    <div className="relative flex flex-col min-w-0 break-words bg-white dark:bg-ocp-cardDark shadow-xl dark:shadow-dark-xl rounded-xl bg-clip-border mt-6">
      <div className={`absolute -top-6 left-4 p-4 text-center rounded-xl shadow-lg bg-gradient-to-tr text-white flex items-center justify-center ${iconColor}`}
           style={{ width: '64px', height: '64px' }}>
        {icon}
      </div>
      <div className="p-4 text-right pt-4">
        <p className="text-sm font-light leading-normal text-gray-500 dark:text-gray-400">{title}</p>
        <h4 className="mb-2 text-2xl font-bold tracking-tight text-gray-900 dark:text-white">{value}</h4>
      </div>
      {footer && (
        <div className="p-4 border-t border-gray-100 dark:border-gray-700 px-4 py-3">
          {footer}
        </div>
      )}
    </div>
  );
};

export default StatCard;