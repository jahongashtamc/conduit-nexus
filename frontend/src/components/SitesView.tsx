'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
  ArrowDown,
  ArrowUp,
  Box,
  ExternalLink,
  Globe2,
  Layers,
  Loader2,
  Pencil,
  Plus,
  Save,
  Sparkles,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { motion } from 'framer-motion';
import { Language } from '@/lib/translations';

interface SiteSummary {
  slug: string;
  brand: string;
  label: string;
  niche: string;
  layout: string;
  three_d: boolean;
  goal: string;
  created_at: string;
  url: string;
  preview_url: string;
  file_count: number;
}

export default function SitesView({ lang }: { lang: Language }) {
  const [sites, setSites] = useState<SiteSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [goal, setGoal] = useState('');
  // 60-bo'lim: standart — super sayt (3D). Chip faqat opt-out uchun.
  const [threeD, setThreeD] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  // B2: sayt tuzilmasi muharriri (bloklar tartibi + matn).
  const [specDraft, setSpecDraft] = useState<{
    slug: string;
    brand: string;
    blocks: string[];
    density: string;
    headline: string;
    subhead: string;
  } | null>(null);
  const [specBusy, setSpecBusy] = useState(false);
  const [specError, setSpecError] = useState<string | null>(null);

  const [logoBusy, setLogoBusy] = useState<string | null>(null);
  const [logoError, setLogoError] = useState('');

  const uploadLogo = async (slug: string, file: File) => {
    setLogoBusy(slug);
    setLogoError('');
    try {
      const form = new FormData();
      form.append('file', file);
      const response = await fetch(`/api/sites/${slug}/logo`, { method: 'POST', body: form });
      const data = (await response.json().catch(() => ({}))) as { detail?: string };
      if (!response.ok) {
        throw new Error(data.detail || `Logo yuklanmadi (${response.status})`);
      }
      await load();
    } catch (err) {
      setLogoError(err instanceof Error ? err.message : 'Logo yuklanmadi');
    } finally {
      setLogoBusy(null);
    }
  };

  const load = useCallback(async () => {
    try {
      const res = await fetch('/api/sites');
      const data = await res.json();
      setSites(Array.isArray(data.sites) ? data.sites : []);
      setError(null);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // Sinxron setState effekt ichida kaskad render beradi — keyingi tick'ga suramiz.
    const kickoff = window.setTimeout(load, 0);
    return () => window.clearTimeout(kickoff);
  }, [load]);

  useEffect(() => {
    // A11y: Escape tuzilma muharririni yopadi (fonni bosish bilan bir xil yo'l).
    // Ilgari modal faqat sichqoncha bilan yopilardi — klaviaturadan chiqib bo'lmasdi.
    if (!specDraft) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setSpecDraft(null);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [specDraft]);

  const specBlockTypes = ['hero', 'stats', 'features', 'showcase', 'pricing', 'quote', 'faq', 'cta'];
  const specLabels: Record<string, string> = {
    hero: 'Hero',
    stats: 'Statistika',
    features: 'Imkoniyatlar',
    showcase: 'Ishlar / taomlar',
    pricing: 'Narxlar',
    quote: 'Mijoz fikri',
    faq: 'Savol-javob',
    cta: 'Chaqiruv',
  };

  const openSpecEditor = async (slug: string, brand: string) => {
    setSpecError(null);
    setSpecBusy(true);
    try {
      const res = await fetch(`/api/sites/${slug}/spec`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Tuzilma olinmadi');
      setSpecDraft({
        slug,
        brand,
        blocks: Array.isArray(data.blocks) ? data.blocks : [],
        density: data.density || 'regular',
        headline: data.copy?.headline || '',
        subhead: data.copy?.subhead || '',
      });
    } catch (e) {
      setSpecError(String(e));
    } finally {
      setSpecBusy(false);
    }
  };

  const moveBlock = (index: number, delta: number) => {
    setSpecDraft((prev) => {
      if (!prev) return prev;
      const target = index + delta;
      if (target < 0 || target >= prev.blocks.length) return prev;
      const blocks = [...prev.blocks];
      [blocks[index], blocks[target]] = [blocks[target], blocks[index]];
      return { ...prev, blocks };
    });
  };

  const removeBlock = (index: number) => {
    setSpecDraft((prev) => (prev ? { ...prev, blocks: prev.blocks.filter((_, i) => i !== index) } : prev));
  };

  const addBlock = (type: string) => {
    setSpecDraft((prev) => (prev && !prev.blocks.includes(type) ? { ...prev, blocks: [...prev.blocks, type] } : prev));
  };

  // 78.3: saqlangach preview iframe keshni chetlab o'tishi uchun versiya.
  const [previewNonce, setPreviewNonce] = useState(0);
  const saveSpec = async () => {
    if (!specDraft || specBusy) return;
    setSpecBusy(true);
    setSpecError(null);
    try {
      const res = await fetch(`/api/sites/${specDraft.slug}/spec`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          blocks: specDraft.blocks,
          density: specDraft.density,
          copy: { headline: specDraft.headline, subhead: specDraft.subhead },
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Saqlanmadi');
      setNotice(lang === 'uz' ? 'Sayt tuzilmasi saqlandi va qayta yig\'ildi.' : 'Site structure saved and rebuilt.');
      setSpecDraft(null);
      await load();
      setPreviewNonce((value) => value + 1);
    } catch (e) {
      setSpecError(String(e));
    } finally {
      setSpecBusy(false);
    }
  };

  const createSite = async () => {    const text = goal.trim();
    if (!text || busy) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      // 60-bo'lim: standart super sayt — 3D har doim yoqilgan. Chip o'chirilsa
      // talabga aniq "oddiy sayt" qo'shiladi (site_builder._detect_plain).
      const has3d = /3d|uch o'lcham|webgl|super sayt/i.test(text);
      const hasPlain = /oddiy sayt|sodda sayt|statik|3dsiz/i.test(text);
      const request = threeD
        ? has3d || hasPlain ? text : `${text} Super sayt: 3D rejim, WebGL sahna bilan.`
        : hasPlain ? text : `${text} Oddiy sayt (3D siz).`;
      const res = await fetch('/api/sites', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ goal: request, measure: true }),
      });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail.detail || `HTTP ${res.status}`);
      }
      const data = await res.json();
      const quality = data.quality || {};
      const bits = [
        data.three_d ? t.threeD : null,
        quality.overflow === 0 ? t.noOverflow : quality.overflow ? `${quality.overflow}px overflow` : null,
        Array.isArray(quality.console_errors) && quality.console_errors.length === 0 ? t.noErrors : null,
      ].filter(Boolean);
      setNotice(`${data.brand} — ${t.created}${bits.length ? ` · ${bits.join(' · ')}` : ''}`);
      setGoal('');
      setThreeD(true);
      setIsFormOpen(false);
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  const removeSite = async (slug: string) => {
    if (!window.confirm(t.confirmDelete)) return;
    setBusy(true);
    try {
      const res = await fetch(`/api/sites/${slug}`, { method: 'DELETE' });
      if (!res.ok && res.status !== 404) throw new Error(`HTTP ${res.status}`);
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  const t = {
    title: lang === 'uz' ? 'Saytlar' : 'Sites',
    subtitle:
      lang === 'uz'
        ? "Talab yozing — studiya super sayt yaratadi: brend, rang, boy bo'limlar va haqiqiy 3D sahna. Tayyor saytni shu yerda ko'rish, tahrirlash va yuklab olish mumkin."
        : 'Describe it and the studio builds a super site: brand, colours, rich sections and a real 3D scene. Preview, edit and download it right here.',
    newSite: lang === 'uz' ? 'Yangi sayt' : 'New site',
    goal: lang === 'uz' ? 'Sayt talabi' : 'Site brief',
    goalPlaceholder:
      lang === 'uz'
        ? "Masalan: Bahor gullar do'koni uchun sayt: buketlar, yetkazib berish, narxlar. Brend rangi #C99A47."
        : 'e.g. A site for Bahor flower shop: bouquets, delivery, pricing. Brand colour #C99A47.',
    threeD: lang === 'uz' ? 'Super sayt (3D)' : 'Super site (3D)',
    threeDHint:
      lang === 'uz'
        ? "Har doim 3D sahna, scroll-reveal va boy tarkib. O'chirsangiz oddiy sayt."
        : 'Always 3D scene, scroll reveals and rich sections. Turn off for a plain site.',
    create: lang === 'uz' ? 'Yaratish' : 'Create',
    creating: lang === 'uz' ? 'Yaratilmoqda…' : 'Creating…',
    cancel: lang === 'uz' ? 'Bekor qilish' : 'Cancel',
    empty: lang === 'uz' ? "Hali sayt yo'q. Birinchisini yarating." : 'No sites yet. Create the first one.',
    open: lang === 'uz' ? 'Ochish' : 'Open',
    edit: lang === 'uz' ? 'Tahrirlash' : 'Edit',
    remove: lang === 'uz' ? "O'chirish" : 'Delete',
    confirmDelete: lang === 'uz' ? "Saytni o'chirishni tasdiqlaysizmi?" : 'Delete this site?',
    created: lang === 'uz' ? 'sayt yaratildi' : 'site created',
    noOverflow: lang === 'uz' ? "toshish yo'q" : 'no overflow',
    noErrors: lang === 'uz' ? 'JS xatosi yo\u2018q' : 'no JS errors',
    files: lang === 'uz' ? 'fayl' : 'files',
  };

  return (
    <div className="h-full overflow-y-auto p-5 space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-white flex items-center gap-2">
            <Globe2 className="w-5 h-5 text-sky-300" />
            {t.title}
          </h1>
          <p className="text-[12px] text-slate-400 max-w-3xl mt-1 leading-relaxed">{t.subtitle}</p>
        </div>
        <button
          onClick={() => setIsFormOpen((v) => !v)}
          className="shrink-0 flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-[12px] font-medium transition"
        >
          {isFormOpen ? <X className="w-3.5 h-3.5" /> : <Plus className="w-3.5 h-3.5" />}
          {isFormOpen ? t.cancel : t.newSite}
        </button>
      </div>

      {isFormOpen && (
        <div className="rounded-xl border border-white/10 bg-[#0b1120] p-4 space-y-3">
          <label className="block text-[11px] text-slate-400" htmlFor="site-goal">
            {t.goal}
          </label>
          <textarea
            id="site-goal"
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder={t.goalPlaceholder}
            rows={3}
            className="w-full rounded-lg bg-slate-950/60 border border-white/10 px-3 py-2 text-[12px] text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-sky-500/60"
          />
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => setThreeD((v) => !v)}
              aria-pressed={threeD}
              className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-[11px] font-medium transition ${
                threeD
                  ? 'border-sky-400/60 bg-sky-500/15 text-sky-200'
                  : 'border-white/10 bg-white/5 text-slate-300 hover:bg-white/10'
              }`}
            >
              <Box className="w-3.5 h-3.5" />
              {t.threeD}
            </button>
            <span className="text-[10px] text-slate-500">{t.threeDHint}</span>
            <button
              onClick={createSite}
              disabled={busy || !goal.trim()}
              className="ml-auto flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 text-white text-[12px] font-medium transition"
            >
              {busy ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
              {busy ? t.creating : t.create}
            </button>
          </div>
        </div>
      )}

      {notice && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-[12px] text-emerald-200">
          {notice}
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
      ) : sites.length === 0 ? (
        <div className="rounded-xl border border-dashed border-white/10 p-8 text-center text-[12px] text-slate-500">
          {t.empty}
        </div>
      ) : (
        <div className="grid gap-3 xl:grid-cols-2">
          {logoError && (
            <p role="alert" className="col-span-full text-[11px] text-rose-300">{logoError}</p>
          )}
          {sites.map((site, index) => (
            <motion.article
              key={site.slug}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.25, delay: Math.min(index * 0.05, 0.3) }}
              className="rounded-xl border border-white/10 bg-[#0b1120] overflow-hidden">
              {/* Preview — iframe faqat ko'rsatish uchun; ustidagi havola saytni yangi tabda ochadi.
                  Shu bilan iframe ichidagi scroll sahifa scroll'ini o'g'irlamaydi. */}
              <div className="relative h-44 bg-slate-950 border-b border-white/10">
                <iframe
                  src={`${site.url}?v=${previewNonce}`}
                  title={site.brand}
                  loading="lazy"
                  tabIndex={-1}
                  aria-hidden="true"
                  className="w-full h-full pointer-events-none opacity-90"
                />
                <a
                  href={site.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={`${t.open}: ${site.brand}`}
                  className="absolute inset-0 group flex items-end justify-end p-2 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-400"
                >
                  <span className="flex items-center gap-1 rounded-md bg-black/60 px-2 py-1 text-[10px] text-slate-100 opacity-0 group-hover:opacity-100 transition">
                    <ExternalLink className="w-3 h-3" />
                    {t.open}
                  </span>
                </a>
              </div>

              <div className="p-4 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="text-[13px] font-semibold text-white truncate">{site.brand}</h3>
                    <p className="text-[11px] text-slate-500 line-clamp-2 mt-0.5">{site.goal}</p>
                  </div>
                  {site.three_d && (
                    <span className="shrink-0 flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded border border-sky-400/50 bg-sky-500/15 text-sky-200">
                      <Box className="w-3 h-3" />
                      3D
                    </span>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-1.5 text-[10px] text-slate-400">
                  <span className="px-1.5 py-0.5 rounded border border-white/10 bg-white/5">{site.label || site.niche}</span>
                  <span className="px-1.5 py-0.5 rounded border border-white/10 bg-white/5">{site.layout}</span>
                  <span className="px-1.5 py-0.5 rounded border border-white/10 bg-white/5">
                    {site.file_count} {t.files}
                  </span>
                  {site.created_at && <span className="text-slate-600">{site.created_at}</span>}
                </div>

                <div className="flex items-center gap-2 pt-1">
                  <a
                    href={site.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-[11px] text-slate-200 transition"
                  >
                    <ExternalLink className="w-3 h-3" />
                    {t.open}
                  </a>
                  <a
                    href={`${site.url}?edit=1`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-[11px] text-slate-200 transition"
                  >
                    <Pencil className="w-3 h-3" />
                    {t.edit}
                  </a>
                  <label
                    className="flex cursor-pointer items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-[11px] text-slate-200 transition"
                    aria-label={`Logo: ${site.brand}`}
                  >
                    <Upload className="w-3 h-3" />
                    {logoBusy === site.slug
                      ? (lang === 'uz' ? 'Yuklanmoqda...' : 'Uploading...')
                      : 'Logo'}
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      className="hidden"
                      disabled={logoBusy !== null}
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) void uploadLogo(site.slug, file);
                        e.target.value = '';
                      }}
                    />
                  </label>
                  <button
                    onClick={() => void openSpecEditor(site.slug, site.brand)}
                    disabled={specBusy || busy}
                    aria-label={`Tuzilma: ${site.brand}`}
                    className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 disabled:opacity-40 text-[11px] text-slate-200 transition"
                  >
                    <Layers className="w-3 h-3" />
                    {lang === 'uz' ? 'Tuzilma' : 'Structure'}
                  </button>
                  <button
                    onClick={() => removeSite(site.slug)}
                    disabled={busy}
                    aria-label={`${t.remove}: ${site.brand}`}
                    className="ml-auto flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-rose-500/30 bg-rose-500/10 hover:bg-rose-500/20 disabled:opacity-40 text-[11px] text-rose-200 transition"
                  >
                    <Trash2 className="w-3 h-3" />
                    {t.remove}
                  </button>
                </div>
              </div>
            </motion.article>
          ))}
        </div>
      )}

      {specDraft && (
        <div
          className="fixed inset-0 z-[80] flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm"
          role="presentation"
          onClick={() => setSpecDraft(null)}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Sayt tuzilmasi"
            onClick={(event) => event.stopPropagation()}
            className="w-full max-w-lg space-y-3 rounded-xl border border-white/10 bg-[#0b1120] p-4"
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="text-sm font-semibold text-white">{lang === 'uz' ? 'Sayt tuzilmasi' : 'Site structure'}</h2>
                <p className="text-[11px] text-slate-500">{specDraft.brand}</p>
              </div>
              <button
                onClick={() => setSpecDraft(null)}
                aria-label={lang === 'uz' ? 'Yopish' : 'Close'}
                className="rounded-md border border-white/10 bg-white/5 p-1.5 text-slate-300 hover:bg-white/10"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>

            <ul className="max-h-56 space-y-1 overflow-y-auto pr-1">
              {specDraft.blocks.map((block, index) => (
                <li key={`${block}-${index}`} className="flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-2 py-1.5">
                  <span className="w-5 text-[10px] text-slate-500">{index + 1}</span>
                  <span className="flex-1 truncate text-[11px] text-slate-200">{specLabels[block] || block}</span>
                  <button onClick={() => moveBlock(index, -1)} disabled={index === 0} aria-label="Yuqoriga" className="rounded p-1 text-slate-400 hover:bg-white/10 disabled:opacity-30">
                    <ArrowUp className="h-3 w-3" />
                  </button>
                  <button onClick={() => moveBlock(index, 1)} disabled={index === specDraft.blocks.length - 1} aria-label="Pastga" className="rounded p-1 text-slate-400 hover:bg-white/10 disabled:opacity-30">
                    <ArrowDown className="h-3 w-3" />
                  </button>
                  <button onClick={() => removeBlock(index)} aria-label="Olib tashlash" className="rounded p-1 text-rose-300 hover:bg-rose-500/20">
                    <Trash2 className="h-3 w-3" />
                  </button>
                </li>
              ))}
            </ul>

            <div className="flex flex-wrap gap-1.5">
              {specBlockTypes
                .filter((type) => !specDraft.blocks.includes(type))
                .map((type) => (
                  <button
                    key={type}
                    onClick={() => addBlock(type)}
                    className="flex items-center gap-1 rounded-md border border-white/10 bg-white/5 px-2 py-1 text-[10px] text-slate-300 hover:bg-white/10"
                  >
                    <Plus className="h-3 w-3" />
                    {specLabels[type] || type}
                  </button>
                ))}
            </div>

            <div className="flex items-center gap-2">
              <label htmlFor="site-density" className="text-[11px] text-slate-400">
                {lang === 'uz' ? 'Zichlik' : 'Density'}
              </label>
              <select
                id="site-density"
                value={specDraft.density}
                onChange={(event) => setSpecDraft({ ...specDraft, density: event.target.value })}
                className="rounded-md border border-white/10 bg-[#0b1120] px-2 py-1 text-[11px] text-slate-200"
              >
                <option value="compact">compact</option>
                <option value="regular">regular</option>
                <option value="airy">airy</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="site-headline" className="text-[11px] text-slate-400">
                {lang === 'uz' ? 'Sarlavha' : 'Headline'}
              </label>
              <input
                id="site-headline"
                value={specDraft.headline}
                onChange={(event) => setSpecDraft({ ...specDraft, headline: event.target.value })}
                className="w-full rounded-md border border-white/10 bg-[#0b1120] px-2 py-1.5 text-[11px] text-slate-200"
              />
              <label htmlFor="site-subhead" className="text-[11px] text-slate-400">
                {lang === 'uz' ? 'Qisqa tavsif' : 'Subhead'}
              </label>
              <textarea
                id="site-subhead"
                value={specDraft.subhead}
                onChange={(event) => setSpecDraft({ ...specDraft, subhead: event.target.value })}
                rows={2}
                className="w-full rounded-md border border-white/10 bg-[#0b1120] px-2 py-1.5 text-[11px] text-slate-200"
              />
            </div>

            {specError && <p className="text-[11px] text-rose-300">{specError}</p>}

            <div className="flex items-center justify-end gap-2 pt-1">
              <button
                onClick={() => setSpecDraft(null)}
                className="rounded-lg border border-white/10 px-3 py-1.5 text-[11px] text-slate-300 hover:bg-white/10"
              >
                {lang === 'uz' ? 'Bekor qilish' : 'Cancel'}
              </button>
              <button
                onClick={() => void saveSpec()}
                disabled={specBusy}
                className="flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-1.5 text-[11px] font-medium text-white hover:bg-sky-400 disabled:opacity-50"
              >
                {specBusy ? <Loader2 className="h-3 w-3 animate-spin" /> : <Save className="h-3 w-3" />}
                {lang === 'uz' ? 'Saqlash' : 'Save'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
