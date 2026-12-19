'use client';

import React, { useMemo, useState } from 'react';
import {
  Plus,
  Search,
  Pin,
  PinOff,
  Pencil,
  Trash2,
  Check,
  X,
  ChevronDown,
  PanelLeftOpen,
  PanelLeftClose,
  MessageSquare,
} from 'lucide-react';

export interface ChatSummary {
  id: number;
  title: string;
  engine?: string | null;
  pinned: boolean;
  created_at: string;
  updated_at: string;
  message_count?: number;
}

export interface EngineStateMeta {
  name?: string;
  state?: string;
  state_message?: string;
  available?: boolean;
  [key: string]: unknown;
}

interface ChatSidebarProps {
  chats: ChatSummary[];
  activeChatId: number | null;
  collapsed: boolean;
  engines: string[];
  engineInfo: Record<string, EngineStateMeta>;
  activeEngine: string;
  lang: 'uz' | 'en';
  onSelectChat: (id: number) => void;
  onNewChat: () => void;
  onRenameChat: (id: number, title: string) => void;
  onTogglePin: (id: number, pinned: boolean) => void;
  onDeleteChat: (id: number) => void;
  onSelectEngine: (key: string) => void;
  onToggleCollapsed: () => void;
  onRefreshEngines: () => void;
}

type DayBucket = 'today' | 'yesterday' | 'earlier';

const STATE_DOT: Record<string, string> = {
  ok: 'bg-emerald-400',
  auth: 'bg-amber-400',
  quota: 'bg-rose-500',
  missing: 'bg-slate-600',
};

const STATE_LABEL: Record<string, { uz: string; en: string }> = {
  ok: { uz: 'ishlaydi', en: 'ready' },
  auth: { uz: 'auth kerak', en: 'auth needed' },
  quota: { uz: 'kvota tugagan', en: 'quota exhausted' },
  missing: { uz: 'topilmadi', en: 'not installed' },
};

function dayBucket(iso: string): DayBucket {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return 'earlier';
  const now = new Date();
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const stamp = date.getTime();
  if (stamp >= startOfToday) return 'today';
  if (stamp >= startOfToday - 24 * 60 * 60 * 1000) return 'yesterday';
  return 'earlier';
}

function chatTitle(chat: ChatSummary, lang: 'uz' | 'en'): string {
  const title = (chat.title || '').trim();
  if (title) return title;
  return lang === 'uz' ? 'Nomsiz chat' : 'Untitled chat';
}

function normalizeState(state?: string): string {
  if (state === 'ok' || state === 'auth' || state === 'quota' || state === 'missing') return state;
  return 'missing';
}

