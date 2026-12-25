import os
import sys
import io
import zipfile
import logging
import shutil
import uuid
import json
import time
import asyncio
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Response, File, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import database
import apps_manager
import evidence_gate
import subagent_scanner
import manager_router
import workspace_manager
import security_guard
import clone_manager
import project_runner
import security
import site_store
import inputs_store
import win_accept_guard

# 92.13: Windows Proactor `accept()` OSError (WinError 64 — mijoz uzildi) da
# tinglash soketini yopib qo'yardi: API "connection refused", jarayon esa tirik.
win_accept_guard.install()

LOGGER = logging.getLogger("nexus.main")

# 86.4: sayt logotipi — hajm va mazmun chegaralari (SVG ataylab yo'q: XSS).
MAX_LOGO_BYTES = 2 * 1024 * 1024
LOGO_SIGNATURES = {
    ".png": b"\x89PNG",
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".webp": b"RIFF",
}


def _logo_payload_ok(extension: str, data: bytes) -> bool:
    """Kengaytma bilan fayl mazmuni mosligini tekshiradi (magic baytlar)."""
    signature = LOGO_SIGNATURES.get(extension)
    if not signature or not data.startswith(signature):
        return False
    if extension == ".webp":
        return len(data) >= 12 and data[8:12] == b"WEBP"
    return True


def _configure_studio_logging() -> None:
    """DEBUG ham ko'rinsin: aks holda 22 ta tuzatilgan xato yana jim qolardi."""
    formatter = logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s")
    for name in ("nexus", "conduit"):
        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)
        if not logger.handlers:
            handler = logging.StreamHandler()
            handler.setLevel(logging.DEBUG)
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        logger.propagate = False


_configure_studio_logging()

import report_generator
from engine.healer import SelfHealer
from engine import cli_runner

# Initialize database
database.init_db()

# Track running background tasks & approval events
running_tasks: Dict[str, asyncio.Task] = {}
pending_approval_futures: Dict[str, asyncio.Future] = {}

# Jonli sahna: task_id -> shu vazifani kuzatayotgan WebSocket'lar.
TASK_STREAMS: Dict[str, List[WebSocket]] = {}
# `task_completed` allaqachon broadcast qilingan vazifalar. Endpoint o'z
# holat tekshiruvida takror yubormasligi uchun (duplikat hodisa frontend'da
# ovoz/bildirishnomani ikki marta chiqaradi).
TASK_STREAM_COMPLETED: set = set()

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def register(self, websocket: WebSocket) -> None:
        """Auth'dan o'tgan WS'ni ro'yxatga oladi (accept allaqachon qilingan)."""
        if websocket not in self.active_connections:
            self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception as exc:
                LOGGER.warning("WS broadcast yuborilmadi: %s: %s", type(exc).__name__, exc)
                self.disconnect(connection)
        # Jonli sahna: task_id'li xabarlarni shu vazifani kuzatuvchilarga ham yuboramiz.
        task_id = message.get("task_id")
        if task_id:
            # `task_completed` allaqachon yuborilgan bo'lsa, endpoint yana
            # yubormasligi uchun belgi qo'yamiz. Aks holda real vazifa
            # tugaganda mijoz IKKITA `task_completed` oladi: biri shu yerdan
            # (cli_runner `ws_broadcast` chaqiradi), ikkinchisi
            # `websocket_task_stream` ning holat tekshiruvidan.
            if message.get("type") == "task_completed":
                TASK_STREAM_COMPLETED.add(task_id)
            for tws in list(TASK_STREAMS.get(task_id, [])):
                try:
                    await tws.send_json(message)
                except Exception:
                    try:
                        TASK_STREAMS.get(task_id, []).remove(tws)
                    except ValueError as exc:
                        LOGGER.debug("TASK_STREAMS tozalash: %s (task=%s)", exc, task_id)

manager = ConnectionManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure workspaces are initialized
    for agent in ["scout", "inspector", "sculptor", "animator", "editor", "painter", "designer"]:
        workspace_manager.get_agent_workspace(agent)

    # Background CLI processes do not survive a restart, so any task still marked
    # 'working' is orphaned. Fail it explicitly instead of spinning forever.
    try:
        purged = database.purge_test_tasks()
        if purged:
            print(f"[startup] {purged} ta pytest test-vazifasi tozalandi.")
        if database.repair_invalid_resource_limits():
            print("[startup] Nol/manfiy resurs limiti xavfsiz standartga qaytarildi.")
        orphaned = database.reconcile_orphaned_tasks()
        if orphaned:
            print(f"[startup] {orphaned} ta osilib qolgan vazifa INTERRUPTED ga o'tkazildi.")
        interrupted_runs = database.mark_stale_operator_runs()
        if interrupted_runs:
            print(f"[startup] {interrupted_runs} ta operator sessiyasi INTERRUPTED ga o'tkazildi.")
        stalled = project_runner.recover_interrupted()
        if stalled:
            print(f"[startup] {stalled} ta loyiha bosqichi INTERRUPTED ga o'tkazildi (resume mumkin).")
    except Exception as exc:  # noqa: BLE001 - startup must not fail on this
        print(f"[startup] Osilgan vazifalarni tozalashda xato: {exc}")

    # Saqlangan tokenlarni env'ga yuklaymiz (UI orqali kiritilganlar).
    try:
        _apply_tokens()
    except Exception as exc:
        LOGGER.error("Saqlangan tokenlar yuklanmadi: %s: %s", type(exc).__name__, exc)

    # API tokenini startupda tayyorlaymiz: fayl yo'q bo'lsa shu yerda yaratiladi.
    # Aks holda frontend proksisi tokenni topmaydi va butun UI 500 bo'ladi
    # (CI va boshqa PC'da aynan shu holat bo'lgan — 58-bo'lim). Qiymat chop
    # etilmaydi, faqat yo'l va holat logga tushadi.
    try:
        ready = bool(security.load_token())
        state = "ha" if ready else "yoq"
        # LOGGER orqali: `print` faylga yo'naltirilganda blok-buferlanadi va
        # startup qatorlari logda ko'rinmay qoladi.
        LOGGER.info("API token tayyor (%s): %s", security.token_path(), state)
    except Exception as exc:  # noqa: BLE001 - token yo'qligi startupni to'xtatmaydi
        LOGGER.error("API token tayyorlanmadi: %s: %s", type(exc).__name__, exc)

    yield
    # Shutdown: clean up all background processes gracefully
    for task_id, task_coro in list(running_tasks.items()):
        if not task_coro.done():
            task_coro.cancel()
    running_tasks.clear()

app = FastAPI(title="Conduit AI Dashboard API", version="1.0.0", lifespan=lifespan)


def _allowed_origins() -> List[str]:
    """Eski nom — `security.allowed_origins` ga yo'naltirilgan.

    Testlar (`test_ws_origin_security`) shu nomni chaqiradi; qoida bitta
    joyda turishi uchun tanani ko'chirmaymiz.
    """
    return security.allowed_origins()


def _origin_is_allowed(origin: Optional[str]) -> bool:
    """WebSocket uchun Origin tekshiruvi (CSWSH himoyasi) — `security` ga delegatsiya."""
    return security.origin_allowed(origin)


