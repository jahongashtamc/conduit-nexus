'use client';

import React from 'react';
import {
  Menu,
  Sparkles,
  ShieldAlert,
  Coins,
  Radio,
  Power,
  AlertTriangle,
  Search,
  Moon,
  Sun,
} from 'lucide-react';
import { Language } from '@/lib/translations';
import { StudioButton } from '@/components/studio/StudioButton';

interface StudioHeaderProps {
  lang: Language;
  onToggleLang: () => void;
  activeTab: string;
  onTabChange: (tab: string) => void;
  onOpenSections: () => void;
  sectionsOpen: boolean;
  wsStatus: 'connected' | 'connecting' | 'disconnected';
  onKillAll: () => void;
  onOpenCmd: () => void;
  onOpenEvolution: () => void;
  onOpenApprovals: () => void;
  onOpenResources: () => void;
  onOpenConnections: () => void;
  skillsCount?: number;
  totalCost?: number;
  hasDangerousApprovals?: boolean;
  hasMissingConnections?: boolean;
  pendingApprovalsCount?: number;
  kernelMode?: string;
  onModeChange?: (mode: string) => void;
  isDark?: boolean;
  onToggleTheme?: () => void;
  className?: string;
}

const MODES: { key: string; label: string; icon: React.ReactNode; color: string }[] = [
  { key: 'standard', label: 'STD', icon: <MoreHorizontal className="w-3 h-3" />, color: 'slate' },
  { key: 'eepx', label: 'EEPX', icon: <Sparkles className="w-3 h-3 text-emerald-400" />, color: 'emerald' },
  { key: 'super_agent', label: 'SUPER', icon: <Layers className="w-3 h-3" />, color: 'slate' },
  { key: 'deepx', label: 'DEEPX', icon: <ShieldAlert className="w-3 h-3 text-amber-400" />, color: 'amber' },
];

function MoreHorizontal({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <circle cx="12" cy="12" r="1"></circle>
      <circle cx="19" cy="12" r="1"></circle>
      <circle cx="5" cy="12" r="1"></circle>
    </svg>
  );
}

