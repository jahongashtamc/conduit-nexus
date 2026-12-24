'use client';

import React from 'react';
import { Menu } from 'lucide-react';
import { Language } from '@/lib/translations';
import { StudioLayout } from '@/components/studio/StudioLayout';
import { StudioHeader } from '@/components/studio/StudioHeader';
import { StudioWorkstation } from '@/components/studio/StudioWorkstation';
import { StudioTabs } from '@/components/studio/StudioTabs';

interface StudioShellProps {
  children: React.ReactNode;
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

/**
 * StudioShell — Conduit studio interfeysining quyidagi qismi.
 *
 * Quyidagi komponentlarni birlashtiradi:
 *   StudioLayout — 3-ustonli ish stoli (header + main + footer)
 *   StudioHeader — yuqori panel (brend, rejim switcher, WS holati, kill all, til, oynalar)
 *   StudioWorkstation — chap/markaz/o'ng ustunlar (Chat | Terminal)
 *
 * Barcha oddiy HTML/React o'sharlar `children` orqali yuboriladi.
 */
export const StudioShell: React.FC<StudioShellProps> = ({
  children,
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
  // Seksiyalar menyusi (Alt+1..9 bilan ham ochiladi)
  const sectionItems = [
    { key: 'evolution', label: lang === 'uz' ? 'Evolyutsiya' : 'Evolution', icon: <Menu className="w-4 h-4" /> },
    { key: 'workstation', label: lang === 'uz' ? 'Studiya' : 'Studio', icon: <Menu className="w-4 h-4" /> },
    { key: 'agents', label: lang === 'uz' ? 'Agentlar' : 'Agents', icon: <Menu className="w-4 h-4" /> },
    { key: 'network', label: lang === 'uz' ? 'Tarmog‘i' : 'Network', icon: <Menu className="w-4 h-4" /> },
    { key: 'brain', label: lang === 'uz' ? 'Miya' : 'Brain', icon: <Menu className="w-4 h-4" /> },
    { key: 'memory', label: lang === 'uz' ? 'Xotira' : 'Memory', icon: <Menu className="w-4 h-4" /> },
    { key: 'gallery', label: lang === 'uz' ? 'Artefakt' : 'Artifacts', icon: <Menu className="w-4 h-4" /> },
    { key: 'apps', label: lang === 'uz' ? 'Ilovalar' : 'Apps', icon: <Menu className="w-4 h-4" /> },
    { key: 'projects', label: lang === 'uz' ? 'Loyihalar' : 'Projects', icon: <Menu className="w-4 h-4" /> },
    { key: 'sites', label: lang === 'uz' ? 'Saytlar' : 'Sites', icon: <Menu className="w-4 h-4" /> },
    { key: 'operator', label: lang === 'uz' ? 'Operator' : 'Operator', icon: <Menu className="w-4 h-4" /> },
    { key: 'metrics', label: lang === 'uz' ? 'Ko‘rsatkichlar' : 'Metrics', icon: <Menu className="w-4 h-4" /> },
    { key: 'models', label: lang === 'uz' ? 'Modellar' : 'Models', icon: <Menu className="w-4 h-4" /> },
  ];

  return (
    <StudioLayout className={className}>
      {/* 1. Yuqori panel */}
      <StudioHeader
        lang={lang}
        onToggleLang={onToggleLang}
        activeTab={activeTab}
        onTabChange={onTabChange}
        onOpenSections={onOpenSections}
        sectionsOpen={sectionsOpen}
        wsStatus={wsStatus}
        onKillAll={onKillAll}
        onOpenCmd={onOpenCmd}
        onOpenEvolution={onOpenEvolution}
        onOpenApprovals={onOpenApprovals}
        onOpenResources={onOpenResources}
        onOpenConnections={onOpenConnections}
        skillsCount={skillsCount}
        totalCost={totalCost}
        hasDangerousApprovals={hasDangerousApprovals}
        hasMissingConnections={hasMissingConnections}
        pendingApprovalsCount={pendingApprovalsCount}
        kernelMode={kernelMode}
        onModeChange={onModeChange}
        isDark={isDark}
        onToggleTheme={onToggleTheme}
      />

      {/* 2. ≡ Bo'limlar menyusi (yuqori chap)} */}
      {sectionsOpen && (
        <>
          <div
            role="presentation"
            onClick={() => onOpenSections()}
            className="fixed inset-0 z-[55] bg-black/40"
          />
          <nav
            aria-label="Bo'limlar menyusi"
            className="fixed left-3 top-[58px] z-[60] w-64 rounded-xl border border-white/15 bg-[#0f141d] shadow-2xl p-1.5"
          >
            <div className="flex flex-col gap-0.5">
              {sectionItems.map((item) => {
                const isActive = activeTab === item.key;
                return (
                  <button
                    key={item.key}
                    onClick={() => {
                      onTabChange(item.key);
                      onOpenSections();
                    }}
                    aria-pressed={isActive}
                    aria-current={isActive ? 'page' : undefined}
                    className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium text-left transition-all ${
                      isActive
                        ? 'bg-blue-600/10 text-blue-400 border border-blue-500/50'
                        : 'bg-transparent text-slate-300 hover:text-white hover:bg-white/[0.06] border-transparent'
                    }`}
                  >
                    {item.icon}
                    <span className="flex-1">{item.label}</span>
                    {isActive && <span className="text-emerald-300">✓</span>}
                  </button>
                );
              })}
            </div>
            <div className="mt-1.5 px-3 py-1.5 border-t border-white/10 text-[10px] text-slate-500">
              {lang === 'uz' ? 'Esc — yopish' : 'Esc — close'}
            </div>
          </nav>
        </>
      )}

      {/* 3. Ish stoli — 3-ustonli layout */}
      <div className="flex-1 min-h-0 flex flex-col">
        {children}
      </div>
    </StudioLayout>
  );
};

export { StudioHeader } from '@/components/studio/StudioHeader';
export { StudioButton } from '@/components/studio/StudioButton';
export { StudioCard } from '@/components/studio/StudioCard';
export { StudioTabs } from '@/components/studio/StudioTabs';
export { StudioEmptyState } from '@/components/studio/StudioEmptyState';
export { StudioLayout } from '@/components/studio/StudioLayout';
export { StudioWorkstation } from '@/components/studio/StudioWorkstation';
