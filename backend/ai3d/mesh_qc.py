"""GLB mesh sifat nazorati — Conduit muhitida, torch/trimesh kerak emas.

Nega alohida modul: AI 3D (TripoSR va h.k.) chiqishi ishonchsiz bo'lishi mumkin —
bo'sh mesh, NaN koordinatalar, 0 uchburchak, haddan tashqari katta fayl. Bu modul
GLB konteynerini o'zi o'qiydi (12 baytlik sarlavha + JSON/BIN chunklar) va
`validate()` orqali aniq sabab bilan rad etadi.

O'lchov birliklari: `triangles`, `vertices`, `materials`, `textures`, `bbox`, `parts` (mesh soni).
"""
from __future__ import annotations

import json
import os
import struct
from typing import Any, Dict, List, Optional, Tuple

GLB_MAGIC = b"glTF"
JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942
MAX_HEADER_BYTES = 1 << 20  # 1 MB JSON chunkdan katta bo'lsa — shubhali fayl

#: Sanoat amaliyoti: 200 dan kam uchburchak "model" sifatida foydasiz.
MIN_TRIANGLES = 200
#: 80 MB dan katta GLB brauzerda sekin ochiladi (sayt embed uchun chegara).
MAX_BYTES = 80 * 1024 * 1024


class MeshError(ValueError):
    """GLB o'qilmadi yoki shartga mos emas."""


def _read_chunks(path: str) -> Tuple[Dict[str, Any], int]:
    """(gltf_json, bin_uzunligi) qaytaradi. Buzuq faylda `MeshError`."""
    try:
        size = os.path.getsize(path)
    except OSError as exc:
        raise MeshError(f"fayl o'qilmadi: {exc}") from exc
    if size < 20:
        raise MeshError(f"fayl juda kichik: {size} B")
    with open(path, "rb") as handle:
        head = handle.read(12)
        if len(head) < 12 or head[:4] != GLB_MAGIC:
            raise MeshError("GLB sarlavhasi yo'q (glTF magic topilmadi)")
        _version, declared = struct.unpack("<II", head[4:12])
        if declared != size:
            raise MeshError(f"sarlavhadagi uzunlik {declared} B, fayl {size} B — fayl uzilgan")
        document: Optional[Dict[str, Any]] = None
        bin_length = 0
        offset = 12
        while offset + 8 <= size:
            handle.seek(offset)
            chunk_head = handle.read(8)
            if len(chunk_head) < 8:
                break
            length, kind = struct.unpack("<II", chunk_head)
            if length <= 0 or offset + 8 + length > size:
                raise MeshError(f"chunk chegaradan chiqdi (offset={offset}, length={length})")
            if kind == JSON_CHUNK:
                if length > MAX_HEADER_BYTES:
                    raise MeshError(f"JSON chunk juda katta: {length} B")
                handle.seek(offset + 8)
                raw = handle.read(length)
                try:
                    document = json.loads(raw.decode("utf-8", "replace").rstrip("\x00 "))
                except ValueError as exc:
                    raise MeshError(f"JSON chunk o'qilmadi: {exc}") from exc
            elif kind == BIN_CHUNK:
                bin_length += length
            offset += 8 + length
    if not isinstance(document, dict):
        raise MeshError("glTF JSON chunk topilmadi")
    return document, bin_length


def _accessor_triangles(accessors: List[Any], index: Any) -> Optional[int]:
    """Accessor `count` -> uchburchak soni. Indeks yaroqsiz bo'lsa `None`.

    `None` chaqiruvchiga "bu yo'l bilan hisoblab bo'lmadi, keyingisini sinang" deydi —
    buzuq accessor butun meshni rad etish uchun sabab emas (POSITION'dan hisoblanadi).
    """
    if not isinstance(index, int) or not (0 <= index < len(accessors)):
        return None
    try:
        return int(accessors[index].get("count") or 0) // 3
    except (TypeError, ValueError):
        return None


def _triangles(document: Dict[str, Any]) -> int:
    total = 0
    accessors = document.get("accessors") or []
    for mesh in document.get("meshes") or []:
        for primitive in mesh.get("primitives") or []:
            counted = _accessor_triangles(accessors, primitive.get("indices"))
            if counted is not None:
                total += counted
                continue
            position = (primitive.get("attributes") or {}).get("POSITION")
            counted = _accessor_triangles(accessors, position)
            if counted is not None:
                total += counted
    return total


