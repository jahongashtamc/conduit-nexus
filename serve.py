#!/usr/bin/env python3
"""Nexus Studio — ilovaning yagona ishga tushirish nuqtasi (supervisor).

Rejimlar:

    Conduit Studio.exe                 # servislar + desktop oyna
    Conduit Studio.exe --backend       # ichki: FastAPI backend (uvicorn)
    Conduit Studio.exe --no-window     # faqat servislar (oyna yo'q)
    Conduit Studio.exe --check         # o'z-o'zini sinash: HTTP 8000/3000, exit 0/1
    Conduit Studio.exe --print-config  # hal qilingan yo'llar (JSON)
    Conduit Studio.exe --stop          # shu ilovaning jarayonlarini to'xtatish
    Conduit Studio.exe --cli list      # conduit CLI (bin/conduit.bat shu yerga keladi)

Bitta fayl manba sifatida ham (`python serve.py`), PyInstaller to'plami ichida
ham ishlaydi — paket va dasturchi muhiti bir xil kod yo'lidan o'tadi.

Nima qiladi:
  1. Birinchi ishga tushirishda `config/` va API token yaratadi.
  2. Portlarni tekshiradi: bo'sh bo'lsa ko'taradi, band bo'lsa aniq sabab aytadi.
  3. Backend (`--backend` rejimida o'zini qayta chaqiradi) va frontendni
     (dist ichidagi `node.exe` + Next `server.js`) ko'taradi.
  4. Watchdog: servis javob bermay qolsa qayta ko'taradi.
  5. Oyna yopilganda yoki Ctrl+C da barcha bolalarni o'ldiradi.

Muhim: bu fayl `backend/serve.py` dan farqli — u faqat uvicorn supervisor.
Bu fayl butun ilova: backend + frontend + config + oyna.
"""

from __future__ import annotations

import argparse
import atexit
import hashlib
import importlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

IS_WINDOWS = os.name == "nt"
IS_FROZEN = bool(getattr(sys, "frozen", False))
NO_WINDOW = subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0

BACKEND_PORT = int(os.environ.get("CONDUIT_BACKEND_PORT", "8000") or 8000)
FRONTEND_PORT = int(os.environ.get("CONDUIT_FRONTEND_PORT", "3000") or 3000)
HOST = "127.0.0.1"
BACKEND_URL = f"http://{HOST}:{BACKEND_PORT}"
FRONTEND_URL = f"http://localhost:{FRONTEND_PORT}"

HEALTH_URL = f"{BACKEND_URL}/api/health"
BACKEND_MARKER = "Conduit API"

WATCHDOG_INTERVAL_SECONDS = 10.0
BACKEND_TIMEOUT = 90.0
FRONTEND_TIMEOUT = 120.0

VERSION = "1.0.0"

_spawned: list[subprocess.Popen] = []
_stop_event = threading.Event()
_unhealthy: dict[str, int] = {}


# --------------------------------------------------------------------------- #
# yo'llar — manba va frozen uchun bir xil qoidalar
# --------------------------------------------------------------------------- #
def resolve_app_root(frozen: bool, executable: str, source_file: str) -> str:
    """Ilova ildizini qaytaradi: yoziladigan papka (config/, workspaces/).

    Frozen (onedir): exe `dist/Conduit Studio/` ichida turadi va uning yonida
    `backend/`, `frontend/`, `config/` yotadi — shuning uchun exe papkasi.
    Manba: `serve.py` turgan papka.
    """
    if frozen:
        return os.path.dirname(os.path.abspath(executable))
    return os.path.dirname(os.path.abspath(source_file))


def resolve_resource_root(frozen: bool, meipass: str, app_dir: str) -> str:
    """Faqat o'qiydigan payload ildizi (PyInstaller `_internal`)."""
    if frozen and meipass:
        return meipass
    return app_dir


APP_ROOT = resolve_app_root(IS_FROZEN, sys.executable, __file__)
RESOURCE_ROOT = resolve_resource_root(IS_FROZEN, getattr(sys, "_MEIPASS", ""), APP_ROOT)

BACKEND_DIR = os.path.join(APP_ROOT, "backend")
FRONTEND_DIR = os.path.join(APP_ROOT, "frontend")
CONFIG_DIR = os.path.join(APP_ROOT, "config")
LOGS_DIR = os.path.join(APP_ROOT, "logs")
DATA_DIR = os.path.join(APP_ROOT, "data")


