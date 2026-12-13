"""Keyingi sessiya uchun bitta kirish nuqtasi: `python resume.py`.

Chiqishni chatga yuborish kifoya — agent shu matndan holat va tartibni oladi.
"""
from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(
    os.path.expanduser("~"),
    ".config", "opencode", "skills", "deep-plan", "scripts", "gate.py",
)


def _git(*args: str) -> str:
    try:
        out = subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=15
        )
        return (out.stdout or out.stderr).strip()
    except (OSError, subprocess.SubprocessError):
        return "git yo'q"


def main() -> int:
    print("RESUME — Conduit studio")
    print("papka:", ROOT)
    print("HEAD:", _git("log", "--oneline", "-1"))
    print("holat:", _git("status", "-sb").splitlines()[0] if _git("status", "-sb") else "?")
    if os.path.isfile(GATE):
        out = subprocess.run(
            [sys.executable, "-X", "utf8", GATE, "verify", "--json"],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        print("gate:", (out.stdout or out.stderr).strip()[-300:])
    print()
    print("KEYINGI ISH: docs/APP_COMPLETENESS.md -> 1-band (Windows .exe).")
    print("QOIDALAR: .deep-plan/REJA.md va PROGRESS.md ni o'qish; har qadam test+commit+CI.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
