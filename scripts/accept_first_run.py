#!/usr/bin/env python3
"""1-band qabul poligoni: toza profil -> exe -> bitta PASS vazifa.

`docs/APP_COMPLETENESS.md` 1-band mezoni:
    exe ochiladi, :8000 va :3000 ko'tariladi, bitta vazifa PASS bo'ladi.

Skript `dist/Conduit Studio/` ilovasining FOYDALANUVCHI holatini vaqtincha
zaxiraga olib, o'chiradi (token, DB lar, engine_state, workspaces, logs;
`config/engine.json` va `config/empty_mcp.json` qoladi), so'ng exe ni toza
profil bilan boshidan-oxir o'lchaydi va holatni qaytaradi:

    --stop -> 8000/3000 bo'shligi -> port-guardlar -> --print-config ->
    --check (token_created:true) -> --no-window -> /api/health, /api/subagents,
    /api/engine/status, /api/chats -> scripts/accept_app.py inst_image PASS ->
    bin/conduit.bat list -> ikkinchi nusxa exit 2 -> --stop -> zaxira qaytariladi.

`--guards-only` faqat port-band himoyasini tekshiradi: 8000/3000 ga begona
tinglovchi qo'yiladi -> `--check` aniq sabab berishi shart -> `--stop` begona
jarayonga TEGMASLIGI shart. Skript boshida portlar begona dasturda bo'lsa,
hech narsani o'ldirmasdan to'xtaydi.

Ishlatish:
    python scripts/accept_first_run.py                 # to'liq poligon
    python scripts/accept_first_run.py --guards-only   # faqat guardlar
    python scripts/accept_first_run.py --no-guards     # guardsiz toza profil
    python scripts/accept_first_run.py --keep          # holatni qaytarmaslik
    python scripts/accept_first_run.py --report out.json

Chiqish: har qadam uchun `[ok]`/`[xato]` qatori va oxirida bitta JSON.
Exit 0 faqat hamma qadam o'tganda. Token qiymati hech qayerda chiqmaydi.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXE = ROOT / "dist" / "Conduit Studio" / "Conduit Studio.exe"
HOST = "127.0.0.1"
BACKEND_PORT = int(os.environ.get("CONDUIT_BACKEND_PORT", "8000") or 8000)
FRONTEND_PORT = int(os.environ.get("CONDUIT_FRONTEND_PORT", "3000") or 3000)
API = f"http://{HOST}:{BACKEND_PORT}"
HEALTH_MARKER = "Conduit API"

# Toza profil nima degani: foydalanuvchi holati o'chadi, staged konfig qoladi.
# `backend/conduit.db.bak` (tarixiy zaxira) va `config/engine.json`,
# `config/empty_mcp.json` RO'YXATDA YO'Q — ularga tegmaymiz.
BACKUP_RELPATHS = (
    "config/api_token",
    "config/engine_state.json",
    "config/tokens.json",
    "config/.instance.lock",
    "backend/conduit.db",
    "backend/conduit.db-wal",
    "backend/conduit.db-shm",
    "backend/conduit.db-journal",
    "backend/nexus.db",
    "backend/nexus.db-wal",
    "backend/nexus.db-shm",
    "backend/user_memory.db",
    "backend/user_memory.db-wal",
    "backend/user_memory.db-shm",
    "workspaces",
    "logs",
)

# Begona dastur portni egallagan bo'lsa, u ulanishlarni QABUL QILADI (aks holda
# Windows'da accept navbati to'lib, keyingi connect rad etiladi va port "yopiq"
# bo'lib ko'rinadi). Javob bermaydi — shuning uchun Nexus deb topilmaydi.
FOREIGN_LISTENER_CODE = (
    "import socket, sys\n"
    "sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n"
    "sock.bind(('127.0.0.1', int(sys.argv[1])))\n"
    "sock.listen(16)\n"
    "print('ready', flush=True)\n"
    "while True:\n"
    "    conn, _ = sock.accept()\n"
    "    conn.close()\n"
)


class _Abort(RuntimeError):
    """Kritik qadam yiqildi — qolgan qadamlar mantiqiy emas."""

    def __init__(self, step: str, error: str = ""):
        super().__init__(error or step)
        self.step = step
        self.error = error


def log(message: str) -> None:
    print(message, flush=True)


# --------------------------------------------------------------------------- #
# sof yordamchilar (unit testlarda tekshiriladi)
# --------------------------------------------------------------------------- #
def state_paths(app_root: str | os.PathLike) -> list[Path]:
    """Toza profil uchun zaxiralanadigan/o'chiriladigan foydalanuvchi holati."""
    root = Path(app_root)
    return [root / rel for rel in BACKUP_RELPATHS]


