'use client';

import React, { useEffect, useRef, useState, useCallback } from 'react';
import '@xterm/xterm/css/xterm.css';
import { Terminal as TerminalIcon, Play, Trash2, CornerDownLeft, Power, RefreshCw, Sparkles } from 'lucide-react';
import { backendWsUrl, getWsTicket, messageType } from '@/lib/wsTicket';

interface Window1TerminalProps {
  lang: 'uz' | 'en';
  /** 93.4: Chat tabi ochiq paytda terminal DOM'da qoladi, lekin yashirin (display:none).
   *  Yashirin paytda fit()/resize yuborilmaydi; qayta ko'ringanda fit + resize. */
  hidden?: boolean;
}

// Namuna: asosiy agent vazifani subagentga topshiradi va natijani kuzatadi.
const DEMO_AGENT_PROMPT =
  "Blender'da oddiy 3D kub yarat. Ishni `conduit run sculptor \"...\"` bilan topshir, " +
  "`conduit watch <task_id>` bilan kuzat, `conduit result` bilan natijani xabar qil.";

export const Window1Terminal: React.FC<Window1TerminalProps> = ({ lang, hidden = false }) => {
  const terminalRef = useRef<HTMLDivElement>(null);
  const hiddenRef = useRef(hidden);
  const xtermInstanceRef = useRef<import('@xterm/xterm').Terminal | null>(null);
  const fitAddonRef = useRef<import('@xterm/addon-fit').FitAddon | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const [termStatus, setTermStatus] = useState<'connecting' | 'connected' | 'disconnected'>('connecting');
  const [retrySeconds, setRetrySeconds] = useState<number>(1);
  const [inputCmd, setInputCmd] = useState<string>('');
  const [history, setHistory] = useState<string[]>([]);
  const [historyIndex, setHistoryIndex] = useState<number>(-1);
  // Programmatik buyruq (run) yuborilgandan keyingi guard oynasi: xterm.js
  // terminal so'rovlariga (DA/DSR) avtomatik javob qaytaradi; bu javoblar
  // backend'da buyruq yozilishi bilan race'ga kirib PowerShell kiritishini
  // buzadi. Shu oyna ichida sof escape-javoblar yuborilmaydi.
  const suppressUntilRef = useRef<number>(0);

  useEffect(() => {
    hiddenRef.current = hidden;
  }, [hidden]);

  // 93.4: Chat tabidan Terminalga qaytganda xterm o'lchamini yangilaymiz.
  // WS/sessiya uzilmaydi — komponent unmount bo'lmaydi.
  useEffect(() => {
    if (hidden) return;
    const timer = window.setTimeout(() => {
      const term = xtermInstanceRef.current;
      const fitAddon = fitAddonRef.current;
      if (!term || !fitAddon) return;
      try {
        fitAddon.fit();
        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
          wsRef.current.send(JSON.stringify({ type: 'resize', cols: term.cols, rows: term.rows }));
        }
      } catch {
        // o'lcham hali tayyor emas — keyingi resize'da qayta uriniladi
      }
    }, 80);
    return () => window.clearTimeout(timer);
  }, [hidden]);

  // Asosiy AI agentga vazifa yuborish: u o'zi subagentga delegatsiya qiladi.
  const sendPrompt = useCallback((text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      suppressUntilRef.current = Date.now() + 600;
      wsRef.current.send(JSON.stringify({ type: 'agent_prompt', text: trimmed }));
    }
    setHistory((prev) => [...prev, trimmed]);
    setHistoryIndex(-1);
    setInputCmd('');
  }, []);

  // Send command helper
  const sendCommand = useCallback((cmd: string) => {
    const trimmed = cmd.trim();
    if (!trimmed) return;

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      suppressUntilRef.current = Date.now() + 600;
      wsRef.current.send(JSON.stringify({ type: 'run', command: trimmed }));
    }

    setHistory((prev) => [...prev, trimmed]);
    setHistoryIndex(-1);
    setInputCmd('');
  }, []);

  useEffect(() => {
    let term: import('@xterm/xterm').Terminal | null = null;
    let fitAddon: import('@xterm/addon-fit').FitAddon | null = null;
    let isDisposed = false;
    let reconnectTimeout: ReturnType<typeof setTimeout> | null = null;
    let pingInterval: ReturnType<typeof setInterval> | null = null;
    let backoffSec = 1;
    let resizeObserver: ResizeObserver | null = null;
    let handleUnload: () => void = () => {};
    let launchedAgent = false;

    // Kirishda tanlangan AI agentni PTY da bir marta ochamiz.
    const maybeLaunchAgent = () => {
      if (launchedAgent) return;
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
      const key = localStorage.getItem('conduit-launch-agent');
      if (!key) return;
      launchedAgent = true;
      wsRef.current.send(JSON.stringify({ type: 'launch_agent', engine: key }));
    };
    // Agent faqat foydalanuvchi engine chipini ATAYLAB tanlaganda ochiladi.
    // Ulanishda avtomatik TUI ochish terminalni ishlatib bo'lmaydigan holga
    // keltirardi (58-bo'lim): foydalanuvchi shell kutar, TUI chiqardi.
    const onEngineChosen = () => {
      launchedAgent = false;
      setTimeout(() => { if (!isDisposed) maybeLaunchAgent(); }, 600);
    };

    const initTerminal = async () => {
      if (!terminalRef.current) return;

      const { Terminal } = await import('@xterm/xterm');
      const { FitAddon } = await import('@xterm/addon-fit');

      if (isDisposed) return;

      term = new Terminal({
        theme: {
          background: '#090d16',
          foreground: '#e2e8f0',
          cursor: '#38bdf8',
          cursorAccent: '#090d16',
          selectionBackground: 'rgba(56, 189, 248, 0.3)',
          black: '#0f172a',
          red: '#f43f5e',
          green: '#10b981',
          yellow: '#f59e0b',
          blue: '#3b82f6',
          magenta: '#a855f7',
          cyan: '#5aa9c9',
          white: '#f8fafc',
          brightBlack: '#475569',
          brightRed: '#fb7185',
          brightGreen: '#34d399',
          brightYellow: '#fbbf24',
          brightBlue: '#60a5fa',
          brightMagenta: '#c084fc',
          brightCyan: '#5aa9c9',
          brightWhite: '#ffffff',
        },
        fontFamily: 'Consolas, "Fira Code", monospace',
        fontSize: 13,
        lineHeight: 1.25,
        cursorBlink: true,
        allowTransparency: true,
        rows: 14,
        convertEol: false, // haqiqiy PTY \r\n beradi — qayta o'girish kerak emas
      });

      fitAddon = new FitAddon();
      term.loadAddon(fitAddon);
      fitAddonRef.current = fitAddon;

      terminalRef.current.innerHTML = '';
      term.open(terminalRef.current);
      xtermInstanceRef.current = term;

      // Fit + o'lcham o'zgarishini backend PTY'ga xabar qilish
      const sendResize = () => {
        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN && term) {
          wsRef.current.send(JSON.stringify({ type: 'resize', cols: term.cols, rows: term.rows }));
        }
      };
      setTimeout(() => {
        if (!isDisposed && fitAddon && !hiddenRef.current) {
          try {
            fitAddon.fit();
            sendResize();
          } catch {
            // fit/send muvaffaqiyatsizligi jimgjin e'tiborga olinmaydi — keyingi resize da qayta uriniladi
          }
        }
      }, 150);

      // Handle user key inputs directly in xterm canvas
      const escapeOnly = /^[\x1b\[0-9;?><]+$|^[\x1b][\s\S]*[\x07]$|^(?:\x1b\[[0-9;?><]*[a-zA-Z])+$/;
      term.onData((data: string) => {
        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
          // Guard oynasi: sof terminal javoblari (DA/DSR kabi) yuborilmaydi.
          if (Date.now() < suppressUntilRef.current && escapeOnly.test(data)) {
            return;
          }
          wsRef.current.send(data);
        }
      });

      const connectSocket = async () => {
        if (isDisposed) return;
        setTermStatus('connecting');

        let ticket: string;
        try {
          ticket = await getWsTicket();
        } catch (err) {
          console.warn('Terminal: WS chiptasi olinmadi', err);
          setTermStatus('disconnected');
          if (!isDisposed) {
            setRetrySeconds(backoffSec);
            reconnectTimeout = setTimeout(connectSocket, backoffSec * 1000);
            backoffSec = Math.min(backoffSec * 2, 8);
          }
          return;
        }
        if (isDisposed) return;

        const ws = new WebSocket(backendWsUrl('/ws/terminal'));
        wsRef.current = ws;
        let authed = false;

        ws.onopen = () => {
          // Protokol: birinchi xabar — auth. `auth_ok` kelmaguncha
          // terminal "connected" hisoblanmaydi.
          ws.send(JSON.stringify({ type: 'auth', token: ticket }));
        };

        ws.onmessage = (e) => {
          if (!authed) {
            if (messageType(String(e.data)) === 'auth_ok') {
              authed = true;
              setTermStatus('connected');
              backoffSec = 1;
              setRetrySeconds(1);
              if (pingInterval) clearInterval(pingInterval);
              pingInterval = setInterval(() => {
                if (ws.readyState === WebSocket.OPEN) {
                  ws.send('ping');
                }
              }, 10000);
            }
            return;
          }
          if (e.data === 'pong' || e.data === '{"type":"pong"}') {
            return;
          }
          if (term) {
            term.write(e.data);
          }
        };

        ws.onclose = () => {
          setTermStatus('disconnected');
          if (pingInterval) clearInterval(pingInterval);

          if (!isDisposed) {
            const delay = backoffSec * 1000;
            setRetrySeconds(backoffSec);
            reconnectTimeout = setTimeout(() => {
              connectSocket();
            }, delay);
            backoffSec = Math.min(backoffSec * 2, 8);
          }
        };

        ws.onerror = () => {
          setTermStatus('disconnected');
          ws.close();
        };
      };

      connectSocket();

      // ResizeObserver to automatically adapt xterm rows/cols
      if (terminalRef.current && typeof ResizeObserver !== 'undefined') {
        resizeObserver = new ResizeObserver(() => {
          // 93.4: yashirin (display:none) paytda o'lcham 0 bo'ladi — fit chaqirmaymiz.
          if (fitAddon && !hiddenRef.current) {
            try {
              fitAddon.fit();
              sendResize();
            } catch {
              // fit/send muvaffaqiyatsizligi jimgjin e'tiborga olinmaydi
            }
          }
        });
        resizeObserver.observe(terminalRef.current);
      }

      // Sahifa yopilganda PTY jarayonini to'liq yopish (zombie bo'lmasin)
      handleUnload = () => {
        try {
          if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify({ type: 'close' }));
          }
        } catch {
          // yopilish paytidagi send xatosi muhim emas — socket allaqachon yopilgan
        }
      };
      window.addEventListener('beforeunload', handleUnload);
      window.addEventListener('conduit-engine-chosen', onEngineChosen);
    };

    initTerminal();

    return () => {
      isDisposed = true;
      if (reconnectTimeout) clearTimeout(reconnectTimeout);
      if (pingInterval) clearInterval(pingInterval);
      if (resizeObserver) resizeObserver.disconnect();
      window.removeEventListener('beforeunload', handleUnload);
      window.removeEventListener('conduit-engine-chosen', onEngineChosen);
      if (wsRef.current) wsRef.current.close();
      if (term) term.dispose();
    };
  }, []);

  const handleNewSession = () => {
    // Toza PTY: TUI ichida qolib ketgan bo'lsa ham PowerShell promptiga qaytadi.
    if (xtermInstanceRef.current) {
      xtermInstanceRef.current.reset();
    }
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'restart' }));
    }
  };

  const handleClear = () => {
    if (xtermInstanceRef.current) {
      xtermInstanceRef.current.clear();
    }
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'clear' }));
    }
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendPrompt(inputCmd);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (history.length > 0) {
        const nextIdx = historyIndex === -1 ? history.length - 1 : Math.max(0, historyIndex - 1);
        setHistoryIndex(nextIdx);
        setInputCmd(history[nextIdx]);
      }
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (historyIndex !== -1) {
        const nextIdx = historyIndex + 1;
        if (nextIdx < history.length) {
          setHistoryIndex(nextIdx);
          setInputCmd(history[nextIdx]);
        } else {
          setHistoryIndex(-1);
          setInputCmd('');
        }
      }
    }
  };

  const focusTerminal = () => {
    if (xtermInstanceRef.current) {
      xtermInstanceRef.current.focus();
    }
  };

  return (
    <div
      className={
        hidden
          ? 'hidden'
          : 'flex-1 min-h-0 flex flex-col accent-top bg-[#0a0e1a]/80 border-b border-white/10 overflow-hidden font-mono'
      }
    >
      {/* Terminal Titlebar */}
      <div className="h-12 px-4 border-b border-white/10 flex items-center justify-between bg-[#111720] shrink-0">
        <div className="flex items-center space-x-2">
          <TerminalIcon className="w-3.5 h-3.5 text-blue-400" />
          <span className="text-xs font-semibold text-slate-200 uppercase tracking-wide">
            {lang === 'uz' ? 'Agent terminali' : 'Agent Terminal'}
          </span>
          {/* Status Dot */}
          <span
            title={
              termStatus === 'connected'
                ? 'Terminal: Ulangan (WebSocket)'
                : termStatus === 'connecting'
                ? `Qayta ulanmoqda (${retrySeconds}s)...`
                : 'Ulanish uzildi'
            }
            className={`w-2 h-2 rounded-full transition-all ${
              termStatus === 'connected'
                ? 'bg-emerald-400 shadow-sm shadow-emerald-400/50'
                : termStatus === 'connecting'
                ? 'bg-amber-400 animate-ping'
                : 'bg-rose-500'
            }`}
          />
        </div>

        {/* Quick action chips */}
        <div className="flex items-center space-x-1.5 text-[11px]">
          <button
            onClick={() => sendCommand('conduit list')}
            className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
          >
            conduit list
          </button>
          <button
            onClick={() => sendCommand('conduit run scout "tools.py screenshot http://localhost:3000"')}
            className="px-2 py-1 rounded bg-blue-900/40 hover:bg-blue-800/60 text-blue-300 border border-blue-500/20 transition flex items-center space-x-1"
          >
            <Play className="w-2.5 h-2.5" />
            <span>run scout</span>
          </button>
          <button
            onClick={handleNewSession}
            className="p-1.5 rounded hover:bg-slate-800 text-slate-300 hover:text-white transition"
            aria-label={lang === 'uz' ? 'Yangi sessiya' : 'New session'}
            title={
              lang === 'uz'
                ? 'Yangi sessiya (toza PowerShell prompti)'
                : 'New session (clean PowerShell prompt)'
            }
          >
            <RefreshCw className="w-3 h-3" />
          </button>
          <button
            onClick={() => {
              if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
                wsRef.current.send(JSON.stringify({ type: 'close' }));
              }
            }}
            className="p-1.5 rounded hover:bg-rose-900/40 text-slate-400 hover:text-rose-300 transition"
            aria-label={lang === 'uz' ? 'Terminal sessiyasini yopish' : 'Close terminal session'}
            title={lang === 'uz' ? 'Terminal sessiyasini to\u2018xtatish (PTY yopiladi)' : 'Stop terminal session (PTY closes)'}
          >
            <Power className="w-3 h-3" />
          </button>
          <button
            onClick={handleClear}
            className="p-1.5 rounded hover:bg-slate-800 text-slate-400 hover:text-white transition"
            aria-label={lang === 'uz' ? 'Ekranni tozalash' : 'Clear screen'}
            title="Tozalash"
          >
            <Trash2 className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* xterm.js interactive canvas area */}
      <div
        onClick={focusTerminal}
        className="flex-1 p-2 overflow-hidden relative cursor-text min-h-[160px]"
      >
        <div ref={terminalRef} className="w-full h-full" />
      </div>

      {/* Direct Interactive Command Input Bar */}
      <form
        onSubmit={handleFormSubmit}
        className="h-9 px-2.5 bg-slate-950/95 border-t border-white/10 flex items-center space-x-2 shrink-0"
      >
        <button
          type="button"
          onClick={() => sendPrompt(DEMO_AGENT_PROMPT)}
          className="flex items-center space-x-1 px-2 py-1 rounded-lg bg-blue-500/10 border border-blue-500/25 text-blue-300 text-[11px] hover:bg-blue-500/20 transition shrink-0"
          title={lang === 'uz' ? 'Subagent orqali namuna vazifa' : 'Demo task via subagent'}
        >
          <Sparkles className="w-3 h-3" />
          <span>{lang === 'uz' ? 'Namuna' : 'Demo'}</span>
        </button>
        <span className="text-emerald-400 font-bold text-xs select-none">›</span>
        <input
          type="text"
          value={inputCmd}
          onChange={(e) => setInputCmd(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={
            lang === 'uz'
              ? 'AI agentga vazifa yozing (u conduit run bilan subagentga topshiradi)...'
              : 'Ask the AI agent (it delegates via conduit run)...'
          }
          className="flex-1 bg-transparent text-xs text-slate-100 placeholder:text-slate-500 focus:outline-none font-mono"
        />
        <button
          type="submit"
          disabled={!inputCmd.trim()}
          className="px-2 py-1 text-[11px] rounded btn-accent disabled:opacity-30 text-white font-sans flex items-center space-x-1 transition"
          title="Yuborish"
        >
          <CornerDownLeft className="w-3 h-3" />
          <span>{lang === 'uz' ? 'Yuborish' : 'Send'}</span>
        </button>
      </form>
    </div>
  );
};