# Xavfsizlik chegarasi CORS'dan OLDIN qo'shiladi: shunda CORS eng tashqi
# qatlam bo'lib qoladi va 401/403 javoblarida ham CORS sarlavhalari bo'ladi.
app.add_middleware(security.SecurityMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(os.path.join(STATIC_DIR, "screenshots"), exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Mahalliy kutubxonalar: Anime.js v4 (CDN'siz, oflayn demo uchun)
ANIMEJS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "vendor", "libraries", "animejs"
)
os.makedirs(ANIMEJS_DIR, exist_ok=True)
app.mount("/library/animejs", StaticFiles(directory=ANIMEJS_DIR), name="animejs-library")

class TaskCreateRequest(BaseModel):
    prompt: str
    target_agent: Optional[str] = "auto"
    execution_mode: Optional[str] = None
    engine: Optional[str] = None

class KernelSettingsRequest(BaseModel):
    active_mode: Optional[str] = None
    eepx_confidence_threshold: Optional[float] = None
    swarm_max_parallel: Optional[int] = None
    auto_heal_swarm: Optional[int] = None

class ApprovalDecisionRequest(BaseModel):
    decision: str  # "approved" or "rejected"

@app.get("/api/health")
@app.get("/health")
def get_health():
    return {"status": "ok", "service": "Conduit API", "version": "1.0.0"}


@app.get("/api/onboarding")
def get_onboarding():
    """Birinchi ishga tushirish holati: token mavjudligi va engine.
    Token QIYMATINI CH QAYTARMASDI — faqat mavjudligi (ok/yo'q)."""
    token_path = security.token_path()
    token_text = ""
    if token_path.exists():
        try:
            token_text = token_path.read_text(encoding="utf-8", errors="ignore").strip()
        except OSError:
            token_text = ""
    token_ok = bool(token_text)

    eng = cli_runner.get_engine_status()
    active = eng.get("active_engine")
    engines = eng.get("engines") or {}
    engine_info = engines.get(active or "", {}) or {}
    engine_available = bool(engine_info.get("available"))
    engine_state = engine_info.get("state") or "ok"

    hints = []
    if not token_ok:
        hints.append({
            "code": "token_missing",
            "uz": "API token topilmadi (config/api_token). Ilovani qayta ishga tushiring.",
            "en": "API token missing (config/api_token). Restart the app.",
        })
    if not engine_available:
        hints.append({
            "code": "engine_missing",
            "uz": f"Engine '{active or '?'}' topilmadi — PATH'da CLI yo'q.",
            "en": f"Engine '{active or '?'}' missing — CLI not on PATH.",
        })
    elif engine_state != "ok":
        hints.append({
            "code": "engine_state",
            "uz": f"Engine '{active}' holati: {engine_state}. {engine_info.get('state_message') or ''}".strip(),
            "en": f"Engine '{active}' state: {engine_state}. {engine_info.get('state_message') or ''}".strip(),
        })

    return {
        "token": {"ok": token_ok},
        "engine": {
            "active": active,
            "available": engine_available,
            "state": engine_state,
            "state_message": engine_info.get("state_message") or "",
            "name": engine_info.get("name", active),
        },
        "ok": bool(token_ok and engine_available and engine_state == "ok"),
        "hints": hints,
    }

@app.get("/api/ws-ticket")
def get_ws_ticket():
    """WS birinchi xabarida ishlatiladigan token.

    Bu endpoint o'zi tokenni talab qiladi (middleware), shuning uchun faqat
    allaqachon autentifikatsiya qilingan UI/CLI oladi. WS'da tokenni URL
    query'ga qo'ymaymiz: u loglarga tushadi.
    """
    return {"token": security.load_token()}

@app.post("/api/inputs")
async def upload_input(file: UploadFile = File(...)):
    """Kirish faylini `workspaces/_inputs/` ga yuklaydi (video/audio/rasm/model).

    Yuklangan yo'l vazifa promptiga qo'shiladi; `video_render` uni
    `resolve_input` orqali topadi (nom bo'yicha, traversal'siz).
    """
    try:
        saved = inputs_store.save_upload(file.file, file.filename or "")
    except inputs_store.InputError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        await file.close()
    return saved


@app.get("/api/inputs")
def get_inputs():
    """`_inputs` dagi fayllar ro'yxati (UI'dagi tanlov uchun)."""
    return {"inputs": inputs_store.list_inputs()}


@app.get("/api/screenshot/latest")
def get_latest_screenshot():
    """Eng so'nggi olingan skrinshot tasvirini qaytaradi."""
    screenshots_dir = os.path.join(STATIC_DIR, "screenshots")
    if os.path.exists(screenshots_dir):
        latest_png = os.path.join(screenshots_dir, "latest.png")
        if os.path.exists(latest_png) and os.path.getsize(latest_png) > 0:
            return FileResponse(latest_png, media_type="image/png")
        
        files = [
            os.path.join(screenshots_dir, f)
            for f in os.listdir(screenshots_dir)
            if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) and f != "latest.png"
        ]
        if files:
            latest_file = max(files, key=os.path.getmtime)
            if os.path.getsize(latest_file) > 0:
                return FileResponse(latest_file, media_type="image/png")

    recent_tasks = database.get_tasks(limit=5)
    for t in recent_tasks:
        s_url = t.get("screenshot_url")
        if s_url:
            if os.path.isabs(s_url) and os.path.exists(s_url):
                return FileResponse(s_url, media_type="image/png")
            if s_url.startswith("/static/"):
                rel_path = os.path.join(os.path.dirname(__file__), s_url.lstrip("/"))
                if os.path.exists(rel_path):
                    return FileResponse(rel_path, media_type="image/png")

    raise HTTPException(status_code=404, detail="Hali skrinshot yo'q")


@app.get("/api/browser/state")
async def browser_state():
    """Live browser presence: is a subagent page open right now?"""
    import live_browser

    return live_browser.state()


@app.get("/api/browser/frame")
async def browser_frame():
    """Current JPEG frame of the subagent browser, for the live view panel."""
    import live_browser

    data = await live_browser.frame()
    if not data:
        raise HTTPException(status_code=404, detail="Brauzer ochilmagan")
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


class BrowserClickRequest(BaseModel):
    x: float
    y: float


@app.post("/api/browser/click")
async def browser_click(req: BrowserClickRequest):
    """Lets the operator click inside the live view."""
    import live_browser

    ok = await live_browser.click_in_view(req.x, req.y)
    return {"success": ok, "state": live_browser.state()}


class BrowserNavRequest(BaseModel):
    url: str


@app.post("/api/browser/navigate")
async def browser_navigate(req: BrowserNavRequest):
    import live_browser
    import url_validation

    try:
        target = url_validation.normalize_navigation_url(req.url)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    ok = await live_browser.navigate(target)
    return {"success": ok, "state": live_browser.state(), "url": target}

class EngineSelectRequest(BaseModel):
    engine: str

@app.get("/api/engine/status")
def get_engine_status():
    return cli_runner.get_engine_status()

@app.get("/api/agent/status")
def get_legacy_agent_status():
    eng = cli_runner.get_engine_status()
    return {
        "is_connected": eng.get("is_connected", True),
        "agent_name": eng.get("engines", {}).get(eng.get("active_engine"), {}).get("name", "Claude Code CLI"),
        "mcp_config_sample": {},
        **eng
    }

@app.post("/api/engine/select")
def select_engine(req: EngineSelectRequest):
    # DIQQAT: yozish uchun XOM faylni o'qiymiz. `load_engine_config()` agents.json
    # bilan birlashtiradi va `fallback_models` kabi maydonlarni saqlab qolmaydi;
    # natijada har select chaqiruvi zaxira model zanjirini o'chirib yuborardi
    # (CI'da shu sabab test_model_quota_fallback yiqilgan — DEBUG.md 49-bo'lim).
    # dist o'rnatmada config/engine.json bo'lmasligi mumkin (u repo sozlamasi;
    # dist unga faqat shu yerda yozadi) — u holda birlashgan konfiguratsiyadan
    # boshlaymiz, aks holda tanlash 500 FileNotFoundError bilan yiqilardi.
    try:
        with open(cli_runner.CONFIG_FILE, encoding="utf-8") as fh:
            raw_cfg = json.load(fh)
    except FileNotFoundError:
        raw_cfg = cli_runner.load_engine_config()
    if req.engine not in raw_cfg.get("engines", {}):
        # Avval noma'lum nom JIM 200 bilan qaytarilardi va foydalanuvchi
        # tanlovi saqlangan deb o'ylardi — hech narsa o'zgarmagan edi.
        available = ", ".join(sorted(raw_cfg.get("engines", {})))
        raise HTTPException(
            status_code=404,
            detail=f"Noma'lum dvigatel: '{req.engine}'. Mavjud: {available}",
        )
    raw_cfg["active_engine"] = req.engine
    os.makedirs(os.path.dirname(cli_runner.CONFIG_FILE), exist_ok=True)
    with open(cli_runner.CONFIG_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(raw_cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")
    status = cli_runner.get_engine_status()
    # Tanlangan CLI o'rnatilmagan bo'lsa foydalanuvchi buni darhol bilishi shart:
    # aks holda "tanladim, lekin ishlamayapti" degan shikoyat qaytadi (58-bo'lim).
    meta = (raw_cfg.get("engines", {}) or {}).get(req.engine) or {}
    binary = meta.get("binary")
    if binary and not shutil.which(binary):
        status["warning"] = (
            f"'{binary}' tizimda topilmadi: '{req.engine}' tanlandi, lekin hozir "
            "ishlaydigan zaxira engine ishlatiladi. Uni o'rnatish yoki PATH ga qo'shish kerak."
        )
    return status

class AppCreateRequest(BaseModel):
    name: str
    exe_path: str
    run_template: Optional[str] = ""
    extension: Optional[str] = ""
    category: Optional[str] = "Creative"

class AppToggleRequest(BaseModel):
    enabled: bool

@app.get("/api/apps")
def get_apps():
    return apps_manager.get_apps_status()

@app.post("/api/apps")
def add_new_app(req: AppCreateRequest):
    app_id = req.name.strip().lower().replace(" ", "_")
    ok = apps_manager.add_app_to_registry(
        app_id=app_id,
        name=req.name.strip(),
        category=req.category or "Creative",
        executable=os.path.basename(req.exe_path) if req.exe_path else f"{app_id}.exe",
        exe_path=req.exe_path.strip(),
        run_template=req.run_template or "",
        extension=req.extension or ""
    )
    if not ok:
        raise HTTPException(status_code=500, detail="Ilovani ro'yxatga qo'shib bo'lmadi")
    return {"success": True, "apps": apps_manager.get_apps_status()}

@app.patch("/api/apps/{app_id}/toggle")
def toggle_app_endpoint(app_id: str, req: AppToggleRequest):
    ok = apps_manager.toggle_app_enabled(app_id, req.enabled)
    if not ok:
        raise HTTPException(status_code=404, detail="Ilova topilmadi yoki o'zgartirilmadi")
    return {"success": True, "app_id": app_id, "enabled": req.enabled}

# ==================== FAZA 4: ILOVA ADAPTERLARI VA BLENDER ====================

class AdapterRunRequest(BaseModel):
    app_id: str
    script: Optional[str] = None
    args: Optional[List[str]] = None
    headless: Optional[bool] = True

class BlenderExecuteRequest(BaseModel):
    code: str
    model_name: Optional[str] = "3d_scene"

@app.get("/api/adapter/apps")
def get_adapter_apps_endpoint():
    import app_adapter
    return app_adapter.get_all_adapters_status()

@app.post("/api/adapter/blender")
def execute_blender_endpoint(req: BlenderExecuteRequest):
    import app_adapter
    return app_adapter.execute_blender_headless(req.code, model_name=req.model_name)

@app.get("/api/figma/file/{file_key}")
def get_figma_file_endpoint(file_key: str):
    import app_adapter
    return app_adapter.get_figma_project_info(file_key)

@app.get("/api/subagents")
def get_subagents():
    return subagent_scanner.scan_subagents()

@app.get("/api/tasks")
def list_tasks():
    return database.get_tasks()

@app.delete("/api/tasks/history")
def clear_task_history():
    deleted = database.purge_finished_tasks()
    return {"success": True, "deleted": deleted}

@app.get("/api/tasks/{task_id}")
def get_task_detail(task_id: str):
    task = database.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    logs = database.get_logs(task_id)
    return {"task": task, "logs": logs}


# ==================== 93: CHATLAR (ChatSidebar / ChatPanel) ====================

class ChatCreateRequest(BaseModel):
    title: Optional[str] = ""
    engine: Optional[str] = None


class ChatUpdateRequest(BaseModel):
    title: Optional[str] = None
    pinned: Optional[bool] = None


class ChatMessageRequest(BaseModel):
    content: str
    role: Optional[str] = "user"
    task_id: Optional[str] = None


class ChatMessageTaskRequest(BaseModel):
    task_id: Optional[str] = None


def _chat_task_summary(task_id: Optional[str]) -> Optional[Dict[str, Any]]:
    """Chat xabariga biriktirilgan vazifaning qisqartmasi (93.1)."""
    if not task_id:
        return None
    task = database.get_task(task_id)
    if not task:
        return None
    return {
        "task_id": task.get("task_id"),
        "title": task.get("title") or "",
        "status": task.get("status") or "",
        "target_agent": task.get("target_agent") or "",
        "evidence": (task.get("evidence") or "")[:600],
        "screenshot_url": task.get("screenshot_url") or "",
    }


def _enrich_chat(chat: Dict[str, Any]) -> Dict[str, Any]:
    for message in chat.get("messages") or []:
        message["task"] = _chat_task_summary(message.get("task_id"))
    return chat


@app.get("/api/chats")
def list_chats_endpoint():
    return {"chats": database.list_chats()}


@app.post("/api/chats")
def create_chat_endpoint(req: ChatCreateRequest):
    return database.create_chat(title=req.title or "", engine=req.engine)


@app.get("/api/chats/{chat_id}")
def get_chat_endpoint(chat_id: int):
    chat = database.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat topilmadi")
    return _enrich_chat(chat)


@app.patch("/api/chats/{chat_id}")
def update_chat_endpoint(chat_id: int, req: ChatUpdateRequest):
    if req.title is None and req.pinned is None:
        raise HTTPException(status_code=400, detail="O'zgartirish uchun title yoki pinned kerak")
    updated = database.update_chat(chat_id, title=req.title, pinned=req.pinned)
    if not updated:
        raise HTTPException(status_code=404, detail="Chat topilmadi")
    # Ro'yxat/qisqartma javobi: xabarlar tarixi PATCH javobida kerak emas.
    updated.pop("messages", None)
    return updated


@app.delete("/api/chats/{chat_id}")
def delete_chat_endpoint(chat_id: int):
    if not database.delete_chat(chat_id):
        raise HTTPException(status_code=404, detail="Chat topilmadi")
    return {"success": True, "id": chat_id}


@app.post("/api/chats/{chat_id}/messages")
def add_chat_message_endpoint(chat_id: int, req: ChatMessageRequest):
    content = (req.content or "").strip()
    if not content:
        raise HTTPException(status_code=400, detail="Xabar bo'sh bo'lishi mumkin emas")
    role = (req.role or "user").strip().lower()
    if role not in ("user", "assistant"):
        raise HTTPException(status_code=400, detail="role 'user' yoki 'assistant' bo'lishi kerak")
    message = database.add_chat_message(chat_id, role, content, task_id=req.task_id)
    if not message:
        raise HTTPException(status_code=404, detail="Chat topilmadi")
    chat = database.get_chat(chat_id) or {}
    return {
        "message": message,
        "chat": {
            "id": chat.get("id"),
            "title": chat.get("title"),
            "engine": chat.get("engine"),
            "updated_at": chat.get("updated_at"),
        },
    }


@app.patch("/api/chats/{chat_id}/messages/{message_id}")
def set_chat_message_task_endpoint(chat_id: int, message_id: int, req: ChatMessageTaskRequest):
    message = database.set_chat_message_task(chat_id, message_id, req.task_id)
    if not message:
        raise HTTPException(status_code=404, detail="Xabar topilmadi")
    message["task"] = _chat_task_summary(message.get("task_id"))
    return {"message": message}


@app.get("/api/tasks/{task_id}/artifacts")
def get_task_artifacts_endpoint(task_id: str):
    """Vazifa papkasidagi rasmlar / GLB modellar / boshqa fayllar (93.2)."""
    import artifacts

    try:
        groups = artifacts.task_artifacts(task_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"task_id": task_id, **groups}


@app.post("/api/tasks/{task_id}/retry")
async def retry_task_endpoint(task_id: str):
    task = database.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Vazifa topilmadi")
    
    # Qayta urinishni boshlash
    database.update_task_step(task_id, "planner", "working", output="Qayta urinish boshlanmoqda...", evidence="")
    database.add_log(task_id, task["target_agent"], "INFO", "Foydalanuvchi tomonidan qayta urinish (Retry) ishga tushirildi.")
    await manager.broadcast({
        "type": "task_update",
        "task_id": task_id,
        "data": {
            "current_step": "planner",
            "status": "working",
            "output": "Qayta urinish boshlandi...",
            "evidence": None
        }
    })
    
    bg_task = asyncio.create_task(execute_task_lifecycle(task_id, task["target_agent"], task["prompt"]))
    running_tasks[task_id] = bg_task
    return {"success": True, "task_id": task_id, "status": "retrying"}

@app.get("/api/tasks/{task_id}/report")
def get_task_report_endpoint(task_id: str, format: str = "markdown"):
    if format.lower() == "html":
        html = report_generator.generate_task_html_report(task_id)
        return Response(content=html, media_type="text/html")
    else:
        md = report_generator.generate_task_markdown_report(task_id)
        return Response(content=md, media_type="text/markdown")

# ==================== KERNEL V2 / EEPX / SUPER AGENT ENDPOINTS ====================

@app.get("/api/kernel/settings")
def get_kernel_settings_endpoint():
    return database.get_kernel_settings()

@app.post("/api/kernel/settings")
def set_kernel_settings_endpoint(req: KernelSettingsRequest):
    if req.active_mode and req.active_mode not in ["standard", "eepx", "super_agent", "deepx", "deepsearch"]:
        raise HTTPException(status_code=400, detail="Noto'g'ri rejim. Ruxsat etilgan: standard, eepx, super_agent, deepx, deepsearch")
    updated = database.set_kernel_settings(
        active_mode=req.active_mode,
        eepx_confidence_threshold=req.eepx_confidence_threshold,
        swarm_max_parallel=req.swarm_max_parallel,
        auto_heal_swarm=req.auto_heal_swarm
    )
    return {"success": True, "settings": updated}

@app.get("/api/kernel/telemetry")
def get_kernel_telemetry_endpoint():
    settings = database.get_kernel_settings()
    res_summary = database.get_resource_summary()
    return {
        "active_mode": settings.get("active_mode", "standard"),
        "confidence_threshold": settings.get("eepx_confidence_threshold", 0.8),
        "swarm_parallel_limit": settings.get("swarm_max_parallel", 3),
        "auto_healing_active": bool(settings.get("auto_heal_swarm", 1)),
        "total_cost_usd": res_summary.get("total_cost_usd", 0.0),
        "total_tokens": res_summary.get("total_tokens", 0),
        "is_budget_blocked": res_summary.get("is_blocked", False),
        "running_tasks_count": len(running_tasks),
        "kernel_version": "2.4.0-elite"
    }

@app.get("/api/tasks/{task_id}/deepx/thoughts")
def get_task_deepx_thoughts_endpoint(task_id: str):
    thoughts = database.get_deepx_thoughts(task_id)
    return {"task_id": task_id, "thoughts": thoughts, "count": len(thoughts)}

@app.get("/api/tasks/{task_id}/deepx/citations")
def get_task_deepx_citations_endpoint(task_id: str):
    citations = database.get_deepsearch_citations(task_id)
    return {"task_id": task_id, "citations": citations, "count": len(citations)}

@app.get("/api/tasks/{task_id}/deepx/blueprint")
def get_task_deepx_blueprint_endpoint(task_id: str):
    blueprint = database.get_mvp_blueprint(task_id)
    return {"task_id": task_id, "blueprint": blueprint}


def _scaffold_project_dir(task_id: str) -> tuple[Dict[str, Any], str]:
    blueprint = database.get_mvp_blueprint(task_id)
    if not blueprint:
        raise HTTPException(status_code=404, detail="Bu vazifa uchun MVP blueprint yo'q")
    name = blueprint.get("project_name") or ""
    try:
        project_dir = security.safe_join(workspace_manager.get_agent_workspace("superagent"), name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Loyiha yo'li xavfsiz emas: {exc}") from exc
    return blueprint, project_dir


def _iter_scaffold_files(project_dir: str):
    """Scaffold fayllarini yuritadi (kesh/manifest hisobga olinmaydi)."""
    for root, dirs, names in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fname in names:
            if (
                fname.endswith(".pyc")
                or fname == "SCAFFOLD_MANIFEST.json"
                or fname == "MVP_BLUEPRINT.json"
            ):
                continue
            full = os.path.join(root, fname)
            rel = os.path.relpath(full, project_dir).replace("\\", "/")
            yield full, rel


@app.get("/api/tasks/{task_id}/project")
def get_task_project_endpoint(task_id: str):
    blueprint, project_dir = _scaffold_project_dir(task_id)
    manifest: Optional[Dict[str, Any]] = None
    manifest_path = os.path.join(project_dir, "SCAFFOLD_MANIFEST.json")
    if os.path.isfile(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as handle:
                manifest = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            manifest = {"status": "unreadable", "error": str(exc)}

    files: List[Dict[str, Any]] = []
    if os.path.isdir(project_dir):
        for full, rel in _iter_scaffold_files(project_dir):
            try:
                size = os.path.getsize(full)
            except OSError:
                size = 0
            files.append({"path": rel, "bytes": size})
            if len(files) >= 500:
                break

    return {
        "task_id": task_id,
        "project_name": blueprint.get("project_name"),
        "project_dir": os.path.relpath(project_dir, workspace_manager.WORKSPACES_ROOT).replace("\\", "/"),
        "scaffold_status": blueprint.get("scaffold_status"),
        "manifest": manifest,
        "files": sorted(files, key=lambda item: item["path"]),
        "file_count": len(files),
        "runtime_verified": bool((manifest or {}).get("runtime_verified")),
    }


@app.get("/api/tasks/{task_id}/project/file")
def get_task_project_file_endpoint(task_id: str, path: str):
    _blueprint, project_dir = _scaffold_project_dir(task_id)
    try:
        target = security.safe_join(project_dir, *[part for part in path.replace("\\", "/").split("/") if part])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Noto'g'ri yo'l: {exc}") from exc
    if not os.path.isfile(target):
        raise HTTPException(status_code=404, detail="Fayl topilmadi")
    return FileResponse(target, filename=os.path.basename(target))


@app.get("/api/tasks/{task_id}/project/archive")
def get_task_project_archive_endpoint(task_id: str):
    _blueprint, project_dir = _scaffold_project_dir(task_id)
    if not os.path.isdir(project_dir):
        raise HTTPException(status_code=404, detail="Loyiha papkasi topilmadi")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for full, rel in _iter_scaffold_files(project_dir):
            archive.write(full, rel)
    payload = buffer.getvalue()
    return Response(
        content=payload,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{task_id}-project.zip"'},
    )


@app.post("/api/sentinel/audit")
async def trigger_sentinel_audit_endpoint(task_id: str, prompt: Optional[str] = "Ad-hoc security stress-test"):
    # `ConduitKernel` modul boshida import qilinmagan — bu endpoint shu sababdan
    # HAR DOIM 500 (NameError) qaytarardi. Kernel og'ir modul, shuning uchun
    # boshqa joylardagi kabi chaqiruv paytida import qilamiz.
    from engine.kernel import ConduitKernel

    kernel = ConduitKernel(ws_broadcast=manager.broadcast)
    super_ws = workspace_manager.get_agent_workspace("superagent")
    report = await kernel.run_sentinel_stress_test(task_id, super_ws, prompt)
    return {"task_id": task_id, "report": report}

@app.get("/api/tasks/{task_id}/eepx")
def get_task_eepx_traces_endpoint(task_id: str):
    traces = database.get_eepx_traces(task_id)
    return {"task_id": task_id, "traces": traces, "count": len(traces)}

@app.get("/api/tasks/{task_id}/swarm")
def get_task_swarm_stages_endpoint(task_id: str):
    stages = database.get_swarm_stages(task_id)
    return {"mission_id": task_id, "stages": stages, "count": len(stages)}

@app.get("/api/healing/events")
def get_healing_events_endpoint(task_id: Optional[str] = None):
    return SelfHealer.get_healing_events(task_id)

@app.post("/api/tasks/{task_id}/self-heal")
async def trigger_task_self_heal_endpoint(task_id: str):
    task = database.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Vazifa topilmadi")
    err_text = task.get("evidence", "Noma'lum xatolik")
    agent = task.get("target_agent", "scout")
    heal_evt = SelfHealer.apply_auto_heal(task_id, agent, task.get("prompt", ""), err_text, attempt=1)
    
    database.update_task_step(task_id, "planner", "working", output=f"Self-Healing faol: {heal_evt['diagnosis']}")
    await manager.broadcast({
        "type": "self_heal_triggered",
        "task_id": task_id,
        "healing_event": heal_evt
    })
    bg_task = asyncio.create_task(execute_task_lifecycle(task_id, agent, heal_evt["healed_prompt"]))
    running_tasks[task_id] = bg_task
    return {"success": True, "healing_event": heal_evt}

@app.get("/api/tasks/{task_id}/logs")
def get_task_logs(task_id: str):
    return database.get_logs(task_id)

@app.get("/api/brain/state/{task_id}")
def get_brain_state_endpoint(task_id: str):
    state = database.get_brain_state(task_id)
    if not state:
        return {"task_id": task_id, "status": "idle", "thought": "Faol emas"}
    return state

@app.get("/api/brain/events/{task_id}")
def get_brain_events_endpoint(task_id: str):
    return database.get_events(task_id)

class MemoryCreateRequest(BaseModel):
    key: str
    value: str
    source_task: Optional[str] = ""

class MemoryItemUpdateRequest(BaseModel):
    key: str
    value: str

@app.get("/api/memory")
def get_memories_endpoint(search: Optional[str] = None):
    return database.get_memories(search)

@app.post("/api/memory")
def create_memory_endpoint(req: MemoryCreateRequest):
    return database.create_memory(req.key, req.value, req.source_task)

@app.put("/api/memory/{memory_id:int}")
def update_memory_endpoint(memory_id: int, req: MemoryItemUpdateRequest):
    item = database.update_memory(memory_id, req.key, req.value)
    if not item:
        raise HTTPException(status_code=404, detail="Xotira elementi topilmadi")
    return item

@app.delete("/api/memory/{memory_id:int}")
def delete_memory_endpoint(memory_id: int):
    ok = database.delete_memory(memory_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Xotira elementi topilmadi")
    return {"success": True, "id": memory_id}

class MemoryUpdateRequest(BaseModel):
    content: str

@app.get("/api/memory/{name}")
def get_memory_block_endpoint(name: str):
    import memory_manager
    try:
        memory_manager.get_block_path(name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"name": name, "content": memory_manager.read_memory_block(name)}

@app.post("/api/memory/{name}")
def update_memory_block_endpoint(name: str, req: MemoryUpdateRequest):
    import memory_manager
    try:
        memory_manager.get_block_path(name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    ok = memory_manager.write_memory_block(name, req.content)
    if not ok:
        raise HTTPException(status_code=500, detail="Xotira blokini saqlab bo'lmadi")
    return {"name": name, "content": memory_manager.read_memory_block(name), "saved": True}

@app.get("/api/heart/queue")
def get_heart_queue_endpoint():
    from engine import heart
    return heart.get_queue_status()

@app.post("/api/heart/rollback/{task_id}")
def rollback_task_checkpoint(task_id: str):
    from engine import heart
    chks = heart.CHECKPOINTS.get(task_id, [])
    if not chks:
        raise HTTPException(status_code=404, detail="Ushbu vazifa uchun checkpoint topilmadi")
    last_chk = chks[-1]
    return {"success": True, "rollback": last_chk}

@app.get("/api/approvals")
def get_approvals():
    approvals = database.get_pending_approvals()
    for a in approvals:
        action = a.get("action_type", "")
        desc = a.get("risk_description", "").lower()
        a["is_dangerous"] = (
            action in ["file_delete", "git_push", "db_drop", "system_cmd"]
            or any(kw in desc for kw in ["o'chirish", "delete", "rm", "git push", "drop", "wipe"])
        )
    return approvals

@app.post("/api/approvals/approve-all")
async def approve_all_endpoint():
    count = database.approve_all_pending_approvals()
    for aid, fut in list(pending_approval_futures.items()):
        if not fut.done():
            fut.set_result(True)
        del pending_approval_futures[aid]
    await manager.broadcast({
        "type": "approvals_cleared",
        "count": count
    })
    return {"success": True, "approved_count": count}

@app.post("/api/approvals/{approval_id}/resolve")
async def resolve_approval_endpoint(approval_id: str, req: ApprovalDecisionRequest):
    approval = database.get_approval(approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found")

    decision = req.decision.lower()
    if decision not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'")

    database.resolve_approval(approval_id, decision)
    
    # Yangi ilova qo'shish tasdig'i
    if approval.get("action_type") == "add_app":
        details = {}
        try:
            details = json.loads(approval.get("details_json", "{}"))
        except Exception as exc:
            LOGGER.error("Approval details JSON o'qilmadi: %s: %s", type(exc).__name__, exc)
        app_id = details.get("app_id")
        app_name = details.get("app_name")
        category = details.get("category", "Productivity")

        if decision == "approved" and app_id and app_name:
            import subagent_creator
            subagent_creator.create_dynamic_subagent(app_id, app_name, category)
            database.add_log(approval.get("task_id"), "Manager", "INFO", f"'{app_name}' subagenti va apps.json qatori muvaffaqiyatli yaratildi.")
        else:
            database.add_log(approval.get("task_id"), "Manager", "WARNING", f"'{app_name}' ilovasini qo'shish foydalanuvchi tomonidan rad etildi.")
            database.update_task_step(approval.get("task_id"), "completed", "BLOCKED", evidence=f"Foydalanuvchi '{app_name}' ilovasini qo'shishni rad etdi.")

    # Notify waiting future
    if approval_id in pending_approval_futures:
        fut = pending_approval_futures[approval_id]
        if not fut.done():
            fut.set_result(decision == "approved")
        del pending_approval_futures[approval_id]

    await manager.broadcast({
        "type": "approval_resolved",
        "approval_id": approval_id,
        "decision": decision
    })

    return {"success": True, "approval_id": approval_id, "decision": decision}

# ==================== SKILLS & EVOLUTION ENDPOINTS ====================

class SkillCreateRequest(BaseModel):
    name: str
    description: str
    prompt_template: str
    target_subagents: List[str] = ["*"]
    trigger_keywords: List[str] = []
    source_task_id: Optional[str] = None
    force: bool = False

class SkillUpdateRequest(BaseModel):
    name: str
    description: str
    prompt_template: str
    target_subagents: List[str] = ["*"]
    trigger_keywords: List[str] = []

class SkillToggleRequest(BaseModel):
    enabled: bool

class SkillTestRequest(BaseModel):
    test_prompt: str

class ResourceLimitRequest(BaseModel):
    max_budget_usd: float = Field(gt=0)
    max_tokens: int = Field(gt=0)

@app.get("/api/skills")
def get_skills_endpoint():
    return database.get_skills()

@app.post("/api/skills")
def create_skill_endpoint(req: SkillCreateRequest):
    conflict = database.check_skill_conflict(req.name, req.trigger_keywords)
    if conflict and not req.force:
        return JSONResponse(status_code=409, content={"error": "conflict", "message": conflict})
    skill = database.create_skill(
        name=req.name,
        description=req.description,
        prompt_template=req.prompt_template,
        target_subagents=req.target_subagents,
        trigger_keywords=req.trigger_keywords,
        source_task_id=req.source_task_id
    )
    return skill

@app.put("/api/skills/{skill_id}")
def update_skill_endpoint(skill_id: str, req: SkillUpdateRequest):
    skill = database.update_skill(
        skill_id=skill_id,
        name=req.name,
        description=req.description,
        prompt_template=req.prompt_template,
        target_subagents=req.target_subagents,
        trigger_keywords=req.trigger_keywords
    )
    if not skill:
        raise HTTPException(status_code=404, detail="Skill topilmadi")
    return skill

@app.put("/api/skills/{skill_id}/toggle")
def toggle_skill_endpoint(skill_id: str, req: SkillToggleRequest):
    skill = database.toggle_skill(skill_id, req.enabled)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill topilmadi")
    return skill

@app.delete("/api/skills/{skill_id}")
def delete_skill_endpoint(skill_id: str):
    ok = database.delete_skill(skill_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Skill topilmadi")
    return {"success": True, "id": skill_id}

@app.post("/api/skills/{skill_id}/test")
async def test_skill_endpoint(skill_id: str, req: SkillTestRequest):
    """Skill promptga haqiqatan qo'shilishini tekshiradi.

    Halollik: agent ishga tushirilmaydi va "PASS" deb da'vo qilinmaydi —
    faqat `build_skills_block` natijasida skill nomi bor-yo'qligi qaytariladi.
    """
    skill = database.get_skill(skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill topilmadi")
    targets = skill.get("target_subagents", ["*"])
    target = targets[0] if targets and targets[0] != "*" else "scout"
    block = cli_runner.build_skills_block(target, req.test_prompt)
    applied = bool(skill.get("enabled")) and (skill["name"] in block)
    return {
        "success": applied,
        "skill_id": skill_id,
        "skill_name": skill["name"],
        "tested_with_agent": target,
        "prompt_evaluated": req.test_prompt,
        "status": "applied_to_prompt" if applied else "not_applied",
        "prompt_block_preview": block[:400],
        "note": "Agent ishga tushirilmadi — faqat prompt in'ektsiyasi tekshirildi.",
    }

@app.post("/api/skills/from-task/{task_id}")
def create_skill_from_task_endpoint(task_id: str):
    task = database.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Vazifa topilmadi")
    if task.get("status") != "PASS":
        raise HTTPException(status_code=400, detail="Faqat PASS vazifadan skill yaratish mumkin")
    if not (task.get("evidence") or "").strip():
        raise HTTPException(status_code=400, detail="Vazifada dalil yo'q — skill yaratilmaydi")
    agent = task.get("target_agent", "scout")
    title = task.get("title", "Yangi skill")
    prompt = task.get("prompt", "")
    skill = database.create_skill(
        name=f"{agent.capitalize()} - {title[:25]}",
        description=f"'{prompt[:50]}' vazifasidan avtomatik o'zlashtirilgan skill.",
        prompt_template=prompt,
        target_subagents=[agent],
        trigger_keywords=[w.lower() for w in prompt.split() if len(w) > 3][:4],
        source_task_id=task_id
    )
    return skill

@app.get("/api/user-memory")
async def get_user_memory():
    """Suhbat xotirasi: uslub profili + oxirgi muloqotlar."""
    import user_memory

    return {
        "profile": user_memory.get_style_profile(),
        "interactions": user_memory.list_interactions(50),
    }


@app.get("/api/user-memory/recall")
async def recall_user_memory(q: str = ""):
    """Yangi so'rovga o'xshash o'tgan suhbatlar."""
    import user_memory

    return {"matches": user_memory.recall_similar(q, limit=5)}


@app.delete("/api/user-memory")
async def reset_user_memory():
    """Suhbat xotirasini tozalash."""
    import user_memory

    deleted = user_memory.reset_memory()
    return {"success": True, "deleted": deleted}


@app.get("/api/artifacts")
async def list_artifacts():
    """Barcha workspace artefaktlari (galereya uchun)."""
    import artifacts

    return {"artifacts": artifacts.list_artifacts()}


@app.get("/api/artifacts/file")
async def artifact_file(path: str):
    """Workspace ichidagi bitta artefakt faylini xavfsiz qaytaradi."""
    import artifacts
    from fastapi.responses import FileResponse

    try:
        full = artifacts.safe_artifact_path(path)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return FileResponse(full, media_type=artifacts.MEDIA_MIME.get(
        os.path.splitext(full)[1].lower(), "text/plain"
    ))


class TokenRequest(BaseModel):
    name: str
    value: str


TOKEN_NAMES = {"NOTION_TOKEN", "SLACK_BOT_TOKEN", "GITHUB_TOKEN"}


def _tokens_file() -> str:
    return os.path.join(os.path.dirname(__file__), "..", "config", "tokens.json")


def _load_tokens() -> dict:
    path = _tokens_file()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception as exc:
            LOGGER.error("Token fayli o'qilmadi (%s): %s: %s", path, type(exc).__name__, exc)
            return {}
    return {}


def _apply_tokens() -> None:
    for name, value in _load_tokens().items():
        if name in TOKEN_NAMES and value:
            os.environ[name] = value


@app.get("/api/tokens")
async def get_tokens():
    """Qaysi tokenlar sozlangan (qiymat hech qachon qaytarilmaydi)."""
    saved = _load_tokens()
    return {
        name: {
            "configured": bool(saved.get(name) or os.environ.get(name, "").strip()),
        }
        for name in sorted(TOKEN_NAMES)
    }


@app.post("/api/tokens")
async def set_token(req: TokenRequest):
    """Tokenni saqlaydi (config/tokens.json, gitignored) va darhol qo'llaydi."""
    name = req.name.strip().upper()
    if name not in TOKEN_NAMES:
        raise HTTPException(status_code=400, detail=f"Noma'lum token: {name}")
    if not req.value.strip():
        raise HTTPException(status_code=400, detail="Token bo'sh")
    path = _tokens_file()
    saved = _load_tokens()
    saved[name] = req.value.strip()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(saved, fh, indent=2)
    os.environ[name] = saved[name]
    return {"success": True, "name": name, "configured": True}


@app.delete("/api/tokens/{name}")
async def delete_token(name: str):
    name = name.strip().upper()
    if name not in TOKEN_NAMES:
        raise HTTPException(status_code=400, detail=f"Noma'lum token: {name}")
    saved = _load_tokens()
    saved.pop(name, None)
    with open(_tokens_file(), "w", encoding="utf-8") as fh:
        json.dump(saved, fh, indent=2)
    os.environ.pop(name, None)
    return {"success": True, "name": name, "configured": False}


class PipelineRequest(BaseModel):
    steps: list
    name: str = ""


class VideoRequest(BaseModel):
    goal: str
    scenes: int = 3
    seconds: float = 2.0
    music: str = ""
    transition: str = "fade"
    transition_seconds: float = 0.5


@app.post("/api/pipeline")
async def create_pipeline(req: PipelineRequest):
    """Agentlar zanjirini yaratadi va darhol ishga tushiradi."""
    import pipeline as pipeline_mod

    try:
        pipe = pipeline_mod.create_pipeline(req.steps, req.name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    async def runner() -> None:
        async def _lifecycle_adapter(tid: str, step_prompt: str, step_agent: str):
            await execute_task_lifecycle(tid, step_agent, step_prompt)

        await pipeline_mod.run_pipeline_async(pipe["pipeline_id"], _lifecycle_adapter)

    bg = asyncio.create_task(runner())
    running_tasks[pipe["pipeline_id"]] = bg
    return pipe


@app.post("/api/video")
async def create_video_pipeline(req: VideoRequest):
    """Bitta maqsad -> N sahna (sculptor) -> montaj (editor) zanjiri."""
    import pipeline as pipeline_mod

    try:
        steps = pipeline_mod.build_video_steps(
            req.goal, req.scenes, req.seconds, req.music,
            req.transition, req.transition_seconds,
        )
        pipe = pipeline_mod.create_pipeline(steps, name=f"video: {req.goal[:40]}")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    async def runner() -> None:
        async def _lifecycle_adapter(tid: str, step_prompt: str, step_agent: str):
            await execute_task_lifecycle(tid, step_agent, step_prompt)

        await pipeline_mod.run_pipeline_async(pipe["pipeline_id"], _lifecycle_adapter)

    bg = asyncio.create_task(runner())
    running_tasks[pipe["pipeline_id"]] = bg
    return pipe


@app.get("/api/pipelines")
async def list_pipelines():
    import pipeline as pipeline_mod

    return {"pipelines": pipeline_mod.list_pipelines()}


@app.get("/api/pipeline/{pid}")
async def get_pipeline(pid: str):
    import pipeline as pipeline_mod

    pipe = pipeline_mod.get_pipeline(pid)
    if not pipe:
        raise HTTPException(status_code=404, detail="Zanjir topilmadi")
    return pipe


@app.get("/api/lessons")
def get_lessons_endpoint():
    return database.get_lessons()

@app.post("/api/lessons/{lesson_id}/approve")
def approve_lesson_endpoint(lesson_id: str):
    result = database.approve_lesson(lesson_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Saboq topilmadi")
    if result.get("error"):
        raise HTTPException(
            status_code=409,
            detail=f"Saboq tasdiqlanmadi — skill yaratilmadi: {result['error']}",
        )
    return {
        "success": True,
        "lesson_id": lesson_id,
        "status": "approved",
        "skill": result.get("skill"),
    }

@app.post("/api/lessons/{lesson_id}/dismiss")
def dismiss_lesson_endpoint(lesson_id: str):
    ok = database.dismiss_lesson(lesson_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Saboq topilmadi")
    return {"success": True, "lesson_id": lesson_id, "status": "dismissed"}

# ==================== RESOURCE MONITORING & BUDGET ====================

@app.get("/api/tools/catalog")
def get_tool_catalog_endpoint():
    """Subagentlar asosiy agentga bog'langan tool'lar sifatida (universal CLI shartnomasi)."""
    import tool_registry  # type: ignore
    return tool_registry.build_tool_catalog()

@app.get("/api/resources")
def get_resources_endpoint():
    return database.get_resource_summary()

@app.post("/api/resources/limit")
def update_resources_limit_endpoint(req: ResourceLimitRequest):
    return database.update_resource_limits(req.max_budget_usd, req.max_tokens)

# ==================== CONNECTION & CLI HEALTH ====================

@app.get("/api/connections")
def get_connections_endpoint():
    tools_def = [
        {"id": "claude", "name": "Claude Code CLI", "category": "AI LLM Engine"},
        {"id": "gh", "name": "GitHub CLI (gh)", "category": "Version Control"},
        {"id": "figma", "name": "Figma Developer Tool", "category": "Design & UI"},
        {"id": "git", "name": "Git CLI", "category": "Version Control"},
        {"id": "python", "name": "Python 3 Runtime", "category": "Core Runtime"},
        {"id": "node", "name": "Node.js & npm", "category": "Frontend Runtime"},
        {"id": "hyperframes", "name": "Hyperframes Video", "category": "Media Engine"},
        {"id": "ffmpeg", "name": "FFmpeg Engine", "category": "Media Processing"},
        {"id": "chrome", "name": "Google Chrome Headless", "category": "Browser Studio"}
    ]
    results = []
    for td in tools_def:
        tid = td["id"]
        path = shutil.which(tid)
        if not path and tid == "chrome":
            for cand in [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe")
            ]:
                if os.path.exists(cand):
                    path = cand
                    break
        if not path and tid == "python":
            path = sys.executable

        status = "ready" if path else "missing"
        results.append({
            "id": tid,
            "name": td["name"],
            "category": td["category"],
            "status": status,
            "path": path or "O'rnatilmagan yoki PATH da yo'q",
            "is_ready": status == "ready"
        })
    return results

@app.post("/api/connections/check/{tool_id}")
def check_connection_endpoint(tool_id: str):
    path = shutil.which(tool_id)
    if not path and tool_id == "chrome":
        for cand in [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe")
        ]:
            if os.path.exists(cand):
                path = cand
                break
    if not path and tool_id == "python":
        path = sys.executable

    return {
        "id": tool_id,
        "status": "ready" if path else "missing",
        "path": path or "O'rnatilmagan",
        "is_ready": bool(path)
    }

class PermissionModeRequest(BaseModel):
    mode: str

@app.get("/api/settings/permission-mode")
def get_permission_mode_endpoint():
    return {"mode": security_guard.get_permission_mode()}

@app.post("/api/settings/permission-mode")
def set_permission_mode_endpoint(req: PermissionModeRequest):
    if req.mode not in security_guard.PERMISSION_MODES:
        raise HTTPException(status_code=400, detail="Noto'g'ri ruxsat darajasi")
    mode = security_guard.set_permission_mode(req.mode)
    return {"mode": mode, "success": True}

async def wait_for_approval(approval_id: str, timeout_seconds: int = 120) -> bool:
    loop = asyncio.get_running_loop()
    fut = loop.create_future()
    pending_approval_futures[approval_id] = fut
    try:
        result = await asyncio.wait_for(fut, timeout=timeout_seconds)
        return result
    except asyncio.TimeoutError:
        database.resolve_approval(approval_id, "rejected")
        return False
    finally:
        if approval_id in pending_approval_futures:
            del pending_approval_futures[approval_id]

async def execute_task_lifecycle(task_id: str, target_agent: str, prompt: str, approval_id: Optional[str] = None):
    from engine import heart
    semaphore = heart.get_parallel_semaphore()
    ws_lock = heart.get_workspace_lock(target_agent)

    try:
        loop_result: Dict[str, Any] = {}
        async with semaphore:
            async with ws_lock:
                # Har bir vazifa o'z holat mashinasiga ega
                state_machine = heart.HeartStateMachine(task_id, prompt, ws_broadcast=manager.broadcast)
                state_machine.active_subagent = target_agent

                if approval_id:
                    approved = await wait_for_approval(approval_id)
                    if not approved:
                        await state_machine.transition("BLOCKED", agent="heart", reason="Foydalanuvchi ilovani qo'shishni rad etdi.")
                        database.update_task_step(task_id, "completed", "BLOCKED", evidence="Foydalanuvchi talab qilingan ilovani qo'shishni rad etdi.")
                        await manager.broadcast({
                            "type": "task_completed",
                            "task_id": task_id,
                            "target_agent": target_agent,
                            "status": "BLOCKED",
                            "evidence": "Foydalanuvchi talab qilingan ilovani qo'shishni rad etdi."
                        })
                        return
                    unlisted = manager_router.detect_unlisted_app(prompt)
                    if unlisted:
                        target_agent = unlisted["id"]
                        state_machine.active_subagent = target_agent

                await manager.broadcast({
                    "type": "subagent_activated",
                    "agent": target_agent,
                    "task_id": task_id,
                    "status": "working"
                })

                t_rec = database.get_task(task_id)
                current_mode = (t_rec.get("execution_mode") if t_rec else None) or database.get_kernel_settings().get("active_mode", "standard")

                # Aniq tanlangan agent global quvur rejimidan ustun turadi (DEBUG.md 42-bo'lim).
                # Aks holda "deepx" yoqilganda Sentinel/Painter kabi agentlar o'z ishini
                # bajarmay, bir xil "17 fayl / 100/100" MVP hisobotini qaytarardi.
                _meta_agents = {"", "auto", "super_agent", "superagent", "swarm", "commander", "brain"}
                explicit_agent = (target_agent or "").lower().strip() not in _meta_agents
                if explicit_agent and current_mode in ("deepx", "deepsearch", "eepx"):
                    database.add_log(
                        task_id,
                        "Manager",
                        "INFO",
                        f"Aniq agent tanlandi ({target_agent}) — '{current_mode}' quvuri o'rniga bevosita ijro.",
                    )
                    current_mode = "standard"

                if current_mode == "deepx":
                    from engine.kernel import ConduitKernel
                    kernel = ConduitKernel(ws_broadcast=manager.broadcast)
                    await kernel.run_deepx_pipeline(task_id=task_id, prompt=prompt, target_agent=target_agent)
                elif current_mode == "eepx":
                    from engine.kernel import ConduitKernel
                    kernel = ConduitKernel(ws_broadcast=manager.broadcast)
                    await kernel.run_eepx_pipeline(task_id=task_id, target_agent=target_agent, prompt=prompt)
                elif current_mode == "super_agent" or target_agent in ["super_agent", "superagent", "swarm", "commander"]:
                    if cli_runner.goal_is_visual(prompt):
                        from engine.kernel import ConduitKernel
                        kernel = ConduitKernel(ws_broadcast=manager.broadcast)
                        await kernel.run_super_agent_swarm(mission_id=task_id, goal=prompt)
                    else:
                        # Vizual bo'lmagan hisobot/audit vazifasi: swarm uni
                        # designer+inspector ga bo'lib, dalilni yopa olmaydi.
                        # Superagent o'zi bajaradi (report.md + VERDICT).
                        database.add_log(
                            task_id, "superagent", "INFO",
                            "Vizual bo'lmagan vazifa: swarm o'rniga bevosita ijro (report.md dalili).",
                        )
                        loop_result = await cli_runner.run_agent_loop(
                            task_id=task_id,
                            subagent="superagent",
                            task_goal=prompt,
                            engine_key=(t_rec or {}).get("engine"),
                            ws_broadcast=manager.broadcast
                        ) or {}
                elif target_agent in ["brain", "manager"]:
                    from engine import brain
                    await brain.run_heartbeat_loop(
                        task_id=task_id,
                        goal=prompt,
                        ws_broadcast=manager.broadcast
                    )
                else:
                    # Haqiqiy CLI Agent Loop (Claude Code / AGY) orqali subagentni boshqarish
                    loop_result = await cli_runner.run_agent_loop(
                        task_id=task_id,
                        subagent=target_agent,
                        task_goal=prompt,
                        engine_key=(t_rec or {}).get("engine"),
                        ws_broadcast=manager.broadcast
                    ) or {}

                # Resurs sarfini qayd qilish va saboq taklif qilish
                t_data = database.get_task(task_id)
                # total_duration may be present but NULL, and `.get(key, default)`
                # only falls back when the key is missing - hence the explicit check.
                dur = (t_data or {}).get("total_duration")
                if not isinstance(dur, (int, float)):
                    dur = 5.0
                # Provider o'zi token sarfini e'lon qilsa — shundan foydalanamiz;
                # aks holda (masalan instrument agentlar) eski konservativ baho.
                usage = loop_result.get("usage") or {}
                prompt_toks = int(usage.get("prompt_tokens") or max(len(prompt) // 3, 40))
                comp_toks = int(
                    usage.get("completion_tokens")
                    or (max(len(t_data.get("evidence", "") or "") // 3, 60) if t_data else 60)
                )
                # 92.10: opencode `step_finish` cost (free tier'da 0.0) — haqiqiy bo'lsa shu.
                real_cost = usage.get("cost_usd")
                database.record_resource_usage(
                    task_id, target_agent, prompt_toks, comp_toks, dur,
                    cost_usd=real_cost if isinstance(real_cost, (int, float)) else None,
                )

                # Dalilga asoslangan saboq (PASS/FAIL/BLOCKED) — EEPX/DeepX barcha rejimlarda.
                lesson = _record_task_lesson(task_id, target_agent, prompt, dur, t_data)
                if lesson:
                    await manager.broadcast({
                        "type": "lesson_suggested",
                        "lesson": lesson
                    })
    except Exception as e:
        err_msg = f"Ijroda xatolik: {str(e)}"
        database.add_log(task_id, target_agent, "ERROR", err_msg)
        database.update_task_step(task_id, "completed", "FAIL", evidence=err_msg)
        failed_row = database.get_task(task_id)
        try:
            lesson = _record_task_lesson(task_id, target_agent, prompt, 0.0, failed_row)
            if lesson:
                await manager.broadcast({"type": "lesson_suggested", "lesson": lesson})
        except Exception as lesson_exc:  # noqa: BLE001 - saboq yozilmasa asosiy xato yashirilmaydi
            LOGGER.warning("Saboq yozilmadi: %s: %s", type(lesson_exc).__name__, lesson_exc)
        await manager.broadcast({
            "type": "task_error",
            "task_id": task_id,
            "error": err_msg
        })
    finally:
        if task_id in running_tasks:
            del running_tasks[task_id]

_LOOP_MARKERS = ("python tools.py", "conduit ", "npm ", "pytest", "uvicorn", "python -m ")


def _record_task_lesson(
    task_id: str,
    agent: str,
    prompt: str,
    duration: float,
    task_row: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Vazifa natijasidan dalilga asoslangan saboq yozadi (PASS/FAIL/BLOCKED).

    Halollik qoidalari:
    - PASS bo'lsa ham, dalilda takrorlanadigan buyruq zanjiri bo'lmasa skill taklif qilinmaydi.
    - FAIL/BLOCKED uchun faqat diagnostik saboq (proposed_skill = {}).
    - Bir vazifa uchun ikkinchi marta yozilmaydi (idempotent).
    """
    if not task_row:
        return None
    status = str(task_row.get("status") or "").upper()
    if status not in ("PASS", "FAIL", "BLOCKED"):
        return None
    if database.lesson_exists_for_task(task_id):
        return None

    evidence = str(task_row.get("evidence") or "").strip()
    logs = database.get_logs(task_id) or []
    problems = [
        f"{row.get('level')}: {row.get('message')}"
        for row in logs
        if str(row.get("level") or "").upper() in ("ERROR", "WARNING")
    ]
    steps = [
        line.strip()
        for line in evidence.splitlines()
        if any(marker in line.lower() for marker in _LOOP_MARKERS)
    ]

    proposed: Dict[str, Any] = {}
    if status == "PASS" and steps:
        proposed = {
            "name": f"{agent.capitalize()} - {prompt[:25]}",
            "description": f"Dalilda takrorlangan ish zanjiri ({len(steps)} qadam).",
            "prompt_template": "\n".join(steps[:6]),
            "target_subagents": [agent],
            "trigger_keywords": [w.lower() for w in prompt.split() if len(w) > 3][:4],
        }

    summary_parts = [f"Holat: {status}. Vaqt: {round(duration, 1)}s. Agent: {agent}."]
    if problems:
        summary_parts.append("Birinchi muammo: " + problems[0][:300])
    if evidence:
        summary_parts.append("Dalil: " + evidence[:300])
    if not evidence:
        summary_parts.append("Dalil yo'q — saboq faqat holatga asoslangan.")

    title = (
        f"{prompt[:35]} tajribasi"
        if status == "PASS"
        else f"Xato saboqi: {prompt[:30]}"
    )
    return database.create_lesson(
        task_id=task_id,
        title=title,
        summary=" ".join(summary_parts),
        proposed_skill=proposed,
    )


@app.post("/api/tasks")
async def create_new_task(request: TaskCreateRequest):
    prompt = request.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt maydoni bo'sh bo'lishi mumkin emas.")

    # Noma'lum agent bilan vazifa yaratish — keyinchalik hech qachon bajarilmaydigan
    # "qora tuynuk" task qoldiradi. Boshidanoq rad etamiz.
    try:
        manager_router.validate_agent_id(request.target_agent)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    task_id = f"task_{uuid.uuid4().hex[:8]}"
    
    # 0. Resurs va byudjet limitini tekshirish
    is_blocked, block_reason = database.check_resource_limit()
    if is_blocked:
        target_agent = request.target_agent or "scout"
        active_mode = request.execution_mode or database.get_kernel_settings().get("active_mode", "standard")
        task = database.create_task(task_id, prompt[:60], prompt, target_agent, execution_mode=active_mode)
        database.update_task_step(task_id, "completed", "BLOCKED", evidence=block_reason)
        database.add_log(task_id, "ResourceLimit", "ERROR", block_reason)
        await manager.broadcast({
            "type": "task_created",
            "task": database.get_task(task_id)
        })
        await manager.broadcast({
            "type": "task_completed",
            "task_id": task_id,
            "target_agent": target_agent,
            "status": "BLOCKED",
            "evidence": block_reason
        })
        return {
            "success": False,
            "task_id": task_id,
            "target_agent": target_agent,
            "status": "BLOCKED",
            "reason": block_reason
        }
    
    # 2. Ro'yxatda yo'q ilova talab qilinsa tekshirish
    unlisted = manager_router.detect_unlisted_app(prompt)
    approval_id = None
    
    if unlisted:
        app_name = unlisted["name"]
        app_id = unlisted["id"]
        source = unlisted["official_source"]
        category = unlisted["category"]
        approval_id = f"appr_{uuid.uuid4().hex[:6]}"
        reason = f"Bu vazifa uchun '{app_name}' kerak. Qo'shishga ruxsat berasizmi? (Rasmiy manba: {source})"
        target_agent = app_id

        database.create_approval(
            approval_id=approval_id,
            task_id=task_id,
            agent_id="Manager",
            action_type="add_app",
            risk_description=reason,
            details={"app_id": app_id, "app_name": app_name, "category": category, "source": source}
        )
    else:
        target_agent, reason = manager_router.route_task(prompt, request.target_agent)
    
    # 2.5. Tanlangan subagent-tool'i uchun qolgan byudjet yetarlimi?
    # Bu token modelining faqat ko'rsatkich emas, bajarishdagi himoyasidir.
    tool_budget_reason = None
    try:
        import tool_registry
        catalog = tool_registry.build_tool_catalog(include_budget=True)
        selected_tool = next(
            (t for t in catalog.get("tools", []) if t.get("subagent") == target_agent), None
        )
        if selected_tool and selected_tool.get("within_remaining_budget") is False:
            tool_budget_reason = (
                f"'{target_agent}' tool'i uchun byudjet yetarli emas: "
                f"taxminiy {selected_tool.get('estimated_execution_tokens')} token / "
                f"${selected_tool.get('estimated_cost_usd')}."
            )
    except Exception as exc:
        LOGGER.error("Tool byudjeti tekshirilmadi: %s: %s", type(exc).__name__, exc)

    if tool_budget_reason:
        active_mode = request.execution_mode or database.get_kernel_settings().get("active_mode", "standard")
        database.create_task(task_id, prompt[:60], prompt, target_agent, execution_mode=active_mode)
        database.update_task_step(task_id, "completed", "BLOCKED", evidence=tool_budget_reason)
        database.add_log(task_id, "BudgetGuard", "ERROR", tool_budget_reason)
        await manager.broadcast({"type": "task_created", "task": database.get_task(task_id)})
        await manager.broadcast({
            "type": "task_completed",
            "task_id": task_id,
            "target_agent": target_agent,
            "status": "BLOCKED",
            "evidence": tool_budget_reason,
        })
        return {
            "success": False,
            "task_id": task_id,
            "target_agent": target_agent,
            "status": "BLOCKED",
            "reason": tool_budget_reason,
        }

    active_mode = request.execution_mode or database.get_kernel_settings().get("active_mode", "standard")
    task = database.create_task(task_id, prompt[:60], prompt, target_agent, execution_mode=active_mode,
                                engine=request.engine)
    database.add_log(task_id, "Manager", "INFO", f"Vazifa qabul qilindi. Manager qarori: {reason}")
    # Remember what the user asked, in their own words, for style learning.
    try:
        import user_memory
        user_memory.record_interaction(task_id, target_agent, prompt)
    except Exception as exc:
        LOGGER.error("Foydalanuvchi uslubi saqlanmadi: %s: %s", type(exc).__name__, exc)

    await manager.broadcast({
        "type": "task_created",
        "task": task,
        "routing_reason": reason
    })

    if approval_id:
        await manager.broadcast({
            "type": "approval_required",
            "approval": {
                "approval_id": approval_id,
                "task_id": task_id,
                "action_type": "add_app",
                "reason": reason,
                "details": {"app_id": unlisted["id"], "app_name": unlisted["name"]}
            }
        })

    task_coro = asyncio.create_task(execute_task_lifecycle(task_id, target_agent, prompt, approval_id=approval_id))
    running_tasks[task_id] = task_coro

    return {
        "success": True,
        "task_id": task_id,
        "target_agent": target_agent,
        "routing_reason": reason,
        "requires_approval": bool(approval_id),
        "approval_id": approval_id,
        "task": task
    }

@app.post("/api/kill-all")
async def kill_all_processes():
    cli_runner.kill_all_cli_processes()
    cancelled_count = 0
    for task_id, task_coro in list(running_tasks.items()):
        if not task_coro.done():
            task_coro.cancel()
            cancelled_count += 1
            database.add_log(task_id, "System", "WARNING", "Vazifa 'Kill all' signali bilan to'xtatildi.")
            database.update_task_step(task_id, "completed", "FAIL", evidence="To'xtatildi (Cancelled by user)")
    running_tasks.clear()

    # Reject any pending approvals
    for app_id, fut in list(pending_approval_futures.items()):
        if not fut.done():
            fut.set_result(False)
            database.resolve_approval(app_id, "rejected")
    pending_approval_futures.clear()

    await manager.broadcast({
        "type": "kill_all",
        "message": "Barcha faol subagent jarayonlari to'xtatildi va xavfsiz tozalandi."
    })
    return {"success": True, "cancelled_count": cancelled_count, "message": "All tasks terminated and cleaned up."}

# ==================== TOOLS ENGINE & DEEPSEARCH ENDPOINTS ====================

class CloneCreateRequest(BaseModel):
    url: str
    name: Optional[str] = None
    commit_pin: Optional[str] = None


@app.post("/api/clones")
async def api_clone_repository(req: CloneCreateRequest):
    """Haqiqiy GitHub klonini loyiha ichidagi clones/ papkaga oladi."""
    try:
        result = await asyncio.to_thread(
            clone_manager.clone_repository, req.url, req.name, req.commit_pin
        )
    except clone_manager.CloneError as exc:
        LOGGER.warning("Klonlash rad etildi: %s", exc)
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        LOGGER.error("Klonlash xatosi: %s: %s", type(exc).__name__, exc)
        raise HTTPException(status_code=500, detail=f"Klonlash xatosi: {type(exc).__name__}")
    await manager.broadcast({"type": "clone_progress", "status": "ready", "clone": result})
    return {"success": True, "clone": result}


@app.get("/api/clones")
async def api_list_clones():
    return {"clones": clone_manager.list_clones()}


@app.get("/api/clones/{name}")
async def api_get_clone(name: str):
    try:
        info = clone_manager.get_clone(name)
    except clone_manager.CloneError as exc:
        # `get_clone` topilmasa istisno tashlaydi — ushlanmasa 500 bo'lardi.
        raise HTTPException(status_code=404, detail=str(exc))
    return {"clone": info}


@app.post("/api/clones/{name}/refresh")
async def api_refresh_clone(name: str):
    try:
        result = await asyncio.to_thread(clone_manager.refresh_clone, name)
    except clone_manager.CloneError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        LOGGER.error("Klon yangilash xatosi: %s: %s", type(exc).__name__, exc)
        raise HTTPException(status_code=500, detail=f"Yangilash xatosi: {type(exc).__name__}")
    return {"success": True, "clone": result}


@app.delete("/api/clones/{name}")
async def api_delete_clone(name: str):
    try:
        clone_manager.delete_clone(name)
    except clone_manager.CloneError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"success": True, "name": name}


@app.get("/api/research")
async def list_research_reports():
    import datetime as _dt
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    research_dir = os.path.join(workspace_root, "research")
    os.makedirs(research_dir, exist_ok=True)
    reports = []
    for f in os.listdir(research_dir):
        if f.endswith(".md"):
            fp = os.path.join(research_dir, f)
            stat = os.stat(fp)
            topic = f[:-3].replace("_", " ").title()
            reports.append({
                "filename": f,
                "topic": topic,
                "path": f"/research/{f}",
                "updated_at": _dt.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "size_bytes": stat.st_size
            })
    return {"success": True, "reports": sorted(reports, key=lambda x: x["updated_at"], reverse=True)}

@app.get("/api/research/{topic}")
async def get_research_report(topic: str):
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    clean_t = topic.lower().replace(" ", "_").replace(".md", "")
    try:
        fp = security.safe_join(os.path.join(workspace_root, "research"), f"{clean_t}.md")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not os.path.exists(fp):
        raise HTTPException(status_code=404, detail=f"Tadqiqot hisoboti '{topic}' topilmadi.")
    with open(fp, "r", encoding="utf-8") as f:
        rep_content = f.read()
    return {"success": True, "topic": topic, "content": rep_content}

@app.get("/api/tools/candidates")
async def get_tool_candidates():
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    candidates_fp = os.path.join(workspace_root, "tools", "candidates.json")
    if not os.path.exists(candidates_fp):
        return {"success": True, "candidates": []}
    try:
        with open(candidates_fp, "r", encoding="utf-8") as f:
            candidates = json.load(f)
        return {"success": True, "candidates": candidates}
    except Exception as e:
        return {"success": False, "error": str(e), "candidates": []}

@app.post("/api/tools/deepsearch")
async def run_deepsearch_endpoint(payload: Dict[str, Any]):
    topic = payload.get("topic", "").strip()
    if not topic:
        raise HTTPException(status_code=400, detail="Mavzu (topic) ko'rsatilishi shart.")
    from engine.deepsearch import DeepSearchEngine
    from engine.deepx import DeepXAnalyzer
    ds = DeepSearchEngine()
    analyzer = DeepXAnalyzer()
    candidates = await ds.search_candidates_for_topic(topic)
    evaluated = [analyzer.evaluate_candidate(c) for c in candidates]
    report_path = analyzer.generate_research_report(topic, evaluated)
    analyzer.update_candidates_json(evaluated)
    return {
        "success": True,
        "topic": topic,
        "total_candidates": len(evaluated),
        "report_file": report_path,
        "candidates": evaluated,
        "source_errors": list(getattr(ds, "source_errors", []) or []),
    }


async def _task_preview_frame(task_id: str) -> Optional[dict]:
    """Jonli sahna uchun preview kadr manbasi.

    Ustuvorlik:
    1. Subagent brauzer oynasi ochiq bo'lsa — jonli JPEG kadr (base64).
    2. Vazifa workspace'ida vazifa boshlangandan keyin yaratilgan eng yangi
       rasm fayli bo'lsa — u kadr sifatida yuboriladi (rasm/render topshiriqlari).
    3. Aks holda None — klient matn oqimini ko'rsatadi.
    """
    # 1) Jonli brauzer
    try:
        import live_browser
        # `live_browser.state()` kaliti `is_open` (avval bu yerda `open`
        # so'ralgan edi — kalit hech qachon topilmasdi va brauzer kadri
        # BIR MARTA HAM olinmagan: har doim `None` qaytardi).
        if live_browser.state().get("is_open"):
            data = await live_browser.frame()
            if data:
                import base64
                return {"source": "browser", "mime": "image/jpeg",
                        "data": "data:image/jpeg;base64," + base64.b64encode(data).decode()}
    except Exception as exc:
        print(f"[live_scene] brauzer kadri olinmadi ({task_id}): {exc}")

    # 2) Workspace'dagi eng yangi rasm artefakti
    task = database.get_task(task_id)
    if not task:
        return None
    agent = task.get("target_agent") or ""
    if not agent:
        return None
    ws_dir = workspace_manager.get_agent_workspace(agent)
    started = task.get("created_at") or ""
    import datetime as _dt
    try:
        started_ts = _dt.datetime.fromisoformat(started.replace("Z", "+00:00")).timestamp() if started else 0
    except ValueError:
        started_ts = 0
    best = None
    for root, _dirs, files in os.walk(ws_dir):
        for fname in files:
            if fname.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                path = os.path.join(root, fname)
                try:
                    mtime = os.path.getmtime(path)
                except OSError:
                    continue
                # Yarim yozilgan kadrlarni o'qishga urinmaymiz (progressiv render).
                if time.time() - mtime < 0.6:
                    continue
                if mtime >= started_ts and (best is None or mtime > best[0]):
                    best = (mtime, path)
    if not best:
        return None
    try:
        from PIL import Image
        import base64
        import io
        img = Image.open(best[1])
        img.thumbnail((1280, 1280))
        buf = io.BytesIO()
        img.convert("RGB").save(buf, "JPEG", quality=70)
        try:
            rel = os.path.relpath(best[1], os.path.dirname(__file__)).replace(os.sep, "/")
            url_path = "/" + rel
        except ValueError:
            # Workspace boshqa diskda bo'lishi mumkin (masalan, loyiha E:,
            # test vaqtinchalik papkasi C:). Relativ yo'l o'rniga mutlaq
            # normallashtirilgan yo'lni beramiz; kadrning o'zi base64 bilan
            # keladi, shuning uchun preview ishlashda davom etadi.
            url_path = best[1].replace(os.sep, "/")
        return {"source": "artifact", "mime": "image/jpeg", "path": url_path,
                "data": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()}
    except Exception as exc:
        print(f"[live_scene] artefakt kadri tayyorlanmadi ({task_id}): {exc}")
        return None


# ---------------------------------------------------------------------------
# Katta loyihalar (ko'p bosqichli, restartga chidamli quvur) — 45-bo'lim
# ---------------------------------------------------------------------------
class ProjectCreateRequest(BaseModel):
    goal: str
    name: Optional[str] = None
    phases: Optional[List[Dict[str, Any]]] = None
    budget_tokens: int = 0


@app.post("/api/projects")
async def create_project_endpoint(req: ProjectCreateRequest):
    """Yangi ko'p bosqichli loyiha yaratadi va darhol ishga tushiradi."""
    try:
        project = project_runner.create_project(
            req.goal, name=req.name, phases=req.phases, budget_tokens=req.budget_tokens
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    bg = asyncio.create_task(project_runner.run_project(project["project_id"], execute_task_lifecycle))
    running_tasks[project["project_id"]] = bg

    def _cleanup(_):
        running_tasks.pop(project["project_id"], None)

    bg.add_done_callback(_cleanup)
    return project


@app.get("/api/projects")
async def list_projects_endpoint():
    return {"projects": project_runner.list_projects(30)}


@app.get("/api/projects/{project_id}")
async def get_project_endpoint(project_id: str):
    project = project_runner.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")
    return project


@app.post("/api/projects/{project_id}/resume")
async def resume_project_endpoint(project_id: str):
    """To'xtagan loyihani bajarilgan bosqichlarni qayta ishlamasdan davom ettiradi."""
    project = project_runner.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")
    if project["status"] == "running":
        raise HTTPException(status_code=409, detail="Loyiha allaqachon ishlayapti")
    for phase in project["phases"]:
        if phase["status"] in {"failed", "blocked", "interrupted"}:
            project_runner._update_phase(project_id, phase["idx"], status="pending")
    bg = asyncio.create_task(project_runner.run_project(project_id, execute_task_lifecycle))
    running_tasks[project_id] = bg

    def _cleanup(_):
        running_tasks.pop(project_id, None)

    bg.add_done_callback(_cleanup)
    return {"project_id": project_id, "status": "resumed"}


# ---------------------------------------------------------------------------
# Saytlar (site generatori) — 56-bo'lim
# ---------------------------------------------------------------------------
class SiteCreateRequest(BaseModel):
    goal: str
    measure: bool = True


@app.get("/api/sites")
async def list_sites_endpoint():
    """Publikatsiya qilingan saytlar ro'yxati (static/sites)."""
    return {"sites": site_store.list_sites()}


@app.post("/api/sites")
async def create_site_endpoint(req: SiteCreateRequest):
    """Talabdan sayt yaratadi; `measure=True` bo'lsa brauzer o'lchovi ham olinadi.

    Generatsiya sinxron va bir necha soniya oladi, shuning uchun threadpool'da
    bajariladi — event loop bloklanmaydi (56-bo'lim).
    """
    try:
        result = await asyncio.to_thread(site_store.generate_site, req.goal, None, "designer", req.measure)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:  # noqa: BLE001 - sabab foydalanuvchiga ko'rsatiladi
        logging.exception("Sayt generatsiyasi yiqildi")
        raise HTTPException(status_code=500, detail=f"Sayt yaratilmadi: {exc}") from exc
    return result


@app.get("/api/sites/{slug}")
async def get_site_endpoint(slug: str):
    try:
        site = site_store.get_site(slug)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not site:
        raise HTTPException(status_code=404, detail="Sayt topilmadi")
    return site


class SiteSpecRequest(BaseModel):
    """B2: sayt tuzilmasini tahrirlash (bloklar tartibi + density + matn)."""

    blocks: List[str]
    density: str = "regular"
    copy_data: Dict[str, str] = Field(default_factory=dict, alias="copy")


@app.get("/api/sites/{slug}/spec")
async def get_site_spec_endpoint(slug: str):
    try:
        spec = site_store.read_spec(slug)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not spec:
        raise HTTPException(status_code=404, detail="Sayt topilmadi")
    return spec


@app.put("/api/sites/{slug}/spec")
async def save_site_spec_endpoint(slug: str, req: SiteSpecRequest):
    """Specni saqlaydi va saytni qayta yig'adi (fotosuratlar saqlanadi)."""
    try:
        result = await asyncio.to_thread(
            site_store.save_spec,
            slug,
            {"blocks": req.blocks, "density": req.density, "copy": req.copy_data},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:  # noqa: BLE001 - sabab foydalanuvchiga ko'rsatiladi
        logging.exception("Sayt spec saqlanmadi")
        raise HTTPException(status_code=500, detail=f"Saqlanmadi: {exc}") from exc
    return result


@app.post("/api/sites/{slug}/logo")
async def upload_site_logo(slug: str, file: UploadFile = File(...)):
    """86.4: saytga brend logotipini yuklaydi va saytni qayta yig'adi.

    Xavfsizlik: faqat png/jpg/webp, hajmi 2 MB gacha, mazmun magic-baytlar
    bilan tekshiriladi. SVG ataylab rad etiladi — ichidagi `<script>` saytga
    XSS bo'lib kiradi (multi-miya qarori).
    """
    import tempfile  # noqa: PLC0415 - faqat shu endpointda kerak

    extension = os.path.splitext(file.filename or "")[1].lower()
    if extension not in LOGO_SIGNATURES:
        raise HTTPException(status_code=400, detail="Faqat PNG, JPG yoki WebP logo")
    data = await file.read(MAX_LOGO_BYTES + 1)
    await file.close()
    if len(data) > MAX_LOGO_BYTES:
        raise HTTPException(status_code=400, detail=f"Logo juda katta (>{MAX_LOGO_BYTES} B)")
    if not _logo_payload_ok(extension, data):
        raise HTTPException(status_code=400, detail="Fayl mazmuni kengaytmaga mos emas")
    try:
        spec = site_store.read_spec(slug)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)[:200])
    if spec is None:
        raise HTTPException(status_code=404, detail="Sayt topilmadi")
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=extension)
    try:
        handle.write(data)
        handle.close()
        site_store.save_spec(slug, spec, logo_path=handle.name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)[:200])
    finally:
        try:
            os.unlink(handle.name)
        except OSError as exc:
            LOGGER.warning("Vaqtinchalik logo o'chirilmadi (%s): %s", handle.name, exc)
    return {
        "success": True,
        "slug": slug,
        "logo": f"/static/sites/{slug}/assets/brand/logo{extension}",
        "site": site_store.get_site(slug),
    }


@app.delete("/api/sites/{slug}")
async def delete_site_endpoint(slug: str):
    try:
        removed = site_store.delete_site(slug)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not removed:
        raise HTTPException(status_code=404, detail="Sayt topilmadi")
    return {"slug": slug, "deleted": True}


@app.get("/api/metrics")
async def get_metrics(days: int = 30):
    """Haqiqiy ko'rsatkichlar: DB'dan hisoblangan statuslar, vaqt va xarajat."""
    import metrics

    window = max(1, min(int(days), 365))
    return await asyncio.to_thread(metrics.snapshot, window)


@app.get("/api/models")
async def get_models(limit: int = 200):
    """Model kutubxonasi: workspaces ichidagi GLB fayllar (82-bo'lim)."""
    import models_store

    count = max(1, min(int(limit), 500))
    return {"models": await asyncio.to_thread(models_store.list_models, None, count)}


@app.get("/api/models/file")
async def get_model_file(path: str):
    """Bitta GLB faylni qaytaradi (xavfsiz yo'l tekshiruvi bilan)."""
    import models_store

    try:
        full = models_store.resolve_model_path(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not os.path.isfile(full):
        raise HTTPException(status_code=404, detail="model topilmadi")
    return FileResponse(full, media_type="model/gltf-binary", filename=os.path.basename(full))


@app.websocket("/ws/task/{task_id}")
async def websocket_task_stream(websocket: WebSocket, task_id: str):
    """Jonli sahna: bitta vazifaning qadam hodisalari + preview kadrlari.

    1) snapshot — vazifa holati, qadamlar, loglar (oxirgi 50)
    2) har bir task_id'li broadcast xabari (heart_transition, brain_event, log...)
    3) preview_frame — vazifa RUNNING bo'lsa har ~1.5s da kadr
    """
    if not await security.ws_accept_and_auth(websocket):
        return
    task = database.get_task(task_id)
    if not task:
        await websocket.send_json({"type": "error", "message": f"Vazifa topilmadi: {task_id}"})
        await websocket.close()
        return
    logs = database.get_logs(task_id)
    await websocket.send_json({
        "type": "snapshot",
        "task_id": task_id,
        "task": task,
        "logs": logs[-50:],
    })
    TASK_STREAMS.setdefault(task_id, []).append(websocket)
    try:
        while True:
            # MUHIM: avval holatni tekshiramiz, keyin qisqa kutamiz. Ilgari
            # `receive_text(timeout=1.5)` bloklanardi va ikkala yo'l ham
            # `continue` qilardi — pastdagi status tekshiruvi UMUMAN
            # bajarilmasdi (o'lik kod). Natijada mijoz `preview_frame` va
            # `task_completed` ni hech qachon olmasdi; test ham abadiy
            # osilib qolardi. Endi har iteratsiyada holat o'qiladi.
            status = (database.get_task(task_id) or {}).get("status", "")
            if status in ("PASS", "FAIL", "BLOCKED", "NEEDS_INSPECTION", "INTERRUPTED"):
                # Yakuniy holat — bir marta yuborib, kuzatuvni tugatamiz.
                # Agar `broadcast` bu vazifa uchun `task_completed` ni
                # allaqachon yuborgan bo'lsa (real vazifa tugaganda
                # `cli_runner` shunday qiladi), TAKRORLAMAYMIZ: mijoz ikkita
                # hodisa olib, ovoz/bildirishnomani ikki marta chiqarardi.
                task_row = database.get_task(task_id) or {}
                if task_id not in TASK_STREAM_COMPLETED:
                    await websocket.send_json({
                        "type": "task_completed",
                        "task_id": task_id,
                        "status": status,
                        "target_agent": task_row.get("target_agent"),
                        "evidence": task_row.get("evidence"),
                        "screenshot_url": task_row.get("screenshot_url"),
                        "step_durations": task_row.get("step_durations"),
                        "total_duration": task_row.get("total_duration"),
                    })
                break

            if status in ("RUNNING", "working", "CHECKING"):
                frame = await _task_preview_frame(task_id)
                if frame:
                    await websocket.send_json({"type": "preview_frame", "task_id": task_id, "frame": frame})

            # Mijozdan kelgan xabarni qisqa kutamiz; `ping`ga darhol javob.
            try:
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=1.5)
            except asyncio.TimeoutError:
                continue
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        LOGGER.debug("WS /ws/task/%s mijoz uzildi", task_id)
    except RuntimeError as exc:
        # TestClient/uvicorn yopilayotganda "Cannot call send once a close
        # message has been sent" — bu mijoz uzilishi, xato emas.
        LOGGER.debug("WS /ws/task/%s yopildi: %s", task_id, exc)
    finally:
        conns = TASK_STREAMS.get(task_id, [])
        if websocket in conns:
            conns.remove(websocket)
        if not conns:
            TASK_STREAMS.pop(task_id, None)
            # Oxirgi kuzatuvchi ketdi — `task_completed` belgisini ham
            # tozalaymiz, aks holda to'plam cheksiz o'sadi.
            TASK_STREAM_COMPLETED.discard(task_id)


@app.websocket("/ws/live")
async def websocket_live_endpoint(websocket: WebSocket):
    if not await security.ws_accept_and_auth(websocket):
        return
    manager.register(websocket)
    try:
        await websocket.send_json({
            "type": "init",
            "apps": apps_manager.get_apps_status(),
            "subagents": subagent_scanner.scan_subagents(),
            "tasks": database.get_tasks(10),
            "pending_approvals": database.get_pending_approvals()
        })
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as exc:
        LOGGER.warning("WS /ws/live xatosi: %s: %s", type(exc).__name__, exc)
        manager.disconnect(websocket)

@app.websocket("/ws/terminal")
async def websocket_terminal_endpoint(websocket: WebSocket):
    """
    Persistent Terminal Bridge for Window 1 (bound strictly to 127.0.0.1).
    Session survives WebSocket disconnects, replays scrollback on reconnect,
    and supports automatic reconnection + heartbeat ping/pong.
    """
    if not await security.ws_accept_and_auth(websocket):
        return
    import terminal_session
    session = terminal_session.TerminalSession.get_instance()
    await session.connect_client(websocket)

    try:
        while True:
            msg = await websocket.receive_text()
            await session.handle_input(msg)
    except WebSocketDisconnect:
        session.disconnect_client(websocket)
    except Exception as exc:
        LOGGER.warning("WS /ws/terminal xatosi: %s: %s", type(exc).__name__, exc)
        session.disconnect_client(websocket)


class OperatorRequest(BaseModel):
    actions: List[dict] = Field(default_factory=list)
    goal: str = ""
    session: str = "operator"
    url: str = "http://127.0.0.1:3000/"


@app.post("/api/operator")
async def run_ui_operator(req: OperatorRequest):
    """Ko'rinmas kursor: berilgan amallar ketma-ketligini bajaradi (85.5)."""
    import ui_operator

    def _run():
        return ui_operator.run_actions(req.session, req.actions, req.url or None)

    try:
        return await asyncio.to_thread(_run)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)[:300])


@app.get("/api/operator/steps")
async def get_operator_steps(session: str = "operator"):
    """Operator sessiyasining qadam jurnali (steps.jsonl)."""
    import ui_operator

    try:
        folder = ui_operator.session_dir(session)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)[:200])
    log = os.path.join(folder, "steps.jsonl")
    if not os.path.isfile(log):
        return {"session": session, "steps": []}
    rows = []
    with open(log, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(line)
    return {"session": session, "steps": rows[-200:]}


class OperatorGoalRequest(BaseModel):
    goal: str = ""
    session: str = "operator"
    url: str = "http://127.0.0.1:3000/"
    max_steps: int = 10
    engine: str = "opencode"


# 87.2: fon operator sessiyalari (session -> holat). Xotirada, jarayon bilan yashaydi.
OPERATOR_RUNS: Dict[str, Dict[str, Any]] = {}


@app.post("/api/operator/goal")
async def start_operator_goal(req: OperatorGoalRequest):
    """Maqsadni LLM planner bilan fonda bajaradi (87.2).

    Qadamlar `steps.jsonl` ga yoziladi (mavjud `GET /api/operator/steps`).
    To'xtatish — `stop` fayli orqali, keyingi planner chaqiruvidan oldin
    tekshiriladi (LLM chaqiruvi behuda ketmaydi).
    """
    import operator_agent  # noqa: PLC0415
    import operator_planner  # noqa: PLC0415
    import ui_operator  # noqa: PLC0415

    goal = (req.goal or "").strip()
    if not goal:
        raise HTTPException(status_code=400, detail="Maqsad bo'sh")
    if len(goal) > 500:
        raise HTTPException(status_code=400, detail="Maqsad juda uzun (500 belgi)")
    try:
        folder = ui_operator.session_dir(req.session)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)[:200])
    state = OPERATOR_RUNS.get(req.session)
    if state and not state.get("done"):
        raise HTTPException(status_code=409, detail="Bu sessiyada operator allaqachon ishlayapti")

    stop_file = os.path.join(folder, "stop")
    try:
        if os.path.exists(stop_file):
            os.unlink(stop_file)
    except OSError as exc:
        LOGGER.warning("Eski stop fayli o'chirilmadi (%s): %s", stop_file, exc)

    planner = operator_planner.make_planner(goal, engine_key=req.engine)
    record: Dict[str, Any] = {"done": False, "goal": goal, "started": time.time(), "steps_file": os.path.join(folder, "steps.jsonl")}
    OPERATOR_RUNS[req.session] = record
    # 88-A6: holatni bazaga ham yozamiz — restartda soxta "running" qolmasin.
    try:
        database.save_operator_run(req.session, goal, "running", steps_file=record["steps_file"])
    except Exception as exc:  # noqa: BLE001 - baza xatosi operatorni to'xtatmasin
        LOGGER.warning("Operator holati saqlanmadi: %s: %s", type(exc).__name__, exc)

    def _run() -> None:
        try:
            result = operator_agent.run(
                goal,
                planner,
                session=req.session,
                url=req.url,
                max_steps=req.max_steps,
                stop_file=stop_file,
            )
            record.update({"done": True, "result": result})
            try:
                database.save_operator_run(
                    req.session,
                    goal,
                    "done" if result.get("success") else "stopped",
                    steps=int(result.get("steps") or 0),
                    steps_file=record["steps_file"],
                    error=str(result.get("stopped") or "")[:200],
                )
            except Exception as exc:  # noqa: BLE001 - baza xatosi natijani yo'qotmasin
                LOGGER.warning("Operator natijasi saqlanmadi: %s: %s", type(exc).__name__, exc)
        except Exception as exc:  # noqa: BLE001 - fon vazifasi API'ni yiqitmasin
            LOGGER.warning("Operator sessiyasi xato bilan tugadi: %s: %s", type(exc).__name__, exc)
            record.update({"done": True, "error": f"{type(exc).__name__}: {exc}"[:500]})
            try:
                database.save_operator_run(
                    req.session, goal, "failed", error=record["error"], steps_file=record["steps_file"]
                )
            except Exception as db_exc:  # noqa: BLE001 - xato yozilmasa ham API ishlaydi
                LOGGER.warning("Operator xatosi saqlanmadi: %s: %s", type(db_exc).__name__, db_exc)

    asyncio.create_task(asyncio.to_thread(_run))
    return {
        "session": req.session,
        "started": True,
        "goal": goal,
        "max_steps": req.max_steps,
        "steps_file": record["steps_file"],
    }


@app.get("/api/operator/status")
async def get_operator_status(session: str = "operator"):
    """Fon operatorining holati: ishlayaptimi, natija yoki xato."""
    state = OPERATOR_RUNS.get(session)
    if not state:
        # 88-A6: xotirada yo'q — restartdan oldingi yozuvni bazadan ko'rsatamiz.
        try:
            row = database.get_operator_run(session)
        except Exception as exc:  # noqa: BLE001 - baza xatosi statusni yiqitmasin
            LOGGER.warning("Operator holati o'qilmadi: %s: %s", type(exc).__name__, exc)
            row = None
        if row:
            return {
                "session": session,
                "running": False,
                "interrupted": row.get("status") == "interrupted",
                "status": row.get("status"),
                "goal": row.get("goal", ""),
                "steps": row.get("steps", 0),
                "result": None,
                "error": row.get("error", ""),
                "updated_at": row.get("updated_at", ""),
            }
        return {"session": session, "running": False, "result": None}
    payload = {
        "session": session,
        "running": not state.get("done"),
        "goal": state.get("goal", ""),
        "seconds": round(time.time() - float(state.get("started") or time.time()), 1),
        "result": state.get("result"),
        "error": state.get("error", ""),
    }
    return payload


@app.post("/api/operator/{session}/stop")
async def stop_operator_goal(session: str):
    """Sessiyani to'xtatadi: stop fayli yaratiladi (agent keyingi qadamda ko'radi)."""
    import ui_operator  # noqa: PLC0415

    try:
        folder = ui_operator.session_dir(session)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)[:200])
    stop_file = os.path.join(folder, "stop")
    try:
        with open(stop_file, "w", encoding="utf-8") as handle:
            handle.write(str(time.time()))
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Stop fayli yozilmadi: {exc}")
    return {"session": session, "stopping": True, "stop_file": stop_file}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
