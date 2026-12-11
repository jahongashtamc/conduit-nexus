"""Subagentlar benchmarki: har bir agentga bitta real vazifa yuboradi.

Natija: workspaces/bench/<timestamp>/result.json + report.md
Ishlatish: python bench_subagents.py [--agents a,b,c] [--parallel 3]
"""
from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

BASE = os.environ.get("CONDUIT_API", "http://127.0.0.1:8000")
HERE = Path(__file__).resolve().parent
TOKEN_FILE = HERE.parent / "config" / "api_token"
WORKSPACES = HERE / "workspaces"

PROMPTS: dict[str, str] = {
    "painter": (
        "1280x720 PNG rasm yarat: quyoshli tog' manzarasi — osmon gradienti, "
        "qorli cho'qqilar, daryo va quyosh aksi (kamida 8 xil rang). "
        "Natijani painting.png nomi bilan workspace ichiga saqla va o'lchamini tekshir."
    ),
    "animator": (
        "2 soniyalik 640x360 animatsiya yarat (24fps): qizildan ko'kga silliq o'tish. "
        "Natijani anim.mp4 nomi bilan saqla va ffprobe bilan davomiyligini tekshir."
    ),
    "designer": (
        "1440x900 login sahifa dizayni: ko'k va oq ranglar, email va parol maydonlari, "
        "'Kirish' tugmasi. Figma spec va PNG preview qoldir."
    ),
    "inspector": (
        "backend/ papkasini sifat va xavfsizlik bo'yicha tekshir: traversal, shell chaqiruvlari, "
        "yutilgan xatolar. Tekshiruv dalili sifatida https://example.com skrinshotini ol, "
        "report.json yoz va oxirida VERDICT JSON bilan yakunla."
    ),
    "scout": (
        "https://example.com sahifasini och, haqiqiy brauzer skrinshotini ol va sahifa sarlavhasini ayt."
    ),
    "sculptor": (
        "3D kub modelini BUGUN QAYTADAN yarat va GLB sifatida saqla, so'ng 1280x720 render (PNG) chiqar. "
        "Eski fayllarga tayanma: natijani yangi nom bilan yoz (masalan cube_<task>.glb va render_<task>.png), "
        "aks holda dalil darvozasi eski faylni rad etadi. "
        "Yakunda aynan shu formatda yoz: VERDICT: {\"status\": \"PASS\", \"deliverables\": "
        "[{\"path\": \"<glb yo'li>\", \"kind\": \"model\"}, {\"path\": \"<png yo'li>\", \"kind\": \"render\"}]}"
    ),
    "sentinel": (
        "backend/ kodini xavfsizlik skaneridan o'tkaz (traversal, subprocess, maxfiy qiymatlar) "
        "va security_scan.json + report.json yoz."
    ),
    "voice": "Quyidagi matnni o'zbek tilida ovozga aylantir: 'Salom, bu Conduit sinov yozuvi.'",
    "editor": (
        "workspaces/editor/demo_clips/clip_red.mp4 va clip_blue.mp4 kliplarini crossfade bilan "
        "bitta videoga montaj qil va davomiyligini tekshir."
    ),
    "notion": "Notion uchun qisqa loyiha qoralamasi yoz (draft) va sahifa bloklarini tayyorla.",
    "slack": "Slack uchun qisqa reliz e'loni qoralamasini yoz.",
    "inst_blender": "Kub 3D modelini yarat va 1280x720 render chiqar.",
    "inst_figma": "Login sahifa uchun SVG dizayn yarat (2 frame, 30+ element).",
    "inst_image": "512x512 o'lchamda qizil doira PNG yarat.",
    "inst_video": "workspaces/editor/demo_clips/clip_red.mp4 va clip_blue.mp4 dan 3 soniyalik montaj video yarat (crossfade 0.5).",
    "inst_web": "https://example.com sahifasidan skrinshot ol va konsol xatolarini tekshir.",
    "superagent": (
        "Kichik MVP: example.com dan skrinshot olib, sahifa tuzilishi haqida qisqa xavfsizlik "
        "hisoboti yoz. Ishlaydigan dalillar bilan yakunla."
    ),
}

TIMEOUT = int(os.environ.get("BENCH_TIMEOUT", "1500"))


def read_token() -> str:
    if not TOKEN_FILE.is_file():
        raise SystemExit(f"token topilmadi: {TOKEN_FILE}")
    return TOKEN_FILE.read_text(encoding="utf-8").strip()


