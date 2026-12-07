/** Backend WebSocket manzili va bir martalik auth chiptasi. */

export function backendWsUrl(path: string): string {
  const explicit = process.env.NEXT_PUBLIC_CONDUIT_WS;
  if (explicit) {
    return explicit.replace(/\/$/, '') + path;
  }
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${window.location.hostname}:8000${path}`;
}

let cachedToken: string | null = null;
let inflight: Promise<string> | null = null;

/** `/api/ws-ticket` orqali tokenni oladi (proxy token qo'shadi). */
export async function getWsTicket(): Promise<string> {
  if (cachedToken) return cachedToken;
  if (!inflight) {
    inflight = fetch('/api/ws-ticket', { cache: 'no-store' })
      .then((res) => {
        if (!res.ok) throw new Error(`WS ticket ${res.status}`);
        return res.json() as Promise<{ token?: string }>;
      })
      .then((payload) => {
        const token = String(payload.token || '');
        if (!token) throw new Error('WS ticket bo\u2018sh');
        cachedToken = token;
        return token;
      })
      .finally(() => {
        inflight = null;
      });
  }
  return inflight;
}

/** Har qanday xabar JSON bo'lsa tipini qaytaradi, aks holda null. */
export function messageType(raw: string): string | null {
  if (!raw.startsWith('{')) return null;
  try {
    const parsed = JSON.parse(raw) as { type?: string };
    return parsed.type || null;
  } catch {
    return null;
  }
}
