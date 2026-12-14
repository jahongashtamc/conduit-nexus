'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { CircleStop, Loader2, MousePointerClick, Play } from 'lucide-react';
import { Language } from '@/lib/translations';

/**
 * Operator bo'limi (87.3): maqsad -> LLM planner (opencode) -> amallar.
 *
 * Qadamlar serverda `workspaces/operator/<session>/steps.jsonl` ga yoziladi;
 * bu sahifa 2 soniyada bir marta `steps` va `status` ni o'qiydi.
 */

interface StepRow {
  action?: string;
  target?: string;
  text?: string;
  key?: string;
  dy?: number;
  ms?: number;
  url?: string;
  shot?: string;
  seconds?: number;
}

interface StatusPayload {
  running: boolean;
  goal?: string;
  seconds?: number;
  result?: { success?: boolean; steps?: number; stopped?: string; session?: string } | null;
  error?: string;
}

const SESSION = 'operator';

function describe(row: StepRow): string {
  const kind = row.action || '?';
  if (kind === 'click') return `click: ${row.target ?? ''}`;
  if (kind === 'type') {
    const text = row.text ?? '';
    return `type: ${text.length > 32 ? `${text.slice(0, 32)}…` : text}${row.target ? ` -> ${row.target}` : ''}`;
  }
  if (kind === 'key') return `key: ${row.key ?? ''}`;
  if (kind === 'scroll') return `scroll: ${row.dy ?? 0}`;
  if (kind === 'wait') return `wait: ${row.ms ?? 0} ms`;
  if (kind === 'goto') return `goto: ${row.url ?? ''}`;
  return kind;
}

