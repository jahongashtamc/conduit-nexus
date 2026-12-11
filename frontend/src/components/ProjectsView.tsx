'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Circle,
  FolderKanban,
  Loader2,
  Play,
  Plus,
  X,
} from 'lucide-react';
import { motion } from 'framer-motion';
import { Language } from '@/lib/translations';

interface Phase {
  idx: number;
  agent: string;
  title: string;
  status: string;
}

interface Project {
  project_id: string;
  name: string;
  goal: string;
  status: string;
  current_phase: number;
  budget_tokens: number;
  tokens_used: number;
  phases: Phase[];
}

const STATUS_STYLE: Record<string, string> = {
  done: 'text-emerald-300 border-emerald-500/40 bg-emerald-500/10',
  running: 'text-sky-300 border-sky-500/40 bg-sky-500/10',
  created: 'text-slate-300 border-white/15 bg-white/5',
  paused: 'text-amber-300 border-amber-500/40 bg-amber-500/10',
  blocked: 'text-rose-300 border-rose-500/40 bg-rose-500/10',
};

function phaseIcon(status: string) {
  if (status === 'done') return <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />;
  if (status === 'running') return <Loader2 className="w-3.5 h-3.5 text-sky-400 animate-spin" />;
  if (status === 'failed' || status === 'blocked') {
    return <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />;
  }
  return <Circle className="w-3.5 h-3.5 text-slate-600" />;
}

