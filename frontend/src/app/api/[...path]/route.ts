import { readFileSync } from 'node:fs';
import path from 'node:path';

/**
 * `/api/*` proksisi: brauzer tomon token bilmaydi, uni faqat shu server
 * qo'shadi. Shu sababli 76 ta `fetch('/api/...')` chaqiruvi o'zgarmaydi.
 *
 * Muhim: `Origin` sarlavhasi o'zgartirilmaydi — backend state-changing
 * so'rovlarda uni tekshiradi. `content-encoding`/`content-length` olib
 * tashlanadi, aks holda Next decompress qilingan body bilan yolg'on
 * uzunlik yuboradi.
 */

const BACKEND = process.env.CONDUIT_API || 'http://127.0.0.1:8000';

const HOP_BY_HOP = new Set([
  'host',
  'connection',
  'content-length',
  'accept-encoding',
  'transfer-encoding',
  'keep-alive',
  'upgrade',
]);

const STRIP_RESPONSE = new Set([
  'content-encoding',
  'content-length',
  'transfer-encoding',
  'connection',
  'keep-alive',
]);

let cachedToken: string | null = null;

function tokenFile(): string {
  // Env bilan boshqa joyga ko'chirish mumkin (testlar, CI, boshqa PC) — backend
  // `security.token_path()` bilan bir xil qoidani ishlatadi (58-bo'lim).
  const override = (process.env.CONDUIT_API_TOKEN_FILE || '').trim();
  if (override) return override;
  return path.join(process.cwd(), '..', 'config', 'api_token');
}

function readTokenFile(): string | null {
  try {
    const value = readFileSync(tokenFile(), 'utf-8').trim();
    return value || null;
  } catch {
    return null;
  }
}

async function backendToken(): Promise<string> {
  const envToken = (process.env.CONDUIT_API_TOKEN || '').trim();
  if (envToken) return envToken;
  if (cachedToken) return cachedToken;
  let token = readTokenFile();
  if (!token) {
    // Backend tokenni birinchi himoyalangan so'rovda yaratadi; shu sababli
    // 401 kutiladi, keyin fayl paydo bo'ladi.
    await fetch(`${BACKEND}/api/memory`, { cache: 'no-store' }).catch(() => null);
    token = readTokenFile();
  }
  if (!token) throw new Error('API token topilmadi (config/api_token)');
  cachedToken = token;
  return token;
}

async function proxy(request: Request, context: { params: Promise<{ path: string[] }> }) {
  const { path: segments } = await context.params;
  if (!segments?.length || segments.some((part) => part === '..' || part === '.')) {
    return new Response(JSON.stringify({ detail: 'Noto\u2018g\u2018ri API yo\u2018li' }), {
      status: 400,
      headers: { 'content-type': 'application/json' },
    });
  }

  let token: string;
  try {
    token = await backendToken();
  } catch (error) {
    return new Response(
      JSON.stringify({ detail: error instanceof Error ? error.message : 'Token xatosi' }),
      { status: 500, headers: { 'content-type': 'application/json' } },
    );
  }

  const incoming = new URL(request.url);
  const target = `${BACKEND}/api/${segments.join('/')}${incoming.search}`;

  const headers = new Headers();
  request.headers.forEach((value, key) => {
    if (!HOP_BY_HOP.has(key.toLowerCase())) headers.set(key, value);
  });
  headers.set('x-conduit-token', token);

  const method = request.method.toUpperCase();
  const body = method === 'GET' || method === 'HEAD' ? undefined : await request.arrayBuffer();

  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method,
      headers,
      body,
      redirect: 'manual',
      cache: 'no-store',
    });
  } catch (error) {
    return new Response(
      JSON.stringify({ detail: `Backend ulanmadi: ${error instanceof Error ? error.message : error}` }),
      { status: 502, headers: { 'content-type': 'application/json' } },
    );
  }

  const responseHeaders = new Headers();
  upstream.headers.forEach((value, key) => {
    if (!STRIP_RESPONSE.has(key.toLowerCase())) responseHeaders.set(key, value);
  });

  return new Response(upstream.body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: responseHeaders,
  });
}

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export {
  proxy as GET,
  proxy as POST,
  proxy as PUT,
  proxy as PATCH,
  proxy as DELETE,
  proxy as HEAD,
  proxy as OPTIONS,
};
