"""Yagona xavfsizlik chegarasi: Host/Origin, API token va xavfsiz yo'l.

Nega alohida modul: 2026-12-06 auditida bir xil tekshiruvlar 5-6 joyda
nusxalangan va bir-biridan farq qilgan (`/ws/terminal`da Origin bor,
`/ws/task` va `/ws/live`da yo'q; `safe_artifact_path` faqat `abspath`).
Endi chegara bitta joyda: `shared` bo'lmagan qoida = test qilinmagan qoida.

Halol chegara: token CSRF va DNS-rebinding dan himoya qiladi. U agent
sandbox emas — agentlar shu foydalanuvchi huquqida ishlaydi.
"""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import secrets
import threading
from pathlib import Path
from typing import List, Optional

from fastapi import WebSocket
from starlette.types import ASGIApp, Receive, Scope, Send

LOGGER = logging.getLogger("conduit.security")

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parent

# Test mijozlari Host'ni `testserver` qilib yuboradi; ular ham lokal.
TEST_HOSTS = frozenset({"testserver", "testclient"})

DEFAULT_ORIGINS = (
    "http://127.0.0.1:3000",
    "http://localhost:3000",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
)

TOKEN_HEADER = "x-conduit-token"

# WS auth uchun standart kutish. Birinchi xabar darhol keladi; sekin
# tarmoqda ham 1.5s yetadi, lekin env bilan oshirish mumkin.
DEFAULT_WS_AUTH_TIMEOUT = 1.5

# /api ostidagi himoyasiz yo'llar. `/api/health` doker/doctor uchun,
# `/api/onboarding` esa ilova birinchi marta ochilganda token hali
# yaratilmagan bo'lishi mumkin, shuning uchun auth'dan oldin ochiq.
PUBLIC_API_PATHS = frozenset({"/api/health", "/api/onboarding"})

STATE_CHANGING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

_token_lock = threading.Lock()
_token_cache: Optional[str] = None


def allowed_origins() -> List[str]:
    """CORS/WS uchun aniq ro'yxat; env bilan kengaytiriladi (vergul)."""
    extra = os.environ.get("CONDUIT_ALLOWED_ORIGINS", "").strip()
    items = list(DEFAULT_ORIGINS)
    if extra:
        items.extend(item.strip() for item in extra.split(",") if item.strip())
    return items


def split_host(value: Optional[str]) -> tuple[str, Optional[int]]:
    """`Host` sarlavhasini (host, port) ga ajratadi. IPv6 qavslari hisobga olinadi."""
    if not value:
        return "", None
    value = value.strip()
    if value.startswith("["):
        end = value.find("]")
        if end == -1:
            return value.lower(), None
        host = value[1:end].lower()
        rest = value[end + 1:]
        if rest.startswith(":") and rest[1:].isdigit():
            return host, int(rest[1:])
        return host, None
    if value.count(":") == 1:
        host, _, port = value.partition(":")
        if port.isdigit():
            return host.lower(), int(port)
    return value.lower(), None


def host_allowed(host_header: Optional[str]) -> bool:
    """Faqat lokal hostlar (loopback), test mijozlari va env allowlist."""
    host, _port = split_host(host_header)
    if not host:
        return False
    if host in TEST_HOSTS:
        return True
    if host in {"127.0.0.1", "localhost", "::1", "0.0.0.0"}:
        return True
    extra = os.environ.get("CONDUIT_ALLOWED_HOSTS", "").strip()
    if extra:
        allowed = {item.strip().lower() for item in extra.split(",") if item.strip()}
        if host in allowed:
            return True
    return False


def origin_allowed(origin: Optional[str]) -> bool:
    """WS/state-changing so'rov uchun Origin tekshiruvi (CSWSH/CSRF).

    Origin yo'q bo'lsa ruxsat: CLI, skript va test mijozlari Origin
    yubormaydi, brauzer esa doim yuboradi. Token baribir talab qilinadi,
    shuning uchun Origin'siz yo'l xavfsizlikni pasaytirmaydi.
    """
    if not origin:
        return True
    normalized = origin.rstrip("/")
    return normalized in {item.rstrip("/") for item in allowed_origins()}


def token_path() -> Path:
    override = os.environ.get("CONDUIT_API_TOKEN_FILE", "").strip()
    if override:
        return Path(override)
    return PROJECT_DIR / "config" / "api_token"


