'use client';

import React from 'react';
import { 
  Minus, 
  Square, 
  X, 
  Power, 
  AlertTriangle,
  Search,
  Sparkles,
  Menu,

  ShieldAlert,
  Coins,
  Radio,
  Layers,
  Moon,
  Sun
} from 'lucide-react';
import { Language } from '@/lib/translations';

interface StudioTopBarProps {
  lang: Language;
  onToggleLang: () => void;
  activeTab?: 'evolution' | 'workstation' | 'agents' | 'brain' | 'memory' | 'apps' | 'gallery' | 'network' | 'projects' | 'sites' | 'operator' | 'metrics' | 'models';
  onTabChange?: (tab: 'evolution' | 'workstation' | 'agents' | 'brain' | 'memory' | 'apps' | 'gallery' | 'network' | 'projects' | 'sites' | 'operator' | 'metrics' | 'models') => void;
  /** Bo'limlar menyusini ochish (chapdagi ≡ tugmasi). */
  onOpenSections?: () => void;
  /** ≡ menyusi ochiqmi (aria-expanded uchun). */
  sectionsOpen?: boolean;
  wsStatus: 'connected' | 'connecting' | 'disconnected';
  onKillAll: () => void;
  onOpenCmd: () => void;
  onOpenEvolution?: () => void;
  onOpenApprovals?: () => void;
  onOpenResources?: () => void;
  onOpenConnections?: () => void;
  skillsCount?: number;
  totalCost?: number;
  hasDangerousApprovals?: boolean;
  hasMissingConnections?: boolean;
  pendingApprovalsCount?: number;
  kernelMode?: string;
  onModeChange?: (mode: string) => void;
  showDetails?: boolean;
  onToggleDetails?: () => void;
  onMinimize?: () => void;
  onMaximize?: () => void;
  onClose?: () => void;
  isDark?: boolean;
  onToggleTheme?: () => void;
}

