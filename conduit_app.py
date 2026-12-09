#!/usr/bin/env python3
"""Conduit AI Studio — Windows desktop application launcher.

Starts the FastAPI backend and the Next.js frontend if they are not already
running, waits until both answer, then opens Conduit in a borderless desktop
window (browser --app mode, so there is no address bar or tab strip) and shows
a splash screen while the services boot.

Usage:
    python conduit_app.py             # normal start
    python conduit_app.py --dev       # run Next.js dev server
    python conduit_app.py --no-window # start services only, do not open a window
"""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

def _sanitize_python_env() -> None:
    """Tashqi PYTHONPATH/PYTHONHOME'ni olib tashlaymiz.

    Conduit'ni ishga tushiruvchi muhit (WorkBuddy hosti) o'z PYTHONPATH'ini
    meros qilib beradi — odatda tizim Python 3.12 site-packages. U venv
    papkasidan OLDIN turadi, shuning uchun 3.13 venv 3.12 uchun qurilgan
    pydantic_core'ni yuklashga urinadi va backend butunlay yiqiladi:
    "No module named 'pydantic_core._pydantic_core'".
    """
    for name in (
        "PYTHONHOME",
        "PYTHONSTARTUP",
        "PYTHONUSERBASE",
        "PYTHONEXECUTABLE",
    ):
        os.environ.pop(name, None)

    # PYTHONPATH interpreter ishga tushganda sys.path'ga allaqachon ko'chirilgan:
    # env'dan o'chirishning o'zi yetmaydi, shuning uchun sys.path'dan ham olib
    # tashlaymiz — aks holda doctor (shu jarayonda import qiladi) numpy kabi
    # paketlarni 3.12 nusxasidan olib, "o'rnatilmagan" deb xato beradi.
    raw = os.environ.pop("PYTHONPATH", "")
    leaked = {
        os.path.normcase(os.path.abspath(part))
        for part in raw.split(os.pathsep)
        if part.strip()
    }
    if leaked:
        sys.path[:] = [
            entry
            for entry in sys.path
            if not (entry and os.path.normcase(os.path.abspath(entry)) in leaked)
        ]


_sanitize_python_env()

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")

BACKEND_PORT = 8000
FRONTEND_PORT = 3000
BACKEND_HEALTH = f"http://127.0.0.1:{BACKEND_PORT}/api/health"
FRONTEND_URL = f"http://localhost:{FRONTEND_PORT}"

WINDOW_SIZE = "1600,1000"
IS_WINDOWS = os.name == "nt"
NO_WINDOW = subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0

WATCHDOG_INTERVAL_SECONDS = 10.0
_watchdog_stop = threading.Event()
_unhealthy: dict[int, int] = {}


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def log(message: str) -> None:
    print(f"[Conduit] {message}", flush=True)


def port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.4)
        return sock.connect_ex((host, port)) == 0


def url_ok(url: str, timeout: float = 3.0) -> bool:
    request = urllib.request.Request(
        url, headers={"User-Agent": "ConduitDesktop"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status < 400
    except (urllib.error.URLError, OSError, ValueError):
        return False


def wait_for(url: str, label: str, timeout: float) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if url_ok(url):
            return True
        time.sleep(0.5)
    log(f"{label} {int(timeout)}s ichida javob bermadi.")
    return False


# .venv yo'li loyiha papkasiga nisbatan hisoblanadi: avval bu yerda begona
# mashinaning mutlaq yo'li yozilgan edi (58-bo'lim, boshqa PC'ga ko'chirish).
VENV_PYTHON = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), ".venv", "Scripts", "python.exe"
)


def python_executable() -> str:
    """Always use the project venv — never the broken system Python."""
    if os.path.isfile(VENV_PYTHON):
        return VENV_PYTHON
    candidate = os.path.join(ROOT_DIR, ".venv", "Scripts", "python.exe")
    if os.path.isfile(candidate):
        return candidate
    return sys.executable


def find_npx() -> str:
    """Find npx by absolute path — Explorer-launched app has a minimal PATH."""
    candidates = [
        os.path.join(
            os.environ.get("USERPROFILE", ""),
            r".workbuddy-ai\binaries\node\versions\22.22.2-6\npx.cmd",
        ),
        os.path.join(
            os.environ.get("LOCALAPPDATA", ""),
            r"Author Software\nvm\installs\v22.23.3\npx.cmd",
        ),
        r"C:\Program Files\nodejs\npx.cmd",
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    import shutil

    return shutil.which("npx") or "npx"


def frontend_env() -> dict:
    """PATH bilan: npx.cmd ichida `node` ham topilishi shart."""
    env = os.environ.copy()
    extra = [
        os.path.join(os.environ.get("USERPROFILE", ""),
                     r".workbuddy-ai\binaries\node\versions\22.22.2-6"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""),
                     r"Author Software\nvm\installs\v22.23.3"),
        r"C:\Program Files\nodejs",
    ]
    env["PATH"] = os.pathsep.join([p for p in extra if os.path.isdir(p)] +
                                  [env.get("PATH", "")])
    return env


