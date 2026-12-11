'use client';

import { useEffect, useState } from 'react';
import { Activity, AlertTriangle, CheckCircle2, Clock, DollarSign, RefreshCw } from 'lucide-react';

type Language = 'uz' | 'en';

interface StatusCounts {
  PASS: number;
  FAIL: number;
  BLOCKED: number;
  NEEDS_INSPECTION: number;
  INTERRUPTED: number;
  working: number;
}

interface AgentStat {
  agent: string;
  total: number;
  counts: StatusCounts;
  // API tekis kalitlarni ham qaytaradi (73-bo'lim).
  PASS?: number;
  FAIL?: number;
  BLOCKED?: number;
  NEEDS_INSPECTION?: number;
  INTERRUPTED?: number;
  working?: number;
  avg_duration: number;
  pass_rate: number;
}

interface Summary {
  days: number;
  total: number;
  counts: StatusCounts;
  pass_rate: number;
  avg_duration: number;
  cost_usd: number;
  tokens: number;
  source: string;
}

interface MetricsPayload {
  summary: Summary;
  agents: AgentStat[];
}

const T = {
  uz: {
    title: 'Ko\u2019rsatkichlar',
    subtitle: 'Barcha raqamlar to\u2019g\u2019ridan-to\u2019g\u2019ri bazadan hisoblanadi (qo\u2019lda yozilgan ko\u2019rsatkich yo\u2019q).',
    total: 'Vazifalar',
    passRate: 'PASS ulushi',
    avg: 'O\u2019rtacha vaqt',
    cost: 'Xarajat',
    agent: 'Agent',
    table: 'Agentlar bo\u2019yicha',
    loading: 'Yuklanmoqda\u2026',
    error: 'Ko\u2019rsatkichlarni olib bo\u2019lmadi.',
    empty: 'Hali vazifa yo\u2019q.',
    refresh: 'Yangilash',
  },
  en: {
    title: 'Metrics',
    subtitle: 'Every number is computed straight from the database (no hand-written values).',
    total: 'Tasks',
    passRate: 'Pass rate',
    avg: 'Avg duration',
    cost: 'Cost',
    agent: 'Agent',
    table: 'By agent',
    loading: 'Loading\u2026',
    error: 'Could not load metrics.',
    empty: 'No tasks yet.',
    refresh: 'Refresh',
  },
} as const;

function pct(value: number): string {
  return `${Number(value || 0).toFixed(1)}%`;
}

function secs(value: number): string {
  const n = Number(value || 0);
  if (n >= 60) return `${(n / 60).toFixed(1)}m`;
  return `${n.toFixed(1)}s`;
}