export const ChatSidebar: React.FC<ChatSidebarProps> = ({
  chats,
  activeChatId,
  collapsed,
  engines,
  engineInfo,
  activeEngine,
  lang,
  onSelectChat,
  onNewChat,
  onRenameChat,
  onTogglePin,
  onDeleteChat,
  onSelectEngine,
  onToggleCollapsed,
  onRefreshEngines,
}) => {
  const [query, setQuery] = useState('');
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editValue, setEditValue] = useState('');
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null);
  const [engineMenuOpen, setEngineMenuOpen] = useState(false);

  const t = (uz: string, en: string) => (lang === 'uz' ? uz : en);

  const groups = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const filtered = chats.filter((chat) =>
      !needle || (chat.title || '').toLowerCase().includes(needle)
    );
    const buckets: Record<DayBucket, ChatSummary[]> = { today: [], yesterday: [], earlier: [] };
    for (const chat of filtered) {
      buckets[dayBucket(chat.updated_at || chat.created_at)].push(chat);
    }
    for (const key of ['today', 'yesterday', 'earlier'] as DayBucket[]) {
      buckets[key].sort((a, b) => Number(b.pinned) - Number(a.pinned));
    }
    const labels: Array<{ key: DayBucket; label: string }> = [
      { key: 'today', label: t('Bugun', 'Today') },
      { key: 'yesterday', label: t('Kecha', 'Yesterday') },
      { key: 'earlier', label: t('Oldingi', 'Earlier') },
    ];
    return labels
      .filter((item) => buckets[item.key].length > 0)
      .map((item) => ({ ...item, chats: buckets[item.key] }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chats, query, lang]);

  const activeMeta = engineInfo[activeEngine] || {};
  const activeState = normalizeState(activeMeta.state);

  const startRename = (chat: ChatSummary) => {
    setEditingId(chat.id);
    setEditValue(chat.title || '');
    setConfirmDeleteId(null);
  };

  const commitRename = (chat: ChatSummary) => {
    const next = editValue.trim();
    setEditingId(null);
    if (next && next !== (chat.title || '').trim()) {
      onRenameChat(chat.id, next);
    }
  };

  const toggleEngineMenu = () => {
    setEngineMenuOpen((prev) => {
      const next = !prev;
      if (next) onRefreshEngines();
      return next;
    });
  };

  const engineMenu = engineMenuOpen ? (
    <div
      role="listbox"
      aria-label={t('AI dvigatel tanlash', 'AI engine')}
      className={`absolute z-40 w-60 rounded-xl border border-white/15 bg-[#0f141d] shadow-2xl p-1 ${
        collapsed ? 'left-[52px] bottom-0' : 'left-2 right-2 bottom-12 w-auto'
      }`}
    >
      {engines.length === 0 ? (
        <div className="px-2 py-1.5 text-[11px] text-slate-500">—</div>
      ) : (
        engines.map((key) => {
          const meta = engineInfo[key] || {};
          const state = normalizeState(meta.state);
          const label = STATE_LABEL[state][lang];
          const isActive = key === activeEngine;
          return (
            <button
              key={key}
              role="option"
              aria-selected={isActive}
              aria-label={key}
              onClick={() => {
                onSelectEngine(key);
                setEngineMenuOpen(false);
              }}
              title={meta.state_message || label}
              className={`w-full flex items-center gap-2 px-2 py-1.5 rounded-lg text-left text-[11px] transition-colors ${
                isActive ? 'bg-slate-700/70 text-white' : 'text-slate-300 hover:bg-white/[0.06] hover:text-white'
              }`}
            >
              <span className={`w-2 h-2 rounded-full shrink-0 ${STATE_DOT[state]}`} aria-hidden="true" />
              <span className="flex-1 truncate font-mono">{key}</span>
              <span className="text-[10px] text-slate-500 shrink-0">{label}</span>
              {isActive && <Check size={12} className="text-emerald-300 shrink-0" aria-hidden="true" />}
            </button>
          );
        })
      )}
    </div>
  ) : null;

  if (collapsed) {
    return (
      <div className="flex-1 min-h-0 flex flex-col items-center py-2 gap-1.5 relative select-none">
        <button
          onClick={onToggleCollapsed}
          title={t('Chatlar panelini ochish', 'Expand chats panel')}
          aria-label={t('Chatlar panelini ochish', 'Expand chats panel')}
          aria-expanded={false}
          className="w-9 h-9 rounded-lg flex items-center justify-center text-slate-400 hover:text-white hover:bg-white/[0.06] transition-colors"
        >
          <PanelLeftOpen size={16} />
        </button>
        <button
          onClick={onNewChat}
          title={t('Yangi chat', 'New chat')}
          aria-label={t('Yangi chat', 'New chat')}
          className="w-9 h-9 rounded-lg flex items-center justify-center bg-sky-500/15 border border-sky-400/25 text-sky-300 hover:bg-sky-500/25 transition-colors"
        >
          <Plus size={16} />
        </button>
        <div className="w-6 h-px bg-white/10 my-0.5" />
        <div className="flex-1 min-h-0 w-full overflow-y-auto flex flex-col items-center gap-1 px-1">
          {chats.map((chat) => {
            const isActive = chat.id === activeChatId;
            const letter = (chat.title || '?').trim().charAt(0).toUpperCase() || '?';
            return (
              <button
                key={chat.id}
                onClick={() => onSelectChat(chat.id)}
                title={chatTitle(chat, lang)}
                aria-label={chatTitle(chat, lang)}
                aria-pressed={isActive}
                className={`w-8 h-8 rounded-lg text-[11px] font-semibold flex items-center justify-center shrink-0 transition-colors ${
                  isActive
                    ? 'bg-slate-600 text-white'
                    : 'bg-white/[0.04] text-slate-400 hover:text-white hover:bg-white/[0.08]'
                }`}
              >
                {letter}
              </button>
            );
          })}
        </div>
        <div className="relative">
          {engineMenu}
          <button
            onClick={toggleEngineMenu}
            title={`${activeEngine || 'engine'} — ${STATE_LABEL[activeState][lang]}`}
            aria-label={t('AI dvigatel tanlash', 'AI engine')}
            aria-haspopup="listbox"
            aria-expanded={engineMenuOpen}
            data-testid="engine-select"
            className="w-9 h-9 rounded-lg flex items-center justify-center hover:bg-white/[0.06] transition-colors"
          >
            <span className={`w-2.5 h-2.5 rounded-full ${STATE_DOT[activeState]}`} aria-hidden="true" />
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 min-h-0 flex flex-col select-none">
      {/* Sarlavha: yangi chat + qidiruv */}
      <div className="px-2.5 pt-2.5 pb-2 space-y-2 border-b border-white/10">
        <div className="flex items-center gap-1.5">
          <button
            onClick={onNewChat}
            className="flex-1 h-8 rounded-lg flex items-center justify-center gap-1.5 bg-sky-500/15 border border-sky-400/25 text-sky-200 text-[12px] font-medium hover:bg-sky-500/25 transition-colors"
          >
            <Plus size={14} aria-hidden="true" />
            <span>{t('Yangi chat', 'New chat')}</span>
          </button>
          <button
            onClick={onToggleCollapsed}
            title={t('Panelni yig\u2019ish', 'Collapse panel')}
            aria-label={t('Panelni yig\u2019ish', 'Collapse panel')}
            aria-expanded
            className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:text-white hover:bg-white/[0.06] transition-colors shrink-0"
          >
            <PanelLeftClose size={15} />
          </button>
        </div>
        <div className="relative">
          <Search
            size={13}
            aria-hidden="true"
            className="absolute left-2 top-1/2 -translate-y-1/2 text-slate-500 pointer-events-none"
          />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={t('Qidirish...', 'Search...')}
            aria-label={t('Chat qidirish', 'Search chats')}
            className="w-full h-7 pl-7 pr-2 rounded-lg bg-slate-950/70 border border-white/[0.07] text-[12px] text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-sky-500/50"
          />
        </div>
      </div>

      {/* Chatlar ro'yxati: Bugun / Kecha / Oldingi */}
      <div className="flex-1 min-h-0 overflow-y-auto px-1.5 py-2">
        {chats.length === 0 ? (
          <div className="px-2 py-6 text-center text-[11px] text-slate-500 leading-relaxed">
            {t('Hali chat yo\u2018q.', 'No chats yet.')}
            <br />
            {t('\u201cYangi chat\u201d ni bosing.', 'Click \u201cNew chat\u201d.')}
          </div>
        ) : groups.length === 0 ? (
          <div className="px-2 py-6 text-center text-[11px] text-slate-500">
            {t('Topilmadi', 'Nothing found')}
          </div>
        ) : (
          groups.map((group) => (
            <div key={group.key} className="mb-2">
              <p className="px-2 pt-1 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                {group.label}
              </p>
              <div className="flex flex-col gap-0.5">
                {group.chats.map((chat) => {
                  const isActive = chat.id === activeChatId;
                  const isEditing = editingId === chat.id;
                  const isConfirming = confirmDeleteId === chat.id;
                  return (
                    <div
                      key={chat.id}
                      className={`group flex items-center gap-1 rounded-lg px-2 py-1.5 transition-colors ${
                        isActive ? 'bg-slate-700/60 text-white' : 'text-slate-300 hover:bg-white/[0.05]'
                      }`}
                    >
                      {chat.pinned && !isEditing && (
                        <Pin size={11} aria-hidden="true" className="text-amber-300 shrink-0" />
                      )}
                      {isEditing ? (
                        <input
                          autoFocus
                          value={editValue}
                          onChange={(event) => setEditValue(event.target.value)}
                          onKeyDown={(event) => {
                            if (event.key === 'Enter') {
                              event.preventDefault();
                              commitRename(chat);
                            } else if (event.key === 'Escape') {
                              setEditingId(null);
                            }
                          }}
                          aria-label={t('Chat nomi', 'Chat name')}
                          className="flex-1 min-w-0 h-6 px-1.5 rounded bg-slate-950 border border-sky-500/50 text-[12px] text-slate-100 focus:outline-none"
                        />
                      ) : (
                        <button
                          onClick={() => {
                            onSelectChat(chat.id);
                            setConfirmDeleteId(null);
                          }}
                          title={chatTitle(chat, lang)}
                          className="flex-1 min-w-0 text-left text-[12px] truncate py-0.5 flex items-center gap-1.5"
                        >
                          <MessageSquare size={12} aria-hidden="true" className="text-slate-500 shrink-0" />
                          <span className="truncate">{chatTitle(chat, lang)}</span>
                        </button>
                      )}

                      {isEditing ? (
                        <>
                          <button
                            onClick={() => commitRename(chat)}
                            aria-label={t('Saqlash', 'Save')}
                            title={t('Saqlash', 'Save')}
                            className="p-1 rounded hover:bg-emerald-500/20 text-emerald-300 shrink-0"
                          >
                            <Check size={12} />
                          </button>
                          <button
                            onClick={() => setEditingId(null)}
                            aria-label={t('Bekor qilish', 'Cancel')}
                            title={t('Bekor qilish', 'Cancel')}
                            className="p-1 rounded hover:bg-white/10 text-slate-400 shrink-0"
                          >
                            <X size={12} />
                          </button>
                        </>
                      ) : (
                        <div
                          className={`items-center gap-0.5 shrink-0 ${
                            isConfirming ? 'flex' : 'hidden group-hover:flex'
                          }`}
                        >
                          {isConfirming ? (
                            <button
                              onClick={() => {
                                onDeleteChat(chat.id);
                                setConfirmDeleteId(null);
                              }}
                              aria-label={t('O\u2018chirishni tasdiqlash', 'Confirm delete')}
                              title={t('O\u2018chirishni tasdiqlash', 'Confirm delete')}
                              className="px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-300 text-[10px] hover:bg-rose-500/30"
                            >
                              {t('O\u2018chirish', 'Delete')}
                            </button>
                          ) : (
                            <>
                              <button
                                onClick={() => onTogglePin(chat.id, !chat.pinned)}
                                aria-label={chat.pinned ? t('Qadashni olib tashlash', 'Unpin') : t('Qadash', 'Pin')}
                                title={chat.pinned ? t('Qadashni olib tashlash', 'Unpin') : t('Qadash', 'Pin')}
                                className="p-1 rounded hover:bg-white/10 text-slate-400 hover:text-amber-300"
                              >
                                {chat.pinned ? <PinOff size={12} /> : <Pin size={12} />}
                              </button>
                              <button
                                onClick={() => startRename(chat)}
                                aria-label={t('Nomini o\u2018zgartirish', 'Rename')}
                                title={t('Nomini o\u2018zgartirish', 'Rename')}
                                className="p-1 rounded hover:bg-white/10 text-slate-400 hover:text-white"
                              >
                                <Pencil size={12} />
                              </button>
                              <button
                                onClick={() => setConfirmDeleteId(chat.id)}
                                aria-label={t('O\u2018chirish', 'Delete')}
                                title={t('O\u2018chirish', 'Delete')}
                                className="p-1 rounded hover:bg-rose-500/20 text-slate-400 hover:text-rose-300"
                              >
                                <Trash2 size={12} />
                              </button>
                            </>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          ))
        )}
      </div>

      {/* Dvigatel tanlagichi: holat nuqtalari bilan */}
      <div className="relative border-t border-white/10 p-2">
        {engineMenu}
        {/* a11y: aria-label ATAYLAB yo'q — ko'rinadigan matn (dvigatel + holat) accessible nom bo'lsin
            (WCAG 2.5.3 Label in Name: ko'rinadigan yozuv nomning ichida bo'lishi kerak). */}
        <button
          onClick={toggleEngineMenu}
          aria-haspopup="listbox"
          aria-expanded={engineMenuOpen}
          data-testid="engine-select"
          className="w-full flex items-center gap-2 px-2 py-1.5 rounded-lg bg-slate-950/60 border border-white/[0.07] hover:border-sky-500/40 transition-colors"
        >
          <span className={`w-2 h-2 rounded-full shrink-0 ${STATE_DOT[activeState]}`} aria-hidden="true" />
          <span className="flex-1 min-w-0 text-left">
            <span className="block text-[11px] font-mono text-slate-200 truncate">
              {activeEngine || t('dvigatel tanlanmagan', 'no engine')}
            </span>
            <span className="block text-[10px] text-slate-500 truncate">
              {STATE_LABEL[activeState][lang]}
            </span>
          </span>
          <ChevronDown
            size={13}
            aria-hidden="true"
            className={`text-slate-500 shrink-0 transition-transform ${engineMenuOpen ? 'rotate-180' : ''}`}
          />
        </button>
      </div>
    </div>
  );
};
