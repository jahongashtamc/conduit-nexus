'use client';

import React from 'react';

interface StudioLayoutProps {
  children: React.ReactNode;
  header?: React.ReactNode;
  footer?: React.ReactNode;
  className?: string;
}

export const StudioLayout: React.FC<StudioLayoutProps> = ({
  children,
  header,
  footer,
  className = '',
}) => {
  return (
    <div className={`flex flex-col w-screen h-screen overflow-hidden ${className}`}>
      {header && <header className="shrink-0 z-40">{header}</header>}
      <main className="flex-1 min-h-0 overflow-hidden relative">{children}</main>
      {footer && <footer className="shrink-0 z-40">{footer}</footer>}
    </div>
  );
};

StudioLayout.displayName = 'StudioLayout';
