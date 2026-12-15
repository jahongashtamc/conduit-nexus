"""Vazifa zanjiri (Pipeline).

Bir nechta agentni ketma-ket ishga tushiradi: har bir oldingi vazifaning
natijasi (evidence) keyingisiga kontekst bo'lib beriladi. Oldingi qadam
FAIL/BLOCKED bo'lsa zanjir to'xtaydi.

    POST /api/pipeline {"steps": [{"agent": "scout", "prompt": "..."}, ...]}
    GET  /api/pipeline/{id}
    GET  /api/pipelines

Ishga tushirish FastAPI event loop'ida bo'ladi: main.py
`run_pipeline_async(pid, execute_task_lifecycle)` ni asyncio.create_task bilan
chaqiradi — shunda WebSocket broadcast va semaphore'lar ishlaydi.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import sqlite3
import time
import uuid
from typing import Any, Awaitable, Callable, Dict, List, Optional

LOGGER = logging.getLogger("conduit.pipeline")

import database


def _connect() -> sqlite3.Connection:
    con = sqlite3.connect(database.DB_PATH, timeout=15)
    con.row_factory = sqlite3.Row
    return con


def init_pipeline_db() -> None:
    with _connect() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS pipelines (
                pipeline_id TEXT PRIMARY KEY,
                name TEXT,
                steps_json TEXT NOT NULL,
                current_step INTEGER DEFAULT 0,
                status TEXT DEFAULT 'running',
                task_ids TEXT DEFAULT '[]',
                created_at REAL,
                updated_at REAL
            )
            """
        )


# Video shablonlari: bitta maqsad -> N sahna (sculptor) -> montaj (editor).
#
# Nega shablon: foydalanuvchi "3 sahnali rolik" desa, har safar qo'lda 3 ta
# vazifa yaratish va kliplarni editor'ga uzatish kerak bo'lardi. Endi bu
# qadamlar bir joyda quriladi (testlanadi) va CLI `conduit video` orqali
# ishga tushadi.

VIDEO_SCENE_STYLES = (
    "kamera orbitasi, yorqin yorug'lik",
    "yaqin plan, kontrastli soyalar",
    "keng plan, yumshoq studiya yorug'ligi",
    "past burchak, kuchli yon yorug'lik",
    "yuqori burchak, minimal fon",
)


def build_video_steps(goal: str, scenes: int = 3, seconds: float = 2.0,
                      music: str = "", transition: str = "fade",
                      transition_seconds: float = 0.5) -> List[Dict[str, str]]:
    """Ko'p sahnali video uchun pipeline qadamlarini quradi.

    `goal` — mazmun ("qizil sport mashina"), `scenes` — nechta klip.
    Har bir klip uchun alohida sahna varianti beriladi (bir xil kadr chiqmasin),
    oxirgi qadam — editor montaji.
    """
    text = (goal or "").strip()
    if not text:
        raise ValueError("Video maqsadi bo'sh")
    try:
        scene_count = int(scenes)
    except (TypeError, ValueError):
        scene_count = 3
    scene_count = max(1, min(scene_count, 5))
    try:
        seconds_value = float(seconds)
    except (TypeError, ValueError):
        seconds_value = 2.0
    seconds_value = min(max(seconds_value, 0.5), 10.0)

    steps: List[Dict[str, str]] = []
    for index in range(scene_count):
        style = VIDEO_SCENE_STYLES[index % len(VIDEO_SCENE_STYLES)]
        steps.append({
            "agent": "sculptor",
            "prompt": (
                f"{seconds_value:g} soniyalik 3d video render qil: {text}. "
                f"Sahna {index + 1}/{scene_count} — {style}. "
                "Kamera orbitasi va kadrlar avtomatik qo'shiladi (blender_anim_scene)."
            ),
        })

    montage_prompt = [
        f"Oldingi {scene_count} ta klipni bitta videoga montaj qil: {text}.",
        f"O'tish: --transition {transition} --transition-seconds {transition_seconds:g}.",
    ]
    if music:
        montage_prompt.append(f"Musiqa: --music \"{music}\" --music-volume 0.3.")
    montage_prompt.append(
        "Klip yo'llari oldingi qadamlar dalilida berilgan; hammasini ishlat, "
        "natijada davomiylik, o'lcham va ovozni tekshir."
    )
    steps.append({"agent": "editor", "prompt": " ".join(montage_prompt)})
    return steps

