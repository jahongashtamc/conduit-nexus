#!/usr/bin/env python3
"""Release darvozasi: bitta buyruq, bitta xulosa (88-A2).

Bosqichlar:

    1. pytest          backend testlari (repo-guard bilan)
    2. tsc             frontend tip tekshiruvi
    3. lint            Next/ESLint
    4. dist            scripts/build_app.py (next build + PyInstaller + staging + smoke --check)
    5. gate            deep-plan `gate.py verify` (topilsa)

Natija: ekranga jadval, `release-report.json` ga mashina o'qiydigan hisobot,
exit 0 faqat hamma qadam OK bo'lsa.

Ishlatish:

    python scripts/release.py                 # to'liq
    python scripts/release.py --skip-dist     # faqat test/tsc/lint/gate (tez)
    python scripts/release.py --skip-tests    # dist + gate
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
BACKEND = os.path.join(ROOT, "backend")
FRONTEND = os.path.join(ROOT, "frontend")
REPORT = os.path.join(ROOT, "release-report.json")


def venv_python() -> str:
    candidate = os.path.join(ROOT, ".venv", "Scripts", "python.exe")
    return candidate if os.path.isfile(candidate) else sys.executable


def node_bin() -> str:
    found = shutil.which("node")
    if not found:
        raise SystemExit("node topilmadi (build uchun kerak)")
    return found


def npx_bin() -> str:
    """Windows'da `npx` — `npx.CMD` shim; `subprocess` uni to'g'ridan-to'g'ri topmaydi."""
    for name in ("npx", "npx.cmd"):
        found = shutil.which(name)
        if found:
            return found
    raise SystemExit("npx topilmadi (Node.js PATH'da emas)")


def gate_script() -> str | None:
    env = (os.environ.get("CONDUIT_GATE") or "").strip()
    if env and os.path.isfile(env):
        return env
    default = os.path.join(
        os.path.expanduser("~"),
        "AppData", "Local", "hermes", "skills",
        "claude-code-imports", "deep-plan", "scripts", "gate.py",
    )
    return default if os.path.isfile(default) else None


def run_step(name: str, command: list[str], cwd: str, timeout: int) -> dict:
    started = time.time()
    print(f"\n=== {name} ===", flush=True)
    print("$", " ".join(command), flush=True)
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    try:
        result = subprocess.run(
            command, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout, env=env,
        )
    except subprocess.TimeoutExpired:
        return {"name": name, "ok": False, "seconds": round(time.time() - started, 1),
                "exit": None, "error": f"{timeout}s ichida tugamadi"}
    except OSError as exc:
        return {"name": name, "ok": False, "seconds": round(time.time() - started, 1),
                "exit": None, "error": str(exc)}
    seconds = round(time.time() - started, 1)
    ok = result.returncode == 0
    tail = (result.stdout or "").strip().splitlines()[-6:]
    if not ok:
        tail = ((result.stdout or "") + (result.stderr or "")).strip().splitlines()[-15:]
    for line in tail:
        print("   ", line, flush=True)
    print(f"    {'OK' if ok else 'FAIL'} ({seconds}s, exit {result.returncode})", flush=True)
    return {"name": name, "ok": ok, "seconds": seconds, "exit": result.returncode,
            "tail": tail[-6:]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Conduit release darvozasi")
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--skip-frontend", action="store_true", help="tsc va lint qadamlarini o'tkazish")
    parser.add_argument("--skip-dist", action="store_true")
    parser.add_argument("--skip-gate", action="store_true")
    parser.add_argument("--timeout", type=int, default=1800)
    args = parser.parse_args(argv)

    python = venv_python()
    steps: list[dict] = []
    started = time.time()

    if not args.skip_tests:
        steps.append(run_step(
            "pytest (backend)",
            [python, "-m", "pytest", "-q"],
            BACKEND, args.timeout,
        ))

    if not args.skip_frontend:
        npx = npx_bin()
        steps.append(run_step(
            "tsc (frontend)",
            [npx, "tsc", "--noEmit"],
            FRONTEND, 600,
        ))
        steps.append(run_step(
            "lint (frontend)",
            [npx, "next", "lint"],
            FRONTEND, 600,
        ))

    if not args.skip_dist:
        steps.append(run_step(
            "dist (build_app)",
            [python, "scripts/build_app.py"],
            ROOT, max(args.timeout, 2400),
        ))

    gate = gate_script()
    if not args.skip_gate and gate:
        steps.append(run_step("gate verify", [python, gate, "verify", "--json"], ROOT, 300))
    elif not args.skip_gate:
        print("\n[release] gate.py topilmadi — bu qadam o'tkazib yuborildi", flush=True)

    ok = all(step["ok"] for step in steps) and bool(steps)
    report = {
        "ok": ok,
        "seconds": round(time.time() - started, 1),
        "python": python,
        "steps": steps,
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(REPORT, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)

    print("\n=== XULOSA ===")
    for step in steps:
        print(f"  {'OK  ' if step['ok'] else 'FAIL'} {step['name']:<22} {step['seconds']}s")
    print(f"\nUmumiy: {report['seconds']}s — {'OK' if ok else 'FAIL'}")
    print(f"Hisobot: {REPORT}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
