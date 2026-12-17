'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import { X, Send, Sparkles, Box, ScanSearch, Palette, Film, Cpu, Globe, Upload, Paperclip } from 'lucide-react';
import { Language } from '@/lib/translations';

export interface SubagentInfo {
  id: string;
  name?: string;
  display_name_uz?: string;
  display_name_en?: string;
  role_desc_uz?: string;
  role_desc_en?: string;
  target_app?: string;
  status?: string;
}

interface TaskComposerProps {
  isOpen: boolean;
  onClose: () => void;
  subagents: SubagentInfo[];
  initialAgent?: string | null;
  kernelMode: string;
  onDispatch: (prompt: string, agent: string, mode: string) => void | Promise<void>;
  lang: Language;
}

const MODES = ['standard', 'eepx', 'super_agent', 'deepx'] as const;

// 92.9: shablonlar 'auto' agent bilan — router maqsadga qarab yo'naltiradi
// ("sayt yarat" -> designer, "3D stul" -> sculptor, "skrinshot ol" -> scout).
const TEMPLATES: Array<{ key: string; prompt: string; agent: string; icon: React.ComponentType<{ className?: string }> }> = [
  { key: 'site', prompt: 'Menga kafe uchun sayt yarat', agent: 'auto', icon: Globe },
  { key: 'ui', prompt: 'Login sahifa dizayni', agent: 'auto', icon: Palette },
  { key: '3d', prompt: '3D stul modelini yaratib render qil', agent: 'auto', icon: Box },
  { key: 'web', prompt: 'Saytni ochib tahlil qil va skrinshot ol', agent: 'auto', icon: ScanSearch },
  { key: 'audit', prompt: 'Tizim salomatligini tekshir', agent: 'auto', icon: Cpu },
  { key: 'video', prompt: 'Qisqa animatsiya/video klip yarat', agent: 'auto', icon: Film },
];

