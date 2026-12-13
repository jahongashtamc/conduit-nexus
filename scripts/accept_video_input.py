#!/usr/bin/env python3
"""Qabul sinovi (2-band): yuklangan klip bilan montaj vazifasi PASS bo'ladimi.

Nima qiladi:
  1. `ffmpeg` bilan kichik sinov klipini yaratadi (yo'q bo'lsa).
  2. Uni `/api/inputs` orqali `workspaces/_inputs/` ga yuklaydi (multipart).
  3. `editor` agentiga vazifa beradi: prompt ichida yuklangan fayl yo'li bor.
  4. PASS/FAIL gacha kutadi va artefakt faylini tekshiradi.

Ishlatish:

    python scripts/accept_video_input.py                 # editor
    python scripts/accept_video_input.py --agent inst_video --timeout 180
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.environ.get("CONDUIT_API", "http://127.0.0.1:8000")
SCRATCH = os.path.join(ROOT, "workspaces", "_inputs")
CLIP = os.path.join(SCRATCH, "_accept_clip.mp4")


def token() -> str:
    value = (os.environ.get("CONDUIT_API_TOKEN") or "").strip()
    if value:
        return value
    path = (os.environ.get("CONDUIT_API_TOKEN_FILE") or "").strip() or os.path.join(ROOT, "config", "api_token")
    with open(path, encoding="utf-8") as handle:
        return handle.read().strip()


def ensure_clip() -> str:
    os.makedirs(SCRATCH, exist_ok=True)
    if os.path.isfile(CLIP) and os.path.getsize(CLIP) > 1000:
        return CLIP
    command = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "lavfi", "-i", "testsrc=size=640x360:rate=24",
        "-t", "2", "-pix_fmt", "yuv420p", CLIP,
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"ffmpeg klip yaratmadi: {result.stderr[-400:]}")
    return CLIP


def upload(path: str) -> dict:
    boundary = "----nexusaccept7f3a"
    with open(path, "rb") as handle:
        data = handle.read()
    filename = os.path.basename(path)
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: video/mp4\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()
    request = urllib.request.Request(
        f"{API}/api/inputs",
        data=body,
        method="POST",
        headers={
            "content-type": f"multipart/form-data; boundary={boundary}",
            "x-conduit-token": token(),
        },
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


MEDIA_EXTENSIONS = (".mp4", ".mov", ".webm", ".mkv", ".gif")


def find_artifact(task_id: str, agent: str, text: str) -> str:
    """Vazifa artefaktini topadi: avval matndagi yo'l, keyin vazifa papkasi."""
    for line in text.splitlines():
        for token_text in line.replace('"', " ").split():
            if token_text.lower().endswith(MEDIA_EXTENSIONS) and os.path.isfile(token_text):
                return token_text
    candidates = [
        os.path.join(ROOT, "workspaces", agent, "tasks", task_id),
        os.path.join(ROOT, "workspaces", agent),
    ]
    newest = ""
    newest_mtime = 0.0
    for directory in candidates:
        if not os.path.isdir(directory):
            continue
        for name in os.listdir(directory):
            if not name.lower().endswith(MEDIA_EXTENSIONS):
                continue
            path = os.path.join(directory, name)
            try:
                mtime = os.path.getmtime(path)
            except OSError:
                continue
            if mtime > newest_mtime:
                newest, newest_mtime = path, mtime
    return newest


def call(method: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        f"{API}{path}",
        data=data,
        method=method,
        headers={"content-type": "application/json", "x-conduit-token": token()},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        return exc.code, {"detail": exc.read().decode("utf-8", "replace")[:300]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kirish fayli bilan montaj qabul sinovi")
    parser.add_argument("--agent", default="editor")
    parser.add_argument("--timeout", type=float, default=900)
    args = parser.parse_args(argv)

    started = time.time()
    clip = ensure_clip()
    uploaded = upload(clip)
    print(json.dumps({"step": "uploaded", **{k: uploaded[k] for k in ("name", "size")}}, ensure_ascii=False), flush=True)

    prompt = (
        "Yuklangan klipdan 2 soniyalik montaj qil va out.mp4 sifatida saqla.\n\n"
        f"Kirish fayli: {uploaded['path']}"
    )
    status, created = call("POST", "/api/tasks", {"prompt": prompt, "target_agent": args.agent})
    task_id = created.get("task_id") or created.get("id")
    if status >= 400 or not task_id:
        print(json.dumps({"ok": False, "status": status, "response": created}, ensure_ascii=False), flush=True)
        return 1
    print(json.dumps({"step": "created", "task_id": task_id, "agent": args.agent}, ensure_ascii=False), flush=True)

    deadline = time.time() + args.timeout
    task: dict = {}
    while time.time() < deadline:
        _, body = call("GET", f"/api/tasks/{task_id}")
        candidate = body.get("task") if isinstance(body, dict) else None
        task = candidate if isinstance(candidate, dict) else body
        state = (task.get("status") or "").upper()
        if state in {"PASS", "FAIL", "BLOCKED", "ERROR", "INTERRUPTED", "NEEDS_INSPECTION"}:
            break
        time.sleep(4)
    else:
        task = {"status": "TIMEOUT"}

    state = (task.get("status") or "").upper()
    doer = task.get("doer_output") or ""
    evidence = task.get("evidence") or ""
    montage = find_artifact(task_id, task.get("target_agent") or args.agent, doer + "\n" + evidence)
    payload = {
        "ok": state == "PASS" and bool(montage),
        "task_id": task_id,
        "status": state,
        "agent": task.get("target_agent") or args.agent,
        "montage": montage,
        "evidence": evidence[:200],
        "seconds": round(time.time() - started, 1),
    }
    print(json.dumps(payload, ensure_ascii=False), flush=True)
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