def _remove_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def backup_state(app_root: str | os.PathLike, backup_dir: str | os.PathLike) -> list[str]:
    """Mavjud holatni `backup_dir` ga ko'chiradi; ko'chirilgan rel yo'llarni qaytaradi."""
    root = Path(app_root)
    target = Path(backup_dir)
    moved: list[str] = []
    for path in state_paths(root):
        if not path.exists():
            continue
        rel = path.relative_to(root)
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(dest))
        moved.append(rel.as_posix())
    return moved


def restore_state(app_root: str | os.PathLike, backup_dir: str | os.PathLike) -> list[str]:
    """Yangi (sinov) holatni o'chirib, zaxiradan asl holatni qaytaradi."""
    root = Path(app_root)
    source = Path(backup_dir)
    restored: list[str] = []
    for path in state_paths(root):
        if path.exists():
            _remove_path(path)
    for path in state_paths(root):
        rel = path.relative_to(root)
        saved = source / rel
        if not saved.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(saved), str(path))
        restored.append(rel.as_posix())
    return restored


def parse_last_json(text: str) -> dict | None:
    """Matndagi oxirgi JSON obyektini qaytaradi (log qatorlari aralash bo'lsa ham).

    `--check` bir qatorli JSON, `--print-config` esa chiroyli (ko'p qatorli)
    JSON chiqaradi — ikkalasi ham shu funksiyadan o'tadi.
    """
    if not text:
        return None
    stripped = text.strip()
    try:
        whole = json.loads(stripped)
    except json.JSONDecodeError:
        whole = None
    if isinstance(whole, dict):
        return whole

    best: dict | None = None
    decoder = json.JSONDecoder()
    for index, char in enumerate(stripped):
        if char != "{":
            continue
        try:
            obj, _end = decoder.raw_decode(stripped[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            best = obj
    return best


def summarize(steps: dict) -> dict:
    """Har bir qadam `ok` maydoniga qarab yakuniy xulosa tuzadi."""
    failed = [
        name for name, step in steps.items()
        if not isinstance(step, dict) or not step.get("ok")
    ]
    return {"ok": bool(steps) and not failed, "failed": failed}


# --------------------------------------------------------------------------- #
# port / HTTP / jarayon yordamchilari
# --------------------------------------------------------------------------- #
def port_open(port: int, timeout: float = 0.4) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        return sock.connect_ex((HOST, port)) == 0


def wait_ports_free(ports: tuple[int, ...], timeout: float) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not any(port_open(port) for port in ports):
            return True
        time.sleep(0.5)
    return not any(port_open(port) for port in ports)


def http_json(url: str, token: str | None = None, timeout: float = 10.0) -> tuple[int, object]:
    """`(status, body)` qaytaradi; tarmoq xatosida `(0, None)`."""
    headers = {"user-agent": "nexus-accept-first-run"}
    if token:
        headers["x-conduit-token"] = token
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", "replace")
            try:
                body: object = json.loads(raw)
            except json.JSONDecodeError:
                body = None
            return response.status, body
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except (urllib.error.URLError, OSError, ValueError):
        return 0, None


def wait_health(timeout: float) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        status, body = http_json(f"{API}/api/health", timeout=5.0)
        if status == 200 and isinstance(body, dict) and body.get("service") == HEALTH_MARKER:
            return True
        time.sleep(1.0)
    return False


def _run(cmd: list[str], timeout: float, step: str, cwd: str | None = None,
         env: dict | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            cmd,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise _Abort(step, f"timeout {timeout}s: {' '.join(cmd[:2])}") from exc


def _terminate(proc: subprocess.Popen, port: int | None = None) -> None:
    """Farzand daraxtini to'xtatadi.

    Windows venv'dagi `python.exe` — launcher stub: u haqiqiy interpretatorni
    alohida bola sifatida ko'taradi. Faqat stub'ni o'ldirish bolani (va u
    ushlab turgan portni) tirik qoldiradi — shuning uchun `taskkill /T`.
    """
    if proc.poll() is None:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                timeout=15,
                check=False,
            )
        else:
            proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired as exc:
                log(f"DIQQAT: begona jarayon {proc.pid} to'xtamadi: {exc}")
    if port is not None:
        deadline = time.time() + 5
        while time.time() < deadline and port_open(port):
            time.sleep(0.2)
        if port_open(port):
            log(f"DIQQAT: {port}-port 5s ichida bo'shamadi")


def read_token(app_root: Path) -> str:
    path = app_root / "config" / "api_token"
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        log(f"token o'qilmadi: {type(exc).__name__}: {exc}")
        return ""


def read_build_info(app_root: Path) -> dict:
    path = app_root / "BUILD_INFO.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        log(f"BUILD_INFO o'qilmadi: {type(exc).__name__}: {exc}")
        return {}
    return data if isinstance(data, dict) else {}


# --------------------------------------------------------------------------- #
# qadamlar
# --------------------------------------------------------------------------- #
def api_checks(token: str) -> dict:
    """Ilova ko'tarilgach asosiy API nuqtalari 200 qaytarishini tekshiradi."""
    checks: dict = {}
    code, body = http_json(f"{API}/api/health")
    checks["health"] = code == 200 and isinstance(body, dict) and body.get("service") == HEALTH_MARKER
    code, body = http_json(f"{API}/api/subagents", token)
    checks["subagents"] = code == 200 and isinstance(body, (dict, list))
    code, body = http_json(f"{API}/api/engine/status", token)
    checks["engine_status"] = code == 200 and isinstance(body, dict)
    code, body = http_json(f"{API}/api/chats", token)
    checks["chats"] = code == 200 and isinstance(body, (dict, list))
    return {"ok": all(checks.values()), **checks}


def _spawn_foreign(port: int) -> subprocess.Popen:
    """8000/3000 ga begona tinglovchi (cmdline'ida `--backend`/`server.js` yo'q)."""
    proc = subprocess.Popen(
        [sys.executable, "-c", FOREIGN_LISTENER_CODE, str(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    deadline = time.time() + 15
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        if port_open(port):
            time.sleep(0.3)
            if proc.poll() is None and port_open(port):
                return proc
            break
        time.sleep(0.2)
    detail = ""
    if proc.poll() is not None and proc.stderr is not None:
        lines = (proc.stderr.read() or "").strip().splitlines()
        detail = lines[-1] if lines else ""
    _terminate(proc, port)
    raise _Abort("guards", f"begona tinglovchi {port}-portda ko'tarilmadi {detail}".strip())


def guard_port(exe: Path, port: int, service: str) -> dict:
    """Bitta port: begona tinglovchi -> --check aniq xato -> --stop tegilmaydi."""
    expect = f"Nexus {service} emas"
    proc = _spawn_foreign(port)
    try:
        check = _run([str(exe), "--check"], timeout=120, step=f"guard_{service}")
        data = parse_last_json(check.stdout) or {}
        error = str(data.get("error") or "")
        blocked = (
            check.returncode == 1
            and data.get("ok") is False
            and f"port {port} band" in error
            and expect in error
        )
        stop = _run([str(exe), "--stop"], timeout=60, step=f"guard_{service}_stop")
        port_after = port_open(port)
        foreign_rc = proc.poll()
        alive = bool(port_after and foreign_rc is None)
        return {
            "ok": bool(blocked and alive and stop.returncode == 0),
            "blocked": blocked,
            "foreign_alive_after_stop": alive,
            "foreign_pid": proc.pid,
            "foreign_rc_after_stop": foreign_rc,
            "port_open_after_stop": port_after,
            "messages_ok": bool(f"port {port} band" in error and expect in error),
            "error": error[:200],
            "check_rc": check.returncode,
            "stop_rc": stop.returncode,
        }
    finally:
        _terminate(proc, port)


def run_guards(exe: Path, steps: dict) -> None:
    backend = guard_port(exe, BACKEND_PORT, "backend")
    frontend = guard_port(exe, FRONTEND_PORT, "frontend")
    steps["guards"] = {
        "ok": bool(backend["ok"] and frontend["ok"]),
        "backend_blocked": bool(backend["blocked"]),
        "frontend_blocked": bool(frontend["blocked"]),
        "foreign_alive_after_stop": bool(
            backend["foreign_alive_after_stop"] and frontend["foreign_alive_after_stop"]
        ),
        "messages_ok": bool(backend["messages_ok"] and frontend["messages_ok"]),
        "detail": {"backend": backend, "frontend": frontend},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="1-band: toza profil bilan exe qabul poligoni")
    parser.add_argument("--exe", default=str(DEFAULT_EXE), help="Conduit Studio.exe yo'li")
    parser.add_argument("--guards-only", action="store_true", help="faqat port-band guardlari")
    parser.add_argument("--no-guards", action="store_true", help="guard bosqichisiz toza profil")
    parser.add_argument("--keep", action="store_true", help="zaxirani qaytarmaslik")
    parser.add_argument("--report", default="", help="JSON hisobotni shu faylga yozish")
    args = parser.parse_args(argv)

    exe = Path(args.exe).resolve()
    if not exe.is_file():
        print(json.dumps({"ok": False, "error": f"exe topilmadi: {exe}"}, ensure_ascii=False))
        return 1

    started = time.time()
    app_root = exe.parent
    steps: dict = {}
    backup_dir = Path(tempfile.mkdtemp(prefix="conduit-first-run-"))
    moved: list[str] = []
    proc: subprocess.Popen | None = None

    try:
        stop = _run([str(exe), "--stop"], timeout=60, step="stop_before")
        freed = wait_ports_free((BACKEND_PORT, FRONTEND_PORT), 20)
        steps["stop_before"] = {
            "ok": stop.returncode == 0 and freed,
            "rc": stop.returncode,
            "ports_free": freed,
        }
        if not steps["stop_before"]["ok"]:
            raise _Abort("stop_before", "portlar bo'shamadi yoki --stop xato qaytardi")

        if not args.no_guards:
            run_guards(exe, steps)
            if not steps["guards"]["ok"]:
                raise _Abort("guards", "port-band himoyasi kutilgandek ishlamadi")

        if args.guards_only:
            steps["restore"] = {"ok": True, "skipped": True, "reason": "guards-only"}
        else:
            moved = backup_state(app_root, backup_dir)
            steps["backup"] = {"ok": True, "moved": moved, "backup_dir": str(backup_dir)}

            run = _run([str(exe), "--print-config"], timeout=60, step="print_config")
            cfg = parse_last_json(run.stdout) or {}
            cfg_ok = (
                run.returncode == 0
                and cfg.get("frozen") is True
                and int(cfg.get("backend_port") or 0) == BACKEND_PORT
                and int(cfg.get("frontend_port") or 0) == FRONTEND_PORT
                and os.path.normcase(str(cfg.get("app_root") or "")) == os.path.normcase(str(app_root))
            )
            steps["print_config"] = {
                "ok": cfg_ok,
                "rc": run.returncode,
                "frozen": cfg.get("frozen"),
                "version": cfg.get("version"),
            }
            if not cfg_ok:
                raise _Abort("print_config", "print-config JSON kutilgandek emas")

            run = _run([str(exe), "--check"], timeout=240, step="check")
            chk = parse_last_json(run.stdout) or {}
            chk_ok = (
                run.returncode == 0
                and chk.get("ok") is True
                and chk.get("token_created") is True
                and chk.get("backend") is True
                and chk.get("frontend") is True
                and chk.get("proxy") is True
            )
            steps["check"] = {
                "ok": chk_ok,
                "rc": run.returncode,
                "token_created": chk.get("token_created"),
                "backend_port_state": chk.get("backend_port_state"),
                "frontend_port_state": chk.get("frontend_port_state"),
                "backend": chk.get("backend"),
                "frontend": chk.get("frontend"),
                "proxy": chk.get("proxy"),
                "seconds": chk.get("seconds"),
                "error": str(chk.get("error") or "")[:200],
            }
            if not chk_ok:
                raise _Abort("check", "--check ok:true/token_created:true bermadi")

            log_path = backup_dir / "no_window.log"
            log_handle = open(log_path, "w", encoding="utf-8", errors="replace")
            proc = subprocess.Popen(
                [str(exe), "--no-window"],
                cwd=str(app_root),
                stdout=log_handle,
                stderr=subprocess.STDOUT,
            )
            ready = wait_health(150)
            steps["start_no_window"] = {"ok": ready, "pid": proc.pid, "log": str(log_path)}
            if not ready:
                raise _Abort("start_no_window", "health 150s ichida javob bermadi")

            steps["api"] = api_checks(read_token(app_root))

            env = os.environ.copy()
            env["CONDUIT_API"] = API
            env["CONDUIT_API_TOKEN_FILE"] = str(app_root / "config" / "api_token")
            run = _run(
                [sys.executable, str(ROOT / "scripts" / "accept_app.py"), "--agent", "inst_image"],
                timeout=180,
                step="task_inst_image",
                env=env,
            )
            task = parse_last_json(run.stdout) or {}
            task_ok = (
                run.returncode == 0
                and task.get("ok") is True
                and str(task.get("status") or "").upper() == "PASS"
            )
            steps["task_inst_image"] = {
                "ok": task_ok,
                "rc": run.returncode,
                "task_id": task.get("task_id"),
                "status": task.get("status"),
                "seconds": task.get("seconds"),
                "evidence": str(task.get("evidence") or "")[:160],
            }

            bat = app_root / "bin" / "conduit.bat"
            if bat.is_file():
                run = _run(["cmd", "/c", str(bat), "list"], timeout=90, step="cli_list", cwd=str(app_root))
                out = (run.stdout or "") + (run.stderr or "")
                steps["cli_list"] = {
                    "ok": run.returncode == 0 and "SUBAGENT" in out.upper() and "scout" in out.lower(),
                    "rc": run.returncode,
                    "chars": len(out),
                }
            else:
                steps["cli_list"] = {"ok": False, "error": f"CLI shim yo'q: {bat}"}

            run = _run([str(exe), "--no-window"], timeout=60, step="second_instance")
            out2 = (run.stdout or "") + (run.stderr or "")
            steps["second_instance"] = {
                "ok": run.returncode == 2 and "allaqachon ishlayapti" in out2.lower(),
                "rc": run.returncode,
            }

            stop_after = _run([str(exe), "--stop"], timeout=60, step="stop_after")
            freed_after = wait_ports_free((BACKEND_PORT, FRONTEND_PORT), 25)
            steps["stop_after"] = {
                "ok": bool(stop_after.returncode == 0 and freed_after),
                "rc": stop_after.returncode,
                "ports_free": freed_after,
            }
    except _Abort as exc:
        steps.setdefault("aborted", {"ok": False, "at": exc.step, "error": exc.error})
    except Exception as exc:  # noqa: BLE001 - xato hisobotga tushadi, foydalanuvchiga qaytadi
        steps.setdefault("error", {"ok": False, "error": f"{type(exc).__name__}: {exc}"})
    finally:
        if proc is not None and proc.poll() is None:
            try:
                proc.kill()
                proc.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired) as exc:
                steps.setdefault("cleanup", {"ok": False, "error": f"supervisor yopilmadi: {exc}"})
        if not args.guards_only and moved:
            if args.keep:
                steps["restore"] = {"ok": True, "skipped": True, "backup_dir": str(backup_dir)}
            else:
                try:
                    restored = restore_state(app_root, backup_dir)
                    steps["restore"] = {
                        "ok": True,
                        "restored": restored,
                        "backup_dir": str(backup_dir),
                    }
                except (OSError, shutil.Error) as exc:
                    steps["restore"] = {
                        "ok": False,
                        "error": f"{type(exc).__name__}: {exc}",
                        "backup_dir": str(backup_dir),
                    }

    summary = summarize(steps)
    report = {
        "ok": summary["ok"],
        "failed": summary["failed"],
        "seconds": round(time.time() - started, 1),
        "exe": str(exe),
        "build": read_build_info(app_root),
        "backup_dir": str(backup_dir),
        "steps": steps,
    }
    for name, step in steps.items():
        mark = "ok" if isinstance(step, dict) and step.get("ok") else "xato"
        log(f"[{mark}] {name}")
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False), flush=True)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
