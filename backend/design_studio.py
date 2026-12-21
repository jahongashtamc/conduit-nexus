"""92.8: Dizayn studiyasi — HTML/CSS mockup (SVG o'rniga).

Maqsad matnidan ekran tanlaydi (`login`, `dashboard`, `landing`, `pricing`),
dizayn tokenlarini yasaydi va real matnli, 12 ustunli grid'li HTML/CSS
mockup qaytaradi. `build_mockup()` uni `mockup.html` sifatida yozadi va
Playwright (headless, `--disable-gpu`) orqali 1600x1000 PNG render qiladi.

Muhim qoidalar:
- Oflayn: tashqi CDN yo'q; shriftlar `backend/assets/fonts/*.woff2` dan
  base64 data-URI sifatida HTML ichiga o'raladi (mockup yakka faylda ishlaydi).
- Playwright yo'q yoki render yiqilsa — `render_ok: False` qaytadi, xato
  ko'tarilmaydi (chaqiruvchi SVG zaxirasiga tushadi).
- Placeholder matn yo'q: barcha yozuvlar mazmunli o'zbekcha UI matni.
"""
from __future__ import annotations

import base64
import concurrent.futures
import html
import json
import logging
import os
import re
import string
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

LOGGER = logging.getLogger("conduit.design_studio")

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(BACKEND_DIR, "assets", "fonts")

CANVAS_WIDTH = 1600
CANVAS_HEIGHT = 1000
GRID_COLUMNS = 12

# Standart palitra — maqsad matnida rang aytilmagan bo'lsa.
DEFAULT_PALETTE: Dict[str, str] = {
    "bg": "#F6F5F2",
    "surface": "#FFFFFF",
    "ink": "#14161A",
    "muted": "#5B616B",
    "line": "rgba(20,22,26,0.10)",
    "accent": "#1F3A6E",
    "accent2": "#A46B3E",
}

DARK_PALETTE: Dict[str, str] = {
    "bg": "#0E1014",
    "surface": "#161A21",
    "ink": "#EDF0F5",
    "muted": "#9BA4B4",
    "line": "rgba(255,255,255,0.10)",
    "accent": "#6D8DFF",
    "accent2": "#C99A6B",
}

# Placeholder/bo'sh matn belgilari — mockupda bo'lmasligi shart.
PLACEHOLDER_WORDS: Tuple[str, ...] = (
    "lorem ipsum", "lorem", "placeholder", "todo", "fixme", "tbd",
    "namuna matn", "matn kiriting", "sarlavha matni", "xxx",
)

DEFAULT_BRAND = "Nexus"
_GENERIC_WORDS = frozenset({
    "login", "kirish", "sign", "auth", "sahifa", "sahifasi", "dizayn", "dizayni",
    "dashboard", "panel", "landing", "page", "pricing", "narxlar", "mockup", "ui",
    "ux", "yarat", "qil", "qiling", "uchun", "sayt", "sayti", "mobil", "ekran",
    "ilova", "web", "veb", "admin", "bosh", "asosiy", "yangi", "loyiha",
    # Umumiy toifalar — brend emas.
    "saas", "crm", "erp", "startup", "kompaniya", "brend", "biznes", "mahsulot",
    "xizmat", "dastur", "tizim", "platforma", "kafe", "restoran", "dokon", "do'kon",
})

_SCREEN_WORDS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("login", ("login", "kirish", "sign in", "signin", "auth", "parol", "hisobga kirish")),
    ("pricing", ("pricing", "tarif", "tariflar", "obuna", "planlar", "narxlar", "narx sahifa")),
    ("dashboard", ("dashboard", "panel", "statistika", "analitika", "monitoring", "admin")),
    # Flagship v2: qo'shimcha ekranlar (legacy landing'dan oldin, lekin
    # yuqoridagi 3 ekran bilan to'qnashmaydigan kalit so'zlar bilan).
    ("catalog", ("katalog", "catalog", "mahsulotlar ro'yxati", "kolleksiya", "shop page", "do'kon sahifasi")),
    ("booking", ("booking", "bron qilish", "bronlash", "band qilish", "rezerv", "mehmonxona", "sayohat", "travel", "trip")),
    ("checkout", ("checkout", "savat", "to'lov sahifasi", "buyurtmani yakunlash", "cart page")),
    ("analytics", ("analytics", "tahlil", "hisobot paneli", "grafiklar", "kpi", "savdo tahlili")),
    ("portfolio", ("portfolio", "case study", "agentlik ishlari", "loyihalar to'plami", "ishlarim")),
    ("landing", ("landing", "sayt", "bosh sahifa", "promo", "sotuv", "hero")),
)

_DARK_WORDS = ("to'q fon", "qora fon", "dark", "tungi", "qorong'i", "to'q mavzu")


# ---------------------------------------------------------------------------
# 1. Maqsad matnini o'qish: ekran, brend, palitra
# ---------------------------------------------------------------------------


def detect_screen(goal: str) -> str:
    """Maqsad matnidan ekran turini aniqlaydi (default — landing)."""
    low = (goal or "").lower()
    for screen, words in _SCREEN_WORDS:
        if any(word in low for word in words):
            return screen
    return "landing"


def detect_brand(goal: str) -> str:
    """Maqsaddagi brend nomi (topilmasa standart `Nexus`)."""
    text = (goal or "").strip()
    if not text:
        return DEFAULT_BRAND
    # Qo'shtirnoq/guillemet ichidagi nom ("Bahor" kabi). Oddiy apostrof
    # so'z ichida (to'q, bo'lish) qo'shtirnoq deb hisoblanmaydi.
    match = re.search(r"[\"«“]([^\"»”]{2,30})[\"»”]", text)
    if match:
        name = match.group(1).strip()
        if name and name.lower() not in _GENERIC_WORDS:
            return name
    match = re.search(r"(?<![A-Za-z])'([^']{2,30})'(?![A-Za-z])", text)
    if match:
        name = match.group(1).strip()
        if name and name.lower() not in _GENERIC_WORDS:
            return name
    match = re.search(
        r"([A-Za-z][\w'’\-]*(?:\s+[A-Za-z][\w'’\-]*){0,2})\s+(?:uchun|nomli|nomlangan|brandi|brendi)\b",
        text,
    )
    if match:
        name = match.group(1).strip()
        if name and name.lower() not in _GENERIC_WORDS:
            return name[:40]
    match = re.search(
        r"([A-Z][\w'’\-]*(?:\s+[A-Z][\w'’\-]*){0,2})\s+(?:login|dashboard|landing|pricing|sayti|sayt)\b",
        text,
    )
    if match:
        name = match.group(1).strip()
        if name and name.lower() not in _GENERIC_WORDS:
            return name[:40]
    return DEFAULT_BRAND


def _rgb(hex_color: str) -> Tuple[int, int, int]:
    value = (hex_color or "").strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        return (128, 128, 128)
    try:
        return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
    except ValueError:
        return (128, 128, 128)


def _luminance(hex_color: str) -> float:
    channels = []
    for part in _rgb(hex_color):
        value = part / 255
        channels.append(value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4)
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _ink_on(hex_color: str) -> str:
    """Aksent rang ustidagi o'qiladigan matn rangi — kontrasti yuqori variant."""
    white = _contrast_ratio("#FFFFFF", hex_color)
    dark = _contrast_ratio("#0B1220", hex_color)
    return "#FFFFFF" if white >= dark else "#0B1220"


def _mix_hex(first: str, second: str, ratio: float) -> str:
    a, b = _rgb(first), _rgb(second)
    mixed = tuple(a[i] * (1 - ratio) + b[i] * ratio for i in range(3))
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(c))) for c in mixed)


def build_palette(goal: str) -> Dict[str, str]:
    """Maqsad matnidan palitra: ranglar aytilsa — ulardan, aks holda standart."""
    text = goal or ""
    low = text.lower()
    colors: List[str] = []
    explicit_bg: Optional[str] = None
    color_words: Tuple[str, ...] = (
        "ko'k", "yashil", "qizil", "sariq", "pushti", "binafsha", "moviy", "zangori",
        "to'q sariq", "apelsin", "oq", "qora", "kulrang",
    )
    try:
        import app_adapter  # noqa: PLC0415 - ixtiyoriy, faqat rang ajratish uchun

        mapping = getattr(app_adapter, "_VISUAL_COLORS", None)
        if isinstance(mapping, dict) and mapping:
            color_words = tuple(mapping.keys())
        parsed = app_adapter.parse_visual_spec(text)
        # parse_visual_spec rang aytilmaganda ham standart "#2563EB" qaytaradi —
        # matnda rang belgisi (so'z yoki HEX) bo'lmasa uni hisobga olmaymiz,
        # aks holda standart palitramizning sokin aksenti yo'qoladi.
        mentions_color = any(word in low for word in color_words) or bool(
            re.search(r"#[0-9a-fA-F]{6}\b", text)
        )
        if mentions_color:
            for value in parsed.get("colors") or []:
                if isinstance(value, str) and value.startswith("#"):
                    upper = value.upper()
                    if upper not in colors:
                        colors.append(upper)
        mentions_bg = any(word in low for word in (" fon", "fon:", "background")) or any(
            word in low for word in _DARK_WORDS
        )
        if mentions_bg and isinstance(parsed.get("background"), str):
            explicit_bg = str(parsed["background"]).upper()
    except Exception as exc:  # noqa: BLE001 - palitra ajratilmasa standart qoladi
        LOGGER.debug("parse_visual_spec palitrasi olinmadi: %s: %s", type(exc).__name__, exc)
    explicit: List[str] = []
    for match in re.finditer(r"#[0-9a-fA-F]{6}\b", text):
        value = match.group(0).upper()
        if value not in explicit:
            explicit.append(value)
    # Qo'lda yozilgan HEX rang matndagi rang so'zlaridan ustun turadi.
    colors = explicit + [c for c in colors if c not in explicit]

    dark = bool(explicit_bg and _luminance(explicit_bg) < 0.25) or any(
        word in low for word in _DARK_WORDS
    )
    # Flagship v2: arxetip palitrasi (site_archetypes bilan 1:1 sinxron).
    # Faqat matnda rang/fon/to'q so'zlari BO'LMASA qo'llanadi — eski testlar
    # va foydalanuvchining aniq rang talabi ustun turadi.
    if not colors and not dark and not explicit_bg:
        try:
            import site_archetypes  # noqa: PLC0415

            archetype = site_archetypes.detect_archetype(text, "")
            spec = site_archetypes.get(archetype) if archetype else {}
            theme = spec.get("theme") or {}
            src = theme.get("colors") or {}
            if archetype and src:
                fonts = list(theme.get("fonts") or ["Sora", "Inter"])
                accent = src.get("accent", DEFAULT_PALETTE["accent"])
                return {
                    "bg": src.get("bg", DEFAULT_PALETTE["bg"]),
                    "surface": src.get("surface", DEFAULT_PALETTE["surface"]),
                    "ink": src.get("ink", DEFAULT_PALETTE["ink"]),
                    "muted": src.get("muted", DEFAULT_PALETTE["muted"]),
                    "line": src.get("line", DEFAULT_PALETTE["line"]),
                    "accent": accent,
                    "accent2": src.get("accent2", DEFAULT_PALETTE["accent2"]),
                    "accent_ink": src.get("accent_ink") or _ink_on(accent),
                    "archetype": archetype,
                    "font_display": fonts[0] if fonts else "Sora",
                    "font_body": fonts[1] if len(fonts) > 1 else "Inter",
                }
        except Exception as exc:  # noqa: BLE001 - arxetip moduli bo'lmasa standart palitra
            LOGGER.debug("arxetip palitra olinmadi: %s", exc)
    if not colors and not dark:
        return dict(DEFAULT_PALETTE)

    base = dict(DARK_PALETTE if dark else DEFAULT_PALETTE)
    if explicit_bg:
        base["bg"] = explicit_bg
        if dark:
            base["surface"] = _mix_hex(explicit_bg, "#FFFFFF", 0.07)
            base["line"] = "rgba(255,255,255,0.12)"
        else:
            base["surface"] = _mix_hex(explicit_bg, "#FFFFFF", 0.72)
    # Tanlangan ranglar: birinchisi aksent, ikkinchisi yordamchi aksent.
    accents = [c for c in colors if c != base["bg"]]
    if accents:
        base["accent"] = accents[0]
        if len(accents) > 1:
            base["accent2"] = accents[1]
        elif base["accent"] == base["accent2"]:
            base["accent2"] = _mix_hex(base["accent"], base["bg"], 0.35)
    base["accent_ink"] = _ink_on(base["accent"])
    return base


