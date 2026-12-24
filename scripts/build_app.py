#!/usr/bin/env python3
"""Nexus Studio — tarqatiladigan ilova (dist) yig'ish skripti.

Nima yig'iladi:

    dist/Conduit Studio/
    ├── Conduit Studio.exe      # PyInstaller launcher/supervisor (serve.py)
    ├── _internal/              # Python payload (fastapi, uvicorn, numpy, ...)
    ├── backend/                # backend manbalari (frozen payload'dan import qilinadi)
    ├── frontend/               # Next.js standalone `server.js` + traced node_modules
    ├── node/node.exe           # o'z node runtime'i (tizimda Node shart emas)
    ├── subagents/, skills/, vendor/
    ├── agents.json, apps.json
    └── config/                 # birinchi ishga tushirishda token shu yerga

Ishlatish:

    python scripts/build_app.py                 # to'liq build + smoke test
    python scripts/build_app.py --skip-frontend # frontend build'ni qayta qilmaslik
    python scripts/build_app.py --skip-pyinstaller
    python scripts/build_app.py --with-voice    # voice/models (220 MB) ham kiradi
    python scripts/build_app.py --no-smoke      # smoke testsiz

Har qadam o'lchanadi: oxirida `Conduit Studio.exe --check` JSON qaytaradi va
skript shu JSON'ga qarab 0/1 bilan chiqadi.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_NAME = "Conduit Studio"
DIST_DIR = os.path.join(ROOT, "dist", DIST_NAME)
FRONTEND_DIR = os.path.join(ROOT, "frontend")
NEXT_STANDALONE = os.path.join(FRONTEND_DIR, ".next", "standalone")
SPEC_FILE = os.path.join(ROOT, "Conduit Studio.spec")

BACKEND_IGNORE = shutil.ignore_patterns(
    "__pycache__",
    "*.pyc",
    "tests",
    "workspaces",
    ".pytest_cache",
    "conduit.db",
    "conduit.db-shm",
    "conduit.db-wal",
    "*.log",
    "node_modules/.cache",
)

PAYLOAD_DIRS = ("backend", "subagents", "skills", "vendor", "tools")
PAYLOAD_FILES = ("agents.json", "apps.json", "tools.lock.json", "conduit.ico", "conduit.png", "README.md",
                 "opencode.json")
CONFIG_STAGE_FILES = ("engine.json", "empty_mcp.json")


def log(message: str) -> None:
    print(f"[build] {message}", flush=True)


def run(command: list[str], cwd: str, label: str) -> None:
    log(f"{label}: {' '.join(command)}")
    started = time.time()
    result = subprocess.run(command, cwd=cwd)
    if result.returncode != 0:
        raise SystemExit(f"{label} muvaffaqiyatsiz (exit {result.returncode})")
    log(f"{label} OK ({time.time() - started:.1f}s)")


def node_executable() -> str:
    bundled = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "nodejs", "node.exe")
    if os.path.isfile(bundled):
        return bundled
    found = shutil.which("node")
    if not found:
        raise SystemExit("node topilmadi — Node.js 18+ kerak (faqat build uchun)")
    return found


def build_frontend() -> None:
    node = node_executable()
    next_bin = os.path.join(FRONTEND_DIR, "node_modules", "next", "dist", "bin", "next")
    if not os.path.isfile(next_bin):
        raise SystemExit("frontend/node_modules yo'q — `npm ci` ni frontend papkasida bajaring")
    env = os.environ.copy()
    env["NEXT_TELEMETRY_DISABLED"] = "1"
    log("Next.js standalone build...")
    started = time.time()
    result = subprocess.run([node, next_bin, "build"], cwd=FRONTEND_DIR, env=env)
    if result.returncode != 0:
        raise SystemExit(f"next build muvaffaqiyatsiz (exit {result.returncode})")
    if not os.path.isfile(os.path.join(NEXT_STANDALONE, "server.js")):
        raise SystemExit("next build `server.js` bermadi — `output: 'standalone'` ishlayaptimi?")
    log(f"Next build OK ({time.time() - started:.1f}s)")


def run_pyinstaller() -> None:
    if os.path.isdir(DIST_DIR):
        # Ishlab turgan nusxa fayllarni ushlab turadi (WinError 32) — avval
        # o'z jarayonlarimizni to'xtatamiz, keyin papkani o'chiramiz.
        exe = os.path.join(DIST_DIR, "Conduit Studio.exe")
        if os.path.isfile(exe):
            try:
                subprocess.run([exe, "--stop"], cwd=DIST_DIR, capture_output=True, timeout=90)
            except (OSError, subprocess.SubprocessError) as exc:
                print(f"[build] dist --stop xatosi: {exc}")
        try:
            shutil.rmtree(DIST_DIR)
        except PermissionError as exc:
            raise SystemExit(
                f"dist o'chirilmadi — ilova hali ishlayapti yoki fayl band: {exc}"
            )
    run(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", SPEC_FILE],
        cwd=ROOT,
        label="PyInstaller",
    )


def copy_tree(src: str, dst: str, ignore=None) -> None:
    shutil.copytree(src, dst, dirs_exist_ok=True, ignore=ignore)


def stage_frontend() -> None:
    if not os.path.isfile(os.path.join(NEXT_STANDALONE, "server.js")):
        raise SystemExit("frontend/.next/standalone yo'q — avval `next build`")
    target = os.path.join(DIST_DIR, "frontend")
    copy_tree(NEXT_STANDALONE, target)
    static_src = os.path.join(FRONTEND_DIR, ".next", "static")
    if os.path.isdir(static_src):
        copy_tree(static_src, os.path.join(target, ".next", "static"))
    public_src = os.path.join(FRONTEND_DIR, "public")
    if os.path.isdir(public_src):
        copy_tree(public_src, os.path.join(target, "public"))
    log(f"Frontend staged: {target}")


def stage_payload(with_voice: bool) -> None:
    for name in PAYLOAD_DIRS:
        source = os.path.join(ROOT, name)
        if not os.path.isdir(source):
            raise SystemExit(f"payload papkasi yo'q: {source}")
        ignore = BACKEND_IGNORE if name == "backend" else shutil.ignore_patterns("__pycache__", "*.pyc")
        copy_tree(source, os.path.join(DIST_DIR, name), ignore=ignore)
    for name in PAYLOAD_FILES:
        source = os.path.join(ROOT, name)
        if os.path.isfile(source):
            shutil.copy2(source, os.path.join(DIST_DIR, name))
    # Ishlash uchun bo'sh papkalar (backend STATIC_DIR ni o'zi yaratadi, lekin
    # birinchi ishga tushirishda tayyor turgani xavfsizroq).
    for rel in ("backend/static/screenshots", "config", "workspaces/_inputs"):
        os.makedirs(os.path.join(DIST_DIR, rel), exist_ok=True)
    # Dvigatel sozlamalari (repo'da git bilan keladi, maxfiy emas):
    # engine.json — opencode `fallback_models`, timeout, faol dvigatel;
    # empty_mcp.json — claude `--strict-mcp-config --mcp-config` uchun bo'sh ro'yxat.
    # Usiz dist'da `POST /api/engine/select` 500 bo'lgan va zaxira model zanjiri yo'q edi.
    # api_token ko'chirilmaydi — har o'rnatma o'zi yaratadi (ensure_layout).
    for name in CONFIG_STAGE_FILES:
        source = os.path.join(ROOT, "config", name)
        if os.path.isfile(source):
            shutil.copy2(source, os.path.join(DIST_DIR, "config", name))
        else:
            log(f"config/{name} repo'da yo'q — dist'ga qo'shilmadi")
    voice_source = os.path.join(ROOT, "voice", "models")
    if with_voice and os.path.isdir(voice_source):
        copy_tree(voice_source, os.path.join(DIST_DIR, "voice", "models"))
        log("voice/models ko'chirildi (220 MB)")
    log("Backend va ilova fayllari staged")


def stage_node() -> None:
    source = node_executable()
    target_dir = os.path.join(DIST_DIR, "node")
    os.makedirs(target_dir, exist_ok=True)
    target = os.path.join(target_dir, "node.exe" if os.name == "nt" else "node")
    shutil.copy2(source, target)
    log(f"node runtime: {source} -> {target} ({os.path.getsize(target) / 1048576:.0f} MB)")


def stage_cli() -> None:
    """`dist/bin/conduit` shim'i — `Conduit Studio.exe --cli ...` ga yo'naltiradi.

    Frozen to'plamda Python yo'q, shuning uchun repo'dagi bin/conduit(.bat)
    (`python conduit.py`) ishlamaydi; CLI exe ichida (serve.py::run_cli,
    conduit.py PYZ'da). Terminal va subagentlar PATH'da `<root>/bin` ni ko'radi —
    `conduit list` terminalda va agent promptlarida ishlashi uchun shu shim kerak.
    """
    bin_dir = os.path.join(DIST_DIR, "bin")
    os.makedirs(bin_dir, exist_ok=True)
    bat = os.path.join(bin_dir, "conduit.bat")
    with open(bat, "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write("@echo off\n")
        fh.write("rem Nexus Studio CLI shim (packaged): conduit list, conduit run ...\n")
        fh.write('"%~dp0..\\Conduit Studio.exe" --cli %*\n')
    sh = os.path.join(bin_dir, "conduit")
    with open(sh, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("#!/bin/sh\n")
        fh.write("# Nexus Studio CLI shim (packaged, POSIX)\n")
        fh.write('DIR="$(cd "$(dirname "$0")" && pwd)"\n')
        fh.write('exec "$DIR/../Conduit Studio" --cli "$@"\n')
    try:
        os.chmod(sh, 0o755)
    except OSError as exc:
        log(f"conduit shim chmod xatosi: {exc}")
    log("CLI shim staged: dist/bin/conduit(.bat) -> Conduit Studio.exe --cli")


def git_sha() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False
        )
        return result.stdout.strip() or "unknown"
    except OSError:
        return "unknown"


def write_build_info() -> None:
    payload = {
        "name": "Nexus Studio",
        "version": "1.0.0",
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "git": git_sha(),
        "python": sys.version.split()[0],
        "platform": sys.platform,
    }
    with open(os.path.join(DIST_DIR, "BUILD_INFO.json"), "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    log(f"BUILD_INFO.json yozildi (git {payload['git']})")


def dist_size_mb() -> float:
    total = 0
    for root_dir, _dirs, files in os.walk(DIST_DIR):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root_dir, name))
            except OSError as exc:
                print(f"[build] fayl hajmi o'qilmadi: {exc}")
    return round(total / 1048576, 1)


def smoke_test() -> int:
    exe = os.path.join(DIST_DIR, "Conduit Studio.exe")
    if not os.path.isfile(exe):
        exe = os.path.join(DIST_DIR, "Conduit Studio")
    log("Smoke test: --check (servislar ko'tariladi va o'chadi)...")
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    # Alohida portlar: ishlab turgan dev instansiya 8000/3000 ni ushlab tursa,
    # `--check` unga "ready" deb yopishib qolardi — soxta yashil build.
    smoke_backend, smoke_frontend = "8811", "3811"
    env["CONDUIT_BACKEND_PORT"] = smoke_backend
    env["CONDUIT_FRONTEND_PORT"] = smoke_frontend
    result = subprocess.run(
        [exe, "--check"], cwd=DIST_DIR, capture_output=True, timeout=420, env=env
    )
    # Frozen konsol Windows'da cp866 bo'lishi mumkin: avval UTF-8, keyin cp866.
    raw = result.stdout or b""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp866", errors="replace")
    output = text.strip().splitlines()
    payload = ""
    for line in reversed(output):
        if line.strip().startswith("{"):
            payload = line.strip()
            break
    log(f"--check exit {result.returncode}")
    if payload:
        log(f"--check JSON: {payload}")
        try:
            report = json.loads(payload)
        except ValueError:
            report = {}
        if report.get("backend_port_state") != "free" or report.get("frontend_port_state") != "free":
            log("Smoke XATO: portlar band — tekshiruv boshqa instansiyaga tayangan bo'lishi mumkin.")
            return 1
        if not report.get("ok"):
            return 1
    else:
        tail = "\n".join(output[-15:])
        log(f"--check chiqishi:\n{tail}")
        return 1
    return 0 if result.returncode == 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Nexus Studio dist builder")
    parser.add_argument("--skip-frontend", action="store_true")
    parser.add_argument("--skip-pyinstaller", action="store_true")
    parser.add_argument("--with-voice", action="store_true")
    parser.add_argument("--no-smoke", action="store_true")
    args = parser.parse_args(argv)

    started = time.time()
    if not args.skip_frontend:
        build_frontend()
    if not args.skip_pyinstaller:
        run_pyinstaller()
    if not os.path.isdir(DIST_DIR):
        raise SystemExit(f"dist topilmadi: {DIST_DIR}")

    stage_frontend()
    stage_payload(with_voice=args.with_voice)
    stage_node()
    stage_cli()
    write_build_info()

    log(f"dist hajmi: {dist_size_mb()} MB")
    ok = True
    if not args.no_smoke:
        ok = smoke_test() == 0
    log(f"Build tugadi: {time.time() - started:.1f}s — {'OK' if ok else 'SMOKE FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
