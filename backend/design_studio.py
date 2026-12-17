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
import logging
import os
import re
import string
from typing import Any, Dict, List, Optional, Tuple

LOGGER = logging.getLogger("conduit.design_studio")

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(BACKEND_DIR, "assets", "fonts")

CANVAS_WIDTH = 1600
CANVAS_HEIGHT = 1000
GRID_COLUMNS = 12

# Standart palitra — maqsad matnida rang aytilmagan bo'lsa.
DEFAULT_PALETTE: Dict[str, str] = {
    "bg": "#F4F6FB",
    "surface": "#FFFFFF",
    "ink": "#101828",
    "muted": "#5A6478",
    "line": "rgba(16,24,40,0.10)",
    "accent": "#2563EB",
    "accent2": "#7C3AED",
}

DARK_PALETTE: Dict[str, str] = {
    "bg": "#0B1020",
    "surface": "#141B2F",
    "ink": "#F2F5FB",
    "muted": "#A7B2C9",
    "line": "rgba(255,255,255,0.12)",
    "accent": "#6C8CFF",
    "accent2": "#35D0BA",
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
    """Aksent rang ustidagi o'qiladigan matn rangi."""
    return "#0B1220" if _luminance(hex_color) > 0.45 else "#FFFFFF"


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
    try:
        import app_adapter  # noqa: PLC0415 - ixtiyoriy, faqat rang ajratish uchun

        parsed = app_adapter.parse_visual_spec(text)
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
    """Dizayn tokenlari (spec/evidence uchun mashinada o'qiladigan)."""
    return {
        "colors": {key: palette[key] for key in ("bg", "surface", "ink", "muted", "accent", "accent2")},
        "spacing": {"xs": 4, "sm": 8, "md": 16, "lg": 24, "xl": 32, "2xl": 48},
        "radius": {"sm": 10, "md": 16, "lg": 24, "xl": 32, "pill": 999},
        "typography": {
            "display": {"family": "Space Grotesk", "size": 60, "weight": 600, "line_height": 1.04},
            "h1": {"family": "Space Grotesk", "size": 40, "weight": 600, "line_height": 1.1},
            "h2": {"family": "Space Grotesk", "size": 28, "weight": 600, "line_height": 1.15},
            "body": {"family": "Inter", "size": 16, "weight": 400, "line_height": 1.55},
            "caption": {"family": "Inter", "size": 13, "weight": 500, "line_height": 1.4},
        },
        "grid": {
            "columns": GRID_COLUMNS,
            "gutter": 24,
            "margin": 32,
            "canvas": [width, height],
        },
    }


# ---------------------------------------------------------------------------
# 2. Uslublar (CSS) — tokenlar string.Template orqali qo'yiladi
# ---------------------------------------------------------------------------

_FONT_SPECS: Tuple[Tuple[str, str], ...] = (
    ("Space Grotesk", "space-grotesk.woff2"),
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


_BASE_CSS = string.Template(r"""
$font_faces
:root{
  --bg:$bg; --surface:$surface; --ink:$ink; --muted:$muted; --line:$line;
  --accent:$accent; --accent-ink:$accent_ink; --accent-2:$accent2;
  --pos:#12875A; --neg:#C0392B;
  --radius:26px; --radius-sm:14px;
  --shadow:0 34px 70px -36px rgba(16,24,40,.38), 0 2px 6px rgba(16,24,40,.04);
  --soft:color-mix(in srgb,var(--accent) 10%,var(--surface));
  --soft-2:color-mix(in srgb,var(--accent-2) 12%,var(--surface));
  --font-display:"Space Grotesk",system-ui,"Segoe UI",sans-serif;
  --font-body:"Inter",system-ui,"Segoe UI",sans-serif;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;width:1600px;height:1000px;overflow:hidden;background:var(--bg);color:var(--ink);
  font-family:var(--font-body);font-size:16px;line-height:1.5;-webkit-font-smoothing:antialiased}
h1,h2,h3{margin:0;font-family:var(--font-display);font-weight:600;letter-spacing:-.025em;line-height:1.05}
h1{font-size:60px}
h2{font-size:40px}
h3{font-size:22px;letter-spacing:-.01em}
p{margin:0}
ul{margin:0;padding:0;list-style:none}
svg{display:block}
.cols{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px}
.eyebrow{display:inline-flex;align-items:center;gap:9px;font-size:12px;font-weight:700;letter-spacing:.15em;
  text-transform:uppercase;color:var(--muted)}
.eyebrow::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--accent);
  box-shadow:0 0 0 5px color-mix(in srgb,var(--accent) 18%,transparent)}
.muted{color:var(--muted)}
.lede{color:var(--muted);font-size:18px;line-height:1.6}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:10px;height:54px;padding:0 26px;
  border-radius:999px;font:600 16px var(--font-body);border:1px solid transparent;white-space:nowrap}
.btn-primary{background:var(--accent);color:var(--accent-ink);
  box-shadow:0 18px 34px -18px color-mix(in srgb,var(--accent) 80%,transparent)}
.btn-ghost{background:color-mix(in srgb,var(--surface) 70%,transparent);border-color:color-mix(in srgb,var(--ink) 16%,transparent);color:var(--ink)}
.land-nav{height:88px;display:flex;align-items:center;justify-content:space-between;flex:none}
.land-nav nav{display:flex;gap:34px;font-size:15px;font-weight:500;color:var(--muted)}
.land-nav nav b{color:var(--ink);font-weight:600}
.land-nav .acts{display:flex;align-items:center;gap:16px}
.btn-sm{height:44px;padding:0 20px;font-size:14px}
.btn-block{width:100%}
.link{color:var(--accent);font-weight:600;font-size:14px}
.chip{display:inline-flex;align-items:center;gap:8px;height:30px;padding:0 12px;border-radius:999px;
  font-size:12px;font-weight:600;letter-spacing:.02em}
.mark{display:grid;place-items:center;width:40px;height:40px;border-radius:12px;background:var(--accent);
  color:var(--accent-ink);font:700 18px var(--font-display)}
.brand{display:flex;align-items:center;gap:12px;font:600 20px var(--font-display);letter-spacing:-.01em}
.grad{color:var(--accent)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
""")

_LOGIN_CSS = r"""
.login{padding:24px;height:1000px;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px;background:var(--bg)}
.login-hero{grid-column:span 7;position:relative;overflow:hidden;border-radius:34px;padding:46px 52px;
  display:flex;flex-direction:column;justify-content:space-between;color:#FFFFFF;
  background:linear-gradient(150deg,var(--accent) 0%,color-mix(in srgb,var(--accent) 55%,#0B1020) 100%)}
.login-hero .blob{position:absolute;border-radius:50%;filter:blur(10px);pointer-events:none}
.login-hero .blob.a{width:520px;height:520px;right:-160px;top:-140px;background:radial-gradient(circle at 30% 30%,rgba(255,255,255,.34),transparent 62%)}
.login-hero .blob.b{width:420px;height:420px;left:-140px;bottom:-180px;background:radial-gradient(circle at 60% 40%,rgba(255,255,255,.18),transparent 64%)}
.login-hero .rings{position:absolute;right:36px;bottom:46px;width:300px;height:300px;opacity:.24}
.login-hero .brand{color:#FFFFFF;position:relative;z-index:1}
.login-hero .brand .mark{background:#FFFFFF;color:var(--accent);border-radius:12px}
.login-pitch{position:relative;z-index:1;max-width:620px}
.login-pitch .eyebrow{color:rgba(255,255,255,.86)}
.login-pitch .eyebrow::before{background:#FFFFFF;box-shadow:0 0 0 5px rgba(255,255,255,.2)}
.login-pitch h1{margin:22px 0 20px;font-size:62px;line-height:1.02;letter-spacing:-.03em}
.login-pitch .lede{color:rgba(255,255,255,.94);max-width:520px}
.benefits{display:grid;gap:14px;margin-top:30px}
.benefits li{display:flex;align-items:center;gap:14px;font-size:16px;font-weight:500;color:#FFFFFF}
.benefits .tick{display:grid;place-items:center;width:28px;height:28px;border-radius:50%;
  background:rgba(255,255,255,.18);flex:none}
.login-stats{display:flex;gap:44px;position:relative;z-index:1;padding-top:26px;border-top:1px solid rgba(255,255,255,.22)}
.login-stats strong{display:block;font:600 30px var(--font-display);letter-spacing:-.02em}
.login-stats span{font-size:13px;color:rgba(255,255,255,.9)}
.login-side{grid-column:span 5;display:flex;flex-direction:column;justify-content:center;padding:0 26px 0 22px}
.auth-card{background:var(--surface);border:1px solid var(--line);border-radius:30px;padding:44px 44px 38px;box-shadow:var(--shadow)}
.auth-card h2{font-size:36px;margin:14px 0 8px}
.auth-card > .muted{font-size:15px}
.field{margin-top:22px}
.field-label{display:flex;justify-content:space-between;align-items:center;font-size:13px;font-weight:600;color:var(--ink);margin-bottom:8px}
.input{display:flex;align-items:center;gap:12px;height:54px;padding:0 16px;border-radius:14px;border:1px solid var(--line);
  background:color-mix(in srgb,var(--bg) 55%,var(--surface));color:var(--ink);font-size:15px}
.input svg{flex:none;color:var(--muted)}
.input .grow{flex:1}
.input .dots{letter-spacing:.22em;font-size:18px}
.auth-row{display:flex;justify-content:space-between;align-items:center;margin:18px 0 24px;font-size:14px}
.check{display:inline-flex;align-items:center;gap:10px;color:var(--muted)}
.check i{display:grid;place-items:center;width:22px;height:22px;border-radius:7px;background:var(--accent);color:var(--accent-ink);font-style:normal}
.divider{display:flex;align-items:center;gap:14px;margin:22px 0;color:var(--muted);font-size:13px}
.divider::before,.divider::after{content:"";flex:1;height:1px;background:var(--line)}
.auth-alt{margin-top:22px;text-align:center;color:var(--muted);font-size:14px}
.g-badge{width:22px;height:22px;border-radius:50%;background:conic-gradient(#EA4335 0 25%,#FBBC05 0 50%,#34A853 0 75%,#4285F4 0 100%);
  -webkit-mask:radial-gradient(circle,transparent 34%,#000 36%);mask:radial-gradient(circle,transparent 34%,#000 36%)}
.secure{display:flex;align-items:center;justify-content:center;gap:8px;margin-top:16px;font-size:13px;color:var(--muted)}
"""

_DASHBOARD_CSS = r"""
.dash{display:grid;grid-template-columns:268px 1fr;height:1000px;background:var(--bg)}
.side{padding:30px 22px;border-right:1px solid var(--line);display:flex;flex-direction:column;gap:26px;
  background:color-mix(in srgb,var(--surface) 72%,var(--bg))}
.side .brand{padding:0 6px}
.nav{display:grid;gap:4px}
.nav-label{font-size:11px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);padding:14px 12px 6px}
.nav a{display:flex;align-items:center;gap:12px;height:44px;padding:0 12px;border-radius:12px;color:var(--muted);
  font-weight:500;font-size:15px;text-decoration:none}
.nav a.active{background:var(--accent);color:var(--accent-ink);font-weight:600;box-shadow:0 12px 24px -14px color-mix(in srgb,var(--accent) 70%,transparent)}
.nav a .dot{margin-left:auto;font-size:12px;font-weight:700;background:var(--soft);color:var(--accent);border-radius:999px;padding:2px 8px}
.nav a.active .dot{background:rgba(255,255,255,.22);color:var(--accent-ink)}
.side-foot{margin-top:auto;display:grid;gap:14px}
.side-user{display:flex;align-items:center;gap:12px;padding:12px;border-radius:16px;border:1px solid var(--line);background:var(--surface)}
.avatar{display:grid;place-items:center;width:40px;height:40px;border-radius:50%;background:var(--soft-2);color:var(--accent-2);
  font:700 14px var(--font-display);flex:none}
.side-user strong{display:block;font-size:14px}
.side-user span{font-size:12px;color:var(--muted)}
.dash-main{padding:30px 34px 26px;display:flex;flex-direction:column;gap:18px;min-width:0}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:20px}
.topbar h1{font-size:34px}
.topbar .sub{color:var(--muted);font-size:13px;margin-top:6px}
.top-actions{display:flex;align-items:center;gap:12px}
.search{display:flex;align-items:center;gap:10px;height:46px;padding:0 16px;border-radius:999px;border:1px solid var(--line);
  background:var(--surface);color:var(--muted);font-size:14px;width:290px}
.icon-btn{display:grid;place-items:center;width:46px;height:46px;border-radius:50%;border:1px solid var(--line);background:var(--surface)}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px}
.kpi{padding:22px 22px 20px;border-radius:22px;background:var(--surface);border:1px solid var(--line);box-shadow:var(--shadow)}
.kpi .k-top{display:flex;justify-content:space-between;align-items:center;color:var(--muted);font-size:13px;font-weight:600}
.kpi .k-icon{display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:var(--soft);color:var(--accent)}
.kpi strong{display:block;font:600 30px var(--font-display);letter-spacing:-.02em;margin:14px 0 6px}
.delta{font-size:12px;font-weight:700;padding:3px 9px;border-radius:999px}
.delta.pos{color:var(--pos);background:color-mix(in srgb,var(--pos) 12%,transparent)}
.delta.neg{color:var(--neg);background:color-mix(in srgb,var(--neg) 12%,transparent)}
.kpi .k-note{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--muted)}
.charts{display:grid;grid-template-columns:1.55fr 1fr;gap:18px}
.panel{padding:24px 26px;border-radius:22px;background:var(--surface);border:1px solid var(--line);box-shadow:var(--shadow)}
.panel-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:16px}
.panel-head h3{font-size:19px}
.seg{display:inline-flex;padding:4px;border-radius:999px;background:color-mix(in srgb,var(--bg) 70%,var(--surface));font-size:12px;font-weight:600;color:var(--muted)}
.seg span{padding:6px 12px;border-radius:999px}
.seg .on{background:var(--surface);color:var(--ink);box-shadow:0 2px 8px rgba(16,24,40,.08)}
.legend{display:flex;gap:16px;font-size:12px;color:var(--muted);font-weight:600}
.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.bars{display:flex;align-items:flex-end;gap:14px;height:212px;padding-top:8px;background:repeating-linear-gradient(to top,var(--line) 0 1px,transparent 1px calc(100% / 4))}
.bar-group{flex:1;display:flex;flex-direction:column;align-items:center;gap:10px;height:100%;justify-content:flex-end}
.bar-pair{display:flex;align-items:flex-end;gap:5px;height:100%;width:100%;justify-content:center}
.bar{width:14px;border-radius:6px 6px 3px 3px;background:var(--accent)}
.bar.old{background:color-mix(in srgb,var(--accent) 30%,var(--surface))}
.bar-group span{font-size:11px;color:var(--muted);font-weight:600}
.donut-wrap{display:flex;align-items:center;gap:26px}
.donut{position:relative;width:170px;height:170px;border-radius:50%;flex:none;
  background:conic-gradient(var(--accent) 0 46%,var(--accent-2) 46% 74%,#8FA3D9 74% 92%,color-mix(in srgb,var(--ink) 10%,var(--surface)) 92% 100%)}
.donut::after{content:"";position:absolute;inset:26px;border-radius:50%;background:var(--surface)}
.donut b{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;z-index:1;font:600 30px var(--font-display);letter-spacing:-.02em}
.donut b span{font:600 12px var(--font-body);color:var(--muted);letter-spacing:.02em;margin-top:2px}
.donut-legend{display:grid;gap:14px;flex:1}
.donut-legend li{display:flex;align-items:center;gap:10px;font-size:14px}
.donut-legend i{width:10px;height:10px;border-radius:3px;flex:none}
.donut-legend strong{margin-left:auto;font-weight:700}
.table{width:100%;border-collapse:collapse}
.table th{text-align:left;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);font-weight:700;
  padding:0 10px 12px}
.table th.num,.table td.amt{text-align:right}
.table td{padding:14px 10px;border-top:1px solid var(--line);font-size:14px}
.table td:first-child{color:var(--muted);font-weight:600}
.table .amt{font-weight:700;font-variant-numeric:tabular-nums}
.pill{display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border-radius:999px;font-size:12px;font-weight:700}
.pill.ok{color:#166534;background:#DCFCE7}
.pill.wait{color:#92400E;background:#FDE8C8}
.pill.road{color:#1E40AF;background:#DBEAFE}
"""

_LANDING_CSS = r"""
.land{height:1000px;display:flex;flex-direction:column;padding:0 56px;background:
  radial-gradient(52% 42% at 88% 6%,color-mix(in srgb,var(--accent-2) 20%,transparent),transparent 70%),
  radial-gradient(46% 40% at 6% 12%,color-mix(in srgb,var(--accent) 16%,transparent),transparent 72%),var(--bg)}
.land-hero{flex:1;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px;align-items:center;padding:8px 0 26px}
.land-copy{grid-column:span 7}
.land-copy h1{font-size:66px;line-height:1.02;letter-spacing:-.035em;margin:22px 0 22px}
.land-copy .lede{max-width:540px;font-size:19px}
.land-actions{display:flex;gap:14px;margin-top:34px}
.proof{display:flex;align-items:center;gap:14px;margin-top:32px;color:var(--muted);font-size:14px}
.avatars{display:flex}
.avatars .avatar{width:38px;height:38px;margin-left:-10px;border:2px solid var(--bg);font-size:12px}
.avatars .avatar:first-child{margin-left:0}
.proof b{color:var(--ink)}
.land-visual{grid-column:span 5;position:relative}
.app-shot{background:var(--surface);border:1px solid var(--line);border-radius:28px;padding:22px;box-shadow:var(--shadow)}
.app-top{display:flex;align-items:center;gap:6px;margin-bottom:18px}
.app-top i{width:10px;height:10px;border-radius:50%;background:color-mix(in srgb,var(--ink) 16%,var(--surface));display:block}
.app-top span{margin-left:auto;font-size:12px;color:var(--muted);font-weight:600}
.app-kpis{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:16px}
.app-kpi{padding:14px 16px;border-radius:16px;background:var(--soft)}
.app-kpi span{font-size:12px;color:var(--muted);font-weight:600}
.app-kpi strong{display:block;font:600 24px var(--font-display);letter-spacing:-.02em;margin-top:4px}
.app-kpi.alt{background:var(--soft-2)}
.app-chart{display:flex;align-items:flex-end;gap:9px;height:150px;padding:8px 6px 0}
.app-chart i{flex:1;border-radius:7px 7px 3px 3px;background:color-mix(in srgb,var(--accent) 82%,transparent)}
.app-chart i.mut{background:color-mix(in srgb,var(--accent) 22%,var(--surface))}
.float-chip{position:absolute;left:-26px;bottom:34px;display:flex;align-items:center;gap:10px;padding:12px 16px;
  border-radius:16px;background:var(--surface);border:1px solid var(--line);box-shadow:var(--shadow);font-size:13px;font-weight:600}
.float-chip i{display:grid;place-items:center;width:30px;height:30px;border-radius:10px;background:var(--soft);color:var(--accent)}
.land-feats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;padding-bottom:26px}
.feat{padding:24px 26px;border-radius:22px;background:var(--surface);border:1px solid var(--line)}
.feat .ic{display:grid;place-items:center;width:44px;height:44px;border-radius:14px;background:var(--soft);color:var(--accent);margin-bottom:16px}
.feat h3{font-size:20px;margin-bottom:8px}
.feat p{color:var(--muted);font-size:14px;line-height:1.55}
.land-cta{height:124px;border-radius:26px;margin-bottom:34px;display:flex;align-items:center;justify-content:space-between;
  padding:0 46px;color:#FFFFFF;background:linear-gradient(120deg,var(--accent),color-mix(in srgb,var(--accent) 48%,#0B1020))}
.land-cta h2{font-size:32px;letter-spacing:-.02em}
.land-cta .btn-primary{background:#FFFFFF;color:var(--accent);box-shadow:none}
"""

_PRICING_CSS = r"""
.price{height:1000px;display:flex;flex-direction:column;padding:0 56px;background:
  radial-gradient(50% 40% at 50% 0%,color-mix(in srgb,var(--accent) 14%,transparent),transparent 72%),var(--bg)}
.price-head{text-align:center;padding:14px 0 26px;display:flex;flex-direction:column;align-items:center;gap:14px}
.price-head h2{font-size:46px;letter-spacing:-.03em}
.price-head .lede{max-width:560px;font-size:17px}
.toggle{display:inline-flex;align-items:center;gap:4px;padding:5px;border-radius:999px;border:1px solid var(--line);background:var(--surface);font-size:14px;font-weight:600}
.toggle span{height:40px;display:inline-flex;align-items:center;gap:8px;padding:0 20px;border-radius:999px;color:var(--muted)}
.toggle .on{background:var(--ink);color:var(--bg)}
.toggle b{font-size:12px;padding:3px 8px;border-radius:999px;background:var(--soft);color:var(--accent)}
.toggle .on b{background:rgba(255,255,255,.18);color:#FFFFFF}
.plans{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;align-items:stretch;flex:1}
.plan{position:relative;display:flex;flex-direction:column;padding:30px 30px 28px;border-radius:26px;background:var(--surface);
  border:1px solid var(--line);box-shadow:var(--shadow)}
.plan.featured{border-color:var(--accent);box-shadow:0 40px 80px -44px color-mix(in srgb,var(--accent) 70%,transparent);
  background:linear-gradient(180deg,var(--soft),var(--surface) 46%)}
.plan .tag{position:absolute;top:-13px;left:30px;padding:6px 14px;border-radius:999px;background:var(--accent);color:var(--accent-ink);
  font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase}
.plan h3{font-size:22px}
.plan .who{color:var(--muted);font-size:15px;margin-top:6px}
.price-line{display:flex;align-items:flex-end;gap:8px;margin:22px 0 4px}
.price-line strong{font:600 50px var(--font-display);letter-spacing:-.035em;line-height:1}
.price-line span{color:var(--muted);font-size:16px;padding-bottom:8px}
.plan .bill{font-size:13px;color:var(--muted)}
.plan ul{display:grid;gap:12px;margin:24px 0 26px;font-size:15px}
.plan li{display:flex;align-items:center;gap:11px}
.plan li i{display:grid;place-items:center;width:22px;height:22px;border-radius:50%;background:var(--soft);color:var(--accent);flex:none}
.plan .btn{margin-top:auto}
.plan.featured .btn-primary{box-shadow:0 20px 36px -18px color-mix(in srgb,var(--accent) 80%,transparent)}
.price-foot{height:96px;display:flex;align-items:center;justify-content:center;gap:26px;color:var(--muted);font-size:15px;font-weight:500}
.price-foot b{color:var(--ink)}
"""


# ---------------------------------------------------------------------------
# 3. Ekranlar (HTML bo'laklari)
# ---------------------------------------------------------------------------

ICON_CHECK = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 5 5L20 6"/></svg>'
ICON_ARROW = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="m13 6 6 6-6 6"/></svg>'
ICON_MAIL = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="3"/><path d="m3 8 9 6 9-6"/></svg>'
ICON_LOCK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>'
ICON_SHIELD = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6l-7-3Z"/><path d="m9 12 2 2 4-4"/></svg>'
ICON_BELL = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 16V11a6 6 0 1 1 12 0v5l2 2H4l2-2Z"/><path d="M10 20a2 2 0 0 0 4 0"/></svg>'
ICON_SEARCH = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'

_NAV_ICONS = {
    "panel": '<path d="M4 13h7V4H4zM13 20h7v-9h-7zM13 9h7V4h-7zM4 20h7v-4H4z"/>',
    "orders": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    "clients": '<circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0"/><path d="M16 5.5a3 3 0 0 1 0 5"/><path d="M17.5 20a5.5 5.5 0 0 0-2-4.2"/>',
    "products": '<path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z"/><path d="M12 12 4 7.5M12 12l8-4.5M12 12v9"/>',
    "reports": '<path d="M4 20V10M10 20V4M16 20v-7M2 20h20"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M19 12a7 7 0 0 0-.1-1.2l2-1.5-2-3.4-2.3.9A7 7 0 0 0 15 5.6L14.7 3h-4L10.4 5.6a7 7 0 0 0-1.6 1.2l-2.3-.9-2 3.4 2 1.5a7 7 0 0 0 0 2.4l-2 1.5 2 3.4 2.3-.9a7 7 0 0 0 1.6 1.2L10.7 21h4l.3-2.6a7 7 0 0 0 1.6-1.2l2.3.9 2-3.4-2-1.5c.06-.4.1-.8.1-1.2Z"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 4 2c-.8.6-1.5 1-1.5 2"/><path d="M12 17h.01"/>',
}


def _nav_icon(name: str, size: int = 19) -> str:
    body = _NAV_ICONS.get(name, _NAV_ICONS["panel"])
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>'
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
    <span class="blob a"></span><span class="blob b"></span>
    <svg class="rings" viewBox="0 0 300 300" fill="none" aria-hidden="true">
      <circle cx="150" cy="150" r="140" stroke="#fff" stroke-width="1.5"/>
      <circle cx="150" cy="150" r="98" stroke="#fff" stroke-width="1.5" stroke-dasharray="4 8"/>
      <circle cx="150" cy="150" r="54" stroke="#fff" stroke-width="1.5"/>
    </svg>
    <header class="brand">{_brand_mark(brand)}<span>{_esc(brand)}</span></header>
    <div class="login-pitch">
      <p class="eyebrow">Xush kelibsiz</p>
      <h1>Ishingizni bir joyda jamlang, tartibda saqlang</h1>
      <p class="lede">Buyurtmalar, mijozlar va hisobotlar — bitta panelda. Kuniga 30 daqiqa vaqtingizni tejaydi.</p>
      <ul class="benefits">
        <li><span class="tick">{ICON_CHECK}</span>Real vaqtda buyurtmalar va mijozlar kuzatuvi</li>
        <li><span class="tick">{ICON_CHECK}</span>Hisobotlar avtomatik yig'iladi — qo'lda sanash yo'q</li>
        <li><span class="tick">{ICON_CHECK}</span>Jamoaga 2 daqiqada qo'shilasiz, karta talab qilinmaydi</li>
      </ul>
    </div>
    <div class="login-stats">
      <div><strong>12 000+</strong><span>Faol jamoa</span></div>
      <div><strong>99.98%</strong><span>Ishlash vaqti</span></div>
      <div><strong>4.8/5</strong><span>Foydalanuvchi bahosi</span></div>
    </div>
  </section>
  <section class="login-side">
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
      <button class="btn btn-ghost btn-block" type="button"><span class="g-badge" aria-hidden="true"></span>Google bilan davom etish</button>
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
        f"<td><span class=\"pill {kind}\">{_esc(status)}</span></td></tr>"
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
        f'<span class="k-icon">{_nav_icon("reports", 18)}</span></div>'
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
          <h3>Daromad dinamikasi</h3>
          <div class="legend"><span><i style="background:var(--accent)"></i>2026</span><span><i style="background:color-mix(in srgb,var(--accent) 30%,var(--surface))"></i>2025</span></div>
        </div>
        <div class="bars">{_dashboard_bars()}</div>
      </div>
      <div class="panel">
        <div class="panel-head"><h3>Kanal ulushi</h3><span class="seg"><span class="on">Oy</span><span>Yil</span></span></div>
        <div class="donut-wrap">
          <div class="donut"><b>46%<span>Sayt ulushi</span></b></div>
          <ul class="donut-legend">
            <li><i style="background:var(--accent)"></i>Sayt<strong>46%</strong></li>
            <li><i style="background:var(--accent-2)"></i>Instagram<strong>28%</strong></li>
            <li><i style="background:#8FA3D9"></i>Telegram<strong>18%</strong></li>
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
    <div class="acts"><a class="link" href="#" style="font-size:15px">Kirish</a><span class="btn btn-primary btn-sm">Bepul boshlash</span></div>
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
        <span><b>12 000+ jamoa</b> ishonadi · ★ 4.8/5 o'rtacha baho</span>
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
    <span class="btn btn-primary">Hisob yaratish {ICON_ARROW}</span>
  </section>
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
    <div class="acts"><a class="link" href="#" style="font-size:15px">Kirish</a><span class="btn btn-primary btn-sm">Bepul boshlash</span></div>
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


_SCREEN_BUILDERS = {
    "login": (_screen_login, _LOGIN_CSS),
    "dashboard": (_screen_dashboard, _DASHBOARD_CSS),
    "landing": (_screen_landing, _LANDING_CSS),
    "pricing": (_screen_pricing, _PRICING_CSS),
}

SCREENS: Tuple[str, ...] = ("login", "dashboard", "landing", "pricing")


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
                      height: int = CANVAS_HEIGHT) -> str:
    """To'liq HTML hujjat qaytaradi (CSS ichida, shriftlar base64)."""
    screen = screen if screen in _SCREEN_BUILDERS else detect_screen(goal)
    palette = palette or build_palette(goal)
    brand = brand or detect_brand(goal)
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
    title = f"{brand} — {screen} mockup"
    return f"""<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width={width}, initial-scale=1">
<title>{_esc(title)}</title>
<style>{base_css}{screen_css}</style>
</head>
<body>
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
                 filename: str = "mockup.html") -> Dict[str, Any]:
    """Ekran HTML mockupini yozadi va (imkon bo'lsa) PNG qilib render qiladi."""
    goal = (goal or "").strip()
    screen = detect_screen(goal)
    palette = build_palette(goal)
    brand = detect_brand(goal)
    document = build_mockup_html(goal, screen=screen, palette=palette, brand=brand, width=width, height=height)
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
    }