def design_tokens(palette: Dict[str, str], width: int = CANVAS_WIDTH,
                  height: int = CANVAS_HEIGHT) -> Dict[str, Any]:
    """Dizayn tokenlari (spec/evidence uchun mashinada o'qiladigan).

    Flagship v2: arxetip palitrasi bo'lsa `site_archetypes.token_schema`
    bilan bir xil sxema (colors, typography, radius, elevation, spacing,
    band_rhythm, bands) sinxron qaytadi; eski kalitlar saqlanadi.
    """
    archetype = str(palette.get("archetype") or "")
    display_family = str(palette.get("font_display") or "Sora")
    body_family = str(palette.get("font_body") or "Inter")
    radius_value = 14
    elevation: Dict[str, str] = {
        "sm": "0 1px 2px rgba(0,0,0,0.06)",
        "md": "0 10px 24px -14px rgba(0,0,0,0.28)",
        "lg": "0 24px 48px -24px rgba(0,0,0,0.35)",
    }
    bands: Dict[str, str] = {}
    mood = ""
    if archetype:
        try:
            import site_archetypes  # noqa: PLC0415

            schema = site_archetypes.token_schema(archetype)
            if schema:
                mood = str(schema.get("palette_mood") or schema.get("mood") or "")
                if isinstance(schema.get("elevation"), dict):
                    elevation = dict(schema["elevation"])
                if isinstance(schema.get("bands"), dict):
                    bands = dict(schema["bands"])
                raw_radius = str(schema.get("radius") or "14px")
                match = re.search(r"\d+", raw_radius)
                if match:
                    radius_value = int(match.group(0))
        except Exception as exc:  # noqa: BLE001
            LOGGER.debug("arxetip token sxemasi olinmadi: %s", exc)
    tokens: Dict[str, Any] = {
        "colors": {key: palette[key] for key in ("bg", "surface", "ink", "muted", "accent", "accent2")},
        "spacing": {"xs": 4, "sm": 8, "md": 16, "lg": 24, "xl": 32, "2xl": 48},
        "radius": {"sm": 8, "md": 12, "lg": radius_value, "xl": 20, "pill": 999},
        "typography": {
            "display": {"family": display_family, "size": 52, "weight": 600, "line_height": 1.06},
            "h1": {"family": display_family, "size": 44, "weight": 600, "line_height": 1.1},
            "h2": {"family": display_family, "size": 34, "weight": 600, "line_height": 1.15},
            "body": {"family": body_family, "size": 15, "weight": 400, "line_height": 1.55},
            "caption": {"family": body_family, "size": 13, "weight": 500, "line_height": 1.4},
        },
        "elevation": elevation,
        "band_rhythm": "alternate",
        "bands": bands,
        "archetype": archetype,
        "palette_mood": mood,
        "grid": {
            "columns": GRID_COLUMNS,
            "gutter": 24,
            "margin": 32,
            "canvas": [width, height],
        },
    }
    return tokens


# ---------------------------------------------------------------------------
# 2. Uslublar (CSS) — tokenlar string.Template orqali qo'yiladi
# ---------------------------------------------------------------------------

_FONT_SPECS: Tuple[Tuple[str, str], ...] = (
    ("Sora", "sora.woff2"),
    ("Inter", "inter.woff2"),
)

_FONT_CACHE: Dict[str, str] = {}


def _font_faces_css() -> str:
    """Mahalliy WOFF2 larni base64 data-URI qilib CSS ga o'raydi (yakka fayl)."""
    if "css" in _FONT_CACHE:
        return _FONT_CACHE["css"]
    faces: List[str] = []
    for family, name in _FONT_SPECS:
        path = os.path.join(FONTS_DIR, name)
        if not os.path.isfile(path):
            continue
        raw = open(path, "rb").read()
        encoded = base64.b64encode(raw).decode("ascii")
        faces.append(
            "@font-face{font-family:\"%s\";src:url(data:font/woff2;base64,%s) format(\"woff2\");"
            "font-weight:400 700;font-style:normal;font-display:swap;}" % (family, encoded)
        )
    _FONT_CACHE["css"] = "\n".join(faces)
    return _FONT_CACHE["css"]


# Dizayn tili v2 (92.8b): xotirjam, redaksion — kichik radius, yupqa chiziqlar,
# soyasiz tekis yuzalar, bitta aksent + bronza yordamchi, qat'iy tipografik shkala.
_BASE_CSS = string.Template(r"""
$font_faces
:root{
  --bg:$bg; --surface:$surface; --ink:$ink; --muted:$muted; --line:$line;
  --accent:$accent; --accent-ink:$accent_ink; --accent-2:$accent2;
  --pos:#1B7F4D; --neg:#B42318;
  --radius:14px; --radius-sm:8px;
  --soft:color-mix(in srgb,var(--accent) 8%,var(--surface));
  --soft-2:color-mix(in srgb,var(--accent-2) 10%,var(--surface));
  --font-display:"Sora",system-ui,"Segoe UI",sans-serif;
  --font-body:"Inter",system-ui,"Segoe UI",sans-serif;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;width:1600px;height:1000px;overflow:hidden;background:var(--bg);color:var(--ink);
  font-family:var(--font-body);font-size:15px;line-height:1.55;-webkit-font-smoothing:antialiased}
h1,h2,h3{margin:0;font-family:var(--font-display);font-weight:600;letter-spacing:-.02em;line-height:1.1}
h1{font-size:44px}
h2{font-size:34px}
h3{font-size:18px;letter-spacing:-.01em}
p{margin:0}
ul{margin:0;padding:0;list-style:none}
svg{display:block}
.cols{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px}
.eyebrow{display:inline-flex;align-items:center;gap:10px;font-size:11px;font-weight:700;letter-spacing:.14em;
  text-transform:uppercase;color:var(--muted)}
.eyebrow::before{content:"";width:18px;height:1px;background:currentColor}
.muted{color:var(--muted)}
.lede{color:var(--muted);font-size:17px;line-height:1.6}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:48px;padding:0 22px;
  border-radius:var(--radius-sm);font:600 14px var(--font-body);border:1px solid transparent;white-space:nowrap}
.btn-primary{background:var(--accent);color:var(--accent-ink)}
.btn-ghost{background:var(--surface);border-color:var(--line);color:var(--ink)}
.btn-sm{height:40px;padding:0 16px;font-size:13px}
.btn-block{width:100%}
.link{color:var(--accent);font-weight:600;font-size:13px;text-decoration:none}
.land-nav{height:76px;display:flex;align-items:center;justify-content:space-between;flex:none;border-bottom:1px solid var(--line)}
.land-nav nav{display:flex;gap:30px;font-size:14px;font-weight:500;color:var(--muted)}
.land-nav nav b{color:var(--ink);font-weight:600}
.land-nav .acts{display:flex;align-items:center;gap:18px}
.mark{display:grid;place-items:center;width:30px;height:30px;border-radius:7px;background:var(--accent);
  color:var(--accent-ink);font:600 14px var(--font-display)}
.brand{display:flex;align-items:center;gap:10px;font:600 17px var(--font-display);letter-spacing:-.01em}
.grad{color:var(--accent)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
""")

_LOGIN_CSS = r"""
.login{padding:24px;height:1000px;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px;background:var(--bg)}
.login-hero{grid-column:span 7;border-radius:var(--radius);padding:52px 56px 44px;display:flex;flex-direction:column;
  justify-content:space-between;background:var(--ink);color:var(--bg)}
.login-hero .brand{color:inherit}
.login-hero .mark{background:var(--bg);color:var(--ink)}
.login-hero .eyebrow{color:inherit;opacity:.62}
.login-pitch{max-width:600px}
.login-pitch h1{margin:20px 0 18px;font-size:46px;line-height:1.08;letter-spacing:-.03em}
.login-pitch .lede{color:inherit;opacity:.76;font-size:16px;max-width:480px}
.benefits{display:grid;margin-top:34px;border-top:1px solid color-mix(in srgb,var(--bg) 16%,transparent)}
.benefits li{display:flex;align-items:baseline;gap:18px;padding:13px 0;
  border-bottom:1px solid color-mix(in srgb,var(--bg) 16%,transparent);font-size:14.5px;font-weight:500}
.benefits .num{font:600 11px var(--font-display);letter-spacing:.08em;opacity:.55;flex:none;min-width:22px}
.login-stats{display:flex;gap:56px;padding-top:22px;border-top:1px solid color-mix(in srgb,var(--bg) 16%,transparent)}
.login-stats strong{display:block;font:600 28px var(--font-display);letter-spacing:-.025em;line-height:1.1}
.login-stats span{display:block;margin-top:4px;font-size:12px;opacity:.62}
.login-side{grid-column:span 5;position:relative;display:flex;flex-direction:column;justify-content:center;padding:0 88px}
.auth-help{position:absolute;top:46px;right:64px;font-size:12.5px;color:var(--muted)}
.auth-card{display:block}
.auth-card h2{font-size:30px;margin:14px 0 8px;letter-spacing:-.025em}
.auth-card > .muted{font-size:14px}
.field{margin-top:20px}
.field-label{display:flex;justify-content:space-between;align-items:center;font-size:12.5px;font-weight:600;
  color:var(--ink);margin-bottom:7px}
.input{display:flex;align-items:center;gap:10px;height:48px;padding:0 14px;border-radius:var(--radius-sm);
  border:1px solid color-mix(in srgb,var(--ink) 18%,transparent);background:var(--surface);color:var(--ink);font-size:14.5px}
.input svg{flex:none;color:var(--muted)}
.input .grow{flex:1}
.input .dots{letter-spacing:.2em;font-size:16px}
.auth-row{display:flex;justify-content:space-between;align-items:center;margin:16px 0 22px;font-size:13px}
.check{display:inline-flex;align-items:center;gap:9px;color:var(--muted)}
.check i{display:grid;place-items:center;width:18px;height:18px;border-radius:5px;background:var(--accent);
  color:var(--accent-ink);font-style:normal}
.divider{display:flex;align-items:center;gap:12px;margin:20px 0;color:var(--muted);font-size:12px}
.divider::before,.divider::after{content:"";flex:1;height:1px;background:var(--line)}
.auth-alt{margin-top:20px;text-align:center;color:var(--muted);font-size:13px}
.g-mark{font:700 15px var(--font-display);color:var(--ink);line-height:1}
.secure{display:flex;align-items:center;justify-content:center;gap:7px;margin-top:18px;font-size:12.5px;color:var(--muted)}
"""

_DASHBOARD_CSS = r"""
.dash{display:grid;grid-template-columns:248px 1fr;height:1000px;background:var(--bg)}
.side{padding:22px 14px 18px;border-right:1px solid var(--line);display:flex;flex-direction:column;gap:22px;
  background:var(--surface)}
.side .brand{padding:0 8px}
.nav{display:grid;gap:2px}
.nav-label{font-size:10.5px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);
  padding:16px 10px 6px}
.nav a{display:flex;align-items:center;gap:11px;height:38px;padding:0 10px;border-radius:7px;color:var(--muted);
  font-weight:500;font-size:14px;text-decoration:none}
.nav a.active{background:var(--soft);color:var(--ink);font-weight:600}
.nav a.active svg{color:var(--accent)}
.nav a .dot{margin-left:auto;font-size:11px;font-weight:600;color:var(--muted);border:1px solid var(--line);
  border-radius:5px;padding:1px 6px;font-variant-numeric:tabular-nums}
.nav a.active .dot{border-color:color-mix(in srgb,var(--accent) 30%,transparent);color:var(--accent)}
.side-foot{margin-top:auto}
.side-user{display:flex;align-items:center;gap:10px;padding:14px 8px 2px;border-top:1px solid var(--line)}
.avatar{display:grid;place-items:center;width:32px;height:32px;border-radius:50%;background:var(--soft-2);
  color:var(--accent-2);font:600 11px var(--font-display);flex:none}
.side-user strong{display:block;font-size:13px;font-weight:600}
.side-user span{font-size:12px;color:var(--muted)}
.dash-main{padding:22px 32px 20px;display:flex;flex-direction:column;gap:14px;min-width:0}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:20px;padding-bottom:16px;
  border-bottom:1px solid var(--line)}
.topbar h1{font-size:26px;letter-spacing:-.02em}
.topbar .sub{color:var(--muted);font-size:12.5px;margin-top:5px}
.top-actions{display:flex;align-items:center;gap:10px}
.search{display:flex;align-items:center;gap:9px;height:40px;padding:0 14px;border-radius:var(--radius-sm);
  border:1px solid var(--line);background:var(--surface);color:var(--muted);font-size:13px;width:270px}
.icon-btn{display:grid;place-items:center;width:40px;height:40px;border-radius:var(--radius-sm);
  border:1px solid var(--line);background:var(--surface);color:var(--muted)}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.kpi{padding:18px 18px 16px;border-radius:12px;background:var(--surface);border:1px solid var(--line)}
.kpi .k-top{display:flex;justify-content:space-between;align-items:center;color:var(--muted);font-size:12px;
  font-weight:600;letter-spacing:.02em}
.kpi .k-icon{color:var(--muted)}
.kpi strong{display:block;font:600 26px var(--font-display);letter-spacing:-.025em;margin:12px 0 8px;
  font-variant-numeric:tabular-nums}
.delta{font-size:12px;font-weight:700;font-variant-numeric:tabular-nums}
.delta.pos{color:var(--pos)}
.delta.neg{color:var(--neg)}
.kpi .k-note{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--muted)}
.charts{display:grid;grid-template-columns:1.6fr 1fr;gap:14px}
.panel{padding:20px 22px;border-radius:12px;background:var(--surface);border:1px solid var(--line)}
.panel-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:14px}
.panel-head h3{font-size:16px;letter-spacing:-.01em}
.unit{font:500 12px var(--font-body);color:var(--muted);margin-left:8px}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:7px;overflow:hidden;font-size:12px;
  font-weight:600;color:var(--muted)}
.seg span{padding:5px 12px}
.seg .on{background:var(--ink);color:var(--bg)}
.legend{display:flex;gap:14px;font-size:12px;color:var(--muted);font-weight:500}
.legend i{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:6px}
.chart-row{display:flex;gap:10px}
.y-axis{display:flex;flex-direction:column;justify-content:space-between;font-size:10.5px;color:var(--muted);
  padding:0 0 21px;text-align:right;font-variant-numeric:tabular-nums;width:28px;flex:none}
.bars{flex:1;display:flex;align-items:flex-end;gap:10px;height:200px;padding-top:6px;
  background:repeating-linear-gradient(to top,var(--line) 0 1px,transparent 1px calc(100% / 4))}
.bar-group{flex:1;display:flex;flex-direction:column;align-items:center;gap:8px;height:100%;justify-content:flex-end}
.bar-pair{display:flex;align-items:flex-end;gap:4px;height:100%;width:100%;justify-content:center}
.bar{width:12px;border-radius:2px 2px 0 0;background:var(--accent)}
.bar.old{background:color-mix(in srgb,var(--accent) 26%,var(--surface))}
.bar-group span{font-size:10.5px;color:var(--muted);font-weight:500}
.donut-wrap{display:flex;align-items:center;gap:22px}
.donut{position:relative;width:148px;height:148px;border-radius:50%;flex:none;
  background:conic-gradient(var(--accent) 0 46%,var(--accent-2) 46% 74%,#8C9AB3 74% 92%,color-mix(in srgb,var(--ink) 10%,var(--surface)) 92% 100%)}
.donut::after{content:"";position:absolute;inset:22px;border-radius:50%;background:var(--surface)}
.donut b{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;z-index:1;
  font:600 24px var(--font-display);letter-spacing:-.02em}
.donut b span{font:600 11px var(--font-body);color:var(--muted);letter-spacing:.01em;margin-top:2px}
.donut-legend{display:grid;gap:11px;flex:1}
.donut-legend li{display:flex;align-items:center;gap:9px;font-size:13.5px;color:var(--muted)}
.donut-legend i{width:8px;height:8px;border-radius:2px;flex:none}
.donut-legend strong{margin-left:auto;font-weight:600;color:var(--ink);font-variant-numeric:tabular-nums}
.table{width:100%;border-collapse:collapse}
.table th{text-align:left;font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);
  font-weight:700;padding:0 8px 10px;border-bottom:1px solid var(--line)}
.table th.num,.table td.amt{text-align:right}
.table td{padding:11px 8px;border-bottom:1px solid var(--line);font-size:13.5px}
.table tbody tr:last-child td{border-bottom:none}
.table td:first-child{color:var(--muted);font-weight:500;font-variant-numeric:tabular-nums}
.table .amt{font-weight:600;font-variant-numeric:tabular-nums}
.st{display:inline-flex;align-items:center;gap:7px;font-size:12.5px;font-weight:600;white-space:nowrap}
.st::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor;flex:none}
.st.ok{color:var(--pos)}
.st.wait{color:#9A6700}
.st.road{color:#1F4FA8}
"""

