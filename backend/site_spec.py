"""Sayt kompozitsiyasi spetsifikatsiyasi (69-bo'lim, B1).

Muammo: sayt bitta qattiq `HTML_TEMPLATE` va preset tartib ustida qurilgan
edi — har brif bir xil tuzilma olardi. Yechim: har brif uchun
`design-spec.json` yoziladi (bloklar tartibi + theme + ritm), renderer esa
shu spec bo'yicha sahifani yig'adi.

Bu modul faqat spetsifikatsiyani yaratadi va QAT'IY tekshiradi; HTML
renderi `site_builder` da (mavjud blok builderlari qayta ishlatiladi).
"""
from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional, Tuple

SPEC_VERSION = 2

# Ruxsat etilgan blok turlari -> odam o'qiydigan nom (dizayn hujjati uchun).
BLOCK_TITLES = {
    "hero": "Hero",
    "stats": "Statistika",
    "features": "Imkoniyatlar",
    "showcase": "Ishlar / taomlar",
    "pricing": "Narxlar",
    "quote": "Mijoz fikri",
    "faq": "Savol-javob",
    "cta": "Chaqiruv",
    "contact": "Aloqa",
}

# Har blok turiga ruxsat etilgan vizual variantlar (default_spec orqali
# deterministik tanlanadi; dizayn spec orqali qoidab break qilinadi).
BLOCK_VARIANTS: Dict[str, Tuple[str, ...]] = {
    "features": ("split", "center", "editorial", "band"),
    "showcase": ("split", "editorial", "band"),
    "pricing": ("cards", "table", "list"),
}

# Har layout uchun standart tartib (LLM ishlamasa ham sayt quriladi).
BASE_ORDERS: Dict[str, List[str]] = {
    "classic": ["hero", "stats", "features", "showcase", "pricing", "quote", "faq", "cta", "contact"],
    "split": ["hero", "features", "stats", "showcase", "quote", "pricing", "faq", "cta", "contact"],
    "editorial": ["hero", "quote", "features", "showcase", "stats", "pricing", "faq", "cta", "contact"],
    "catalog": ["hero", "pricing", "showcase", "features", "stats", "quote", "faq", "cta", "contact"],
    "immersive": ["hero", "showcase", "features", "stats", "quote", "pricing", "faq", "cta", "contact"],
}

# Bir xil layout ichida ham tuzilma farq qilishi uchun muqobil tartiblar.
ORDER_VARIANTS: List[List[str]] = [
    ["hero", "stats", "features", "showcase", "pricing", "quote", "faq", "cta"],
    ["hero", "features", "showcase", "stats", "quote", "pricing", "faq", "cta"],
    ["hero", "quote", "features", "stats", "showcase", "pricing", "faq", "cta"],
    ["hero", "showcase", "stats", "features", "pricing", "quote", "faq", "cta"],
]

DENSITIES = ("compact", "regular", "airy")
RHYTHM = {"compact": 40, "regular": 56, "airy": 72}


def _hash(text: str) -> int:
    return sum(ord(ch) for ch in text.lower())


def _layout_variants(layout: str) -> List[List[str]]:
    """Layout ichidagi ruxsat etilgan tuzilma variantlari.

    Cheklovlar saqlanadi: katalogda `pricing` `features` dan oldin, editorialda
    `quote` `features` dan oldin (testlar va dizayn qoidasi).
    """
    if layout == "catalog":
        return [
            ["hero", "pricing", "showcase", "features", "stats", "quote", "faq", "cta"],
            ["hero", "pricing", "features", "showcase", "stats", "quote", "faq", "cta"],
            ["hero", "pricing", "showcase", "stats", "features", "quote", "faq", "cta"],
        ]
    if layout == "editorial":
        return [
            ["hero", "quote", "features", "showcase", "stats", "pricing", "faq", "cta"],
            ["hero", "quote", "stats", "features", "showcase", "pricing", "faq", "cta"],
            ["hero", "quote", "showcase", "features", "stats", "pricing", "faq", "cta"],
        ]
    if layout == "split":
        return [
            ["hero", "features", "stats", "showcase", "quote", "pricing", "faq", "cta"],
            ["hero", "stats", "features", "showcase", "pricing", "quote", "faq", "cta"],
            ["hero", "features", "showcase", "stats", "quote", "pricing", "faq", "cta"],
        ]
    if layout == "immersive":
        return [
            ["hero", "showcase", "features", "stats", "quote", "pricing", "faq", "cta"],
            ["hero", "showcase", "features", "quote", "stats", "pricing", "faq", "cta"],
            ["hero", "stats", "showcase", "features", "quote", "pricing", "faq", "cta"],
            ["hero", "showcase", "stats", "features", "quote", "pricing", "faq", "cta"],
        ]
    return [
        list(BASE_ORDERS["classic"])[:8],
        ["hero", "stats", "features", "pricing", "showcase", "quote", "faq", "cta"],
        ["hero", "features", "stats", "quote", "showcase", "pricing", "faq", "cta"],
    ]