export const StudioHeader: React.FC<StudioHeaderProps> = ({
  lang,
  onToggleLang,
  activeTab,
  onTabChange,
  onOpenSections,
  sectionsOpen,
  wsStatus,
  onKillAll,
  onOpenCmd,
  onOpenEvolution,
  onOpenApprovals,
  onOpenResources,
  onOpenConnections,
  skillsCount = 0,
  totalCost = 0,
  hasDangerousApprovals = false,
  hasMissingConnections = false,
  pendingApprovalsCount = 0,
  kernelMode = 'standard',
  onModeChange,
  isDark = true,
  onToggleTheme,
  className = '',
}) => {
  const statusColors: Record<string, string> = {
    connected: 'text-emerald-400',
    connecting: 'text-amber-400 animate-pulse',
    disconnected: 'text-rose-500',
  };

  return (
    <header
      className={`h-14 bg-[#111720] border-b border-white/10 flex items-center justify-between px-3 gap-2 select-none text-xs text-zinc-300 z-50 sticky top-0 shrink-0 ${className}`}
    >
      {/* Left: sections menu + brand */}
      <div className="flex items-center space-x-3">
        <StudioButton
          variant="ghost"
          size="sm"
          onClick={onOpenSections}
          aria-label={lang === 'uz' ? "Bo'limlar menyusi" : 'Sections menu'}
          aria-expanded={sectionsOpen}
          className="w-7 h-7"
        >
          <Menu className="w-4 h-4" />
        </StudioButton>
        <StudioButton
          variant="ghost"
          size="sm"
          onClick={() => onTabChange && onTabChange('workstation')}
          className="flex items-center space-x-1.5"
          title="Workstation"
        >
          <div className="flex items-center space-x-1">
            <span className="font-bold tracking-tight text-xs">NEXUS</span>
            <span className="text-[10px] font-mono uppercase px-1 py-0.5 rounded bg-slate-500/10 text-slate-300 border border-slate-500/30">
              AI STUDIO
            </span>
          </div>
        </StudioButton>
        <div className="h-4 w-px bg-white/10 hidden sm:block" />

        {/* Mode switcher */}
        <div className="flex items-center p-0.5 rounded-lg bg-slate-900 border border-white/10 text-[10px] font-mono shrink-0">
          {MODES.map((mode) => {
            const isActive = kernelMode === mode.key;
            const colorMap: Record<string, string> = {
              slate: 'text-slate-300 hover:text-white',
              emerald: 'text-emerald-300 hover:text-emerald-200',
              amber: 'text-amber-300 hover:text-amber-200',
            };
            return (
              <StudioButton
                key={mode.key}
                variant="ghost"
                size="sm"
                onClick={() => onModeChange && onModeChange(mode.key)}
                className={`flex items-center space-x-1 px-2 py-1 rounded transition ${
                  isActive
                    ? `bg-${mode.color}-600 text-white font-bold shadow-sm`
                    : `${colorMap[mode.color]}`
                }`}
                title={mode.label}
              >
                {mode.icon}
                <span>{mode.label}</span>
              </StudioButton>
            );
          })}
        </div>

        {/* DeepX hint */}
        {kernelMode === 'deepx' && (
          <span className="text-[10px] text-amber-300/90 border border-amber-500/30 bg-amber-500/10 rounded px-1.5 py-1 max-w-[210px] shrink-0">
            {lang === 'uz' ? 'Aniq agent chetlab o‘tadi' : 'Explicit agent bypasses'}
          </span>
        )}
      </div>

      {/* Center: command palette */}
      <div className="hidden xl:flex items-center justify-center flex-1 max-w-xs mx-2 min-w-0">
        <StudioButton
          variant="ghost"
          size="sm"
          onClick={onOpenCmd}
          className="w-full flex items-center justify-between px-3 py-1"
          title="Command palette (Ctrl+K)"
        >
          <div className="flex items-center space-x-2">
            <Search className="w-3.5 h-3.5 text-blue-400" />
            <span>{lang === 'uz' ? 'Qidirish...' : 'Search...'}</span>
          </div>
          <kbd className="px-1.5 py-1 rounded bg-slate-800 text-[10px] font-mono text-slate-400 border border-white/5">
            Ctrl+K
          </kbd>
        </StudioButton>
      </div>

      {/* Right: alerts, WS, kill all, theme, language, window controls */}
      <div className="flex items-center space-x-2 sm:space-x-2.5">
        {pendingApprovalsCount > 0 && (
          <span className="flex items-center space-x-1 px-2 py-1 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/40 text-[10px] font-bold animate-pulse">
            <AlertTriangle className="w-3 h-3 text-amber-400" />
            <span>{pendingApprovalsCount}</span>
          </span>
        )}
        <div className="flex items-center space-x-1 px-2 py-1 rounded-md bg-slate-900/80 border border-white/[0.06] text-[10px] font-mono">
          <span
            className={`w-2 h-2 rounded-full ${statusColors[wsStatus]}`}
          />
          <span className="text-slate-400 hidden xl:inline">
            {wsStatus === 'connected' ? 'LIVE' : 'SYNCING'}
          </span>
        </div>
        <StudioButton
          variant="danger"
          size="sm"
          onClick={onKillAll}
          className="flex items-center space-x-1 px-2 py-1"
          title="Kill All"
        >
          <Power className="w-3 h-3" />
          <span className="hidden md:inline">{lang === 'uz' ? 'To‘xtatish' : 'Kill All'}</span>
        </StudioButton>
        {onToggleTheme && (
          <StudioButton
            variant="ghost"
            size="sm"
            onClick={onToggleTheme}
            className="w-7 h-7"
            title={isDark ? 'Light theme' : 'Dark theme'}
          >
            {isDark ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
          </StudioButton>
        )}
        <StudioButton
          variant="ghost"
          size="sm"
          onClick={onToggleLang}
          className="px-2 py-1 rounded-md text-[10px] font-bold font-mono"
          title="Change language"
        >
          {lang.toUpperCase()}
        </StudioButton>
        <div className="h-4 w-px bg-white/10" />
        <div className="flex items-center space-x-0.5">
          <StudioButton
            variant="ghost"
            size="sm"
            className="w-6 h-6"
            title="Minimize"
          >
            <MinusIcon className="w-3 h-3" />
          </StudioButton>
          <StudioButton
            variant="ghost"
            size="sm"
            className="w-6 h-6"
            title="Maximize (F11)"
          >
            <MaximizeIcon className="w-2.5 h-2.5" />
          </StudioButton>
          <StudioButton
            variant="danger"
            size="sm"
            className="w-6 h-6"
            title="Close"
          >
            <Power className="w-3 h-3" />
          </StudioButton>
        </div>
      </div>
    </header>
  );
};

function MinusIcon({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <line x1="5" y1="12" x2="19" y2="12"></line>
    </svg>
  );
}

function MaximizeIcon({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <path d="M8 3H5a2 2 0 00-2 2v3m18 6V5a2 2 0 00-2-2H5m0 0v16m18-16v3a2 2 0 01-2 2h-3"></path>
    </svg>
  );
}

function Layers({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <polygon points="12 2 2 7 12 12 22 7 12 2"></polygon>
      <polyline points="2 17 12 22 22 17"></polyline>
      <polyline points="2 17 12 12 22 17"></polyline>
    </svg>
  );
}

StudioHeader.displayName = 'StudioHeader';