def token_file_path(app_dir: str | None = None, env: dict | None = None) -> str:
    """API token fayli. `CONDUIT_API_TOKEN_FILE` (backend bilan bir xil qoida)."""
    environ = os.environ if env is None else env
    override = (environ.get("CONDUIT_API_TOKEN_FILE") or "").strip()
    if override:
        return override
    return os.path.join(app_dir or APP_ROOT, "config", "api_token")


def ensure_token(path: str) -> bool:
    """Tokenni atomar yaratadi. `True` — yangi yaratildi, `False` — mavjud edi.

    Backend ham xuddi shu faylni o'zi yaratadi (`backend/security.py`), lekin
    birinchi ishga tushirishda tayyor turishi kerak: frontend proksisi token
    yo'qligida 500 qaytaradi.
    """
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        return False
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = f"{path}.{secrets.token_hex(4)}.tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        handle.write(secrets.token_hex(32) + "\n")
    try:
        os.chmod(tmp, 0o600)
    except OSError as exc:
        log(f"DIQQAT: token fayli huquqi cheklandi ({exc})")  # Windows'da chmod cheklangan
    os.replace(tmp, path)
    return True


_INSTANCE_HANDLE: object | None = None


def instance_lock_name(app_dir: str | None = None) -> str:
    """Instansiya nomi: har o'rnatish (papka) uchun alohida."""
    digest = hashlib.sha1(os.path.normcase(app_dir or APP_ROOT).encode("utf-8")).hexdigest()[:16]
    return f"Local\\NexusStudio-{digest}"


def acquire_instance_lock(app_dir: str | None = None) -> bool:
    """Bitta instansiya qoidasi. `False` — boshqa nusxa allaqachon ishlayapti.

    Windows: named mutex (`Local\\`), POSIX: `flock` advisory lock. Handle
    modul darajasida ushlab turiladi — jarayon tugaganda OS o'zi bo'shatadi.
    """
    global _INSTANCE_HANDLE
    if _INSTANCE_HANDLE is not None:
        return True
    if os.name == "nt":
        import ctypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = kernel32.CreateMutexW(None, False, instance_lock_name(app_dir))
        if not handle:
            return True  # mutex yaratilmadi — ishlashni bloklamaymiz
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            kernel32.CloseHandle(handle)
            return False
        _INSTANCE_HANDLE = handle
        atexit.register(release_instance_lock)
        return True

    import fcntl

    path = os.path.join(app_dir or APP_ROOT, "config", ".instance.lock")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    handle = open(path, "w", encoding="utf-8")  # noqa: SIM115 - handle atexit'gacha yashaydi
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return False
    _INSTANCE_HANDLE = handle
    atexit.register(release_instance_lock)
    return True


def release_instance_lock() -> None:
    """Instansiya qulfini bo'shatadi (testlar va aniq chiqish uchun)."""
    global _INSTANCE_HANDLE
    handle, _INSTANCE_HANDLE = _INSTANCE_HANDLE, None
    if handle is None:
        return
    if os.name == "nt":
        import ctypes

        ctypes.WinDLL("kernel32", use_last_error=True).CloseHandle(handle)
    else:
        try:
            handle.close()  # type: ignore[union-attr]
        except OSError as exc:
            log(f"DIQQAT: instansiya qulfi yopilmadi ({exc})")


def ensure_layout(app_dir: str | None = None) -> dict:
    """Birinchi ishga tushirish uchun papkalar va tokenni tayyorlaydi."""
    root = app_dir or APP_ROOT
    directories = {
        "config": os.path.join(root, "config"),
        "logs": os.path.join(root, "logs"),
        "workspaces": os.path.join(root, "workspaces"),
    }
    for path in directories.values():
        os.makedirs(path, exist_ok=True)
    token = token_file_path(root)
    created = ensure_token(token)
    paths: dict = {**directories}
    paths["token"] = token
    paths["token_created"] = created
    return paths


