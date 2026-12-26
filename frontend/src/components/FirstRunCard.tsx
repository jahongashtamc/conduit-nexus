'use client';

import React, { useCallback } from 'react';
import {
  AlertCircle,
  CheckCircle,
  Loader2,
  Send,
  ShieldAlert,
} from 'lucide-react';

type Lang = 'uz' | 'en';

export type Onboarding = {
  token: { ok: boolean };
  engine: {
    active: string | null;
    available: boolean;
    state: string;
    state_message: string;
    name: string;
  };
  ok: boolean;
  hints: Array<{ code: string; uz: string; en: string }>;
};

type FirstRunCardProps = {
  lang: Lang;
  onboarding: Onboarding;
  onStart: () => Promise<void>;
  busy: boolean;
  status: 'idle' | 'working' | 'PASS' | 'FAIL' | 'BLOCKED' | null;
};

const T = (uz: string, en: string, lang: Lang) => (lang === 'en' ? en : uz);

export function FirstRunCard(props: FirstRunCardProps) {
  const { lang, onboarding, onStart, busy, status } = props;
  const ok = onboarding?.ok ?? false;

  const handleStart = useCallback(async () => {
    await onStart();
  }, [onStart]);

  const hintList = ok ? [] : (onboarding?.hints ?? []).map((h) => T(h.uz, h.en, lang));

  return (
    <section
      className="flex flex-col gap-2 p-3 rounded-xl border border-white/10 bg-slate-900/60 shrink-0"
      aria-label={T("Birinchi ishga tushirish kartasi", "First-run card", lang)}
    >
      <div className="flex items-start gap-2">
        {!ok ? (
          <ShieldAlert size={16} className="text-rose-400 shrink-0" />
        ) : (
          <CheckCircle size={16} className="text-emerald-400 shrink-0" />
        )}
        <div className="flex flex-col gap-0.5">
          <div className="font-semibold text-[11.5px] text-slate-200">
            {T("Birinchi vazifa", "First task", lang)}
          </div>
          <div className="text-[10.5px] text-slate-400 leading-relaxed">
            {T(
              "Hech qanday xabar hali yuborilmagan. Quyidagi standartqarrovli topshiriq bilan ilonchi ishga tushirilganligini tekshirishingiz mumkin:",
              "No messages yet. Run this standard acceptance task to verify first launch:",
              lang
            )}
          </div>
          <div className="mt-1.5 rounded border border-white/10 bg-slate-950/80 px-2 py-1 font-mono text-[10px] text-slate-300">
            qabul sinovi: ko‘k kvadrat ichida oq doira, 512x512
          </div>
        </div>
      </div>

      {ok ? (
        <button
          onClick={handleStart}
          disabled={busy || status === 'PASS'}
          className="mt-2 flex items-center justify-center gap-1.5 px-3 py-1.5 rounded border border-emerald-500/40 bg-emerald-500/10 text-[10.5px] text-emerald-300 hover:bg-emerald-500/20 hover:border-emerald-400 disabled:opacity-50 disabled:cursor-not-allowed shrink-0"
          aria-label={T("Birinchi vazifani yuborish", "Send first task", lang)}
        >
          {busy ? (
            <>
              <Loader2 size={11} className="animate-spin" />
              {T("Yuborilmoqda…", "Submitting…", lang)}
            </>
          ) : null}
          {status === 'PASS' ? (
            <>
              <CheckCircle size={11} className="text-emerald-400" />
              {T("Birinchi vazifa PASS", "First task PASS", lang)}
            </>
          ) : null}
          {!busy && status !== 'PASS' ? (
            <>
              <Send size={11} />
              {T("Birinchi vazifa yuborish", "Send first task", lang)}
            </>
          ) : null}
        </button>
      ) : (
        <div className="mt-2 rounded border border-rose-500/30 bg-rose-500/5 px-3 py-1.5 text-[10.5px] text-rose-300 shrink-0">
          <div className="flex items-start gap-1">
            <AlertCircle size={11} className="shrink-0 text-rose-400" />
            <span>
              {T(
                "Ilonchi ishga tushirilmagan. Quyidagi sabablarga ko'ra:",
                "First launch blocked. Causes:",
                lang
              )}
            </span>
          </div>
          <ul className="mt-0.5 list-disc list-inside text-[10px] text-rose-200 space-y-0.5">
            {hintList.map((h, i) => (
              <li key={i}>{h}</li>
            ))}
          </ul>
        </div>
      )}

      {status === 'working' && (
        <div className="mt-2 flex items-center gap-1.5 text-[10px] text-sky-300">
          <Loader2 size={11} className="animate-spin" />
          <span>{T("Vazifa yuborilmoqda, kuting…", "Task submitting, please wait…", lang)}</span>
        </div>
      )}
      {status === 'FAIL' && (
        <div className="mt-2 rounded border border-rose-500/30 bg-rose-500/5 px-3 py-1 text-[10px] text-rose-300 shrink-0">
          {T("Vazifa bajarilmadi (FAIL).", "Task failed (FAIL).", lang)}
        </div>
      )}
      {status === 'BLOCKED' && (
        <div className="mt-2 rounded border border-amber-500/30 bg-amber-500/5 px-3 py-1 text-[10px] text-amber-300 shrink-0">
          {T("Vazifa to'xtatildi (BLOCKED).", "Task stopped (BLOCKED).", lang)}
        </div>
      )}
    </section>
  );
}