def validate_steps(steps: Any) -> List[Dict[str, Any]]:
    if not isinstance(steps, list) or not steps:
        raise ValueError("Kamida bitta qadam kerak")
    clean: List[Dict[str, Any]] = []
    for s in steps:
        if not isinstance(s, dict) or not s.get("agent") or not s.get("prompt"):
            raise ValueError("Har qadamda 'agent' va 'prompt' bo'lishi shart")
        clean.append({"agent": str(s["agent"]).lower(), "prompt": str(s["prompt"])})
    return clean


def create_pipeline(steps: List[Dict[str, Any]], name: str = "") -> Dict[str, Any]:
    steps = validate_steps(steps)
    pid = f"pipe_{uuid.uuid4().hex[:8]}"
    init_pipeline_db()
    with _connect() as con:
        con.execute(
            "INSERT INTO pipelines (pipeline_id, name, steps_json, current_step, status, task_ids, created_at, updated_at) "
            "VALUES (?, ?, ?, 0, 'running', '[]', ?, ?)",
            (pid, name or f"{len(steps)} qadamli zanjir", json.dumps(steps, ensure_ascii=False), time.time(), time.time()),
        )
    return get_pipeline(pid)


def get_pipeline(pid: str) -> Optional[Dict[str, Any]]:
    init_pipeline_db()
    with _connect() as con:
        row = con.execute("SELECT * FROM pipelines WHERE pipeline_id = ?", (pid,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["steps"] = json.loads(d.pop("steps_json") or "[]")
    d["task_ids"] = json.loads(d.pop("task_ids") or "[]")
    return d


def list_pipelines(limit: int = 20) -> List[Dict[str, Any]]:
    init_pipeline_db()
    with _connect() as con:
        rows = [dict(r) for r in con.execute(
            "SELECT * FROM pipelines ORDER BY created_at DESC LIMIT ?", (limit,)
        )]
    for d in rows:
        d["steps"] = json.loads(d.pop("steps_json") or "[]")
        d["task_ids"] = json.loads(d.pop("task_ids") or "[]")
    return rows


# `_update()` dagi SQL ustun nomlari faqat shu ro'yxatdan olinadi: aks holda
# kalit nomi orqali SQL injection mumkin bo'lardi (statik skan ham shuni
# ko'rsatgan — backend/pipeline.py:103).
UPDATABLE_COLUMNS = frozenset({"name", "current_step", "status", "task_ids", "updated_at"})


def _update(pid: str, **fields: Any) -> None:
    unknown = set(fields) - UPDATABLE_COLUMNS
    if unknown:
        raise ValueError(f"Ruxsat etilmagan ustun(lar): {sorted(unknown)}")
    fields["updated_at"] = time.time()
    sets = ", ".join(f"{k} = ?" for k in fields)
    with _connect() as con:
        # nosec: ustun nomlari UPDATABLE_COLUMNS allowlist'idan o'tgan, qiymatlar parametrlangan.
        con.execute(f"UPDATE pipelines SET {sets} WHERE pipeline_id = ?", (*fields.values(), pid))


_PIPELINE_ARTIFACT_EXT = (
    ".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".gif", ".wav", ".mp3",
    ".png", ".jpg", ".json", ".md", ".glb", ".gltf",
)

# Windows (`C:\...`) va POSIX (`/...`) mutlaq yo'llar. Avval faqat drive harfi
# bilan boshlanadigan yo'l olinardi — Linux'da (CI) hech qanday artefakt
# topilmay, zanjir editor'ga bo'sh ro'yxat berardi
# (test_agent_video_chain, run 47836481573).
_ARTIFACT_PATH_RE = re.compile(r"(?:[A-Za-z]:[\\/]|/)[^\n\r|;\"'`]+")
_ARTIFACT_STRIP = " \t`\"'`()[]{}<>,.;:!"


def _collect_pipeline_artifacts(task_ids: List[str], limit: int = 12) -> List[str]:
    """Bajarilgan qadamlarning doer_output/evidence'idan mavjud fayl yo'llarini yig'adi.

    Har bir yo'l diskda haqiqatan bor bo'lishi shart (yo'q yo'l keyingi agentni
    chalg'itadi). Agent javobidagi backtick/markdown qo'shimchalari tozalanadi.
    """
    found: List[str] = []
    for task_id in task_ids:
        task = database.get_task(task_id) or {}
        text = f"{task.get('doer_output') or ''}\n{task.get('evidence') or ''}"
        for raw in _ARTIFACT_PATH_RE.findall(text):
            candidate = raw.strip().strip(_ARTIFACT_STRIP)
            if not candidate.lower().endswith(_PIPELINE_ARTIFACT_EXT):
                continue
            if candidate in found or not os.path.isfile(candidate):
                continue
            found.append(candidate)
            if len(found) >= limit:
                break
    return found


def _artifact_root(pipeline_id: str) -> str:
    """Zanjir artefaktlari uchun ildiz papka.

    Loyihaning haqiqiy `workspaces/` papkasi ishlatiladi. Avval DB joylashuvidan
    hisoblangan edi va nusxalar `backend/workspaces/` ichiga tushib qolardi.
    """
    try:
        import workspace_manager
        base = workspace_manager.WORKSPACES_ROOT
    except ImportError:
        base = os.path.join(os.path.dirname(database.DB_PATH), "..", "workspaces")
    return os.path.abspath(os.path.join(base, "_pipelines", pipeline_id))


def stabilize_artifacts(pipeline_id: str, paths: List[str]) -> List[str]:
    """Artefaktlarni zanjir uchun barqaror joyga nusxalaydi.

    Nega kerak: har yangi sculptor vazifasi o'z workspace'idagi eski fayllarni
    `history/` ga ko'chiradi (`archive_generated_artifacts`). Natijada 1-sahna
    klippi 2-sahna boshlanganda yo'qolib, editor uni topa olmasdi.
    `workspaces/_pipelines/<id>/` nusxalari hech qachon arxivlanmaydi.
    """
    if not paths:
        return []
    root = _artifact_root(pipeline_id)
    stable: List[str] = []
    for path in paths:
        try:
            os.makedirs(root, exist_ok=True)
            existing = sorted(os.listdir(root))
            target = os.path.join(root, f"{len(existing) + 1:02d}_{os.path.basename(path)}")
            if not os.path.isfile(target):
                shutil.copyfile(path, target)
            stable.append(target)
        except OSError as exc:
            LOGGER.warning("Artefakt nusxalanmadi (%s): %s", path, exc)
            stable.append(path)  # nusxa olinmasa, asl yo'l qoladi
    return stable


async def run_pipeline_async(
    pid: str,
    execute_task_lifecycle: Callable[[str, str, str], Awaitable[Any]],
    stop_event: Optional[Any] = None,
) -> Dict[str, Any]:
    """Zanjirni event loop ichida ketma-ket bajaradi.

    execute_task_lifecycle — main.py'dagi async funksiya (task_id, prompt, agent).
    """
    import asyncio

    pipe = get_pipeline(pid)
    if not pipe:
        raise ValueError("Zanjir topilmadi")
    steps = pipe["steps"]
    task_ids: List[str] = []
    # Har bir qadam tugagach artefaktlar darhol barqaror nusxaga olinadi:
    # keyingi sculptor o'z workspace'ini arxivlaganda ular yo'qolmasin.
    stable_artifacts: List[str] = []

    for idx, step in enumerate(steps):
        _update(pid, current_step=idx)
        agent = step["agent"]
        prompt = step["prompt"]

        # Oldingi qadam natijasi keyingisiga kontekst bo'ladi.
        if task_ids:
            prev = database.get_task(task_ids[-1]) or {}
            if (prev.get("status") or "").upper() in ("FAIL", "BLOCKED"):
                _update(pid, status=f"stopped_at_step_{idx}", task_ids=json.dumps(task_ids))
                return get_pipeline(pid)  # type: ignore[return-value]
            prev_ev = (prev.get("evidence") or "").strip()
            prev_out = (prev.get("doer_output") or "").strip()
            prev_bits = []
            if prev_ev:
                prev_bits.append(prev_ev[:300])
            if prev_out:
                # Artefakt yo'llari (masalan "Video: D:\\...\\render.mp4") dalil
                # matnidan uzunroq bo'ladi. Ular keyingi qadamga yetib bormasa,
                # editor montaj qiladigan kliplarni topa olmay FAIL bo'ladi.
                prev_bits.append(prev_out[-700:])
            if prev_bits:
                prompt = (
                    f"{prompt}\n\nOldingi qadam natijasi ({prev.get('target_agent')}): "
                    + " | ".join(prev_bits)
                )
            artifacts = _collect_pipeline_artifacts(task_ids[:-1])
            if stable_artifacts:
                prompt += (
                    "\n\nOldingi qadamlarning artefaktlari (barchasi mavjud):\n"
                    + "\n".join(f"- {path}" for path in stable_artifacts)
                )
            elif artifacts:
                prompt += (
                    "\n\nOldingi qadamlarning artefaktlari (barchasi mavjud):\n"
                    + "\n".join(f"- {path}" for path in stabilize_artifacts(pid, artifacts))
                )

        task_id = f"task_{uuid.uuid4().hex[:8]}"
        database.create_task(task_id, prompt[:60], prompt, agent, execution_mode="standard")
        database.add_log(task_id, "Pipeline", "INFO", f"Zanjir {pid}, qadam {idx + 1}/{len(steps)} ({agent})")

        try:
            await execute_task_lifecycle(task_id, prompt, agent)
        except Exception as exc:  # noqa: BLE001 - one failed step stops the chain
            database.add_log(task_id, "Pipeline", "ERROR", f"Qadam xatosi: {str(exc)[:200]}")
            _update(pid, status=f"error_at_step_{idx}", task_ids=json.dumps(task_ids + [task_id]))
            return get_pipeline(pid)  # type: ignore[return-value]

        task_ids.append(task_id)
        _update(pid, task_ids=json.dumps(task_ids))
        step_artifacts = _collect_pipeline_artifacts([task_id])
        if step_artifacts:
            for stale in stable_artifacts:
                if not os.path.isfile(stale):
                    stable_artifacts.remove(stale)
            stable_artifacts.extend(stabilize_artifacts(pid, step_artifacts))

    # Oxirgi qadam FAIL/BLOCKED bo'lsa zanjir "completed" emas — "failed".
    # Avval holat har doim "completed" edi va CLI muvaffaqiyatsiz montajni
    # muvaffaqiyat deb ko'rsatardi.
    if task_ids:
        last = database.get_task(task_ids[-1]) or {}
        if (last.get("status") or "").upper() in ("FAIL", "BLOCKED"):
            _update(pid, status="failed", task_ids=json.dumps(task_ids))
            return get_pipeline(pid)  # type: ignore[return-value]

    _update(pid, status="completed", task_ids=json.dumps(task_ids))
    return get_pipeline(pid)  # type: ignore[return-value]