def default_spec(brief: Dict[str, Any]) -> Dict[str, Any]:
    """Brifdan deterministik standart spetsifikatsiya."""
    key = f"{brief.get('brand', '')}|{brief.get('niche', '')}|{brief.get('layout', '')}"
    variants = _layout_variants(str(brief.get("layout") or "classic"))
    variant = variants[_hash(key) % len(variants)]
    # `brief["sections"]` faqat ixtiyoriy bloklar uchun bayroq beradi
    # (pricing/faq/showcase). Qolganlar har doim qoladi.
    flags = brief.get("sections") if isinstance(brief.get("sections"), dict) else {}
    order = [block for block in variant if flags.get(block, True)]
    if len(order) < 4:
        order = list(variant)
    density = DENSITIES[_hash(key + "d") % len(DENSITIES)]
    return {
        "version": SPEC_VERSION,
        "blocks": order,
        "theme": {
            "accent": (brief.get("theme") or {}).get("colors", {}).get("accent", ""),
            "density": density,
        },
        "rhythm": RHYTHM[density],
        # Flagship v2: arxetip, palitra kayfiyati, band ritmi, shrift jufti,
        # 3D sahna va interaktiv modullar — bitta spetsifikatsiyada.
        "archetype": str(brief.get("archetype") or ""),
        "palette_mood": str(brief.get("palette_mood") or "")[:120],
        "band_rhythm": str(brief.get("band_rhythm") or "alternate"),
        "font_pair": [str(name)[:60] for name in (brief.get("font_pair") or [])][:4],
        "scene_3d": str(brief.get("scene3d") or "")[:40],
        "interactive_modules": [str(name)[:40] for name in (brief.get("interactive_modules") or [])][:16],
        # Har blok turiga deterministik vizual variant (blok sifati).
        "block_variants": _default_block_variants(key, order, brief),
    }


def _default_block_variants(key: str, order: List[str], brief: Dict[str, Any]) -> Dict[str, str]:
    """Blok turi -> variant.

    67-bo'lim shartnomasi: features/showcase variantlari hero variantiga
    ergashadi (split→cards, center→feature-rows, editorial→feature-list,
    band→feature-band; showcase--stack/--strip mos ravishda). Pricing esa
    hash bo'yicha deterministik tanlanadi.
    """
    hero = str(brief.get("hero_variant") or "")
    if hero not in BLOCK_VARIANTS["features"]:
        hero = "split"
    variants: Dict[str, str] = {}
    for block in order:
        allowed = BLOCK_VARIANTS.get(block)
        if not allowed:
            continue
        if block == "features":
            variants[block] = hero
        elif block == "showcase":
            variants[block] = hero if hero in allowed else "split"
        else:
            variants[block] = allowed[_hash(key + block) % len(allowed)]
    return variants


def migrate_spec(spec: Any) -> Any:
    """v1 spetsifikatsiyani v2 ga ko'chiradi (eski saqlangan saytlar ochiladi)."""
    if not isinstance(spec, dict):
        return spec
    try:
        version = int(spec.get("version") or 1)
    except (TypeError, ValueError):
        version = 1
    if version >= SPEC_VERSION:
        return spec
    migrated = dict(spec)
    migrated["version"] = SPEC_VERSION
    migrated.setdefault("archetype", "")
    migrated.setdefault("palette_mood", "")
    migrated.setdefault("band_rhythm", "alternate")
    migrated.setdefault("font_pair", [])
    migrated.setdefault("scene_3d", "")
    migrated.setdefault("interactive_modules", [])
    return migrated