export const StudioTopBar: React.FC<StudioTopBarProps> = ({
  lang,
  onToggleLang,
  activeTab = 'workstation',
  onTabChange,
  onOpenSections,
  sectionsOpen = false,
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

  onMinimize,
  onMaximize,
  onClose,
  isDark = true,
  onToggleTheme
}) => {

  const handleWindowAction = (action: 'min' | 'max' | 'close') => {
    if (action === 'min' && onMinimize) onMinimize();
    else if (action === 'max' && onMaximize) onMaximize();
    else if (action === 'close' && onClose) onClose();
    else {
      if (action === 'max') {
        if (!document.fullscreenElement) {
          document.documentElement.requestFullscreen().catch((e) => console.warn("Nexus: so'rov xatosi", e));
        } else {
          document.exitFullscreen().catch((e) => console.warn("Nexus: so'rov xatosi", e));
        }
      } else if (action === 'close') {
        window.close();
      }
    }
  };

  return (
    <header className="h-14 bg-[#111720] border-b border-white/10 flex items-center justify-between px-3 gap-2 select-none text-xs text-zinc-300 z-50 sticky top-0 shrink-0">
      {/* Left: bo'limlar menyusi (≡) + brend */}
      <div className="flex items-center space-x-3">
        {/* NEXUS logotipi o'rnida ≡ tugmasi: barcha bo'limlarga shu yerdan
            o'tiladi. Ilgari bo'limlar faqat chap ustunda edi va to'liq ekran
            bo'limlarda navigatsiya yo'qolib qolardi. */}
        <button
          onClick={() => onOpenSections && onOpenSections()}
          aria-label={lang === 'uz' ? "Bo'limlar menyusi" : 'Sections menu'}
          aria-expanded={sectionsOpen}
          title={lang === 'uz' ? "Bo'limlar menyusi" : 'Sections menu'}
          className={`w-7 h-7 rounded-lg flex items-center justify-center border transition ${
            sectionsOpen
              ? 'bg-slate-700 border-slate-400 text-white'
              : 'bg-slate-800/90 hover:bg-slate-700 border-white/20 text-slate-200'
          }`}
        >
          <Menu className="w-4 h-4" />
        </button>
        <button
          onClick={() => onTabChange && onTabChange('workstation')}
          className="flex items-center space-x-2 group"
          title={lang === 'uz' ? 'Ish stansiyasiga qaytish' : 'Back to workstation'}
        >
          <div className="flex items-center space-x-1.5">
            <span className="font-bold tracking-tight text-xs text-gradient">NEXUS</span>
            <span className="text-[11px] font-mono uppercase px-1.5 py-0.5 rounded bg-slate-500/10 text-slate-300 border border-slate-500/30">
              AI STUDIO
            </span>
          </div>
        </button>

        {/* Separator */}
        <div className="h-4 w-px bg-white/10 hidden sm:block" />

        {/* 4 Bosqich 2 Boshqaruv Tugmalari (Evolyutsiya, Tasdiqlar, Resurs, Ulanish) */}
        <div className="flex items-center space-x-1.5">
          {/* 1. Evolyutsiya */}
          <button
            onClick={onOpenEvolution}
            className={`px-2 py-1.5 rounded-lg text-[11px] font-medium transition-all flex items-center space-x-1.5 shrink-0 border ${
              activeTab === 'evolution'
                ? 'bg-slate-950/70 text-slate-100 border-slate-500/60 shadow-sm'
                : 'bg-slate-900/90 hover:bg-slate-800 text-slate-300 hover:text-white border-white/[0.08] hover:border-slate-500/40'
            }`}
            title="Skillar, Xotira va Saboqlar"
          >
            <Sparkles className="w-3.5 h-3.5 text-slate-400" />
            <span className="hidden xl:inline">{lang === 'uz' ? 'Evolyutsiya' : 'Evolution'}</span>
            {skillsCount !== undefined && (
              <span className="px-1.5 py-0.5 rounded bg-slate-500/20 text-slate-300 text-[11px] font-mono">
                {skillsCount}
              </span>
            )}
          </button>

          {/* 2. Tasdiqlar */}
          <button
            onClick={onOpenApprovals}
            className={`px-2.5 py-1 rounded-lg text-[11px] font-medium transition-all flex items-center space-x-1.5 border ${
              hasDangerousApprovals
                ? 'bg-red-950/60 text-red-200 border-red-500/60 animate-pulse'
                : pendingApprovalsCount > 0
                ? 'bg-amber-950/40 text-amber-300 border-amber-500/40'
                : 'bg-slate-900/90 text-slate-300 border-white/[0.08] hover:bg-slate-800 hover:border-amber-500/40'
            }`}
            title="Kutilayotgan ruxsatlar navbati"
          >
            <ShieldAlert className={`w-3.5 h-3.5 ${hasDangerousApprovals ? 'text-red-400' : 'text-amber-400'}`} />
            <span className="hidden lg:inline">{lang === 'uz' ? 'Tasdiqlar' : 'Approvals'}</span>
            {pendingApprovalsCount > 0 && (
              <span
                className={`px-1.5 py-0.5 rounded text-[11px] font-bold ${
                  hasDangerousApprovals
                    ? 'bg-red-500 text-white'
                    : 'bg-amber-500/20 text-amber-300'
                }`}
              >
                {pendingApprovalsCount}
              </span>
            )}
          </button>

          {/* 3. Resurs */}
          <button
            onClick={onOpenResources}
            className="px-2 py-1.5 rounded-lg text-[11px] font-medium transition-all flex items-center space-x-1.5 bg-slate-900/90 hover:bg-slate-800 text-slate-300 hover:text-white border border-white/[0.08] hover:border-emerald-500/40 shrink-0"
            title="Tokenlar, vaqt va sarflangan pul ($)"
          >
            <Coins className="w-3.5 h-3.5 text-emerald-400" />
            <span className="hidden xl:inline">{lang === 'uz' ? 'Resurs' : 'Resource'}</span>
            <span className="text-emerald-400 font-mono text-[11px] font-bold">
              ${totalCost.toFixed(2)}
            </span>
          </button>

          {/* 4. Ulanish holati */}
          <button
            onClick={onOpenConnections}
            className="px-2 py-1.5 rounded-lg text-[11px] font-medium transition-all flex items-center space-x-1.5 bg-slate-900/90 hover:bg-slate-800 text-slate-300 hover:text-white border border-white/[0.08] hover:border-slate-500/40 shrink-0"
            title="CLI vositalari ulanish holati"
          >
            <Radio className="w-3.5 h-3.5 text-slate-400" />
            <span className="hidden xl:inline">{lang === 'uz' ? 'Ulanish holati' : 'Connections'}</span>
            <span
              className={`w-2 h-2 rounded-full ${
                hasMissingConnections ? 'bg-rose-500 animate-pulse' : 'bg-emerald-400'
              }`}
            />
          </button>
        </div>

        {/* Separator */}
        <div className="h-4 w-px bg-white/10 hidden md:block" />

        {/* KERNEL V2 MODE SWITCHER */}
        <div className="hidden lg:flex items-center p-0.5 rounded-lg bg-slate-900 border border-white/10 text-[11px] font-mono shrink-0">
          <button
            onClick={() => onModeChange && onModeChange('standard')}
            className={`px-2 py-1 rounded transition ${
              kernelMode === 'standard'
                ? 'nav-active text-white font-bold'
                : 'text-slate-400 hover:text-white'
            }`}
            title="Standart rejim: bitta subagent ijrosi"
          >
            STD
          </button>
          <button
            onClick={() => onModeChange && onModeChange('eepx')}
            className={`px-2 py-1 rounded transition flex items-center space-x-1 ${
              kernelMode === 'eepx'
                ? 'bg-emerald-600 text-white font-bold shadow-sm shadow-emerald-500/20'
                : 'text-slate-400 hover:text-emerald-300'
            }`}
            title="EEPX Rejim: Chuqur kognitiv tahlil va ikki tomonlama audit"
          >
            <Sparkles className="w-2.5 h-2.5 text-emerald-300" />
            <span>EEPX</span>
          </button>
          <button
            onClick={() => onModeChange && onModeChange('super_agent')}
            className={`px-2 py-1 rounded transition flex items-center space-x-1 ${
              kernelMode === 'super_agent'
                ? 'bg-slate-600 text-white font-bold shadow-sm shadow-slate-500/20'
                : 'text-slate-400 hover:text-slate-300'
            }`}
            title="Super Agent: avtonom ko'p subagentli swarm"
          >
            <Layers className="w-2.5 h-2.5 text-slate-300" />
            <span>SUPER</span>
          </button>
          <button
            onClick={() => onModeChange && onModeChange('deepx')}
            className={`px-2 py-1 rounded transition flex items-center space-x-1 ${
              kernelMode === 'deepx'
                ? 'bg-amber-600 text-white font-bold shadow-sm shadow-amber-500/20'
                : 'text-slate-400 hover:text-amber-300'
            }`}
            title="DEEPX Rejim: DeepSearch + Uzoq Muddat Fikrlash + Sentinel RedTeam + To'liq MVP"
          >
            <ShieldAlert className="w-2.5 h-2.5 text-amber-300" />
            <span>DEEPX</span>
          </button>
        </div>

        {/* DEEPX faqat superagent uchun: aniq agent quvurni chetlab o'tadi
            (main.py execute_task_lifecycle, DEBUG.md 42/43-bo'limlar). */}
        {kernelMode === 'deepx' && (
          <span
            role="note"
            className="hidden lg:inline text-[10px] leading-tight text-amber-300/90 border border-amber-500/30 bg-amber-500/10 rounded px-1.5 py-1 max-w-[210px] shrink-0"
            title={
              lang === 'uz'
                ? "DEEPX faqat superagent uchun. Aniq agent tanlansa, u quvurni chetlab o'tib o'z ishini bajaradi."
                : 'DEEPX applies to the superagent only. An explicit agent bypasses the pipeline.'
            }
          >
            {lang === 'uz' ? "Aniq agent chetlab o'tadi" : 'Explicit agent bypasses'}
          </span>
        )}
      </div>

      {/* Center: Command Palette Trigger */}
      <div className="hidden xl:flex items-center justify-center flex-1 max-w-xs mx-2 min-w-0">
        <button
          onClick={onOpenCmd}
          className="w-full flex items-center justify-between px-3 py-1 rounded-lg bg-slate-900/80 hover:bg-slate-900 border border-white/[0.08] hover:border-blue-500/40 text-slate-400 hover:text-slate-300 transition text-[11px] group shadow-sm"
          title="Buyruqlar paneli (Ctrl+K)"
        >
          <div className="flex items-center space-x-2">
            <Search className="w-3.5 h-3.5 text-blue-400 group-hover:scale-110 transition-transform" />
            <span>{lang === 'uz' ? 'Qidirish...' : 'Search...'}</span>
          </div>
          <kbd className="px-1.5 py-1 rounded bg-slate-800 text-[11px] font-mono text-slate-400 border border-white/5">
            Ctrl+K
          </kbd>
        </button>
      </div>

      {/* Right: Details Toggle + Approvals + Kill All + Language + WS Status + Native Window Controls */}
      <div className="flex items-center space-x-2 sm:space-x-2.5">
        {/* Approvals Alert */}
        {pendingApprovalsCount > 0 && (
          <span className="flex items-center space-x-1 px-2 py-1 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/40 text-[11px] font-bold animate-pulse">
            <AlertTriangle className="w-3 h-3 text-amber-400" />
            <span>{pendingApprovalsCount}</span>
          </span>
        )}

        {/* WebSocket Ping Dot */}
        <div className="flex items-center space-x-1.5 px-2 py-1 rounded-md bg-slate-900/80 border border-white/[0.06] text-[11px] font-mono">
          <span
            className={`w-2 h-2 rounded-full ${
              wsStatus === 'connected'
                ? 'bg-emerald-400 shadow-sm shadow-emerald-400/50'
                : wsStatus === 'connecting'
                ? 'bg-amber-400 animate-pulse'
                : 'bg-rose-500'
            }`}
          />
          <span className="text-slate-400 hidden xl:inline">
            {wsStatus === 'connected' ? 'LIVE' : 'SYNCING'}
          </span>
        </div>

        {/* Kill All Emergency Stop */}
        <button
          onClick={onKillAll}
          className="flex items-center space-x-1 px-2 py-1 rounded-md bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/20 text-[11px] font-medium transition active:scale-95"
          title="Barcha jarayonlarni to'xtatish"
        >
          <Power className="w-3 h-3" />
          <span className="hidden md:inline">{lang === 'uz' ? 'To\'xtatish' : 'Kill All'}</span>
        </button>

        {/* Theme Switch */}
        {onToggleTheme && (
          <button
            onClick={onToggleTheme}
            className="w-7 h-7 flex items-center justify-center rounded-md bg-slate-900 hover:bg-slate-800 border border-white/[0.08] text-amber-400 transition"
            title={isDark ? (lang === 'uz' ? 'Yorug‘ temaga o‘tish' : 'Switch to light theme') : (lang === 'uz' ? 'Qorong‘i temaga o‘tish' : 'Switch to dark theme')}
            aria-label={isDark ? 'Light theme' : 'Dark theme'}
          >
            {isDark ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
          </button>
        )}

        {/* Language Switch */}
        <button
          onClick={onToggleLang}
          className="px-2 py-1 rounded-md bg-slate-900 hover:bg-slate-800 text-slate-300 border border-white/[0.08] text-[11px] font-bold font-mono transition"
          title="Tilni o'zgartirish"
        >
          {lang.toUpperCase()}
        </button>

        {/* Separator */}
        <div className="h-4 w-px bg-white/10" />

        {/* Window Controls */}
        <div className="flex items-center space-x-0.5">
          <button
            onClick={() => handleWindowAction('min')}
            className="w-6 h-6 flex items-center justify-center rounded hover:bg-white/10 text-slate-400 hover:text-white transition"
            title="Kichraytirish"
            aria-label="Kichraytirish"
          >
            <Minus className="w-3 h-3" />
          </button>
          <button
            onClick={() => handleWindowAction('max')}
            className="w-6 h-6 flex items-center justify-center rounded hover:bg-white/10 text-slate-400 hover:text-white transition"
            title="Katta ekran (F11)"
            aria-label="Katta ekran"
          >
            <Square className="w-2.5 h-2.5" />
          </button>
          <button
            onClick={() => handleWindowAction('close')}
            className="w-6 h-6 flex items-center justify-center rounded hover:bg-rose-600 text-slate-400 hover:text-white transition"
            title="Yopish"
            aria-label="Yopish"
          >
            <X className="w-3 h-3" />
          </button>
        </div>
      </div>
    </header>
  );
};