export default function OperatorView({ lang }: { lang: Language }) {
  const [goal, setGoal] = useState('');
  const [running, setRunning] = useState(false);
  const [steps, setSteps] = useState<StepRow[]>([]);
  const [status, setStatus] = useState<StatusPayload | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const pollRef = useRef<number | null>(null);

  const t = {
    title: lang === 'uz' ? 'Operator' : 'Operator',
    hint:
      lang === 'uz'
        ? "Maqsadni yozing — agent skrinshotga qarab qadam-baqadam bajaradi (LLM: opencode)."
        : 'Write a goal — the agent works step by step from screenshots (LLM: opencode).',
    placeholder:
      lang === 'uz' ? "Masalan: Saytlar bo'limiga o'tib yangi sayt yarat" : 'e.g. Go to Sites and create a new site',
    start: lang === 'uz' ? 'Boshlash' : 'Start',
    stop: lang === 'uz' ? "To'xtatish" : 'Stop',
    steps: lang === 'uz' ? 'Qadamlar' : 'Steps',
    empty: lang === 'uz' ? 'Hali qadam yo\u2018q.' : 'No steps yet.',
    done: lang === 'uz' ? 'Tugadi' : 'Finished',
    failed: lang === 'uz' ? 'Xato' : 'Error',
  };

  const refresh = useCallback(async () => {
    try {
      const [stepsRes, statusRes] = await Promise.all([
        fetch(`/api/operator/steps?session=${SESSION}`, { cache: 'no-store' }),
        fetch(`/api/operator/status?session=${SESSION}`, { cache: 'no-store' }),
      ]);
      if (stepsRes.ok) {
        const data = await stepsRes.json();
        const rows: StepRow[] = [];
        for (const line of Array.isArray(data.steps) ? data.steps : []) {
          try {
            rows.push(JSON.parse(String(line)));
          } catch {
            /* buzuq qator — o'tkazib yuboriladi */
          }
        }
        setSteps(rows);
      }
      if (statusRes.ok) {
        const payload = (await statusRes.json()) as StatusPayload;
        setStatus(payload);
        setRunning(Boolean(payload.running));
      }
    } catch {
      /* tarmoq uzildi — keyingi pollda qayta urinamiz */
    }
  }, []);

  useEffect(() => {
    void refresh();
    pollRef.current = window.setInterval(() => void refresh(), 2000);
    return () => {
      if (pollRef.current !== null) window.clearInterval(pollRef.current);
    };
  }, [refresh]);

  const start = async () => {
    const text = goal.trim();
    if (text.length < 3) {
      setError(lang === 'uz' ? 'Maqsad juda qisqa' : 'Goal is too short');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const response = await fetch('/api/operator/goal', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ goal: text, session: SESSION }),
      });
      const data = (await response.json().catch(() => ({}))) as { detail?: string };
      if (!response.ok) {
        throw new Error(data.detail || `Boshlanmadi (${response.status})`);
      }
      setRunning(true);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Boshlanmadi');
    } finally {
      setBusy(false);
    }
  };

  const stop = async () => {
    setBusy(true);
    setError('');
    try {
      const response = await fetch(`/api/operator/${SESSION}/stop`, { method: 'POST' });
      if (!response.ok) {
        throw new Error(`To'xtatilmadi (${response.status})`);
      }
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "To'xtatilmadi");
    } finally {
      setBusy(false);
    }
  };

  const result = status?.result;

  return (
    <div className="flex-1 overflow-y-auto p-4">
      <div className="mx-auto flex max-w-4xl flex-col gap-4">
        <header className="flex items-center gap-2">
          <MousePointerClick className="w-5 h-5 text-cyan-300" aria-hidden="true" />
          <h1 className="text-lg font-semibold text-white">{t.title}</h1>
          <span className="text-[11px] text-slate-500">{t.hint}</span>
        </header>

        <section className="rounded-xl border border-white/10 bg-white/[0.02] p-4">
          <label htmlFor="operator-goal" className="text-xs text-slate-400">
            {lang === 'uz' ? 'Maqsad' : 'Goal'}
          </label>
          <textarea
            id="operator-goal"
            value={goal}
            onChange={(event) => setGoal(event.target.value)}
            placeholder={t.placeholder}
            rows={3}
            className="mt-1 w-full resize-none rounded-xl border border-white/10 bg-[#0d1117] px-3 py-2 text-sm text-white placeholder:text-slate-600 focus:border-cyan-500/50 focus:outline-none"
          />
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void start()}
              disabled={busy || running}
              className="flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 text-xs text-cyan-100 transition hover:bg-cyan-500/25 disabled:opacity-40"
            >
              {busy && !running ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
              {t.start}
            </button>
            <button
              type="button"
              onClick={() => void stop()}
              disabled={busy || !running}
              className="flex items-center gap-1.5 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-1.5 text-xs text-rose-200 transition hover:bg-rose-500/20 disabled:opacity-40"
            >
              <CircleStop className="w-3.5 h-3.5" />
              {t.stop}
            </button>
            <span className="text-[11px] text-slate-500">
              {running
                ? `${status?.seconds ?? 0}s`
                : result
                  ? `${result.success ? t.done : t.failed}: ${result.steps ?? 0} ${lang === 'uz' ? 'qadam' : 'steps'}`
                  : ''}
            </span>
          </div>
          {error && (
            <p role="alert" className="mt-2 text-[11px] text-rose-300">{error}</p>
          )}
          {status?.error && (
            <p role="alert" className="mt-2 text-[11px] text-rose-300">{status.error}</p>
          )}
        </section>

        <section className="rounded-xl border border-white/10 bg-white/[0.02] p-4">
          <h2 className="mb-2 text-xs font-medium uppercase tracking-wide text-slate-400">{t.steps}</h2>
          {steps.length === 0 ? (
            <p className="text-[12px] text-slate-500">{t.empty}</p>
          ) : (
            <ol className="space-y-1.5">
              {steps.map((row, index) => (
                <li key={index} className="flex items-start gap-2 rounded-lg border border-white/5 bg-white/[0.02] px-2.5 py-1.5">
                  <span className="mt-0.5 text-[10px] text-slate-500">{index + 1}</span>
                  <span className="flex-1 font-mono text-[11px] text-slate-200">{describe(row)}</span>
                  {row.seconds !== undefined && <span className="text-[10px] text-slate-500">{row.seconds}s</span>}
                  {row.shot && (
                    <a
                      href={`/static/${String(row.shot).split(/[\\/]static[\\/]/).pop() ?? ''}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-[10px] text-cyan-300 hover:underline"
                    >
                      PNG
                    </a>
                  )}
                </li>
              ))}
            </ol>
          )}
        </section>
      </div>
    </div>
  );
}