export default function ProjectsView({ lang }: { lang: Language }) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [goal, setGoal] = useState('');
  const [budget, setBudget] = useState('');

  const load = useCallback(async () => {
    try {
      const res = await fetch('/api/projects');
      const data = await res.json();
      setProjects(Array.isArray(data.projects) ? data.projects : []);
      setError(null);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // Boshlang'ich yuklashni keyingi tick'ga suramiz: effekt ichida sinxron
    // setState qilish React'da kaskad render beradi (lint qoidasi).
    const kickoff = window.setTimeout(load, 0);
    const timer = window.setInterval(load, 5000);
    return () => {
      window.clearTimeout(kickoff);
      window.clearInterval(timer);
    };
  }, [load]);

  const createProject = async () => {
    if (!goal.trim() || busy) return;
    setBusy(true);
    setError(null);
    try {
      const res = await fetch('/api/projects', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          goal: goal.trim(),
          budget_tokens: Number(budget) > 0 ? Number(budget) : 0,
        }),
      });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail.detail || `HTTP ${res.status}`);
      }
      setGoal('');
      setBudget('');
      setIsFormOpen(false);
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  const resume = async (projectId: string) => {
    setBusy(true);
    try {
      await fetch(`/api/projects/${projectId}/resume`, { method: 'POST' });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  const t = {
    title: lang === 'uz' ? 'Katta loyihalar' : 'Large projects',
    subtitle:
      lang === 'uz'
        ? "Ko'p bosqichli ishlar: tadqiqot → dizayn → xavfsizlik → tekshiruv. Har bosqich dalil bilan yopiladi, loyiha qayta ishga tushgandan keyin ham davom etadi."
        : 'Multi-phase work: research → design → security → verification. Every phase closes with evidence and survives a restart.',
    newProject: lang === 'uz' ? 'Yangi loyiha' : 'New project',
    goal: lang === 'uz' ? 'Loyiha maqsadi' : 'Project goal',
    goalPlaceholder:
      lang === 'uz'
        ? 'Masalan: Telegram bot uchun admin panel MVP...'
        : 'e.g. Admin panel MVP for a Telegram bot...',
    budget: lang === 'uz' ? 'Token byudjeti (ixtiyoriy)' : 'Token budget (optional)',
    create: lang === 'uz' ? 'Boshlash' : 'Start',
    cancel: lang === 'uz' ? 'Bekor qilish' : 'Cancel',
    resume: lang === 'uz' ? 'Davom etish' : 'Resume',
    empty: lang === 'uz' ? "Hali loyiha yo'q. Birinchisini yarating." : 'No projects yet. Create the first one.',
    tokens: lang === 'uz' ? 'token' : 'tokens',
  };

  return (
    <div className="h-full overflow-y-auto p-5 space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-white flex items-center gap-2">
            <FolderKanban className="w-5 h-5 text-sky-300" />
            {t.title}
          </h1>
          <p className="text-[12px] text-slate-400 max-w-3xl mt-1 leading-relaxed">{t.subtitle}</p>
        </div>
        <button
          onClick={() => setIsFormOpen((v) => !v)}
          className="shrink-0 flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-[12px] font-medium transition"
        >
          {isFormOpen ? <X className="w-3.5 h-3.5" /> : <Plus className="w-3.5 h-3.5" />}
          {isFormOpen ? t.cancel : t.newProject}
        </button>
      </div>

      {isFormOpen && (
        <div className="rounded-xl border border-white/10 bg-[#0b1120] p-4 space-y-3">
          <label className="block text-[11px] text-slate-400" htmlFor="project-goal">
            {t.goal}
          </label>
          <textarea
            id="project-goal"
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder={t.goalPlaceholder}
            rows={3}
            className="w-full rounded-lg bg-slate-950/60 border border-white/10 px-3 py-2 text-[12px] text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-sky-500/60"
          />
          <div className="flex items-center gap-3">
            <label className="text-[11px] text-slate-400" htmlFor="project-budget">
              {t.budget}
            </label>
            <input
              id="project-budget"
              value={budget}
              onChange={(e) => setBudget(e.target.value.replace(/[^0-9]/g, ''))}
              inputMode="numeric"
              className="w-32 rounded-lg bg-slate-950/60 border border-white/10 px-2 py-1 text-[12px] text-slate-200 focus:outline-none focus:border-sky-500/60"
            />
            <button
              onClick={createProject}
              disabled={busy || !goal.trim()}
              className="ml-auto flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 text-white text-[12px] font-medium transition"
            >
              {busy ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
              {t.create}
            </button>
          </div>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-[12px] text-rose-200">
          {error}
        </div>
      )}

      {loading ? (
        <div className="text-[12px] text-slate-500 flex items-center gap-2">
          <Loader2 className="w-4 h-4 animate-spin" /> …
        </div>
      ) : projects.length === 0 ? (
        <div className="rounded-xl border border-dashed border-white/10 p-8 text-center text-[12px] text-slate-500">
          {t.empty}
        </div>
      ) : (
        <div className="grid gap-3 xl:grid-cols-2">
          {projects.map((project, index) => {
            const total = project.phases.length || 1;
            const done = project.phases.filter((p) => p.status === 'done').length;
            const percent = Math.round((done / total) * 100);
            const canResume = ['blocked', 'paused', 'created'].includes(project.status);
            return (
              <motion.article
                key={project.project_id}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.25, delay: Math.min(index * 0.05, 0.3) }}
                className="rounded-xl border border-white/10 bg-[#0b1120] p-4 space-y-3"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="text-[13px] font-semibold text-white truncate">{project.name}</h3>
                    <p className="text-[11px] text-slate-500 line-clamp-2 mt-0.5">{project.goal}</p>
                  </div>
                  <span
                    className={`shrink-0 text-[10px] uppercase tracking-wide px-1.5 py-0.5 rounded border ${
                      STATUS_STYLE[project.status] || STATUS_STYLE.created
                    }`}
                  >
                    {project.status}
                  </span>
                </div>

                <div>
                  <div className="flex items-center justify-between text-[10px] text-slate-500 mb-1">
                    <span>
                      {done}/{project.phases.length} · {percent}%
                    </span>
                    <span>
                      {project.tokens_used.toLocaleString()} {t.tokens}
                      {project.budget_tokens ? ` / ${project.budget_tokens.toLocaleString()}` : ''}
                    </span>
                  </div>
                  <div className="h-1.5 rounded-full bg-white/5 overflow-hidden">
                    <div
                      className={`h-full transition-all ${project.status === 'blocked' ? 'bg-rose-500' : 'bg-emerald-500'}`}
                      style={{ width: `${percent}%` }}
                    />
                  </div>
                </div>

                <ul className="space-y-1">
                  {project.phases.map((phase) => (
                    <li key={phase.idx} className="flex items-center gap-2 text-[11px] text-slate-300">
                      {phaseIcon(phase.status)}
                      <span className="truncate">{phase.title}</span>
                      <span className="text-slate-600 text-[10px] ml-auto shrink-0">{phase.agent}</span>
                    </li>
                  ))}
                </ul>

                {canResume && (
                  <button
                    onClick={() => resume(project.project_id)}
                    disabled={busy}
                    className="w-full flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 hover:bg-amber-500/20 disabled:opacity-40 text-amber-200 text-[11px] font-medium transition"
                  >
                    <Play className="w-3 h-3" />
                    {t.resume}
                  </button>
                )}
              </motion.article>
            );
          })}
        </div>
      )}
    </div>
  );
}
