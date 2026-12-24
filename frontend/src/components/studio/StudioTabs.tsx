'use client';

import React from 'react';

interface StudioTabItem {
  key: string;
  label: string;
  icon?: React.ReactNode;
  badge?: number | string;
}

interface StudioTabsProps {
  items: StudioTabItem[];
  activeKey: string;
  onChange: (key: string) => void;
  className?: string;
  orientation?: 'horizontal' | 'vertical';
}

export const StudioTabs: React.FC<StudioTabsProps> = ({
  items,
  activeKey,
  onChange,
  className = '',
  orientation = 'horizontal',
}) => {
  const baseStyles =
    'flex items-center gap-1 px-1 rounded-lg border border-border-subtle bg-surface-1';
  const horizontalStyles = 'flex-row';
  const verticalStyles = 'flex-col';

  return (
    <div
      className={`${baseStyles} ${
        orientation === 'horizontal' ? horizontalStyles : verticalStyles
      } ${className}`}
    >
      {items.map((item) => {
        const isActive = activeKey === item.key;
        return (
          <button
            key={item.key}
            onClick={() => onChange(item.key)}
            aria-pressed={isActive}
            aria-current={isActive ? 'page' : undefined}
            className={`flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
              isActive
                ? 'bg-blue-600/10 text-blue-400 border border-blue-500/50'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
            }`}
          >
            {item.icon && <span className="w-4 h-4">{item.icon}</span>}
            <span className="leading-none">{item.label}</span>
            {item.badge && (
              <span className="ml-1 px-1.5 py-0.5 rounded text-[10px] font-bold bg-blue-600 text-white">
                {item.badge}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
};

StudioTabs.displayName = 'StudioTabs';