_LANDING_CSS = r"""
.land{height:1000px;display:flex;flex-direction:column;padding:0 64px;background:var(--bg)}
.land-hero{flex:1;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px;align-items:center;
  padding:30px 0 34px}
.land-copy{grid-column:span 7;padding-right:36px}
.land-copy h1{font-size:52px;line-height:1.06;letter-spacing:-.03em;margin:20px 0 20px}
.land-copy .lede{max-width:500px;font-size:17px}
.land-actions{display:flex;gap:12px;margin-top:30px}
.proof{display:flex;align-items:center;gap:12px;margin-top:26px;padding-top:20px;border-top:1px solid var(--line);
  max-width:480px;color:var(--muted);font-size:13px}
.avatars{display:flex}
.avatars .avatar{width:28px;height:28px;margin-left:-8px;border:2px solid var(--bg);font-size:10px}
.avatars .avatar:first-child{margin-left:0}
.proof b{color:var(--ink);font-weight:600}
.land-visual{grid-column:span 5}
.app-shot{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:18px}
.app-top{display:flex;align-items:center;gap:5px;margin-bottom:14px;padding-bottom:12px;border-bottom:1px solid var(--line)}
.app-top i{width:7px;height:7px;border-radius:2px;background:color-mix(in srgb,var(--ink) 16%,var(--surface))}
.app-top span{margin-left:auto;font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);
  font-weight:700}
.app-kpis{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:12px}
.app-kpi{padding:12px 14px;border:1px solid var(--line);border-radius:8px;background:var(--bg)}
.app-kpi span{font-size:11px;color:var(--muted);font-weight:600}
.app-kpi strong{display:block;font:600 20px var(--font-display);letter-spacing:-.02em;margin-top:3px}
.app-chart{display:flex;align-items:flex-end;gap:8px;height:148px;padding:6px 2px 0;border-bottom:1px solid var(--line)}
.app-chart i{flex:1;border-radius:2px 2px 0 0;background:var(--accent)}
.app-chart i.mut{background:color-mix(in srgb,var(--accent) 22%,var(--surface))}
.float-chip{display:inline-flex;align-items:center;gap:8px;margin-top:12px;padding:8px 12px;border-radius:8px;
  background:var(--surface);border:1px solid var(--line);font-size:12px;font-weight:600}
.float-chip i{color:var(--accent)}
.land-feats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border-top:1px solid var(--line);
  border-bottom:1px solid var(--line)}
.feat{padding:24px 30px 26px;border-left:1px solid var(--line)}
.feat:first-child{border-left:none;padding-left:0}
.feat:last-child{padding-right:0}
.feat .ic{color:var(--accent);margin-bottom:12px}
.feat h3{font-size:17px;margin-bottom:6px}
.feat p{color:var(--muted);font-size:13.5px;line-height:1.6;max-width:310px}
.land-cta{height:92px;border-radius:12px;margin:26px 0 18px;display:flex;align-items:center;justify-content:space-between;
  padding:0 38px;background:var(--ink);color:var(--bg)}
.land-foot{display:flex;align-items:center;gap:22px;padding-bottom:24px;font-size:12.5px;color:var(--muted)}
.land-foot span:first-child{margin-right:auto}
.land-cta h2{font-size:26px;letter-spacing:-.02em}
"""

_PRICING_CSS = r"""
.price{height:1000px;display:flex;flex-direction:column;padding:0 64px;background:var(--bg)}
.price-head{text-align:center;padding:32px 0 26px;display:flex;flex-direction:column;align-items:center;gap:12px}
.price-head h2{font-size:40px;letter-spacing:-.03em}
.price-head .lede{max-width:540px;font-size:16px}
.toggle{display:inline-flex;border:1px solid var(--line);border-radius:var(--radius-sm);background:var(--surface);
  overflow:hidden;font-size:13px;font-weight:600;margin-top:4px}
.toggle span{height:38px;display:inline-flex;align-items:center;gap:7px;padding:0 18px;color:var(--muted)}
.toggle .on{background:var(--ink);color:var(--bg)}
.toggle b{font-size:11px;font-weight:700;opacity:.8}
.plans{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;align-items:stretch;flex:1}
.plan{position:relative;display:flex;flex-direction:column;padding:26px 26px 26px;border-radius:12px;
  background:var(--surface);border:1px solid var(--line)}
.plan.featured{border-color:var(--accent);box-shadow:inset 0 3px 0 0 var(--accent)}
.plan .tag{position:absolute;top:29px;right:26px;font-size:10.5px;font-weight:700;letter-spacing:.12em;
  text-transform:uppercase;color:var(--accent)}
.plan h3{font-size:19px}
.plan .who{color:var(--muted);font-size:13.5px;margin-top:5px}
.price-line{display:flex;align-items:flex-end;gap:7px;margin:22px 0 3px}
.price-line strong{font:600 42px var(--font-display);letter-spacing:-.035em;line-height:1;
  font-variant-numeric:tabular-nums}
.price-line span{color:var(--muted);font-size:14px;padding-bottom:7px}
.plan .bill{font-size:12.5px;color:var(--muted)}
.plan ul{display:grid;margin:20px 0 22px;font-size:14px;border-top:1px solid var(--line)}
.plan li{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid var(--line)}
.plan li i{color:var(--accent);flex:none;display:grid;place-items:center}
.plan .btn{margin-top:auto}
.price-foot{height:78px;display:flex;align-items:center;justify-content:center;gap:26px;color:var(--muted);
  font-size:13.5px;border-top:1px solid var(--line);margin-top:22px}
.price-foot b{color:var(--ink);font-weight:600}
"""


# ---------------------------------------------------------------------------
# 3. Ekranlar (HTML bo'laklari)
# ---------------------------------------------------------------------------

ICON_CHECK = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>'
ICON_ARROW = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="m13 6 6 6-6 6"/></svg>'
ICON_MAIL = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m3.5 7.5 8.5 5.5 8.5-5.5"/></svg>'
ICON_LOCK = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>'
ICON_SHIELD = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6l-7-3Z"/></svg>'
ICON_BELL = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M6 16V11a6 6 0 1 1 12 0v5l2 2H4l2-2Z"/><path d="M10 20a2 2 0 0 0 4 0"/></svg>'
ICON_SEARCH = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'

_NAV_ICONS = {
    "panel": '<path d="M4 13h7V4H4zM13 20h7v-9h-7zM13 9h7V4h-7zM4 20h7v-4H4z"/>',
    "orders": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    "clients": '<circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0"/><path d="M16 5.5a3 3 0 0 1 0 5"/><path d="M17.5 20a5.5 5.5 0 0 0-2-4.2"/>',
    "products": '<path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z"/><path d="M12 12 4 7.5M12 12l8-4.5M12 12v9"/>',
    "reports": '<path d="M4 20V10M10 20V4M16 20v-7M2 20h20"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M19 12a7 7 0 0 0-.1-1.2l2-1.5-2-3.4-2.3.9A7 7 0 0 0 15 5.6L14.7 3h-4L10.4 5.6a7 7 0 0 0-1.6 1.2l-2.3-.9-2 3.4 2 1.5a7 7 0 0 0 0 2.4l-2 1.5 2 3.4 2.3-.9a7 7 0 0 0 1.6 1.2L10.7 21h4l.3-2.6a7 7 0 0 0 1.6-1.2l2.3.9 2-3.4-2-1.5c.06-.4.1-.8.1-1.2Z"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 4 2c-.8.6-1.5 1-1.5 2"/><path d="M12 17h.01"/>',
}


def _nav_icon(name: str, size: int = 17) -> str:
    body = _NAV_ICONS.get(name, _NAV_ICONS["panel"])
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


def _esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def _brand_mark(brand: str) -> str:
    letter = (brand or "N")[:1].upper()
    return f'<span class="mark" aria-hidden="true">{_esc(letter)}</span>'


def _screen_login(brand: str) -> str:
    return f"""
<div class="screen login" data-screen="login">
  <section class="login-hero">
    <header class="brand">{_brand_mark(brand)}<span>{_esc(brand)}</span></header>
    <div class="login-pitch">
      <p class="eyebrow">Xush kelibsiz</p>
      <h1>Ishingizni bir joyda jamlang, tartibda saqlang</h1>
      <p class="lede">Buyurtmalar, mijozlar va hisobotlar — bitta panelda. Kuniga 30 daqiqa vaqtingizni tejaydi.</p>
      <ul class="benefits">
        <li><span class="num">01</span>Real vaqtda buyurtmalar va mijozlar kuzatuvi</li>
        <li><span class="num">02</span>Hisobotlar avtomatik yig'iladi — qo'lda sanash yo'q</li>
        <li><span class="num">03</span>Jamoaga 2 daqiqada qo'shilasiz, karta talab qilinmaydi</li>
      </ul>
    </div>
    <div class="login-stats">
      <div><strong>12 000+</strong><span>Faol jamoa</span></div>
      <div><strong>99.98%</strong><span>Ishlash vaqti</span></div>
      <div><strong>4.8/5</strong><span>Foydalanuvchi bahosi</span></div>
    </div>
  </section>
  <section class="login-side">
    <p class="auth-help">Yordam kerakmi? <a class="link" href="#">Bog'lanish</a></p>
    <form class="auth-card" aria-label="Kirish formasi">
      <p class="eyebrow">Kirish</p>
      <h2>Hisobingizga kiring</h2>
      <p class="muted">Email va parolingizni kiriting — panel ochiladi.</p>
      <div class="field">
        <div class="field-label"><span>Email</span></div>
        <div class="input">{ICON_MAIL}<span class="grow">sardor@kapitan.uz</span></div>
      </div>
      <div class="field">
        <div class="field-label"><span>Parol</span></div>
        <div class="input">{ICON_LOCK}<span class="grow dots">••••••••••</span><a class="link" href="#">Ko'rsatish</a></div>
      </div>
      <div class="auth-row">
        <span class="check"><i>{ICON_CHECK}</i>Meni eslab qol</span>
        <a class="link" href="#">Parolni unutdingizmi?</a>
      </div>
      <button class="btn btn-primary btn-block" type="submit">Kirish {ICON_ARROW}</button>
      <div class="divider">yoki</div>
      <button class="btn btn-ghost btn-block" type="button"><span class="g-mark" aria-hidden="true">G</span>Google bilan davom etish</button>
      <p class="auth-alt">Hisobingiz yo'qmi? <a class="link" href="#">Ro'yxatdan o'ting</a></p>
    </form>
    <p class="secure">{ICON_SHIELD} Bank darajasidagi shifrlash · ikki bosqichli himoya mavjud</p>
  </section>
</div>
"""


_DASH_BARS = (
    (42, 34), (48, 40), (55, 46), (63, 50), (58, 52), (72, 60),
    (66, 57), (78, 64), (84, 70), (80, 72), (92, 78), (100, 84),
)
_DASH_MONTHS = ("Yan", "Fev", "Mar", "Apr", "May", "Iyn", "Iyl", "Avg", "Sen", "Okt", "Noy", "Dek")


def _dashboard_bars() -> str:
    groups = []
    for index, (current, previous) in enumerate(_DASH_BARS):
        month = _DASH_MONTHS[index]
        groups.append(
            f'<div class="bar-group"><div class="bar-pair">'
            f'<i class="bar old" style="height:{previous}%"></i>'
            f'<i class="bar" style="height:{current}%"></i>'
            f'</div><span>{month}</span></div>'
        )
    return "".join(groups)