def _create_token(path: Path) -> str:
    token = secrets.token_hex(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(token + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError as exc:
        # Windows'da chmod cheklangan; fayl foydalanuvchi papkasida.
        LOGGER.warning("Token fayli chmod qilinmadi (%s): %s", path, exc)
    LOGGER.warning(
        "Yangi API token yaratildi: %s (gitignore'da bo'lishi shart)", path
    )
    return token


def load_token() -> str:
    """Tokenni env yoki `config/api_token` dan oladi; yo'q bo'lsa yaratadi.

    Import paytida chaqirilmaydi: testlar env'ni `main` import qilinishidan
    oldin qo'yishi kerak (conftest).
    """
    global _token_cache
    env_token = os.environ.get("CONDUIT_API_TOKEN", "").strip()
    if env_token:
        return env_token
    with _token_lock:
        if _token_cache:
            return _token_cache
        path = token_path()
        if path.exists():
            token = path.read_text(encoding="utf-8").strip()
            if token:
                _token_cache = token
                return token
        _token_cache = _create_token(path)
        return _token_cache


def verify_token(candidate: Optional[str]) -> bool:
    """Fail-closed: bo'sh token hech qachon o'tmaydi, taqqoslash vaqt-bardosh.

    `load_token()` ATAYLAB birinchi chaqiriladi: yangi nusxada (CI, boshqa PC)
    `config/api_token` hali yo'q bo'lishi mumkin. Token fayli shu yerda
    yaratilsa, frontend proksisi ham ishlaydi; aks holda to'liq bootstrap
    halqasi yopilib, butun UI 500 qaytaradi (58-bo'lim).
    """
    expected = load_token()
    if not candidate or not expected:
        return False
    return hmac.compare_digest(str(candidate), expected)


def ws_auth_timeout() -> float:
    raw = os.environ.get("CONDUIT_WS_AUTH_TIMEOUT", "").strip()
    if not raw:
        return DEFAULT_WS_AUTH_TIMEOUT
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_WS_AUTH_TIMEOUT
    return value if value > 0 else DEFAULT_WS_AUTH_TIMEOUT


def safe_join(base: Path | str, *parts: str) -> str:
    r"""`parts` ni `base` ichida qat'iy ushlaydi.

    `realpath` + `commonpath`: `..`, simvolik havola va junction orqali
    chiqish bloklanadi. Windows'da drive almashtirish, `\\?\`/`\\.\`
    prefikslari va `file:stream` (ADS) rad etiladi.
    """
    base_path = os.path.realpath(str(base))
    cleaned: List[str] = []
    for part in parts:
        if part is None:
            raise ValueError("yo'l qismi bo'sh bo'lishi mumkin emas")
        text = str(part)
        if not text:
            raise ValueError("yo'l qismi bo'sh bo'lishi mumkin emas")
        if "\x00" in text:
            raise ValueError("yo'lda NUL belgisi bor")
        if text.startswith("\\\\?\\") or text.startswith("\\\\.\\"):
            raise ValueError("Windows device prefiksi ruxsat etilmagan")
        if ":" in text:
            raise ValueError("yo'lda ':' ruxsat etilmagan")
        if os.path.isabs(text):
            raise ValueError("mutlaq yo'l ruxsat etilmagan")
        # Windows'da `\` ajratgich, Linux'da esa oddiy belgi: `..\..\x` Linux'da
        # realpath orqali ichkarida qolib ketadi va traversal bloklanmaydi
        # (CI'da topilgan, test_security_gate). Har doim `/` ga keltirib,
        # segmentlarni tekshiramiz.
        normalized = text.replace("\\", "/")
        if ".." in normalized.split("/"):
            raise ValueError("yo'lda '..' ruxsat etilmagan")
        cleaned.append(normalized)
    target = os.path.realpath(os.path.join(base_path, *cleaned))
    try:
        inside = os.path.commonpath([base_path, target]) == base_path
    except ValueError as exc:
        raise ValueError(f"yo'l boshqa diskda: {exc}") from exc
    if not inside:
        raise ValueError("yo'l ruxsat etilgan papkadan tashqarida")
    return target


def _header(scope: Scope, name: bytes) -> Optional[str]:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            return value.decode("latin-1")
    return None


async def _deny(scope: Scope, send: Send, status: int, detail: str) -> None:
    if scope["type"] == "websocket":
        return
    body = json.dumps({"detail": detail}).encode("utf-8")
    headers = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(body)).encode("ascii")),
    ]
    # CORS sarlavhasi: 401 ham brauzerga o'qiladigan bo'lsin (CORSMiddleware
    # tashqarida turadi, lekin bu javob undan oldin qaytmaydi).
    origin = _header(scope, b"origin")
    if origin and origin_allowed(origin):
        headers.append((b"access-control-allow-origin", origin.encode("latin-1")))
        headers.append((b"access-control-allow-credentials", b"true"))
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body, "more_body": False})


