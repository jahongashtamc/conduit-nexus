"""Subagent sifat rubrikasi: o'lchanadigan minimal talablar.

Nima uchun: gate har bir agentdan artefakt talab qilardi, lekin talab kodi
ichiga qattiq yozilgan edi — agent bo'yicha o'lcham, davomiylik yoki poligon
chegarasini o'zgartirish uchun `evidence_gate.py` ni tahrirlash kerak bo'lardi.
Endi minimal chegaralar `subagents/<id>/rubric.json` da, kod esa ularni faqat
tekshiradi. Rubrika faqat talabni KUCHAYTIRADI: gate'dagi mavjud kind talabi
o'zgarmaydi, noto'g'ri yoki noma'lum kalit esa xato deb hisoblanadi (fail-closed).
"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, Iterable, List, Tuple

LOGGER = logging.getLogger("conduit.agent_rubric")

SUBAGENTS_DIR = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "subagents")
)

RUBRIC_VERSION = 1

# Gate'dagi mavjud artefakt turlari (evidence_gate.py:32-46).
KNOWN_KINDS = frozenset(
    {"image", "animation", "video", "render", "model", "draft", "blocks", "report", "audio"}
)

# Har bir agent uchun gate allaqachon talab qiladigan turlar. Rubrika bu
# ro'yxatni kengaytira olmaydi — faqat chegaralarni kuchaytiradi.
DEFAULT_KINDS: Dict[str, Tuple[str, ...]] = {
    "painter": ("image",),
    "inst_image": ("image",),
    "animator": ("animation",),
    "inst_video": ("animation",),
    "editor": ("video",),
    "notion": ("draft", "blocks"),
    "slack": ("draft",),
    "sentinel": ("report",),
    "inspector": ("report",),
    "code_reviewer": ("report",),
    "web_researcher": ("report",),
    "data_analyst": ("report",),
    "devops_engineer": ("report",),
    "qa_engineer": ("report",),
    "voice": ("audio",),
    "superagent": ("report",),
    "scout": ("render",),
    "designer": ("render",),
    "inst_figma": ("render",),
    "inst_web": ("render",),
    "sculptor": ("model", "render"),
    "inst_blender": ("model", "render"),
}

# Chegara kalitlari va ular tekshiradigan metrika nomi.
LIMIT_METRICS: Dict[str, str] = {
    "min_bytes": "size",
    "min_width": "width",
    "min_height": "height",
    "min_colors": "colors",
    "min_frames": "frames",
    "min_seconds": "duration",
    "min_chars": "chars",
    "min_triangles": "triangles",
}

MANIFEST_AGENTS = frozenset(DEFAULT_KINDS)

ALLOWED_TOP_KEYS = frozenset({"version", "require_manifest", "limits", "note"})


class RubricError(ValueError):
    """rubric.json noto'g'ri: gate fail-closed bo'lishi kerak."""


def _positive_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RubricError(f"{field} son bo'lishi shart, olindi: {type(value).__name__}")
    if value <= 0:
        raise RubricError(f"{field} musbat bo'lishi shart, olindi: {value}")
    return float(value)


def _load_limits(raw: Any) -> Dict[str, Dict[str, float]]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise RubricError("limits obyekt bo'lishi shart")
    limits: Dict[str, Dict[str, float]] = {}
    for kind, entries in raw.items():
        if kind not in KNOWN_KINDS:
            raise RubricError(f"noma'lum artefakt turi: {kind}")
        if not isinstance(entries, dict) or not entries:
            raise RubricError(f"{kind} chegaralari bo'sh obyekt bo'lishi shart")
        cleaned: Dict[str, float] = {}
        for name, value in entries.items():
            if name not in LIMIT_METRICS:
                raise RubricError(f"{kind}.{name} noma'lum chegara (ruxsat: {sorted(LIMIT_METRICS)})")
            cleaned[name] = _positive_number(value, f"{kind}.{name}")
        limits[kind] = cleaned
    return limits


