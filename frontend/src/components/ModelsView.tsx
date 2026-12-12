'use client';

import React, { useEffect, useState } from 'react';
import { Box, Download, RefreshCw } from 'lucide-react';

type Language = 'uz' | 'en';

interface ModelItem {
  path: string;
  agent: string;
  name: string;
  bytes: number;
  mtime: number;
  triangles: number;
  vertices: number;
}

interface ModelsPayload {
  models: ModelItem[];
}

const T = {
  uz: {
    title: 'Modellar',
    subtitle: "Workspace ichidagi GLB fayllar: hajm, uchburchaklar va yuklab olish.",
    empty: "Hali model yo'q. Vazifa bering yoki model_create toolini ishlating.",
    refresh: 'Yangilash',
    download: 'Yuklab olish',
    triangles: 'uchburchak',
    vertices: 'vertex',
    error: "Modellar ro'yxatini olib bo'lmadi.",
  },
  en: {
    title: 'Models',
    subtitle: 'GLB files inside the workspace: size, triangles and download.',
    empty: 'No models yet. Run a task or the model_create tool.',
    refresh: 'Refresh',
    download: 'Download',
    triangles: 'triangles',
    vertices: 'vertices',
    error: 'Could not load the model list.',
  },
} as const;

function kb(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export default function ModelsView({ lang }: { lang: Language }) {
  const t = T[lang];
  const [models, setModels] = useState<ModelItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetch('/api/models?limit=200');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const payload = (await res.json()) as ModelsPayload;
      setModels(payload.models || []);
    } catch (exc) {
      setError(`${t.error} (${exc instanceof Error ? exc.message : 'xato'})`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const kickoff = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(kickoff);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="flex-1 min-h-0 overflow-y-auto scroll-area p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-semibold text-[var(--text-primary)]">
            <Box size={18} aria-hidden className="text-emerald-300" /> {t.title}
          </h1>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">{t.subtitle}</p>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          aria-label={t.refresh}
          className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 px-3 py-1.5 text-xs text-slate-300 hover:bg-white/[0.06]"
        >
          <RefreshCw size={13} aria-hidden /> {t.refresh}
        </button>
      </div>

      {error ? <p className="mt-4 text-sm text-rose-300">{error}</p> : null}

      {loading ? (
        <p className="mt-6 text-sm text-[var(--text-secondary)]">…</p>
      ) : models.length === 0 ? (
        <p className="mt-6 ui-empty text-sm text-[var(--text-secondary)]">{t.empty}</p>
      ) : (
        <ul className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {models.map((model) => (
            <li key={model.path}>
              <article className="rounded-xl border border-white/10 bg-[#0b1120] p-4">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-[var(--text-primary)]">{model.name}</p>
                    <p className="mt-0.5 text-[11px] text-[var(--text-secondary)]">
                      {model.agent} · {kb(model.bytes)}
                    </p>
                  </div>
                  <a
                    className="inline-flex items-center gap-1 rounded-md border border-white/10 px-2 py-1 text-[11px] text-slate-300 hover:bg-white/[0.06]"
                    href={`/api/models/file?path=${encodeURIComponent(model.path)}`}
                    aria-label={`${t.download}: ${model.name}`}
                  >
                    <Download size={12} aria-hidden /> {t.download}
                  </a>
                </div>
                <p className="mt-3 text-xs text-[var(--text-secondary)]">
                  {model.triangles.toLocaleString()} {t.triangles} · {model.vertices.toLocaleString()} {t.vertices}
                </p>
              </article>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