def _screen_dashboard(brand: str) -> str:
    nav_items = (
        ("panel", "Bosh panel", "active", ""),
        ("orders", "Buyurtmalar", "", "12"),
        ("clients", "Mijozlar", "", ""),
        ("products", "Mahsulotlar", "", ""),
        ("reports", "Hisobotlar", "", ""),
    )
    nav_html = "".join(
        f'<a class="{cls}" href="#"><span>{_nav_icon(icon)}</span>{_esc(label)}'
        + (f'<span class="dot">{_esc(badge)}</span>' if badge else "")
        + "</a>"
        for icon, label, cls, badge in nav_items
    )
    rows = (
        ("#1042", "Dilnoza Karimova", "Sumka — teri", "1 250 000", "To'landi", "ok"),
        ("#1041", "Jasur To'rayev", "Krossovka 42", "890 000", "Yo'lda", "road"),
        ("#1040", "Malika Sattorova", "Sharf — ipak", "420 000", "To'landi", "ok"),
        ("#1039", "Bekzod Rahimov", "Ryukzak — shahar", "1 100 000", "Kutilmoqda", "wait"),
        ("#1038", "Nodira Azimova", "Kamar — charm", "350 000", "To'landi", "ok"),
    )
    table_rows = "".join(
        f"<tr><td>{_esc(num)}</td><td><b>{_esc(client)}</b></td><td>{_esc(product)}</td>"
        f"<td class=\"amt\">{_esc(amount)} so'm</td>"
        f"<td><span class=\"st {kind}\">{_esc(status)}</span></td></tr>"
        for num, client, product, amount, status, kind in rows
    )
    kpis = (
        ("Daromad", "128.4 mln so'm", "+12.5%", "pos", "o'tgan oyga nisbatan"),
        ("Buyurtmalar", "1 284", "+8.2%", "pos", "shu oyda"),
        ("O'rtacha chek", "320 000 so'm", "+3.1%", "pos", "oxirgi 30 kun"),
        ("Qaytgan mijozlar", "64%", "−1.4%", "neg", "o'tgan oydan"),
    )
    kpi_html = "".join(
        f'<div class="kpi"><div class="k-top"><span>{_esc(title)}</span>'
        f'<span class="k-icon">{_nav_icon("reports", 16)}</span></div>'
        f"<strong>{_esc(value)}</strong>"
        f'<div class="k-note"><span class="delta {kind}">{_esc(delta)}</span>{_esc(note)}</div></div>'
        for title, value, delta, kind, note in kpis
    )
    return f"""
<div class="screen dash" data-screen="dashboard">
  <aside class="side">
    <div class="brand">{_brand_mark(brand)}<span>{_esc(brand)}</span></div>
    <nav class="nav" aria-label="Asosiy menyu">
      {nav_html}
      <p class="nav-label">Boshqaruv</p>
      <a href="#"><span>{_nav_icon("settings")}</span>Sozlamalar</a>
      <a href="#"><span>{_nav_icon("help")}</span>Yordam markazi</a>
    </nav>
    <div class="side-foot">
      <div class="side-user"><span class="avatar">SA</span><span><strong>Sardor Aliyev</strong><span>Administrator</span></span></div>
    </div>
  </aside>
  <main class="dash-main">
    <header class="topbar">
      <div><h1>Bosh panel</h1><p class="sub">Payshanba, 18-dekabr · ma'lumotlar 09:42 da yangilandi</p></div>
      <div class="top-actions">
        <span class="search">{ICON_SEARCH}Buyurtma yoki mijoz qidirish</span>
        <span class="icon-btn">{ICON_BELL}</span>
        <span class="btn btn-primary btn-sm">Hisobot yuklab olish</span>
      </div>
    </header>
    <section class="kpis" aria-label="Asosiy ko'rsatkichlar">{kpi_html}</section>
    <section class="charts">
      <div class="panel">
        <div class="panel-head">
          <h3>Daromad dinamikasi<span class="unit">mln so'm</span></h3>
          <div class="legend"><span><i style="background:var(--accent)"></i>2026</span><span><i style="background:color-mix(in srgb,var(--accent) 26%,var(--surface))"></i>2025</span></div>
        </div>
        <div class="chart-row">
          <div class="y-axis" aria-hidden="true"><span>120</span><span>80</span><span>40</span><span>0</span></div>
          <div class="bars">{_dashboard_bars()}</div>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head"><h3>Kanal ulushi</h3><span class="seg"><span class="on">Oy</span><span>Yil</span></span></div>
        <div class="donut-wrap">
          <div class="donut"><b>46%<span>Sayt ulushi</span></b></div>
          <ul class="donut-legend">
            <li><i style="background:var(--accent)"></i>Sayt<strong>46%</strong></li>
            <li><i style="background:var(--accent-2)"></i>Instagram<strong>28%</strong></li>
            <li><i style="background:#8C9AB3"></i>Telegram<strong>18%</strong></li>
            <li><i style="background:color-mix(in srgb,var(--ink) 12%,var(--surface))"></i>Boshqa<strong>8%</strong></li>
          </ul>
        </div>
      </div>
    </section>
    <section class="panel">
      <div class="panel-head"><h3>So'nggi buyurtmalar</h3><a class="link" href="#">Barchasini ko'rish →</a></div>
      <table class="table">
        <thead><tr><th>Raqam</th><th>Mijoz</th><th>Mahsulot</th><th class="num">Summa</th><th>Holat</th></tr></thead>
        <tbody>{table_rows}</tbody>
      </table>
    </section>
  </main>
</div>
"""


def _screen_landing(brand: str) -> str:
    bars = (46, 62, 54, 78, 70, 92, 84, 100)
    chart = "".join(
        f'<i class="{"mut" if index % 3 == 0 else ""}" style="height:{height}%"></i>'
        for index, height in enumerate(bars)
    )
    return f"""
<div class="screen land" data-screen="landing">
  <header class="land-nav">
    <div class="brand">{_brand_mark(brand)}<span>{_esc(brand)}</span></div>
    <nav aria-label="Sayt bo'limlari"><b>Mahsulot</b><span>Imkoniyatlar</span><span>Narxlar</span><span>Mijozlar</span><span>Savollar</span></nav>
    <div class="acts"><a class="link" href="#" style="font-size:14px">Kirish</a><span class="btn btn-primary btn-sm">Bepul boshlash</span></div>
  </header>
  <section class="land-hero">
    <div class="land-copy">
      <p class="eyebrow">Yangi — Hisobotlar 2.0</p>
      <h1>Hisobotlaringiz o'zi yig'iladi, <span class="grad">siz esa ishlaysiz</span></h1>
      <p class="lede">Buyurtmalar, to'lovlar va jamoa yuklamasi bitta ekranda. Har hafta 3 soat vaqt tejaydi.</p>
      <div class="land-actions">
        <span class="btn btn-primary">14 kun bepul boshlash {ICON_ARROW}</span>
        <span class="btn btn-ghost">Demo ko'rish</span>
      </div>
      <div class="proof">
        <span class="avatars"><span class="avatar">DK</span><span class="avatar">JT</span><span class="avatar">MS</span></span>
        <span><b>12 000+ jamoa</b> ishonadi · 4.8/5 o'rtacha baho</span>
      </div>
    </div>
    <div class="land-visual">
      <div class="app-shot">
        <div class="app-top"><i></i><i></i><i></i><span>Bugun · jonli</span></div>
        <div class="app-kpis">
          <div class="app-kpi"><span>Bugungi tushum</span><strong>14.2 mln</strong></div>
          <div class="app-kpi alt"><span>Buyurtmalar</span><strong>68 ta</strong></div>
        </div>
        <div class="app-chart" aria-hidden="true">{chart}</div>
      </div>
      <div class="float-chip"><i>{ICON_CHECK}</i>Hisobot tayyor · 09:00</div>
    </div>
  </section>
  <section class="land-feats">
    <article class="feat"><span class="ic">{_nav_icon("panel", 20)}</span><h3>Tez ishga tushish</h3><p>Ro'yxatdan o'tishdan birinchi hisobotgacha 3 daqiqa. Karta talab qilinmaydi.</p></article>
    <article class="feat"><span class="ic">{_nav_icon("settings", 20)}</span><h3>Xavfsizlik</h3><p>Ma'lumot shifrlangan, har bir amal jurnalda. Rollar va ruxsatlar egiluvchan.</p></article>
    <article class="feat"><span class="ic">{_nav_icon("reports", 20)}</span><h3>Aniq analitika</h3><p>Jamoa yuklamasi, muddatlar va o'sish — bitta ekranda, real vaqtda.</p></article>
  </section>
  <section class="land-cta">
    <h2>Bugun boshlang — birinchi 14 kun bepul</h2>
    <span class="btn btn-primary">Bepul boshlash {ICON_ARROW}</span>
  </section>
  <footer class="land-foot">
    <span>© 2026 {_esc(brand)}</span><span>Maxfiylik</span><span>Shartlar</span><span>Aloqa</span>
  </footer>
</div>
"""


def _screen_pricing(brand: str) -> str:
    plans = (
        ("Start", "Yakka foydalanuvchi uchun", "99 000", "", "", "14 kun bepul", False,
         ("1 foydalanuvchi", "Cheksiz vazifa", "5 GB joy", "2 ta integratsiya", "Email orqali yordam")),
        ("Pro", "O'sayotgan jamoa uchun", "299 000", "Eng ommabop", "featured", "14 kun bepul", True,
         ("5 foydalanuvchi", "Hisobotlar va analitika", "50 GB joy", "API integratsiya", "24/7 qo'llab-quvvatlash")),
        ("Biznes", "Katta kompaniya uchun", "790 000", "", "", "Sotuv bilan gaplashish", False,
         ("Cheksiz foydalanuvchi", "SSO va rollar", "1 TB joy", "Audit jurnali", "Shaxsiy menejer")),
    )
    cards = []
    for name, who, price, tag, extra, button, primary, features in plans:
        tag_html = f'<span class="tag">{_esc(tag)}</span>' if tag else ""
        items = "".join(f'<li><i>{ICON_CHECK}</i>{_esc(item)}</li>' for item in features)
        btn_cls = "btn btn-primary btn-block" if primary else "btn btn-ghost btn-block"
        cards.append(
            f'<article class="plan {extra}">{tag_html}<h3>{_esc(name)}</h3><p class="who">{_esc(who)}</p>'
            f'<div class="price-line"><strong>{_esc(price)}</strong><span>so\'m / oy</span></div>'
            f'<p class="bill">Yillik to\'lovda 20% tejaydi</p>'
            f"<ul>{items}</ul><span class=\"{btn_cls}\">{_esc(button)}</span></article>"
        )
    return f"""
<div class="screen price" data-screen="pricing">
  <header class="land-nav">
    <div class="brand">{_brand_mark(brand)}<span>{_esc(brand)}</span></div>
    <nav aria-label="Sayt bo'limlari"><span>Imkoniyatlar</span><b>Narxlar</b><span>Mijozlar</span><span>Savollar</span></nav>
    <div class="acts"><a class="link" href="#" style="font-size:14px">Kirish</a><span class="btn btn-primary btn-sm">Bepul boshlash</span></div>
  </header>
  <section class="price-head">
    <p class="eyebrow">Narxlar</p>
    <h2>Oddiy va tushunarli tariflar</h2>
    <p class="lede">Jamoangiz hajmiga mos tarifni tanlang. Istalgan vaqtda o'zgartirasiz yoki to'xtatasiz.</p>
    <div class="toggle" role="group" aria-label="To'lov davri"><span>Oylik</span><span class="on">Yillik <b>−20%</b></span></div>
  </section>
  <section class="plans">{''.join(cards)}</section>
  <footer class="price-foot">
    <span><b>14 kun bepul sinov</b> · karta talab qilinmaydi</span>
    <span>Savollar bormi? <b>+998 71 200 00 00</b></span>
    <span>Hisob-faktura va shartnoma mavjud</span>
  </footer>
</div>
"""


# ---------------------------------------------------------------------------
# Flagship v2: yangi ekranlar (catalog, booking, checkout, analytics, portfolio)
# ---------------------------------------------------------------------------

_CATALOG_CSS = r"""
.cat{height:1000px;display:flex;flex-direction:column;padding:0 64px;background:var(--bg)}
.cat-head{display:flex;align-items:flex-end;justify-content:space-between;gap:24px;padding:34px 0 22px}
.cat-head h2{font-size:44px;letter-spacing:-.03em;margin:10px 0 10px}
.cat-head .lede{max-width:520px;font-size:16px}
.cat-chips{display:flex;gap:10px;margin-top:18px;flex-wrap:wrap}
.cat-chip{padding:9px 16px;border:1px solid var(--line);border-radius:999px;font-size:13px;font-weight:600;background:var(--surface);color:var(--muted)}
.cat-chip.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.cat-count{font-size:13px;color:var(--muted);white-space:nowrap;padding-bottom:6px}
.cat-layout{flex:1;display:grid;grid-template-columns:250px minmax(0,1fr);gap:32px;min-height:0}
.cat-aside{padding:22px;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);align-self:start;display:flex;flex-direction:column;gap:18px}
.cat-aside h3{font-size:14px;letter-spacing:.02em}
.cat-aside ul{display:grid;gap:8px;font-size:13.5px;color:var(--muted)}
.cat-aside ul b{color:var(--ink);font-weight:600}
.cat-sizes{display:flex;gap:6px;flex-wrap:wrap}
.cat-sizes span{width:34px;height:34px;display:grid;place-items:center;border:1px solid var(--line);border-radius:8px;font-size:12px;font-weight:600}
.cat-sizes span.on{background:var(--accent);color:var(--accent-ink);border-color:var(--accent)}
.cat-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;align-content:start}
.cat-card{border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);overflow:hidden;display:flex;flex-direction:column}
.cat-media{height:158px;position:relative;background:linear-gradient(135deg,color-mix(in srgb,var(--accent) 26%,var(--surface)),color-mix(in srgb,var(--accent-2) 20%,var(--surface)))}
.cat-media b{position:absolute;left:16px;bottom:12px;font:600 26px var(--font-display);color:var(--surface);letter-spacing:-.02em;opacity:.92}
.cat-media i{position:absolute;right:12px;top:12px;padding:5px 10px;border-radius:999px;background:var(--ink);color:var(--bg);font:700 10px var(--font-body);letter-spacing:.08em;text-transform:uppercase;font-style:normal}
.cat-body{padding:16px 18px 18px;display:flex;flex-direction:column;gap:6px;flex:1}
.cat-body h3{font-size:17px}
.cat-body p{font-size:12.5px;color:var(--muted)}
.cat-foot{display:flex;align-items:center;justify-content:space-between;margin-top:10px}
.cat-foot strong{font:600 18px var(--font-display)}
.cat-foot .btn{height:36px;padding:0 14px;font-size:12.5px}
.cat-bar{display:flex;gap:28px;padding:12px 0 12px;font-size:12.5px;color:var(--muted);border-top:1px solid var(--line);margin-top:12px}
.cat-bar b{color:var(--ink);font-weight:600}
"""