async def _reject_ws(scope: Scope, send: Send, reason: str) -> None:
    await send({"type": "websocket.close", "code": 1008, "reason": reason})
    LOGGER.warning("WS rad etildi: %s (%s)", reason, scope.get("path"))


class SecurityMiddleware:
    """Host/Origin/token chegarasi. HTTP va WebSocket ikkalasini qamraydi.

    Sof ASGI: `BaseHTTPMiddleware` WS'ni qo'llab-quvvatlamaydi va body'ni
    buferlaydi. Bu middleware `http` va `websocket` scope'larini bir xil
    qoidalar bilan tekshiradi.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in {"http", "websocket"}:
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "").upper()

        if not host_allowed(_header(scope, b"host")):
            if scope["type"] == "websocket":
                await _reject_ws(scope, send, "host ruxsat etilmagan")
            else:
                await _deny(scope, send, 400, "Host ruxsat etilmagan")
            return

        origin = _header(scope, b"origin")
        if origin and not origin_allowed(origin):
            if scope["type"] == "websocket":
                await _reject_ws(scope, send, "origin ruxsat etilmagan")
            else:
                await _deny(scope, send, 403, "Origin ruxsat etilmagan")
            return

        if scope["type"] == "websocket":
            await self.app(scope, receive, send)
            return

        if method == "OPTIONS":
            await self.app(scope, receive, send)
            return

        fetch_site = _header(scope, b"sec-fetch-site")
        if fetch_site == "cross-site":
            await _deny(scope, send, 403, "cross-site so'rov ruxsat etilmagan")
            return

        if method in STATE_CHANGING_METHODS and origin is None:
            # Origin'siz state-changing so'rov brauzerdan kelmaydi; token
            # baribir talab qilinadi. Bu yerda qo'shimcha tekshiruv yo'q —
            # CLI va testlar Origin yubormaydi.
            pass

        if path.startswith("/api") and path not in PUBLIC_API_PATHS:
            if not verify_token(_header(scope, TOKEN_HEADER.encode("ascii"))):
                await _deny(scope, send, 401, "API token talab qilinadi")
                return

        await self.app(scope, receive, send)


async def ws_accept_and_auth(websocket: WebSocket) -> bool:
    """WS'ni qabul qiladi va birinchi xabardagi tokenni tekshiradi.

    Shartnoma (frontend va CLI shunga amal qiladi):
      1. ulanish ochiladi;
      2. mijoz `{"type": "auth", "token": "..."}` yuboradi;
      3. server `{"type": "auth_ok"}` qaytaradi;
      4. shundan keyingina oddiy xabarlar oqadi.
    Token noto'g'ri bo'lsa — 1008 bilan yopiladi (siyosat buzilishi).
    """
    if not origin_allowed(websocket.headers.get("origin")):
        await websocket.close(code=1008, reason="origin ruxsat etilmagan")
        return False
    await websocket.accept()
    try:
        raw = await asyncio.wait_for(websocket.receive_text(), timeout=ws_auth_timeout())
    except asyncio.TimeoutError:
        await websocket.close(code=1008, reason="auth xabari kelmadi")
        return False
    except Exception as exc:  # noqa: BLE001 - uzilish ham auth yo'qligi
        LOGGER.debug("WS auth paytida ulanish uzildi: %s", exc)
        return False

    try:
        payload = json.loads(raw)
    except (TypeError, ValueError):
        await websocket.close(code=1008, reason="auth xabari JSON emas")
        return False

    if not isinstance(payload, dict) or payload.get("type") != "auth":
        await websocket.close(code=1008, reason="auth xabari kutilgan edi")
        return False

    if not verify_token(payload.get("token")):
        await websocket.close(code=1008, reason="token noto'g'ri")
        return False

    await websocket.send_json({"type": "auth_ok"})
    return True
