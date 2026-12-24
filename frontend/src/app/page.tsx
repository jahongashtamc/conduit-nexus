'use client';

import React, { useState, useEffect, useRef } from 'react';
import {
  Sparkles,
  Monitor,
  Users,
  Network,
  Brain,
  Database,
  Images,
  Blocks,
  FolderKanban,
  Activity,
  Box,
  Globe2,
  MousePointerClick,
  Check,
  MessageSquare,
  SquareTerminal,
} from 'lucide-react';
import { StudioTopBar } from '@/components/DesktopTitlebar';
import { DesktopStatusBar } from '@/components/DesktopStatusBar';
import { ApprovalItem } from '@/components/ApprovalModal';
import { CommandPalette } from '@/components/CommandPalette';
import { BrainHeartTab } from '@/components/BrainHeartTab';
import { backendWsUrl, getWsTicket } from '@/lib/wsTicket';
import { MemoryTab } from '@/components/MemoryTab';
import { GalleryTab } from '@/components/GalleryTab';
import { AppsTab } from '@/components/AppsTab';
import ProjectsView from '@/components/ProjectsView';
import MetricsView from '@/components/MetricsView';
import ModelsView from '@/components/ModelsView';
import SitesView from '@/components/SitesView';
import OperatorView from '@/components/OperatorView';
import { Language } from '@/lib/translations';
import { soundEngine } from '@/lib/audio';

// Bosqich 2: 4 Top Bar Modals
import { EvolutionModal } from '@/components/EvolutionModal';
import { ApprovalsModal } from '@/components/ApprovalsModal';
import { ResourceModal } from '@/components/ResourceModal';
import { ConnectionsModal } from '@/components/ConnectionsModal';

// 7-Window Layout Components
import { Window3BrainGraph } from '@/components/Window3BrainGraph';
import { Window1Terminal } from '@/components/Window1Terminal';
import { Window2Browser } from '@/components/Window2Browser';
import { AgentsCatalog } from '@/components/AgentsCatalog';
import { TaskComposer } from '@/components/TaskComposer';
import { AgentChoiceModal, type EngineInfo } from '@/components/AgentChoiceModal';
// 93: layout v2 — chat sidebar, Chat|Terminal panel, 3D ko'rinish doki
import { ChatSidebar, type ChatSummary, type EngineStateMeta } from '@/components/ChatSidebar';
import { ChatPanel, type ChatMessage } from '@/components/ChatPanel';
import { ResultDock } from '@/components/ResultDock';

// Studio shell — modular interfeys (header + workstation + layout)
import { StudioShell, StudioHeader } from '@/components/studio/StudioShell';

interface BrainState {
  active_subagent?: string;
  active_command?: unknown;
  plan?: unknown[];
  last_report?: unknown;
  short_memory?: unknown[];
  [key: string]: unknown;
}

interface ResourceSummary {
  total_cost_usd?: number;
  total_tokens?: number;
  max_tokens?: number;
  max_budget_usd?: number;
  is_blocked?: boolean;
  [key: string]: unknown;
}

interface Connection {
  id?: string;
  name?: string;
  is_ready?: boolean;
  [key: string]: unknown;
}

interface Subagent {
  id: string;
  name: string;
  display_name_uz: string;
  display_name_en: string;
  role_desc_uz?: string;
  role_desc_en?: string;
  target_app: string;
  status: 'active' | 'later';
  icon?: string;
}

interface Task {
  task_id: string;
  title: string;
  prompt: string;
  target_agent: string;
  status: string;
  current_step: string;
  planner_output?: string;
  doer_output?: string;
  checker_output?: string;
  evidence?: string;
  screenshot_url?: string;
  step_durations?: {
    planner?: number;
    doer?: number;
    checker?: number;
  };
  total_duration?: number;
  created_at: string;
}

