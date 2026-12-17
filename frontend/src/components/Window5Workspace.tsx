'use client';

import React, { useEffect, useState } from 'react';
import { 
  Play, 
  Plus, 
  RotateCw, 
  Layers, 
  LayoutGrid, 
  Activity, 

  FileText,
  Trash2,
  Box,
  GitBranch,
  ExternalLink

} from 'lucide-react';

interface TaskItem {
  task_id: string;
  title: string;
  prompt: string;
  target_agent: string;
  status: string;
  current_step: string;
  planner_output?: string;
  doer_output?: string;
  checker_output?: string;
  evidence?: string;
  screenshot_url?: string;
  step_durations?: {
    planner?: number;
    doer?: number;
    checker?: number;
  };
  total_duration?: number;
  created_at: string;
}

interface CloneItem {
  id: string;
  url: string;
  path: string;
  commit_pin?: string | null;
  head?: string | null;
  status: string;
  last_error?: string | null;
}

interface Window5WorkspaceProps {
  tasks: TaskItem[];
  activeTaskId: string | null;
  onSelectTask: (taskId: string) => void;
  onCreateTask: (prompt: string, targetAgent: string) => Promise<void>;
  lang: 'uz' | 'en';
}

export const Window5Workspace: React.FC<Window5WorkspaceProps> = ({
  tasks,
  activeTaskId,
  onSelectTask,
  onCreateTask,
  lang
}) => {
  const [mode, setMode] = useState<'tasks' | 'widgets' | 'clones'>('tasks');
  const [showNewTaskForm, setShowNewTaskForm] = useState(false);
  const [customPrompt, setCustomPrompt] = useState('');
  // 92.9: standart — 'auto' (router maqsadga qarab tanlaydi: sayt->designer, 3D->sculptor...)
  const [selectedAgent, setSelectedAgent] = useState('auto');
  const [scratchpadNote, setScratchpadNote] = useState('Conduit arxitekturasi: Miya (qaror) + Yurak (holat).');

  const runningTasks = tasks.filter((t) => t.status === 'working');
  const finishedTasks = tasks.filter((t) => t.status !== 'working');

  // 50+ tugallangan vazifa bir ro'yxatda 3000px dan oshib ketadi va butun
  // panelni "tiqilib qolgan" ko'rinishga keltiradi. Standart holatda oxirgi
  // 10 tasini ko'rsatamiz; qolganini foydalanuvchi o'zi ochadi.
  const HISTORY_PAGE = 10;
  const [historyExpanded, setHistoryExpanded] = useState(false);
  const visibleHistory = historyExpanded
    ? finishedTasks
    : finishedTasks.slice(0, HISTORY_PAGE);
  const hiddenHistoryCount = finishedTasks.length - visibleHistory.length;

  // 92.9: shablonlar yangi routing bilan mos — aksariyati 'auto' (router tanlaydi).
  const presets = [
    { label: 'Scout: Veb qidiruv', agent: 'scout', prompt: 'Google orqali Conduit haqida qidiruv va tahlil' },
    { label: 'Designer: Sayt', agent: 'auto', prompt: 'Menga kafe uchun sayt yarat, menyu bilan' },
    { label: 'Designer: Login sahifa', agent: 'auto', prompt: 'Login sahifa dizayni' },
    { label: 'Sculptor: 3D stul', agent: 'auto', prompt: '3D stul modelini yaratib render qil' },
    { label: 'Inspector: Kod auditi', agent: 'inspector', prompt: 'Xavfsizlik va zaifliklar auditi' },
  ];

  const handleLaunchPreset = (prompt: string, agent: string) => {
    onCreateTask(prompt, agent);
  };

  const handleCustomSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!customPrompt.trim()) return;
    onCreateTask(customPrompt.trim(), selectedAgent);
    setCustomPrompt('');
    setShowNewTaskForm(false);
  };

  // Klonlash rejimi: haqiqiy GitHub repositoriyalarini loyiha ichiga oladi.
  const [cloneUrl, setCloneUrl] = useState('');
  const [cloneName, setCloneName] = useState('');
  const [clones, setClones] = useState<CloneItem[]>([]);
  const [cloneError, setCloneError] = useState<string | null>(null);
  const [cloneLoading, setCloneLoading] = useState(false);

  const loadClones = async () => {
    try {
      const res = await fetch('/api/clones');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setClones(Array.isArray(data) ? data : []);
      setCloneError(null);
    } catch (e) {
      setCloneError(String(e));
    }
  };

  useEffect(() => {
    if (mode !== 'clones') return;
    const controller = new AbortController();
    let cancelled = false;

    const load = async () => {
      try {
        const res = await fetch('/api/clones', { signal: controller.signal });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (cancelled) return;
        setClones(Array.isArray(data) ? data : []);
        setCloneError(null);
      } catch (e) {
        if (cancelled || (e instanceof DOMException && e.name === 'AbortError')) return;
        setCloneError(String(e));
      }
    };

    void load();
    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [mode]);

  const handleClone = async (e: React.FormEvent) => {
    e.preventDefault();
    const url = cloneUrl.trim();
    if (!url || cloneLoading) return;
    setCloneLoading(true);
    setCloneError(null);
    try {
      const res = await fetch('/api/clones', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url, name: cloneName.trim() || undefined }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.detail || `HTTP ${res.status}`);
      setCloneUrl('');
      setCloneName('');
      await loadClones();
    } catch (e) {
      setCloneError(String(e));
    } finally {
      setCloneLoading(false);
    }
  };

  const cloneAction = async (name: string, action: 'refresh' | 'delete') => {
    setCloneLoading(true);
    try {
      const res = await fetch(
        action === 'refresh' ? `/api/clones/${encodeURIComponent(name)}/refresh` : `/api/clones/${encodeURIComponent(name)}`,
        { method: action === 'refresh' ? 'POST' : 'DELETE' }
      );
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data?.detail || `HTTP ${res.status}`);
      }
      await loadClones();
    } catch (e) {
      setCloneError(String(e));
    } finally {
      setCloneLoading(false);
    }
  };

  return (
    <div className="flex-1 min-h-0 flex flex-col bg-slate-950 overflow-hidden select-none border-b border-white/5">
      {/* 1. Mode Switcher: Tasklar | Widgetlar */}
      <div className="px-3 pt-2.5 pb-2 border-b border-white/10 bg-slate-900/60">
        <div className="flex items-center p-0.5 rounded-lg bg-slate-950 border border-white/10">
          <button
            onClick={() => setMode('tasks')}
            className={`flex-1 py-1 rounded-md text-[11px] font-semibold transition-all flex items-center justify-center space-x-1.5 ${
              mode === 'tasks'
                ? 'nav-active text-white'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Layers className="w-3.5 h-3.5" />
            <span>{lang === 'uz' ? 'Tasklar' : 'Tasks'}</span>
            <span className="px-1.5 py-0.5 rounded-full bg-black/30 text-[11px] font-mono">
              {tasks.length}
            </span>
          </button>
          <button
            onClick={() => setMode('widgets')}
            className={`flex-1 py-1 rounded-md text-[11px] font-semibold transition-all flex items-center justify-center space-x-1.5 ${
              mode === 'widgets'
                ? 'nav-active text-white'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <LayoutGrid className="w-3.5 h-3.5" />
            <span>{lang === 'uz' ? 'Widgetlar' : 'Widgets'}</span>
          </button>
          <button
            onClick={() => setMode('clones')}
            className={`flex-1 py-1 rounded-md text-[11px] font-semibold transition-all flex items-center justify-center space-x-1.5 ${
              mode === 'clones' ? 'nav-active text-white' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <GitBranch className="w-3.5 h-3.5" />
            <span>{lang === 'uz' ? 'Klonalar' : 'Clones'}</span>
            <span className="px-1.5 py-0.5 rounded-full bg-black/30 text-[11px] font-mono">
              {clones.length}
            </span>
          </button>
        </div>
      </div>

      {/* 2. BODY CONTENT */}
      {mode === 'tasks' ? (
        <div className="flex-1 min-h-0 flex flex-col overflow-hidden">
          {/* Header Controls: Presets & New Task Button */}
          <div className="p-3 border-b border-white/5 bg-slate-950/40 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                {lang === 'uz' ? 'Tezkor Shablonlar' : 'Quick Templates'}
              </span>
              <button
                onClick={async () => {
                  if (!window.confirm(lang === 'uz' ? 'Tugagan vazifalar tarixini o‘chirishni tasdiqlaysizmi?' : 'Delete finished task history?')) return;
                  try {
                    const res = await fetch('/api/tasks/history', { method: 'DELETE' });
                    if (res.ok) window.location.reload();
                    else console.warn('Nexus: tarix tozalanmadi', res.status);
                  } catch (e) { console.warn('Nexus: tarix tozalanmadi', e); }
                }}
                className="flex items-center space-x-1 px-2 py-1 rounded bg-slate-900 border border-white/10 text-slate-400 hover:text-rose-300 hover:border-rose-500/30 transition text-[11px]"
                title={lang === 'uz' ? 'Tugagan vazifalar tarixini tozalash' : 'Clear finished task history'}
              >
                <Trash2 className="w-3 h-3" />
                <span>{lang === 'uz' ? 'Tarixni tozalash' : 'Clear history'}</span>
              </button>
              <button
                onClick={() => setShowNewTaskForm(!showNewTaskForm)}
                className="px-2 py-1 rounded-md btn-accent text-white text-[11px] font-semibold flex items-center space-x-1 transition shadow-sm"
              >
                <Plus className="w-3 h-3" />
                <span>{lang === 'uz' ? 'Yangi vazifa' : 'New Task'}</span>
              </button>
            </div>

            {/* Presets Grid */}
            <div className="flex flex-wrap gap-1.5">
              {presets.map((p) => (
                <button
                  key={p.label}
                  onClick={() => handleLaunchPreset(p.prompt, p.agent)}
                  className="px-2 py-1 rounded bg-slate-900 hover:bg-slate-800 border border-white/5 hover:border-blue-500/30 text-[11px] text-slate-300 hover:text-white transition-all flex items-center space-x-1"
                >
                  <Play className="w-2.5 h-2.5 text-blue-400" />
                  <span>{p.label}</span>
                </button>
              ))}
            </div>

            {/* Custom New Task Drawer */}
            {showNewTaskForm && (
              <form onSubmit={handleCustomSubmit} className="p-2.5 rounded-lg bg-slate-900 border border-blue-500/30 space-y-2 animate-in fade-in">
                <input
                  type="text"
                  value={customPrompt}
                  onChange={(e) => setCustomPrompt(e.target.value)}
                  placeholder="Yangi vazifa prompti..."
                  className="w-full px-2.5 py-1.5 rounded bg-slate-950 border border-white/10 text-xs text-white focus:outline-none focus:border-blue-500"
                />
                <div className="flex items-center justify-between gap-2">
                  <select
                    value={selectedAgent}
                    onChange={(e) => setSelectedAgent(e.target.value)}
                    className="px-2 py-1 rounded bg-slate-950 border border-white/10 text-[11px] text-slate-300"
                  >
                    <option value="auto">Avto (router tanlaydi)</option>
                    <option value="designer">Designer</option>
                    <option value="sculptor">Sculptor</option>
                    <option value="painter">Painter</option>
                    <option value="editor">Editor</option>
                    <option value="animator">Animator</option>
                    <option value="scout">Scout</option>
                    <option value="inspector">Inspector</option>
                    <option value="sentinel">Sentinel</option>
                  </select>
                  <div className="flex items-center space-x-1">
                    <button
                      type="button"
                      onClick={() => setShowNewTaskForm(false)}
                      className="px-2 py-1 rounded bg-slate-800 text-slate-400 text-[11px]"
                    >
                      Bekor
                    </button>
                    <button
                      type="submit"
                      className="px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-500 text-white text-[11px] font-bold"
                    >
                      Boshlash
                    </button>
                  </div>
                </div>
              </form>
            )}
          </div>

          {/* Task Lists (Scrollable) */}
          <div className="scroll-area flex-1 min-h-0 p-2.5 pb-3 space-y-3">
            {/* 1. Ishlayotgan (Parallel) Vazifalar */}
            {runningTasks.length > 0 && (
              <div className="space-y-1.5">
                <div className="flex items-center justify-between px-1">
                  <span className="text-[11px] font-bold text-amber-400 uppercase tracking-wider flex items-center space-x-1.5">
                    <RotateCw className="w-3 h-3 animate-spin text-amber-400" />
                    <span>{lang === 'uz' ? 'Ishlayotgan (Parallel)' : 'Running Parallel'} ({runningTasks.length})</span>
                  </span>
                </div>
                {runningTasks.map((task) => {
                  const isSelected = activeTaskId === task.task_id;
                  return (
                    <div
                      key={task.task_id}
                      onClick={() => onSelectTask(task.task_id)}
                      className={`p-2.5 rounded-xl border cursor-pointer transition-all ${
                        isSelected
                          ? 'bg-amber-950/40 border-amber-500/60 shadow-md shadow-amber-950/30'
                          : 'bg-slate-900/80 border-amber-500/20 hover:border-amber-500/40'
                      }`}
                    >
                      <div className="flex items-center justify-between mb-1">
                        <span className="px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20 text-[11px] font-mono uppercase font-bold">
                          {task.target_agent}
                        </span>
                        <span className="text-[11px] text-amber-300 font-mono flex items-center space-x-1">
                          <RotateCw className="w-2.5 h-2.5 animate-spin" />
                          <span>{task.current_step}</span>
                        </span>
                      </div>
                      <p className="text-xs text-white font-medium line-clamp-1">{task.prompt}</p>
                      <div className="text-[11px] text-slate-400 font-mono mt-1">ID: {task.task_id}</div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* 2. Navbatdagi & Yakunlangan Vazifalar */}
            <div className="space-y-1.5">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider px-1 block">
                {lang === 'uz' ? 'Vazifalar Tarixi & Holati' : 'Task History & Queue'} ({finishedTasks.length})
              </span>

              {finishedTasks.length === 0 ? (
                <div className="p-4 rounded-xl border border-dashed border-white/10 text-center text-slate-500 text-xs">
                  {lang === 'uz' ? 'Hozircha yakunlangan vazifa yo\'q' : 'No tasks yet'}
                </div>
              ) : (
                visibleHistory.map((task) => {
                  const isSelected = activeTaskId === task.task_id;
                  const isPass = task.status === 'PASS';
                  const isFail = task.status === 'FAIL';

                  return (
                    <div
                      key={task.task_id}
                      onClick={() => onSelectTask(task.task_id)}
                      className={`p-2.5 rounded-xl border cursor-pointer transition-all ${
                        isSelected
                          ? 'bg-blue-950/40 border-blue-500/60 shadow-md shadow-blue-950/30'
                          : 'bg-slate-900/50 border-white/5 hover:border-white/10 hover:bg-slate-900/80'
                      }`}
                    >
                      <div className="flex items-center justify-between mb-1">
                        <div className="flex items-center space-x-1.5">
                          <span className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 border border-white/5 text-[11px] font-mono uppercase font-bold">
                            {task.target_agent}
                          </span>
                          <span
                            className={`px-1.5 py-0.5 rounded text-[11px] font-mono font-black uppercase ${
                              isPass
                                ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                                : isFail
                                ? 'bg-red-500/10 text-red-400 border border-red-500/20'
                                : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                            }`}
                          >
                            {task.status}
                          </span>
                        </div>
                        <span className="text-[11px] text-slate-400 font-mono">
                          {task.total_duration ? `${task.total_duration}s` : ''}
                        </span>
                      </div>
                      <p className="text-xs text-slate-200 line-clamp-1">{task.prompt}</p>
                    </div>
                  );
                })
              )}

              {hiddenHistoryCount > 0 && (
                <button
                  onClick={() => setHistoryExpanded(true)}
                  className="w-full p-2 rounded-lg border border-white/10 bg-slate-900/60 hover:bg-slate-800/80 hover:border-white/20 text-[11px] text-slate-300 transition-colors"
                >
                  {lang === 'uz'
                    ? `Yana ${hiddenHistoryCount} ta vazifani ko'rsatish`
                    : `Show ${hiddenHistoryCount} more tasks`}
                </button>
              )}

              {historyExpanded && finishedTasks.length > HISTORY_PAGE && (
                <button
                  onClick={() => setHistoryExpanded(false)}
                  className="w-full p-2 rounded-lg border border-white/10 bg-slate-900/60 hover:bg-slate-800/80 hover:border-white/20 text-[11px] text-slate-300 transition-colors"
                >
                  {lang === 'uz' ? 'Faqat oxirgi 10 tasini ko\'rsatish' : 'Collapse to last 10'}
                </button>
              )}
            </div>
          </div>
        </div>
      ) : mode === 'clones' ? (
        /* KLONALAR REJIMI — haqiqiy GitHub klonlari */
        <div className="scroll-area flex-1 min-h-0 p-3 space-y-3">
          <form onSubmit={handleClone} className="p-3 rounded-xl bg-slate-900/80 border border-white/10 space-y-2">
            <div className="text-xs font-semibold text-slate-200 flex items-center space-x-1.5">
              <GitBranch className="w-3.5 h-3.5 text-emerald-400" />
              <span>{lang === 'uz' ? 'GitHub repositoriyasini klonlash' : 'Clone a GitHub repository'}</span>
            </div>
            <input
              value={cloneUrl}
              onChange={(e) => setCloneUrl(e.target.value)}
              placeholder="https://github.com/morluto/rea.git"
              className="w-full p-2 rounded-lg bg-slate-950 border border-white/5 text-[11px] text-slate-300 font-mono focus:outline-none focus:border-emerald-500"
              aria-label="Repository URL"
            />
            <input
              value={cloneName}
              onChange={(e) => setCloneName(e.target.value)}
              placeholder={lang === 'uz' ? 'Nomi (ixtiyoriy)' : 'Name (optional)'}
              className="w-full p-2 rounded-lg bg-slate-950 border border-white/5 text-[11px] text-slate-300 font-mono focus:outline-none focus:border-emerald-500"
              aria-label="Clone name"
            />
            <button
              type="submit"
              disabled={cloneLoading}
              className="w-full py-1.5 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[11px] font-semibold hover:bg-emerald-500/25 disabled:opacity-50"
            >
              {cloneLoading ? (lang === 'uz' ? 'Klonlanmoqda...' : 'Cloning...') : (lang === 'uz' ? 'Klonlash' : 'Clone')}
            </button>
          </form>
          {cloneError && (
            <p className="p-2 rounded-lg bg-rose-500/10 border border-rose-500/25 text-rose-300 text-[11px] break-all" role="alert">
              {cloneError}
            </p>
          )}
          <div className="space-y-2">
            {clones.length === 0 && (
              <p className="text-[11px] text-slate-500">{lang === 'uz' ? 'Hali klon yo\'q.' : 'No clones yet.'}</p>
            )}
            {clones.map((c) => (
              <div key={c.id} className="p-2.5 rounded-xl bg-slate-900/80 border border-white/10 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-200 font-mono">{c.id}</span>
                  <span className={`text-[11px] ${c.status === 'ready' ? 'text-emerald-400' : 'text-amber-400'}`}>{c.status}</span>
                </div>
                <p className="text-[11px] text-slate-400 font-mono break-all">{c.url}</p>
                {c.head && <p className="text-[11px] text-slate-500 font-mono">HEAD {c.head.slice(0, 12)}</p>}
                {c.last_error && <p className="text-[11px] text-rose-400 break-all">{c.last_error}</p>}
                <div className="flex items-center space-x-1.5">
                  <button
                    onClick={() => cloneAction(c.id, 'refresh')}
                    disabled={cloneLoading}
                    className="px-2 py-1 rounded-md bg-slate-800 border border-white/10 text-slate-300 text-[11px] hover:bg-slate-700 disabled:opacity-50 flex items-center space-x-1"
                  >
                    <RotateCw className="w-3 h-3" />
                    <span>{lang === 'uz' ? 'Yangilash' : 'Refresh'}</span>
                  </button>
                  <button
                    onClick={() => cloneAction(c.id, 'delete')}
                    disabled={cloneLoading}
                    className="px-2 py-1 rounded-md bg-rose-500/10 border border-rose-500/25 text-rose-300 text-[11px] hover:bg-rose-500/20 disabled:opacity-50 flex items-center space-x-1"
                  >
                    <Trash2 className="w-3 h-3" />
                    <span>{lang === 'uz' ? 'O\'chirish' : 'Delete'}</span>
                  </button>
                  <a
                    href={`/api/clones/${encodeURIComponent(c.id)}`}
                    target="_blank"
                    rel="noreferrer"
                    className="px-2 py-1 rounded-md bg-slate-800 border border-white/10 text-slate-300 text-[11px] hover:bg-slate-700 flex items-center space-x-1"
                  >
                    <ExternalLink className="w-3 h-3" />
                    <span>{lang === 'uz' ? 'Ko\'rish' : 'Open'}</span>
                  </a>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        /* WIDGETLAR REJIMI */
        <div className="scroll-area flex-1 min-h-0 p-3 space-y-3">
          {/* Widget 1: System Quick Stats */}
          <div className="p-3 rounded-xl bg-slate-900/80 border border-white/10 space-y-2">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-200">
              <span className="flex items-center space-x-1.5">
                <Activity className="w-3.5 h-3.5 text-blue-400" />
                <span>{lang === 'uz' ? 'Tizim Statistikasi' : 'System Metrics'}</span>
              </span>
              <span className="px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 text-[11px] font-mono">
                WAL FAOL
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2 text-[11px] font-mono">
              <div className="p-2 rounded bg-slate-950 border border-white/5">
                <div className="text-slate-400 text-[11px]">Parallel Limit</div>
                <div className="text-sm font-bold text-white">N = 3</div>
              </div>
              <div className="p-2 rounded bg-slate-950 border border-white/5">
                <div className="text-slate-400 text-[11px]">Heartbeat Timeout</div>
                <div className="text-sm font-bold text-white">30s</div>
              </div>
            </div>
          </div>

          {/* Widget 2: Scratchpad / Tezkor Qaydlar */}
          <div className="p-3 rounded-xl bg-slate-900/80 border border-white/10 space-y-2">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-200">
              <span className="flex items-center space-x-1.5">
                <FileText className="w-3.5 h-3.5 text-slate-400" />
                <span>{lang === 'uz' ? 'Qaydlar (Scratchpad)' : 'Scratchpad'}</span>
              </span>
            </div>
            <textarea
              rows={4}
              value={scratchpadNote}
              onChange={(e) => setScratchpadNote(e.target.value)}
              className="w-full p-2 rounded-lg bg-slate-950 border border-white/5 text-[11px] text-slate-300 font-mono resize-none focus:outline-none focus:border-blue-500"
            />
          </div>

          {/* Widget 3: Subagentlar Ish Maydoni */}
          <div className="p-3 rounded-xl bg-slate-900/80 border border-white/10 space-y-2">
            <div className="text-xs font-semibold text-slate-200 flex items-center space-x-1.5">
              <Box className="w-3.5 h-3.5 text-slate-400" />
              <span>{lang === 'uz' ? 'Subagentlar Porti' : 'Subagents Ports'}</span>
            </div>
            <div className="space-y-1 text-[11px] font-mono text-slate-400">
              <div className="flex justify-between p-1.5 rounded bg-slate-950/60">
                <span>scout (interact_web)</span>
                <span className="text-emerald-400">FAOL</span>
              </div>
              <div className="flex justify-between p-1.5 rounded bg-slate-950/60">
                <span>sculptor (blender)</span>
                <span className="text-emerald-400">FAOL</span>
              </div>
              <div className="flex justify-between p-1.5 rounded bg-slate-950/60">
                <span>inspector (audit)</span>
                <span className="text-emerald-400">FAOL</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