_instance_mutex = None


def acquire_single_instance() -> bool:
    """Ikki marta bosilsa ikkinchi launcher ochilmasin (duplikat jarayon bo'lmasin)."""
    global _instance_mutex
    if not IS_WINDOWS:
        return True
    try:
        import win32api
        import win32event
        import winerror
    except ImportError:
        return True
    _instance_mutex = win32event.CreateMutex(
        None, False, "ConduitStudioSingleInstance"
    )
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        return False
    return True


def rotate_logs() -> None:
    """Har ishga tushirishda eski loglarni .prev ga surib, toza log boshlaymiz."""
    for name in ("backend.log", "frontend.log"):
        path = os.path.join(ROOT_DIR, name)
        if os.path.isfile(path):
            try:
                os.replace(path, path + ".prev")
            except OSError:
                pass


# --------------------------------------------------------------------------- #
# services
# --------------------------------------------------------------------------- #
def backend_env() -> dict:
    """Backend uchun toza env: venv paketlarini soya qiluvchi PYTHON* yo'q."""
    env = os.environ.copy()
    for name in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
        env.pop(name, None)
    return env


def start_backend() -> bool:
    if port_in_use(BACKEND_PORT):
        log(f"Backend allaqachon ishlayapti (port {BACKEND_PORT}).")
        return True

    log(f"Backend ishga tushirilmoqda (port {BACKEND_PORT})...")
    log_path = os.path.join(ROOT_DIR, "backend.log")
    handle = open(log_path, "ab")
    subprocess.Popen(
        [
            python_executable(),
            "-m",
            "uvicorn",
            "main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(BACKEND_PORT),
        ],
        cwd=BACKEND_DIR,
        stdout=handle,
        stderr=subprocess.STDOUT,
        creationflags=NO_WINDOW,
        env=backend_env(),
    )
    return wait_for(BACKEND_HEALTH, "Backend", timeout=60)


def start_frontend(dev: bool) -> bool:
    if port_in_use(FRONTEND_PORT):
        log(f"Frontend allaqachon ishlayapti (port {FRONTEND_PORT}).")
        return True

    log(f"Frontend ishga tushirilmoqda (port {FRONTEND_PORT})...")
    log_path = os.path.join(ROOT_DIR, "frontend.log")
    handle = open(log_path, "ab")

    npx = find_npx()
    env = frontend_env()
    if dev:
        cmd = [npx, "next", "dev", "-p", str(FRONTEND_PORT)]
    else:
        # A production build starts in ~1s instead of ~20s. Build it on demand.
        if not os.path.isdir(os.path.join(FRONTEND_DIR, ".next")):
            log("Production build topilmadi, `next build` bajarilmoqda...")
            subprocess.run(
                [npx, "next", "build"],
                cwd=FRONTEND_DIR,
                stdout=handle,
                stderr=subprocess.STDOUT,
                shell=IS_WINDOWS,
                env=env,
            )
        cmd = [npx, "next", "start", "-p", str(FRONTEND_PORT)]

    subprocess.Popen(
        cmd, cwd=FRONTEND_DIR, stdout=handle, stderr=subprocess.STDOUT,
        shell=IS_WINDOWS, env=env,
    )
    return wait_for(FRONTEND_URL, "Frontend", timeout=120)


# --------------------------------------------------------------------------- #
# watchdog — servis o'lib qolsa avtomatik qayta ishga tushiradi
# --------------------------------------------------------------------------- #
def _kill_port_owner(port: int) -> None:
    """Portni egallab turgan python/node jarayonini o'ldiradi."""
    try:
        import psutil

        for conn in psutil.net_connections(kind="tcp"):
            if conn.laddr.port == port and conn.status == psutil.CONN_LISTEN and conn.pid:
                try:
                    p = psutil.Process(conn.pid)
                    if "python" in p.name().lower() or "node" in p.name().lower():
                        p.kill()
                except psutil.Error:
                    pass
    except ImportError:
        pass


def _watchdog_loop(dev: bool) -> None:
    """Har 10s da backend/frontend sog'lig'ini tekshiradi.

    Ketma-ket 2 marta javob bermasa (vaqtinchalik to'xtab qolishni chetlab
    o'tish uchun), port egasini o'ldirib xizmatni qayta ishga tushiradi.
    """
    targets = (
        (BACKEND_PORT, BACKEND_HEALTH, lambda: start_backend(), "Backend"),
        (FRONTEND_PORT, FRONTEND_URL, lambda: start_frontend(dev=dev), "Frontend"),
    )
    while not _watchdog_stop.wait(WATCHDOG_INTERVAL_SECONDS):
        for port, health_url, starter, name in targets:
            if _watchdog_stop.is_set():
                return
            if url_ok(health_url, timeout=2.0):
                _unhealthy[port] = 0
                continue
            misses = _unhealthy.get(port, 0) + 1
            _unhealthy[port] = misses
            if misses < 2:
                continue
            _unhealthy[port] = 0
            log(f"[Watchdog] {name} javob bermayapti — qayta ishga tushirilmoqda...")
            try:
                _kill_port_owner(port)
                if starter():
                    log(f"[Watchdog] {name} tiklandi.")
                else:
                    log(f"[Watchdog] {name} qayta ishga tushmadi — keyingi siklda yana uriniladi.")
            except Exception as exc:
                log(f"[Watchdog] {name} restart xatosi: {exc}")


