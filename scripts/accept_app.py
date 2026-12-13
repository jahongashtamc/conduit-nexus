#!/usr/bin/env python3
"""Qabul sinovi: ishlab turgan Nexus Studio ilovasida bitta haqiqiy vazifa.

Nima tekshiriladi (1-band mezoni):

    exe ishga tushadi -> :8000 va :3000 javob beradi -> vazifa PASS bo'ladi

Skript tokenni `config/api_token` dan o'qiydi (env ustuvor) va API'ga to'g'ridan
to'g'ri murojaat qiladi. Soxta natija yo'q: PASS faqat server PASS deganda.

Ishlatish:

    python scripts/accept_app.py                    # inst_image (LLM'siz, tez)
    python scripts/accept_app.py --agent sculptor   # 3D render (Blender kerak)
    python scripts/accept_app.py --prompt "..." --agent auto
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.environ.get("CONDUIT_API", "http://127.0.0.1:8000")
TIMEOUT = float(os.environ.get("ACCEPT_TIMEOUT", "420"))


def token() -> str:
    env_token = (os.environ.get("CONDUIT_API_TOKEN") or "").strip()
    if env_token:
        return env_token
    path = (os.environ.get("CONDUIT_API_TOKEN_FILE") or "").strip() or os.path.join(
        ROOT, "config", "api_token"
    )
    with open(path, encoding="utf-8") as handle:
        value = handle.read().strip()
    if not value:
        raise SystemExit(f"token fayli bo'sh: {path}")
    return value


def call(method: str, path: str, payload: dict | None = None, timeout: float = 30.0) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        f"{API}{path}",
        data=data,
        method=method,
        headers={
            "content-type": "application/json",
            "x-conduit-token": token(),
            "user-agent": "nexus-accept",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", "replace")
            return response.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        return exc.code, {"detail": exc.read().decode("utf-8", "replace")[:400]}


def health() -> dict:
    with urllib.request.urlopen(f"{API}/api/health", timeout=10) as response:
        return json.loads(response.read().decode("utf-8", "replace"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Nexus Studio qabul sinovi")
    parser.add_argument("--agent", default="inst_image")
    parser.add_argument("--prompt", default="qabul sinovi: ko'k kvadrat ichida oq doira, 512x512")
    parser.add_argument("--timeout", type=float, default=TIMEOUT)
    args = parser.parse_args(argv)

    started = time.time()
    try:
        info = health()
    except (urllib.error.URLError, OSError) as exc:
        print(json.dumps({"ok": False, "error": f"API javob bermadi: {exc}"}, ensure_ascii=False))
        return 1
    print(json.dumps({"step": "health", "service": info.get("service")}, ensure_ascii=False))

    status, created = call("POST", "/api/tasks", {"prompt": args.prompt, "target_agent": args.agent})
    task_id = created.get("task_id") or created.get("id")
    if status >= 400 or not task_id:
        print(json.dumps({"ok": False, "status": status, "response": created}, ensure_ascii=False))
        return 1
    print(json.dumps({"step": "created", "task_id": task_id, "agent": args.agent}, ensure_ascii=False))

    deadline = time.time() + args.timeout
    task: dict = {}
    while time.time() < deadline:
        code, body = call("GET", f"/api/tasks/{task_id}")
        # `GET /api/tasks/{id}` javobni `{"task": {...}}` ichida qaytaradi.
        candidate = body.get("task") if isinstance(body, dict) else None
        task = candidate if isinstance(candidate, dict) else (body if isinstance(body, dict) else {})
        state = (task.get("status") or "").upper()
        if state in {"PASS", "FAIL", "BLOCKED", "ERROR", "INTERRUPTED", "NEEDS_INSPECTION"}:
            break
        time.sleep(3)
    else:
        task = {"status": "TIMEOUT"}

    state = (task.get("status") or "").upper()
    evidence = (task.get("evidence") or "")[:300]
    payload = {
        "ok": state == "PASS",
        "task_id": task_id,
        "status": state,
        "agent": task.get("target_agent") or args.agent,
        "evidence": evidence,
        "seconds": round(time.time() - started, 1),
    }
    print(json.dumps(payload, ensure_ascii=False), flush=True)
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