def default_rubric(agent_id: str) -> Dict[str, Any]:
    """Kod ichidagi standart: fayl bo'lmasa ham gate ishlaydi."""
    clean = (agent_id or "").strip().lower()
    kinds = DEFAULT_KINDS.get(clean, ())
    return {
        "version": RUBRIC_VERSION,
        "require_manifest": clean in MANIFEST_AGENTS,
        "kinds": kinds,
        "limits": {},
        "source": "default",
        "agent": clean,
    }


def load(agent_id: str) -> Dict[str, Any]:
    """Agent rubrikasini qaytaradi. Xato bo'lsa `RubricError` ko'taradi."""
    rubric = default_rubric(agent_id)
    path = os.path.join(SUBAGENTS_DIR, rubric["agent"], "rubric.json")
    if not os.path.isfile(path):
        return rubric
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, ValueError) as exc:
        raise RubricError(f"rubric.json o'qilmadi: {exc}") from exc
    if not isinstance(raw, dict):
        raise RubricError("rubric.json ildizi obyekt bo'lishi shart")
    unknown = set(raw) - ALLOWED_TOP_KEYS
    if unknown:
        raise RubricError(f"noma'lum kalit(lar): {sorted(unknown)}")
    version = raw.get("version", RUBRIC_VERSION)
    if version != RUBRIC_VERSION:
        raise RubricError(f"qo'llab-quvvatlanmaydigan versiya: {version}")
    require_manifest = raw.get("require_manifest", True)
    if not isinstance(require_manifest, bool):
        raise RubricError("require_manifest mantiqiy qiymat bo'lishi shart")
    limits = _load_limits(raw.get("limits"))
    for kind in limits:
        if kind not in rubric["kinds"]:
            raise RubricError(
                f"{kind} chegarasi berilgan, lekin {rubric['agent']} bu turni talab qilmaydi"
            )
    rubric.update(
        require_manifest=require_manifest,
        limits=limits,
        source=os.path.relpath(path, os.path.dirname(SUBAGENTS_DIR)).replace("\\", "/"),
    )
    return rubric


KIND_ALIASES: Dict[str, Tuple[str, ...]] = {
    "image": ("image", "png", "jpg", "jpeg", "webp", "screenshot", "render", "painting", "rasm"),
    "render": ("render", "screenshot", "image", "png", "jpg", "jpeg", "skrinshot"),
    "animation": ("animation", "animatsiya", "gif", "mp4", "video"),
    "video": ("video", "mp4", "webm", "montaj"),
    "model": ("model", "glb", "gltf", "obj", "fbx", "stl"),
    "draft": ("draft", "markdown", "md", "qoralama"),
    "blocks": ("blocks", "json", "bloklar"),
    "report": ("report", "hisobot", "json", "md", "markdown"),
    "audio": ("audio", "wav", "mp3", "voice", "ovoz"),
}


def missing_manifest_kinds(manifest: Any, expected: Iterable[str]) -> Tuple[str, ...]:
    """Manifestda qaysi majburiy artefakt turlari yo'qligini qaytaradi."""
    seen = set()
    if isinstance(manifest, dict):
        for item in manifest.get("deliverables") or []:
            if not isinstance(item, dict):
                continue
            for value in (item.get("kind"), item.get("type")):
                kind = str(value or "").strip().lower()
                if kind:
                    seen.add(kind)
            path = str(item.get("path") or "").strip().lower()
            # "draft.md + blocks.json" kabi birikmalar ham hisobga olinadi.
            for single in [p for p in re.split(r"[+,]", path) if p.strip()] or [path]:
                ext = os.path.splitext(single.strip())[1].lstrip(".")
                if ext:
                    seen.add(ext)
    missing: List[str] = []
    for kind in expected:
        aliases = set(KIND_ALIASES.get(kind, (kind,)))
        if not (seen & aliases):
            missing.append(kind)
    return tuple(missing)