def start_watchdog(dev: bool) -> None:
    _watchdog_stop.clear()
    threading.Thread(target=_watchdog_loop, args=(dev,), name="conduit-watchdog", daemon=True).start()
    log(f"Watchdog yoqildi (har {int(WATCHDOG_INTERVAL_SECONDS)}s da tekshiradi).")


# --------------------------------------------------------------------------- #
# window
# --------------------------------------------------------------------------- #
def find_browser() -> str | None:
    """Returns an Edge/Chrome executable that supports --app mode."""
    local = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        os.path.join(
            os.environ.get("ProgramFiles(x86)", ""),
            r"Microsoft\Edge\Application\msedge.exe",
        ),
        os.path.join(
            os.environ.get("ProgramFiles", ""), r"Microsoft\Edge\Application\msedge.exe"
        ),
        os.path.join(local, r"Microsoft\Edge\Application\msedge.exe"),
        os.path.join(
            os.environ.get("ProgramFiles", ""),
            r"Google\Chrome\Application\chrome.exe",
        ),
        os.path.join(
            os.environ.get("ProgramFiles(x86)", ""),
            r"Google\Chrome\Application\chrome.exe",
        ),
        os.path.join(local, r"Google\Chrome\Application\chrome.exe"),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


def open_window() -> None:
    browser = find_browser()
    if browser is None:
        log("Edge/Chrome topilmadi, standart brauzerda ochilmoqda.")
        import webbrowser

        webbrowser.open(FRONTEND_URL)
        return

    log(f"Desktop oynasi ochilmoqda: {os.path.basename(browser)}")
    subprocess.Popen(
        [
            browser,
            f"--app={FRONTEND_URL}",
            f"--window-size={WINDOW_SIZE}",
            "--disable-extensions",
            "--disable-default-apps",
            "--no-first-run",
            "--no-default-browser-check",
        ]
    )


# --------------------------------------------------------------------------- #
# entry point
# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(description="Conduit AI Studio desktop app")
    parser.add_argument("--dev", action="store_true", help="Next.js dev server")
    parser.add_argument(
        "--no-window", action="store_true", help="Faqat servislarni ishga tushirish"
    )
    args = parser.parse_args()

    if not acquire_single_instance():
        log("Conduit Studio allaqachon ishlamoqda — ikkinchi oyna ochilmadi.")
        return 0
    rotate_logs()

    print("=" * 62)
    print("   CONDUIT AI STUDIO — DESKTOP APPLICATION")
    print("=" * 62)

    if not os.path.isdir(BACKEND_DIR) or not os.path.isdir(FRONTEND_DIR):
        log(f"Loyiha papkalari topilmadi: {ROOT_DIR}")
        return 1

    if not start_backend():
        log("Backend ishga tushmadi. backend.log ni tekshiring.")
        return 1

    if not start_frontend(dev=args.dev):
        log("Frontend ishga tushmadi. frontend.log ni tekshiring.")
        return 1

    start_watchdog(dev=args.dev)

    # First-run health check: surface missing prerequisites immediately
    # instead of letting the user discover a dead agent later.
    try:
        sys.path.insert(0, BACKEND_DIR)
        import doctor
        checks, all_ok = doctor.run_doctor(verbose=False)
        bad = [(n, d) for n, s, d in checks if s == "FAIL"]
        warn = [(n, d) for n, s, d in checks if s == "WARN"]
        if bad:
            log(f"DIQQAT: {len(bad)} ta kritik muammo:")
            for n, d in bad:
                log(f"  FAIL {n}: {d}")
            log("To'liq tekshiruv: python conduit.py doctor")
        elif warn:
            log(f"Tizim tayyor ({len(warn)} ta ixtiyoriy sozlama yo'q: python conduit.py doctor)")
        else:
            log("Tizim tekshiruvi: hamma narsa tayyor")
    except Exception as exc:
        log(f"Doctor tekshiruvi o'tkazilmadi: {exc}")

    if args.no_window:
        log(f"Servislar tayyor: {FRONTEND_URL}")
        return 0

    open_window()
    log(f"Tayyor: {FRONTEND_URL}")
    # Watchdog — daemon thread. main() qaytib ketganda jarayon ham tugaydi va
    # watchdog o'chadi: servis o'lsa hech kim qayta ishga tushirmaydi.
    # Desktop rejimida launcher tirik qolishi shart.
    try:
        _watchdog_stop.wait()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