def rotate_logs(app_dir: str | None = None) -> None:
    """Har ishga tushirishda eski logni `.prev` ga suradi (cheksiz o'smasin)."""
    root = app_dir or APP_ROOT
    for name in ("backend.log", "frontend.log"):
        path = os.path.join(root, name)
        if os.path.isfile(path):
            try:
                os.replace(path, path + ".prev")
            except OSError as exc:
                log(f"DIQQAT: eski log ko'chirilmadi ({exc})")


# --------------------------------------------------------------------------- #
# portlar va HTTP
# --------------------------------------------------------------------------- #
def port_open(port: int, host: str = HOST, timeout: float = 0.4) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        return sock.connect_ex((host, port)) == 0


def http_get(url: str, timeout: float = 2.5, headers: dict | None = None) -> tuple[int, str] | None:
    request = urllib.request.Request(url, headers=headers or {"User-Agent": f"NexusStudio/{VERSION}"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(4096)
            return response.status, raw.decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, ""
    except (urllib.error.URLError, OSError, ValueError):
        return None


def backend_ready() -> bool:
    """Backend tirikmi: port ochiq VA /api/health o'z markerini qaytaradi."""
    if not port_open(BACKEND_PORT):
        return False
    result = http_get(HEALTH_URL, timeout=2.0)
    if result is None:
        return False
    status, body = result
    return status == 200 and BACKEND_MARKER in body


def frontend_ready() -> bool:
    """Frontend tirikmi: port ochiq va ildiz sahifa 2xx/3xx qaytaradi."""
    if not port_open(FRONTEND_PORT):
        return False
    result = http_get(FRONTEND_URL, timeout=3.0)
    return result is not None and 200 <= result[0] < 400


def classify_port(port: int, ready_check) -> str:
    """`free` | `ready` | `blocked` — uchinchi holat aniq xato beradi."""
    if not port_open(port):
        return "free"
    return "ready" if ready_check() else "blocked"


def wait_until(check, timeout: float, interval: float = 0.5) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if check():
            return True
        time.sleep(interval)
    return False


# --------------------------------------------------------------------------- #
# jarayonlar
# --------------------------------------------------------------------------- #
def log(message: str) -> None:
    print(f"[Nexus] {message}", flush=True)


def ensure_utf8_stdio() -> None:
    """Frozen konsol cp866/cp1251 bo'lsa ham chiqish UTF-8 bo'lsin.

    Aks holda `--check` JSON'i o'qib bo'lmaydigan baytlarga aylanadi (build
    skripti UnicodeDecodeError bilan yiqilardi).
    """
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError) as exc:
            log(f"DIQQAT: stdio UTF-8 ga o'tmadi ({exc})")


def python_executable() -> str:
    """Manba rejimida venv, frozen rejimida exe'ning o'zi."""
    if IS_FROZEN:
        return sys.executable
    venv = os.path.join(APP_ROOT, ".venv", "Scripts", "python.exe")
    if os.path.isfile(venv):
        return venv
    return sys.executable


def resolve_node(app_dir: str | None = None) -> str | None:
    """Dist ichidagi node.exe ustuvor, keyin PATH'dagi node."""
    root = app_dir or APP_ROOT
    bundled = os.path.join(root, "node", "node.exe" if IS_WINDOWS else "node")
    if os.path.isfile(bundled):
        return bundled
    return shutil.which("node")


def frontend_command(node: str | None, frontend_dir: str, dev: bool = False) -> list[str] | None:
    """Next server buyrug'i: standalone `server.js` → `next start` → `next dev`."""
    if dev:
        npx = shutil.which("npx") or "npx"
        return [npx, "next", "dev", "-p", str(FRONTEND_PORT)]
    server_js = os.path.join(frontend_dir, "server.js")
    if node and os.path.isfile(server_js):
        return [node, "server.js"]
    if node and os.path.isdir(os.path.join(frontend_dir, ".next")):
        return [node, os.path.join("node_modules", "next", "dist", "bin", "next"), "start", "-p", str(FRONTEND_PORT)]
    npx = shutil.which("npx")
    if npx and os.path.isdir(os.path.join(frontend_dir, ".next")):
        return [npx, "next", "start", "-p", str(FRONTEND_PORT)]
    return None


def service_env(extra: dict | None = None) -> dict:
    """Servislar uchun toza muhit: begona PYTHON* yo'q, token yo'li aniq."""
    env = os.environ.copy()
    for name in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
        env.pop(name, None)
    env["CONDUIT_API_TOKEN_FILE"] = token_file_path()
    env["CONDUIT_API"] = BACKEND_URL
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    if extra:
        env.update(extra)
    return env


def _spawn(command: list[str], cwd: str, log_name: str, env: dict) -> subprocess.Popen:
    os.makedirs(LOGS_DIR, exist_ok=True)
    handle = open(os.path.join(LOGS_DIR, log_name), "ab")
    process = subprocess.Popen(
        command,
        cwd=cwd,
        stdout=handle,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        creationflags=NO_WINDOW,
        env=env,
    )
    _spawned.append(process)
    return process


def _read_token() -> str:
    """Joriy ilova ildizidagi API token (frontend proksisi o'qiydigan fayl)."""
    try:
        with open(token_file_path(), encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def backend_accepts_our_token() -> bool:
    """Portdagi backend bizning token bilan javob beradimi (`GET /api/subagents` 200).

    92.14: portda Nexus backend bor, lekin u boshqa ildizdan ishga tushgan bo'lishi
    mumkin (masalan, dev nusxa o'z `config/api_token` i bilan). Uni "ready" deb
    qabul qilib qo'ysak, bizning frontend proksisi 401 oladi va UI "o'lik" ko'rinadi.
    """
    token = _read_token()
    if not token:
        return False
    result = http_get(
        f"{BACKEND_URL}/api/subagents",
        timeout=2.5,
        headers={"x-conduit-token": token, "User-Agent": f"NexusStudio/{VERSION}"},
    )
    return bool(result and result[0] == 200)


def start_backend() -> bool:
    state = classify_port(BACKEND_PORT, backend_ready)
    if state == "ready":
        if backend_accepts_our_token():
            log(f"Backend allaqachon ishlayapti (:{BACKEND_PORT}).")
            return True
        log(
            f"XATO: port {BACKEND_PORT} da Nexus backend ishlayapti, lekin tokeni boshqa "
            f"({token_file_path()}). Ikkala nusxadan birini to'xtating yoki "
            f"CONDUIT_BACKEND_PORT bilan boshqa port bering."
        )
        return False
    if state == "blocked":
        log(
            f"XATO: port {BACKEND_PORT} band, lekin u Nexus backend emas "
            f"(boshqa dastur). Bo'shating yoki CONDUIT_BACKEND_PORT bering."
        )
        return False

    log(f"Backend ko'tarilmoqda (:{BACKEND_PORT})...")
    command = [python_executable(), os.path.abspath(__file__), "--backend"]
    if IS_FROZEN:
        command = [sys.executable, "--backend"]
    _spawn(command, APP_ROOT, "backend.log", service_env())
    if wait_until(backend_ready, BACKEND_TIMEOUT):
        log("Backend tayyor.")
        return True
    log(f"Backend {int(BACKEND_TIMEOUT)}s ichida javob bermadi — logs/backend.log ni tekshiring.")
    return False


def start_frontend(dev: bool = False) -> bool:
    state = classify_port(FRONTEND_PORT, frontend_ready)
    if state == "ready":
        if proxy_ready():
            log(f"Frontend allaqachon ishlayapti (:{FRONTEND_PORT}).")
            return True
        # 92.14: portdagi frontend boshqa ildiz/token bilan ishlayotgan bo'lishi mumkin —
        # uni qabul qilsak, proksi 401 beradi va UI "o'lik" ko'rinadi.
        log(
            f"XATO: port {FRONTEND_PORT} da frontend ishlayapti, lekin uning API proksisi "
            f"bizning backend/token bilan ishlamaydi. Ikkala nusxadan birini to'xtating "
            f"yoki CONDUIT_FRONTEND_PORT bilan boshqa port bering."
        )
        return False
    if state == "blocked":
        log(
            f"XATO: port {FRONTEND_PORT} band, lekin u Nexus frontend emas "
            f"(boshqa dastur). Bo'shating yoki CONDUIT_FRONTEND_PORT bering."
        )
        return False

    node = resolve_node()
    command = frontend_command(node, FRONTEND_DIR, dev=dev)
    if not command:
        log(
            "XATO: frontend topilmadi — `frontend/server.js` (standalone build) "
            "ham, `.next` ham, node ham yo'q."
        )
        return False

    log(f"Frontend ko'tarilmoqda (:{FRONTEND_PORT}, {'dev' if dev else 'production'})...")
    env = service_env(
        {
            "PORT": str(FRONTEND_PORT),
            "HOSTNAME": HOST,
            "NODE_ENV": "development" if dev else "production",
            "NEXT_TELEMETRY_DISABLED": "1",
        }
    )
    _spawn(command, FRONTEND_DIR, "frontend.log", env)
    if wait_until(frontend_ready, FRONTEND_TIMEOUT):
        log("Frontend tayyor.")
        return True
    log(f"Frontend {int(FRONTEND_TIMEOUT)}s ichida javob bermadi — logs/frontend.log ni tekshiring.")
    return False


def proxy_ready() -> bool:
    """Frontend proksisi backendga yetib borishini tekshiradi (token qo'shiladi)."""
    result = http_get(f"{FRONTEND_URL}/api/health", timeout=5.0)
    return bool(result and result[0] == 200 and BACKEND_MARKER in result[1])


# --------------------------------------------------------------------------- #
# watchdog
# --------------------------------------------------------------------------- #
def _watchdog_loop(dev: bool) -> None:
    targets = (
        ("backend", backend_ready, start_backend),
        ("frontend", frontend_ready, lambda: start_frontend(dev=dev)),
    )
    while not _stop_event.wait(WATCHDOG_INTERVAL_SECONDS):
        for name, check, starter in targets:
            if _stop_event.is_set():
                return
            if check():
                _unhealthy[name] = 0
                continue
            _unhealthy[name] = _unhealthy.get(name, 0) + 1
            if _unhealthy[name] < 2:
                continue
            _unhealthy[name] = 0
            log(f"[Watchdog] {name} javob bermayapti — qayta ko'tarilmoqda...")
            try:
                if starter():
                    log(f"[Watchdog] {name} tiklandi.")
            except Exception as exc:  # noqa: BLE001 - watchdog o'lmasligi shart
                log(f"[Watchdog] {name} restart xatosi: {exc}")


def start_watchdog(dev: bool) -> None:
    _stop_event.clear()
    threading.Thread(target=_watchdog_loop, args=(dev,), name="nexus-watchdog", daemon=True).start()


def stop_services() -> None:
    """Barcha bolalarni o'ldiradi (idempotent)."""
    if not _spawned:
        return
    log("Servislar to'xtatilmoqda...")
    for process in _spawned:
        try:
            if process.poll() is None:
                process.terminate()
        except OSError as exc:
            log(f"DIQQAT: terminate xatosi ({exc})")
    deadline = time.time() + 8
    for process in _spawned:
        try:
            remaining = max(0.1, deadline - time.time())
            process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            try:
                process.kill()
            except OSError as exc:
                log(f"DIQQAT: kill xatosi ({exc})")
        except OSError as exc:
            log(f"DIQQAT: jarayon kutishda xato ({exc})")
    _spawned.clear()


def kill_own_processes() -> int:
    """`--stop`: faqat shu ilovaning backend/frontend jarayonlarini o'ldiradi.

    Aniqlik manbai — port egasi: faqat `--backend` yoki `server.js` bilan
    ishga tushgan jarayon o'ldiriladi. Begona dastur portni egallagan bo'lsa,
    unga TEGILMAYDI (faqat logga yoziladi) — `--stop` hech qachon foydalanuvchi
    shell'ini yoki boshqa ilovani o'ldirmasligi kerak.
    """
    try:
        import psutil
    except ImportError:
        log("psutil yo'q — --stop ishlamaydi (pip install psutil).")
        return 1
    killed = 0
    for conn in psutil.net_connections(kind="tcp"):
        if conn.status != psutil.CONN_LISTEN or not conn.pid:
            continue
        port = conn.laddr.port
        if port not in (BACKEND_PORT, FRONTEND_PORT):
            continue
        try:
            process = psutil.Process(conn.pid)
            cmdline = " ".join(process.cmdline())
        except (psutil.Error, OSError):
            continue
        normalized = cmdline.lower()
        if "--backend" not in normalized and "server.js" not in normalized:
            log(f"port {port} egasi begona dastur — tegilmaydi: {cmdline[:80]}")
            continue
        try:
            process.kill()
            killed += 1
            log(f"to'xtatildi: PID {conn.pid} (port {port})")
        except (psutil.Error, OSError) as exc:
            log(f"PID {conn.pid} o'ldirilmadi: {exc}")
    log(f"{killed} ta jarayon to'xtatildi.")
    if os.name != "nt":
        return 0
    # Supervisor (`Conduit Studio.exe` o'zi) hech qanday portni egallamaydi,
    # lekin `_internal` fayllarini ushlab turadi — build paytida WinError 32.
    # Faqat SHU papkadagi exe o'ldiriladi, boshqa nusxa tegilmaydi.
    launcher = os.path.normcase(os.path.join(APP_ROOT, "Conduit Studio.exe"))
    for process in psutil.process_iter(["pid", "exe"]):
        try:
            if process.info["pid"] == os.getpid():
                continue
            if os.path.normcase(process.info.get("exe") or "") != launcher:
                continue
            process.kill()
            killed += 1
            log(f"to'xtatildi: PID {process.info['pid']} (supervisor)")
        except (psutil.Error, OSError):
            continue
    log(f"jami {killed} ta jarayon to'xtatildi.")
    return 0


# --------------------------------------------------------------------------- #
# backend rejimi — frozen exe ham, manba ham shu yerdan uvicorn ko'taradi
# --------------------------------------------------------------------------- #
def _install_accept_guard() -> None:
    """Windows proactor accept halqasi WinError 64 da o'lmasin (backend/serve.py)."""
    if sys.platform != "win32":
        return
    from asyncio import proactor_events

    loop_class = proactor_events.BaseProactorEventLoop
    original = getattr(loop_class, "_start_serving")

    def guarded(self, protocol_factory, sock, sslcontext=None, server=None, backlog=100,
                ssl_handshake_timeout=None, ssl_shutdown_timeout=None):
        def loop(f=None):
            try:
                if f is not None:
                    conn, _addr = f.result()
                    protocol = protocol_factory()
                    self._make_socket_transport(conn, protocol, extra={"peername": _addr}, server=server)
                if self.is_closed():
                    return
                f = self._proactor.accept(sock)
            except OSError as exc:
                if getattr(exc, "winerror", None) == 64 and sock.fileno() != -1 and not self.is_closed():
                    try:
                        retry = self._proactor.accept(sock)
                    except OSError:
                        original(self, protocol_factory, sock, sslcontext, server, backlog,
                                 ssl_handshake_timeout, ssl_shutdown_timeout)
                        return
                    self._accept_futures[sock.fileno()] = retry
                    retry.add_done_callback(loop)
                    return
                if sock.fileno() != -1:
                    self.call_exception_handler({
                        "message": "Accept failed on a socket",
                        "exception": exc,
                        "socket": sock,
                    })
                    sock.close()
            except Exception:  # noqa: BLE001 - accept halqasi o'lmasin
                self.call_exception_handler({
                    "message": "Accept kutilmagan xato",
                    "exception": sys.exc_info()[1],
                    "socket": sock,
                })
            else:
                self._accept_futures[sock.fileno()] = f
                f.add_done_callback(loop)

        self.call_soon(loop)

    setattr(loop_class, "_start_serving", guarded)


def run_backend() -> int:
    """`--backend`: uvicorn + FastAPI ilovasi (bolalar jarayonida)."""
    if not os.path.isdir(BACKEND_DIR):
        log(f"XATO: backend papkasi yo'q: {BACKEND_DIR}")
        return 1
    os.chdir(BACKEND_DIR)
    sys.path.insert(0, BACKEND_DIR)
    _install_accept_guard()
    import uvicorn  # noqa: PLC0415 - frozen payload tayyor bo'lgach import

    studio_main = importlib.import_module("main")  # backend/main.py (sys.path'da)

    log(f"Backend {HOST}:{BACKEND_PORT} (uvicorn) ishga tushdi.")
    uvicorn.run(studio_main.app, host=HOST, port=BACKEND_PORT, log_level="info")
    return 0


# --------------------------------------------------------------------------- #
# oyna
# --------------------------------------------------------------------------- #
def find_browser() -> str | None:
    local = os.environ.get("LOCALAPPDATA", "")
    program_files = os.environ.get("ProgramFiles", "")
    program_files_x86 = os.environ.get("ProgramFiles(x86)", "")
    candidates = [
        os.path.join(program_files_x86, r"Microsoft\Edge\Application\msedge.exe"),
        os.path.join(program_files, r"Microsoft\Edge\Application\msedge.exe"),
        os.path.join(local, r"Microsoft\Edge\Application\msedge.exe"),
        os.path.join(program_files, r"Google\Chrome\Application\chrome.exe"),
        os.path.join(program_files_x86, r"Google\Chrome\Application\chrome.exe"),
        os.path.join(local, r"Google\Chrome\Application\chrome.exe"),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def open_browser_window(url: str) -> bool:
    browser = find_browser()
    if browser is None:
        return False
    subprocess.Popen(
        [
            browser,
            f"--app={url}",
            "--window-size=1600,1000",
            "--disable-extensions",
            "--disable-default-apps",
            "--no-first-run",
            "--no-default-browser-check",
        ],
        creationflags=NO_WINDOW,
    )
    return True


def open_window(url: str) -> bool:
    """pywebview (WebView2) → Edge/Chrome --app → tizim brauzeri."""
    try:
        import webview  # noqa: PLC0415 - ixtiyoriy
    except ImportError:
        webview = None

    if webview is not None:
        try:
            window = webview.create_window(
                "Nexus Studio",
                url,
                width=1600,
                height=1000,
                min_size=(1100, 700),
                background_color="#020617",
            )
            if window is None:
                raise RuntimeError("pywebview oyna yaratmadi")
            window.events.closed += lambda: (_stop_event.set(), stop_services())
            webview.start(gui="edgechromium")
            return True
        except Exception as exc:  # noqa: BLE001 - WebView2 yo'q bo'lsa brauzerga tushamiz
            log(f"pywebview ishlamadi ({exc}) — brauzer oynasiga o'tildi.")

    if open_browser_window(url):
        log(f"Oyna ochildi: {os.path.basename(find_browser() or 'brauzer')}")
        return True

    import webbrowser

    webbrowser.open(url)
    return True


# --------------------------------------------------------------------------- #
# rejimlar
# --------------------------------------------------------------------------- #
def print_config() -> int:
    payload = {
        "app_root": APP_ROOT,
        "resource_root": RESOURCE_ROOT,
        "backend_dir": BACKEND_DIR,
        "frontend_dir": FRONTEND_DIR,
        "config_dir": CONFIG_DIR,
        "logs_dir": LOGS_DIR,
        "token_file": token_file_path(),
        "backend_port": BACKEND_PORT,
        "frontend_port": FRONTEND_PORT,
        "frozen": IS_FROZEN,
        "version": VERSION,
        "node": resolve_node(),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def run_check(dev: bool = False) -> int:
    """To'liq o'z-o'zini sinash: layout, portlar, ikkala servis, proksi."""
    started = time.time()
    result: dict = {"ok": False, "version": VERSION, "frozen": IS_FROZEN}

    layout = ensure_layout()
    result["token_created"] = layout["token_created"]
    result["app_root"] = APP_ROOT

    if not os.path.isdir(BACKEND_DIR):
        result["error"] = f"backend papkasi yo'q: {BACKEND_DIR}"
        print(json.dumps(result, ensure_ascii=False))
        return 1

    for name, port, check in (
        ("backend", BACKEND_PORT, backend_ready),
        ("frontend", FRONTEND_PORT, frontend_ready),
    ):
        state = classify_port(port, check)
        result[f"{name}_port_state"] = state
        if state == "blocked":
            result["error"] = f"port {port} band, lekin u Nexus {name} emas"
            print(json.dumps(result, ensure_ascii=False))
            return 1

    backend_started = start_backend()
    result["backend"] = backend_started
    frontend_started = start_frontend(dev=dev) if backend_started else False
    result["frontend"] = frontend_started
    proxy_ok = bool(frontend_started and proxy_ready())
    result["proxy"] = proxy_ok
    result["seconds"] = round(time.time() - started, 1)

    ok = bool(backend_started and frontend_started and proxy_ok)
    result["ok"] = ok
    print(json.dumps(result, ensure_ascii=False))
    stop_services()
    return 0 if ok else 1


def run_app(dev: bool = False, no_window: bool = False) -> int:
    # A4: bitta instansiya. Ikkinchi nusxa ishga tushsa portlar band bo'lib,
    # ikki backend bir xil bazaga yozadi — buni oldini olamiz.
    if not acquire_instance_lock():
        log("Ilova allaqachon ishlayapti — ikkinchi nusxa ishga tushirilmadi.")
        log(f"Mavjud oyna/servis: {FRONTEND_URL}")
        return 2

    layout = ensure_layout()
    if layout["token_created"]:
        log(f"Yangi API token yaratildi: {layout['token']}")
    rotate_logs()

    print("=" * 62)
    print(f"   NEXUS STUDIO {VERSION}")
    print("=" * 62)

    if not os.path.isdir(BACKEND_DIR) or not os.path.isdir(FRONTEND_DIR):
        log(f"XATO: ilova papkalari to'liq emas: {APP_ROOT}")
        return 1

    if not start_backend():
        log("Backend ishga tushmadi — logs/backend.log ni tekshiring.")
        return 1
    if not start_frontend(dev=dev):
        stop_services()
        log("Frontend ishga tushmadi — logs/frontend.log ni tekshiring.")
        return 1

    start_watchdog(dev)
    log(f"Watchdog yoqildi (har {int(WATCHDOG_INTERVAL_SECONDS)}s).")

    if no_window:
        log(f"Servislar tayyor: {FRONTEND_URL}")
        try:
            _stop_event.wait()
        except KeyboardInterrupt:
            log("To'xtatish so'raldi (Ctrl+C).")
        stop_services()
        return 0

    if not proxy_ready():
        log("DIQQAT: frontend proksisi backendga yetmadi (token/port) — UI xato berishi mumkin.")

    open_window(FRONTEND_URL)
    log(f"Tayyor: {FRONTEND_URL}")
    try:
        _stop_event.wait()
    except KeyboardInterrupt:
        log("To'xtatish so'raldi (Ctrl+C).")
    stop_services()
    return 0


def run_cli(cli_args: list[str]) -> int:
    """`--cli`: packaged ilovadagi `conduit` CLI (dist/bin/conduit.bat shu yerga keladi).

    `conduit.py` faqat stdlib + HTTP API bilan ishlaydi; frozen to'plamda u PYZ
    ichida (`Conduit Studio.spec` hiddenimports). Ildiz `CONDUIT_ROOT` orqali
    beriladi — aks holda conduit.py `__file__` (PYZ yo'li) dan noto'g'ri
    `config/api_token` qidirardi. `--cli` rejimida servislar ko'tarilmaydi,
    shuning uchun atexit'dagi `stop_services` bo'sh ro'yxat bilan no-op bo'ladi.
    """
    os.environ.setdefault("CONDUIT_ROOT", APP_ROOT)
    import conduit  # noqa: PLC0415 - faqat --cli rejimida kerak

    saved = sys.argv
    sys.argv = ["conduit", *cli_args]
    try:
        conduit.main()
    finally:
        sys.argv = saved
    return 0


def main(argv: list[str] | None = None) -> int:
    ensure_utf8_stdio()
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if raw_argv[:1] == ["--cli"]:
        return run_cli(raw_argv[1:])
    parser = argparse.ArgumentParser(description="Nexus Studio supervisor")
    parser.add_argument("--backend", action="store_true", help="ichki: faqat backend (uvicorn)")
    parser.add_argument("--no-window", action="store_true", help="oynasiz, faqat servislar")
    parser.add_argument("--check", action="store_true", help="o'z-o'zini sinash va chiqish")
    parser.add_argument("--print-config", action="store_true", help="yo'llarni JSON qilib chiqarish")
    parser.add_argument("--stop", action="store_true", help="shu ilovaning jarayonlarini to'xtatish")
    parser.add_argument("--dev", action="store_true", help="Next.js dev server")
    parser.add_argument("--version", action="store_true", help="versiyani chiqarish")
    args = parser.parse_args(argv)

    if args.version:
        print(VERSION)
        return 0
    if args.print_config:
        return print_config()
    if args.stop:
        return kill_own_processes()
    if args.backend:
        return run_backend()
    if args.check:
        return run_check(dev=args.dev)
    return run_app(dev=args.dev, no_window=args.no_window)


if __name__ == "__main__":
    atexit.register(stop_services)
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
