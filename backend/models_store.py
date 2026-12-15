"""Model kutubxonasi: workspaces ichidagi GLB fayllarni indekslaydi (82-bo'lim).

Blender yoki tashqi ko'ruvchisiz: GLB sarlavhasidagi JSON chunk'dan
triangle/vertex sonini o'qiydi. Faqat o'qish — hech narsa yozmaydi.
"""
from __future__ import annotations

import json
import os
import struct
from typing import Any, Dict, List, Optional

WORKSPACES_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "workspaces")
)

GLB_MAGIC = 0x46546C67
CHUNK_JSON = 0x4E4F534A


def _read_glb_header(path: str) -> Dict[str, int]:
    """GLB dan triangles/vertices ni o'qiydi; buzuq faylda 0 qaytaradi."""
    try:
        with open(path, "rb") as handle:
            header = handle.read(12)
            if len(header) < 12:
                return {"triangles": 0, "vertices": 0}
            magic, _version, _total = struct.unpack("<III", header)
            if magic != GLB_MAGIC:
                return {"triangles": 0, "vertices": 0}
            chunk_header = handle.read(8)
            if len(chunk_header) < 8:
                return {"triangles": 0, "vertices": 0}
            length, chunk_type = struct.unpack("<II", chunk_header)
            if chunk_type != CHUNK_JSON:
                return {"triangles": 0, "vertices": 0}
            payload = handle.read(length)
        doc = json.loads(payload.decode("utf-8", errors="replace"))
    except (OSError, ValueError, struct.error):
        return {"triangles": 0, "vertices": 0}

    vertices = 0
    triangles = 0
    accessors = doc.get("accessors") or []
    for mesh in doc.get("meshes") or []:
        for primitive in mesh.get("primitives") or []:
            position = (primitive.get("attributes") or {}).get("POSITION")
            if isinstance(position, int) and 0 <= position < len(accessors):
                vertices += int(accessors[position].get("count") or 0)
            indices = primitive.get("indices")
            if isinstance(indices, int) and 0 <= indices < len(accessors):
                triangles += int(accessors[indices].get("count") or 0) // 3
    return {"triangles": triangles, "vertices": vertices}


def _safe_rel(rel_path: str) -> str:
    """Workspace ichidagi nisbiy yo'lni tekshiradi (traversal taqiqlanadi)."""
    text = (rel_path or "").replace("\\", "/").strip()
    if not text or text.startswith("/") or ":" in text:
        raise ValueError("yo'l noto'g'ri")
    parts = [part for part in text.split("/") if part]
    if any(part in ("..", ".") for part in parts):
        raise ValueError("yo'lda '..' ruxsat etilmagan")
    full = os.path.realpath(os.path.join(WORKSPACES_ROOT, *parts))
    root = os.path.realpath(WORKSPACES_ROOT)
    if os.path.commonpath([root, full]) != root:
        raise ValueError("workspace tashqarisida")
    return full


def list_models(root: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
    """Barcha GLB modellari (yangi birinchi)."""
    base = os.path.realpath(root or WORKSPACES_ROOT)
    if not os.path.isdir(base):
        return []
    found: List[Dict[str, Any]] = []
    for current, _dirs, files in os.walk(base):
        for name in files:
            if not name.lower().endswith(".glb"):
                continue
            full = os.path.join(current, name)
            try:
                stat = os.stat(full)
            except OSError:
                continue
            rel = os.path.relpath(full, base).replace("\\", "/")
            metrics = _read_glb_header(full)
            if metrics["triangles"] <= 0:
                # Buzuq/bo'sh GLB (masalan uzilgan eksport) indeksga tushmaydi:
                # foydalanuvchi yuklab oladigan ro'yxatda yaroqsiz fayl turmasin.
                continue
            found.append(
                {
                    "path": rel,
                    "agent": rel.split("/", 1)[0] if "/" in rel else "",
                    "name": name,
                    "bytes": stat.st_size,
                    "mtime": int(stat.st_mtime),
                    "triangles": metrics["triangles"],
                    "vertices": metrics["vertices"],
                }
            )
    found.sort(key=lambda item: item["mtime"], reverse=True)
    return found[:limit]


def get_model(rel_path: str, root: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Bitta model haqida ma'lumot; topilmasa `None`."""
    full = _safe_rel(rel_path)
    if not os.path.isfile(full) or not full.lower().endswith(".glb"):
        return None
    metrics = _read_glb_header(full)
    return {
        "path": rel_path.replace("\\", "/"),
        "bytes": os.path.getsize(full),
        "triangles": metrics["triangles"],
        "vertices": metrics["vertices"],
    }


def models_root() -> str:
    return WORKSPACES_ROOT


def resolve_model_path(rel_path: str) -> str:
    """Xavfsiz yo'lni to'liq yo'lga aylantiradi (API uchun)."""
    return _safe_rel(rel_path)