def _screen_catalog(brand: str) -> str:
    products = (
        ("Namangan atlas ko'ylak", "Ustki kiyim", "890 000", "Yangi", "NA"),
        ("Ipak ro'mol", "Aksessuar", "420 000", "-15%", "IR"),
        ("Charm kamar", "Aksessuar", "310 000", "", "CK"),
        ("Kashmir sviter", "Ustki kiyim", "1 150 000", "Tanlov", "KS"),
        ("Qo'lda to'qilgan sumka", "Aksessuar", "670 000", "", "QS"),
        ("Yozgi kepka", "Sport", "180 000", "-10%", "YK"),
    )
    cards = []
    for name, cat, price, badge, initials in products:
        badge_html = f"<i>{_esc(badge)}</i>" if badge else ""
        cards.append(
            f'<article class="cat-card"><div class="cat-media">{badge_html}<b>{_esc(initials)}</b></div>'
            f'<div class="cat-body"><h3>{_esc(name)}</h3><p>{_esc(cat)} · O\'zbekistonda tikilgan</p>'
            f'<div class="cat-foot"><strong>{_esc(price)} so\'m</strong><span class="btn btn-primary">Savatga</span></div></div></article>'
        )
    return f"""
<div class="screen cat" data-screen="catalog">
  <header class="land-nav">
    <div class="brand">{_brand_mark(brand)}<span>{_esc(brand)}</span></div>
    <nav aria-label="Katalog bo'limlari"><b>Kolleksiya</b><span>Yangiliklar</span><span>Aksiyalar</span><span>Savollar</span></nav>
    <div class="acts"><a class="link" href="#" style="font-size:14px">Kirish</a><span class="btn btn-primary btn-sm">Savat · 3</span></div>
  </header>
  <section class="cat-head">
    <div>
      <p class="eyebrow">Katalog · 2027</p>
      <h2>Yangi mavsum kolleksiyasi</h2>
      <p class="lede">Tabiiy matolar, cheklangan partiyalar va har kuni kiyishga qulay bichimlar.</p>
      <div class="cat-chips"><span class="cat-chip on">Barchasi</span><span class="cat-chip">Ustki kiyim</span><span class="cat-chip">Aksessuar</span><span class="cat-chip">Poyabzal</span><span class="cat-chip">Sport</span></div>
    </div>
    <span class="cat-count">42 ta mahsulot · 6 ta yangi</span>
  </section>
  <div class="cat-layout">
    <aside class="cat-aside card">
      <div><h3>Kategoriya</h3><ul><li><b>Ustki kiyim</b> (14)</li><li>Aksessuar (11)</li><li>Poyabzal (9)</li><li>Sport (8)</li></ul></div>
      <div><h3>O'lcham</h3><div class="cat-sizes"><span>S</span><span class="on">M</span><span>L</span><span>XL</span></div></div>
      <div><h3>Narx</h3><ul><li>1 200 000 so'mgacha</li><li>Bepul yetkazib berish</li></ul></div>
      <span class="btn btn-ghost btn-block">Filtrlarni qo'llash</span>
    </aside>
    <section class="cat-grid" aria-label="Mahsulotlar">{''.join(cards)}</section>
  </div>
  <footer class="cat-bar"><span><b>Bepul yetkazib berish</b> 500 000 so'mdan</span><span><b>14 kun</b> qaytarish kafolati</span><span><b>Bo'lib to'lash</b> 0% ustama</span></footer>
</div>
"""


_BOOKING_CSS = r"""
.book{height:1000px;display:flex;flex-direction:column;padding:0 64px;background:var(--bg)}
.book-head{padding:18px 0 12px;display:flex;flex-direction:column;gap:6px}
.book .cat-bar{display:flex;gap:24px;flex-wrap:wrap;padding:10px 0 8px;margin-top:10px;font-size:12.5px;color:var(--muted);border-top:1px solid var(--line)}
.book .cat-bar b{color:var(--ink);font-weight:600}
.book-head h2{font-size:42px;letter-spacing:-.03em}
.book-grid{flex:1;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.15fr);gap:26px;min-height:0}
.book-summary{padding:18px 20px;display:flex;flex-direction:column;gap:10px;background:var(--ink);color:var(--bg);border-radius:var(--radius)}
.book-summary .eyebrow{color:color-mix(in srgb,var(--bg) 72%,transparent)}
.book-summary h3{font-size:26px;letter-spacing:-.02em}
.book-media{height:120px;border-radius:10px;background:linear-gradient(135deg,var(--accent),color-mix(in srgb,var(--accent-2) 60%,var(--ink)));display:flex;align-items:flex-end;padding:16px;font:600 13px var(--font-body);letter-spacing:.08em;text-transform:uppercase}
.book-rows{display:grid;gap:10px;font-size:13.5px}
.book-rows div{display:flex;justify-content:space-between;gap:16px;padding-bottom:10px;border-bottom:1px solid color-mix(in srgb,var(--bg) 18%,transparent)}
.book-rows span{color:color-mix(in srgb,var(--bg) 70%,transparent)}
.book-total{display:flex;align-items:baseline;justify-content:space-between;margin-top:auto}
.book-total strong{font:600 30px var(--font-display);letter-spacing:-.02em}
.book-note{font-size:12px;color:color-mix(in srgb,var(--bg) 68%,transparent)}
.book-form{padding:26px;display:flex;flex-direction:column;gap:14px;align-self:start}
.book-form h3{font-size:20px}
.book-row{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.book-field{display:flex;flex-direction:column;gap:6px;font-size:12.5px;font-weight:600;color:var(--muted)}
.book-field span.input{height:44px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);display:flex;align-items:center;padding:0 14px;font:500 14px var(--font-body)}
.book-options{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.book-opt{padding:12px 14px;border:1px solid var(--line);border-radius:10px;display:flex;flex-direction:column;gap:2px;font-size:12px;color:var(--muted);background:var(--bg)}
.book-opt b{color:var(--ink);font-size:13.5px}
.book-opt.on{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent)}
.book-actions{display:flex;gap:10px;margin-top:4px}
.book-actions .btn{flex:1}
.book-small{font-size:12px;color:var(--muted);line-height:1.5}
"""


def _screen_booking(brand: str) -> str:
    return f"""
<div class="screen book" data-screen="booking">
  <header class="land-nav">
    <div class="brand">{_brand_mark(brand)}<span>{_esc(brand)}</span></div>
    <nav aria-label="Sayohat bo'limlari"><span>Yo'nalishlar</span><span>Mehmonxona</span><span>Xizmatlar</span><span>Bog'lanish</span></nav>
    <div class="acts"><span class="btn btn-ghost btn-sm">Yordam</span></div>
  </header>
  <section class="book-head">
    <p class="eyebrow">Bron qilish</p>
    <h2>Safar joyingizni band qiling</h2>
    <p class="lede">Sanalarni tanlang — mavjud xonalar va yakuniy narx darhol ko'rsatiladi.</p>
  </section>
  <div class="book-grid">
    <aside class="book-summary">
      <p class="eyebrow">Tanlangan safari</p>
      <div class="book-media">Bali · Orol safari</div>
      <h3>Bali — 7 kunlik orol safari</h3>
      <ul class="book-rows">
        <div><span>Sanalar</span><b>12–19 aprel 2027</b></div>
        <div><span>Mehmonlar</span><b>2 kattalar</b></div>
        <div><span>Turar joy</span><b>Laguna villa</b></div>
        <div><span>Parvoz</span><b>Toshkent — Denpasar</b></div>
        <div class="desk-only"><span>Bir kecha</span><b>2 450 000 so'm</b></div>
      </ul>
      <div class="book-total"><span>Jami</span><strong>17 150 000 so'm</strong></div>
      <p class="book-note">Bepul bekor qilish 48 soatgacha · Aeroport transferi kiritilgan</p>
    </aside>
    <section class="book-form card">
      <h3>Mehmon ma'lumotlari</h3>
      <div class="book-row">
        <label class="book-field">Ism<span class="input">Sardor</span></label>
        <label class="book-field">Familiya<span class="input">Karimov</span></label>
      </div>
      <div class="book-row">
        <label class="book-field">Telefon<span class="input">+998 90 123 45 67</span></label>
        <label class="book-field">Email<span class="input">sardor@kapitan.uz</span></label>
      </div>
      <div class="book-field">Xona turi
        <div class="book-options">
          <div class="book-opt on"><b>Laguna villa</b><span>Hovuz bilan · 2 kishi</span></div>
          <div class="book-opt desk-only"><b>Okean lyuks</b><span>Balkon · 2 kishi</span></div>
        </div>
      </div>
      <div class="book-options desk-only">
        <div class="book-opt on"><b>Transfer</b><span>Aeroport → mehmonxona</span></div>
        <div class="book-opt"><b>Ekskursiya</b><span>Ubud va sharsharalar</span></div>
      </div>
      <div class="book-actions"><span class="btn btn-primary">Bronni tasdiqlash</span><span class="btn btn-ghost desk-only">Saqlab turish</span></div>
      <p class="book-small">To'lov saytda emas, tasdiqdan keyin menejer tomonidan amalga oshiriladi.</p>
    </section>
  </div>
  <footer class="cat-bar"><span><b>24/7</b> qo'llab-quvvatlash</span><span><b>0%</b> yashirin to'lovlar</span><span><b>12 400+</b> mamnun sayohatchi</span></footer>
</div>
"""


_CHECKOUT_CSS = r"""
.chk{height:1000px;display:flex;flex-direction:column;padding:0 64px;background:var(--bg)}
.chk-head{padding:32px 0 20px;display:flex;flex-direction:column;gap:8px}
.chk-head h2{font-size:42px;letter-spacing:-.03em}
.chk-grid{flex:1;display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,.85fr);gap:26px;min-height:0}
.chk-items{display:flex;flex-direction:column;gap:12px}
.chk-item{display:flex;align-items:center;gap:14px;padding:14px 16px;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface)}
.chk-thumb{width:64px;height:64px;border-radius:10px;background:linear-gradient(135deg,color-mix(in srgb,var(--accent) 30%,var(--surface)),color-mix(in srgb,var(--accent-2) 22%,var(--surface)));display:grid;place-items:center;font:600 18px var(--font-display);color:var(--surface)}
.chk-item div{flex:1;display:flex;flex-direction:column;gap:2px}
.chk-item h3{font-size:15.5px}
.chk-item p{font-size:12.5px;color:var(--muted)}
.chk-qty{display:inline-flex;align-items:center;gap:10px;padding:6px 10px;border:1px solid var(--line);border-radius:8px;font-size:13px;font-weight:600;background:var(--bg)}
.chk-price{font:600 16px var(--font-display);white-space:nowrap}
.chk-delivery{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:4px}
.chk-opt{padding:14px 16px;border:1px solid var(--line);border-radius:10px;background:var(--surface);display:flex;flex-direction:column;gap:2px;font-size:12px;color:var(--muted)}
.chk-opt b{color:var(--ink);font-size:14px}
.chk-opt.on{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent)}
.chk-promo{display:flex;gap:10px;margin-top:4px}
.chk-promo .input{flex:1;height:44px;border:1px solid var(--line);border-radius:8px;background:var(--surface);padding:0 14px;display:flex;align-items:center;font-weight:600;letter-spacing:.06em}
.chk-ok{font-size:12.5px;color:var(--pos);font-weight:600}
.chk-sum{padding:26px;display:flex;flex-direction:column;gap:14px;align-self:start;background:var(--ink);color:var(--bg);border-radius:var(--radius)}
.chk-sum h3{font-size:20px}
.chk-sum ul{display:grid;gap:10px;font-size:14px}
.chk-sum li{display:flex;justify-content:space-between;gap:12px;color:color-mix(in srgb,var(--bg) 74%,transparent)}
.chk-sum li b{color:var(--bg);font-weight:600}
.chk-total{display:flex;justify-content:space-between;align-items:baseline;padding-top:14px;border-top:1px solid color-mix(in srgb,var(--bg) 20%,transparent)}
.chk-total strong{font:600 28px var(--font-display)}
.chk-pay{display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:12px}
.chk-pay span{padding:10px 12px;border:1px solid color-mix(in srgb,var(--bg) 22%,transparent);border-radius:8px;font-weight:600}
.chk-pay span.on{background:var(--bg);color:var(--ink);border-color:var(--bg)}
.chk-secure{font-size:12px;color:color-mix(in srgb,var(--bg) 66%,transparent);text-align:center}
"""


