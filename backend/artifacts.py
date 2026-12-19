"""Artefakt galereyasi API yordamchisi.

workspaces/<agent>/ ichidagi yaratilgan fayllarni (PNG, MP4, GIF, JSON...)
topib, UI galereyasi uchun xavfsiz ro'yxat qaytaradi. Fayl mazmuni faqat
workspace ichidan o'qiladi (path traversal himoyasi).
"""

from __future__ import annotations

import os
from typing import Any, Dict, List

import workspace_manager
import security

ARTIFACT_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".webm", ".json", ".md", ".py"}
MEDIA_MIME = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".webp": "image/webp", ".mp4": "video/mp4",
    ".webm": "video/webm",
}


def list_artifacts(limit: int = 200) -> List[Dict[str, Any]]:
    """Barcha subagent workspace'laridagi artefaktlar, eng yangilari birinchi."""
    root = workspace_manager.WORKSPACES_ROOT
    items: List[Dict[str, Any]] = []
    if not os.path.isdir(root):
        return items
    for agent in sorted(os.listdir(root)):
        agent_dir = os.path.join(root, agent)
        if not os.path.isdir(agent_dir):
            continue
        for dirpath, _dirs, files in os.walk(agent_dir):
            # Framelarni yig'ish papkalari (render oraliq fayllari) tashlab yuboriladi.
            if os.path.basename(dirpath).startswith("_"):
                continue
            for fname in files:
                ext = os.path.splitext(fname)[1].lower()
                if ext not in ARTIFACT_EXTS:
                    continue
                full = os.path.join(dirpath, fname)
                try:
                    stat = os.stat(full)
                except OSError:
                    continue
                rel = os.path.relpath(full, root).replace("\\", "/")
                items.append({
                    "agent": agent,
                    "file": fname,
                    "path": rel,
                    "ext": ext,
                    "kind": "media" if ext in MEDIA_MIME else "text",
                    "mime": MEDIA_MIME.get(ext, "text/plain"),
                    "bytes": stat.st_size,
                    "modified": stat.st_mtime,
                })
    items.sort(key=lambda x: -x["modified"])
    return items[:limit]


def safe_artifact_path(rel_path: str) -> str:
    """workspaces/ ichidagi faylning to'liq yo'lini xavfsiz qaytaradi.

    `abspath` yetarli emas edi: simvolik havola/junction orqali workspace
    tashqarisiga chiqish mumkin. Endi `security.safe_join` (realpath +
    commonpath) ishlatiladi.
    """
    root = os.path.abspath(workspace_manager.WORKSPACES_ROOT)
    try:
        full = security.safe_join(root, rel_path)
    except ValueError as exc:
        raise ValueError("Workspace tashqarisidagi yo'l rad etildi") from exc
    if not os.path.isfile(full):
        raise FileNotFoundError("Fayl topilmadi")
    return full


# ---------------------------------------------------------------------------
# 93.2: bitta vazifaning artefaktlari (ResultDock: 3D model + render)
# ---------------------------------------------------------------------------

TASK_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
TASK_MODEL_EXTS = {".glb"}


def task_artifacts(task_id: str) -> Dict[str, List[Dict[str, Any]]]:
    """`workspaces/<agent>/{tasks,evidence}/<task_id>/` dagi fayllarni guruhlaydi.

    Qaytaradi: `{"images": [...], "models": [...], "files": [...]}` — har bir
    element `{path, name, bytes, ext}`; `path` `workspaces/` ga nisbatan
    (ya'ni `/api/artifacts/file?path=` va `/api/models/file?path=` ga to'g'ridan
    to'g'ri mos). `task_id` faqat harf/raqam/`_`/`-` bo'lishi shart.
    """
    clean = (task_id or "").strip()
    if not clean or not all(ch.isalnum() or ch in ("_", "-") for ch in clean):
        raise ValueError("task_id noto'g'ri")
    root = os.path.abspath(workspace_manager.WORKSPACES_ROOT)
    groups: Dict[str, List[Dict[str, Any]]] = {"images": [], "models": [], "files": []}
    if not os.path.isdir(root):
        return groups
    for agent in sorted(os.listdir(root)):
        if agent.startswith("_"):
            continue
        agent_dir = os.path.join(root, agent)
        if not os.path.isdir(agent_dir):
            continue
        for bucket in ("tasks", "evidence"):
            folder = os.path.join(agent_dir, bucket, clean)
            if not os.path.isdir(folder):
                continue
            for dirpath, _dirs, files in os.walk(folder):
                if os.path.basename(dirpath).startswith("_"):
                    continue
                for fname in files:
                    full = os.path.join(dirpath, fname)
                    try:
                        size = os.path.getsize(full)
                    except OSError:
                        continue
                    rel = os.path.relpath(full, root).replace("\\", "/")
                    ext = os.path.splitext(fname)[1].lower()
                    entry = {"path": rel, "name": fname, "bytes": size, "ext": ext}
                    if ext in TASK_IMAGE_EXTS:
                        groups["images"].append(entry)
                    elif ext in TASK_MODEL_EXTS:
                        groups["models"].append(entry)
                    else:
                        groups["files"].append(entry)
    # Render rasmlari birinchi (`render.png`, `render_three_quarter.png`, ...).
    groups["images"].sort(key=lambda e: (0 if e["name"].lower().startswith("render") else 1, e["name"]))
    groups["models"].sort(key=lambda e: (0 if e["name"].lower() == "model.glb" else 1, e["name"]))
    groups["files"].sort(key=lambda e: e["name"])
    return groups
