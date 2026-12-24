'use client';

import React from 'react';

interface StudioCardProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'elevated' | 'outlined';
  padding?: 'none' | 'sm' | 'md' | 'lg';
  header?: React.ReactNode;
  footer?: React.ReactNode;
}

export const StudioCard: React.FC<StudioCardProps> = ({
  variant = 'default',
  padding = 'md',
  header,
  footer,
  className = '',
  children,
  ...props
}) => {
  const variants: Record<string, string> = {
    default: 'bg-surface-1 border border-border-subtle',
    elevated:
      'bg-surface-1 border border-border-subtle shadow-sm hover:shadow-md transition-shadow duration-200',
    outlined: 'bg-transparent border-2 border-border-strong',
  };

  const paddings: Record<string, string> = {
    none: 'p-0',
    sm: 'p-3',
    md: 'p-5',
    lg: 'p-8',
  };

  return (
    <div
      className={`rounded-xl ${variants[variant]} ${paddings[padding]} ${className}`}
      {...props}
    >
      {header && <div className="mb-4">{header}</div>}
      {children}
      {footer && <div className="mt-4 flex items-center justify-end gap-2">{footer}</div>}
    </div>
  );
};

StudioCard.displayName = 'StudioCard';