def _screen_checkout(brand: str) -> str:
    items = (
        ("Kashmir sviter", "O'lcham M · Bej", "1", "1 150 000", "KS"),
        ("Charm kamar", "O'lcham 90 · Qora", "2", "620 000", "CK"),
        ("Ipak ro'mol", "Bir o'lcham · Terrakota", "1", "420 000", "IR"),
    )
    rows = "".join(
        f'<article class="chk-item"><span class="chk-thumb">{_esc(ini)}</span>'
        f'<div><h3>{_esc(name)}</h3><p>{_esc(meta)}</p></div>'
        f'<span class="chk-qty">− {_esc(qty)} +</span><strong class="chk-price">{_esc(price)} so\'m</strong></article>'
        for name, meta, qty, price, ini in items
    )
    return f"""
<div class="screen chk" data-screen="checkout">
  <header class="land-nav">
    <div class="brand">{_brand_mark(brand)}<span>{_esc(brand)}</span></div>
    <nav aria-label="Buyurtma bosqichlari"><b>Savat</b><span>Yetkazib berish</span><span>To'lov</span><span>Yordam</span></nav>
    <div class="acts"><span class="btn btn-ghost btn-sm">Xaridni davom ettirish</span></div>
  </header>
  <section class="chk-head">
    <p class="eyebrow">Buyurtma · 3 ta mahsulot</p>
    <h2>To'lovni yakunlash</h2>
  </section>
  <div class="chk-grid">
    <section>
      <div class="chk-items">{rows}</div>
      <div class="chk-delivery">
        <div class="chk-opt on"><b>Kuryer · 1–2 kun</b><span>Toshkent bo'ylab · 45 000 so'm</span></div>
        <div class="chk-opt desk-only"><b>Olib ketish</b><span>Do'kon: Amir Temur 108 · Bepul</span></div>
      </div>
      <div class="chk-promo"><span class="input">SAVE10</span><span class="btn btn-ghost">Qo'llash</span></div>
      <p class="chk-ok">SAVE10 qo'llandi: barcha mahsulotlarga −10% chegirma</p>
    </section>
    <aside class="chk-sum">
      <h3>Buyurtma yakuni</h3>
      <ul>
        <li><span>Mahsulotlar (3 ta)</span><b>2 190 000 so'm</b></li>
        <li><span>Chegirma (SAVE10)</span><b>−219 000 so'm</b></li>
        <li><span>Yetkazib berish</span><b>45 000 so'm</b></li>
      </ul>
      <div class="chk-total"><span>Jami</span><strong>2 016 000 so'm</strong></div>
      <div class="chk-pay"><span class="on">Karta · 4242</span><span class="desk-only">Payme</span><span class="desk-only">Click</span><span class="desk-only">Naqd</span></div>
      <span class="btn btn-primary btn-block" style="background:var(--bg);color:var(--ink)">Buyurtmani tasdiqlash</span>
      <p class="chk-secure">Xavfsiz to'lov · 3D Secure · Ma'lumotlar shifrlangan</p>
    </aside>
  </div>
</div>
"""


_ANALYTICS_CSS = r"""
.anl{height:1000px;display:grid;grid-template-columns:230px minmax(0,1fr);background:var(--bg)}
.anl-side{background:var(--ink);color:var(--bg);padding:28px 22px;display:flex;flex-direction:column;gap:26px}
.anl-side .brand{color:var(--bg)}
.anl-side nav{display:grid;gap:6px;font-size:13.5px;color:color-mix(in srgb,var(--bg) 68%,transparent)}
.anl-side nav span{padding:10px 12px;border-radius:8px}
.anl-side nav b{padding:10px 12px;border-radius:8px;background:color-mix(in srgb,var(--bg) 14%,transparent);color:var(--bg);font-weight:600}
.anl-user{margin-top:auto;display:flex;align-items:center;gap:10px;font-size:12.5px;color:color-mix(in srgb,var(--bg) 78%,transparent)}
.anl-user i{width:32px;height:32px;border-radius:50%;background:var(--accent);color:var(--accent-ink);display:grid;place-items:center;font:600 12px var(--font-display);font-style:normal}
.anl-main{padding:28px 36px;display:flex;flex-direction:column;gap:20px;min-width:0}
.anl-top{display:flex;align-items:center;justify-content:space-between;gap:16px}
.anl-top h2{font-size:30px;letter-spacing:-.02em}
.anl-top p{font-size:13px;color:var(--muted);margin-top:4px}
.anl-chips{display:flex;gap:8px;align-items:center}
.anl-chips span{padding:8px 14px;border:1px solid var(--line);border-radius:8px;font-size:12.5px;font-weight:600;color:var(--muted);background:var(--surface)}
.anl-chips span.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.anl-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.anl-kpi{padding:18px 20px;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface)}
.anl-kpi span{font-size:12px;font-weight:600;color:var(--muted)}
.anl-kpi strong{display:block;font:600 28px var(--font-display);letter-spacing:-.02em;margin:6px 0 4px}
.anl-kpi em{font-style:normal;font-size:12px;font-weight:600;color:var(--pos)}
.anl-kpi em.down{color:var(--neg)}
.anl-mid{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:16px;min-height:0}
.anl-card{padding:20px;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);display:flex;flex-direction:column;gap:14px}
.anl-card h3{font-size:15px}
.anl-bars{flex:1;display:flex;align-items:flex-end;gap:10px;height:180px;border-bottom:1px solid var(--line);padding-bottom:2px}
.anl-bars i{flex:1;border-radius:3px 3px 0 0;background:var(--accent)}
.anl-bars i.mut{background:color-mix(in srgb,var(--accent) 24%,var(--surface))}
.anl-legend{display:flex;gap:18px;font-size:12px;color:var(--muted)}
.anl-legend b{display:inline-block;width:9px;height:9px;border-radius:2px;background:var(--accent);margin-right:6px}
.anl-legend b.alt{background:color-mix(in srgb,var(--accent) 24%,var(--surface))}
.anl-ch{display:grid;gap:12px;font-size:13px}
.anl-ch div{display:grid;gap:6px}
.anl-ch span{display:flex;justify-content:space-between;color:var(--muted)}
.anl-ch span b{color:var(--ink)}
.anl-ch i{height:8px;border-radius:999px;background:color-mix(in srgb,var(--accent) 20%,var(--surface));display:block;overflow:hidden}
.anl-ch i b{display:block;height:100%;background:var(--accent);border-radius:999px}
.anl-table{width:100%;border-collapse:collapse;font-size:13px}
.anl-table th{text-align:left;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);padding:0 0 8px;font-weight:700}
.anl-table td{padding:9px 0;border-top:1px solid var(--line)}
.anl-table td:last-child{text-align:right;font-weight:600}
.anl-table .ok{color:var(--pos);font-weight:600}
"""


def _screen_analytics(brand: str) -> str:
    bars = (42, 58, 50, 74, 66, 86, 70, 92, 80, 98, 88, 76)
    bar_html = "".join(
        f'<i class="{"" if index % 3 else "mut"}" style="height:{value}%"></i>' for index, value in enumerate(bars)
    )
    channels = (("Instagram", 38), ("Telegram", 26), ("Qidiruv", 21), ("To'g'ridan-to'g'ri", 15))
    ch_html = "".join(
        f'<div><span>{_esc(name)} <b>{value}%</b></span><i><b style="width:{value}%"></b></i></div>'
        for name, value in channels
    )
    orders = (
        ("#1042", "Dilnoza R.", "890 000", "To'landi"),
        ("#1041", "Jasur T.", "1 240 000", "To'landi"),
        ("#1040", "Malika S.", "420 000", "Yo'lda"),
        ("#1039", "Aziz K.", "670 000", "To'landi"),
    )
    order_rows = "".join(
        f'<tr><td>{_esc(num)}</td><td>{_esc(client)}</td><td>{_esc(amount)} so\'m</td><td class="ok">{_esc(status)}</td></tr>'
        for num, client, amount, status in orders
    )
    return f"""
<div class="screen anl" data-screen="analytics">
  <aside class="anl-side">
    <div class="brand">{_brand_mark(brand)}<span>{_esc(brand)}</span></div>
    <nav aria-label="Analitika bo'limlari"><span>Bosh panel</span><b>Analitika</b><span>Buyurtmalar</span><span>Mijozlar</span><span>Hisobotlar</span></nav>
    <div class="anl-user"><i>SK</i><span>Sardor Karimov<br>Administrator</span></div>
  </aside>
  <main class="anl-main">
    <header class="anl-top">
      <div><h2>Savdo analitikasi</h2><p>1–31 mart 2027 · Barcha kanallar</p></div>
      <div class="anl-chips"><span>Hafta</span><span class="on">Oy</span><span class="desk-only">Chorak</span></div>
    </header>
    <section class="anl-kpis">
      <article class="anl-kpi"><span>Daromad</span><strong>184.2 mln</strong><em>+12.4% o'tgan oyga</em></article>
      <article class="anl-kpi"><span>Buyurtmalar</span><strong>1 284</strong><em>+6.8% o'sish</em></article>
      <article class="anl-kpi"><span>Konversiya</span><strong>3.9%</strong><em class="down">−0.3% pasayish</em></article>
      <article class="anl-kpi"><span>O'rtacha chek</span><strong>143 400</strong><em>+4.1% o'sish</em></article>
    </section>
    <div class="anl-mid">
      <section class="anl-card">
        <h3>Kunlik daromad dinamikasi</h3>
        <div class="anl-bars">{bar_html}</div>
        <div class="anl-legend"><span><b></b>Joriy oy</span><span><b class="alt"></b>O'tgan oy</span></div>
      </section>
      <section class="anl-card">
        <h3>Kanal ulushi</h3>
        <div class="anl-ch">{ch_html}</div>
      </section>
    </div>
    <section class="anl-card desk-only">
      <h3>So'nggi buyurtmalar</h3>
      <table class="anl-table"><thead><tr><th>Buyurtma</th><th>Mijoz</th><th>Summa</th><th>Holat</th></tr></thead><tbody>{order_rows}</tbody></table>
    </section>
  </main>
</div>
"""


_PORTFOLIO_CSS = r"""
.pf{height:1000px;display:flex;flex-direction:column;padding:0 64px;background:var(--bg)}
.pf-head{display:grid;grid-template-columns:1.35fr .65fr;gap:32px;align-items:end;padding:36px 0 26px}
.pf-head h1{font-size:56px;line-height:1.03;letter-spacing:-.035em;margin:14px 0 14px}
.pf-head .lede{max-width:520px;font-size:16.5px}
.pf-stats{display:flex;gap:30px;justify-content:flex-end;padding-bottom:6px}
.pf-stats div{display:flex;flex-direction:column;gap:2px}
.pf-stats strong{font:600 30px var(--font-display);letter-spacing:-.02em}
.pf-stats span{font-size:12px;color:var(--muted);font-weight:600}
.pf-grid{flex:1;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));grid-template-rows:1fr 1fr;gap:20px;min-height:0;padding-bottom:20px}
.pf-card{border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);overflow:hidden;display:flex;flex-direction:column}
.pf-card.big{grid-column:span 7}
.pf-card.small{grid-column:span 5}
.pf-card.wide{grid-column:span 7}
.pf-card.tall{grid-column:span 5}
.pf-media{flex:1;min-height:120px;padding:18px;display:flex;flex-direction:column;justify-content:space-between;background:var(--ink);color:var(--bg)}
.pf-card.small .pf-media{background:linear-gradient(135deg,var(--accent),color-mix(in srgb,var(--accent-2) 70%,var(--ink)))}
.pf-media span{font-size:11px;letter-spacing:.12em;text-transform:uppercase;font-weight:700;opacity:.78}
.pf-media b{font:600 30px var(--font-display);letter-spacing:-.025em}
.pf-body{padding:16px 18px 18px;display:flex;flex-direction:column;gap:6px}
.pf-body h3{font-size:18px}
.pf-body p{font-size:13px;color:var(--muted)}
.pf-meta{display:flex;gap:16px;font-size:12px;color:var(--muted);margin-top:4px}
.pf-meta b{color:var(--ink);font-weight:600}
.pf-foot{display:flex;align-items:center;justify-content:space-between;gap:20px;padding:20px 0 26px;border-top:1px solid var(--line)}
.pf-foot h2{font-size:24px;letter-spacing:-.02em}
.pf-foot p{font-size:13px;color:var(--muted)}
"""