function clampNumber(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

/** Chat ro'yxati tartibi: qadalganlar yuqorida, keyin yangilangan vaqt bo'yicha. */
function sortChats(list: ChatSummary[]): ChatSummary[] {
  return [...list].sort((a, b) => {
    if (Number(a.pinned) !== Number(b.pinned)) return Number(b.pinned) - Number(a.pinned);
    return String(b.updated_at || '').localeCompare(String(a.updated_at || ''));
  });
}

export default function Home() {
  const [lang, setLang] = useState<Language>('uz');
  const [isDark, setIsDark] = useState(true);
  const [wsStatus, setWsStatus] = useState<'connected' | 'connecting' | 'disconnected'>('connecting');
  const [subagents, setSubagents] = useState<Subagent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [currentTask, setCurrentTask] = useState<Task | null>(null);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>('scout');
  const [brainState, setBrainState] = useState<BrainState | null>(null);
  const [agentReports, setAgentReports] = useState<Record<string, { status: 'PASS' | 'FAIL' | 'BLOCKED'; evidence?: string }>>({});
  const [activeTab, setActiveTab] = useState<'evolution' | 'workstation' | 'agents' | 'brain' | 'memory' | 'apps' | 'gallery' | 'network' | 'projects' | 'sites' | 'operator' | 'metrics' | 'models'>('workstation');
  const [isSectionsOpen, setIsSectionsOpen] = useState(false);
  const viewportRef = useRef<HTMLDivElement | null>(null);

  // 78-bo'lim: Alt+1..9 bilan bo'limlar orasida klaviatura orqali o'tish.
  useEffect(() => {
    const order: Array<typeof activeTab> = ['workstation', 'agents', 'brain', 'network', 'memory', 'gallery', 'apps', 'projects', 'sites', 'operator', 'metrics', 'models'];
    const onKey = (event: KeyboardEvent) => {
      if (!event.altKey || event.ctrlKey || event.metaKey) return;
      const index = Number(event.key) - 1;
      if (!Number.isInteger(index) || index < 0 || index >= order.length) return;
      event.preventDefault();
      setActiveTab(order[index]);
      setIsSectionsOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  // 68-bo'lim: bo'lim almashganda yumshoq fade/slide (GSAP, reduced-motion hurmat).
  useEffect(() => {
    if (typeof window === 'undefined') return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const el = viewportRef.current;
    if (!el) return;
    let alive = true;
    let ctx: { revert: () => void } | null = null;
    void (async () => {
      const { gsap } = await import('gsap');
      if (!alive) return;
      ctx = gsap.context(() => {
        gsap.fromTo(el, { opacity: 0, y: 8 }, { opacity: 1, y: 0, duration: 0.25, ease: 'power2.out' });
      }, el);
    })();
    return () => {
      alive = false;
      ctx?.revert();
    };
  }, [activeTab]);
  const [isComposerOpen, setIsComposerOpen] = useState(false);
  const [composerAgent, setComposerAgent] = useState<string | null>(null);
  const [isCmdOpen, setIsCmdOpen] = useState(false);
  // Universal dvigatel ro'yxati (agents.json) — foydalanuvchi UI'da agent
  // CLI'ni ko'radi va tanlaydi (agy, opencode, crush, claude, codex, ...).
  const [engines, setEngines] = useState<string[]>([]);
  const [engineInfo, setEngineInfo] = useState<Record<string, EngineInfo>>({});
  const [enginesLoading, setEnginesLoading] = useState(true);
  const [enginesLoadError, setEnginesLoadError] = useState<string | null>(null);
  const [activeEngine, setActiveEngine] = useState<string>('');
  const [isEngineChoiceOpen, setIsEngineChoiceOpen] = useState(false);


  // Dvigatel ro'yxati va holati (agents.json + config/engine_state.json).
  // 93.3: holat nuqtalari (ok/auth/quota/missing) 20s da bir yangilanadi.
  const refreshEngineStatus = React.useCallback(() => {
    setEnginesLoading(true);
    fetch('/api/engine/status')
      .then(async (r) => {
        const d = await r.json().catch(() => null);
        // Proksi/proksi xatosi (401/500/502) ham JSON qaytaradi: r.ok siz
        // u muvaffaqiyat deb o'qilib, ro'yxat abadiy bo'sh qolardi.
        if (!r.ok) throw new Error(d?.detail || `HTTP ${r.status}`);
        return d;
      })
      .then((d) => {
        const list = Object.keys(d?.engines || {});
        if (!list.length) {
          setEnginesLoadError('Backend agentlar ro‘yxatini qaytarmadi (bo‘sh ro‘yxat).');
          return;
        }
        setEnginesLoadError(null);
        setEngines(list);
        setEngineInfo(d?.engines || {});
        if (d?.active_engine) {
          // Serverdagi faol dvigatel manba haqiqatdir. Ilgari localStorage'dagi
          // eski "agy" tanlovi avtomatik POST qilinib, config'dagi opencode'ni
          // bosib ketardi va foydalanuvchi kvotasi tugagan agy'ga qaytardi.
          setActiveEngine(d.active_engine);
          localStorage.setItem('conduit-engine', d.active_engine);
          localStorage.setItem('conduit-launch-agent', d.active_engine);
        }
      })
      .catch((e) => {
        console.warn('Nexus: dvigatel holati olinmadi', e);
        // Mavjud ro'yxatni o'chirmaymiz (20s polldagi vaqtincha uzilish
        // tanlovni yo'qotmasin); modal xatoni faqat ro'yxat bo'sh bo'lsa ko'rsatadi.
        setEnginesLoadError(e instanceof Error ? e.message : String(e));
      })
      .finally(() => setEnginesLoading(false));
  }, []);

  useEffect(() => {
    let saved: string | null = null;
    try {
      saved = localStorage.getItem('conduit-engine');
    } catch {
      saved = null;
    }
    refreshEngineStatus();
    if (!saved) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- birinchi tashrifda dvigatel tanlash modali ochiladi
      setIsEngineChoiceOpen(true);
    }
    const timer = window.setInterval(refreshEngineStatus, 20000);
    return () => window.clearInterval(timer);
  }, [refreshEngineStatus]);

  const selectEngine = React.useCallback((key: string) => {
    localStorage.setItem('conduit-engine', key);
    localStorage.setItem('conduit-launch-agent', key);
    window.dispatchEvent(new CustomEvent('conduit-engine-chosen', { detail: key }));
    fetch('/api/engine/select', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ engine: key }),
    })
      .then((r) => r.json())
      .then((d) => {
        if (d?.active_engine) setActiveEngine(d.active_engine);
      })
      .catch((e) => console.warn("Nexus: sorov xatosi", e));
  }, []);

  // Bosqich 2 Modal States
  const [isEvolutionOpen, setIsEvolutionOpen] = useState(false);
  const [isApprovalsOpen, setIsApprovalsOpen] = useState(false);
  const [isResourcesOpen, setIsResourcesOpen] = useState(false);
  const [isConnectionsOpen, setIsConnectionsOpen] = useState(false);
  const [skillsCount, setSkillsCount] = useState(0);
  const [resourceSummary, setResourceSummary] = useState<ResourceSummary | null>(null);
  const [connections, setConnections] = useState<Connection[]>([]);
  const [kernelMode, setKernelMode] = useState<string>('standard');

  // ==================== 93: chatlar, Chat|Terminal, 3D dok ====================
  const [chats, setChats] = useState<ChatSummary[]>([]);
  const [activeChatId, setActiveChatId] = useState<number | null>(null);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatSending, setChatSending] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);
  const chatsRef = useRef<ChatSummary[]>([]);
  const activeChatRef = useRef<number | null>(null);
  const [leftWidth, setLeftWidth] = useState(232);
  const [leftCollapsed, setLeftCollapsed] = useState(false);
  const [rightWidth, setRightWidth] = useState(420);
  const [rightTab, setRightTab] = useState<'chat' | 'terminal'>('terminal');

  useEffect(() => {
    chatsRef.current = chats;
  }, [chats]);

  useEffect(() => {
    activeChatRef.current = activeChatId;
  }, [activeChatId]);

  // Layout holati localStorage'dan tiklanadi (93.3/93.4).
  useEffect(() => {
    try {
      const savedLeft = Number(localStorage.getItem('conduit.leftWidth'));
      /* eslint-disable react-hooks/set-state-in-effect -- saqlangan layout mount'da tiklanadi */
      if (Number.isFinite(savedLeft) && savedLeft >= 160 && savedLeft <= 360) setLeftWidth(savedLeft);
      if (localStorage.getItem('conduit.leftCollapsed') === '1') setLeftCollapsed(true);
      const savedRight = Number(localStorage.getItem('conduit.rightWidth'));
      if (Number.isFinite(savedRight) && savedRight >= 300 && savedRight <= 720) setRightWidth(savedRight);
      const savedTab = localStorage.getItem('conduit.rightTab');
      if (savedTab === 'chat' || savedTab === 'terminal') setRightTab(savedTab);
      /* eslint-enable react-hooks/set-state-in-effect */
    } catch {
      /* localStorage mavjud emas — standart qiymatlar qoladi */
    }
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem('conduit.leftWidth', String(Math.round(leftWidth)));
      localStorage.setItem('conduit.leftCollapsed', leftCollapsed ? '1' : '0');
      localStorage.setItem('conduit.rightWidth', String(Math.round(rightWidth)));
      localStorage.setItem('conduit.rightTab', rightTab);
    } catch {
      /* yozib bo'lmasa layout baribir ishlaydi */
    }
  }, [leftWidth, leftCollapsed, rightWidth, rightTab]);

  const loadChats = React.useCallback(async (): Promise<ChatSummary[]> => {
    try {
      const res = await fetch('/api/chats');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      const list: ChatSummary[] = Array.isArray(data?.chats) ? data.chats : [];
      const sorted = sortChats(list);
      setChats(sorted);
      chatsRef.current = sorted;
      return sorted;
    } catch (e) {
      console.warn('Nexus: chatlar yuklanmadi', e);
      return [];
    }
  }, []);

  const selectTaskById = React.useCallback(async (taskId: string) => {
    try {
      const res = await fetch(`/api/tasks/${encodeURIComponent(taskId)}`);
      if (!res.ok) return;
      const data = await res.json();
      if (data?.task) {
        setCurrentTask(data.task as Task);
        if (data.task.target_agent) setSelectedAgentId(data.task.target_agent);
      }
    } catch (e) {
      console.warn('Nexus: vazifa olinmadi', e);
    }
  }, []);

  const chatRequestSeq = useRef(0);

  const openChat = React.useCallback(async (chatId: number) => {
    const seq = ++chatRequestSeq.current;
    activeChatRef.current = chatId;
    setActiveChatId(chatId);
    setChatError(null);
    try {
      const res = await fetch(`/api/chats/${chatId}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (seq !== chatRequestSeq.current) return; // eskirgan javob — e'tiborsiz
      const messages: ChatMessage[] = Array.isArray(data?.messages) ? data.messages : [];
      setChatMessages(messages);
      // 93.6: oxirgi task_id li xabar bo'yicha markaz o'sha vazifa natijasini ko'rsatadi.
      const lastWithTask = [...messages].reverse().find((m) => m.task_id);
      if (lastWithTask?.task_id) {
        await selectTaskById(lastWithTask.task_id);
      }
    } catch (e) {
      setChatError(e instanceof Error ? e.message : String(e));
    }
  }, [selectTaskById]);

  // Sahifa yuklanishida chatlar ro'yxati; eng yuqoridagi chat ochiladi.
  useEffect(() => {
    let cancelled = false;
    void (async () => {
      const list = await loadChats();
      if (cancelled || list.length === 0) return;
      void openChat(list[0].id);
    })();
    return () => {
      cancelled = true;
    };
  }, [loadChats, openChat]);

  const handleNewChat = React.useCallback(async () => {
    setChatError(null);
    try {
      const res = await fetch('/api/chats', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ engine: activeEngine || '' }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const chat: ChatSummary = await res.json();
      setChats((prev) => {
        const next = sortChats([chat, ...prev.filter((c) => c.id !== chat.id)]);
        chatsRef.current = next;
        return next;
      });
      // Oldin boshlangan openChat javobi yangi chatni bosib ketmasin.
      chatRequestSeq.current += 1;
      activeChatRef.current = chat.id;
      setActiveChatId(chat.id);
      setChatMessages([]);
    } catch (e) {
      setChatError(e instanceof Error ? e.message : String(e));
    }
  }, [activeEngine]);

  const handleSendChat = React.useCallback(async (content: string) => {
    const text = content.trim();
    if (!text) return;
    setChatSending(true);
    setChatError(null);
    try {
      let chatId = activeChatId;
      if (!chatId) {
        const createRes = await fetch('/api/chats', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ engine: activeEngine || '' }),
        });
        if (!createRes.ok) throw new Error(`Chat yaratilmadi (HTTP ${createRes.status})`);
        const created: ChatSummary = await createRes.json();
        chatId = created.id;
        setChats((prev) => {
          const next = sortChats([created, ...prev.filter((c) => c.id !== created.id)]);
          chatsRef.current = next;
          return next;
        });
        chatRequestSeq.current += 1;
        activeChatRef.current = chatId;
        setActiveChatId(chatId);
        setChatMessages([]);
      }
      const chatIdValue: number = chatId;

      const msgRes = await fetch(`/api/chats/${chatIdValue}/messages`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: text, role: 'user' }),
      });
      if (!msgRes.ok) throw new Error(`Xabar saqlanmadi (HTTP ${msgRes.status})`);
      const msgData = await msgRes.json();
      const userMessage: ChatMessage = msgData.message;
      setChatMessages((prev) => [...prev, userMessage]);
      if (msgData.chat) {
        const meta = msgData.chat as { title?: string; updated_at?: string };
        setChats((prev) =>
          sortChats(
            prev.map((c) =>
              c.id === chatIdValue
                ? {
                    ...c,
                    title: meta.title ?? c.title,
                    updated_at: meta.updated_at || c.updated_at,
                    message_count: (c.message_count || 0) + 1,
                  }
                : c
            )
          )
        );
      }

      // 93.6: xabar -> vazifa -> xabarga task_id biriktiriladi -> markaz ochiladi.
      const taskRes = await fetch('/api/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: text,
          target_agent: 'auto',
          execution_mode: kernelMode,
          engine: activeEngine || undefined,
        }),
      });
      const taskData = await taskRes.json().catch(() => null);
      if (!taskRes.ok || !taskData?.task_id) {
        setChatError(taskData?.detail || taskData?.reason || `Vazifa yaratilmadi (HTTP ${taskRes.status})`);
        return;
      }
      const taskId = String(taskData.task_id);
      const patchRes = await fetch(`/api/chats/${chatIdValue}/messages/${userMessage.id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ task_id: taskId }),
      });
      if (patchRes.ok) {
        const patched = await patchRes.json();
        setChatMessages((prev) => prev.map((m) => (m.id === userMessage.id ? { ...m, ...patched.message } : m)));
      } else {
        setChatMessages((prev) =>
          prev.map((m) =>
            m.id === userMessage.id
              ? {
                  ...m,
                  task_id: taskId,
                  task: {
                    task_id: taskId,
                    status: taskData.status || 'working',
                    target_agent: taskData.target_agent || '',
                    evidence: '',
                  },
                }
              : m
          )
        );
      }
      if (taskData.task) {
        setCurrentTask(taskData.task as Task);
        if (taskData.target_agent) setSelectedAgentId(taskData.target_agent);
      } else {
        await selectTaskById(taskId);
      }
    } catch (e) {
      setChatError(e instanceof Error ? e.message : String(e));
    } finally {
      setChatSending(false);
    }
  }, [activeChatId, activeEngine, kernelMode, selectTaskById]);

  // 93.6: jarayondagi vazifalar holati 2.5s poll bilan xabarlarga yangilanadi.
  const chatHasPendingTask = chatMessages.some((m) => {
    if (!m.task_id) return false;
    const status = String(m.task?.status || '').toUpperCase();
    return status !== 'PASS' && status !== 'FAIL' && status !== 'BLOCKED';
  });

  useEffect(() => {
    if (!activeChatId || !chatHasPendingTask) return;
    const chatId = activeChatId;
    const timer = window.setInterval(() => {
      fetch(`/api/chats/${chatId}`)
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          if (activeChatRef.current !== chatId) return;
          if (data && Array.isArray(data.messages)) setChatMessages(data.messages as ChatMessage[]);
        })
        .catch(() => undefined);
    }, 2500);
    return () => window.clearInterval(timer);
  }, [activeChatId, chatHasPendingTask]);

  const handleRenameChat = React.useCallback(async (id: number, title: string) => {
    try {
      const res = await fetch(`/api/chats/${id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const updated: Partial<ChatSummary> = await res.json();
      setChats((prev) => sortChats(prev.map((c) => (c.id === id ? { ...c, ...updated } : c))));
    } catch (e) {
      setChatError(e instanceof Error ? e.message : String(e));
    }
  }, []);

  const handleTogglePin = React.useCallback(async (id: number, pinned: boolean) => {
    try {
      const res = await fetch(`/api/chats/${id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pinned }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const updated: Partial<ChatSummary> = await res.json();
      setChats((prev) => sortChats(prev.map((c) => (c.id === id ? { ...c, ...updated } : c))));
    } catch (e) {
      setChatError(e instanceof Error ? e.message : String(e));
    }
  }, []);

  const handleDeleteChat = React.useCallback(async (id: number) => {
    try {
      const res = await fetch(`/api/chats/${id}`, { method: 'DELETE' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const remaining = chatsRef.current.filter((c) => c.id !== id);
      chatsRef.current = remaining;
      setChats(remaining);
      if (activeChatId === id) {
        const fallback = remaining[0] || null;
        if (fallback) {
          void openChat(fallback.id);
        } else {
          chatRequestSeq.current += 1;
          activeChatRef.current = null;
          setActiveChatId(null);
          setChatMessages([]);
        }
      }
    } catch (e) {
      setChatError(e instanceof Error ? e.message : String(e));
    }
  }, [activeChatId, openChat]);

  // 93.3/93.4: panel chegaralarini sudrab kengaytirish.
  const beginDrag = (
    event: React.PointerEvent<HTMLDivElement>,
    onMove: (dx: number) => void
  ) => {
    event.preventDefault();
    const handle = event.currentTarget;
    const startX = event.clientX;
    try {
      handle.setPointerCapture(event.pointerId);
    } catch {
      /* capture qo'llanmasa ham drag davom etadi */
    }
    const move = (e: PointerEvent) => onMove(e.clientX - startX);
    const up = (e: PointerEvent) => {
      handle.removeEventListener('pointermove', move);
      handle.removeEventListener('pointerup', up);
      handle.removeEventListener('pointercancel', up);
      try {
        handle.releasePointerCapture(e.pointerId);
      } catch {
        /* allaqachon bo'shatilgan */
      }
    };
    handle.addEventListener('pointermove', move);
    handle.addEventListener('pointerup', up);
    handle.addEventListener('pointercancel', up);
  };

  const startLeftDrag = (event: React.PointerEvent<HTMLDivElement>) => {
    const startWidth = leftCollapsed ? 56 : leftWidth;
    beginDrag(event, (dx) => {
      const raw = clampNumber(startWidth + dx, 56, 360);
      if (raw <= 72) {
        setLeftCollapsed(true);
      } else {
        setLeftCollapsed(false);
        setLeftWidth(Math.round(raw));
      }
    });
  };

  const startRightDrag = (event: React.PointerEvent<HTMLDivElement>) => {
    const startWidth = rightWidth;
    beginDrag(event, (dx) => {
      setRightWidth(Math.round(clampNumber(startWidth - dx, 300, 720)));
    });
  };

  // 93.4: global Ctrl+` — o'ng panelni Terminal tabiga o'tkazadi.
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.ctrlKey && (event.key === '`' || event.code === 'Backquote')) {
        event.preventDefault();
        setRightTab('terminal');
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  // Fetch initial REST data
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [agentsRes, tasksRes, apprRes, skillsRes, resRes, connRes, kernelRes] = await Promise.all([
          fetch('/api/subagents').then((r) => r.json()).catch(() => []),
          fetch('/api/tasks').then((r) => r.json()).catch(() => []),
          fetch('/api/approvals').then((r) => r.json()).catch(() => []),
          fetch('/api/skills').then((r) => r.json()).catch(() => []),
          fetch('/api/resources').then((r) => r.json()).catch(() => null),
          fetch('/api/connections').then((r) => r.json()).catch(() => []),
          fetch('/api/kernel/settings').then((r) => r.json()).catch(() => null),
        ]);
        if (Array.isArray(agentsRes)) {
          setSubagents(agentsRes);
          if (agentsRes.length > 0) {
            setSelectedAgentId((prev) => prev ?? agentsRes[0].id);
          }
        }
        if (Array.isArray(apprRes)) setApprovals(apprRes);
        if (Array.isArray(skillsRes)) setSkillsCount(skillsRes.length);
        if (resRes) setResourceSummary(resRes);
        if (Array.isArray(connRes)) setConnections(connRes);
        if (kernelRes && kernelRes.active_mode) setKernelMode(kernelRes.active_mode);
        if (Array.isArray(tasksRes) && tasksRes.length > 0) {
          setTasks(tasksRes);
          // Chat allaqachon vazifa tanlagan bo'lsa, ustidan yozmaymiz (93.6):
          // sahifa yuklanishida ochilgan chatning oxirgi vazifasi ustuvor.
          setCurrentTask((prev) => prev ?? tasksRes[0]);
          if (tasksRes[0].task_id) {
            fetch(`/api/brain/state/${tasksRes[0].task_id}`)
              .then((r) => r.json())
              .then((data) => {
                if (data && data.goal) {
                  setBrainState(data);
                  if (data.last_report) {
                    setAgentReports({ [data.last_report.from_agent.toLowerCase()]: data.last_report });
                  }
                }
              })
              .catch((e) => console.warn("Nexus: sorov xatosi", e));
          }
        }
      } catch (err) {
        console.error('Failed to load initial Conduit data:', err);
      }
    };
    fetchData();
  }, []);

  // Byudjet ko'rsatkichi vazifalar davomida ham yangilanib turadi.
  useEffect(() => {
    const timer = window.setInterval(() => {
      fetch('/api/resources')
        .then((r) => r.json())
        .then((data: ResourceSummary) => setResourceSummary(data))
        .catch((e) => console.warn('Nexus: resurs yangilash xatosi', e));
    }, 15000);
    return () => window.clearInterval(timer);
  }, []);

  // WebSocket connection & live streaming
  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimeout: ReturnType<typeof setTimeout> | null = null;
    let disposed = false;

    const connectWs = async () => {
      if (disposed) return;
      setWsStatus('connecting');
      let ticket: string;
      try {
        ticket = await getWsTicket();
      } catch (err) {
        console.warn('Nexus: WS chiptasi olinmadi', err);
        setWsStatus('disconnected');
        if (!disposed) reconnectTimeout = setTimeout(connectWs, 3000);
        return;
      }
      if (disposed) return;
      ws = new WebSocket(backendWsUrl('/ws/live'));

      ws.onopen = () => {
        ws?.send(JSON.stringify({ type: 'auth', token: ticket }));
      };

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === 'auth_ok') {
            setWsStatus('connected');
            return;
          }
          if (msg.type === 'init') {
            if (msg.subagents) setSubagents(msg.subagents);
            if (msg.pending_approvals) setApprovals(msg.pending_approvals);
          } else if (msg.type === 'task_created') {
            const newTask = msg.task;
            setTasks((prev) => [newTask, ...prev.filter((t) => t.task_id !== newTask.task_id)]);
            setCurrentTask(newTask);
            if (newTask.target_agent) {
              setSelectedAgentId(newTask.target_agent);
            }
          } else if (msg.type === 'task_update') {
            setCurrentTask((prev) => {
              if (!prev || prev.task_id !== msg.task_id) return prev;
              const updated = { ...prev, ...msg.data };
              if (msg.data.current_step === 'planner' && msg.data.output) {
                updated.planner_output = msg.data.output;
              } else if (msg.data.current_step === 'doer' && msg.data.output) {
                updated.doer_output = msg.data.output;
              } else if (msg.data.current_step === 'checker' && msg.data.output) {
                updated.checker_output = msg.data.output;
              }
              if (msg.data.screenshot_url) updated.screenshot_url = msg.data.screenshot_url;
              if (msg.data.evidence) updated.evidence = msg.data.evidence;
              return updated;
            });
          } else if (msg.type === 'approval_requested') {
            soundEngine.playAlert();
            setApprovals((prev) => [
              ...prev.filter((a) => a.approval_id !== msg.approval_id),
              {
                approval_id: msg.approval_id,
                task_id: msg.task_id,
                agent_id: msg.agent_id || 'scout',
                action_type: 'file_delete',
                risk_description: msg.risk_reason,
                details_json: '{}',
                status: 'pending',
                created_at: new Date().toISOString(),
              },
            ]);
          } else if (msg.type === 'approval_resolved') {
            setApprovals((prev) => prev.filter((a) => a.approval_id !== msg.approval_id));
          } else if (msg.type === 'task_completed') {
            if (msg.status === 'PASS') {
              soundEngine.playSuccess();
            } else {
              soundEngine.playFailure();
            }
            // Windows/desktop notification so the user hears about finished
            // tasks even when the studio window is in the background.
            try {
              if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
                const agent = msg.target_agent || 'Agent';
                new Notification(`Conduit: ${agent} — ${msg.status}`, {
                  body: (msg.evidence || '').slice(0, 140),
                  silent: true,
                });
              }
            } catch {
              // Notification API unavailable (e.g. --app flag edge cases)
            }
            setCurrentTask((prev) => {
              if (!prev || prev.task_id !== msg.task_id) return prev;
              return {
                ...prev,
                status: msg.status,
                evidence: msg.evidence,
                current_step: 'completed',
                step_durations: msg.step_durations || prev.step_durations,
                total_duration: msg.total_duration || prev.total_duration,
                screenshot_url: msg.screenshot_url || prev.screenshot_url,
              };
            });
            if (msg.target_agent) {
              setAgentReports((prev) => ({
                ...prev,
                [String(msg.target_agent || '').toLowerCase()]: {
                  status: msg.status,
                  evidence: msg.evidence,
                },
              }));
            }
          } else if (msg.type === 'brain_update') {
            if (msg.state) {
              setBrainState(msg.state);
              if (msg.state.last_report) {
                const rep = msg.state.last_report;
                const ag = (rep.from_agent || '').toLowerCase();
                if (ag) {
                  setAgentReports((prev) => ({
                    ...prev,
                    [ag]: { status: rep.status, evidence: rep.evidence },
                  }));
                }
              }
            }
          } else if (msg.type === 'brain_event') {
            if (msg.event?.direction === 'report' && msg.event?.payload) {
              const rep = msg.event.payload;
              const ag = (rep.from || msg.event.from_agent || '').toLowerCase();
              if (ag) {
                setAgentReports((prev) => ({
                  ...prev,
                  [ag]: { status: rep.status, evidence: rep.evidence },
                }));
              }
            }
          } else if (msg.type === 'subagent_activated') {
            const ag = (msg.agent || '').toLowerCase();
            setSelectedAgentId(ag);
            setBrainState((prev) => (prev ? { ...prev, active_subagent: ag } : null));
          } else if (msg.type === 'kill_all') {
            setCurrentTask((prev) => (prev ? { ...prev, status: 'FAIL', evidence: 'Terminated' } : null));
            setApprovals([]);
          }
        } catch (e) {
          console.error('WS parse error:', e);
        }
      };

      ws.onclose = () => {
        setWsStatus('disconnected');
        if (!disposed) reconnectTimeout = setTimeout(connectWs, 3000);
      };

      ws.onerror = () => {
        setWsStatus('disconnected');
        ws?.close();
      };
    };

    connectWs();

    return () => {
      disposed = true;
      if (reconnectTimeout) clearTimeout(reconnectTimeout);
      ws?.close();
    };
  }, []);

  const handleResolveApproval = async (approvalId: string, decision: 'approved' | 'rejected') => {
    try {
      await fetch(`/api/approvals/${approvalId}/resolve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision }),
      });
      setApprovals((prev) => prev.filter((a) => a.approval_id !== approvalId));
    } catch (err) {
      console.error('Error resolving approval:', err);
    }
  };

  const handleApproveAll = async () => {
    try {
      const res = await fetch('/api/approvals/approve-all', { method: 'POST' });
      if (res.ok) {
        setApprovals([]);
      }
    } catch (err) {
      console.error('Failed to approve all:', err);
    }
  };

  const handleKillAll = async () => {
    try {
      await fetch('/api/kill-all', { method: 'POST' });
    } catch (err) {
      console.error('Failed to trigger kill-all:', err);
    }
  };

  const handleRetryTask = async (taskId: string) => {
    try {
      const res = await fetch(`/api/tasks/${taskId}/retry`, { method: 'POST' });
      const data = await res.json();
      if (data.task_id) {
        setCurrentTask((prev) => (prev ? { ...prev, status: 'working', current_step: 'planner' } : null));
      }
    } catch (err) {
      console.error('Failed to retry task:', err);
    }
  };

  // ≡ bo'limlar menyusi: Escape yoki fonni bosish bilan yopiladi.
  useEffect(() => {
    if (!isSectionsOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setIsSectionsOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [isSectionsOpen]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA')) {
        return;
      }

      if (e.ctrlKey && e.shiftKey && (e.key === 'A' || e.key === 'a')) {
        e.preventDefault();
        handleApproveAll();
      } else if (e.ctrlKey && e.shiftKey && (e.key === 'X' || e.key === 'x')) {
        e.preventDefault();
        handleKillAll();
      } else if (e.ctrlKey && e.key === '1') {
        e.preventDefault();
        setIsEvolutionOpen((prev) => !prev);
      } else if (e.ctrlKey && e.key === '2') {
        e.preventDefault();
        setIsApprovalsOpen((prev) => !prev);
      } else if (e.ctrlKey && e.key === '3') {
        e.preventDefault();
        setIsResourcesOpen((prev) => !prev);
      } else if (e.ctrlKey && e.key === '4') {
        e.preventDefault();
        setIsConnectionsOpen((prev) => !prev);
      } else if (e.ctrlKey && (e.key === 'k' || e.key === 'K')) {
        e.preventDefault();
        setIsCmdOpen((prev) => !prev);
      } else if (e.key === 'Escape') {
        // Close whichever overlay is open; modals had no escape handling at all.
        const anyOpen =
          isCmdOpen ||
          isEvolutionOpen ||
          isApprovalsOpen ||
          isResourcesOpen ||
          isConnectionsOpen;
        if (anyOpen) {
          e.preventDefault();
          setIsCmdOpen(false);
          setIsEvolutionOpen(false);
          setIsApprovalsOpen(false);
          setIsResourcesOpen(false);
          setIsConnectionsOpen(false);
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [
    isCmdOpen,
    isEvolutionOpen,
    isApprovalsOpen,
    isResourcesOpen,
    isConnectionsOpen,
  ]);

  // Kernel rejimi API/CLI orqali boshqa joyda o'zgarsa, sarlavhadagi indikator
  // eskirib qolmasin: 10s poll + oynaga qaytganda darhol yangilash.
  useEffect(() => {
    const syncKernelMode = () => {
      fetch('/api/kernel/settings')
        .then((r) => r.json())
        .then((res) => {
          if (res && res.active_mode) setKernelMode(res.active_mode);
        })
        .catch(() => undefined);
    };
    const timer = window.setInterval(syncKernelMode, 10000);
    window.addEventListener('focus', syncKernelMode);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener('focus', syncKernelMode);
    };
  }, []);

  const handleModeChange = async (mode: string) => {
    setKernelMode(mode);
    try {
      await fetch('/api/kernel/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ active_mode: mode }),
      });
    } catch (e) {
      console.error('Failed to change kernel mode:', e);
    }
  };

  const persistTheme = (dark: boolean) => {
    const value = dark ? 'dark' : 'light';
    document.documentElement.dataset.theme = value;
    localStorage.setItem('conduit-theme', value);
    // Cookie — server keyingi HTML'ni shu tema bilan chizishi uchun.
    document.cookie = `conduit-theme=${value}; path=/; max-age=31536000; samesite=lax`;
  };

  const toggleTheme = () => {
    setIsDark(!isDark);
    persistTheme(!isDark);
  };

  // Server `data-theme`ni cookie'dan chizadi; client state hydration'dan
  // keyin shu atributga moslanadi (SSR va birinchi client render bir xil
  // bo'lishi uchun state'ni initializer'da o'qib bo'lmaydi).
  useEffect(() => {
    const dom = document.documentElement.dataset.theme === 'light' ? 'light' : 'dark';
    const hasCookie = /(?:^|;\s*)conduit-theme=/.test(document.cookie);
    const legacy = localStorage.getItem('conduit-theme');
    // Cookie bo'lmasa — eski versiyadan qolgan localStorage tanlovi ko'chiriladi.
    const target = !hasCookie && (legacy === 'light' || legacy === 'dark') ? legacy : dom;
    if (target !== dom) persistTheme(target === 'dark');
    if (isDark !== (target === 'dark')) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setIsDark(target === 'dark');
    }
    // Faqat mount'da: keyingi o'zgarishlar toggleTheme orqali ketadi.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Agentlar katalogi / kompozitor orqali vazifa yuborish
  const openComposer = (agent?: string) => {
    setComposerAgent(agent ?? null);
    setIsComposerOpen(true);
  };

  const handleComposerDispatch = async (prompt: string, agent: string, mode: string) => {
    soundEngine.playDispatch();
    try {
      const res = await fetch('/api/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt, target_agent: agent, execution_mode: mode }),
      });
      const created = await res.json();
      if (!created?.task_id) return;
      setSelectedAgentId(agent);
      const list = await fetch('/api/tasks').then((r) => r.json()).catch(() => []);
      if (Array.isArray(list) && list.length > 0) {
        setTasks(list);
        setCurrentTask(list.find((t: { task_id?: string }) => t.task_id === created.task_id) || list[0]);
      }
      setActiveTab('workstation');
    } catch (e) {
      console.error('Vazifa yuborilmadi:', e);
    }
  };

  const selectedAgent = subagents.find((a) => a.id.toLowerCase() === selectedAgentId?.toLowerCase()) || null;

  return (
    <StudioShell
      lang={lang}
      onToggleLang={() => setLang(lang === 'uz' ? 'en' : 'uz')}
      activeTab={activeTab}
      onTabChange={(tab) => setActiveTab(tab as any)}
      onOpenSections={() => setIsSectionsOpen((v) => !v)}
      sectionsOpen={isSectionsOpen}
      wsStatus={wsStatus}
      onKillAll={handleKillAll}
      onOpenCmd={() => setIsCmdOpen(true)}
      onOpenEvolution={() => setActiveTab('evolution')}
      onOpenApprovals={() => setIsApprovalsOpen(true)}
      onOpenResources={() => setIsResourcesOpen(true)}
      onOpenConnections={() => setIsConnectionsOpen(true)}
      skillsCount={skillsCount}
      totalCost={resourceSummary?.total_cost_usd || 0}
      hasDangerousApprovals={approvals.some(
        (a) =>
          a.is_dangerous ||
          ['file_delete', 'git_push', 'db_drop'].includes(a.action_type) ||
          ["o'chirish", 'delete', 'rm', 'git push', 'drop', 'wipe'].some((kw) =>
            (a.risk_description || '').toLowerCase().includes(kw)
          )
      )}
      hasMissingConnections={connections.some((c) => !c.is_ready)}
      pendingApprovalsCount={approvals.length}
      kernelMode={kernelMode}
      onModeChange={handleModeChange}
      isDark={isDark}
      onToggleTheme={toggleTheme}
    >

      {/* 1. StudioHeader (yuqori panel: brend, rejim switcher, WS holati, kill all, til, oynalar) */}
      <StudioHeader
        lang={lang}
        onToggleLang={() => setLang(lang === 'uz' ? 'en' : 'uz')}
        activeTab={activeTab}
        onTabChange={(tab: any) => setActiveTab(tab)}
        onOpenSections={() => setIsSectionsOpen((v) => !v)}
        sectionsOpen={isSectionsOpen}
        wsStatus={wsStatus}
        onKillAll={handleKillAll}
        onOpenCmd={() => setIsCmdOpen(true)}
        onOpenEvolution={() => setActiveTab('evolution')}
        onOpenApprovals={() => setIsApprovalsOpen(true)}
        onOpenResources={() => setIsResourcesOpen(true)}
        onOpenConnections={() => setIsConnectionsOpen(true)}
        skillsCount={skillsCount}
        totalCost={resourceSummary?.total_cost_usd || 0}
        hasDangerousApprovals={approvals.some(
          (a) =>
            a.is_dangerous ||
            ['file_delete', 'git_push', 'db_drop'].includes(a.action_type) ||
            ["o'chirish", 'delete', 'rm', 'git push', 'drop', 'wipe'].some((kw) =>
              (a.risk_description || '').toLowerCase().includes(kw)
            )
        )}
        hasMissingConnections={connections.some((c) => !c.is_ready)}
        pendingApprovalsCount={approvals.length}
        kernelMode={kernelMode}
        onModeChange={handleModeChange}
        isDark={isDark}
        onToggleTheme={toggleTheme}
      />

      {/* 2. ≡ Bo'limlar menyusi: barcha ko'rinishlarda ochiladi. Ilgari
          bo'limlar faqat chap ustunda edi va to'liq ekran bo'limga kirilganda
          navigatsiya yo'qolib, foydalanuvchiga "studiya to'xtadi" bo'lib
          ko'rinardi. Endi yagona kirish nuqtasi — topbar'dagi ≡ tugmasi. */}
      {isSectionsOpen && (
        <>
          <div
            role="presentation"
            onClick={() => setIsSectionsOpen(false)}
            className="fixed inset-0 z-[55] bg-black/40"
          />
          <nav
            aria-label="Bo'limlar menyusi"
            className="fixed left-3 top-[58px] z-[60] w-64 rounded-xl border border-white/15 bg-[#0f141d] shadow-2xl p-1.5"
          >
            <div className="flex flex-col gap-0.5">
              {([
                ['evolution', lang === 'uz' ? 'Evolyusiya' : 'Evolution', Sparkles],
                ['workstation', lang === 'uz' ? 'Studiya' : 'Studio', Monitor],
                ['agents', lang === 'uz' ? 'Agentlar' : 'Agents', Users],
                ['network', lang === 'uz' ? "Agent tarmog'i" : 'Agent network', Network],
                ['brain', lang === 'uz' ? 'Miya' : 'Brain', Brain],
                ['memory', lang === 'uz' ? 'Xotira' : 'Memory', Database],
                ['gallery', lang === 'uz' ? 'Artefakt' : 'Artifacts', Images],
                ['apps', lang === 'uz' ? 'Ilovalar' : 'Apps', Blocks],
                ['projects', lang === 'uz' ? 'Loyihalar' : 'Projects', FolderKanban],
                ['sites', lang === 'uz' ? 'Saytlar' : 'Sites', Globe2],
                ['operator', lang === 'uz' ? 'Operator' : 'Operator', MousePointerClick],
                ['metrics', lang === 'uz' ? 'Ko\u2019rsatkichlar' : 'Metrics', Activity],
          ['models', lang === 'uz' ? 'Modellar' : 'Models', Box],
              ] as const).map(([tabKey, label, Icon]) => {
                const isActive = activeTab === tabKey;
                return (
                  <button
                    key={tabKey}
                    onClick={() => {
                      setActiveTab(tabKey);
                      setIsSectionsOpen(false);
                    }}
                    aria-pressed={isActive}
                    aria-current={isActive ? 'page' : undefined}
                    className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium text-left transition-all border ${
                      isActive
                        ? 'nav-active text-white'
                        : 'bg-transparent text-slate-300 hover:text-white hover:bg-white/[0.06] border-transparent'
                    }`}
                  >
                    <Icon
                      size={14}
                      aria-hidden="true"
                      className={isActive ? 'text-white' : 'text-slate-400'}
                    />
                    <span className="flex-1">{label}</span>
                    {isActive && (
                      <Check size={13} aria-hidden="true" className="text-emerald-300" />
                    )}
                  </button>
                );
              })}
            </div>
            <div className="mt-1.5 px-3 py-1.5 border-t border-white/10 text-[10px] text-slate-500">
              {lang === 'uz' ? 'Esc — yopish' : 'Esc — close'}
            </div>
          </nav>
        </>
      )}

      {/* 3. Main Studio Viewport */}
      {/* 68-bo'lim: bo'lim almashganda GSAP bilan yumshoq fade/slide. */}
      <div ref={viewportRef} className="flex-1 min-h-0 flex flex-col">
      {activeTab === 'evolution' ? (
        /* FULL TAB: EVOLYUTSIYA — birinchi tab: skill qo'shish markazi */
        <main className="flex-1 overflow-hidden flex flex-col">
          <EvolutionModal
            isOpen
            inline
            onClose={() => setActiveTab('workstation')}
            lang={lang}
          />
        </main>
      ) : activeTab === 'agents' ? (
        /* FULL TAB: AGENTLAR KATALOGI */
        <main className="flex-1 overflow-hidden p-5 flex flex-col">
          <AgentsCatalog
            subagents={subagents}
            tasks={tasks}
            lang={lang}
            onNewTask={openComposer}
            onBack={() => setActiveTab('workstation')}
          />
        </main>
      ) : activeTab === 'brain' ? (
        /* FULL TAB: MIYA & YURAK */
        <main className="flex-1 overflow-hidden p-5 flex flex-col">
          <BrainHeartTab
            currentTask={currentTask}
            tasks={tasks}
            lang={lang}
            onRetryTask={handleRetryTask}
          />
        </main>
      ) : activeTab === 'memory' ? (
        /* FULL TAB: XOTIRA */
        <main className="flex-1 overflow-hidden p-5 flex flex-col">
          <MemoryTab lang={lang} />
        </main>
      ) : activeTab === 'gallery' ? (
        /* FULL TAB: ARTEFAKT GALEREYASI */
        <main className="flex-1 overflow-hidden p-5 flex flex-col">
          <GalleryTab lang={lang} />
        </main>
      ) : activeTab === 'apps' ? (
        /* FULL TAB: ILOVALAR */
        <main className="flex-1 overflow-hidden p-5 flex flex-col">
          <AppsTab lang={lang} />
        </main>
      ) : activeTab === 'projects' ? (
        /* FULL TAB: KATTA LOYIHALAR — ko'p bosqichli, restartga chidamli. */
        <main className="flex-1 overflow-hidden flex flex-col">
          <ProjectsView lang={lang} />
        </main>
      ) : activeTab === 'models' ? (
        <main className="flex-1 overflow-hidden flex flex-col"><ModelsView lang={lang} /></main>
      ) : activeTab === 'metrics' ? (
        <main className="flex-1 overflow-hidden flex flex-col"><MetricsView lang={lang} /></main>
      ) : activeTab === 'operator' ? (
        /* FULL TAB: OPERATOR — maqsad -> LLM planner (opencode) -> amallar, 87.3. */
        <main className="flex-1 overflow-hidden flex flex-col">
          <OperatorView lang={lang} />
        </main>
      ) : activeTab === 'sites' ? (
        /* FULL TAB: SAYTLAR - sayt generatori (3D rejim bilan), 56-bo'lim. */
        <main className="flex-1 overflow-hidden flex flex-col">
          <SitesView lang={lang} />
        </main>
      ) : activeTab === 'network' ? (
        /* FULL TAB: AGENT TARMOG'I — ilgari o'ng ustunda terminal ostida edi;
           endi alohida ko'rinish (foydalanuvchi so'rovi). */
        <main className="flex-1 overflow-hidden flex flex-col p-3">
          <Window3BrainGraph
            subagents={subagents}
            activeAgentId={selectedAgentId}
            onSelectAgent={(agentId) => setSelectedAgentId(agentId)}
            activeAgents={tasks
              .filter((t) => t.status === 'working' && t.target_agent)
              .map((t) => t.target_agent.toLowerCase())}
            activeCommandTo={
              brainState?.active_subagent ||
              (currentTask?.status === 'working' ? currentTask?.target_agent : undefined)
            }
            agentReports={agentReports}
            currentTaskStatus={currentTask?.status}
            lang={lang}
          />
        </main>
      ) : (
        /* WORKSTATION: uch ustunli ish stoli */
        <div className="flex-1 flex overflow-hidden w-full h-full gap-1.5 p-1.5">
          {/* ======================================================== */}
          {/* CHAP USTUN: ChatSidebar — chatlar + dvigatel tanlagichi   */}
          {/* ======================================================== */}
          <div
            className="relative flex flex-col border-r border-white/10 shrink-0 bg-[#0a0e1a]/70 backdrop-blur-md"
            style={{ width: leftCollapsed ? 56 : leftWidth }}
            data-testid="chat-sidebar"
            data-collapsed={leftCollapsed ? '1' : '0'}
          >
            <ChatSidebar
              chats={chats}
              activeChatId={activeChatId}
              collapsed={leftCollapsed}
              engines={engines}
              engineInfo={engineInfo as unknown as Record<string, EngineStateMeta>}
              activeEngine={activeEngine}
              lang={lang}
              onSelectChat={(id) => void openChat(id)}
              onNewChat={() => void handleNewChat()}
              onRenameChat={(id, title) => void handleRenameChat(id, title)}
              onTogglePin={(id, pinned) => void handleTogglePin(id, pinned)}
              onDeleteChat={(id) => void handleDeleteChat(id)}
              onSelectEngine={selectEngine}
              onToggleCollapsed={() => setLeftCollapsed((v) => !v)}
              onRefreshEngines={refreshEngineStatus}
            />
            <div
              role="separator"
              aria-orientation="vertical"
              aria-label={lang === 'uz' ? 'Chap panel kengligini o\u2018zgartirish' : 'Resize left panel'}
              onPointerDown={startLeftDrag}
              className="absolute right-0 top-0 h-full w-1 cursor-col-resize hover:bg-sky-400/30 z-20"
            />
          </div>

          {/* ======================================================== */}
          {/* MARKAZIY USTUN: brauzer/tafsilotlar + 3D ko'rinish doki   */}
          {/* ======================================================== */}
          <div className="flex-1 min-w-0 flex flex-col border-r border-white/10 bg-[#0a0e1a]/70 backdrop-blur-md">
            {/* Dalil, natija va jonli brauzer paneli — markazning yuqori qismi,
                o'zi scroll bo'ladi (93.5). */}
            <div className="flex-1 min-h-0 flex flex-col">
              <Window2Browser
                taskId={currentTask?.task_id}
                screenshotUrl={currentTask?.screenshot_url}
                taskEvidence={currentTask?.evidence}
                taskStatus={currentTask?.status}
                targetApp={selectedAgent?.target_app}
                lang={lang}
              />
            </div>
            {/* 93.5: "3D ko'rinish" doki — yig'iladi (36px), sudrab balandlik
                o'zgaradi (120..640), yig'ilganda 3D komponent unmount bo'ladi. */}
            <ResultDock taskId={currentTask?.task_id} taskStatus={currentTask?.status} lang={lang} />
          </div>

          {/* ======================================================== */}
          {/* O'NG USTUN: Chat | Terminal tablari va kenglik drag        */}
          {/* ======================================================== */}
          <div
            className="relative flex flex-col shrink-0 bg-[#0a0e1a]/70 backdrop-blur-md"
            style={{ width: rightWidth }}
            data-testid="right-panel"
            data-tab={rightTab}
          >
            <div
              role="separator"
              aria-orientation="vertical"
              aria-label={lang === 'uz' ? 'O\u2018ng panel kengligini o\u2018zgartirish' : 'Resize right panel'}
              onPointerDown={startRightDrag}
              className="absolute left-0 top-0 h-full w-1 cursor-col-resize hover:bg-sky-400/30 z-20"
            />
            <div className="h-10 shrink-0 px-2 flex items-center justify-between gap-2 border-b border-white/10 bg-[#111720]">
              <div
                role="tablist"
                aria-label={lang === 'uz' ? 'O\u2018ng panel tablari' : 'Right panel tabs'}
                className="flex items-center gap-0.5 bg-slate-950 p-0.5 rounded-lg border border-white/5 text-[11px]"
              >
                <button
                  role="tab"
                  aria-selected={rightTab === 'chat'}
                  onClick={() => setRightTab('chat')}
                  className={`px-2.5 py-1 rounded-md transition font-medium flex items-center gap-1.5 ${
                    rightTab === 'chat' ? 'bg-slate-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  <MessageSquare size={12} aria-hidden="true" />
                  <span>Chat</span>
                </button>
                <button
                  role="tab"
                  aria-selected={rightTab === 'terminal'}
                  onClick={() => setRightTab('terminal')}
                  className={`px-2.5 py-1 rounded-md transition font-medium flex items-center gap-1.5 ${
                    rightTab === 'terminal' ? 'bg-slate-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  <SquareTerminal size={12} aria-hidden="true" />
                  <span>Terminal</span>
                </button>
              </div>
              <span className="text-[10px] font-mono text-slate-500 pr-1">Ctrl+`</span>
            </div>
            {/* 93.4: ChatPanel tab almashganda unmount bo'ladi, terminal esa
                DOM'da qoladi (hidden) — WS sessiyasi uzilmaydi. */}
            <div className="flex-1 min-h-0 flex flex-col overflow-hidden">
              {rightTab === 'chat' && (
                <ChatPanel
                  chatId={activeChatId}
                  chatTitle={chats.find((c) => c.id === activeChatId)?.title || ''}
                  messages={chatMessages}
                  sending={chatSending}
                  error={chatError}
                  lang={lang}
                  onSend={(text) => void handleSendChat(text)}
                  onNewChat={() => void handleNewChat()}
                  onOpenTask={(taskId) => void selectTaskById(taskId)}
                  onRefresh={() => {
                    if (activeChatId) void openChat(activeChatId);
                  }}
                />
              )}
              <Window1Terminal lang={lang} hidden={rightTab !== 'terminal'} />
            </div>
          </div>
        </div>
      )}
      </div>

      {/* 3. Bottom Native Desktop Status Bar */}
      <DesktopStatusBar
        lang={lang}
        wsStatus={wsStatus}
        activeEngine={engineInfo[activeEngine]?.name || activeEngine || 'AI Agent'}
        kernelMode={kernelMode}
        activeSubagent={brainState?.active_subagent || currentTask?.target_agent}
        taskCount={tasks.length}
        budget={
          resourceSummary
            ? {
                usedTokens: Number(resourceSummary.total_tokens ?? 0),
                maxTokens: Number(resourceSummary.max_tokens ?? 0),
                usedCostUsd: Number(resourceSummary.total_cost_usd ?? 0),
                maxBudgetUsd: Number(resourceSummary.max_budget_usd ?? 0),
                isBlocked: Boolean(resourceSummary.is_blocked),
              }
            : undefined
        }
      />

      {/* Bosqich 2: 4 Top Bar Modals */}
      <EvolutionModal
        isOpen={isEvolutionOpen}
        onClose={() => setIsEvolutionOpen(false)}
        lang={lang}
      />

      <ApprovalsModal
        isOpen={isApprovalsOpen}
        onClose={() => setIsApprovalsOpen(false)}
        approvals={approvals}
        onResolve={handleResolveApproval}
        onApproveAll={handleApproveAll}
        lang={lang}
      />

      <ResourceModal
        isOpen={isResourcesOpen}
        onClose={() => setIsResourcesOpen(false)}
        lang={lang}
      />

      <ConnectionsModal
        isOpen={isConnectionsOpen}
        onClose={() => setIsConnectionsOpen(false)}
        lang={lang}
      />

      {/* Kirishda AI agent tanlovi — butun studio shu agentga bog'lanadi */}
      <AgentChoiceModal
        isOpen={isEngineChoiceOpen}
        engines={engines}
        engineInfo={engineInfo}
        current={activeEngine}
        lang={lang}
        loading={enginesLoading}
        loadError={enginesLoadError}
        onRetry={refreshEngineStatus}
        onSelect={(key) => { selectEngine(key); setIsEngineChoiceOpen(false); }}
        onSkip={() => {
          const key = activeEngine || engines[0] || '';
          if (key) {
            localStorage.setItem('conduit-engine', key);
            localStorage.setItem('conduit-launch-agent', key);
          }
          setIsEngineChoiceOpen(false);
        }}
      />

      {/* Vazifa kompozitori — agent katalogi va tezkor harakatlar uchun */}
      <TaskComposer
        key={`${isComposerOpen ? 'open' : 'closed'}-${composerAgent || 'auto'}`}
        isOpen={isComposerOpen}
        onClose={() => setIsComposerOpen(false)}
        subagents={subagents}
        initialAgent={composerAgent}
        kernelMode={kernelMode}
        onDispatch={handleComposerDispatch}
        lang={lang}
      />

      {/* Ctrl+K Command Palette */}
      <CommandPalette
        isOpen={isCmdOpen}
        onClose={() => setIsCmdOpen(false)}
        subagents={subagents}
        onSelectAgent={(id) => setSelectedAgentId(id)}
        onKillAll={handleKillAll}
        onToggleLang={() => setLang(lang === 'uz' ? 'en' : 'uz')}
        onTriggerPreset={async (p, a) => {
          await fetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt: p, target_agent: a }),
          });
        }}
        lang={lang}
      />
      {/* Neon/aurora nur qatlami olib tashlandi — tinch, tekis ish maydoni */}
    </StudioShell>
  );
}