export default function MetricsView({ lang }: { lang: Language }) {
  const t = T[lang];
  const [data, setData] = useState<MetricsPayload | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  // 74-bo'lim: ko'rsatkichlar oynasi (7/30/90 kun) — hammasi DB'dan.
  const [days, setDays] = useState(30);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetch(`/api/metrics?days=${days}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const payload = (await res.json()) as MetricsPayload;
      // API har agent uchun statuslarni tekis kalitlar bilan qaytaradi
      // (PASS/FAIL/BLOCKED...). Jadval esa `counts` obyektini kutadi.
      payload.agents = (payload.agents || []).map((row) => ({
        ...row,
        counts: row.counts || {
          PASS: row.PASS || 0,
          FAIL: row.FAIL || 0,
          BLOCKED: row.BLOCKED || 0,
          NEEDS_INSPECTION: row.NEEDS_INSPECTION || 0,
          INTERRUPTED: row.INTERRUPTED || 0,
          working: row.working || 0,
        },
      }));
      setData(payload);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const kickoff = window.setTimeout(() => {
      void load();
    }, 0);
    return () => window.clearTimeout(kickoff);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [days]);

  const summary = data?.summary;
  const agents = data?.agents || [];

  return (
    <div className="flex-1 min-h-0 overflow-y-auto scroll-area p-5">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-xl font-semibold text-white flex items-center gap-2">
            <Activity size={18} aria-hidden className="text-emerald-300" />
            {t.title}
          </h1>
          <p className="mt-1 text-[12px] text-slate-400">{t.subtitle}</p>
        </div>
        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-lg border border-white/10 overflow-hidden" role="group" aria-label={lang === 'uz' ? "Davr tanlash" : "Period"}>
            {[7, 30, 90].map((value) => (
              <button
                key={value}
                type="button"
                onClick={() => setDays(value)}
                aria-pressed={days === value}
                className={
                  'px-3 py-2 text-[12px] transition-colors ' +
                  (days === value
                    ? 'bg-emerald-400/15 text-emerald-200'
                    : 'bg-transparent text-slate-300 hover:bg-white/[0.06]')
                }
              >
                {value} {lang === 'uz' ? 'kun' : 'd'}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={() => void load()}
            className="inline-flex items-center gap-2 rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2 text-[12px] text-slate-200 hover:bg-white/[0.08]"
            aria-label={t.refresh}
          >
            <RefreshCw size={14} aria-hidden />
            {t.refresh}
          </button>
        </div>
      </div>

      {loading ? (
        <p className="mt-6 text-[13px] text-slate-400">{t.loading}</p>
      ) : error ? (
        <p className="mt-6 text-[13px] text-rose-300">
          {t.error} <span className="text-slate-500">({error})</span>
        </p>
      ) : !summary || summary.total === 0 ? (
        <p className="mt-6 text-[13px] text-slate-400">{t.empty}</p>
      ) : (
        <>
          <div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <article className="rounded-xl border border-white/10 bg-[#0b1120] p-4">
              <p className="text-[11px] uppercase tracking-wide text-slate-500">{t.total}</p>
              <p className="mt-1 text-2xl font-semibold text-white">{summary.total}</p>
              <p className="mt-1 text-[11px] text-slate-500">
                PASS {summary.counts.PASS} В· FAIL {summary.counts.FAIL} В· BLOCKED {summary.counts.BLOCKED}
              </p>
            </article>
            <article className="rounded-xl border border-white/10 bg-[#0b1120] p-4">
              <p className="text-[11px] uppercase tracking-wide text-slate-500">{t.passRate}</p>
              <p className="mt-1 text-2xl font-semibold text-emerald-300">{pct(summary.pass_rate)}</p>
              <p className="mt-1 text-[11px] text-slate-500 flex items-center gap-1">
                <CheckCircle2 size={12} aria-hidden /> {summary.days} kun
              </p>
            </article>
            <article className="rounded-xl border border-white/10 bg-[#0b1120] p-4">
              <p className="text-[11px] uppercase tracking-wide text-slate-500">{t.avg}</p>
              <p className="mt-1 text-2xl font-semibold text-white">{secs(summary.avg_duration)}</p>
              <p className="mt-1 text-[11px] text-slate-500 flex items-center gap-1">
                <Clock size={12} aria-hidden /> {summary.tokens.toLocaleString()} token
              </p>
            </article>
            <article className="rounded-xl border border-white/10 bg-[#0b1120] p-4">
              <p className="text-[11px] uppercase tracking-wide text-slate-500">{t.cost}</p>
              <p className="mt-1 text-2xl font-semibold text-white">${Number(summary.cost_usd || 0).toFixed(2)}</p>
              <p className="mt-1 text-[11px] text-slate-500 flex items-center gap-1">
                <DollarSign size={12} aria-hidden /> {summary.source}
              </p>
            </article>
          </div>

          <h2 className="mt-6 mb-2 text-[13px] font-medium text-slate-200">{t.table}</h2>
          <div className="rounded-xl border border-white/10 bg-[#0b1120] overflow-hidden">
            <table className="w-full text-left text-[12px]">
              <thead className="bg-white/[0.04] text-slate-400">
                <tr>
                  <th scope="col" className="px-3 py-2 font-medium">{t.agent}</th>
                  <th scope="col" className="px-3 py-2 font-medium">PASS</th>
                  <th scope="col" className="px-3 py-2 font-medium">FAIL</th>
                  <th scope="col" className="px-3 py-2 font-medium">BLOCKED</th>
                  <th scope="col" className="px-3 py-2 font-medium">{t.avg}</th>
                  <th scope="col" className="px-3 py-2 font-medium">{t.passRate}</th>
                </tr>
              </thead>
              <tbody>
                {agents.map((row) => (
                  <tr key={row.agent} className="border-t border-white/5 text-slate-300">
                    <td className="px-3 py-2 font-mono text-[11px] text-slate-200">{row.agent || '—'}</td>
                    <td className="px-3 py-2 text-emerald-300">{row.counts.PASS}</td>
                    <td className="px-3 py-2 text-rose-300">{row.counts.FAIL}</td>
                    <td className="px-3 py-2 text-amber-300">{row.counts.BLOCKED}</td>
                    <td className="px-3 py-2">{secs(row.avg_duration)}</td>
                    <td className="px-3 py-2">{pct(row.pass_rate)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {agents.length === 0 && (
            <p className="mt-3 text-[12px] text-slate-500 flex items-center gap-1">
              <AlertTriangle size={13} aria-hidden /> {t.empty}
            </p>
          )}
        </>
      )}
    </div>
  );
}