def validate_spec(spec: Any, brief: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Specni tekshiradi. Noto'g'ri bo'lsa `None` (chaqiruvchi zaxiraga o'tadi)."""
    if not isinstance(spec, dict):
        return None
    original_version = spec.get("version")
    spec = migrate_spec(spec)
    blocks = spec.get("blocks")
    if not isinstance(blocks, list) or not (4 <= len(blocks) <= 11):
        return None
    seen: List[str] = []
    for block in blocks:
        name = str(block).strip().lower()
        if name not in BLOCK_TITLES or name in seen:
            return None
        seen.append(name)
    if seen[0] != "hero" or "cta" not in seen:
        return None
    theme = spec.get("theme") if isinstance(spec.get("theme"), dict) else {}
    density = str(theme.get("density") or "regular")
    if density not in DENSITIES:
        density = "regular"
    accent = str(theme.get("accent") or "")
    if accent and not (accent.startswith("#") and len(accent) in (4, 7)):
        accent = ""
    band_rhythm = str(spec.get("band_rhythm") or "alternate")
    if band_rhythm not in ("alternate", "single"):
        band_rhythm = "alternate"
    font_pair = [str(name)[:60] for name in (spec.get("font_pair") or []) if isinstance(name, str)][:4]
    modules = [str(name)[:40] for name in (spec.get("interactive_modules") or []) if isinstance(name, str)][:16]
    block_variants: Dict[str, str] = {}
    raw_variants = spec.get("block_variants")
    if isinstance(raw_variants, dict):
        for block in seen:
            allowed = BLOCK_VARIANTS.get(block)
            if not allowed:
                continue  # variant yo'q bloklar kiritilmaydi (default_spec bilan bir xil)
            value = str(raw_variants.get(block) or "").strip()
            if value not in allowed:
                value = allowed[0]
            block_variants[block] = value
    return {
        "version": SPEC_VERSION,
        "blocks": seen,
        "theme": {"accent": accent, "density": density},
        "rhythm": RHYTHM[density],
        "archetype": str(spec.get("archetype") or "").strip().lower(),
        "palette_mood": str(spec.get("palette_mood") or "")[:120],
        "band_rhythm": band_rhythm,
        "font_pair": font_pair,
        "scene_3d": str(spec.get("scene_3d") or "")[:40],
        "interactive_modules": modules,
        "block_variants": block_variants,
    }


def build_prompt(goal: str, brief: Dict[str, Any]) -> str:
    types = ", ".join(sorted(BLOCK_TITLES))
    archetype = brief.get("archetype") or "legacy"
    return (
        "Sen veb-dizaynersan. Quyidagi brif uchun sahifa TUZILISHINI tanla.\n"
        f"Brif: {goal}\n"
        f"Brend: {brief.get('brand')}; soha: {brief.get('niche')}; uslub: {brief.get('layout')}; "
        f"arxetip: {archetype}; kayfiyat: {brief.get('palette_mood', '')}\n"
        f"Ruxsat etilgan bloklar: {types}.\n"
        "Qoidalar: birinchi blok albatta \"hero\", oxirgisi \"cta\"; 5-9 blok; "
        "takror yo'q; tanlangan bloklar mazmuniga mos bo'lsin (masalan narx bo'lsa pricing).\n"
        "Faqat JSON qaytar: {\"blocks\": [\"hero\", ...], \"density\": \"compact|regular|airy\"}\n"
        "Izoh, markdown yoki qo'shimcha matn yozma."
    )


def _extract_json(text: str) -> Optional[Dict[str, Any]]:
    # `site_copy.extract_json` bilan bir xil mantiq, lekin import tsiklisiz.
    start = text.find("{")
    while start != -1:
        depth = 0
        in_str = False
        escape = False
        for index in range(start, len(text)):
            ch = text[index]
            if in_str:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        payload = json.loads(text[start:index + 1])
                    except json.JSONDecodeError:
                        break
                    if isinstance(payload, dict):
                        return payload
                    break
        start = text.find("{", start + 1)
    return None


def build_spec(
    goal: str,
    brief: Dict[str, Any],
    runner: Optional[Callable[[str], str]] = None,
) -> Dict[str, Any]:
    """LLM (yoki zaxira) orqali spetsifikatsiya.

    `runner` berilmasa — deterministik standart tartib (oflayn testlar uchun).
    """
    fallback = default_spec(brief)
    if runner is None:
        return fallback
    try:
        raw = runner(build_prompt(goal, brief))
    except Exception as exc:  # noqa: BLE001 - tashqi CLI ishonchsiz
        print(f"[spec] LLM tuzilma olmadi ({type(exc).__name__}): standart tartib")
        return fallback
    payload = _extract_json(raw or "")
    if not payload:
        print("[spec] LLM JSON qaytarmadi: standart tartib")
        return fallback
    blocks = payload.get("blocks")
    density = str(payload.get("density") or "regular")
    spec = validate_spec({"blocks": blocks, "theme": {"density": density}}, brief)
    return spec or fallback
