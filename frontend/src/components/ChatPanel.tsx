'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Send, MessageSquarePlus, RefreshCw, ExternalLink, Paperclip, Upload, X } from 'lucide-react';
import { buildPromptWithInput, defaultClipPrompt, INPUT_ACCEPT, uploadInput, type UploadedInput } from '@/lib/inputs';
import { FirstRunCard } from '@/components/FirstRunCard';

export interface ChatTaskSummary {
  task_id?: string;
  title?: string;
  status?: string;
  target_agent?: string;
  evidence?: string;
  screenshot_url?: string;
}

export interface ChatMessage {
  id: number;
  chat_id: number;
  role: string;
  content: string;
  task_id?: string | null;
  created_at: string;
  task?: ChatTaskSummary | null;
}

interface ChatPanelProps {
  chatId: number | null;
  chatTitle?: string;
  messages: ChatMessage[];
  sending: boolean;
  error?: string | null;
  lang: 'uz' | 'en';
  onSend: (content: string) => void;
  onNewChat: () => void;
  onOpenTask?: (taskId: string) => void;
  onRefresh?: () => void;
  /** Birinchi-ishga-tushirish kartasi (boshqaruvchi sahifadan). */
  onboarding?: {
    token: { ok: boolean };
    engine: { active: string | null; available: boolean; state: string; state_message: string; name: string };
    ok: boolean;
    hints: Array<{ code: string; uz: string; en: string }>;
  };
  onStart?: () => Promise<void>;
  busy?: boolean;
  status?: 'idle' | 'working' | 'PASS' | 'FAIL' | 'BLOCKED' | null;
}

function statusStyle(status?: string): string {
  const value = (status || '').toUpperCase();
  if (value === 'PASS') return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
  if (value === 'FAIL') return 'bg-rose-500/15 text-rose-300 border-rose-500/30';
  if (value === 'BLOCKED') return 'bg-amber-500/15 text-amber-300 border-amber-500/30';
  if (value === 'WORKING' || value === 'RUNNING' || value === 'IDLE') {
    return 'bg-sky-500/15 text-sky-300 border-sky-500/30';
  }
  return 'bg-slate-500/15 text-slate-300 border-white/10';
}