def api(path: str, payload: dict | None = None, token: str = "") -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        method="POST" if payload is not None else "GET",
        headers={"Content-Type": "application/json", "x-conduit-token": token},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def ensure_editor_clips() -> None:
    demo = WORKSPACES / "editor" / "demo_clips"
    demo.mkdir(parents=True, exist_ok=True)
    specs = [("clip_red.mp4", "red"), ("clip_blue.mp4", "blue")]
    for name, color in specs:
        path = demo / name
        if path.is_file() and path.stat().st_size > 1000:
            continue
        subprocess.run(
            [
                "ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c={color}:s=640x360:d=1:r=24",
                "-pix_fmt", "yuv420p", str(path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def submit_and_wait(agent: str, prompt: str, token: str) -> dict:
    row: dict = {"agent": agent, "prompt": prompt, "started": time.time()}
    try:
        created = api("/api/tasks", {"prompt": prompt, "target_agent": agent}, token)
        task_id = created.get("task_id") or created.get("id")
        row["task_id"] = task_id
        if not task_id:
            row["status"] = "SUBMIT_ERROR"
            row["evidence"] = json.dumps(created)[:400]
            return row
        deadline = time.time() + TIMEOUT
        while time.time() < deadline:
            time.sleep(10)
            try:
                task = api(f"/api/tasks/{task_id}", token=token).get("task", {})
            except urllib.error.URLError:
                continue
            status = task.get("status")
            if status in {"PASS", "FAIL", "BLOCKED", "NEEDS_INSPECTION", "INTERRUPTED"}:
                row["status"] = status
                row["duration"] = task.get("total_duration")
                row["step"] = task.get("current_step")
                evidence = task.get("evidence") or task.get("doer_output") or ""
                row["evidence"] = evidence[-600:]
                break
        else:
            row["status"] = "TIMEOUT"
        row["elapsed"] = round(time.time() - row["started"], 1)
        return row
    except Exception as exc:  # noqa: BLE001 - benchmark xatosini yozib qo'yamiz
        row["status"] = "ERROR"
        row["evidence"] = f"{type(exc).__name__}: {exc}"
        row["elapsed"] = round(time.time() - row["started"], 1)
        return row


def artifact_summary(agent: str, since: float) -> list[str]:
    root = WORKSPACES / agent
    if not root.is_dir():
        return []
    found: list[str] = []
    for path in sorted(root.rglob("*")):
        try:
            if path.is_file() and path.stat().st_mtime >= since - 5:
                found.append(f"{path.relative_to(WORKSPACES)} ({path.stat().st_size}b)")
        except OSError:
            continue
    return found[-8:]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agents", default="")
    parser.add_argument("--parallel", type=int, default=3)
    args = parser.parse_args()
    token = read_token()
    agents = [a.strip() for a in args.agents.split(",") if a.strip()] or list(PROMPTS)
    ensure_editor_clips()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = WORKSPACES / "bench" / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    results: list[dict] = []

    print(f"benchmark: {len(agents)} agent, parallel={args.parallel}, out={out_dir}", flush=True)

    def work(agent: str) -> None:
        print(f"  -> {agent}: yuborildi", flush=True)
        row = submit_and_wait(agent, PROMPTS[agent], token)
        row["artifacts"] = artifact_summary(agent, row["started"])
        with lock:
            results.append(row)
            print(f"  <- {agent}: {row['status']} ({row.get('elapsed')}s)", flush=True)
            (out_dir / "result.json").write_text(
                json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
            )

    with ThreadPoolExecutor(max_workers=max(1, args.parallel)) as pool:
        list(pool.map(work, agents))

    results.sort(key=lambda r: r["agent"])
    counts: dict[str, int] = {}
    for row in results:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    summary = {"stamp": stamp, "counts": counts, "results": results}
    (out_dir / "result.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# Subagent benchmark {stamp}",
        "",
        f"Jami: {len(results)} · " + " · ".join(f"{k}: {v}" for k, v in sorted(counts.items())),
        "",
        "| Agent | Holat | Vaqt | Qadam | Dalil (qisqa) |",
        "|---|---|---|---|---|",
    ]
    for row in results:
        ev = (row.get("evidence") or "").replace("|", "\\|").replace("\n", " ")[:120]
        lines.append(
            f"| {row['agent']} | {row['status']} | {row.get('elapsed', '')}s | {row.get('step', '')} | {ev} |"
        )
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("SUMMARY " + json.dumps(counts, ensure_ascii=False), flush=True)
    print(f"report: {out_dir / 'report.md'}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
