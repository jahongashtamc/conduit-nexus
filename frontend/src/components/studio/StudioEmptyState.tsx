'use client';

import React from 'react';

interface StudioEmptyStateProps {
  title: string;
  subtitle?: string;
  icon?: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
}

export const StudioEmptyState: React.FC<StudioEmptyStateProps> = ({
  title,
  subtitle,
  icon,
  action,
  className = '',
}) => {
  return (
    <div
      className={`flex flex-col items-center justify-center gap-3 p-12 text-center text-slate-400 ${className}`}
    >
      {icon && (
        <div
          className="flex items-center justify-center w-16 h-16 rounded-full bg-slate-800/50 border border-slate-700 mb-2"
        >
          {icon}
        </div>
      )}
      <h3 className="text-sm font-semibold text-slate-200">{title}</h3>
      {subtitle && <p className="text-xs text-slate-500 max-w-sm">{subtitle}</p>}
      {action && (
        <div className="mt-4">{action}</div>
      )}
    </div>
  );
};

StudioEmptyState.displayName = 'StudioEmptyState';
