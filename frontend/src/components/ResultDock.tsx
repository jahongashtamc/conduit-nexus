'use client';

import React, { useEffect, useState } from 'react';
import { ChevronDown, ChevronUp, Box, Image as ImageIcon, RefreshCw } from 'lucide-react';
import { Model3DViewer } from '@/components/Model3DViewer';

interface TaskArtifact {
  path: string;
  name: string;
  bytes: number;
  ext: string;
}

interface TaskArtifacts {
  images: TaskArtifact[];
  models: TaskArtifact[];
  files: TaskArtifact[];
}

interface ResultDockProps {
  taskId?: string;
  taskStatus?: string;
  lang: 'uz' | 'en';
}

const DOCK_MIN_HEIGHT = 120;
const DOCK_MAX_HEIGHT = 640;
const DOCK_DEFAULT_HEIGHT = 300;
const DOCK_HEADER_HEIGHT = 36;

function clampHeight(value: number): number {
  return Math.min(DOCK_MAX_HEIGHT, Math.max(DOCK_MIN_HEIGHT, Math.round(value)));
}

export const ResultDock: React.FC<ResultDockProps> = ({ taskId, taskStatus, lang }) => {
  const [height, setHeight] = useState(DOCK_DEFAULT_HEIGHT);
  const [collapsed, setCollapsed] = useState(false);
  const [tab, setTab] = useState<'3d' | 'render'>('3d');
  const [artifacts, setArtifacts] = useState<TaskArtifacts | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hydrated, setHydrated] = useState(false);
  const [refreshTick, setRefreshTick] = useState(0);

  const t = (uz: string, en: string) => (lang === 'uz' ? uz : en);

  // localStorage faqat brauzerda mavjud — mount'dan keyin o'qiymiz.
  useEffect(() => {
    try {
      const saved = Number(localStorage.getItem('conduit.dockHeight'));
      // eslint-disable-next-line react-hooks/set-state-in-effect -- dock balandligi saqlangan qiymatdan tiklanadi
      if (Number.isFinite(saved) && saved >= DOCK_MIN_HEIGHT && saved <= DOCK_MAX_HEIGHT) setHeight(saved);
      if (localStorage.getItem('conduit.dockCollapsed') === '1') setCollapsed(true);
    } catch {
      /* localStorage mavjud emas — standart qiymatlar qoladi */
    }
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    try {
      localStorage.setItem('conduit.dockHeight', String(height));
      localStorage.setItem('conduit.dockCollapsed', collapsed ? '1' : '0');
    } catch {
      /* yozib bo'lmasa dock baribir ishlaydi */
    }
  }, [height, collapsed, hydrated]);

  // Yangi vazifada dok standart "3D" tabidan boshlanadi (eski natija qoldig'i
  // ko'rinmasligi uchun artefaktlar ham tozalanadi).
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- vazifa almashganda tab va eski natija darhol tiklanadi
    setTab('3d');
    setArtifacts(null);
  }, [taskId]);

  // Vazifa o'zgarganda yoki holati yangilanganda artefaktlarni qayta o'qiymiz.
  useEffect(() => {
    if (!taskId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- vazifa yo'q bo'lsa eski natija darhol tozalanadi
      setArtifacts(null);
      setError(null);
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    fetch(`/api/tasks/${encodeURIComponent(taskId)}/artifacts`)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data: Partial<TaskArtifacts>) => {
        if (cancelled) return;
        const next: TaskArtifacts = {
          images: Array.isArray(data.images) ? data.images : [],
          models: Array.isArray(data.models) ? data.models : [],
          files: Array.isArray(data.files) ? data.files : [],
        };
        setArtifacts(next);
        setError(null);
        if (next.models.length === 0 && next.images.length > 0) setTab('render');
      })
      .catch((e: unknown) => {
        if (cancelled) return;
        setError(e instanceof Error ? e.message : String(e));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [taskId, taskStatus, refreshTick]);

  const startDrag = (event: React.PointerEvent<HTMLDivElement>) => {
    if (collapsed) return;
    event.preventDefault();
    const handle = event.currentTarget;
    const startY = event.clientY;
    const startHeight = height;
    try {
      handle.setPointerCapture(event.pointerId);
    } catch {
      /* capture qo'llanmasa ham drag davom etadi */
    }
    const onMove = (moveEvent: PointerEvent) => {
      setHeight(clampHeight(startHeight + (startY - moveEvent.clientY)));
    };
    const onUp = (upEvent: PointerEvent) => {
      handle.removeEventListener('pointermove', onMove);
      handle.removeEventListener('pointerup', onUp);
      handle.removeEventListener('pointercancel', onUp);
      try {
        handle.releasePointerCapture(upEvent.pointerId);
      } catch {
        /* allaqachon bo'shatilgan */
      }
    };
    handle.addEventListener('pointermove', onMove);
    handle.addEventListener('pointerup', onUp);
    handle.addEventListener('pointercancel', onUp);
  };

  const model = artifacts?.models[0] || null;
  const render = artifacts?.images[0] || null;
  const modelUrl = model ? `/api/models/file?path=${encodeURIComponent(model.path)}` : null;
  const renderUrl = render ? `/api/artifacts/file?path=${encodeURIComponent(render.path)}` : null;

  return (
    <section
      aria-label={t('3D ko\u2018rinish doki', '3D view dock')}
      data-testid="result-dock"
      data-collapsed={collapsed ? '1' : '0'}
      className="shrink-0 flex flex-col bg-[#0a0e1a]/90 border-t border-white/10 font-sans select-none"
      style={{ height: collapsed ? DOCK_HEADER_HEIGHT : height }}
    >
      {/* Dock sarlavhasi (yig'ilgan holatda 36px) */}
      <div className="h-9 shrink-0 flex items-center justify-between px-2 border-b border-white/10 bg-[#111720]">
        {/* a11y: aria-label yo'q — ko'rinadigan "3D ko'rinish" nom bo'lsin (Label in Name). */}
        <button
          onClick={() => setCollapsed((prev) => !prev)}
          aria-expanded={!collapsed}
          className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-300 hover:text-white transition-colors"
        >
          {collapsed ? <ChevronUp size={14} aria-hidden="true" /> : <ChevronDown size={14} aria-hidden="true" />}
          <Box size={13} aria-hidden="true" className="text-sky-400" />
          <span>{t('3D ko\u2018rinish', '3D view')}</span>
          {model && !collapsed && (
            <span className="ml-1 text-[10px] font-mono normal-case text-slate-500 truncate max-w-[220px]">
              {model.name}
            </span>
          )}
        </button>

        {!collapsed && (
          <div className="flex items-center gap-1.5">
            <div role="tablist" aria-label={t('Natija ko\u2018rinishlari', 'Result views')} className="flex items-center gap-0.5 bg-slate-950 p-0.5 rounded-lg border border-white/5 text-[11px]">
              <button
                role="tab"
                aria-selected={tab === '3d'}
                onClick={() => setTab('3d')}
                className={`px-2 py-0.5 rounded-md transition font-medium flex items-center gap-1 ${
                  tab === '3d' ? 'bg-slate-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
                }`}
              >
                <Box size={11} aria-hidden="true" />
                <span>3D</span>
              </button>
              <button
                role="tab"
                aria-selected={tab === 'render'}
                onClick={() => setTab('render')}
                className={`px-2 py-0.5 rounded-md transition font-medium flex items-center gap-1 ${
                  tab === 'render' ? 'bg-slate-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
                }`}
              >
                <ImageIcon size={11} aria-hidden="true" />
                <span>Render</span>
              </button>
            </div>
            {taskId && (
              <button
                onClick={() => setRefreshTick((v) => v + 1)}
                aria-label={t('Artefaktlarni yangilash', 'Refresh artifacts')}
                title={t('Yangilash', 'Refresh')}
                className={`p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white transition-colors ${loading ? 'animate-spin' : ''}`}
              >
                <RefreshCw size={12} />
              </button>
            )}
          </div>
        )}
      </div>

      {/* Tana: yig'ilganda unmount — 3D sikli to'xtaydi */}
      {!collapsed && (
        <div className="relative flex-1 min-h-0 flex flex-col">
          <div
            role="separator"
            aria-orientation="horizontal"
            aria-label={t('Dok balandligini o\u2018zgartirish', 'Resize dock')}
            onPointerDown={startDrag}
            className="absolute -top-1 left-0 right-0 h-2 cursor-row-resize z-10"
          />
          {tab === '3d' ? (
            modelUrl ? (
              <Model3DViewer url={modelUrl} lang={lang} />
            ) : (
              <div className="flex-1 flex items-center justify-center px-4 text-center text-[11px] text-slate-500">
                {taskId
                  ? loading
                    ? t('Artefaktlar yuklanmoqda...', 'Loading artifacts...')
                    : t(
                        'Bu vazifada 3D model (GLB) yo\u2018q. Render tabini ko\u2018ring.',
                        'No 3D model (GLB) for this task. Try the Render tab.'
                      )
                  : t('Vazifa tanlanmagan — 3D model shu yerda ko\u2018rinadi.', 'No task selected — the 3D model appears here.')}
              </div>
            )
          ) : renderUrl ? (
            <div className="flex-1 min-h-0 flex items-center justify-center bg-[#070b12] overflow-hidden">
              {/* eslint-disable-next-line @next/next/no-img-element -- artefakt rasm proksisidan keladi */}
              <img
                src={renderUrl}
                alt={t('3D render', '3D render')}
                className="max-w-full max-h-full object-contain"
              />
            </div>
          ) : (
            <div className="flex-1 flex items-center justify-center px-4 text-center text-[11px] text-slate-500">
              {taskId
                ? loading
                  ? t('Artefaktlar yuklanmoqda...', 'Loading artifacts...')
                  : t('Bu vazifada render rasmi yo\u2018q.', 'No render image for this task.')
                : t('Vazifa tanlanmagan — render shu yerda ko\u2018rinadi.', 'No task selected — the render appears here.')}
            </div>
          )}
          {error && (
            <div className="absolute left-2 top-2 px-2 py-1 rounded bg-rose-500/15 border border-rose-500/30 text-[10px] text-rose-300">
              {t('Artefakt xatosi: ', 'Artifact error: ')}
              {error}
            </div>
          )}
        </div>
      )}
    </section>
  );
};