def _screen_portfolio(brand: str) -> str:
    return f"""
<div class="screen pf" data-screen="portfolio">
  <header class="land-nav">
    <div class="brand">{_brand_mark(brand)}<span>{_esc(brand)}</span></div>
    <nav aria-label="Portfolio bo'limlari"><b>Ishlar</b><span>Xizmatlar</span><span>Studiya</span><span>Bog'lanish</span></nav>
    <div class="acts"><span class="btn btn-primary btn-sm">Loyiha haqida</span></div>
  </header>
  <section class="pf-head">
    <div>
      <p class="eyebrow">Portfolio · 2024–2027</p>
      <h1>Brendlar uchun raqamli tajribalar</h1>
      <p class="lede">Strategiya, interfeys va muhandislikni bitta jamoada birlashtiramiz — natijani raqamlar bilan o'lchaymiz.</p>
    </div>
    <div class="pf-stats"><div><strong>24</strong><span>Loyiha</span></div><div><strong>9</strong><span>Mukofot</span></div><div><strong>6 yil</strong><span>Tajriba</span></div></div>
  </section>
  <section class="pf-grid">
    <article class="pf-card big">
      <div class="pf-media"><span>FinTech · Mobil ilova</span><b>Zamin Bank</b></div>
      <div class="pf-body"><h3>Zamin Bank — mobil ilova</h3><p>Kundalik bank xizmatlarini bitta ekranga yig'gan yangi ilova.</p><div class="pf-meta"><span><b>+34%</b> faol foydalanuvchi</span><span><b>4.8</b> App Store reyting</span></div></div>
    </article>
    <article class="pf-card small">
      <div class="pf-media"><span>Brending · Kafe</span><b>Kapitan Coffee</b></div>
      <div class="pf-body"><h3>Kapitan Coffee — qayta brendlash</h3><p>9 ta filial uchun yagona vizual til va menyu tizimi.</p><div class="pf-meta"><span><b>+22%</b> o'rtacha chek</span></div></div>
    </article>
    <article class="pf-card wide desk-only">
      <div class="pf-media"><span>Travel · Bron platformasi</span><b>Silk Road Travel</b></div>
      <div class="pf-body"><h3>Silk Road Travel — bron platformasi</h3><p>Sayohat paketlarini 3 qadamda band qilish va onlayn to'lov.</p><div class="pf-meta"><span><b>2.1s</b> yuklanish vaqti</span><span><b>+41%</b> bronlar</span></div></div>
    </article>
    <article class="pf-card tall desk-only">
      <div class="pf-media"><span>Health · Portal</span><b>Nur Clinic</b></div>
      <div class="pf-body"><h3>Nur Clinic — bemor portali</h3><p>Qabulga yozilish, tahlil natijalari va shifokor jadvali.</p><div class="pf-meta"><span><b>−58%</b> qo'ng'iroqlar</span></div></div>
    </article>
  </section>
  <footer class="pf-foot"><div><h2>Keyingi loyihangizni birga boshlaymiz</h2><p>2 hafta ichida birinchi prototipni ko'rsatamiz.</p></div><span class="btn btn-primary">Loyiha haqida gaplashish</span></footer>
</div>
"""


_MOBILE_CSS = r"""
html,body{width:390px !important;height:844px !important;overflow:hidden !important}
body.mobile-mockup .screen{width:390px;height:844px;padding:0 18px;display:flex;flex-direction:column;gap:12px;overflow:hidden}
body.mobile-mockup .land-nav{height:60px}
body.mobile-mockup .land-nav nav{display:none}
body.mobile-mockup .land-nav .acts .btn-ghost{display:none}
body.mobile-mockup .desk-only{display:none !important}
body.mobile-mockup h1{font-size:34px !important}
body.mobile-mockup h2{font-size:26px !important;line-height:1.15}
body.mobile-mockup .lede{font-size:14px}
/* catalog */
body.mobile-mockup .cat-head{padding:16px 0 6px;flex-direction:column;align-items:flex-start;gap:8px}
body.mobile-mockup .cat-layout{display:block;flex:1;min-height:0}
body.mobile-mockup .cat-grid{grid-template-columns:1fr 1fr;gap:10px}
body.mobile-mockup .cat-card:nth-child(n+5){display:none}
body.mobile-mockup .cat-media{height:92px}
body.mobile-mockup .cat-media b{font-size:18px;left:10px;bottom:8px}
body.mobile-mockup .cat-body{padding:10px}
body.mobile-mockup .cat-body h3{font-size:13px}
body.mobile-mockup .cat-foot strong{font-size:13px}
body.mobile-mockup .cat-foot .btn{height:30px;padding:0 10px;font-size:11px}
body.mobile-mockup .cat-bar{padding:12px 0 16px;gap:12px;flex-wrap:wrap;font-size:11px}
/* booking */
body.mobile-mockup .book-head{padding:16px 0 4px}
body.mobile-mockup .book-grid{grid-template-columns:1fr;gap:12px;overflow:hidden}
body.mobile-mockup .book .cat-bar{display:none}
body.mobile-mockup .book-head{padding:10px 0 2px}
body.mobile-mockup .book-grid{gap:8px}
body.mobile-mockup .book-summary{padding:12px;gap:6px}
body.mobile-mockup .book-summary .eyebrow{display:none}
body.mobile-mockup .book-summary h3{font-size:16px}
body.mobile-mockup .book-media{height:42px;font-size:10px;padding:10px}
body.mobile-mockup .book-rows{font-size:11.5px;gap:5px}
body.mobile-mockup .book-rows div{padding-bottom:5px}
body.mobile-mockup .book-rows div:nth-child(n+3){display:none}
body.mobile-mockup .book-total strong{font-size:18px}
body.mobile-mockup .book-note{display:none}
body.mobile-mockup .book-form{padding:12px;gap:8px}
body.mobile-mockup .book-form h3{font-size:16px}
body.mobile-mockup .book-row{grid-template-columns:1fr 1fr;gap:8px}
body.mobile-mockup .book-field span.input{height:34px;font-size:12px;padding:0 10px}
body.mobile-mockup .book-opt{padding:8px 10px}
body.mobile-mockup .book-actions .btn{height:38px;font-size:12.5px}
body.mobile-mockup .book-small{display:none}
/* checkout */
body.mobile-mockup .chk-head{padding:16px 0 4px}
body.mobile-mockup .chk-grid{grid-template-columns:1fr;gap:12px;overflow:hidden}
body.mobile-mockup .chk-item{padding:10px;gap:10px}
body.mobile-mockup .chk-thumb{width:44px;height:44px;font-size:14px}
body.mobile-mockup .chk-qty{display:none}
body.mobile-mockup .chk-price{font-size:13px}
body.mobile-mockup .chk-delivery{grid-template-columns:1fr}
body.mobile-mockup .chk-sum{padding:16px;gap:10px}
body.mobile-mockup .chk-total strong{font-size:22px}
/* analytics */
body.mobile-mockup .anl{display:flex;flex-direction:column;padding:0 18px;gap:10px}
body.mobile-mockup .anl-side{display:none}
body.mobile-mockup .anl-main{padding:16px 0 0;gap:12px}
body.mobile-mockup .anl-top{flex-direction:column;align-items:flex-start;gap:8px}
body.mobile-mockup .anl-kpis{grid-template-columns:1fr 1fr;gap:8px}
body.mobile-mockup .anl-kpi{padding:12px}
body.mobile-mockup .anl-kpi strong{font-size:20px}
body.mobile-mockup .anl-mid{grid-template-columns:1fr;gap:10px}
body.mobile-mockup .anl-bars{height:120px;gap:6px}
/* portfolio */
body.mobile-mockup .pf-head{grid-template-columns:1fr;padding:16px 0 6px;gap:10px}
body.mobile-mockup .pf-grid{display:flex;flex-direction:column;gap:10px;overflow:hidden;padding-bottom:8px}
body.mobile-mockup .pf-card{flex:none}
body.mobile-mockup .pf-card.big .pf-media,body.mobile-mockup .pf-card.small .pf-media{min-height:84px;flex:none;padding:12px}
body.mobile-mockup .pf-media b{font-size:20px}
body.mobile-mockup .pf-body{padding:10px 12px 12px}
body.mobile-mockup .pf-body h3{font-size:14px}
body.mobile-mockup .pf-foot{padding:10px 0 14px;flex-direction:column;align-items:flex-start;gap:8px}
body.mobile-mockup .pf-foot h2{font-size:16px}
"""

_SCREEN_BUILDERS = {
    "login": (_screen_login, _LOGIN_CSS),
    "dashboard": (_screen_dashboard, _DASHBOARD_CSS),
    "landing": (_screen_landing, _LANDING_CSS),
    "pricing": (_screen_pricing, _PRICING_CSS),
    "catalog": (_screen_catalog, _CATALOG_CSS),
    "booking": (_screen_booking, _BOOKING_CSS),
    "checkout": (_screen_checkout, _CHECKOUT_CSS),
    "analytics": (_screen_analytics, _ANALYTICS_CSS),
    "portfolio": (_screen_portfolio, _PORTFOLIO_CSS),
}

SCREENS: Tuple[str, ...] = (
    "login", "dashboard", "landing", "pricing",
    "catalog", "booking", "checkout", "analytics", "portfolio",
)


# ---------------------------------------------------------------------------
# 4. Yig'ish, render, tekshiruv
# ---------------------------------------------------------------------------