export const TaskComposer: React.FC<TaskComposerProps> = ({
  isOpen,
  onClose,
  subagents,
  initialAgent,
  kernelMode,
  onDispatch,
  lang,
}) => {
  // 92.9: standart — 'auto' (router tanlaydi); aniq agent faqat foydalanuvchi tanlasa.
  const preferred = initialAgent && subagents.some((a) => a.id === initialAgent)
    ? initialAgent
    : 'auto';
  const [prompt, setPrompt] = useState('');
  const [agent, setAgent] = useState(preferred);
  const [mode, setMode] = useState<string>(kernelMode || 'standard');
  const [busy, setBusy] = useState(false);
  const [attached, setAttached] = useState<{ name: string; path: string; size: number } | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [isOpen, onClose]);

  const canSubmit = useMemo(
    () => prompt.trim().length > 2 && !!agent && !busy && !uploading,
    [prompt, agent, busy, uploading],
  );

  if (!isOpen) return null;

  const submit = async () => {
    if (!canSubmit) return;
    setBusy(true);
    try {
      // Yuklangan fayl yo'li promptga qo'shiladi: agent uni `_inputs` dan topadi.
      const text = prompt.trim();
      const finalPrompt = attached ? `${text}\n\nKirish fayli: ${attached.path}` : text;
      await onDispatch(finalPrompt, agent, mode);
      setPrompt('');
      setAttached(null);
      onClose();
    } finally {
      setBusy(false);
    }
  };

  const uploadFile = async (file: File) => {
    setUploading(true);
    setUploadError('');
    try {
      const body = new FormData();
      body.append('file', file);
      const response = await fetch('/api/inputs', { method: 'POST', body });
      const data = (await response.json().catch(() => ({}))) as {
        detail?: string; name?: string; path?: string; size?: number;
      };
      if (!response.ok || !data.path) {
        throw new Error(data.detail || `Yuklash xatosi (${response.status})`);
      }
      setAttached({ name: data.name || file.name, path: data.path, size: data.size ?? file.size });
      setPrompt((prev) => (prev.trim() ? prev : `Yuklangan klipdan qisqa montaj qil: ${data.name}`));
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Yuklash xatosi');
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  return (
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center p-6 bg-black/70 backdrop-blur-sm"
      onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={lang === 'uz' ? 'Yangi vazifa' : 'New task'}
        className="w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-2xl border border-white/10 bg-[#111720] shadow-2xl"
      >
        <div className="flex items-center justify-between px-6 py-4 border-b border-white/10">
          <div>
            <h2 className="text-lg font-semibold text-white flex items-center space-x-2">
              <Sparkles className="w-5 h-5 text-blue-400" />
              <span>{lang === 'uz' ? 'Yangi vazifa yaratish' : 'Create new task'}</span>
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              {lang === 'uz' ? 'Agent, rejim va vazifani tanlang' : 'Choose an agent, mode and task'}
            </p>
          </div>
          <button
            onClick={onClose}
            aria-label="Yopish"
            className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-white/5 transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-6 space-y-5">
          {/* Shablonlar */}
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
              {lang === 'uz' ? 'Tezkor shablonlar' : 'Quick templates'}
            </p>
            <div className="flex flex-wrap gap-2">
              {TEMPLATES.map((t) => {
                const Icon = t.icon;
                return (
                  <button
                    key={t.key}
                    onClick={() => { setPrompt(t.prompt); setAgent(t.agent); }}
                    className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-xs text-slate-300 hover:text-white hover:border-blue-500/40 hover:bg-white/10 transition"
                  >
                    <Icon className="w-3.5 h-3.5 text-blue-400" />
                    <span>{t.key.toUpperCase()}</span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Vazifa matni */}
          <div>
            <label htmlFor="composer-prompt" className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
              {lang === 'uz' ? 'Vazifa' : 'Task'}
            </label>
            <textarea
              id="composer-prompt"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              onKeyDown={(e) => {
                if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); void submit(); }
              }}
              rows={5}
              autoFocus
              placeholder={lang === 'uz' ? 'Agentga aniq vazifani yozing... (Ctrl+Enter — yuborish)' : 'Describe the task precisely... (Ctrl+Enter to send)'}
              className="w-full resize-none rounded-xl bg-[#0d1117] border border-white/10 px-4 py-3 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-blue-500/50"
            />
          </div>

          {/* Kirish fayli: video/audio/rasm/model -> workspaces/_inputs/ */}
          <div className="rounded-xl border border-white/10 bg-white/[0.02] px-4 py-3">
            <div className="flex flex-wrap items-center gap-3">
              <input
                ref={fileInputRef}
                type="file"
                className="hidden"
                accept="video/*,audio/*,image/*,.glb,.gltf,.obj,.fbx"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) void uploadFile(file);
                }}
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={uploading}
                className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-xs text-slate-300 hover:text-white hover:border-blue-500/40 hover:bg-white/10 transition disabled:opacity-50"
              >
                <Upload className="w-3.5 h-3.5 text-blue-400" />
                <span>{uploading ? 'Yuklanmoqda...' : 'Video yuklash'}</span>
              </button>
              {attached && (
                <span className="flex items-center space-x-1.5 text-xs text-slate-300">
                  <Paperclip className="w-3.5 h-3.5 text-slate-500" />
                  <span className="font-mono">{attached.name}</span>
                  <span className="text-slate-500">{Math.max(1, Math.round(attached.size / 1024))} KB</span>
                  <button
                    type="button"
                    onClick={() => setAttached(null)}
                    aria-label={lang === 'uz' ? 'Faylni olib tashlash' : 'Remove file'}
                    className="p-0.5 rounded text-slate-400 hover:text-white hover:bg-white/10 transition"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              )}
            </div>
            <p className="mt-1.5 text-[11px] text-slate-500">
              {lang === 'uz'
                ? "Klip/audio/rasm/model `workspaces/_inputs/` ga yuklanadi va vazifa promptiga yo'li qo'shiladi."
                : 'Clip/audio/image/model is uploaded to `workspaces/_inputs/` and its path is added to the task prompt.'}
            </p>
            {uploadError && (
              <p role="alert" className="mt-1 text-[11px] text-red-400">{uploadError}</p>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Agent */}
            <div>
              <label htmlFor="composer-agent" className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                {lang === 'uz' ? 'Ijrochi agent' : 'Executing agent'}
              </label>
              <select
                id="composer-agent"
                value={agent}
                onChange={(e) => setAgent(e.target.value)}
                className="w-full rounded-xl bg-[#0d1117] border border-white/10 px-3 py-2.5 text-sm text-white focus:outline-none focus:border-blue-500/50"
              >
                <option value="auto">
                  {lang === 'uz' ? 'Avto — router tanlaydi' : 'Auto — router decides'}
                </option>
                {subagents.map((a) => (
                  <option key={a.id} value={a.id}>
                    {(lang === 'uz' ? a.display_name_uz : a.display_name_en) || a.name || a.id}
                    {a.status === 'active' ? '  ✓' : ''}
                  </option>
                ))}
              </select>
            </div>

            {/* Rejim */}
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                {lang === 'uz' ? 'Yadro rejimi' : 'Kernel mode'}
              </p>
              <div className="grid grid-cols-2 gap-2">
                {MODES.map((m) => (
                  <button
                    key={m}
                    onClick={() => setMode(m)}
                    aria-pressed={mode === m}
                    className={`px-2 py-2 rounded-lg border text-xs font-mono transition ${
                      mode === m
                        ? 'border-blue-500/50 bg-blue-500/10 text-white'
                        : 'border-white/10 bg-white/5 text-slate-400 hover:text-white'
                    }`}
                  >
                    {m.toUpperCase()}
                  </button>
                ))}
              </div>
              {/* DEEPX rejimi faqat meta-agentlarga (superagent/swarm) tegishli:
                  aniq agent tanlansa backend uni deepx quvuridan chiqarib yuboradi
                  (main.py execute_task_lifecycle, DEBUG.md 42-bo'lim). */}
              {mode === 'deepx' && (
                <p role="note" className="mt-2 text-[11px] leading-snug text-amber-300/90">
                  {lang === 'uz'
                    ? "DEEPX faqat superagent uchun. Aniq agent tanlansa (masalan sentinel, painter), u bu quvurni chetlab o'tib o'z ishini bajaradi."
                    : 'DEEPX applies to the superagent only. An explicit agent (e.g. sentinel, painter) bypasses the pipeline and does its own job.'}
                </p>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center justify-end space-x-3 px-6 py-4 border-t border-white/10">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-lg text-sm text-slate-300 hover:text-white hover:bg-white/5 transition"
          >
            {lang === 'uz' ? 'Bekor qilish' : 'Cancel'}
          </button>
          <button
            onClick={() => void submit()}
            disabled={!canSubmit}
            className="btn-accent flex items-center space-x-2 px-5 py-2 rounded-lg text-sm font-semibold text-white disabled:opacity-40 transition"
          >
            <Send className="w-4 h-4" />
            <span>{busy ? (lang === 'uz' ? 'Yuborilmoqda...' : 'Dispatching...') : (lang === 'uz' ? 'Ishga tushirish' : 'Dispatch')}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
