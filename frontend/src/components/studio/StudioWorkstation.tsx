'use client';

import React from 'react';
import { Maximize2, Minimize2, MoreHorizontal } from 'lucide-react';
import { StudioButton } from '@/components/studio/StudioButton';

interface StudioWorkstationProps {
  leftPanel: React.ReactNode;
  centerPanel: React.ReactNode;
  rightPanel: React.ReactNode;
  leftWidth?: number;
  rightWidth?: number;
  leftCollapsed?: boolean;
  onLeftResize?: (dx: number) => void;
  onRightResize?: (dx: number) => void;
  onToggleLeftCollapsed?: () => void;
  className?: string;
}

export const StudioWorkstation: React.FC<StudioWorkstationProps> = ({
  leftPanel,
  centerPanel,
  rightPanel,
  leftWidth = 232,
  rightWidth = 420,
  leftCollapsed = false,
  onLeftResize,
  onRightResize,
  onToggleLeftCollapsed,
  className = '',
}) => {
  const beginDrag = (
    event: React.PointerEvent<HTMLDivElement>,
    onMove: (dx: number) => void
  ) => {
    event.preventDefault();
    const startX = event.clientX;
    try {
      event.currentTarget.setPointerCapture(event.pointerId);
    } catch {}
    const move = (e: PointerEvent) => onMove(e.clientX - startX);
    const up = (e: PointerEvent) => {
      document.removeEventListener('pointermove', move);
      document.removeEventListener('pointerup', up);
      document.removeEventListener('pointercancel', up);
      try {
        event.currentTarget.releasePointerCapture(e.pointerId);
      } catch {}
    };
    document.addEventListener('pointermove', move);
    document.addEventListener('pointerup', up);
    document.addEventListener('pointercancel', up);
  };

  return (
    <div
      className={`flex-1 flex overflow-hidden w-full h-full gap-1.5 p-1.5 ${className}`}
    >
      {/* Chap ustun — ChatSidebar + dvigatel tanlagichi */}
      <div
        className="relative flex flex-col border-r border-white/10 shrink-0 bg-[#0a0e1a]/70 backdrop-blur-md"
        style={{ width: leftCollapsed ? 56 : leftWidth }}
        data-testid="chat-sidebar"
        data-collapsed={leftCollapsed ? '1' : '0'}
      >
        {leftPanel}
        <div
          role="separator"
          aria-orientation="vertical"
          aria-label={
            leftCollapsed
              ? 'Kengaytirish'
              : 'Chap panel kengligini o‘zgartirish'
          }
          onPointerDown={onLeftResize ? (e) => beginDrag(e, onLeftResize) : undefined}
          className="absolute right-0 top-0 h-full w-1 cursor-col-resize hover:bg-sky-400/30 z-20"
        />
        {leftCollapsed && (
          <StudioButton
            variant="ghost"
            size="sm"
            onClick={onToggleLeftCollapsed}
            className="absolute bottom-1.5 right-1.5"
            title="Chap panelni kengaytirish"
          >
            <Minimize2 className="w-3 h-3" />
          </StudioButton>
        )}
      </div>

      {/* Markaziy ustun — brauzer/tafsilotlar + 3D ko'rinish doki */}
      <div className="flex-1 min-w-0 flex flex-col border-r border-white/10 bg-[#0a0e1a]/70 backdrop-blur-md">
        {centerPanel}
      </div>

      {/* O'ng ustun — Chat | Terminal tablari */}
      <div
        className="relative flex flex-col shrink-0 bg-[#0a0e1a]/70 backdrop-blur-md"
        style={{ width: rightWidth }}
        data-testid="right-panel"
      >
        <div
          role="separator"
          aria-orientation="vertical"
          aria-label="O'ng panel kengligini o'zgartirish"
          onPointerDown={onRightResize ? (e) => beginDrag(e, onRightResize) : undefined}
          className="absolute left-0 top-0 h-full w-1 cursor-col-resize hover:bg-sky-400/30 z-20"
        />
        <Maximize2 className="absolute top-1.5 right-1.5 w-3 h-3 text-slate-400 cursor-pointer hover:text-white transition" />
        <div className="h-10 shrink-0 px-2 flex items-center justify-between gap-2 border-b border-white/10 bg-[#111720]">
          <div
            role="tablist"
            aria-label="O'ng panel tablari"
            className="flex items-center gap-0.5 bg-slate-950 p-0.5 rounded-lg border border-white/5 text-[11px]"
          >
            <button
              role="tab"
              aria-selected="true"
              onClick={() => {}}
              className="px-2.5 py-1 rounded-md transition font-medium flex items-center gap-1.5 bg-slate-600 text-white shadow-sm"
            >
              <MoreHorizontal className="w-10 h-10" />
              <span>Chat</span>
            </button>
          </div>
          <span className="text-[10px] font-mono text-slate-500 pr-1">Ctrl+`</span>
        </div>
        <div className="flex-1 min-h-0 flex flex-col overflow-hidden">
          {rightPanel}
        </div>
      </div>
    </div>
  );
};

StudioWorkstation.displayName = 'StudioWorkstation';