def find_placeholder_text(html_text: str) -> List[str]:
    """Ko'rinadigan matnda placeholder/bo'sh iboralarni qidiradi.

    Style/skript va base64 data-URI ichidagi tasodifiy belgilar hisobga
    olinmaydi — faqat foydalanuvchi ko'radigan matn tekshiriladi.
    """
    raw = html_text or ""
    visible = re.sub(r"<(style|script)\b[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    visible = re.sub(r"data:[^\"'\s)]+", " ", visible)
    visible = re.sub(r"<[^>]+>", " ", visible)
    text = re.sub(r"\s+", " ", html.unescape(visible)).lower()
    hits: List[str] = []
    for word in PLACEHOLDER_WORDS:
        if word == "placeholder":
            # `placeholder="..."` atributi ham hisobga olinadi — real matn kerak.
            if re.search(r"placeholder(?!\s*=)", text) or re.search(r"\bplaceholder\s*=", raw.lower()):
                hits.append(word)
        elif re.search(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", text):
            hits.append(word)
    return hits


def build_mockup_html(goal: str, screen: Optional[str] = None, palette: Optional[Dict[str, str]] = None,
                      brand: Optional[str] = None, width: int = CANVAS_WIDTH,
                      height: int = CANVAS_HEIGHT, mobile: bool = False) -> str:
    """To'liq HTML hujjat qaytaradi (CSS ichida, shriftlar base64)."""
    screen = screen if screen in _SCREEN_BUILDERS else detect_screen(goal)
    palette = palette or build_palette(goal)
    brand = brand or detect_brand(goal)
    is_mobile = bool(mobile or width <= 480)
    if is_mobile and width == CANVAS_WIDTH:
        width, height = 390, 844
    builder, screen_css = _SCREEN_BUILDERS[screen]
    colors = dict(DEFAULT_PALETTE)
    colors.update(palette)
    if "accent_ink" not in colors:
        colors["accent_ink"] = _ink_on(colors["accent"])
    base_css = _BASE_CSS.safe_substitute(
        font_faces=_font_faces_css(),
        bg=colors["bg"], surface=colors["surface"], ink=colors["ink"], muted=colors["muted"],
        line=colors["line"], accent=colors["accent"], accent_ink=colors["accent_ink"],
        accent2=colors["accent2"],
    )
    mobile_css = _MOBILE_CSS if is_mobile else ""
    body_attr = ' class="mobile-mockup"' if is_mobile else ""
    viewport = "width=device-width, initial-scale=1" if is_mobile else f"width={width}, initial-scale=1"
    title = f"{brand} — {screen} {'mobil ' if is_mobile else ''}mockup"
    return f"""<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="{viewport}">
<title>{_esc(title)}</title>
<style>{base_css}{screen_css}{mobile_css}</style>
</head>
<body{body_attr}>
{builder(brand)}
</body>
</html>
"""


def render_mockup(html_path: str, png_path: str, width: int = CANVAS_WIDTH,
                  height: int = CANVAS_HEIGHT) -> bool:
    """HTML -> PNG (Playwright, headless, --disable-gpu). Yiqilsa False."""
    def _render() -> bool:
        from playwright.sync_api import sync_playwright  # noqa: PLC0415

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu"])
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto("file:///" + os.path.abspath(html_path).replace("\\", "/"), wait_until="load", timeout=20000)
            page.wait_for_timeout(400)
            page.screenshot(path=png_path, full_page=False)
            browser.close()
        return os.path.isfile(png_path) and os.path.getsize(png_path) > 8000

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return bool(pool.submit(_render).result(timeout=60))
    except Exception as exc:  # noqa: BLE001 - Playwright yo'q/yiqilsa zaxira yo'liga o'tiladi
        LOGGER.warning("Playwright render ishlamadi: %s: %s", type(exc).__name__, exc)
        return False


def build_mockup(goal: str, out_dir: str, width: int = CANVAS_WIDTH,
                 height: int = CANVAS_HEIGHT, render: bool = True,
                 filename: str = "mockup.html", mobile: bool = False) -> Dict[str, Any]:
    """Ekran HTML mockupini yozadi va (imkon bo'lsa) PNG qilib render qiladi."""
    goal = (goal or "").strip()
    if mobile and width == CANVAS_WIDTH:
        width, height = 390, 844
    screen = detect_screen(goal)
    palette = build_palette(goal)
    brand = detect_brand(goal)
    document = build_mockup_html(
        goal, screen=screen, palette=palette, brand=brand, width=width, height=height, mobile=mobile
    )
    os.makedirs(out_dir, exist_ok=True)
    html_path = os.path.join(out_dir, filename)
    with open(html_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(document)
    png_path = os.path.join(out_dir, os.path.splitext(filename)[0] + ".png")
    render_ok = render_mockup(html_path, png_path, width, height) if render else False
    if not render_ok and os.path.isfile(png_path):
        # Eski PNG qolib ketmasin: diskdagi holat hisobotga mos bo'lsin.
        try:
            os.remove(png_path)
        except OSError as exc:
            LOGGER.debug("Eski mockup.png o'chirilmadi: %s", exc)
    return {
        "ok": True,
        "screen": screen,
        "brand": brand,
        "palette": palette,
        "tokens": design_tokens(palette, width, height),
        "html_path": os.path.abspath(html_path),
        "png_path": os.path.abspath(png_path) if render_ok else "",
        "render_ok": bool(render_ok),
        "width": width,
        "height": height,
        "bytes": len(document.encode("utf-8")),
        "placeholders": find_placeholder_text(document),
        "grid_columns": GRID_COLUMNS,
        "device": "mobile" if mobile else "desktop",
    }


def build_mockup_pair(goal: str, out_dir: str, render: bool = True) -> Dict[str, Any]:
    """Desktop (1600x1000) + mobil (390x844) mockup juftligi (Flagship v2)."""
    desktop = build_mockup(
        goal, out_dir, width=CANVAS_WIDTH, height=CANVAS_HEIGHT, render=render,
        filename="mockup.html", mobile=False,
    )
    mobile = build_mockup(
        goal, out_dir, width=390, height=844, render=render,
        filename="mockup_mobile.html", mobile=True,
    )
    return {
        "ok": True,
        "screen": desktop["screen"],
        "brand": desktop["brand"],
        "palette": desktop["palette"],
        "tokens": desktop["tokens"],
        "desktop": desktop,
        "mobile": mobile,
        "width": CANVAS_WIDTH,
        "height": CANVAS_HEIGHT,
        "mobile_width": 390,
        "mobile_height": 844,
        "placeholders": desktop["placeholders"] + mobile["placeholders"],
        "render_ok": bool(desktop["render_ok"] and mobile["render_ok"]),
    }


# ---------------------------------------------------------------------------
# 5. Referens rasm -> dizayn (Operator: "dizayn tashlasam qilib bera olasanmi")
# ---------------------------------------------------------------------------

_REFERENCE_PROMPT = (
    "Sen UI dizayner-san. Skrinshotdagi dizaynni tahlil qil: ekran turi, brend nomi, "
    "asosiy sarlavha (h1) va asosiy ranglar.\n"
    "Javob QAT'IY bitta JSON obyekt bo'lsin, boshqa hech qanday matn yo'q:\n"
    '{"screen": "login|dashboard|landing|pricing|catalog|booking|checkout|analytics|portfolio", "brand": "nom yoki bo\'sh", '
    '"headline": "asosiy sarlavha yoki bo\'sh", '
    '"colors": {"background": "#RRGGBB", "surface": "#RRGGBB", "accent": "#RRGGBB", '
    '"accent2": "#RRGGBB", "ink": "#RRGGBB", "muted": "#RRGGBB"}}\n'
    'Misol: {"screen": "login", "brand": "Nexus", "headline": "Hisobingizga kiring", '
    '"colors": {"background": "#F6F5F2", "surface": "#FFFFFF", "accent": "#1F3A6E", '
    '"accent2": "#A46B3E", "ink": "#14161A", "muted": "#5B616B"}}'
)


def _clean_hex(value: Any) -> str:
    """#RRGGBB yoki #RGB ni katta harfli #RRGGBB ga keltiradi (aks holda '')."""
    text = str(value or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        return text.upper()
    short = re.fullmatch(r"#([0-9a-fA-F]{3})", text)
    if short:
        return "#" + "".join(ch * 2 for ch in short.group(1)).upper()
    return ""


def _extract_reference_json(text: str) -> Optional[Dict[str, Any]]:
    """Vision javobidan JSON obyektni ajratadi (code fence, matn orasida ham)."""
    if not text:
        return None
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.S)
    if fenced:
        cleaned = fenced.group(1)
    try:
        payload = json.loads(cleaned)
    except (ValueError, TypeError):
        payload = None
    if isinstance(payload, dict):
        return payload
    start = cleaned.find("{")
    while start != -1:
        depth = 0
        for index in range(start, len(cleaned)):
            char = cleaned[index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    try:
                        payload = json.loads(cleaned[start:index + 1])
                    except (ValueError, TypeError):
                        break
                    if isinstance(payload, dict) and ("screen" in payload or "colors" in payload):
                        return payload
                    break
        start = cleaned.find("{", start + 1)
    return None


def normalize_reference(payload: Any) -> Dict[str, Any]:
    """Vision javobini xavfsiz shaklga keltiradi: screen/brand/headline/colors."""
    result: Dict[str, Any] = {"screen": "", "brand": "", "headline": "", "colors": {}}
    if not isinstance(payload, dict):
        return result
    screen = str(payload.get("screen") or "").strip().lower()
    if screen in SCREENS:
        result["screen"] = screen
    result["brand"] = str(payload.get("brand") or "").strip()[:40]
    result["headline"] = " ".join(str(payload.get("headline") or "").split())[:90]
    colors = payload.get("colors") if isinstance(payload.get("colors"), dict) else {}
    for key in ("background", "surface", "accent", "accent2", "ink", "muted"):
        value = _clean_hex(colors.get(key))
        if value:
            result["colors"][key] = value
    return result


def describe_reference(image_path: str, goal: str = "", timeout: float = 120.0,
                       runner: Optional[Callable[[List[str], float], Dict[str, Any]]] = None,
                       model: Optional[str] = None) -> Dict[str, Any]:
    """Referens rasmni vision model bilan tahlil qiladi.

    Qaytaradi: {image, model, screen, brand, headline, colors, seconds} yoki {..., error}.
    Xato hech qachon jim yutilmaydi — `error` kaliti qaytadi (chaqiruvchi standart
    palitraga tushadi va `reference_error` ni hisobotda ko'rsatadi).
    """
    base: Dict[str, Any] = {"image": os.path.abspath(image_path) if image_path else "", "model": model or ""}
    if not image_path or not os.path.isfile(image_path):
        return {**base, "error": f"rasm topilmadi: {image_path!r}"}
    try:
        import visual_review  # noqa: PLC0415 - mavjud vision CLI qatlami (opencode)
    except Exception as exc:  # noqa: BLE001 - modul bo'lmasa xato qaytadi
        return {**base, "error": f"visual_review import qilinmadi: {exc}"}
    if not visual_review._looks_like_image(image_path):
        return {**base, "error": "rasm bo'sh yoki o'qilmaydi"}
    cli = visual_review._resolve_cli()
    if not cli and runner is None:
        return {**base, "error": "vision CLI topilmadi (opencode o'rnatilmagan)"}
    resolved_model = model or visual_review.model_name()
    abs_image = os.path.abspath(image_path)
    argv = [cli or "opencode", "run", "--agent", "plan", "--model", resolved_model,
            "--file", abs_image, _REFERENCE_PROMPT]
    if os.name == "nt" and (cli or "").lower().endswith((".cmd", ".bat")):
        argv = [os.environ.get("COMSPEC", "cmd.exe"), "/c"] + argv
    started = time.time()
    try:
        result = (runner or visual_review._run_cli)(argv, timeout)
    except Exception as exc:  # noqa: BLE001 - stub/CLI xatosi — xato kaliti bilan qaytadi
        return {**base, "error": f"CLI xatosi: {type(exc).__name__}: {exc}"}
    if not isinstance(result, dict):
        return {**base, "error": "CLI natijasi dict emas"}
    if result.get("error"):
        return {**base, "error": str(result["error"])}
    if int(result.get("returncode") or 0) != 0:
        stderr = str(result.get("stderr") or "").strip()[-200:]
        return {**base, "error": f"CLI xato kodi {result.get('returncode')}: {stderr}"}
    payload = _extract_reference_json(str(result.get("stdout") or ""))
    if payload is None:
        return {**base, "error": "vision model JSON qaytarmadi"}
    normalized = normalize_reference(payload)
    return {**base, **normalized, "seconds": round(time.time() - started, 2)}


def _contrast_ratio(first: str, second: str) -> float:
    """WCAG kontrast nisbati (1..21)."""
    a, b = _luminance(first), _luminance(second)
    lighter, darker = max(a, b), min(a, b)
    return (lighter + 0.05) / (darker + 0.05)


def _fix_palette_contrast(palette: Dict[str, str]) -> Dict[str, str]:
    """Vision ranglari ziddiyatli bo'lsa (ink == bg kabi) o'qiladigan qilib tuzatadi.

    O'lchandi (jonli referens): vision "background" va "ink" ni bir xil (#111111)
    qilib berdi — matn ko'rinmas bo'lardi. Shuningdek dark bg + oq surface
    aralashmasi input matnini o'qilmas qilardi; surface temaga moslanadi.
    """
    bg_lum = _luminance(palette["bg"])
    dark = bg_lum < 0.25
    if dark and _luminance(palette["surface"]) > 0.45:
        palette["surface"] = _mix_hex(palette["bg"], "#FFFFFF", 0.07)
    if not dark and _luminance(palette["surface"]) < 0.5:
        palette["surface"] = "#FFFFFF"
    if abs(_luminance(palette["ink"]) - bg_lum) < 0.30:
        palette["ink"] = DARK_PALETTE["ink"] if dark else DEFAULT_PALETTE["ink"]
    if _contrast_ratio(palette["surface"], palette["bg"]) < 1.03:
        # surface va bg bir xil (vision ko'pincha ikkalasini bir xil beradi):
        # kartalar/inputlar fondan bir oz ajralib tursin.
        palette["surface"] = _mix_hex(palette["bg"], "#FFFFFF", 0.06) if dark else "#FFFFFF"
    if _contrast_ratio(palette["muted"], palette["bg"]) < 4.5:
        palette["muted"] = DARK_PALETTE["muted"] if dark else DEFAULT_PALETTE["muted"]
    if abs(_luminance(palette["accent"]) - bg_lum) < 0.12:
        # Aksent fondan ajralmaydi (masalan qora fon + to'q navy): ohangni saqlab
        # oqartirish (dark bg) yoki qoraytirish (light bg) orqali kontrast beriladi.
        towards = "#FFFFFF" if dark else "#000000"
        adjusted = palette["accent"]
        for ratio in (0.25, 0.45, 0.65):
            adjusted = _mix_hex(palette["accent"], towards, ratio)
            if abs(_luminance(adjusted) - bg_lum) >= 0.25:
                break
        palette["accent"] = adjusted
    palette["line"] = "rgba(255,255,255,0.10)" if dark else "rgba(20,22,26,0.10)"
    palette["accent_ink"] = _ink_on(palette["accent"])
    return palette


def palette_from_reference(reference: Optional[Dict[str, Any]],
                           base: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Referens ranglarini palitraga ko'chiradi; yetishmaganini `base` dan oladi."""
    palette = dict(base or DEFAULT_PALETTE)
    colors = (reference or {}).get("colors") or {}
    mapping = (
        ("bg", "background"), ("surface", "surface"), ("accent", "accent"),
        ("accent2", "accent2"), ("ink", "ink"), ("muted", "muted"),
    )
    for key, ref_key in mapping:
        value = _clean_hex(colors.get(ref_key))
        if value:
            palette[key] = value
    return _fix_palette_contrast(palette)


def _replace_h1(document: str, headline: str) -> str:
    """Birinchi <h1> matnini referensdagi sarlavha bilan almashtiradi."""
    escaped = html.escape(headline, quote=True)
    return re.sub(r"<h1>.*?</h1>", f"<h1>{escaped}</h1>", document, count=1, flags=re.S)


def build_from_reference(image_path: str, goal: str = "", out_dir: Optional[str] = None,
                         render: bool = True, filename: str = "mockup.html",
                         runner: Optional[Callable[[List[str], float], Dict[str, Any]]] = None,
                         reference: Optional[Dict[str, Any]] = None,
                         model: Optional[str] = None) -> Dict[str, Any]:
    """Referens rasm -> HTML/CSS mockup + PNG.

    1) Rasm vision model bilan tahlil qilinadi (ekran, brend, sarlavha, ranglar).
    2) Ekran/palitra/sarlavha referensdan olinadi (qolgani `goal` va standartdan).
    3) `build_mockup` bilan bir xil HTML generatsiya + Playwright render (1600x1000).
    Vision ishlamasa — `goal` bo'yicha standart palitra; sabab `reference_error` da.
    """
    goal = (goal or "").strip()
    ref: Dict[str, Any] = dict(reference) if isinstance(reference, dict) else describe_reference(
        image_path, goal, runner=runner, model=model
    )
    ref_error = str(ref.get("error") or "")
    usable = ref if not ref_error else {}
    screen = str(usable.get("screen") or "").strip().lower()
    if screen not in SCREENS:
        screen = detect_screen(goal)
    brand = str(usable.get("brand") or "").strip() or detect_brand(goal)
    palette = palette_from_reference(usable, build_palette(goal))
    document = build_mockup_html(goal, screen=screen, palette=palette, brand=brand)
    headline = str(usable.get("headline") or "").strip()
    if headline:
        document = _replace_h1(document, headline)
    target_dir = out_dir or os.path.join(os.path.dirname(os.path.abspath(image_path or ".")), "reference_design")
    os.makedirs(target_dir, exist_ok=True)
    html_path = os.path.join(target_dir, filename)
    with open(html_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(document)
    png_path = os.path.join(target_dir, os.path.splitext(filename)[0] + ".png")
    render_ok = render_mockup(html_path, png_path) if render else False
    if not render_ok and os.path.isfile(png_path):
        try:
            os.remove(png_path)
        except OSError as exc:
            LOGGER.debug("Eski referens PNG o'chirilmadi: %s", exc)
    return {
        "ok": True,
        "screen": screen,
        "brand": brand,
        "palette": palette,
        "tokens": design_tokens(palette),
        "html_path": os.path.abspath(html_path),
        "png_path": os.path.abspath(png_path) if render_ok else "",
        "render_ok": bool(render_ok),
        "bytes": len(document.encode("utf-8")),
        "placeholders": find_placeholder_text(document),
        "grid_columns": GRID_COLUMNS,
        "reference_image": os.path.abspath(image_path) if image_path else "",
        "reference": {key: usable.get(key) for key in ("screen", "brand", "headline", "colors") if usable},
        "reference_error": ref_error,
    }