def _vertices(document: Dict[str, Any]) -> int:
    total = 0
    accessors = document.get("accessors") or []
    for mesh in document.get("meshes") or []:
        for primitive in mesh.get("primitives") or []:
            position = (primitive.get("attributes") or {}).get("POSITION")
            if isinstance(position, int) and 0 <= position < len(accessors):
                try:
                    total += int(accessors[position].get("count") or 0)
                except (TypeError, ValueError):
                    continue
    return total


def _bbox(document: Dict[str, Any]) -> Optional[List[float]]:
    """POSITION accessorlarining `min`/`max` idan umumiy chegara (6 son)."""
    accessors = document.get("accessors") or []
    low: Optional[List[float]] = None
    high: Optional[List[float]] = None
    for mesh in document.get("meshes") or []:
        for primitive in mesh.get("primitives") or []:
            position = (primitive.get("attributes") or {}).get("POSITION")
            if not isinstance(position, int) or not (0 <= position < len(accessors)):
                continue
            accessor = accessors[position] or {}
            amin, amax = accessor.get("min"), accessor.get("max")
            if not (isinstance(amin, list) and isinstance(amax, list) and len(amin) == 3 and len(amax) == 3):
                continue
            try:
                amin = [float(v) for v in amin]
                amax = [float(v) for v in amax]
            except (TypeError, ValueError):
                continue
            low = amin if low is None else [min(a, b) for a, b in zip(low, amin)]
            high = amax if high is None else [max(a, b) for a, b in zip(high, amax)]
    if low is None or high is None:
        return None
    return low + high


def inspect(path: str) -> Dict[str, Any]:
    """GLB haqida o'lchangan faktlar. Buzuq faylda `MeshError`."""
    document, bin_length = _read_chunks(path)
    triangles = _triangles(document)
    vertices = _vertices(document)
    materials = len(document.get("materials") or [])
    parts = len(document.get("meshes") or [])
    textures = len(document.get("textures") or [])
    images = len(document.get("images") or [])
    colored = 0
    for mesh in document.get("meshes") or []:
        for primitive in mesh.get("primitives") or []:
            attributes = primitive.get("attributes") or {}
            if "COLOR_0" in attributes:
                colored += 1
    bbox = _bbox(document)
    dims: Optional[List[float]] = None
    nan_bbox = False
    if bbox:
        dims = [round(bbox[3 + index] - bbox[index], 6) for index in range(3)]
        nan_bbox = any(value != value or value in (float("inf"), float("-inf")) for value in bbox)
    return {
        "path": path,
        "bytes": os.path.getsize(path),
        "bin_bytes": bin_length,
        "triangles": triangles,
        "vertices": vertices,
        "materials": materials,
        "parts": parts,
        "textures": textures,
        "images": images,
        "colored_primitives": colored,
        "has_material": bool(materials or colored),
        "bbox": bbox,
        "dimensions": dims,
        "degenerate_bbox": bool(dims and max(dims) <= 0.0),
        "nan_bbox": nan_bbox,
        "generator": str((document.get("asset") or {}).get("generator") or ""),
    }


def validate(
    path: str,
    min_triangles: int = MIN_TRIANGLES,
    max_bytes: int = MAX_BYTES,
) -> Tuple[bool, List[str], Dict[str, Any]]:
    """(ok, sabablar, o'lchovlar). `ok=False` bo'lsa sabablar ro'yxati bo'sh emas."""
    reasons: List[str] = []
    try:
        info = inspect(path)
    except MeshError as exc:
        return False, [str(exc)], {}
    if info["bytes"] > max_bytes:
        reasons.append(f"fayl juda katta: {info['bytes']} B > {max_bytes} B")
    if info["triangles"] < min_triangles:
        reasons.append(f"uchburchak kam: {info['triangles']} < {min_triangles}")
    if info["vertices"] <= 0:
        reasons.append("vertex yo'q")
    if info["nan_bbox"]:
        reasons.append("chegara (bbox) NaN/Inf")
    if info["degenerate_bbox"]:
        reasons.append("model o'lchami 0 — bo'sh geometriya")
    return (not reasons), reasons, info