export const ChatPanel: React.FC<ChatPanelProps> = ({
  chatId,
  chatTitle,
  messages,
  sending,
  error,
  lang,
  onSend,
  onNewChat,
  onOpenTask,
  onRefresh,
  onboarding,
  onStart,
  busy,
  status,
}) => {
  const [draft, setDraft] = useState('');
  const [attached, setAttached] = useState<UploadedInput | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');
  const listRef = useRef<HTMLDivElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const t = (uz: string, en: string) => (lang === 'uz' ? uz : en);

  // Yangi xabar kelganda ro'yxatni pastga surib boramiz.
  useEffect(() => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages.length, chatId]);

  const submit = () => {
    const text = draft.trim();
    if (!text || sending || uploading) return;
    onSend(buildPromptWithInput(text, attached?.path));
    setDraft('');
    setAttached(null);
    setUploadError('');
  };

  const uploadFile = async (file: File) => {
    setUploading(true);
    setUploadError('');
    try {
      const uploaded = await uploadInput(file);
      setAttached(uploaded);
      setDraft((prev) => (prev.trim() ? prev : defaultClipPrompt(uploaded.name)));
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : t('Yuklash xatosi', 'Upload error'));
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  return (
    <div className="flex-1 min-h-0 flex flex-col bg-[#0a0e1a]/80 font-sans">
      {/* Chat sarlavhasi */}
      <div className="h-9 px-3 shrink-0 border-b border-white/10 flex items-center justify-between bg-[#111720]">
        <span className="text-[11px] font-semibold text-slate-200 uppercase tracking-wide truncate">
          {chatId ? chatTitle || t('Chat', 'Chat') : t('Chat', 'Chat')}
        </span>
        <div className="flex items-center gap-1 shrink-0">
          {chatId && onRefresh && (
            <button
              onClick={onRefresh}
              title={t('Yangilash', 'Refresh')}
              aria-label={t('Chatni yangilash', 'Refresh chat')}
              className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
            >
              <RefreshCw size={12} />
            </button>
          )}
          <button
            onClick={onNewChat}
            title={t('Yangi chat', 'New chat')}
            aria-label={t('Yangi chat', 'New chat')}
            className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
          >
            <MessageSquarePlus size={13} />
          </button>
        </div>
      </div>

      {/* Xabarlar */}
      <div ref={listRef} className="flex-1 min-h-0 overflow-y-auto px-3 py-3 space-y-2">
        {!chatId ? (
          <div className="h-full flex flex-col items-center justify-center text-center gap-2 px-4">
            <p className="text-[12px] text-slate-400">
              {t('Chat tanlanmagan.', 'No chat selected.')}
            </p>
            <p className="text-[11px] text-slate-500 leading-relaxed">
              {t(
                'Xabar yozing — yangi chat avtomatik ochiladi va vazifa yaratiladi.',
                'Type a message — a new chat opens automatically and a task is created.'
              )}
            </p>
          </div>
        ) : messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center gap-1.5 px-4">
            <p className="text-[12px] text-slate-400">
              {t('Bu chat hali bo\u2018sh.', 'This chat is empty.')}
            </p>
            <p className="text-[11px] text-slate-500 leading-relaxed">
              {t(
                'Xabar yozing — studio vazifa yaratadi, natija markazdagi \u201c3D ko\u2018rinish\u201d dokida ochiladi.',
                'Send a message — the studio creates a task and shows the result in the center \u201c3D view\u201d dock.'
              )}
            </p>
          </div>
        ) : (
          messages.map((message) => {
            const isUser = message.role === 'user';
            const task = message.task;
            return (
              <div
                key={message.id}
                className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[88%] rounded-xl border px-3 py-2 text-[12.5px] leading-relaxed ${
                    isUser
                      ? 'bg-sky-500/15 border-sky-400/25 text-slate-100'
                      : 'bg-slate-800/70 border-white/10 text-slate-200'
                  }`}
                >
                  <p className="whitespace-pre-wrap break-words">{message.content}</p>
                  {message.task_id && (
                    <div className="mt-2 pt-1.5 border-t border-white/10 flex flex-wrap items-center gap-1.5">
                      <span
                        className={`px-1.5 py-0.5 rounded border text-[10px] font-mono ${statusStyle(
                          task?.status
                        )}`}
                      >
                        {task?.status || t('vazifa', 'task')}
                      </span>
                      {task?.target_agent && (
                        <span className="text-[10px] font-mono text-slate-400">{task.target_agent}</span>
                      )}
                      <span className="text-[10px] font-mono text-slate-500">{message.task_id}</span>
                      {onOpenTask && (
                        <button
                          onClick={() => onOpenTask(message.task_id || '')}
                          className="ml-auto flex items-center gap-0.5 text-[10px] text-sky-300 hover:text-sky-200"
                        >
                          <span>{t('Natijani ochish', 'Open result')}</span>
                          <ExternalLink size={10} aria-hidden="true" />
                        </button>
                      )}
                      {task?.evidence && (
                        <p className="w-full text-[10.5px] text-slate-400 line-clamp-2 font-mono">
                          {task.evidence}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}
      {(!chatId || messages.length === 0 || !messages.some((m) => m.task_id)) && (
        <FirstRunCard
          lang={lang}
          onboarding={onboarding}
          onStart={onStart}
          busy={busy || sending}
          status={status}
        />
      )}
      </div>

      {error && (
        <div className="px-3 py-1.5 text-[11px] text-rose-300 bg-rose-500/10 border-t border-rose-500/20 shrink-0">
          {error}
        </div>
      )}

      {/* Kiritish maydoni */}
      <form
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
        className="shrink-0 border-t border-white/10 bg-slate-950/95 p-2 flex flex-col gap-1.5"
      >
        {(attached || uploading || uploadError) && (
          <div className="flex flex-wrap items-center gap-1.5">
            {attached && (
              <span
                data-testid="chat-attachment"
                className="flex items-center gap-1 min-w-0 rounded-md border border-white/10 bg-slate-900/80 px-1.5 py-1 text-[11px] text-slate-300"
              >
                <Paperclip size={11} aria-hidden="true" className="shrink-0 text-slate-500" />
                <span className="font-mono truncate max-w-[140px]" title={attached.name}>
                  {attached.name}
                </span>
                <span className="shrink-0 text-slate-500">
                  {Math.max(1, Math.round(attached.size / 1024))} KB
                </span>
                <button
                  type="button"
                  onClick={() => setAttached(null)}
                  aria-label={t('Faylni olib tashlash', 'Remove file')}
                  data-testid="chat-attachment-remove"
                  className="shrink-0 p-0.5 rounded text-slate-400 hover:text-white hover:bg-white/10 transition"
                >
                  <X size={11} aria-hidden="true" />
                </button>
              </span>
            )}
            {uploading && (
              <span role="status" className="text-[11px] text-sky-300">
                {t('Yuklanmoqda...', 'Uploading...')}
              </span>
            )}
            {uploadError && (
              <p role="alert" className="text-[11px] text-rose-300">
                {uploadError}
              </p>
            )}
          </div>
        )}
        <div className="flex items-end gap-2">
          <input
            ref={fileInputRef}
            type="file"
            className="hidden"
            accept={INPUT_ACCEPT}
            data-testid="chat-upload-input"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void uploadFile(file);
            }}
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading || sending}
            aria-label={t('Video yuklash', 'Upload video')}
            title={t('Video yuklash', 'Upload video')}
            data-testid="chat-upload"
            className="h-9 w-9 shrink-0 rounded-lg border border-white/10 bg-slate-900/80 text-slate-400 hover:text-white hover:border-sky-500/40 disabled:opacity-40 flex items-center justify-center transition"
          >
            <Upload size={14} aria-hidden="true" />
          </button>
          <textarea
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                submit();
              }
            }}
            rows={2}
            placeholder={t(
              'Vazifa yozing... (Enter — yuborish, Shift+Enter — yangi qator)',
              'Write a task... (Enter to send, Shift+Enter for a new line)'
            )}
            aria-label={t('Xabar', 'Message')}
            data-testid="chat-input"
            className="flex-1 min-w-0 resize-none rounded-lg bg-slate-900/80 border border-white/10 px-2.5 py-1.5 text-[12.5px] text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-sky-500/50 font-sans"
          />
          <button
            type="submit"
            disabled={sending || uploading || !draft.trim()}
            data-testid="chat-send"
            className="h-9 px-3 rounded-lg btn-accent text-white text-[12px] font-medium flex items-center gap-1.5 disabled:opacity-40 transition"
            title={t('Yuborish', 'Send')}
          >
            <Send size={13} aria-hidden="true" />
            <span>{sending ? t('Yuborilmoqda...', 'Sending...') : t('Yuborish', 'Send')}</span>
          </button>
        </div>
      </form>
    </div>
  );
};
