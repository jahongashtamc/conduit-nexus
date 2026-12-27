"""Conduit sayt generatori (backend/site_builder.py).

Nega kerak: Conduitda "sayt yarat" vazifasi uchun haqiqiy generator yo'q edi.
`inst_web` faqat DuckDuckGo'da qidirar yoki sahifa ochardi, `designer` esa
FIGMA_TOKEN bo'lmasa FAIL bo'lardi — shu sababli foydalanuvchi "sayt yarat"
deganda bo'sh yoki dabdala natija olardi.

Bu modul talab matnidan (o'zbek/ingliz) brend nomi, soha, ranglar va
bo'limlarni o'qiydi, so'ng bitta faylda ishlaydigan, real kontentli,
responsive va dizayn tizimiga ega sayt yozadi:

    workspaces/<agent>/site/index.html
    workspaces/<agent>/site/assets/styles.css
    workspaces/<agent>/site/assets/app.js
    workspaces/<agent>/site/design-spec.md
    workspaces/<agent>/site/site.json

Tashqi kutubxona yo'q, tarmoq talab qilinmaydi va natija deterministik
(ishlatilgan yorliqlar va kontent talabga qarab tanlanadi).
"""

import html
import json
import logging
import os
import re
import shutil
import time
from string import Template
from typing import Any, Dict, List, Optional, Tuple

# 62-bo'lim: rasm qatlami — kod bilan generatsiya qilingan SVG art.
import site_archetypes
import site_art
import site_modules
import site_spec

_ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
_SCENES_DIR = os.path.join(_ASSETS_DIR, "scenes")

#: Flagship v2: band ritmi, harakat boshqaruvi, tilt yorug'ligi va reveal
#: xavfsizligi uchun qo'shimcha CSS. Barcha `var(...)` :root da aniqlangan.
FLAGSHIP_CSS = r"""
/* ---------- Flagship v2: band ritmi, motion, tilt, reveal ---------- */
:root {
  --swatch: #8a8f98;
  --val: 50%;
}
.scroll-progress {
  position: fixed; top: 0; left: 0; right: 0; height: 3px; z-index: 100;
  background: linear-gradient(90deg, var(--accent), var(--accent-2));
  transform-origin: 0 50%; transform: scaleX(0); pointer-events: none;
}
.motion-toggle {
  position: fixed; left: 16px; bottom: 16px; z-index: 80; display: inline-flex;
  align-items: center; gap: 8px; padding: 9px 14px; border-radius: 999px;
  border: 1px solid var(--line); background: var(--surface); color: var(--ink);
  font: inherit; font-size: 0.82rem; font-weight: 600; cursor: pointer;
  box-shadow: var(--shadow);
}
.motion-toggle:hover { border-color: var(--accent); }
.motion-toggle:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
html.motion-paused .scene3d { filter: saturate(0.85); }
.band-alt { background: var(--band-bg); color: var(--band-ink); }
.band-alt .section-head h2, .band-alt h2, .band-alt h3, .band-alt h4, .band-alt strong,
.band-alt .stat strong, .band-alt .plan-price, .band-alt blockquote, .band-alt summary { color: var(--band-ink); }
.band-alt .section-lede, .band-alt p, .band-alt li, .band-alt .work-body p, .band-alt .card p,
.band-alt .feature-row p, .band-alt .feature-list-item p, .band-alt .feature-cell p,
.band-alt figcaption span, .band-alt .stat span, .band-alt .eyebrow, .band-alt .plan li { color: var(--band-muted); }
.band-alt .card, .band-alt .work, .band-alt .plan, .band-alt details, .band-alt .feature-row,
.band-alt .feature-list-item, .band-alt .feature-cell, .band-alt .mod-card {
  background: var(--band-surface); border-color: var(--band-line); color: var(--band-ink);
}
.band-alt .quote {
  background: radial-gradient(120% 140% at 12% 0%, var(--glow-1), transparent 60%), var(--band-surface);
  border-color: var(--band-line); color: var(--band-ink);
}
.band-alt .feature-index, .band-alt .feature-num { color: var(--band-muted); }
.band-alt .quote figcaption span { color: var(--band-muted); }
.band-alt .btn-ghost { color: var(--band-ink); border-color: var(--band-line); }
.band-alt .quote-mark { color: var(--accent); }
.band-alt .card-icon { background: var(--band-bg); color: var(--accent); }
/* Band ichidagi kartalar ham band ranglariga o'tadi (aks holda to'qmatn to'q fonda qolardi). */
.band-alt .plan span:not(.plan-badge), .band-alt .plan-price span,
.band-alt .card span, .band-alt .work span, .band-alt .mod-card span { color: var(--band-muted); }
.band-alt .plan-badge { color: var(--accent-ink); }
.band-alt .cta {
  background:
    radial-gradient(100% 120% at 100% 0%, var(--glow-1), transparent 62%),
    radial-gradient(80% 120% at 0% 100%, var(--glow-2), transparent 60%),
    var(--band-surface);
  border-color: var(--band-line);
}
.band-alt .cta::after { background: linear-gradient(96deg, var(--band-surface) 10%, rgba(0, 0, 0, 0) 78%); }
.band-alt .contact-row { color: var(--band-muted); }
.band-alt .quote cite, .band-alt .quote-author { color: var(--band-ink); }
.band-alt .plan li svg { color: var(--accent); }
body.has-3d-world main > section { background: var(--veil); }
body.has-3d-world main > section.band-alt { background: var(--band-bg); }
/* Center hero: matn 3D obyekt ustida o'qilishi uchun shisha panel. */
body.has-3d-world .hero--center .hero-center {
  background: var(--veil);
  -webkit-backdrop-filter: blur(16px);
  backdrop-filter: blur(16px);
  border: 1px solid var(--line);
  border-radius: calc(var(--radius) + 8px);
  padding: clamp(24px, 4vw, 48px);
  max-width: 900px;
  margin-inline: auto;
  box-shadow: var(--shadow);
}
body.has-3d-world main > section.modules-section,
body.has-3d-world main > section.modules-section.band-alt { background: var(--bg); }
.hero-art, .cta-art, .hero-photo { will-change: transform; }
.hero--split .hero-visual .hero-art {
  width: 100%; height: auto; border-radius: calc(var(--radius) + 6px);
  border: 1px solid var(--line); box-shadow: var(--shadow); transform: rotate(-1.5deg);
}
@keyframes kenburns {
  from { scale: 1.02; }
  to { scale: 1.075; }
}
.hero-art, .hero-photo { animation: kenburns 22s ease-in-out infinite alternate; }
.tilt { position: relative; }
.tilt::after {
  content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none;
  opacity: 0; transition: opacity 0.25s ease;
  background: radial-gradient(360px circle at var(--glare-x, 50%) var(--glare-y, 50%), rgba(255, 255, 255, 0.2), transparent 62%);
}
.tilt.is-tilting::after { opacity: 1; }
.modules-section { background: var(--bg); }
.modules-section .mod-card { color: var(--ink); }
.work-thumb--photo-missing {
  background: linear-gradient(135deg, var(--surface-1, var(--surface)), var(--surface-2, var(--surface)));
  border: 1px solid var(--line);
}
/* Planshet (721-960px): uzun brend/menyu sig'masa — menyu ham tushadi. */
@media (max-width: 960px) {
  .nav { gap: 12px; }
  .brand { min-width: 0; }
  .brand-text { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .nav-links {
    position: absolute; top: 74px; left: 0; right: 0;
    display: grid; gap: 0; padding: 8px 20px 18px;
    background: var(--bg); border-bottom: 1px solid var(--line);
    transform: translateY(-8px); opacity: 0; pointer-events: none;
    transition: opacity 0.18s ease, transform 0.18s ease;
    z-index: 40;
  }
  body.nav-open .nav-links { opacity: 1; transform: none; pointer-events: auto; }
  .nav-links a { padding: 12px 0; font-size: 1rem; border-bottom: 1px solid var(--line); }
  .nav-links a:last-child { border-bottom: 0; }
  .nav-cta { display: block; margin-top: 8px; color: var(--accent) !important; }
  .nav-toggle { display: block; }
  .nav-actions .btn-primary { display: none; }
}
"""


def _mix_hex(first: str, second: str, ratio: float) -> str:
    """Ikki #RRGGBB rangni aralashtiradi (ratio 0..1 — ikkinchi rang ulushi)."""
    a = (first or "#000000").lstrip("#")
    b = (second or "#FFFFFF").lstrip("#")
    if len(a) != 6 or len(b) != 6:
        return first
    out = []
    for index in (0, 2, 4):
        left = int(a[index:index + 2], 16)
        right = int(b[index:index + 2], 16)
        out.append(max(0, min(255, int(round(left * (1 - ratio) + right * ratio)))))
    return "#%02X%02X%02X" % tuple(out)


def _band_tokens(theme: Dict[str, Any]) -> Dict[str, str]:
    """Muqobil band tokenlari: yorug'↔to'q kontrast ritmi (WCAG AA)."""
    colors = theme["colors"]
    explicit = theme.get("bands")
    if isinstance(explicit, dict) and explicit.get("bg") and explicit.get("ink"):
        band = dict(explicit)
    else:
        dark_page = _luminance(colors["bg"]) < 0.4
        if dark_page:
            band = {"bg": "#EEF1F5", "surface": "#FFFFFF", "ink": "#0D1117", "line": "rgba(13,17,23,0.12)"}
        else:
            band = {"bg": colors["ink"], "surface": _mix_hex(colors["ink"], "#FFFFFF", 0.08),
                    "ink": colors["bg"], "line": _hex_to_rgba(colors["bg"], 0.16)}
    for key in ("bg", "surface", "ink"):
        value = str(band.get(key) or colors["bg"])
        if not (value.startswith("#") and len(value) in (4, 7)):
            band[key] = colors["bg"]
    if not band.get("line"):
        band["line"] = _hex_to_rgba(band["ink"], 0.16)
    muted = str(band.get("muted") or "")
    if not muted or _contrast_ratio(muted, band["bg"]) < 4.5:
        for candidate in (colors["muted"], colors["ink"], colors["bg"], "#FFFFFF", "#111111"):
            if _contrast_ratio(candidate, band["bg"]) >= 4.5:
                muted = candidate
                break
        band["muted"] = muted or ("#FFFFFF" if _luminance(band["bg"]) < 0.4 else "#111111")
    if _contrast_ratio(band["ink"], band["surface"]) < 4.5:
        band["surface"] = band["bg"]
    return {
        "bg": band["bg"], "surface": band["surface"], "ink": band["ink"],
        "muted": band["muted"], "line": band["line"],
    }


def _scene_library_js() -> str:
    """`backend/assets/scenes/*.js` registrini bitta skriptga yig'adi."""
    chunks: List[str] = []
    try:
        names = sorted(name for name in os.listdir(_SCENES_DIR) if name.endswith(".js"))
    except OSError:
        return ""
    for name in names:
        try:
            with open(os.path.join(_SCENES_DIR, name), encoding="utf-8") as handle:
                chunks.append(handle.read())
        except OSError:
            continue
    return "\n".join(chunks)

LOGGER = logging.getLogger("conduit.site")
# 58.7: sayt ichiga ko'chiriladigan GLB chegarasi (web uchun yetarli, repo shishmaydi).
MAX_SITE_MODEL_BYTES = int(
    os.environ.get("CONDUIT_SITE_MODEL_MAX_BYTES", str(25 * 1024 * 1024))
)


def _bundled_asset(rel_path: str) -> str:
    """Repo ichidagi qo'shimcha fayl (68-bo'lim: anime.js, motion.js).

    Sayt oflayn bo'lishi kerak, shuning uchun kutubxona CDN'dan emas, shu
    yerdan o'qiladi va yaratilgan saytga nusxalanadi.
    """
    try:
        with open(os.path.join(_ASSETS_DIR, rel_path), encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


# ---------------------------------------------------------------------------
# 0b. 92.7: mahalliy shriftlar (WOFF2, SIL OFL 1.1)
# ---------------------------------------------------------------------------

# Har bir tema oilasi uchun `backend/assets/fonts/` dagi WOFF2 fayl (latin
# subset, variable 400..700). Google Fonts havolasi o'rniga sayt ichiga
# nusxalanadi va `@font-face` bilan ulanadi — sayt tarmoqsiz ham to'g'ri
# ko'rinadi, litsenziya fayli (`<slug>.OFL.txt`) yonida saqlanadi.
FONT_FILES: Dict[str, str] = {
    "Sora": "sora.woff2",
    "Space Grotesk": "space-grotesk.woff2",
    "Plus Jakarta Sans": "plus-jakarta-sans.woff2",
    "Playfair Display": "playfair-display.woff2",
    "Outfit": "outfit.woff2",
    "Bricolage Grotesque": "bricolage-grotesque.woff2",
    "Inter": "inter.woff2",
}


def font_file(family: str) -> str:
    """Tema shrift oilasi uchun WOFF2 fayl nomi (topilmasa "")."""
    return FONT_FILES.get(str(family or ""), "")


def font_asset_paths(brief: Dict[str, Any]) -> List[str]:
    """Saytga nusxalanadigan shrift fayllari (`assets/fonts/...`)."""
    fonts = (brief.get("theme") or {}).get("fonts") or ("", "")
    paths: List[str] = []
    for family in fonts:
        name = font_file(family)
        rel = f"assets/fonts/{name}"
        if name and rel not in paths:
            paths.append(rel)
    return paths


def font_preloads_html(display_font: str, body_font: str) -> str:
    """`<head>` uchun `preload` havolalari (mahalliy WOFF2)."""
    tags: List[str] = []
    for family in (display_font, body_font):
        name = font_file(family)
        if not name or any(f'fonts/{name}"' in tag for tag in tags):
            continue
        tags.append(
            f'<link rel="preload" href="assets/fonts/{name}" as="font" type="font/woff2" crossorigin>'
        )
    return "\n".join(tags)


def font_face_css(display_font: str, body_font: str) -> str:
    """`@font-face` bloki — saytga nusxalangan WOFF2 fayllar uchun."""
    rules: List[str] = []
    seen: set = set()
    for family in (display_font, body_font):
        name = font_file(family)
        if not name or name in seen:
            continue
        seen.add(name)
        rules.append(
            "@font-face {\n"
            f'  font-family: "{family}";\n'
            f'  src: url("fonts/{name}") format("woff2");\n'
            "  font-weight: 400 700;\n"
            "  font-style: normal;\n"
            "  font-display: swap;\n"
            "}"
        )
    return "\n".join(rules)


# ---------------------------------------------------------------------------
# 1. Dizayn tizimlari (soha bo'yicha tayyor tema)
# ---------------------------------------------------------------------------

THEMES: Dict[str, Dict[str, Any]] = {
    "portfolio": {
        "fonts": ("Sora", "Inter"),
        "colors": {
            "bg": "#0B0D0C", "surface": "#121614", "ink": "#F2F6F1", "muted": "#9AA69D",
            "line": "rgba(242,246,241,0.10)", "accent": "#C9F26B", "accent_ink": "#10140C",
            "accent2": "#5EEAD4", "glow1": "rgba(201,242,107,0.22)", "glow2": "rgba(56,189,248,0.16)",
        },
        "radius": "18px",
    },
    "agency": {
        "fonts": ("Space Grotesk", "Inter"),
        "colors": {
            "bg": "#F6F4EF", "surface": "#FFFFFF", "ink": "#14130F", "muted": "#6B675C",
            "line": "rgba(20,19,15,0.10)", "accent": "#FF5B2E", "accent_ink": "#FFF7F4",
            "accent2": "#F59E0B", "glow1": "rgba(255,91,46,0.18)", "glow2": "rgba(20,19,15,0.06)",
        },
        "radius": "20px",
    },
    "saas": {
        "fonts": ("Plus Jakarta Sans", "Inter"),
        "colors": {
            "bg": "#070B18", "surface": "#0F1526", "ink": "#EAEFFB", "muted": "#94A0BD",
            "line": "rgba(234,239,251,0.10)", "accent": "#7C6BFF", "accent_ink": "#FFFFFF",
            "accent2": "#22D3EE", "glow1": "rgba(124,107,255,0.32)", "glow2": "rgba(34,211,238,0.20)",
        },
        "radius": "16px",
    },
    "restaurant": {
        "fonts": ("Playfair Display", "Inter"),
        "colors": {
            # 92.7: muted avval #6E7568 edi — bg fonda 4.39:1 (AA 4.5 dan past).
            "bg": "#FAF5EC", "surface": "#FFFDF8", "ink": "#1F2A20", "muted": "#5A6153",
            "line": "rgba(31,42,32,0.12)", "accent": "#1F5138", "accent_ink": "#F7F3E8",
            "accent2": "#B07C2E", "glow1": "rgba(201,154,71,0.24)", "glow2": "rgba(31,81,56,0.14)",
        },
        "radius": "22px",
    },
    "shop": {
        "fonts": ("Outfit", "Inter"),
        "colors": {
            "bg": "#FBF9F7", "surface": "#FFFFFF", "ink": "#171412", "muted": "#6F6862",
            "line": "rgba(23,20,18,0.10)", "accent": "#E11D48", "accent_ink": "#FFF6F7",
            "accent2": "#F97316", "glow1": "rgba(225,29,72,0.16)", "glow2": "rgba(23,20,18,0.06)",
        },
        "radius": "18px",
    },
    "event": {
        "fonts": ("Bricolage Grotesque", "Inter"),
        "colors": {
            "bg": "#0C0718", "surface": "#160E28", "ink": "#F4EEFF", "muted": "#A79BC4",
            "line": "rgba(244,238,255,0.12)", "accent": "#F0ABFC", "accent_ink": "#1A0B22",
            "accent2": "#FBBF24", "glow1": "rgba(240,171,252,0.26)", "glow2": "rgba(251,191,36,0.18)",
        },
        "radius": "20px",
    },
    "fitness": {
        "fonts": ("Sora", "Inter"),
        "colors": {
            "bg": "#0A0A0B", "surface": "#141416", "ink": "#F7F7F8", "muted": "#9A9AA2",
            "line": "rgba(247,247,248,0.12)", "accent": "#E6FF3D", "accent_ink": "#101010",
            "accent2": "#FF3B30", "glow1": "rgba(230,255,61,0.22)", "glow2": "rgba(255,59,48,0.16)",
        },
        "radius": "14px",
    },
    "barber": {
        "fonts": ("Space Grotesk", "Inter"),
        "colors": {
            "bg": "#0C0A09", "surface": "#17120F", "ink": "#F6EFE6", "muted": "#B6A99A",
            "line": "rgba(246,239,230,0.12)", "accent": "#C9A227", "accent_ink": "#141005",
            "accent2": "#B4472F", "glow1": "rgba(201,162,39,0.24)", "glow2": "rgba(180,71,47,0.18)",
        },
        "radius": "16px",
    },
    "education": {
        "fonts": ("Plus Jakarta Sans", "Inter"),
        "colors": {
            "bg": "#F4F7FB", "surface": "#FFFFFF", "ink": "#0F1B2D", "muted": "#5C6B80",
            "line": "rgba(15,27,45,0.10)", "accent": "#2563EB", "accent_ink": "#FFFFFF",
            "accent2": "#0EA5E9", "glow1": "rgba(37,99,235,0.16)", "glow2": "rgba(16,185,129,0.14)",
        },
        "radius": "18px",
    },
    "default": {
        "fonts": ("Space Grotesk", "Inter"),
        "colors": {
            "bg": "#0B0F14", "surface": "#111823", "ink": "#E9EFF8", "muted": "#94A3B8",
            "line": "rgba(233,239,248,0.10)", "accent": "#38BDF8", "accent_ink": "#05121A",
            "accent2": "#34D399", "glow1": "rgba(56,189,248,0.22)", "glow2": "rgba(16,185,129,0.16)",
        },
        "radius": "18px",
    },
}

# ---------------------------------------------------------------------------
# 2. Soha bo'yicha haqiqiy kontent (lorem ipsum emas)
# ---------------------------------------------------------------------------

_ICONS = {
    "layers": '<path d="M12 3 3 8l9 5 9-5-9-5Z"/><path d="m3 13 9 5 9-5"/>',
    "code": '<path d="m8 16-4-4 4-4"/><path d="m16 8 4 4-4 4"/>',
    "zap": '<path d="M13 2 4 14h6l-1 8 9-12h-6l1-8Z"/>',
    "shield": '<path d="M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6l-7-3Z"/><path d="m9 12 2 2 4-4"/>',
    "sparkles": '<path d="m12 3 1.9 4.7L18.6 9.6l-4.7 1.9L12 16.2l-1.9-4.7L5.4 9.6l4.7-1.9L12 3Z"/><path d="M18 16.5 18.8 18.4 20.7 19.2 18.8 20 18 21.9 17.2 20 15.3 19.2 17.2 18.4 18 16.5Z"/>',
    "chart": '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M2 20h20"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "users": '<path d="M16 20v-2a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="3"/><path d="M21 20v-2a4 4 0 0 0-3-3.9"/>',
    "heart": '<path d="M12 20s-7-4.3-7-9a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 4.7-7 9-7 9Z"/>',
    "leaf": '<path d="M4 20c0-8 5-13 16-14 0 11-6 15-13 15"/><path d="M4 20c4-4 8-6 12-7"/>',
    "star": '<path d="m12 3 2.6 5.7 6.2.7-4.6 4.2 1.3 6.1L12 16.8 6.5 19.7l1.3-6.1L3.2 9.4l6.2-.7L12 3Z"/>',
    "truck": '<path d="M3 7h11v9H3z"/><path d="M14 11h4l3 3v2h-7z"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
    "check": '<path d="m4 12 5 5L20 6"/>',
    "arrow": '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "phone": '<path d="M5 3h4l2 5-2.5 1.5a12 12 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2Z"/>',
    "pin": '<path d="M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11Z"/><circle cx="12" cy="10" r="2.5"/>',
    "shield-check": '<path d="M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6l-7-3Z"/><path d="m9 12 2 2 4-4"/>',
}

NICHES: Dict[str, Dict[str, Any]] = {
    "portfolio": {
        "label": "Portfolio",
        "brand": "Sardor Aliyev",
        "hero_badge": "Yangi loyihalarga ochiq — aprel",
        "note": "Brif bepul — 30 daqiqada loyiha hajmi va muddatini aniqlaymiz.",
        "features_title": "Dizayn, kod va foydalanuvchi — bitta qo'lda",
        "features_lede": "Har bosqich aniq natija bilan tugaydi: tadqiqot, prototip, topshirish.",
        "cta_title": "Loyihangiz haqida gaplashamizmi?",
        "cta_text": "Qisqa brif yuboring — 1 ish kuni ichida hajm, muddat va narx bo'yicha javob beraman.",
        "contact_hint": "Ish kunlari 9:00–18:00 javob beraman",
        "headline": "G'oyani esda qoladigan <span class=\"grad\">vizual tajribaga</span> aylantiraman",
        "subhead": "Mahsulot dizayni, brend identifikatsiyasi va tez ishlaydigan interfeyslar. Har bir loyiha aniq natija uchun quriladi — chiroyli maket bilan tugamaydi.",
        "primary": "Loyihalarni ko'rish",
        "secondary": "Hamkorlikni boshlash",
        "stats": [("48+", "Tugallangan loyiha"), ("7", "Yillik tajriba"), ("12", "Xalqaro mijoz"), ("98%", "Qaytib kelgan mijoz")],
        "features": [
            ("layers", "Dizayn tizimi", "Rang, shrift va komponentlar bir tizimga yig'iladi — sayt o'sganda ham tartib saqlanadi."),
            ("code", "Toza va tez kod", "Semantik HTML, yengil CSS, minimal JS. Sahifa bir sekunddan tez ochiladi."),
            ("users", "Foydalanuvchi bilan ishlash", "Intervyu, prototip va testlar orqali qarorlar taxmin emas, dalilga tayanadi."),
        ],
        "showcase": [
            ("Aurora — brend identifikatsiyasi", "Logotip, rang tizimi va 24 sahifalik uslub qo'llanmasi."),
            ("Parvoz — sayohat ilovasi", "Nolldan MVP: foydalanuvchi oqimi, prototip va dizayn tizimi."),
            ("Nexus — korporativ sayt", "Yangi vizual til va 40% tezroq yuklanadigan frontend."),
        ],
        "quote": ("Sardor maketni shunchaki chiroyli qilmadi — u bizning sotuvimizni oshirdigan qarorlarni taklif qildi. Natija birinchi oyda ko'rindi.", "Dilnoza Karimova", "Aurora asoschisi"),
        "faq": [
            ("Loyiha qancha vaqt oladi?", "Odatda 2–4 hafta: birinchi haftada tadqiqot va prototip, keyin dizayn va yakuniy topshirish."),
            ("Qanday materiallar kerak?", "Brend materiallari bo'lsa yaxshi, bo'lmasa — brif suhbati orqali birgalikda yig'amiz."),
            ("Narx qanday shakllanadi?", "Hajm va muddatga qarab. Aniq taklif brifdan keyin, yashirin to'lovlarsiz beriladi."),
        ],
    },
    "agency": {
        "label": "Agentlik",
        "brand": "Nova Studio",
        "hero_badge": "Yangi hamkorliklar uchun 2 joy bor",
        "note": "Birinchi uchrashuv bepul — 45 daqiqada taklif va muddatni aytamiz.",
        "features_title": "Strategiyadan saytgacha — bitta jamoa",
        "features_lede": "Bitta jamoa, bitta javobgar — vositachi va yo'qolgan xabarlarsiz.",
        "cta_title": "Keyingi loyihani birga boshlaymiz",
        "cta_text": "Vazifa va byudjetni aytib qo'ying — 1 ish kuni ichida kanal, muddat va taklif tayyorlaymiz.",
        "contact_hint": "Ish kunlari 9:00–18:00",
        "headline": "Brendingizni <span class=\"grad\">keyingi bosqichga</span> olib chiqamiz",
        "subhead": "Strategiya, dizayn va ishlab chiqish — bitta jamoada. Reklama kampaniyalari emas, o'lchanadigan natija uchun ishlaymiz.",
        "primary": "Loyihani muhokama qilish",
        "secondary": "Ishlarimiz",
        "stats": [("120+", "Tugallangan loyiha"), ("35", "Jamoa a'zosi"), ("9", "Yillik tajriba"), ("4.9", "Mijoz bahosi")],
        "features": [
            ("sparkles", "Brend strategiyasi", "Bozor, raqobat va auditoriya tahlili asosida aniq pozitsiya va xabar."),
            ("code", "Veb va mahsulot", "Dizayn tizimi, frontend va integratsiyalar — bitta jamoa, bitta javobgarlik."),
            ("chart", "O'sish marketingi", "Kontent, SEO va reklama: har bir kanal o'lchanadi va optimallashtiriladi."),
        ],
        "showcase": [
            ("Zamin — notarial byuro", "Yangi sayt va vizual til; murojaatlar 2.4 baravar oshdi."),
            ("Humo — logistika platformasi", "B2B kabinet, 3 tilda va real vaqtda kuzatuv."),
            ("Osh — milliy taomlar tarmog'i", "Franchayzing uchun yagona brend qo'llanmasi."),
        ],
        "quote": ("Jamoaning kuchli tomoni — gapirmasdan natijani ko'rsatishi. Har bir bosqichda aniq muddat va hisobot oldik.", "Jasur To'rayev", "Humo marketing direktori"),
        "faq": [
            ("Byudjet qanday belgilanadi?", "Loyiha hajmi va kanallar soniga qarab. Birinchi suhbatda taxminiy oraliq aytamiz."),
            ("Shartnoma va to'lov tartibi?", "Bosqichma-bosqich: 40% avans, 60% topshirishda. Har bir bosqich dalolatnoma bilan yopiladi."),
            ("Saytni o'zim boshqara olamanmi?", "Ha. Boshqaruv paneli va video qo'llanma bilan topshiramiz."),
        ],
    },
    "saas": {
        "label": "SaaS",
        "brand": "Flowdesk",
        "hero_badge": "14 kun bepul sinov — karta kerak emas",
        "note": "14 kun bepul sinov — karta talab qilinmaydi.",
        "features_title": "Kundalik ishni yengillashtiradigan uchta narsa",
        "features_lede": "Tez boshlash, xavfsizlik va ko'rinadigan natija — qolgani keyin.",
        "cta_title": "Karta kerak emas — 14 kun bepul sinang",
        "cta_text": "Ro'yxatdan o'tish 2 daqiqa oladi. Istalgan vaqtda bekor qilasiz.",
        "contact_hint": "Yordam: ish kunlari 9:00–18:00",
        "headline": "Jamoangiz ishini <span class=\"grad\">bir joyga</span> jamlang",
        "subhead": "Vazifalar, hujjatlar va muloqot — bitta tez panelda. Kunlik 30 daqiqa vaqtni tejaydigan ish oqimi.",
        "primary": "Bepul sinab ko'rish",
        "secondary": "Demo ko'rish",
        "stats": [("12k+", "Faol foydalanuvchi"), ("99.98%", "Ishlash vaqti"), ("40%", "Tezroq topshirish"), ("4.8/5", "Foydalanuvchi bahosi")],
        "features": [
            ("zap", "Tez ishga tushish", "Ro'yxatdan o'tishdan birinchi loyihagacha 3 daqiqa. Karta talab qilinmaydi."),
            ("shield-check", "Xavfsizlik", "Ma'lumot shifrlangan, har bir amal jurnalda. Rollar va ruxsatlar egiluvchan."),
            ("chart", "Aniq analitika", "Jamoa yuklamasi, muddatlar va to'siqlar — bitta ekranda, real vaqtda."),
        ],
        "showcase": [
            ("Vazifalar boshqaruvi", "Kanban, sprint va avtomatik eslatmalar bir oqimda."),
            ("Hujjatlar markazi", "Birgalikda tahrirlash, versiyalar tarixi va izohlar."),
            ("Hisobotlar", "Har hafta avtomatik jamlanadigan yakuniy hisobot."),
        ],
        "quote": ("Jamoamiz yig'ilishlarga kamroq, ishga ko'proq vaqt sarflay boshladi. Hisobotlar o'zi yig'iladi.", "Aziza Rahimova", "Mahsulot rahbari, Orbit"),
        "faq": [
            ("Bepul rejada nima bor?", "3 foydalanuvchi, cheksiz vazifa va 2 GB saqlash. Muddat cheklanmagan."),
            ("Ma'lumotlarni ko'chirish qiyinmi?", "Yo'q. CSV import va Notion/Trello'dan ko'chirish vositasi mavjud."),
            ("To'lovni bekor qilsam bo'ladimi?", "Ha, istalgan vaqtda. Qolgan davr uchun pul qaytariladi."),
        ],
    },
    "restaurant": {
        "label": "Restoran",
        "brand": "Zafar Osh Markazi",
        "hero_badge": "Bugun kechki stollar mavjud",
        "note": "Dam olish kuni stolni 2 kun oldin band qilishni tavsiya qilamiz.",
        "features_title": "Nega mehmonlar qaytib keladi",
        "features_lede": "Mahsulot, jarayon va joy — mehmon uchun muhim bo'lgan uchta narsa.",
        "cta_title": "Stol band qilish",
        "cta_text": "Telefon yoki Telegram orqali yozing — bo'sh joyni darhol tasdiqlaymiz.",
        "contact_hint": "Har kuni 10:00–23:00 ochiq",
        "headline": "Har bir taom — <span class=\"grad\">an'ana va yangilik</span> uyg'unligi",
        "subhead": "Ochiq o'tinda pishirilgan taomlar, mavsumiy mahsulotlar va mehmondo'stlik. Oilaviy kechalar va tantanalar uchun ham joy bor.",
        "primary": "Stol band qilish",
        "secondary": "Menyuni ko'rish",
        "stats": [("24", "Yillik tajriba"), ("80+", "Taomlar"), ("4.9", "Mehmon bahosi"), ("3", "Filial")],
        "features": [
            ("leaf", "Mavsumiy mahsulot", "Har kuni bozordan keltiriladigan yangi sabzavot va go'sht. Muzlatilgan yarim tayyor mahsulot yo'q."),
            ("sparkles", "Ochiq oshxona", "Taom tayyorlanishini ko'z bilan ko'rish mumkin — jarayon yashirin emas."),
            ("users", "Tantanalar", "To'y, tug'ilgan kun va korporativ kechalar uchun 120 kishilik alohida zal."),
        ],
        "showcase": [
            ("Tandir oshi", "An'anaviy usulda, 4 soat davomida pishiriladi."),
            ("Qo'zi qovurma", "Ochiq o'tinda, mavsumiy ko'katlar bilan."),
            ("Uy shirinliklari", "Har kuni yangi tayyorlanadi, konservantsiz."),
        ],
        "quote": ("Bu yerda taom shunchaki mazali emas — har safar bir xil sifat. Shu narsa bizni qaytarib keladi.", "Nodira va Bekzod", "Doimiy mehmonlar"),
        "faq": [
            ("Stolni oldindan band qilsa bo'ladimi?", "Ha, telefon yoki sayt orqali. Dam olish kunlari 2 kun oldin band qilishni tavsiya qilamiz."),
            ("Yetkazib berish bormi?", "Ha, shahar markazi bo'ylab 45 daqiqa ichida."),
            ("To'y uchun zal bormi?", "Ha, 120 kishigacha. Menyu va bezatishni birgalikda tanlaymiz."),
        ],
    },
    "shop": {
        "label": "Do'kon",
        "brand": "Meros Market",
        "hero_badge": "Bugun buyurtma — ertaga eshikka",
        "note": "300 000 so'mdan yuqori xaridga yetkazib berish bepul.",
        "features_title": "Nega bizdan xarid qilishadi",
        "features_lede": "Yetkazib berish, kafolat va yordam — xariddan keyin ham.",
        "cta_title": "Buyurtmangizni qabul qilamiz",
        "cta_text": "Katalogdan tanlang yoki yozib qo'ying — buyurtmani telefon orqali tasdiqlaymiz.",
        "contact_hint": "Buyurtmalar: dushanba–shanba 9:00–19:00",
        "headline": "Kundalik kerakli narsalar — <span class=\"grad\">halol narxda</span>",
        "subhead": "Uy, oshxona va sovg'alar uchun tanlangan mahsulotlar. Sotuvdan keyingi xizmat va 14 kunlik qaytarish kafolati.",
        "primary": "Katalogni ko'rish",
        "secondary": "Maslahat olish",
        "stats": [("1 200+", "Mahsulot turi"), ("24 soat", "Yetkazib berish"), ("14 kun", "Qaytarish"), ("4.8", "Xaridor bahosi")],
        "features": [
            ("truck", "Tez yetkazib berish", "Shahar bo'ylab bir kunda yetkazamiz, 300 000 so'mdan yuqori xaridga bepul."),
            ("shield", "Kafolat", "Har bir mahsulot uchun rasmiy kafolat va 14 kunlik qaytarish huquqi."),
            ("phone", "Yordam", "Telegram va telefon orqali haqiqiy operator — bot emas."),
        ],
        "showcase": [
            ("Uy uchun", "Idish-tovoq, to'qimachilik va saqlash yechimlari."),
            ("Oshxona", "Sifatli pichoq, kostryulka va kichik texnika."),
            ("Sovg'alar", "Tayyor sovg'a to'plamlari va chiroyli qadoqlash."),
        ],
        "quote": ("Buyurtma ertasi kuni yetib keldi, qadoqlash ham tartibli. Endi uy uchun kerakli narsalarni shu yerdan olaman.", "Malika Sattorova", "Xaridor"),
        "faq": [
            ("To'lov qanday amalga oshiriladi?", "Naqd, karta yoki yetkazib berishda to'lov. Onlayn to'lov ham mavjud."),
            ("Mahsulotni qaytarish mumkinmi?", "Ha, 14 kun ichida, qadoqlash saqlangan bo'lsa."),
            ("Chegirmalar bormi?", "Telegram kanalimizda haftalik aksiyalar e'lon qilinadi."),
        ],
    },
    "event": {
        "label": "Tadbir",
        "brand": "Nexus Summit",
        "hero_badge": "Erta ro'yxat 20-maygacha — joylar cheklangan",
        "note": "Guruh uchun 5+ chiptada 15% chegirma.",
        "features_title": "Nega bu yilgi sammit boshqacha",
        "features_lede": "Amaliyot, tanishuv va yozuvlar — chiptaga kiradi.",
        "cta_title": "Chiptani hoziroq band qiling",
        "cta_text": "Guruh uchun 5+ chiptada 15% chegirma, kompaniyaga rasmiy hisob-faktura beriladi.",
        "contact_hint": "Chipta va hamkorlik: ish kunlari 10:00–19:00",
        "headline": "Kelajak texnologiyalari haqida <span class=\"grad\">bir kunda</span>",
        "subhead": "12 ma'ruza, 4 amaliy seminar va 600 nafar mutaxassis bilan tanishuv. Toshkent, 18–19 aprel.",
        "primary": "Chipta olish",
        "secondary": "Dasturni ko'rish",
        "stats": [("600", "Ishtirokchi"), ("12", "Ma'ruzachi"), ("2 kun", "Dastur"), ("4", "Seminar")],
        "features": [
            ("zap", "Amaliy seminar", "Nazariya emas — o'z noutbukingizda bajariladigan mashqlar."),
            ("users", "Tanishuv", "Ishtirokchilar profili va tarmoq uchrashuvlari uchun alohida zona."),
            ("star", "Yozuvlar", "Barcha ma'ruzalar 2 hafta ichida ishtirokchilarga yuboriladi."),
        ],
        "showcase": [
            ("1-kun: AI amaliyotda", "Mahsulot jamoalari uchun real keyslar."),
            ("2-kun: Mahsulot dizayni", "Tadqiqotdan prototipgacha bo'lgan yo'l."),
            ("Kechki networking", "Startap va investorlar uchrashuvi."),
        ],
        "quote": ("O'tgan yilgi seminaradan keyin jamoamizga ikkita yangi ish oqimini olib kirdik. Amaliy qismi juda kuchli.", "Rustam Qodirov", "CTO, Beeline Uzbekistan"),
        "faq": [
            ("Chipta narxi qancha?", "Standart — 450 000 so'm, talabalar uchun 250 000 so'm. Guruh chegirmasi mavjud."),
            ("Onlayn ishtirok bormi?", "Ha, to'liq translyatsiya va yozuvlar bilan."),
            ("Hisob-faktura beriladimi?", "Ha, kompaniya nomiga rasmiy hujjatlar tayyorlanadi."),
        ],
    },
    "fitness": {
        "label": "Fitnes",
        "brand": "Atlas Gym",
        "hero_badge": "Birinchi mashg'ulot bepul — bugun",
        "note": "Birinchi mashg'ulot bepul — tana tahlili bilan.",
        "features_title": "Natijaga olib keladigan tizim",
        "features_lede": "Reja, nazorat va jamoa — uch oyda ko'rinadigan natija.",
        "cta_title": "Birinchi mashg'ulotga yoziling",
        "cta_text": "Qulay vaqtni tanlang — tana tahlili bilan birinchi mashg'ulot bepul.",
        "contact_hint": "Dushanba–shanba 6:00–23:00",
        "headline": "Kuchliroq bo'lish <span class=\"grad\">bugundan</span> boshlanadi",
        "subhead": "Shaxsiy trener, ozuqaviy reja va haftalik nazorat. Birinchi mashg'ulot bepul.",
        "primary": "Bepul mashg'ulot",
        "secondary": "Tariflar",
        "stats": [("900+", "A'zo"), ("12", "Trener"), ("6:00–23:00", "Ish vaqti"), ("4.9", "Baho")],
        "features": [
            ("zap", "Shaxsiy reja", "Maqsad va tayyorgarlikka qarab tuzilgan haftalik dastur."),
            ("heart", "Nazorat", "Har oy o'lchov va tuzatish: natija raqamlarda ko'rinadi."),
            ("users", "Jamoa", "Guruh mashg'ulotlari va motivatsiya uchun hamjamiyat."),
        ],
        "showcase": [
            ("Kuch zali", "Erkin og'irliklar va 40 dan ortiq trenajyor."),
            ("Funksional zona", "Crossfit, arqon va halqa uchun alohida maydon."),
            ("Tiklanish", "Sauna va cho'zilish zali."),
        ],
        "quote": ("6 oyda 14 kg tashladim, eng muhimi — tizimli odat paydo bo'ldi. Trener har hafta rejani tuzatib bordi.", "Sardor M.", "A'zo"),
        "faq": [
            ("Birinchi mashg'ulot qanday o'tadi?", "Tanishuv, tana tahlili va sinov mashqi — bepul, majburiyatsiz."),
            ("Muzlatish mumkinmi?", "Ha, oyiga 10 kungacha, oldindan xabar bergansiz."),
            ("Dush va shkaf bormi?", "Ha, barcha tariflarda bepul."),
        ],
    },
    "barber": {
        "label": "Sartaroshxona",
        "brand": "Sardor Barber",
        "hero_badge": "Bugun 3 ta bo'sh vaqt bor",
        "note": "Telegram orqali 1 daqiqada navbat oling.",
        "features_title": "Sifatni ushlab turadigan uch narsa",
        "features_lede": "Usta, steril asbob va aniq vaqt — har tashrifda bir xil.",
        "cta_title": "Navbatingizni oling",
        "cta_text": "Usta va vaqtni tanlang — Telegram orqali 1 daqiqada tasdiqlanadi.",
        "contact_hint": "Dushanba–shanba 9:00–21:00",
        "headline": "Soch va soqol — <span class=\"grad\">aniq qo'lda</span>",
        "subhead": "Tajribali ustalar, steril asboblar va aniq vaqt. Navbatsiz, oldindan yozilish bilan.",
        "primary": "Navbat olish",
        "secondary": "Narxlar",
        "stats": [("12", "Usta"), ("9:00–21:00", "Ish vaqti"), ("25 daq", "O'rtacha xizmat"), ("4.9", "Baho")],
        "features": [
            ("star", "Tajribali usta", "Har usta kamida 5 yillik amaliyot bilan ishlaydi."),
            ("shield-check", "Steril asbob", "Har mijozdan keyin asboblar alohida sterillanadi."),
            ("clock", "Aniq vaqt", "Oldindan yozilgan vaqtda, kutishsiz qabul qilinadi."),
        ],
        "showcase": [
            ("Klassik soch olish", "Mashina va qaychi bilan, yuvish va styling bilan."),
            ("Soqol modellashtirish", "Issiq sochiq, ustara va parvarish."),
            ("Bolalar uchun", "O'yin burchagi va sabrli ustalar."),
        ],
        "quote": ("Uch yildan beri shu yerga kelaman. Har safar bir xil sifat va hech qanday kutish yo'q.", "Jasur T.", "Doimiy mijoz"),
        "faq": [
            ("Navbat oldindan kerakmi?", "Ha, telefon yoki Telegram orqali yozilish tavsiya etiladi."),
            ("Qaysi to'lov usullari bor?", "Naqd, karta va o'tkazma."),
            ("Bolalar uchun alohida usta bormi?", "Ha, bolalar bilan ishlashga o'rgatilgan ustalar bor."),
        ],
    },
    "education": {
        "label": "Ta'lim",
        "brand": "Bilim Markazi",
        "hero_badge": "Yangi guruh — 12-martdan",
        "note": "Birinchi 2 darsdan keyin yoqmasa — to'liq qaytarish.",
        "features_title": "Natijaga ishlaydigan o'quv tizimi",
        "features_lede": "Kichik guruh, real loyiha va ishga joylashishga yordam.",
        "cta_title": "Yangi guruhga yoziling",
        "cta_text": "Yo'nalishni tanlang — guruh jadvali va to'lov shartlarini yuboramiz.",
        "contact_hint": "Qabul: dushanba–shanba 9:00–20:00",
        "headline": "Amaliy ko'nikmalar <span class=\"grad\">3 oyda</span>",
        "subhead": "Kichik guruhlar, real loyihalar va ish topishga yordam. Har dars yozib olinadi.",
        "primary": "Kursga yozilish",
        "secondary": "Dasturni ko'rish",
        "stats": [("2 400+", "Bitiruvchi"), ("87%", "Ishga joylashish"), ("12", "Kurs"), ("4.9", "Baho")],
        "features": [
            ("users", "Kichik guruh", "10 kishigacha — har bir savol javobsiz qolmaydi."),
            ("code", "Real loyiha", "Kurs oxirida portfolioga qo'yiladigan tugallangan ish."),
            ("shield-check", "Kafolat", "Birinchi 2 darsdan keyin yoqmasa — to'liq qaytarish."),
        ],
        "showcase": [
            ("Frontend", "HTML, CSS, JavaScript va React asoslari."),
            ("Grafik dizayn", "Figma, tipografiya va brend tizimlari."),
            ("Ma'lumotlar tahlili", "Excel, SQL va vizualizatsiya."),
        ],
        "quote": ("Kursdan keyin 2 oy ichida ishga joylashdim. Eng foydali qismi — real loyiha ustida ishlash bo'ldi.", "Gulnora Ismoilova", "Bitiruvchi"),
        "faq": [
            ("To'lov bo'lib to'lansa bo'ladimi?", "Ha, 3 qismga bo'lish mumkin, qo'shimcha to'lovsiz."),
            ("Darslar qaysi vaqtda?", "Ertalabki va kechki guruhlar, shuningdek dam olish kunlari."),
            ("Sertifikat beriladimi?", "Ha, yakuniy loyiha himoyasidan keyin."),
        ],
    },
    "default": {
        "label": "Biznes",
        "brand": "Yangi Brend",
        "hero_badge": "Bepul konsultatsiya — 20 daqiqa",
        "note": "Bepul konsultatsiya — 20 daqiqada javob beramiz.",
        "features_title": "Nima uchun biz bilan ishlashadi",
        "features_lede": "Aniq xabar, tez ishlash va ishonch — bitta saytda.",
        "cta_title": "Loyihangiz haqida gaplashamiz",
        "cta_text": "Bir xabar yuboring — 1 ish kuni ichida muddat va narx bilan javob beramiz.",
        "contact_hint": "Ish kunlari 9:00–18:00 javob beramiz",
        "headline": "Ishingizni <span class=\"grad\">aniq va ishonchli</span> ko'rsatamiz",
        "subhead": "Sizning sohangiz uchun qurilgan tez, moslashuvchan va tushunarli sayt. Kontent, tuzilma va dizayn — bir tizimda.",
        "primary": "Bog'lanish",
        "secondary": "Batafsil",
        "stats": [("10+", "Yillik tajriba"), ("250+", "Mijoz"), ("4.9", "Baho"), ("24/7", "Qo'llab-quvvatlash")],
        "features": [
            ("sparkles", "Aniq xabar", "Bir ekranda nima taklif qilayotganingiz va nega ishonish kerakligi."),
            ("zap", "Tez ishlash", "Mobil tarmoqda ham tez ochiladigan yengil sahifalar."),
            ("shield-check", "Ishonch", "Haqiqiy natijalar, mijoz fikrlari va shaffof narx."),
        ],
        "showcase": [
            ("Xizmatlar", "Har bir yo'nalish bo'yicha qisqa va tushunarli tavsif."),
            ("Natijalar", "Raqamlarda ko'rinadigan ish natijalari."),
            ("Jarayon", "Boshidan oxirigacha shaffof qadamlar."),
        ],
        "quote": ("Sayt ishga tushgandan keyin murojaatlar sezilarli oshdi. Eng muhimi — mijozlar nima taklif qilayotganimizni darhol tushunadi.", "Mijoz", "Hamkor"),
        "faq": [
            ("Qancha vaqtda tayyor bo'ladi?", "Oddiy sayt 3–7 kun, kattaroq loyiha 2–3 hafta."),
            ("Kontent kim tayyorlaydi?", "Matnlarni birgalikda yozamiz yoki siz bergan material asosida joylashtiramiz."),
            ("Keyinchalik o'zgartirish mumkinmi?", "Ha, sayt tuzilishi oddiy va tahrirlash uchun tushunarli."),
        ],
    },
}

# 92.5: shablon (generic) matn — nishaga aloqasi bo'lmagan SaaS uslubidagi
# iboralar. Avval bular barcha saytga qotib qolgan edi (restoran saytida ham
# "birinchi qadam bepul"); endi matn NICHES dan olinadi, bu iboralar esa
# `site_quality` tomonidan ushlanadi.
GENERIC_COPY: Tuple[str, ...] = (
    "Birinchi qadam bepul",
    "24 soat ichida",
    "reja va aniq taklif",
    "Boshlashga tayyormisiz",
    "Ishonch bilan tanlash uchun uchta sabab",
    "Har bir detal sizga vaqt va natija tejash uchun qurilgan",
)

_NICHE_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    # Restoran birinchi turadi: "kofe va nonushta" kabi iboralar "studio"
    # so'zidan ustun bo'lishi kerak (aks holda kafe sayti agentlik bo'lib qoladi).
    ("restaurant", (
        "restoran", "kafe", "cafe", "café", "oshxona", "taom", "menyu", "choyxona",
        "fast food", "pitsa", "burger", "kofe", "coffee", "qahva", "nonushta",
        "breakfast", "brunch", "nonvoy", "bakery", "qandolat", "shirinlik", "desert",
        "osh", "milliy taom",
    )),
    ("fitness", ("fitnes", "sport zal", "trener", "yoga", "gym", "mashq")),
    # 65-bo'lim: "Barber Shop" ichidagi "shop" so'zi sartaroshxonani do'kon
    # qilib yuborardi (oziq-ovqat fotolari, "halol narxda" matni). Sartarosh
    # qoidalari do'kondan OLDIN tekshiriladi.
    ("barber", ("barber", "barbershop", "sartarosh", "soch olish", "soqol", "soch turmak", "salon")),
    ("education", ("kurs", "o'quv", "ta'lim", "maktab", "universitet", "repetitor", "o'qituvchi")),
    ("shop", ("do'kon", "dokon", "magazin", "shop", "store", "e-commerce", "onlayn savdo", "mahsulot sot")),
    ("event", ("event", "tadbir", "konferens", "festival", "to'y", "marosim", "summit", "konsert")),
    ("saas", ("saas", "startup", "platforma", "crm", "dashboard", "ilova", "dastur", "servis")),
    ("portfolio", ("portfolio", "shaxsiy sayt", "rezyume", "cv", "fotograf", "freelancer", "men haqimda")),
    ("agency", ("agentlik", "studiya", "studio", "kompaniya", "korporativ", "brend", "reklama", "xizmat ko'rsat")),
]

_COLOR_WORDS = {
    "qizil": "#DC2626", "red": "#DC2626", "ko'k": "#2563EB", "kok": "#2563EB", "blue": "#2563EB",
    "yashil": "#16A34A", "green": "#16A34A", "sariq": "#EAB308", "yellow": "#EAB308",
    "binafsha": "#7C3AED", "purple": "#7C3AED", "violet": "#7C3AED", "pushti": "#DB2777",
    "pink": "#DB2777", "to'q sariq": "#EA580C", "orange": "#EA580C", "cyan": "#06B6D4",
    "oltin": "#C99A47", "gold": "#C99A47", "neon": "#C9F26B", "to'q yashil": "#1F5138",
}

# ---------------------------------------------------------------------------
# 3. Talabni o'qish
# ---------------------------------------------------------------------------


def detect_niche(goal: str) -> str:
    """Talab matnidan sohani aniqlaydi (aniq kalit so'z bo'lmasa — default).

    Kalit so'zlar so'z chegarasi bilan qidiriladi: aks holda "frontend
    dasturchiman" → `dastur` → noto'g'ri `saas` deb aniqlanardi.
    """
    low = (goal or "").lower()
    for niche, keys in _NICHE_KEYWORDS:
        for key in keys:
            if re.search(r"\b" + re.escape(key) + r"\b", low):
                return niche
    return "default"


def _clean_brand_phrase(phrase: str) -> str:
    """Brend iborasidan umumiy so'zlarni olib tashlaydi ("Bloom agentlik" -> "Bloom").

    Katta harf bilan yozilgan so'z brendning bir qismi bo'lishi mumkin
    ("Nexus Studio"), shuning uchun faqat kichik harfli umumiy so'zlar olinadi.
    """
    words = phrase.split()
    while words and words[-1][:1].islower() and words[-1].lower().strip(".,-—:'\"") in _BRAND_TAIL_WORDS:
        words.pop()
    return " ".join(words).strip(" .,-—:")


def _detect_brand(goal: str, niche: str) -> str:
    """Brend nomini talabdan oladi.

    Eng ko'p uchraydigan shakl — "<Brend> uchun sayt": qo'shtirnoq ham,
    "nomli" ham yo'q. Avval bu shakl olinadi, aks holda foydalanuvchi o'z
    brendini yozsa ham soha standarti ("Nova Studio") chiqib qolardi.
    """
    patterns = [
        r"[\"'«“]([^\"'»”]{2,40})[\"'»”]",
        # "Nexus nomli restoran" — nom "nomli" dan OLDIN turadi.
        r"([A-Za-z0-9'’\-]+(?:\s+[A-Za-z0-9'’\-]+)?)\s+(?:nomli|nomlangan|deb nomlangan)",
        # "Kapitan Coffee uchun sayt", "Zafar osh markazi sayti" — tabiiy shakllar.
        # Ibora katta harf bilan boshlanadi, keyingi so'zlar kichik bo'lishi mumkin.
        r"([A-Z][\w'’\-]*(?:\s+[\w'’\-]+){0,3})\s+(?:uchun|sayti)\b",
        r"(?:nomi|brendi)\s*[:\-]\s*([A-Za-z0-9'’\- ]{2,40})",
        r"(?:ismim|men)\s+([A-Z][A-Za-z'’\-]+(?:\s+[A-Z][A-Za-z'’\-]+)?)",
        r"\bfor\s+([A-Z][A-Za-z0-9'’\- ]{2,30})",
    ]
    for pattern in patterns:
        match = re.search(pattern, goal or "")
        if match:
            value = _clean_brand_phrase(match.group(1))
            if value and value.lower() not in _BRAND_STOPWORDS:
                return value[:40]
    return NICHES[niche]["brand"]


# Brend iborasining oxirida qolib ketadigan umumiy so'zlar.
_BRAND_TAIL_WORDS = frozenset({
    "sayt", "sayti", "website", "web", "agentlik", "studiya", "studio",
    "restoran", "kafe", "cafe", "dokon", "do'kon", "kompaniya", "brend",
    "biznes", "loyiha", "klub", "salon", "markaz",
})

# "Menga sayt uchun ..." kabi shakllar brend emas — ular filtrlanadi.
_BRAND_STOPWORDS = frozenset({
    "sayt", "sayti", "website", "web", "men", "menga", "biz", "bizga", "siz",
    "sizga", "kompaniya", "brend", "loyiha", "studio", "studiya", "agentlik",
    "kafe", "restoran", "dokon", "do'kon", "kurs", "klub", "salon",
})


def _detect_accent(goal: str) -> Optional[str]:
    """Talabdagi rangni oladi (hex yoki rang nomi)."""
    hex_match = re.search(r"#([0-9a-fA-F]{6})\b", goal or "")
    if hex_match:
        return "#" + hex_match.group(1).upper()
    low = (goal or "").lower()
    for word in sorted(_COLOR_WORDS, key=len, reverse=True):
        if re.search(r"\b" + re.escape(word) + r"\b", low):
            return _COLOR_WORDS[word]
    return None


def _detect_contact(goal: str) -> Dict[str, str]:
    """Telefon, email va telegram manzilini topadi (bo'lsa saytga qo'yiladi)."""
    text = goal or ""
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]{2,}", text)
    phone = re.search(r"\+?\d[\d\s\-()]{7,}\d", text)
    telegram = re.search(r"@([A-Za-z0-9_]{4,32})", text)
    return {
        "email": email.group(0) if email else "",
        "phone": phone.group(0).strip() if phone else "",
        "telegram": ("@" + telegram.group(1)) if telegram else "",
    }


def _detect_sections(goal: str) -> Dict[str, bool]:
    """Qaysi bo'limlar kerakligini aniqlaydi (narx, FAQ, loyihalar)."""
    low = (goal or "").lower()
    wants = lambda *keys: any(k in low for k in keys)  # noqa: E731
    return {
        "pricing": wants("narx", "tarif", "pricing", "price", "plan", "obuna"),
        "faq": not wants("faqsiz", "savolsiz"),
        "showcase": not wants("loyihasiz", "misolsiz"),
    }


_THREE_PHRASES: Tuple[str, ...] = (
    "uch o'lcham", "uch olcham", "uch o'lchov", "volumetrik",
    "webgl", "3d mode", "3d rejim", "immersiv", "immersive",
)


def _detect_three(goal: str) -> bool:
    """3D rejim so'ralganini aniqlaydi.

    "3d" so'zi faqat so'z chegarasida hisoblanadi: aks holda "gen3d"
    yoki "3-daraja" kabi tasodifiy moslik 3D rejimni yoqib yuborardi.
    """
    low = (goal or "").lower()
    if re.search(r"(?<![a-z0-9])3\s*-?\s*d(?![a-z0-9])", low):
        return True
    return any(phrase in low for phrase in _THREE_PHRASES)



_OFFER_STOPWORDS = (
    "narx", "tarif", "faq", "savol", "bo'lim", "kerak", "sayt", "sayti", "rang",
    "logo", "shrift", "aloqa", "telefon", "email", "manzil", "link", "havola",
)


def _detect_offer(goal: str) -> str:
    """Talabning ikkinchi qismidan aniq taklifni oladi.

    "Kapitan Coffee uchun sayt: kofe va nonushta" -> "kofe va nonushta".
    Faqat texnik so'zlar (narx, FAQ, bo'lim) chiqarib tashlanadi — aks holda
    saytda foydalanuvchi aytgan narsa umuman ko'rinmaydi.
    """
    match = re.search(r"(?:sayt|sayti|website)\s*[:\-—]\s*(.+)", goal or "", re.IGNORECASE)
    if not match:
        return ""
    parts = [part.strip(" .;") for part in re.split(r"[,;]", match.group(1))]
    keep = [part for part in parts if part and not any(word in part.lower() for word in _OFFER_STOPWORDS)]
    offer = ", ".join(keep)[:120].strip(" .;")
    return offer


_PLAIN_PHRASES: Tuple[str, ...] = (
    "oddiy sayt", "sodda sayt", "statik sayt", "plain site", "simple site",
    "minimal sayt", "3dsiz", "3d siz", "3d kerak emas", "3d shart emas",
)


def _detect_plain(goal: str) -> bool:
    """Foydalanuvchi ATAYLAB oddiy (3D'siz) sayt so'raganini aniqlaydi.

    60-bo'lim: standart rejim — "super sayt" (3D sahna + boy tarkib). Faqat
    aniq opt-out so'zlari 3D'ni o'chiradi; aks holda har bir sayt premium.
    """
    low = (goal or "").lower()
    return any(phrase in low for phrase in _PLAIN_PHRASES)


def parse_site_brief(goal: str) -> Dict[str, Any]:
    """Talab matnini sayt parametrlariga aylantiradi."""
    niche = detect_niche(goal)
    plain = _detect_plain(goal)
    requested = _detect_three(goal)
    # 60-bo'lim: super sayt — standart. 3D faqat aniq "oddiy/3dsiz" so'zida o'chadi.
    three_d = not plain
    if plain:
        three_d_source = "plain"
    elif requested:
        three_d_source = "requested"
    else:
        three_d_source = "default"
    # Flagship v2: ko'p sohali arxetip (14 sanoat) — palitra, shrift, sahna,
    # modullar va (yangi sanoatlarda) kontent registrdan olinadi.
    archetype = site_archetypes.detect_archetype(goal, niche)
    arch = site_archetypes.get(archetype)
    content = NICHES[niche]
    if arch and arch.get("own_copy"):
        content = {**content, **arch["copy"]}
    # Legacy nishaga bog'langan arxetiplar (kafe/agentlik/ta'lim/fitnes/tadbir)
    # eski palitra va shriftlarini saqlaydi — mavjud shartnomalar buzilmaydi.
    if arch and arch.get("own_copy"):
        theme = json.loads(json.dumps(arch["theme"]))
    else:
        theme = json.loads(json.dumps(THEMES[niche]))  # chuqur nusxa
    accent = _detect_accent(goal)
    if accent:
        colors = theme["colors"]
        colors["accent"] = accent
        colors["accent_ink"] = _contrast_ink(accent)
        # Gradient matn ikki rangdan tuziladi. Yorug' fonda och rang (sariq)
        # gradient bo'lsa matn o'qilmay qoladi, shuning uchun ikkinchi rang
        # fondan kontrastli bo'lishi shart.
        colors["accent2"] = _shade(accent, 0.62) if _luminance(colors["bg"]) > 0.55 else colors.get("accent2", accent)
        colors["glow1"] = _hex_to_rgba(accent, 0.22)
    brand = _detect_brand(goal, niche)
    if arch and arch.get("own_copy") and brand == NICHES[niche]["brand"]:
        brand = str(content.get("brand") or brand)
    offer = _detect_offer(goal)
    subhead = content["subhead"]
    if offer:
        # Talabda aytilgan aniq taklif sarlavha ostida birinchi o'rinda turadi.
        subhead = f"{offer[0].upper()}{offer[1:]} — {subhead[0].lower()}{subhead[1:]}"
    brief = {
        "goal": (goal or "").strip(),
        "niche": niche,
        "three_d": three_d,
        # 60-bo'lim: premium = super sayt (standart). `plain` faqat opt-out.
        "premium": not plain,
        "three_d_source": three_d_source,
        "layout": _pick_layout(goal, niche, three_d),
        "label": content["label"],
        "brand": brand,
        "initial": (brand.strip()[:1] or "N").upper(),
        "headline": content["headline"],
        "subhead": subhead,
        "offer": offer,
        "overrides": {
            "brand": brand != content["brand"],
            "accent": accent,
            "offer": bool(offer),
        },
        "primary": content["primary"],
        "secondary": content["secondary"],
        "stats": content["stats"],
        "features": content["features"],
        "showcase": content["showcase"],
        "quote": content["quote"],
        "faq": content["faq"],
        # 92.5: nisha matni — qotib qolgan shablon o'rniga har nishaning o'z gapi.
        "hero_badge": content["hero_badge"],
        "note": content["note"],
        "features_title": content["features_title"],
        "features_lede": content["features_lede"],
        "cta_title": content["cta_title"],
        "cta_text": content["cta_text"],
        "contact_hint": content["contact_hint"],
        "sections": _detect_sections(goal),
        "contact": _detect_contact(goal),
        "theme": theme,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    brief["archetype"] = archetype
    brief["palette_mood"] = str(arch.get("mood") or "") if arch else ""
    brief["band_rhythm"] = "alternate"
    brief["font_pair"] = list(theme["fonts"])
    brief["scene3d"] = str(arch.get("scene3d") or "") if arch else ""
    brief["interactive_modules"] = list(arch.get("modules") or []) if arch else []
    brief["band_tokens"] = _band_tokens(theme)
    # 66-bo'lim: hero tuzilmasi brend/nisha bo'yicha deterministik tanlanadi.
    brief["hero_variant"] = _pick_hero(brief)
    return brief


def _luminance(hex_color: str) -> float:
    """Rangning nisbiy yorqinligi (0 — qora, 1 — oq)."""
    value = (hex_color or "").lstrip("#")
    if len(value) != 6:
        return 0.0
    channels = []
    for index in (0, 2, 4):
        part = int(value[index:index + 2], 16) / 255
        channels.append(part / 12.92 if part <= 0.03928 else ((part + 0.055) / 1.055) ** 2.4)
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast_ink(hex_color: str) -> str:
    """Aksent rang ustidagi matn rangi: qora yoki oq — qaysi biri kontrastliroq."""
    dark = _contrast_ratio("#111111", hex_color)
    light = _contrast_ratio("#FFFFFF", hex_color)
    return "#111111" if dark >= light else "#FFFFFF"


def _shade(hex_color: str, factor: float) -> str:
    """Rangni quyuqlashtiradi (gradientning ikkinchi uchi uchun)."""
    value = (hex_color or "").lstrip("#")
    if len(value) != 6:
        return hex_color
    red, green, blue = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    red, green, blue = (max(0, min(255, int(channel * factor))) for channel in (red, green, blue))
    return f"#{red:02X}{green:02X}{blue:02X}"


def _hex_to_rgba(hex_color: str, alpha: float) -> str:
    """#RRGGBB -> rgba(...) (glow uchun)."""
    value = hex_color.lstrip("#")
    if len(value) != 6:
        return f"rgba(56,189,248,{alpha})"
    red, green, blue = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({red},{green},{blue},{alpha})"


# ---------------------------------------------------------------------------
# 4. HTML / CSS / JS qurish
# ---------------------------------------------------------------------------


def _icon(name: str, size: int = 20) -> str:
    """Inline SVG ikonka (tashqi fayl yoki shrift kerak emas)."""
    path = _ICONS.get(name, _ICONS["sparkles"])
    return (
        f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{path}</svg>'
    )


def _slug(value: str) -> str:
    """Fayl/papka nomi uchun xavfsiz slug."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", (value or "").lower().replace("'", ""))
    return cleaned.strip("-")[:40] or "site"


def _contact_href(contact: Dict[str, str]) -> str:
    if contact.get("telegram"):
        return "https://t.me/" + contact["telegram"].lstrip("@")
    if contact.get("email"):
        return "mailto:" + contact["email"]
    if contact.get("phone"):
        return "tel:" + re.sub(r"[^\d+]", "", contact["phone"])
    return "#aloqa"


def _contact_label(contact: Dict[str, str]) -> str:
    if contact.get("telegram"):
        return contact["telegram"]
    if contact.get("phone"):
        return contact["phone"]
    if contact.get("email"):
        return contact["email"]
    return "Bog'lanish"


def _nav_items(brief: Dict[str, Any]) -> List[Tuple[str, str]]:
    items = [("#imkoniyatlar", "Imkoniyatlar")]
    if brief["sections"]["showcase"]:
        items.append(("#ishlar", "Ishlar" if brief["niche"] in ("portfolio", "agency") else "Tarkib"))
    if brief["sections"]["pricing"]:
        items.append(("#narxlar", "Narxlar"))
    if brief["sections"]["faq"]:
        items.append(("#savollar", "Savollar"))
    items.append(("#aloqa", "Aloqa"))
    return items


HTML_TEMPLATE = Template("""<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>$title</title>
<meta name="description" content="$description">
<meta property="og:title" content="$title">
<meta property="og:description" content="$description">
<meta property="og:image" content="assets/art/hero.svg">
<meta property="og:type" content="website">
<meta name="theme-color" content="$bg">
$font_preloads
<link rel="stylesheet" href="assets/styles.css">
</head>
<body$body_class>
$world<header class="site-header" id="top">
  <div class="container nav">
    <a class="brand" href="#top" aria-label="$brand — bosh sahifa">
      <span class="brand-mark">$initial</span>
      <span class="brand-text">$brand</span>
    </a>
    <nav class="nav-links" id="navLinks" aria-label="Asosiy menyu">
      $nav_links
      <a class="nav-cta" href="$contact_href">$contact_label</a>
    </nav>
    <div class="nav-actions">
      <a class="btn btn-primary btn-sm" href="#aloqa">$primary</a>
      <button class="nav-toggle" type="button" aria-label="Menyu" aria-expanded="false" aria-controls="navLinks">
        <span></span><span></span>
      </button>
    </div>
  </div>
</header>

<main>
$sections
</main>

<footer class="site-footer">
  <div class="container footer-grid">
    <div>
      <a class="brand" href="#top"><span class="brand-mark">$initial</span><span class="brand-text">$brand</span></a>
      <p class="footer-note">$footer_note</p>
    </div>
    <nav class="footer-links" aria-label="Sayt bo'limlari">
      $footer_links
    </nav>
  </div>
  <div class="container footer-bottom">
    <span>© <span id="year">2026</span> $brand. Barcha huquqlar himoyalangan.</span>
    <a href="#top">Yuqoriga ↑</a>
  </div>
  <p class="photo-credits container">$credits</p>
</footer>
<script src="assets/app.js" defer></script>
<script src="assets/editor.js" defer></script>
$extra_scripts</body>
</html>
""")

# ---------------------------------------------------------------------------
# 4b. Bo'lim shablonlari va tuzilma variantlari
# ---------------------------------------------------------------------------

HERO_SECTION = Template("""  <section class="hero$hero_modifier">
    <div class="hero-glow" aria-hidden="true"></div>
    <div class="container hero-grid">
      <div class="hero-copy">
        <p class="eyebrow"><span class="dot"></span>$label · $brand</p>
        <p class="hero-badge">$hero_badge</p>
        <h1>$headline</h1>
        <p class="lede">$subhead</p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="#aloqa">$primary $arrow</a>
          <a class="btn btn-ghost" href="#imkoniyatlar">$secondary</a>
        </div>
        <p class="hero-note">$note</p>
      </div>
      <div class="hero-visual" aria-hidden="true">
        $scene
        <img class="hero-art hero-photo" src="$hero_art" alt="" aria-hidden="true" loading="eager" decoding="sync">
        <div class="float-card float-a"><strong>$stat0_value</strong><span>$stat0_label</span></div>
        <div class="float-card float-b">$icon_star<strong>$stat3_value</strong><span>$stat3_label</span></div>
      </div>
    </div>
  </section>
""")

HERO_CENTER_SECTION = Template("""  <section class="hero$hero_modifier">
    <div class="hero-glow" aria-hidden="true"></div>
    <div class="container hero-center">
      <p class="eyebrow"><span class="dot"></span>$label · $brand</p>
      <p class="hero-badge">$hero_badge</p>
      <h1>$headline</h1>
      <p class="lede">$subhead</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="#aloqa">$primary $arrow</a>
        <a class="btn btn-ghost" href="#imkoniyatlar">$secondary</a>
      </div>
      <p class="hero-note">$note</p>
      <div class="hero-stats-inline">
        <div class="float-card float-a"><strong>$stat0_value</strong><span>$stat0_label</span></div>
        <div class="float-card float-b"><strong>$stat3_value</strong><span>$stat3_label</span></div>
      </div>
      <div class="center-visual" aria-hidden="true">
        <img class="hero-art hero-photo center-art" src="$hero_art" alt="" aria-hidden="true" loading="eager" decoding="async">
      </div>
    </div>
  </section>
  """)

HERO_EDITORIAL_SECTION = Template("""  <section class="hero$hero_modifier">
    <div class="hero-glow" aria-hidden="true"></div>
    <div class="container hero-editorial">
      <div class="hero-copy">
        <p class="eyebrow"><span class="dot"></span>$label · $brand</p>
        <p class="hero-badge">$hero_badge</p>
        <h1>$headline</h1>
        <p class="lede">$subhead</p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="#aloqa">$primary $arrow</a>
          <a class="btn btn-ghost" href="#imkoniyatlar">$secondary</a>
        </div>
        <p class="hero-note">$note</p>
      </div>
      <div class="hero-aside">
        <img class="hero-art hero-photo" src="$hero_art" alt="" aria-hidden="true" loading="eager" decoding="sync">
        <div class="aside-stats">
          <div class="aside-stat"><strong>$stat0_value</strong><span>$stat0_label</span></div>
          <div class="aside-stat"><strong>$stat3_value</strong><span>$stat3_label</span></div>
        </div>
      </div>
    </div>
  </section>
""")

HERO_BAND_SECTION = Template("""  <section class="hero$hero_modifier">
    <div class="hero-glow" aria-hidden="true"></div>
    <div class="container hero-band">
      <div class="hero-copy">
        <p class="eyebrow"><span class="dot"></span>$label · $brand</p>
        <p class="hero-badge">$hero_badge</p>
        <h1>$headline</h1>
        <p class="lede">$subhead</p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="#aloqa">$primary $arrow</a>
          <a class="btn btn-ghost" href="#imkoniyatlar">$secondary</a>
        </div>
      </div>
      <figure class="hero-band-art" aria-hidden="true">
        <img src="$hero_art" alt="" loading="lazy" decoding="async">
      </figure>
      <div class="hero-band-stats">
        <div><strong>$stat0_value</strong><span>$stat0_label</span></div>
        <div><strong>$stat3_value</strong><span>$stat3_label</span></div>
        <p class="hero-note">$note</p>
      </div>
    </div>
  </section>
""")

# 66-bo'lim: bir xil qolipdagi saytlar bir-biriga o'xshamasin — hero tuzilmasi
# brend/nisha bo'yicha deterministik tanlanadi (bir brif -> doim bir xil natija).
HERO_VARIANTS = ("split", "center", "editorial", "band")
HERO_TEMPLATES = {
    "split": HERO_SECTION,
    "center": HERO_CENTER_SECTION,
    "editorial": HERO_EDITORIAL_SECTION,
    "band": HERO_BAND_SECTION,
}


def _pick_hero(brief: Dict[str, Any]) -> str:
    key = f"{brief.get('brand', '')}|{brief.get('niche', '')}".lower()
    return HERO_VARIANTS[sum(ord(ch) for ch in key) % len(HERO_VARIANTS)]


THREE_VARIANTS = ("particles", "city", "knot", "model")


def _pick_three_variant(brief: Dict[str, Any]) -> str:
    """three.js sahna varianti: brend+nisha+layout hash'i (deterministik).

    Alohida funksiya — testlar `model` variantini majburan tanlashi uchun.
    """
    key = f"{brief.get('brand', '')}|{brief.get('niche', '')}|{brief.get('layout', '')}".lower()
    return THREE_VARIANTS[sum(ord(ch) for ch in key) % len(THREE_VARIANTS)]


STATS_SECTION = Template("""  <section class="stats-band" aria-label="Asosiy raqamlar">
    <div class="container stats">$stats</div>
  </section>
""")

FEATURES_SECTION = Template("""  <section class="section" id="imkoniyatlar" aria-label="Imkoniyatlar">
    <div class="container">
      <div class="section-head" data-reveal>
        <p class="eyebrow"><span class="dot"></span>Nima uchun biz</p>
        <h2>$features_title</h2>
        <p class="section-lede">$features_lede</p>
      </div>
      <div class="$feature_class">$feature_cards</div>
    </div>
  </section>
""")

QUOTE_SECTION = Template("""  <section class="section quote-section" aria-label="Mijoz fikri">
    <div class="container">
      <figure class="quote" data-reveal>
        <div class="quote-mark" aria-hidden="true">“</div>
        <blockquote>$quote_text</blockquote>
        <figcaption><strong>$quote_author</strong><span>$quote_role</span></figcaption>
      </figure>
    </div>
  </section>
""")

CTA_SECTION = Template("""  <section class="section cta-section" id="aloqa">
    <div class="container">
      <div class="cta" data-reveal>
        $cta_art_img
        <div>
          <p class="eyebrow"><span class="dot"></span>Aloqa</p>
          <h2>$cta_title</h2>
          <p class="section-lede">$cta_text</p>
        </div>
        <div class="cta-actions">
          <a class="btn btn-primary" href="$contact_href">$contact_label $arrow</a>
          $contact_rows
        </div>
      </div>
    </div>
  </section>
""")

# Tuzilma variantlari: bo'lim tartibi sahifa tuzilishini o'zgartiradi.
# Har bir variant `index.html` da bo'limlar boshqa tartibda turadi — shu bilan
# bir xil sohadagi ikki sayt ham bir xil ko'rinmaydi.
LAYOUTS: Dict[str, Tuple[str, ...]] = {
    "classic": ("hero", "stats", "features", "showcase", "pricing", "quote", "faq", "cta"),
    "split": ("hero", "features", "stats", "showcase", "quote", "pricing", "faq", "cta"),
    "editorial": ("hero", "quote", "features", "stats", "showcase", "pricing", "faq", "cta"),
    "catalog": ("hero", "pricing", "showcase", "features", "stats", "quote", "faq", "cta"),
    # 3D rejim: hero'dan keyin darhol ko'rgazma — chuqurlik effekti birinchi
    # ekranda ko'rinishi kerak, raqamlar keyin.
    "immersive": ("hero", "showcase", "features", "stats", "quote", "pricing", "faq", "cta"),
}

_LAYOUT_KEYWORDS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("catalog", ("narx birinchi", "narxlar birinchi", "katalog", "mahsulot birinchi", "catalog")),
    ("editorial", ("matnli", "jurnal", "editorial", "hikoya", "intervyu")),
    ("split", ("ikki ustun", "split", "portfel birinchi")),
)


def _pick_layout(goal: str, niche: str, three_d: bool = False) -> str:
    """Tuzilma variantini tanlaydi: kalit so'z ustun, keyin 3D, keyin soha."""
    low = (goal or "").lower()
    for layout, keys in _LAYOUT_KEYWORDS:
        if any(key in low for key in keys):
            return layout
    if three_d:
        return "immersive"
    return {
        "shop": "catalog",
        "portfolio": "editorial",
        "agency": "split",
    }.get(niche, "classic")


def _build_sections(brief: Dict[str, Any], parts: Dict[str, str]) -> str:
    """Tanlangan tuzilma bo'yicha bo'limlarni ketma-ket ulaydi."""
    order = LAYOUTS.get(brief.get("layout", "classic"), LAYOUTS["classic"])
    return "\n".join(parts[name] for name in order if parts.get(name))


CSS_TEMPLATE = Template("""/* $brand — dizayn tizimi.
   Conduit sayt generatori tomonidan yaratildi ($created_at).
   Tokenlar: rang, tipografiya, radius va masofa shkalasi. */

$font_faces

:root {
  --bg: $bg;
  --surface: $surface;
  --ink: $ink;
  --muted: $muted;
  --line: $line;
  --accent: $accent;
  --accent-2: $accent2;
  --accent-ink: $accent_ink;
  --glow-1: $glow1;
  --glow-2: $glow2;
  --veil: $veil;
  --radius: $radius;
  --band-bg: $band_bg;
  --band-surface: $band_surface;
  --band-ink: $band_ink;
  --band-muted: $band_muted;
  --band-line: $band_line;
  --glare-x: 50%;
  --glare-y: 50%;
  --parallax-y: 0px;
  --font-display: "$display_font", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-body: "$body_font", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-mono: ui-monospace, "SFMono-Regular", "Cascadia Mono", Consolas, monospace;
  /* 92.7: eski hero/feature variantlari ishlatgan, lekin aniqlanmagan tokenlar. */
  --surface-1: var(--surface);
  --surface-2: var(--surface);
  --border-subtle: var(--line);
  --text-secondary: var(--muted);
  --shadow: 0 18px 40px -24px rgba(0, 0, 0, 0.55);
  --container: 1160px;
}

*, *::before, *::after { box-sizing: border-box; }

html { scroll-behavior: smooth; }

body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-body);
  font-size: 16px;
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}

img, svg { display: block; max-width: 100%; }
a { color: inherit; text-decoration: none; }

h1, h2, h3 {
  font-family: var(--font-display);
  line-height: 1.05;
  letter-spacing: -0.025em;
  margin: 0;
}

h1 { font-size: clamp(2.6rem, 6vw, 4.4rem); font-weight: 600; }
h2 { font-size: clamp(1.9rem, 3.6vw, 2.9rem); font-weight: 600; }
h3 { font-size: 1.15rem; font-weight: 600; letter-spacing: -0.01em; }

p { margin: 0; }

.container {
  width: min(var(--container), calc(100% - 40px));
  margin-inline: auto;
}

.grad {
  background: linear-gradient(100deg, var(--accent), var(--accent-2));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

/* ---------- Tugmalar ---------- */
.btn {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 14px 22px;
  border-radius: 999px;
  font-weight: 600;
  font-size: 0.95rem;
  border: 1px solid transparent;
  transition: transform 0.18s ease, box-shadow 0.18s ease, background 0.18s ease;
}
.btn-sm { padding: 10px 16px; font-size: 0.88rem; }
.btn-primary { background: var(--accent); color: var(--accent-ink); }
.btn-primary:hover { transform: translateY(-2px); box-shadow: 0 12px 28px -12px var(--accent); }
.btn-ghost {
  border-color: var(--line);
  color: var(--ink);
  background: color-mix(in srgb, var(--surface) 55%, transparent);
}
.btn-ghost:hover { background: var(--surface); transform: translateY(-2px); }
.btn .icon { transition: transform 0.18s ease; }
.btn:hover .icon { transform: translateX(3px); }

/* ---------- Header ---------- */
.site-header {
  position: sticky;
  top: 0;
  z-index: 50;
  backdrop-filter: blur(14px);
  background: color-mix(in srgb, var(--bg) 82%, transparent);
  border-bottom: 1px solid transparent;
  transition: border-color 0.2s ease, background 0.2s ease;
}
.site-header.is-scrolled { border-bottom-color: var(--line); }
.nav { display: flex; align-items: center; justify-content: space-between; gap: 24px; height: 74px; }
.brand { display: inline-flex; align-items: center; gap: 10px; font-weight: 600; font-family: var(--font-display); }
.brand-mark {
  display: grid;
  place-items: center;
  width: 34px; height: 34px;
  border-radius: 10px;
  background: var(--accent);
  color: var(--accent-ink);
  font-size: 0.95rem;
  font-weight: 700;
  overflow: hidden;
}
.brand-mark:has(img) { background: none; width: auto; }
.brand-text { font-size: 1.02rem; letter-spacing: -0.01em; }
.nav-links { display: flex; align-items: center; gap: 28px; }
.nav-links a { font-size: 0.94rem; color: var(--muted); transition: color 0.15s ease; }
.nav-links a:hover { color: var(--ink); }
.nav-cta { display: none; }
.nav-actions { display: flex; align-items: center; gap: 12px; }
.nav-toggle {
  display: none;
  width: 40px; height: 40px;
  border-radius: 12px;
  border: 1px solid var(--line);
  background: transparent;
  cursor: pointer;
  padding: 0;
  position: relative;
}
.nav-toggle span {
  position: absolute; left: 11px; right: 11px; height: 1.6px;
  background: var(--ink); border-radius: 2px;
  transition: transform 0.2s ease, opacity 0.2s ease;
}
.nav-toggle span:first-child { top: 16px; }
.nav-toggle span:last-child { bottom: 16px; }
body.nav-open .nav-toggle span:first-child { transform: translateY(6px) rotate(45deg); }
body.nav-open .nav-toggle span:last-child { transform: translateY(-6px) rotate(-45deg); }

/* ---------- Hero ---------- */
.hero { position: relative; padding: clamp(56px, 8vw, 104px) 0 clamp(40px, 6vw, 72px); overflow: hidden; }
.hero-glow {
  position: absolute; inset: -30% -10% auto -10%; height: 640px;
  background:
    radial-gradient(46% 52% at 18% 32%, var(--glow-1), transparent 70%),
    radial-gradient(42% 48% at 82% 18%, var(--glow-2), transparent 72%);
  filter: blur(8px);
  pointer-events: none;
}
.hero-grid { position: relative; display: grid; grid-template-columns: 1.05fr 0.95fr; gap: clamp(32px, 5vw, 64px); align-items: center; }
.eyebrow {
  display: inline-flex; align-items: center; gap: 9px;
  font-size: 0.82rem; letter-spacing: 0.12em; text-transform: uppercase;
  color: var(--muted); font-weight: 700; margin-bottom: 18px;
}
.eyebrow .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 0 4px var(--glow-1); }
.hero-badge {
  display: inline-flex; align-items: center; gap: 8px;
  margin: 0 0 18px; padding: 6px 12px; border: 1px solid var(--line); border-radius: 999px;
  background: var(--surface); font-size: 0.78rem; font-weight: 600; color: var(--ink);
}
.hero-badge::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 0 4px var(--glow-1); }
.hero-copy h1 { margin-bottom: 20px; }
.lede { font-size: clamp(1.02rem, 1.4vw, 1.15rem); color: var(--muted); max-width: 52ch; }
.hero-actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 30px; }
.hero-note { margin-top: 18px; font-size: 0.9rem; color: var(--muted); }
.hero-note::before { content: "✓ "; color: var(--accent); font-weight: 700; }

/* Hero vizuali — faqat CSS, tashqi rasm yo'q */
.hero-visual { position: relative; min-height: 340px; }
.visual-card {
  position: relative;
  border: 1px solid var(--line);
  border-radius: calc(var(--radius) + 6px);
  background: linear-gradient(160deg, var(--surface), var(--bg));
  box-shadow: var(--shadow);
  overflow: hidden;
  transform: rotate(-1.5deg);
}
.visual-top { display: flex; gap: 6px; padding: 14px 16px; border-bottom: 1px solid var(--line); }
.visual-top span { width: 9px; height: 9px; border-radius: 50%; background: var(--line); }
.visual-top span:first-child { background: var(--accent); opacity: 0.7; }
.visual-body { padding: 18px; display: grid; gap: 14px; }
.visual-hero { height: 116px; border-radius: 14px; background: linear-gradient(120deg, var(--glow-1), var(--glow-2)); }
.visual-lines { display: grid; gap: 8px; }
.visual-lines i { height: 8px; border-radius: 4px; background: var(--line); display: block; }
.visual-lines i:nth-child(2) { width: 78%; }
.visual-lines i:nth-child(3) { width: 56%; }
.visual-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.visual-grid b { height: 52px; border-radius: 12px; background: color-mix(in srgb, var(--surface) 70%, var(--ink) 8%); border: 1px solid var(--line); display: block; }
.float-card {
  position: absolute;
  display: grid;
  gap: 2px;
  padding: 12px 16px;
  border-radius: 14px;
  background: var(--surface);
  border: 1px solid var(--line);
  box-shadow: var(--shadow);
  font-size: 0.76rem;
  color: var(--muted);
}
.float-card strong { font-family: var(--font-display); font-size: 1.1rem; color: var(--ink); }
.float-card .icon { margin-bottom: 4px; color: var(--accent); }
.float-a { top: 6%; right: -4%; }
.float-b { bottom: 4%; left: -6%; }

/* ---------- Statistika ---------- */
.stats-band { border-block: 1px solid var(--line); }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px; padding: 30px 0; }
.stat strong {
  display: block;
  font-family: var(--font-display);
  font-size: clamp(1.5rem, 2.4vw, 2.1rem);
  letter-spacing: -0.02em;
}
.stat span { font-size: 0.84rem; color: var(--muted); }

/* ---------- Bo'limlar ---------- */
.section { padding: clamp(44px, 5vw, 68px) 0; }
/* 92.7: bo'lim sarlavhasi butun konteyner bo'ylab markazda (yarim bo'sh qator yo'q). */
.section-head { max-width: 760px; margin: 0 auto clamp(24px, 3vw, 38px); text-align: center; }
.section-head h2 { margin-bottom: 14px; }
.section-head .eyebrow { margin-bottom: 14px; }
.section-lede { color: var(--muted); font-size: 1.02rem; }

.cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
.card {
  padding: 28px;
  border-radius: var(--radius);
  border: 1px solid var(--line);
  background: linear-gradient(180deg, var(--surface), color-mix(in srgb, var(--surface) 40%, var(--bg)));
  transition: transform 0.22s ease, border-color 0.22s ease;
}
.card:hover { transform: translateY(-5px); border-color: color-mix(in srgb, var(--accent) 45%, var(--line)); }
.card-icon {
  display: grid; place-items: center;
  width: 44px; height: 44px;
  border-radius: 12px;
  margin-bottom: 20px;
  color: var(--accent);
  background: var(--glow-1);
}
.card p { color: var(--muted); font-size: 0.94rem; margin-top: 10px; }

/* ---------- Ishlar / tarkib ---------- */
.showcase { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
.work {
  border-radius: var(--radius);
  border: 1px solid var(--line);
  overflow: hidden;
  background: var(--surface);
  transition: transform 0.22s ease, border-color 0.22s ease;
}
.work:hover { transform: translateY(-5px); border-color: color-mix(in srgb, var(--accent) 45%, var(--line)); }
.work-thumb {
  aspect-ratio: 16 / 10;
  background:
    radial-gradient(120% 120% at 0% 0%, var(--glow-1), transparent 62%),
    radial-gradient(100% 100% at 100% 100%, var(--glow-2), transparent 60%),
    color-mix(in srgb, var(--surface) 80%, var(--accent) 6%);
  position: relative;
  overflow: hidden;
  border-bottom: 1px solid var(--line);
}
.work-thumb::before {
  content: "";
  position: absolute;
  left: 16%; right: 16%; top: 20%; height: 58%;
  border-radius: 10px;
  border: 1px solid var(--line);
  background:
    linear-gradient(180deg, color-mix(in srgb, var(--accent) 26%, var(--surface)), var(--surface) 62%);
  box-shadow: 0 16px 30px -20px rgba(0, 0, 0, 0.55);
}
.work-thumb::after {
  content: "";
  position: absolute;
  left: 24%; right: 24%; top: 44%; height: 7px;
  border-radius: 4px;
  background: color-mix(in srgb, var(--surface) 70%, var(--ink) 14%);
  box-shadow: 0 14px 0 -3px color-mix(in srgb, var(--surface) 70%, var(--ink) 8%);
}
.work:nth-child(2) .work-thumb::before { left: 22%; right: 10%; top: 26%; }
/* 62-bo'lim: kod bilan generatsiya qilingan vektor rasm (o'rinbosar thumb emas).
   Nisbat konteynerdan olinadi (img atribut bo'yicha cho'zilib ketmasin). */
.work-img {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  background: var(--surface);
}
.work:hover .work-img { transform: scale(1.03); transition: transform 0.4s ease; }
.work-body { padding: 22px; }
.work-body p { color: var(--muted); font-size: 0.92rem; margin-top: 8px; }

/* ---------- Narxlar ---------- */
.pricing { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; align-items: stretch; }
.plan {
  display: flex; flex-direction: column; gap: 18px;
  padding: 30px;
  border-radius: var(--radius);
  border: 1px solid var(--line);
  background: var(--surface);
  position: relative;
}
.plan.featured { border-color: var(--accent); box-shadow: 0 24px 60px -40px var(--accent); }
.plan-badge {
  position: absolute; top: -12px; left: 26px;
  padding: 4px 12px; border-radius: 999px;
  background: var(--accent); color: var(--accent-ink);
  font-size: 0.7rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
}
.plan-price { font-family: var(--font-display); font-size: 2.1rem; letter-spacing: -0.03em; }
.plan-price span { font-family: var(--font-body); font-size: 0.85rem; color: var(--muted); font-weight: 400; }
.plan ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; flex: 1; }
.plan li { display: flex; gap: 10px; font-size: 0.92rem; color: var(--muted); }
.plan li svg { color: var(--accent); flex: none; margin-top: 3px; }

/* ---------- Iqtibos ---------- */
.quote-section { padding-block: clamp(32px, 5vw, 56px); }
.quote {
  margin: 0;
  padding: clamp(32px, 5vw, 56px);
  border-radius: calc(var(--radius) + 6px);
  border: 1px solid var(--line);
  background: radial-gradient(120% 140% at 12% 0%, var(--glow-1), transparent 60%), var(--surface);
  position: relative;
  /* 92.7: iqtibos to'liq kenglikda, markazda. */
  text-align: center;
}
.quote-mark { font-family: var(--font-display); font-size: 4rem; line-height: 0.6; color: var(--accent); opacity: 0.6; }
.quote blockquote { margin: 14px auto 24px; max-width: 46ch; font-family: var(--font-display); font-size: clamp(1.2rem, 2vw, 1.6rem); line-height: 1.4; letter-spacing: -0.02em; }
.quote figcaption { display: flex; flex-direction: column; align-items: center; font-size: 0.9rem; }
.quote figcaption span { color: var(--muted); font-size: 0.84rem; }

/* ---------- FAQ ---------- */
/* 92.7: FAQ ikki ustun, konteyner bo'ylab to'liq kenglik. */
.faq { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px 16px; align-items: start; }
/* Toq sonli FAQ da oxirgi savol butun qatorni egallaydi — o'ng ustun bo'sh qolmaydi. */
.faq details:last-child:nth-child(odd) { grid-column: 1 / -1; }
@media (max-width: 860px) { .faq { grid-template-columns: 1fr; } }
.faq details {
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--surface);
  padding: 18px 22px;
}
.faq summary {
  cursor: pointer;
  list-style: none;
  font-weight: 600;
  font-size: 1rem;
  display: flex; justify-content: space-between; gap: 16px; align-items: center;
}
.faq summary::-webkit-details-marker { display: none; }
.faq summary::after { content: "+"; color: var(--accent); font-size: 1.3rem; line-height: 1; transition: transform 0.2s ease; }
.faq details[open] summary::after { transform: rotate(45deg); }
.faq p { color: var(--muted); font-size: 0.94rem; margin-top: 12px; }

/* ---------- CTA ---------- */
.cta-section { padding-bottom: clamp(64px, 9vw, 104px); }
.cta {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  gap: 32px;
  align-items: center;
  padding: clamp(32px, 5vw, 56px);
  border-radius: calc(var(--radius) + 8px);
  border: 1px solid var(--line);
  position: relative;
  overflow: hidden;
  isolation: isolate;
  background:
    radial-gradient(100% 120% at 100% 0%, var(--glow-1), transparent 62%),
    radial-gradient(80% 120% at 0% 100%, var(--glow-2), transparent 60%),
    var(--surface);
}
/* 62/64-bo'lim: CTA orqasida foto/art; matn o'qilishi uchun qoraytiruvchi
   qatlam (scrim) ustiga qo'yiladi — faqat opacity yetarli emas edi. */
.cta-art {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  opacity: 0.42;
  z-index: 0;
  pointer-events: none;
}
.cta::after {
  content: "";
  position: absolute;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  /* Fon rangi bilan boshlanadi: matn qaysi mavzuda bo'lsa ham o'qiladi,
     foto esa o'ng tomonda ko'rinadi (64-bo'lim). */
  background: linear-gradient(96deg, var(--surface) 10%, rgba(0, 0, 0, 0) 78%);
}
.cta > div { position: relative; z-index: 1; }
.cta h2 { margin-bottom: 12px; }
.cta-actions { display: grid; gap: 12px; justify-items: start; }
.contact-row { display: flex; align-items: center; gap: 10px; font-size: 0.9rem; color: var(--muted); }
.contact-row .icon { color: var(--accent); }

/* ---------- Footer ---------- */
.site-footer { border-top: 1px solid var(--line); padding: 48px 0 28px; }
.footer-grid { display: grid; grid-template-columns: 1.4fr 1fr; gap: 32px; align-items: start; }
.footer-note { color: var(--muted); font-size: 0.9rem; margin-top: 14px; max-width: 38ch; }
.photo-credits { color: var(--muted); font-size: 0.76rem; line-height: 1.5; margin: 18px auto 0; max-width: 92ch; opacity: 0.85; }
.footer-links { display: grid; gap: 10px; justify-items: start; }
.footer-links a { color: var(--muted); font-size: 0.92rem; }
.footer-links a:hover { color: var(--ink); }
.footer-bottom {
  display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  margin-top: 36px; padding-top: 20px;
  border-top: 1px solid var(--line);
  color: var(--muted); font-size: 0.82rem;
}

/* ---------- Scroll animatsiyasi ----------
   Muhim: kontent standart holatda KO'RINADI. Ilgari `opacity: 0` edi va
   JavaScript ishlamasa yoki sahifa hali scroll qilinmasa bo'limlar bo'sh
   ko'rinardi (skrinshotda sayt "dabdala" chiqardi). Endi animatsiya faqat
   ko'rinish maydoniga kirganda qo'shiladi, ya'ni progressiv yaxshilanish. */
@keyframes reveal-up {
  from { opacity: 0; transform: translateY(18px); }
  to { opacity: 1; transform: none; }
}
[data-reveal].is-visible { animation: reveal-up 0.7s cubic-bezier(0.22, 0.61, 0.36, 1) both; }

/* ---------- Moslashuvchanlik ---------- */
@media (max-width: 980px) {
  .hero-grid { grid-template-columns: 1fr; }
  .hero-visual { min-height: 300px; max-width: 520px; }
  .cards, .showcase, .pricing { grid-template-columns: 1fr 1fr; }
  .cta { grid-template-columns: 1fr; }
  .footer-grid { grid-template-columns: 1fr; }
}
@media (max-width: 720px) {
  .nav-links {
    position: absolute;
    top: 74px; left: 0; right: 0;
    display: grid;
    gap: 0;
    padding: 8px 20px 18px;
    background: var(--bg);
    border-bottom: 1px solid var(--line);
    transform: translateY(-8px);
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.18s ease, transform 0.18s ease;
  }
  body.nav-open .nav-links { opacity: 1; transform: none; pointer-events: auto; }
  .nav-links a { padding: 12px 0; font-size: 1rem; border-bottom: 1px solid var(--line); }
  .nav-links a:last-child { border-bottom: 0; }
  .nav-cta { display: block; margin-top: 8px; color: var(--accent) !important; }
  .nav-toggle { display: block; }
  .nav-actions .btn-primary { display: none; }
  .stats { grid-template-columns: 1fr 1fr; }
  .cards, .showcase, .pricing { grid-template-columns: 1fr; }
  .float-a { right: 0; }
  .float-b { left: 0; }
}
@media (max-width: 460px) {
  .container { width: calc(100% - 32px); }
  .stats { grid-template-columns: 1fr; gap: 16px; }
}

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  *, *::before, *::after { animation-duration: 0.001ms !important; transition-duration: 0.001ms !important; }
  [data-reveal].is-visible { animation: none; }
}

/* ---------- 66-bo'lim: hero variantlari ----------
   Bir xil qolipdagi saytlar bir-biriga o'xshamasin: `split` (matn chap,
   vizual o'ng — asosiy), `center` (markazlashgan), `editorial` (katta
   tipografika + o'ngda art va raqamlar), `band` (matn + keng art chiziq).
   Variant `_pick_hero()` orqali brend/nisha hashidan tanlanadi. */
.hero--center .hero-center {
  display: flex; flex-direction: column; align-items: center;
  text-align: center; gap: 18px;
  max-width: 700px; margin-left: auto; margin-right: auto;
  padding: clamp(64px, 11vh, 132px) 0 clamp(48px, 8vh, 96px);
}
.hero--center .hero-copy { max-width: 760px; }
.hero--center h1 { max-width: 20ch; }
.hero--center .lede { max-width: 58ch; }
.hero--center .hero-actions { justify-content: center; }
.hero--center .hero-stats-inline {
  display: flex; gap: 14px; flex-wrap: wrap; justify-content: center; margin-top: 8px;
}
.hero--center .float-card { position: static; }
.hero--editorial .hero-editorial {
  display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  gap: clamp(28px, 4vw, 56px); align-items: center;
  padding: clamp(56px, 9vh, 110px) 0;
}
.hero--editorial h1 { font-size: clamp(2.4rem, 5.4vw, 4.3rem); line-height: 1.03; }
.hero-aside { display: flex; flex-direction: column; gap: 14px; }
.hero-art { width: 100%; height: auto; border-radius: var(--radius); border: 1px solid var(--border-subtle); }
.aside-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.aside-stat {
  background: var(--surface-1); border: 1px solid var(--border-subtle);
  border-radius: calc(var(--radius) - 4px); padding: 14px 16px;
}
.aside-stat strong { display: block; font-size: 1.5rem; line-height: 1.1; }
.aside-stat span { color: var(--text-secondary); font-size: 0.8rem; }
.hero--band .hero-band {
  display: flex; flex-direction: column; gap: 26px;
  padding: clamp(48px, 8vh, 96px) 0 40px;
}
.hero--band .hero-band-art { margin: 0; }
.hero--band .hero-band-art img {
  width: 100%; height: clamp(170px, 24vh, 260px);
  object-fit: cover; border-radius: var(--radius); border: 1px solid var(--border-subtle);
}
.hero--band .hero-band-stats {
  display: flex; gap: 28px; flex-wrap: wrap; align-items: baseline;
  padding-top: 16px; border-top: 1px solid var(--border-subtle);
}
.hero--band .hero-band-stats > div > strong { display: block; font-size: 1.6rem; line-height: 1.1; }
.hero--band .hero-band-stats > div > span { color: var(--text-secondary); font-size: 0.8rem; }
.hero--band .hero-note { margin: 0 0 0 auto; }
/* 67-bo'lim: bo'lim tuzilmalari hero variantiga moslashadi. */
.feature-rows { display: flex; flex-direction: column; }
.feature-row {
  display: grid; grid-template-columns: 54px 52px minmax(0, 1fr); gap: 18px;
  align-items: start; padding: 22px 0; border-top: 1px solid var(--border-subtle);
}
.feature-row:last-child { border-bottom: 1px solid var(--border-subtle); }
.feature-index {
  font-family: var(--font-mono); font-size: .82rem; color: var(--text-secondary);
  padding-top: 6px;
}
.feature-icon {
  width: 44px; height: 44px; display: grid; place-items: center;
  border: 1px solid var(--border-subtle); border-radius: 12px; background: var(--surface-1);
}
.feature-body h3 { margin: 0 0 6px; font-size: 1.08rem; }
.feature-body p { margin: 0; color: var(--text-secondary); max-width: 60ch; }
.feature-list { display: flex; flex-direction: column; }
.feature-list-item {
  display: grid; grid-template-columns: 72px minmax(0, 1fr); gap: 18px;
  padding: 26px 0; border-top: 1px solid var(--border-subtle);
}
.feature-list-item:last-child { border-bottom: 1px solid var(--border-subtle); }
.feature-num { font-size: 2rem; line-height: 1; color: var(--accent); font-family: var(--font-display); }
.feature-list-item h3 { margin: 0 0 8px; font-size: clamp(1.15rem, 2vw, 1.45rem); }
.feature-list-item p { margin: 0; color: var(--text-secondary); max-width: 68ch; }
.feature-band { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }
.feature-cell { padding: 22px 22px 6px 0; border-top: 2px solid var(--accent); margin-right: 22px; }
.feature-cell:last-child { margin-right: 0; }
.feature-cell .card-icon { margin-bottom: 10px; }
.feature-cell h3 { margin: 0 0 6px; }
.feature-cell p { margin: 0; color: var(--text-secondary); }
.showcase--stack { display: flex; flex-direction: column; gap: 20px; }
.showcase--stack .work { display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, .95fr); }
.showcase--stack .work-thumb { aspect-ratio: auto; height: 100%; min-height: 240px; }
.showcase--stack .work-body {
  padding: clamp(20px, 3vw, 34px); display: flex; flex-direction: column; justify-content: center;
}
.showcase--strip { display: flex; gap: 18px; overflow-x: auto; scroll-snap-type: x mandatory; padding-bottom: 10px; }
.showcase--strip .work { flex: 0 0 clamp(260px, 32vw, 380px); scroll-snap-align: start; }
body[data-hero="center"] .stats { justify-items: center; text-align: center; }
body[data-hero="center"] .stat strong { font-size: 2.6rem; }
@media (max-width: 720px) {
  .feature-band { grid-template-columns: 1fr; }
  .feature-cell { margin-right: 0; padding-right: 0; }
  .showcase--stack .work { grid-template-columns: 1fr; }
  .showcase--stack .work-thumb { min-height: 200px; }
}
@media (max-width: 720px) {
  .hero--editorial .hero-editorial { grid-template-columns: 1fr; }
  .hero--editorial .hero-aside { order: -1; }
}

/* ---------- 3D rejim (WebGL sahna) ----------
   Canvas hero'ning o'ng ustunida turadi. WebGL bo'lmasa skript canvas'ni
   yashiradi va .scene-fallback gradient ko'rinadi — sahna hech qachon
   bo'sh qolmaydi. Tilt effekti faqat hover qurilmalarda yoqiladi. */
.hero--immersive .visual-card { display: none; }
.hero--immersive .hero-visual { min-height: clamp(300px, 44vh, 460px); display: grid; place-items: center; padding-bottom: 54px; }
/* Immersiv hero'da raqam kartalari sahnani to'sib qo'ymasligi uchun pastki chetga tushadi. */
.hero--immersive .float-a { top: auto; right: auto; left: 0; bottom: 0; }
.hero--immersive .float-b { top: auto; left: auto; right: 0; bottom: 0; }
.scene3d {
  position: relative; z-index: 2;
  width: 100%; height: clamp(300px, 44vh, 460px);
  display: block; border: 0; background: transparent;
  filter: drop-shadow(0 24px 48px var(--glow-1));
}
.scene3d.scene-off { display: none; }
.scene-fallback {
  position: absolute; inset: 6% 4%;
  border-radius: 42% 58% 52% 48% / 48% 42% 58% 52%;
  background:
    radial-gradient(60% 60% at 30% 30%, var(--glow-1), transparent 70%),
    radial-gradient(55% 55% at 70% 70%, var(--glow-2), transparent 72%),
    conic-gradient(from 210deg, var(--accent), var(--accent-2), var(--accent));
  filter: blur(10px) saturate(115%);
  opacity: 0.55;
  pointer-events: none;
  display: none;
}
.scene-fallback-on { display: block; }
/* ---------- 61-bo'lim: to'liq ekran 3D dunyo ----------
   Canvas body boshida turadi va butun viewportni qoplaydi (`fixed`).
   Kontent ustida yarim shaffof parda (--veil) — matn o'qilishi kafolatlanadi,
   ildiz orqasida esa chuqurlikdagi 3D dunyo ko'rinib turadi. */
body.has-3d-world { background: var(--bg); }
.scene3d--world {
  position: fixed; inset: 0; z-index: 0;
  filter: none; pointer-events: none;
}
/* 100vw klassik skrollbar bilan gorizontal toshib ketishga olib kelardi —
   `inset: 0` allaqachon viewportni (skrollbarsiz) to'liq qoplaydi. */
/* Chap ustunda matn kartasi bor hero'larda 3D obyekt markazi o'ngga suriladi,
   aks holda u kartaga uriladi va shaffof fonda "loyla" dog' bo'lib ko'rinadi.
   `center` hero'da obyekt markazda qoladi. */
body.has-3d-world:not([data-hero="center"]) .scene3d--world {
  transform: translateX(13%);
}
.scene-fallback--world {
  position: fixed; inset: 0; z-index: 0; border-radius: 0;
  filter: blur(42px) saturate(120%); opacity: 0.34;
}
body.has-3d-world .site-header,
body.has-3d-world main,
body.has-3d-world .site-footer { position: relative; z-index: 2; }
/* 3D dunyo fonida dekorativ SVG takrorlanmasin (66-bo'lim). */
body.has-3d-world .hero-visual,
body.has-3d-world .hero-band-art,

body.has-3d-world .site-header { background: var(--veil); backdrop-filter: blur(14px); }
body.has-3d-world main > section { background: var(--veil); }
body.has-3d-world .site-footer { background: var(--veil); }
body.has-3d-world .hero {
  min-height: 88vh; min-height: 88svh; display: flex; align-items: center;
  background: transparent;
}
body.has-3d-world .hero .hero-glow { display: none; }
body.has-3d-world .hero-grid { grid-template-columns: minmax(0, 1fr); }
body.has-3d-world .hero-visual { display: none; }
body.has-3d-world .hero-copy {
  max-width: 580px;
  background: var(--veil);
  backdrop-filter: blur(12px);
  padding: clamp(16px, 2vw, 26px);
  border-radius: var(--radius);
  border: 1px solid var(--border-subtle);
}
/* 61.4: bo'limlar chuqurlikdan (perspective) chiqadi. */
body.has-3d-world .reveal {
  transform: perspective(1200px) translate3d(0, 28px, -70px) rotateX(3deg);
}
body.has-3d-world .reveal.is-visible {
  transform: perspective(1200px) translate3d(0, 0, 0) rotateX(0deg);
}
.tilt {
  transform: perspective(900px) rotateX(var(--tilt-x, 0deg)) rotateY(var(--tilt-y, 0deg));
  transition: transform 220ms cubic-bezier(0.22, 1, 0.36, 1);
  will-change: transform;
}
/* 60-bo'lim: super saytda bo'limlar scroll'da yumshoq paydo bo'ladi. */
/* Scroll-reveal faqat JS tayyor bo'lganda yoqiladi: JS o'chirilgan/o'lgan
   brauzerda, chop etishda va to'liq sahifa skrinshotida kontent ko'rinib
   turishi shart (64-bo'lim: "bo'sh sahifa" muammosi). */
html[data-reveal-ready] .reveal {
  opacity: 0;
  transform: translateY(24px);
  transition: opacity 600ms ease, transform 600ms cubic-bezier(0.22, 1, 0.36, 1);
}
html[data-reveal-ready] .reveal.is-visible {
  opacity: 1;
  transform: none;
}
@media (max-width: 720px) {
  .hero--immersive .hero-visual { min-height: 260px; max-width: 100%; }
  .scene3d { height: clamp(220px, 34vh, 320px); }
}
@media (prefers-reduced-motion: reduce) {
  .tilt { transform: none; }
  .reveal { opacity: 1; transform: none; transition: none; }
}

:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; border-radius: 6px; }

/* Tahrirlash rejimi (faqat ?edit=1): suzuvchi panel va matn belgisi. */
.editor-bar {
  position: fixed; left: 50%; bottom: 18px; transform: translateX(-50%);
  z-index: 60; display: flex; align-items: center; gap: 12px;
  padding: 10px 14px; border-radius: 999px;
  background: var(--surface); border: 1px solid var(--line);
  box-shadow: var(--shadow); font-family: var(--font-body);
  font-size: 0.86rem; color: var(--muted);
}
.editor-bar button {
  border: 0; border-radius: 999px; padding: 7px 14px; cursor: pointer;
  background: var(--accent); color: var(--accent-ink);
  font: inherit; font-weight: 600;
}
[contenteditable="true"] { outline: 1px dashed var(--accent); outline-offset: 3px; border-radius: 4px; }
[contenteditable="true"]:focus { outline: 2px solid var(--accent); background: var(--glow-1); }

/* ---------- Blok sifati: responsiv bo'shliq, karta-hover, fokus, isxfoq ---------- */
.skip-link {
  position: fixed;
  top: -44px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 10000;
  padding: 10px 16px;
  background: var(--accent);
  color: var(--accent-ink);
  border-radius: 8px;
  font-weight: 600;
  text-decoration: none;
  transition: top 0.18s ease;
}
.skip-link:focus {
  top: 16px;
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

/* Har bo'lim uchun responsiv ichki bo'shliq va sarlavha ierarxiyasi. */
section {
  scroll-margin-top: 92px;
}
.section {
  padding: clamp(56px, 8vw, 96px) 0;
}
.section .section-head h2 {
  font-size: clamp(1.75rem, 3vw, 2.6rem);
  letter-spacing: -0.02em;
}
@media (max-width: 640px) {
  .section { padding: clamp(40px, 6vw, 72px) 0; }
  .container { width: min(var(--container), calc(100% - 24px)); }
}

/* Karta va plan interaktivligi: hover ko'tarilish, fokus chizig'i. */
.card, .plan, .work, .feature-row, .feature-list-item, .feature-cell {
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}
.card:focus-within, .plan:focus-within, .work:focus-within,
.card:focus-visible, .plan:focus-visible, .work:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 4px;
  border-radius: calc(var(--radius) + 4px);
}
.btn:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

/* Harakat murojaatini hurmat qilish (prefers-reduced-motion). */
@media (prefers-reduced-motion: reduce) {
  [data-reveal] { animation: none !important; transition: none !important; }
  .is-visible { opacity: 1; transform: none; }
}

/* Band-alt bo'limlar uchun tekis kontrast. */
.band-alt .container { position: relative; }

/* ---------- 104.1: rang, fon gradient mesh, glass karta, tugma sheen ---------- */

/* Boy fon mesh: yengil, qatlamli, harakatlanmaydigan (prefers-reduced-motion da kichik). */
body { overflow-x: hidden; }
body::before {
  content: "";
  position: fixed;
  inset: 0;
  z-index: -1;
  background:
    radial-gradient(900px 600px at 10% -10%, color-mix(in srgb, var(--accent) 18%, transparent), transparent 60%),
    radial-gradient(700px 500px at 110% 120%, color-mix(in srgb, var(--accent-2) 14%, transparent), transparent 55%),
    radial-gradient(500px 400px at 50% 100%, color-mix(in srgb, var(--glow-1) 10%, transparent), transparent 45%);
  opacity: 0.55;
  transition: opacity 600ms ease;
}
@media (prefers-reduced-motion: reduce) {
  body::before { opacity: 0.35; }
}
html:not(.has-3d-world) body::before { opacity: 0.45; }

/* Hero karta — glassmorphism: shisha sathi, ichki gradient, yengil qiylinish. */
html:not(.has-3d-world) .hero--center .hero-center,
html:not(.has-3d-world) .hero--split .hero-center {
  background: color-mix(in srgb, var(--surface) 82%, transparent);
  backdrop-filter: blur(14px) saturate(130%);
  -webkit-backdrop-filter: blur(14px) saturate(130%);
  border: 1px solid color-mix(in srgb, var(--line) 55%, transparent);
  box-shadow: 0 24px 60px -16px color-mix(in srgb, var(--ink) 12%, transparent);
}
.hero-center::before {
  content: "";
  position: absolute;
  inset: 0;
  background: linear-gradient(
    135deg,
    color-mix(in srgb, var(--accent) 28%, transparent) 0%,
    color-mix(in srgb, var(--accent-2) 20%, transparent) 55%,
    transparent 100%
  );
  border-radius: inherit;
  pointer-events: none;
  z-index: 0;
}
.hero-center > * { position: relative; z-index: 1; }

/* Tugma sheen: hover da o'tkan yelkan effekti. */
.btn::after {
  content: "";
  position: absolute;
  inset: 0;
  padding: 1px;
  border-radius: inherit;
  background: linear-gradient(
    45deg,
    transparent 30%,
    color-mix(in srgb, var(--accent-ink) 18%, #fff) 50%,
    transparent 70%
  );
  -webkit-mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
  mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
  -webkit-mask-composite: destination-out;
  mask-composite: exclude;
  opacity: 0;
  transition: opacity 0.35s ease;
}
.btn:hover::after { opacity: 0.55; }

/* Kartalar: hover ko'tarilish, yorug'lik, chegarade podeg'lanish. */
.card:hover,
.plan:hover,
.work:hover {
  transform: translateY(-4px);
  box-shadow: 0 28px 64px -20px color-mix(in srgb, var(--ink) 14%, transparent);
  border-color: color-mix(in srgb, var(--accent) 35%, var(--line));
}
.card:hover .card-icon,
.plan:hover .plan-badge { color: var(--accent); }

/* Nav havolasi: pastdan chiqadigan accent chiziq. */
.nav-links a { position: relative; }
.nav-links a::after {
  content: "";
  position: absolute;
  left: 0;
  bottom: -4px;
  width: 0;
  height: 2px;
  background: var(--accent);
  border-radius: 2px;
  transition: width 0.25s ease;
}
.nav-links a:hover::after { width: 100%; }

/* Raqamlar va float-kartalar: yengil aylanish. */
.stat,
.float-card {
  transition: transform 0.35s ease, box-shadow 0.35s ease;
}
.stat:hover,
.float-card:hover {
  transform: translateY(-3px) rotate(-1deg);
  box-shadow: 0 16px 40px -12px color-mix(in srgb, var(--ink) 10%, transparent);
}

/* 104.2: markaziy hero — matn chapda, vektor illustration o'ngda (grid). */
html:not(.has-3d-world) .hero-center {
  display: grid;
  grid-template-columns: 1fr clamp(220px, 36vw, 620px);
  gap: clamp(24px, 5vw, 72px);
  align-items: center;
}
html:not(.has-3d-world) .hero-center .center-art {
  max-width: 100%;
  height: auto;
  border-radius: calc(var(--radius) + 10px);
  border: 1px solid color-mix(in srgb, var(--line) 40%, transparent);
  box-shadow: 0 30px 80px -20px color-mix(in srgb, var(--ink) 18%, transparent);
}
@media (max-width: 900px) {
  html:not(.has-3d-world) .hero-center { grid-template-columns: 1fr; }
  html:not(.has-3d-world) .center-art { max-height: 300px; width: auto; }
}

/* 105: tipografik muvozanat, tugma bosish reaksiyasi, hover yorug'ligi. */
h1, h2 { text-wrap: balance; }
.lede { text-wrap: pretty; }
.btn { transition: transform 160ms ease, box-shadow 220ms ease, background 220ms ease, color 220ms ease, border-color 220ms ease; }
.btn:active { transform: scale(0.97); }
.btn-primary:hover { box-shadow: 0 14px 34px -12px color-mix(in srgb, var(--accent) 55%, transparent); }
.btn-ghost:hover { border-color: color-mix(in srgb, var(--accent) 45%, var(--line)); }
""")

# ---------------------------------------------------------------------------
# 4c. 3D sahna (WebGL, tashqi kutubxonasiz)
# ---------------------------------------------------------------------------

SCENE3D_JS = r"""/* Conduit 3D dunyo - raw WebGL, tashqi kutubxona yo'q.
   Canvas: <canvas class="scene3d scene3d--world" data-scene="world"> —
   butun ekranni qoplaydi (fixed), kontent uning ustida turadi.
   61-bo'lim: ko'p obyektli chuqurlik (asosiy ko'pburchak, sun'iy yo'ldoshlar,
   bo'laklar, orbit halqa, yulduzlar) va scroll-kamera yo'li.
   WebGL bo'lmasa: canvas yashiriladi, .scene-fallback ko'rsatiladi.
   prefers-reduced-motion: bitta statik kadr, aylanish yo'q. */
(function () {
  'use strict';

  function hexToRgb(value) {
    var text = (value || '').trim().replace('#', '');
    if (text.length === 3) {
      text = text[0] + text[0] + text[1] + text[1] + text[2] + text[2];
    }
    if (text.length !== 6) { return [0.4, 0.7, 1.0]; }
    return [
      parseInt(text.slice(0, 2), 16) / 255,
      parseInt(text.slice(2, 4), 16) / 255,
      parseInt(text.slice(4, 6), 16) / 255
    ];
  }

  function mat4Identity() {
    return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]);
  }

  function mat4Multiply(a, b) {
    var out = new Float32Array(16);
    for (var i = 0; i < 4; i++) {
      for (var j = 0; j < 4; j++) {
        out[i * 4 + j] =
          a[i * 4] * b[j] + a[i * 4 + 1] * b[4 + j] +
          a[i * 4 + 2] * b[8 + j] + a[i * 4 + 3] * b[12 + j];
      }
    }
    return out;
  }

  function mat4Perspective(fov, aspect, near, far) {
    var f = 1 / Math.tan(fov / 2);
    var nf = 1 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far + near) * nf, -1,
      0, 0, 2 * far * near * nf, 0
    ]);
  }

  function mat4Rotation(rx, ry) {
    var cx = Math.cos(rx), sx = Math.sin(rx);
    var cy = Math.cos(ry), sy = Math.sin(ry);
    // X keyin Y: R = Ry * Rx
    return new Float32Array([
      cy, sy * sx, sy * cx, 0,
      0, cx, -sx, 0,
      -sy, cy * sx, cy * cx, 0,
      0, 0, 0, 1
    ]);
  }

  function mat4Translation(x, y, z) {
    var m = mat4Identity();
    m[12] = x; m[13] = y; m[14] = z;
    return m;
  }

  function mat4Scale(size) {
    var m = mat4Identity();
    m[0] = size; m[5] = size; m[10] = size;
    return m;
  }

  // Ikosaedr: 12 uchi, 20 yuzi (flat shading uchun har yuz alohida uchburchak).
  function buildIcosahedron() {
    var t = (1 + Math.sqrt(5)) / 2;
    var v = [
      [-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0],
      [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t],
      [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]
    ];
    var f = [
      [0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11],
      [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
      [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9],
      [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]
    ];
    var positions = new Float32Array(f.length * 9);
    var normals = new Float32Array(f.length * 9);
    var offset = 0;
    for (var i = 0; i < f.length; i++) {
      var a = v[f[i][0]], b = v[f[i][1]], c = v[f[i][2]];
      var ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
      var ac = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
      var n = [
        ab[1] * ac[2] - ab[2] * ac[1],
        ab[2] * ac[0] - ab[0] * ac[2],
        ab[0] * ac[1] - ab[1] * ac[0]
      ];
      var len = Math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) || 1;
      n = [n[0] / len, n[1] / len, n[2] / len];
      var tri = [a, b, c];
      for (var k = 0; k < 3; k++) {
        positions[offset] = tri[k][0];
        positions[offset + 1] = tri[k][1];
        positions[offset + 2] = tri[k][2];
        normals[offset] = n[0];
        normals[offset + 1] = n[1];
        normals[offset + 2] = n[2];
        offset += 3;
      }
    }
    return { positions: positions, normals: normals, count: f.length * 3 };
  }

  // Orbital halqa: hero atrofida sekin aylanadigan yupqa chiziq (60-bo'lim).
  function buildRing(segments, radius) {
    var positions = new Float32Array((segments + 1) * 3);
    var normals = new Float32Array((segments + 1) * 3);
    for (var i = 0; i <= segments; i++) {
      var angle = (i / segments) * Math.PI * 2;
      positions[i * 3] = Math.cos(angle) * radius;
      positions[i * 3 + 1] = Math.sin(angle * 3) * 0.14;
      positions[i * 3 + 2] = Math.sin(angle) * radius;
      normals[i * 3] = Math.cos(angle);
      normals[i * 3 + 1] = 0.3;
      normals[i * 3 + 2] = Math.sin(angle);
    }
    return { positions: positions, normals: normals, count: segments + 1 };
  }

  // Yulduz maydoni: chuqurlik hissi uchun nuqtalar (gl.POINTS).
  function buildStars(count) {
    var positions = new Float32Array(count * 3);
    var sizes = new Float32Array(count);
    for (var i = 0; i < count; i++) {
      var angle = i * 2.399963;
      var radius = 4.4 + ((i * 37) % 100) / 100 * 4.6;
      positions[i * 3] = Math.cos(angle) * radius;
      positions[i * 3 + 1] = Math.sin(i * 1.7) * 3.1;
      positions[i * 3 + 2] = Math.sin(angle) * radius - 1.6;
      sizes[i] = 1.4 + ((i * 53) % 100) / 100 * 3.1;
    }
    return { positions: positions, sizes: sizes, count: count };
  }

  var VERTEX_SHADER = [
    'attribute vec3 aPos;',
    'attribute vec3 aNormal;',
    'uniform mat4 uProj;',
    'uniform mat4 uView;',
    'uniform mat4 uModel;',
    'varying vec3 vNormal;',
    'varying vec3 vViewPos;',
    'void main() {',
    '  vec4 world = uModel * vec4(aPos, 1.0);',
    '  vNormal = mat3(uModel) * aNormal;',
    '  vViewPos = (uView * world).xyz;',
    '  gl_Position = uProj * uView * world;',
    '}'
  ].join('\n');

  var FRAGMENT_SHADER = [
    'precision mediump float;',
    'uniform vec3 uColorA;',
    'uniform vec3 uColorB;',
    'uniform float uPulse;',
    'varying vec3 vNormal;',
    'varying vec3 vViewPos;',
    'void main() {',
    '  vec3 n = normalize(vNormal);',
    '  vec3 lightDir = normalize(vec3(0.45, 0.8, 0.55));',
    '  float diff = max(dot(n, lightDir), 0.0);',
    '  float rim = pow(1.0 - abs(n.z), 2.0);',
    '  vec3 color = mix(uColorA, uColorB, n.y * 0.5 + 0.5);',
    '  color = color * (0.32 + 0.68 * diff) + uColorB * rim * 0.55;',
    '  float alpha = 0.72 + 0.24 * diff + uPulse * 0.04;',
    '  gl_FragColor = vec4(color, alpha);',
    '}'
  ].join('\n');

  var STAR_VERTEX = [
    'attribute vec3 aPos;',
    'attribute float aSize;',
    'uniform mat4 uProj;',
    'uniform mat4 uView;',
    'uniform float uTime;',
    'uniform float uDpr;',
    'varying float vFade;',
    'void main() {',
    '  vec3 p = aPos;',
    '  p.y += sin(uTime * 0.6 + aPos.x * 0.9) * 0.15;',
    '  gl_Position = uProj * uView * vec4(p, 1.0);',
    '  gl_PointSize = aSize * uDpr;',
    '  vFade = clamp(0.35 + 0.65 * sin(uTime * 1.3 + aPos.z * 1.7), 0.15, 1.0);',
    '}'
  ].join('\n');

  var STAR_FRAGMENT = [
    'precision mediump float;',
    'uniform vec3 uColor;',
    'varying float vFade;',
    'void main() {',
    '  vec2 d = gl_PointCoord - vec2(0.5);',
    '  float r = length(d);',
    '  if (r > 0.5) { discard; }',
    '  float glow = smoothstep(0.5, 0.0, r);',
    '  gl_FragColor = vec4(uColor, glow * 0.55 * vFade);',
    '}'
  ].join('\n');

  function compile(gl, type, source) {
    var shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      gl.deleteShader(shader);
      return null;
    }
    return shader;
  }

  function createScene(canvas) {
    var gl = canvas.getContext('webgl', { alpha: true, antialias: true, premultipliedAlpha: true });
    if (!gl) { return null; }

    var vs = compile(gl, gl.VERTEX_SHADER, VERTEX_SHADER);
    var fs = compile(gl, gl.FRAGMENT_SHADER, FRAGMENT_SHADER);
    if (!vs || !fs) { return null; }
    var program = gl.createProgram();
    gl.attachShader(program, vs);
    gl.attachShader(program, fs);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) { return null; }
    gl.useProgram(program);

    var mesh = buildIcosahedron();
    var posBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, posBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, mesh.positions, gl.STATIC_DRAW);
    var posLoc = gl.getAttribLocation(program, 'aPos');
    gl.enableVertexAttribArray(posLoc);
    gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);

    var normBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, normBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, mesh.normals, gl.STATIC_DRAW);
    var normLoc = gl.getAttribLocation(program, 'aNormal');
    gl.enableVertexAttribArray(normLoc);
    gl.vertexAttribPointer(normLoc, 3, gl.FLOAT, false, 0, 0);

    // 60-bo'lim: qo'shimcha qatlamlar — orbital halqa va yulduz maydoni.
    var ring = buildRing(120, 2.15);
    var ringPosBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, ringPosBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, ring.positions, gl.STATIC_DRAW);
    var ringNormBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, ringNormBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, ring.normals, gl.STATIC_DRAW);

    var stars = buildStars(110);
    var starProgram = null;
    var starUniforms = null;
    var starPosBuffer = null;
    var starSizeBuffer = null;
    var starVS = compile(gl, gl.VERTEX_SHADER, STAR_VERTEX);
    var starFS = compile(gl, gl.FRAGMENT_SHADER, STAR_FRAGMENT);
    if (starVS && starFS) {
      starProgram = gl.createProgram();
      gl.attachShader(starProgram, starVS);
      gl.attachShader(starProgram, starFS);
      gl.linkProgram(starProgram);
      if (gl.getProgramParameter(starProgram, gl.LINK_STATUS)) {
        starPosBuffer = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, starPosBuffer);
        gl.bufferData(gl.ARRAY_BUFFER, stars.positions, gl.STATIC_DRAW);
        starSizeBuffer = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, starSizeBuffer);
        gl.bufferData(gl.ARRAY_BUFFER, stars.sizes, gl.STATIC_DRAW);
        starUniforms = {
          proj: gl.getUniformLocation(starProgram, 'uProj'),
          view: gl.getUniformLocation(starProgram, 'uView'),
          time: gl.getUniformLocation(starProgram, 'uTime'),
          dpr: gl.getUniformLocation(starProgram, 'uDpr'),
          color: gl.getUniformLocation(starProgram, 'uColor')
        };
      } else {
        starProgram = null;
      }
    }

    var styles = getComputedStyle(document.documentElement);
    var colorA = hexToRgb(styles.getPropertyValue('--accent'));
    var colorB = hexToRgb(styles.getPropertyValue('--accent-2'));

    var uniforms = {
      proj: gl.getUniformLocation(program, 'uProj'),
      view: gl.getUniformLocation(program, 'uView'),
      model: gl.getUniformLocation(program, 'uModel'),
      colorA: gl.getUniformLocation(program, 'uColorA'),
      colorB: gl.getUniformLocation(program, 'uColorB'),
      pulse: gl.getUniformLocation(program, 'uPulse')
    };
    gl.uniform3fv(uniforms.colorA, new Float32Array(colorA));
    gl.uniform3fv(uniforms.colorB, new Float32Array(colorB));
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.enable(gl.DEPTH_TEST);

    // 61-bo'lim: dunyo rejimida chuqurlik obyektlari.
    var isWorld = canvas.dataset.scene === 'world';
    var satellites = [];
    var shards = [];
    if (isWorld) {
      for (var s = 0; s < 7; s++) {
        satellites.push({
          radius: 2.35 + (s % 3) * 0.62,
          speed: 0.13 + s * 0.028,
          phase: s * 0.92,
          size: 0.12 + (s % 4) * 0.036,
          yOff: Math.sin(s * 2.1) * 1.05
        });
      }
      for (var h = 0; h < 12; h++) {
        shards.push({
          x: Math.cos(h * 2.399) * (1.9 + (h % 5) * 0.5),
          y: Math.sin(h * 1.7) * 2.4,
          z: Math.sin(h * 2.399) * (1.9 + (h % 5) * 0.5),
          size: 0.045 + (h % 4) * 0.022,
          speed: 0.18 + (h % 6) * 0.05
        });
      }
    }

    var pointer = { x: 0, y: 0 };
    var scrollTurn = 0;
    var worldProgress = 0;
    var start = performance.now();
    var frames = 0;

    function updateProgress() {
      var doc = document.documentElement;
      var max = Math.max(1, (doc.scrollHeight || 0) - window.innerHeight);
      worldProgress = Math.min(1, Math.max(0, (window.scrollY || 0) / max));
      canvas.dataset.scrollProgress = worldProgress.toFixed(3);
    }

    function resize() {
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      var width = Math.max(1, Math.round(canvas.clientWidth * dpr));
      var height = Math.max(1, Math.round(canvas.clientHeight * dpr));
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
      }
      gl.viewport(0, 0, canvas.width, canvas.height);
    }

    function draw(time) {
      resize();
      var elapsed = (time - start) / 1000;
      if (isWorld) { updateProgress(); }
      var rx = -0.35 + pointer.y * 0.35 + Math.sin(elapsed * 0.4) * 0.12;
      var ry = elapsed * 0.5 + pointer.x * 0.6 + scrollTurn;
      var proj = mat4Perspective(Math.PI / 4, canvas.width / Math.max(1, canvas.height), 0.1, 100);
      // 60/61-bo'lim: scroll — kamera yo'li (dolly + ko'tarilish + burilish).
      var dolly = Math.min(0.95, (window.scrollY || 0) * 0.0011);
      var view = mat4Translation(0, 0, -4.2 + dolly);
      var model = mat4Multiply(mat4Rotation(rx, ry), mat4Identity());
      if (isWorld) {
        var camZ = -6.3 + worldProgress * 3.4;
        var camY = worldProgress * 1.25;
        view = mat4Translation(0, -camY, camZ);
        rx = -0.22 + pointer.y * 0.26 - worldProgress * 0.32;
        ry = elapsed * 0.24 + pointer.x * 0.5 + worldProgress * 1.6;
        // Siljishni to'g'ridan-to'g'ri matritsaga yozamiz: mat4Multiply ichida
        // ko'paytirish tartibi tufayli T*R*S zanjirida scale siljishga ham
        // ta'sir qilardi (obyekt markazi 2.75 o'rniga ~1.37 bo'lardi).
        model = mat4Multiply(mat4Rotation(rx, ry), mat4Scale(0.55));
        model[12] = 3.2;
        model[13] = 0.1 + Math.sin(elapsed * 0.5) * 0.12;
        model[14] = 0;
      }
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

      if (starProgram) {
        gl.useProgram(starProgram);
        gl.uniformMatrix4fv(starUniforms.proj, false, proj);
        gl.uniformMatrix4fv(starUniforms.view, false, view);
        gl.uniform1f(starUniforms.time, elapsed);
        gl.uniform1f(starUniforms.dpr, Math.min(window.devicePixelRatio || 1, 2));
        gl.uniform3f(starUniforms.color, colorB[0], colorB[1], colorB[2]);
        var starPosLoc = gl.getAttribLocation(starProgram, 'aPos');
        var starSizeLoc = gl.getAttribLocation(starProgram, 'aSize');
        gl.bindBuffer(gl.ARRAY_BUFFER, starPosBuffer);
        gl.enableVertexAttribArray(starPosLoc);
        gl.vertexAttribPointer(starPosLoc, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, starSizeBuffer);
        gl.enableVertexAttribArray(starSizeLoc);
        gl.vertexAttribPointer(starSizeLoc, 1, gl.FLOAT, false, 0, 0);
        gl.disable(gl.DEPTH_TEST);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
        gl.drawArrays(gl.POINTS, 0, stars.count);
        gl.enable(gl.DEPTH_TEST);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.useProgram(program);
        // Asosiy programmaning atributlarini qayta bog'laymiz (nuqta programmasi
        // ularni o'zgartirib qo'ygan bo'lishi mumkin).
        gl.bindBuffer(gl.ARRAY_BUFFER, posBuffer);
        gl.enableVertexAttribArray(posLoc);
        gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, normBuffer);
        gl.enableVertexAttribArray(normLoc);
        gl.vertexAttribPointer(normLoc, 3, gl.FLOAT, false, 0, 0);
      }

      gl.uniformMatrix4fv(uniforms.proj, false, proj);
      gl.uniformMatrix4fv(uniforms.view, false, view);
      gl.uniformMatrix4fv(uniforms.model, false, model);
      gl.uniform1f(uniforms.pulse, 0.5 + Math.sin(elapsed * 1.4) * 0.5);
      gl.drawArrays(gl.TRIANGLES, 0, mesh.count);

      // 61-bo'lim: sun'iy yo'ldoshlar va bo'laklar — chuqurlik qatlamlari.
      if (isWorld) {
        for (var si = 0; si < satellites.length; si++) {
          var sat = satellites[si];
          var ang = elapsed * sat.speed + sat.phase + worldProgress * 1.4;
          // 61-bo'lim: sun'iy yo'ldoshlar asosiy obyekt atrofida o'ng tomonda
          // aylanadi (markaz matritsaga to'g'ridan-to'g'ri yoziladi).
          var satModel = mat4Multiply(
            mat4Rotation(elapsed * 0.8 + sat.phase, elapsed * 1.1 + sat.phase),
            mat4Scale(sat.size)
          );
          satModel[12] = 4.0 + Math.cos(ang) * (0.5 + sat.radius * 0.28);
          satModel[13] = sat.yOff + Math.sin(elapsed * 0.6 + sat.phase) * 0.22;
          satModel[14] = Math.sin(ang) * (0.5 + sat.radius * 0.28) - 0.4;
          gl.uniformMatrix4fv(uniforms.model, false, satModel);
          gl.uniform1f(uniforms.pulse, 0.35);
          gl.drawArrays(gl.TRIANGLES, 0, mesh.count);
        }
        for (var hi = 0; hi < shards.length; hi++) {
          var sh = shards[hi];
          var drift = elapsed * sh.speed + worldProgress * 1.2;
          var shModel = mat4Multiply(mat4Rotation(drift, drift * 0.7), mat4Scale(sh.size));
          shModel[12] = 3.75 + sh.x * 0.55;
          shModel[13] = sh.y + Math.sin(drift) * 0.3;
          shModel[14] = sh.z;
          gl.uniformMatrix4fv(uniforms.model, false, shModel);
          gl.drawArrays(gl.TRIANGLES, 0, mesh.count);
        }
        canvas.dataset.objects = String(satellites.length + shards.length);
      }

      // Orbital halqa: teskari yo'nalishda sekin aylanadi.
      var ringModel = mat4Multiply(mat4Rotation(1.35, -elapsed * 0.32), mat4Identity());
      gl.uniformMatrix4fv(uniforms.model, false, ringModel);
      gl.bindBuffer(gl.ARRAY_BUFFER, ringPosBuffer);
      gl.enableVertexAttribArray(posLoc);
      gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, ringNormBuffer);
      gl.enableVertexAttribArray(normLoc);
      gl.vertexAttribPointer(normLoc, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.LINE_LOOP, 0, ring.count);

      frames++;
      canvas.dataset.frames = String(frames);
    }

    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce) {
      draw(performance.now());
      return { resize: resize, reduce: true };
    }

    var running = false;
    var rafId = 0;
    function loop(time) {
      if (!running) { return; }
      draw(time);
      rafId = window.requestAnimationFrame(loop);
    }
    function play() {
      if (running) { return; }
      running = true;
      rafId = window.requestAnimationFrame(loop);
    }
    function pause() {
      running = false;
      window.cancelAnimationFrame(rafId);
    }

    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) { play(); } else { pause(); }
        });
      }, { threshold: 0.05 }).observe(canvas);
    } else {
      play();
    }
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) { pause(); } else { play(); }
    });

    window.addEventListener('pointermove', function (event) {
      var rect = canvas.getBoundingClientRect();
      pointer.x = ((event.clientX - rect.left) / Math.max(1, rect.width) - 0.5) * 2;
      pointer.y = ((event.clientY - rect.top) / Math.max(1, rect.height) - 0.5) * 2;
    }, { passive: true });

    window.addEventListener('scroll', function () {
      scrollTurn = (window.scrollY || 0) * 0.0016;
    }, { passive: true });

    return { resize: resize, play: play };
  }

  function markFallback(canvas) {
    canvas.setAttribute('hidden', '');
    canvas.classList.add('scene-off');
    var fallback = canvas.parentElement && canvas.parentElement.querySelector('.scene-fallback');
    if (fallback) { fallback.classList.add('scene-fallback-on'); }
  }

  function init() {
    var scenes = Array.prototype.slice.call(document.querySelectorAll('canvas.scene3d'));

    scenes.forEach(function (canvas) {
      // 77-bo'lim: three.js sahna allaqachon chizayotgan bo'lsa, raw WebGL
      // qatlamini umuman yaratmaymiz — aks holda ikki renderer ustma-ust tushadi.
      if (canvas.dataset.three === '1') { return; }
      var handle = null;
      try {
        handle = createScene(canvas);
      } catch (error) {
        handle = null;
      }
      if (!handle) {
        markFallback(canvas);
        return;
      }
      canvas.dataset.webgl = '1';
      window.addEventListener('resize', handle.resize, { passive: true });
    });
    initTilt();
    initReveal();
  }

  // 60-bo'lim: bo'limlar scroll'da paydo bo'ladi (faqat premium/3D sahifada).
  function initReveal() {
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { return; }
    // 64-bo'lim: `?static=1` — to'liq sahifa skrinshoti/chop etish uchun
    // barcha bo'limlar darhol ko'rinadi (scroll-reveal o'chadi).
    if (location.search.indexOf('static=1') !== -1) { return; }
    var targets = document.querySelectorAll('main > section');
    if (!targets.length) { return; }
    if (!('IntersectionObserver' in window)) {
      Array.prototype.forEach.call(targets, function (node) {
        node.classList.add('reveal', 'is-visible');
      });
      return;
    }
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) { return; }
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.14, rootMargin: '0px 0px -8% 0px' });
    Array.prototype.forEach.call(targets, function (node, index) {
      if (index === 0) { return; } // Hero darhol ko'rinadi.
      node.classList.add('reveal');
      observer.observe(node);
    });
    // 64-bo'lim: yashirish faqat JS kuzatuvchi tayyor bo'lgach yoqiladi —
    // aks holda JS xatosida/chop etishda sahifa bo'sh ko'rinardi.
    document.documentElement.dataset.revealReady = '1';
    document.documentElement.dataset.reveal = String(targets.length - 1);
  }

  // Kartalarda chuqurlik: sichqoncha ostida yengil 3D burilish.
  function initTilt() {
    if (window.matchMedia && !window.matchMedia('(hover: hover)').matches) { return; }
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { return; }
    var nodes = document.querySelectorAll('.card, .work, .plan');
    Array.prototype.forEach.call(nodes, function (node) {
      node.classList.add('tilt');
      node.addEventListener('pointermove', function (event) {
        var rect = node.getBoundingClientRect();
        var px = (event.clientX - rect.left) / Math.max(1, rect.width) - 0.5;
        var py = (event.clientY - rect.top) / Math.max(1, rect.height) - 0.5;
        node.style.setProperty('--tilt-x', (py * -7).toFixed(2) + 'deg');
        node.style.setProperty('--tilt-y', (px * 9).toFixed(2) + 'deg');
      }, { passive: true });
      node.addEventListener('pointerleave', function () {
        node.style.setProperty('--tilt-x', '0deg');
        node.style.setProperty('--tilt-y', '0deg');
      }, { passive: true });
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
"""

JS_TEMPLATE = Template("""// $brand — sahifa xatti-harakati (qo'shimcha kutubxonasiz).
(function () {
  "use strict";

  var body = document.body;
  var toggle = document.querySelector(".nav-toggle");
  var links = document.querySelectorAll("#navLinks a");

  if (toggle) {
    toggle.addEventListener("click", function () {
      var open = body.classList.toggle("nav-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  links.forEach(function (link) {
    link.addEventListener("click", function () {
      body.classList.remove("nav-open");
      if (toggle) toggle.setAttribute("aria-expanded", "false");
    });
  });

  var header = document.querySelector(".site-header");
  var onScroll = function () {
    if (!header) return;
    header.classList.toggle("is-scrolled", window.scrollY > 8);
  };
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  var reveal = document.querySelectorAll("[data-reveal]");
  if ("IntersectionObserver" in window && reveal.length) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.15 });
    reveal.forEach(function (el) { observer.observe(el); });
  } else {
    reveal.forEach(function (el) { el.classList.add("is-visible"); });
  }

  var year = document.getElementById("year");
  if (year) year.textContent = String(new Date().getFullYear());
})();
""")


def _build_stats(brief: Dict[str, Any]) -> str:
    return "".join(
        f'<div class="stat"><strong>{value}</strong><span>{label}</span></div>'
        for value, label in brief["stats"]
    )


def _build_feature_cards(brief: Dict[str, Any]) -> str:
    return "".join(
        f'<article class="card" data-reveal>'
        f'<div class="card-icon">{_icon(icon)}</div>'
        f"<h3>{title}</h3><p>{text}</p></article>"
        for icon, title, text in brief["features"]
    )


def _build_features(brief: Dict[str, Any], variant: str = "split") -> str:
    """Feature bloklari hero variantiga mos tuzilma beradi (67-bo'lim).

    split -> kartalar, center -> indeksli qatorlar, editorial -> raqamlangan
    ro'yxat, band -> gorizontal ustunlar. Mazmun bir xil, tuzilma boshqa.
    """
    if variant == "center":
        return "".join(
            f'<article class="feature-row" data-reveal>'
            f'<span class="feature-index">{index:02d}</span>'
            f'<div class="feature-icon">{_icon(icon)}</div>'
            f"<div class=\"feature-body\"><h3>{title}</h3><p>{text}</p></div></article>"
            for index, (icon, title, text) in enumerate(brief["features"], 1)
        )
    if variant == "editorial":
        return "".join(
            f'<article class="feature-list-item" data-reveal>'
            f'<span class="feature-num">{index:02d}</span>'
            f'<div><h3>{title}</h3><p>{text}</p></div></article>'
            for index, (icon, title, text) in enumerate(brief["features"], 1)
        )
    if variant == "band":
        return "".join(
            f'<article class="feature-cell" data-reveal>'
            f'<span class="feature-index">{index:02d}</span>'
            f'<div class="card-icon">{_icon(icon)}</div>'
            f"<h3>{title}</h3><p>{text}</p></article>"
            for index, (icon, title, text) in enumerate(brief["features"], 1)
        )
    return _build_feature_cards(brief)


FEATURE_CLASSES = {
    "split": "cards",
    "center": "feature-rows",
    "editorial": "feature-list",
    "band": "feature-band",
}


def _build_showcase(
    brief: Dict[str, Any],
    art_paths: Optional[list] = None,
    photo_paths: Optional[list] = None,
    variant: str = "split",
    strict_real: bool = False,
) -> str:
    if not brief["sections"]["showcase"]:
        return ""
    paths = art_paths or []
    photos = photo_paths or []
    # 92.6: foto fayli indeks bo'yicha bog'lanadi (`work-2.jpg` -> 2-karta).
    # Ro'yxatda bo'shliq bo'lsa (masalan work-2 topilmadi) keyingi karta
    # boshqa kartaning fotosini olib qolmaydi — o'rniga o'z SVG arti chiqadi.
    photo_map: Dict[int, str] = {}
    for path in photos:
        match = re.match(r"work-(\d+)\.", os.path.basename(str(path)))
        if match:
            photo_map[int(match.group(1)) - 1] = str(path)

    def card(index: int, title: str, text: str) -> str:
        photo = photo_map.get(index) or ""
        if not photo and not photo_map and index < len(photos):
            # work-N nomli fayllar yo'q (tashqi ro'yxat) — tartib bo'yicha olamiz.
            photo = str(photos[index] or "")
        if photo:
            # 64-bo'lim: internetdan topilgan haqiqiy foto ustuvor.
            visual = (
                f'<div class="work-thumb"><img class="work-img" src="{photo}" '
                f'alt="{html.escape(title)}" width="900" height="620" loading="lazy" decoding="async"></div>'
            )
        elif strict_real:
            # Saytda real fotolar bor, lekin bu karta uchun foto topilmadi:
            # SVG fallback "haqiqiy foto" deb ko'rsatilmaydi (jim PASS yo'q).
            visual = '<div class="work-thumb work-thumb--photo-missing" aria-hidden="true"></div>'
        elif index < len(paths):
            # 62-bo'lim: oflayn rejimda kod bilan generatsiya qilingan vektor
            # rasm (brend palitrasida).
            visual = (
                f'<div class="work-thumb"><img class="work-img" src="{paths[index]}" '
                f'alt="{html.escape(title)}" width="900" height="620" loading="lazy" decoding="async"></div>'
            )
        else:
            visual = '<div class="work-thumb" aria-hidden="true"></div>'
        return (
            f'<article class="work" data-reveal>{visual}'
            f'<div class="work-body"><h3>{title}</h3><p>{text}</p></div></article>'
        )

    items = "".join(card(i, title, text) for i, (title, text) in enumerate(brief["showcase"]))
    is_portfolio = brief["niche"] in ("portfolio", "agency")
    heading = "Tanlangan ishlar" if is_portfolio else "Tarkib"
    lede = (
        "So'nggi loyihalardan namunalar: nima qilingan va qanday natija bergan."
        if is_portfolio
        else "Asosiy yo'nalishlar va tarkib haqida qisqacha ma'lumot."
    )
    showcase_class = "showcase"
    if variant == "editorial":
        showcase_class += " showcase--stack"
    elif variant == "band":
        showcase_class += " showcase--strip"
    return (
        '<section class="section" id="ishlar"><div class="container">'
        f'<div class="section-head" data-reveal><p class="eyebrow"><span class="dot"></span>{heading}</p>'
        f"<h2>{'Ishlarim' if is_portfolio else 'Nimalar bor'}</h2>"
        f'<p class="section-lede">{lede}</p></div>'
        f'<div class="{showcase_class}">{items}</div></div></section>'
    )


NICHE_PRICING: Dict[str, Any] = {
    "barber": (
        "Xizmat narxlari",
        "Aniq narx, yashirin to'lovsiz. Har bir xizmat oxirida hisob-kitob.",
        [
            ("Soch olish", "80 000", "so'm", ["Yuvish va styling", "25 daqiqa", "Usta tanlash"], False),
            ("Soch + soqol", "130 000", "so'm", ["Premium parvarish", "45 daqiqa", "Issiq sochiq"], True),
            ("Bolalar uchun", "60 000", "so'm", ["O'yin burchagi", "Sabrli usta", "20 daqiqa"], False),
        ],
    ),
    "restaurant": (
        "Menyu narxlari",
        "Kunlik tayyor taomlar. Narxlar porsiya uchun ko'rsatilgan.",
        [
            ("Nonushta", "45 000", "so'm", ["Choy yoki qahva", "Ikki xil taom", "Yangi non"], False),
            ("Tushlik set", "75 000", "so'm", ["Sho'rva", "Asosiy taom", "Salat"], True),
            ("Banket", "Kelishiladi", "", ["Alohida zal", "Shaxsiy menyu", "Xizmat ko'rsatish"], False),
        ],
    ),
    "fitness": (
        "Tariflar",
        "Yashirin to'lovsiz. Muzlatish imkoniyati barcha tariflarda bor.",
        [
            ("Bir mashg'ulot", "50 000", "so'm", ["Trener bilan", "Dush va shkaf", "1 soat"], False),
            ("Oylik", "450 000", "so'm / oy", ["Cheksiz tashrif", "Guruh mashqlari", "Tana tahlili"], True),
            ("Yillik", "4 500 000", "so'm / yil", ["2 oy sovg'a", "Shaxsiy reja", "Muzlatish"], False),
        ],
    ),
    "education": (
        "Kurs narxlari",
        "To'lovni 3 qismga bo'lish mumkin, qo'shimcha to'lovsiz.",
        [
            ("Bitta kurs", "1 200 000", "so'm", ["24 dars", "Amaliy topshiriqlar", "Sertifikat"], False),
            ("To'liq dastur", "2 900 000", "so'm", ["Barcha kurslar", "Portfolio loyiha", "Ish topishga yordam"], True),
            ("Korporativ", "Kelishiladi", "", ["Jamoa uchun", "Moslashuvchan jadval", "Hisobot"], False),
        ],
    ),
}


def _build_pricing(brief: Dict[str, Any], variant: str = "cards") -> str:
    if not brief["sections"]["pricing"]:
        return ""
    niche = str(brief.get("niche") or "default")
    arch = site_archetypes.get(str(brief.get("archetype") or ""))
    preset = arch.get("pricing") if arch.get("pricing") else NICHE_PRICING.get(niche)
    if preset:
        title, lede, plans = preset
    else:
        title = "Shaffof tariflar"
        lede = "Yashirin to'lov yo'q. Istalgan vaqtda o'zgartirish mumkin."
        plans = [
            ("Boshlang'ich", "490 000", "so'm / oy", ["Asosiy imkoniyatlar", "1 foydalanuvchi", "Email yordam"], False),
            ("Standart", "990 000", "so'm / oy", ["Barcha imkoniyatlar", "5 foydalanuvchi", "Tezkor yordam", "Hisobotlar"], True),
            ("Biznes", "Kelishiladi", "", ["Cheksiz foydalanuvchi", "Shaxsiy menejer", "Integratsiyalar", "SLA kafolati"], False),
        ]
    if variant == "table":
        rows = "".join(
            f"<tr><td><strong>{name}</strong></td><td>{price} {unit}</td>"
            f"<td>{'Tanlangan' if featured else '—'}</td>"
            f"<td>{' · '.join(features) if features else '—'}</td></tr>"
            for name, price, unit, features, featured in plans
        )
        cards_html = (
            '<table class="pricing-table"><thead><tr><th>Tarif</th><th>Narx</th>'
            '<th>Holat</th><th>Imkoniyatlar</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>"
        )
    elif variant == "list":
        items = []
        for name, price, unit, features, featured in plans:
            badge = '<span class="plan-badge">Tanlangan</span>' if featured else ""
            unit_html = f"<span>{unit}</span>" if unit else ""
            rows = "".join(f"<li>{_icon('check', 16)}<span>{feat}</span></li>" for feat in features)
            items.append(
                '<div class="plan-list-item" data-reveal>'
                f"{badge}"
                f"<h3>{name}</h3>"
                f'<p class="plan-price">{price} {unit_html}</p>'
                f"<ul>{rows}</ul></div>"
            )
        cards_html = "".join(items)
    else:
        cards = []
        for name, price, unit, features, featured in plans:
            rows = "".join(f"<li>{_icon('check', 16)}<span>{feat}</span></li>" for feat in features)
            badge = '<span class="plan-badge">Tanlangan</span>' if featured else ""
            unit_html = f"<span>{unit}</span>" if unit else ""
            cards.append(
                f'<div class="plan{" featured" if featured else ""}" data-reveal>{badge}'
                f"<h3>{name}</h3>"
                f'<p class="plan-price">{price} {unit_html}</p>'
                f"<ul>{rows}</ul>"
                f'<a class="btn {"btn-primary" if featured else "btn-ghost"}" href="#aloqa">Tanlash</a></div>'
            )
        cards_html = "".join(cards)
    return (
        '<section class="section" id="narxlar"><div class="container">'
        f'<div class="section-head" data-reveal><p class="eyebrow"><span class="dot"></span>Narxlar</p>'
        f"<h2>{title}</h2>"
        f'<p class="section-lede">{lede}</p></div>'
        f'<div class="pricing pricing--{variant}">{cards_html}</div></div></section>'
    )


def _build_faq(brief: Dict[str, Any]) -> str:
    if not brief["sections"]["faq"]:
        return ""
    items = "".join(
        f"<details data-reveal><summary>{question}</summary><p>{answer}</p></details>"
        for question, answer in brief["faq"]
    )
    return (
        '<section class="section" id="savollar" aria-label="Savollar va javoblar"><div class="container">'
        '<div class="section-head" data-reveal><p class="eyebrow"><span class="dot"></span>Savollar</p>'
        "<h2>Ko'p so'raladigan savollar</h2></div>"
        f'<div class="faq">{items}</div></div></section>'
    )


def _build_contact_rows(brief: Dict[str, Any]) -> str:
    contact = brief["contact"]
    rows = []
    if contact.get("phone"):
        rows.append(f'<p class="contact-row">{_icon("phone", 18)}<span>{contact["phone"]}</span></p>')
    if contact.get("email"):
        rows.append(f'<p class="contact-row">{_icon("mail", 18)}<span>{contact["email"]}</span></p>')
    if contact.get("telegram"):
        rows.append(f'<p class="contact-row">{_icon("users", 18)}<span>{contact["telegram"]}</span></p>')
    if not rows:
        # Aloqa ma'lumoti berilmagan bo'lsa, bo'sh ustun qoldirmaymiz va
        # o'ylab topilgan telefon/emailni ham yozmaymiz. 92.5: shablon
        # "24 soat ichida javob beramiz" o'rniga nishaning ish vaqti.
        content = NICHES.get(brief.get("niche") or "default", NICHES["default"])
        hint = brief.get("contact_hint") or content.get("contact_hint") or ""
        if hint:
            rows.append(f'<p class="contact-row">{_icon("clock", 18)}<span>{html.escape(str(hint))}</span></p>')
    return "".join(rows)


EDITOR_JS = r"""/* Conduit sayt muharriri — faqat ?edit=1 bilan ishlaydi.
   Oddiy tashrifda hech narsa qilmaydi: sahifa statik qoladi. */
(function () {
  if (!/[?&]edit=1(?:&|$)/.test(window.location.search)) return;
  var KEY = 'conduit-site-edit:' + window.location.pathname;
  var saved = {};
  try { saved = JSON.parse(window.localStorage.getItem(KEY) || '{}') || {}; } catch (err) { saved = {}; }

  var targets = document.querySelectorAll(
    'h1, h2, h3, p.lede, .section-lede, .stat span, .plan h3, .plan-price, summary, blockquote, figcaption strong'
  );

  Array.prototype.forEach.call(targets, function (el, index) {
    var key = 'e' + index;
    el.setAttribute('contenteditable', 'true');
    el.setAttribute('data-edit-key', key);
    if (saved[key]) el.textContent = saved[key];
    el.addEventListener('blur', function () {
      saved[key] = el.textContent;
      try { window.localStorage.setItem(KEY, JSON.stringify(saved)); } catch (err) {}
    });
  });

  var bar = document.createElement('div');
  bar.className = 'editor-bar';
  var hint = document.createElement('span');
  hint.textContent = 'Tahrirlash rejimi — matn ustiga bosing';
  var save = document.createElement('button');
  save.type = 'button';
  save.textContent = 'HTML yuklab olish';
  save.addEventListener('click', function () {
    var clone = document.documentElement.cloneNode(true);
    Array.prototype.forEach.call(clone.querySelectorAll('[contenteditable]'), function (el) {
      el.removeAttribute('contenteditable');
      el.removeAttribute('data-edit-key');
    });
    var barClone = clone.querySelector('.editor-bar');
    if (barClone) barClone.parentNode.removeChild(barClone);
    var blob = new Blob(['<!doctype html>\n' + clone.outerHTML], { type: 'text/html;charset=utf-8' });
    var link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'index.html';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  });
  bar.appendChild(hint);
  bar.appendChild(save);
  document.body.appendChild(bar);
})();
"""


def build_site_files(brief: Dict[str, Any], photos: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """Brifdan HTML, CSS, JS, tahrirlash skripti va dizayn specni qaytaradi.

    64-bo'lim: `photos` berilsa (`site_images.fetch_for_brief` natijasi),
    showcase kartalari va CTA foni haqiqiy foto bilan to'ldiriladi; aks holda
    kod bilan chizilgan SVG ishlatiladi.
    """
    photos = photos if isinstance(photos, dict) and photos.get("ok") else {}
    theme = brief["theme"]
    colors = theme["colors"]
    display_font, body_font = theme["fonts"]
    nav_links = "".join(f'<a href="{href}">{label}</a>' for href, label in _nav_items(brief))
    footer_links = "".join(f'<a href="{href}">{label}</a>' for href, label in _nav_items(brief))
    contact_href = _contact_href(brief["contact"])
    contact_label = _contact_label(brief["contact"])
    title = f'{brief["brand"]} — {brief["label"]}'
    description = re.sub(r"<[^>]+>", "", brief["subhead"])[:155]
    stats = brief["stats"]
    # 92.5: matn manbai — brif (LLM/tahrir) ustun, bo'lmasa nisha matni.
    niche_content = NICHES.get(str(brief.get("niche") or "default"), NICHES["default"])

    def _copy(key: str) -> str:
        value = brief.get(key) or niche_content.get(key) or ""
        return html.escape(str(value))

    # 68-bo'lim: animatsiya qatlami (repo ichidan, CDN emas).
    anime_js = _bundled_asset(os.path.join("vendor", "anime.min.js"))
    motion_js = _bundled_asset("motion.js")
    motion_tags = ""
    if anime_js and motion_js:
        motion_tags = (
            '<script src="assets/vendor/anime.min.js" defer></script>\n'
            '<script src="assets/motion.js" defer></script>\n'
        )

    # Tuzilma varianti: `brief` ichida bo'lmasa, kalit so'z/soha bo'yicha tanlanadi.
    three_d = bool(brief.get("three_d"))
    brief["layout"] = brief.get("layout") or _pick_layout(
        brief.get("goal", ""), brief["niche"], three_d
    )

    variant = brief.get("hero_variant") or _pick_hero(brief)
    variant_class = f" hero--{variant if variant in HERO_TEMPLATES else 'split'}"
    # 77-bo'lim: three.js sahnalari — uch xil ko'rinish (zarrachalar, shahar, tugun, model).
    three_variant = brief.get("three_variant") or _pick_three_variant(brief)
    brief["three_variant"] = three_variant
    brief["three_variant"] = three_variant
    three_js = _bundled_asset(os.path.join("vendor", "three.min.js"))
    three_scene = _bundled_asset("scene3d_three.js")
    if three_scene:
        library = _scene_library_js()
        if library:
            # Registr yadrodan OLDIN yuklanadi: yadro sahifada darhol `boot()`
            # qiladi va `window.__CONDUIT_SCENES` tayyor bo'lishi kerak.
            three_scene = "/* ---- scenes registry ---- */\n" + library + "\n" + three_scene
    three_tags = ""
    if three_js and three_scene:
        three_tags = (
            '<script src="assets/vendor/three.min.js" defer></script>\n'
            '<script src="assets/scene3d_three.js" defer></script>\n'
        )

    scene3d_name = str(brief.get("scene3d") or "") if three_d else ""
    scene_attr = f' data-scene3d="{html.escape(scene3d_name)}"' if scene3d_name else ""
    if three_d:
        # 61-bo'lim: 3D — hero ichida emas, butun ekran "dunyo" sifatida.
        # Canvas body boshida (fixed, viewportni qoplaydi), kontent ustida parda.
        scene_markup = ""
        world_markup = (
            f'<canvas class="scene3d scene3d--world" data-scene="world" data-variant="{three_variant}"{scene_attr} aria-hidden="true"></canvas>\n'
            '<div class="scene-fallback scene-fallback--world" aria-hidden="true"></div>\n'
            '<button class="motion-toggle" type="button" data-motion-toggle aria-pressed="false" '
            'aria-label="3D va fon harakatini to\'xtatish yoki davom ettirish">Pauza</button>\n'
        )
        body_class = f' class="has-3d-world" data-hero="{variant}"'
        hero_modifier = variant_class + " hero--immersive"
        extra_scripts = three_tags + motion_tags + '<script src="assets/scene3d.js" defer></script>\n'
        veil = _hex_to_rgba(colors["bg"], 0.82)
    else:
        scene_markup = ""
        world_markup = ""
        body_class = f' data-hero="{variant}"'
        hero_modifier = variant_class
        extra_scripts = motion_tags
        veil = "transparent"

    hero_uses_art = variant != "center"
    work_photos = list(photos.get("works") or [])
    hero_photo = photos.get("hero") or photos.get("cta") or ""
    if not hero_photo and hero_uses_art and work_photos:
        # CTA fotosi topilmadi, lekin ish fotosi bor: hero SVG'ga qaytmaydi,
        # birinchi ish fotosini oladi va takroriy src uchun showcase'dan oladi.
        hero_photo = work_photos[0]
        work_photos = work_photos[1:]
    # Blok variantlari: foydalanuvchi bergan design_spec > deterministik standart.
    # `validate_spec` keyin ushbu variantlarni noto'g'ri qiymatlarga to'g'irlaydi.
    _block_variant_source = brief.get("design_spec") or site_spec.default_spec(brief)
    block_variants = (_block_variant_source or {}).get("block_variants") or {}
    features_variant = block_variants.get("features", "split")
    showcase_variant = block_variants.get("showcase", "split")
    pricing_variant = block_variants.get("pricing", "cards")
    shared = {
        "scene": scene_markup,
        "hero_modifier": hero_modifier,
        "hero_art": hero_photo or "assets/art/hero.svg",
        "label": html.escape(brief["label"]),
        "brand": html.escape(brief["brand"]),
        "headline": brief["headline"],
        "subhead": html.escape(brief["subhead"]),
        "primary": html.escape(brief["primary"]),
        "secondary": html.escape(brief["secondary"]),
        "arrow": _icon("arrow", 18),
        "stat0_value": stats[0][0], "stat0_label": stats[0][1],
        "stat3_value": stats[3][0], "stat3_label": stats[3][1],
        "icon_star": _icon("star", 16),
        "stats": _build_stats(brief),
        "hero_badge": _copy("hero_badge"),
        "features_title": _copy("features_title"),
        "features_lede": _copy("features_lede"),
        "feature_class": FEATURE_CLASSES.get(features_variant, "cards"),
        "feature_cards": _build_features(brief, features_variant),
        "quote_text": html.escape(brief["quote"][0]),
        "quote_author": html.escape(brief["quote"][1]),
        "quote_role": html.escape(brief["quote"][2]),
        "cta_title": _copy("cta_title"),
        "cta_text": _copy("cta_text"),
        "contact_href": html.escape(contact_href),
        "contact_label": html.escape(contact_label),
        "contact_rows": _build_contact_rows(brief),
        "note": _copy("note"),
    }

    art = site_art.build_art_files(brief)
    showcase_art = (
        [f"assets/art/work-{i}.svg" for i in range(1, len(brief["showcase"]) + 1)]
        if brief["sections"]["showcase"]
        else []
    )
    showcase_photos = work_photos
    # Real fotolar bor saytda CTA hech qachon SVG'ni "foto" sifatida ko'rsatmaydi:
    # foto bo'lmasa gradient qoladi; SVG backdrop faqat oflayn rejimda.
    cta_src = ""
    cta_alt = ""
    if photos:
        cta_photo = photos.get("cta") or ""
        # Hero real foto olganda CTA foni o'sha faylni takrorlamaydi.
        if cta_photo and not (hero_uses_art and cta_photo == shared["hero_art"] and not photos.get("hero")):
            cta_src = cta_photo
            cta_alt = "Mavzuga oid foto"
    else:
        cta_src = "assets/art/backdrop.svg"
    credits = photos.get("credits") or []
    if credits:
        try:
            import site_images

            shared["credits"] = site_images.credits_html(credits)
        except ImportError:  # pragma: no cover
            shared["credits"] = ""

    parts = {
        "hero": HERO_TEMPLATES.get(variant, HERO_SECTION).safe_substitute(shared),
        "stats": STATS_SECTION.safe_substitute(shared),
        "features": FEATURES_SECTION.safe_substitute(shared),
        "showcase": _build_showcase(
            brief, showcase_art, showcase_photos, showcase_variant,
            strict_real=bool(photos.get("strict_real")),
        ),
        "pricing": _build_pricing(brief, pricing_variant),
        "quote": QUOTE_SECTION.safe_substitute(shared),
        "faq": _build_faq(brief),
        "cta": CTA_SECTION.safe_substitute({
            **shared,
            "cta_art_src": cta_src,
            "cta_art_alt": cta_alt,
            "cta_art_img": (
                f'<img class="cta-art" src="{html.escape(cta_src)}" alt="{html.escape(cta_alt)}" '
                'aria-hidden="true" loading="lazy" decoding="async">'
                if cta_src else ""
            ),
        }),
    }

    # 69-bo'lim: bo'limlar tartibi endi qattiq LAYOUTS emas — brif uchun
    # yozilgan `design-spec.json` (yoki deterministik standart) bo'yicha.
    spec = brief.get("design_spec") or site_spec.default_spec(brief)
    chosen = site_spec.validate_spec(spec, brief)
    if not chosen:
        print("[site] Design spec tuzilma noto'g'ri: standart blok tartibi qaytariladi")
        chosen = site_spec.default_spec(brief)
    brief["design_spec"] = chosen
    # validate_spec noto'g'ri variant qiymatini default'ga o'tkazishi mumkin —
    # resmgi variantlar chosen'dan olinadi.
    _chosen_variants = (chosen or {}).get("block_variants") or {}
    features_variant = _chosen_variants.get("features", features_variant)
    showcase_variant = _chosen_variants.get("showcase", showcase_variant)
    pricing_variant = _chosen_variants.get("pricing", pricing_variant)
    section_order = [name for name in chosen["blocks"] if name in parts]
    parts_html: List[str] = []
    band_index = 0
    alternate = str(brief.get("band_rhythm") or "alternate") == "alternate"
    for name in section_order:
        chunk = parts[name]
        # Flagship v2: muqobil yorug'↔to'q band ritmi (hero'dan keyin).
        # `band_rhythm: "single"` bo'lsa barcha bo'limlar bir xil fonlarga ega.
        if alternate and band_index % 2 == 1 and "<section" in chunk:
            chunk = re.sub(r'<section\s+class="', '<section class="band-alt ', chunk, count=1)
        parts_html.append(chunk)
        band_index += 1
    sections_html = "\n".join(parts_html)

    # Flagship v2: interaktiv modullar registri (site_modules.py).
    modules = site_modules.render_modules(brief)
    if modules.get("html"):
        sections_html = sections_html + "\n" + modules["html"]
    brief["_module_names"] = list(modules.get("names") or [])

    # 75-bo'lim: ko'p sahifali sayt - kamida "Biz haqimizda" va "Aloqa" sahifalari.
    brief.setdefault("pages", ["about", "contact"])
    # 92.5: aloqa ma'lumoti berilmagan bo'lsa, header'dagi "Bog'lanish"
    # tugmasi aloqa sahifasiga olib boradi — nav'da #aloqa va sahifa
    # havolasi takrorlanmaydi.
    if contact_href == "#aloqa" and "contact" in brief["pages"]:
        contact_href = "contact.html"
    page_links = ""
    if "about" in brief["pages"]:
        page_links += '<a href="about.html">Biz haqimizda</a>'
    if "contact" in brief["pages"]:
        # 92.5: nav'da "Aloqa" (#aloqa) va "Aloqa sahifasi" (contact.html)
        # takrorlanmasin — bitta havola, aloqa sahifasiga.
        nav_links = "".join(
            f'<a href="{href}">{label}</a>'
            for href, label in _nav_items(brief)
            if href != "#aloqa"
        )
        page_links += '<a href="contact.html">Aloqa</a>'
    nav_links = nav_links + page_links

    base_params = dict(
        title=html.escape(title),
        description=html.escape(description),
        bg=colors["bg"],
        body_class=body_class,
        world=world_markup,
        brand=html.escape(brief["brand"]),
        initial=(
        f'<img src="{html.escape(brief["logo"])}" alt="{html.escape(brief["brand"])}" style="height:24px;width:auto;display:block" />'
        if brief.get("logo")
        else html.escape(brief["initial"])
    ),
        nav_links=nav_links,
        footer_links=footer_links,
        contact_href=html.escape(contact_href),
        contact_label=html.escape(contact_label),
        primary=html.escape(brief["primary"]),
        sections=sections_html,
        footer_note=f'{brief["label"]} - sifat va aniqlik ustuvor.',
        credits=html.escape(shared.get("credits", "")),
        extra_scripts=extra_scripts,
        display_font=display_font,
        body_font=body_font,
        font_preloads=font_preloads_html(display_font, body_font),
    )
    html_out = HTML_TEMPLATE.safe_substitute(**base_params)

    # Ichki sahifalar: bir xil header/footer/CSS, faqat bo'limlar va sarlavha farq.
    page_files: Dict[str, str] = {}
    def _page_intro(title: str, lede: str) -> str:
        # 76-bo'lim: ichki sahifalar uy bloklarini takrorlamasin — o'z h1 va izohi.
        return (
            '  <section class="section">\n'
            '    <div class="container">\n'
            f'      <p class="eyebrow">{html.escape(str(brief["label"]))} · {html.escape(str(brief["brand"]))}</p>\n'
            f'      <h1>{html.escape(title)}</h1>\n'
            f'      <p class="lede">{html.escape(lede)}</p>\n'
            '    </div>\n'
            '  </section>\n'
        )

    about_lede = f"{brief['brand']} — {brief['subhead']}"
    contact_lede = f"Savol yoki buyurtma bo'lsa, {_contact_label(brief)} orqali bog'laning."
    page_sections = {
        "about": _page_intro("Biz haqimizda", about_lede) + parts["stats"] + parts["features"] + parts["quote"],
        "contact": _page_intro("Aloqa", contact_lede) + parts["cta"] + parts["faq"],
    }
    page_titles = {
        "about": f"Biz haqimizda - {brief['brand']}",
        "contact": f"Aloqa - {brief['brand']}",
    }
    for page in brief["pages"]:
        if page not in page_sections:
            continue
        nav_active = nav_links.replace(
            f'href="{page}.html"', f'href="{page}.html" aria-current="page"'
        )
        page_files[f"{page}.html"] = HTML_TEMPLATE.safe_substitute(
            **{**base_params, "title": html.escape(page_titles[page]),
               "sections": page_sections[page], "nav_links": nav_active}
        )

    bands = brief.get("band_tokens") or _band_tokens(theme)
    css_out = CSS_TEMPLATE.safe_substitute(
        brand=brief["brand"],
        created_at=brief["created_at"],
        bg=colors["bg"], surface=colors["surface"], ink=colors["ink"], muted=colors["muted"],
        line=colors["line"], accent=colors["accent"], accent_ink=colors["accent_ink"],
        accent2=colors["accent2"],
        glow1=colors["glow1"], glow2=colors["glow2"], radius=theme["radius"],
        veil=veil,
        band_bg=bands["bg"], band_surface=bands["surface"], band_ink=bands["ink"],
        band_muted=bands["muted"], band_line=bands["line"],
        display_font=display_font, body_font=body_font,
        font_faces=font_face_css(display_font, body_font),
    )
    css_out = css_out + "\n" + FLAGSHIP_CSS + "\n" + str(modules.get("css") or "")

    js_out = JS_TEMPLATE.safe_substitute(brand=brief["brand"]) + "\n" + str(modules.get("js") or "")

    spec = _design_spec(brief)
    meta = {k: v for k, v in brief.items() if k != "theme"}
    meta.update({
        "tokens": colors, "fonts": theme["fonts"], "radius": theme["radius"], "editable": True,
        "archetype": brief.get("archetype", ""),
        "palette_mood": brief.get("palette_mood", ""),
        "band_rhythm": brief.get("band_rhythm", "single"),
        "band_tokens": bands,
        "scene3d": brief.get("scene3d", ""),
        "interactive_modules": list(brief.get("_module_names") or []),
        "fallback_art": "assets/photos/" not in html_out,
    })
    files = {
        "index.html": html_out,
        **page_files,
        "assets/styles.css": css_out,
        "assets/app.js": js_out,
        "assets/editor.js": EDITOR_JS,
        "design-spec.md": spec,
        # 69-bo'lim: mashinada o'qiladigan kompozitsiya spetsifikatsiyasi.
        "assets/design-spec.json": json.dumps(brief["design_spec"], ensure_ascii=False, indent=2),
        "site.json": json.dumps(meta, ensure_ascii=False, indent=2),
    }
    if three_d:
        files["assets/scene3d.js"] = SCENE3D_JS
        # 77-bo'lim: three.js (repo ichida, CDN'siz) + uning sahna skripti.
        if three_js:
            files["assets/vendor/three.min.js"] = three_js
        if three_scene:
            files["assets/scene3d_three.js"] = three_scene
    # 68-bo'lim: anime.js savdolangan holda (CDN'siz) va motion qatlami.
    if anime_js:
        files["assets/vendor/anime.min.js"] = anime_js
    if motion_js:
        files["assets/motion.js"] = motion_js

    # 62-bo'lim: kod bilan generatsiya qilingan rasm qatlami (vektor SVG).
    files.update(art)
    return files


def _design_spec(brief: Dict[str, Any]) -> str:
    """Dizayn tizimi hujjati — designer/figma bo'lmaganda haqiqiy artefakt."""
    colors = brief["theme"]["colors"]
    display_font, body_font = brief["theme"]["fonts"]
    rows = "\n".join(f"| `{name}` | `{value}` | `var(--{name})` |" for name, value in colors.items())
    features = "\n".join(f"- **{title}** — {text}" for _icon_name, title, text in brief["features"])
    three_block = ""
    if brief.get("three_d"):
        three_block = """
## 8. 3D qatlam (super sayt)
- Hero: `<canvas class="scene3d">` — raw WebGL (tashqi kutubxona yo'q), `assets/scene3d.js`
- Qatlamlar: ikosaedr (20 uchburchak), orbital halqa (`LINE_LOOP`), yulduz maydoni (`gl.POINTS`)
- Yorug'lik: `--accent` va `--accent-2` aralashmasi + rim yorug'lik
- Xatti-harakat: sekin aylanish, sichqoncha parallaksi, scroll'da kamera yaqinlashuvi (dolly)
- Scroll-reveal: bo'limlar `.reveal` bilan yumshoq paydo bo'ladi (`IntersectionObserver`)
- To'xtatish: `IntersectionObserver` (ko'rinmasa pauza) + `visibilitychange`
- Fallback: WebGL yo'q bo'lsa CSS gradient (`.scene-fallback`); `prefers-reduced-motion` da bitta statik kadr
- Kartalar: `--tilt-x/--tilt-y` bilan yengil 3D burilish (faqat `hover: hover`)
"""
    return f"""# Dizayn spec — {brief['brand']}

> Conduit sayt generatori yaratdi. Manba: `{brief['goal'][:160]}`

## 1. Yo'nalish
- Soha: **{brief['label']}** (`{brief['niche']}`)
- Tuzilma varianti: **{brief.get('layout', 'classic')}** (bo'limlar tartibi)
- Aniq taklif (talabdan): **{brief.get('offer') or '—'}**
- Uslub: zamonaviy, minimal, katta tipografiya, yumshoq soyalar
- Tarmoq: bitta sahifa (`index.html`), tashqi JS kutubxonasi yo'q

## 2. Rang tokenlari
| Token | Qiymat | CSS |
| --- | --- | --- |
{rows}

## 3. Tipografiya
- Sarlavha: **{display_font}**, `clamp(2.6rem, 6vw, 4.4rem)`, `letter-spacing: -0.025em`
- Matn: **{body_font}**, `16px / 1.65`, rang `--muted`
- Shkala: 1.25 nisbat (h3 → h2 → h1)

## 4. Shakl va masofa
- Radius: `{brief['theme']['radius']}` (karta), `999px` (tugma)
- Bo'lim orasi: `clamp(64px, 9vw, 112px)`
- Konteyner: `min(1160px, 100% - 40px)`
- Grid: 3 ustun → 980px da 2 → 720px da 1

## 5. Komponentlar
- `btn` / `btn-primary` / `btn-ghost` (hover: -2px ko'tarilish)
- `card` (ikonka + sarlavha + matn), `work` (16:10 nisbatli muqova)
- `plan` (narx kartasi, `featured` varianti), `faq` (`details`), `quote`

## 6. Kontent tuzilishi
{features}

## 7. Kirish imkoniyati
- Semantik teglar, `aria-label`, `:focus-visible` konturi
- `prefers-reduced-motion` qo'llab-quvvatlanadi
- Kontrast: matn `--muted` fonda 4.5:1 dan yuqori
{three_block}"""


def _contrast_ratio(first: str, second: str) -> float:
    """Ikki rang orasidagi WCAG kontrast nisbati (1..21)."""
    lum_a, lum_b = _luminance(first), _luminance(second)
    lighter, darker = max(lum_a, lum_b), min(lum_a, lum_b)
    return round((lighter + 0.05) / (darker + 0.05), 2)


_BLOCK_SIGNATURES: Dict[str, tuple] = {
    # blok: (kerakli CSS klasslar, kerakli id yoki None)
    "hero": ({"hero"}, None),
    "stats": ({"stats-band"}, None),
    "features": ({"section"}, "imkoniyatlar"),
    "showcase": ({"section"}, "ishlar"),
    "pricing": ({"section"}, "narxlar"),
    "quote": ({"section", "quote-section"}, None),
    "faq": ({"section"}, "savollar"),
    "cta": ({"section", "cta-section"}, "aloqa"),
}


def _section_tags(html_text: str) -> List[Dict[str, Any]]:
    """Har `<section>` tegi uchun klasslar va id ni ajratib oladi."""
    tags: List[Dict[str, Any]] = []
    for match in re.finditer(r"<section\b[^>]*>", html_text):
        tag = match.group(0)
        class_match = re.search(r'class="([^"]*)"', tag)
        classes = set(class_match.group(1).split()) if class_match else set()
        id_match = re.search(r'id="([^"]*)"', tag)
        tags.append({"classes": classes, "id": id_match.group(1) if id_match else None})
    return tags


def site_block_qa(brief: Dict[str, Any], files: Dict[str, str]) -> Dict[str, Any]:
    """Bloklarga bo'lib yig'ilgan sahifa tuzilmasini tekshiradi.

    Har spec bo'limi render qilingan bo'lishi, birinchi bo'lim `hero`,
    `cta` bo'limining borligi va `band_rhythm: "single"` uchun
    `band-alt` qatlami yo'qligi tekshiriladi.
    """
    html_text = files.get("index.html", "")
    spec = brief.get("design_spec") or {}
    blocks = [str(b).strip().lower() for b in (spec.get("blocks") or [])]
    rhythm = str(spec.get("band_rhythm") or brief.get("band_rhythm") or "alternate")
    sections = _section_tags(html_text)
    issues: List[str] = []

    if not blocks:
        issues.append("Specda bloklar ro'yxati yo'q")
    else:
        for name in blocks:
            signature = _BLOCK_SIGNATURES.get(name)
            if signature is None:
                issues.append(f"Bo'lim render qilinmadi: {name}")
                continue
            need_classes, need_id = signature
            matched = any(
                need_classes <= tag["classes"]
                and (need_id is None or tag["id"] == need_id)
                for tag in sections
            )
            if not matched:
                issues.append(f"Bo'lim render qilinmadi: {name}")

    if sections:
        if "hero" not in sections[0]["classes"]:
            issues.append("Birinchi bo'lim hero emas")
    elif blocks:
        issues.append("HTML'da <section> bo'limlari yo'q")

    if blocks and "cta" not in blocks:
        issues.append("CTA bo'limi specda yo'q")

    if rhythm == "single" and "band-alt" in html_text:
        issues.append("Single ritmda band-alt qatlami bo'lmasligi kerak")
    if rhythm == "alternate" and len(blocks) > 2 and "band-alt" not in html_text:
        issues.append("Alternate ritmda band-alt qatlami yo'q")

    # Har bo'limda kamida bitta sarlavha (h1-h3) borligini tekshiradi.
    heading_count = len(re.findall(r"<h[1-3]\b", html_text))
    if sections and heading_count < len(sections):
        issues.append(f"Sarlavha kam: bo'limlar {len(sections)}, sarlavhalar {heading_count}")
    # CTA bo'limida boshqaruvchi tugma (btn) borligini tekshiradi.
    if "cta" in blocks and 'class="btn' not in html_text:
        issues.append("CTA bo'limida boshqaruvchi tugma (btn) yo'q")

    # ---------- Har blok uchun alohida QA ----------
    per_block: List[Dict[str, Any]] = []
    for name in blocks:
        signature = _BLOCK_SIGNATURES.get(name)
        rendered = bool(signature) and any(
            need_classes <= tag["classes"]
            and (need_id is None or tag["id"] == need_id)
            for tag in sections
        )
        b_issues: List[str] = []
        if not rendered:
            b_issues.append("render qilinmadi")
        else:
            if name == "features" and not re.search(
                r"<article[^>]*class=\"[^\"]*card[^\"]*\"", html_text
            ):
                b_issues.append("feature karta topilmadi")
            if name == "showcase" and not re.search(r"<img[^>]+\salt=", html_text):
                b_issues.append("ish rasmida `alt` matni yo'q")
            if name == "pricing" and not re.search(r'class="btn[^"]*"', html_text):
                b_issues.append("tarifda boshqaruvchi tugma (btn) yo'q")
            if name == "cta" and 'class="btn' not in html_text:
                b_issues.append("CTA da boshqaruvchi tugma (btn) yo'q")
            if name == "faq" and "<details" not in html_text:
                b_issues.append("faq `details` elementi yo'q")
            if name == "quote" and "<blockquote" not in html_text:
                b_issues.append("`blockquote` topilmadi")
        per_block.append(
            {"name": name, "rendered": rendered, "passed": not b_issues, "issues": b_issues}
        )

    # Interaktiv modul statik blok bilan bir xil ma'lumotni takrorlamasligi kerak.
    module_names = set(brief.get("_module_names") or [])
    if "faq" in blocks and "faq_accordion" in module_names:
        issues.append("faq bo'limi va faq_accordion moduli bir xil sahifada (takror kontent)")

    return {
        "passed": not issues and all(b["passed"] for b in per_block),
        "issues": issues,
        "blocks": len(blocks),
        "rhythm": rhythm,
        "hero_first": bool(sections and "hero" in sections[0]["classes"]),
        "per_block": per_block,
    }


def site_quality(
    brief: Dict[str, Any],
    files: Dict[str, str],
    extra_files: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Yaratilgan saytning o'lchanadigan sifati (deterministik, brauzersiz).

    Tekshiriladi: matn kontrasti (WCAG AA 4.5:1), barcha ichki fayllar
    mavjudligi, sarlavha/meta/lang, va ogohlantirishlar ro'yxati. Brauzer
    o'lchovi (`overflow`) `tools.tool_build_site` da Playwright orqali
    qo'shiladi — bu funksiya faqat fayl tarkibini biladi.
    """
    colors = brief["theme"]["colors"]
    html_text = files.get("index.html", "")
    css_text = files.get("assets/styles.css", "")
    warnings: List[str] = []

    ink_ratio = _contrast_ratio(colors["ink"], colors["bg"])
    muted_ratio = _contrast_ratio(colors["muted"], colors["bg"])
    if ink_ratio < 4.5:
        warnings.append(f"Asosiy matn kontrasti past: {ink_ratio}:1")
    # 92.7: `--muted` ham WCAG AA (4.5:1) dan past bo'lmasin.
    if muted_ratio < 4.5:
        warnings.append(f"Ikkinchi matn kontrasti past: {muted_ratio}:1")

    font_paths = font_asset_paths(brief)
    known_files = set(files) | set(extra_files or []) | {"assets/brand/logo.png"} | set(font_paths)
    missing = [
        ref for ref in re.findall(r'(?:href|src)="(assets/[^"]+)"', html_text)
        if ref not in known_files and not ref.startswith("assets/brand/")
    ]
    if missing:
        warnings.append("Yetishmayotgan fayl: " + ", ".join(sorted(set(missing))))

    tokens = ("--bg", "--ink", "--muted", "--accent", "--radius")
    absent_tokens = [token for token in tokens if f"{token}:" not in css_text]
    if absent_tokens:
        warnings.append("CSS tokenlari yo'q: " + ", ".join(absent_tokens))

    structure = {
        "title": "<title>" in html_text,
        "description": 'name="description"' in html_text,
        "lang": 'lang="uz"' in html_text,
        "h1": "<h1>" in html_text,
        "sections": html_text.count("<section") >= 4,
    }
    if not all(structure.values()):
        warnings.append("Tuzilma to'liq emas: " + ", ".join(k for k, ok in structure.items() if not ok))

    requested_3d = bool(brief.get("three_d"))
    canvas_present = 'class="scene3d' in html_text
    scene_script = "assets/scene3d.js" in files
    scene_linked = 'assets/scene3d.js' in html_text
    scene_js = files.get("assets/scene3d.js", "")
    premium = bool(brief.get("premium", requested_3d))
    # 61-bo'lim: dunyo rejimi — canvas butun viewportni qoplaydi, kontent ustida.
    world_mode = 'data-scene="world"' in html_text
    world_block = ""
    if ".scene3d--world" in css_text:
        world_block = css_text.split(".scene3d--world", 1)[1].split("}", 1)[0]
    # `inset: 0` (skrollbarsiz viewport) yoki `100vw` — ikkisi ham to'liq qoplama.
    viewport_cover = (
        world_mode
        and "position: fixed" in world_block
        and ("inset: 0" in world_block or "100vw" in world_block)
    )
    camera_journey = "worldProgress" in scene_js and "scrollProgress" in scene_js
    if requested_3d:
        if not canvas_present:
            warnings.append("3D rejim so'ralgan, lekin canvas yo'q")
        if not scene_script or not scene_linked:
            warnings.append("3D skript (assets/scene3d.js) ulanmagan")
        if world_mode and not viewport_cover:
            warnings.append("3D dunyo viewportni qoplamaydi (fixed/100vw yo'q)")
        if world_mode and not camera_journey:
            warnings.append("Scroll-kamera yo'li ulanmagan (worldProgress yo'q)")
    elif premium:
        warnings.append("Super sayt (premium) kutilgan, lekin 3D sahna o'chirilgan")
    elif canvas_present:
        warnings.append("3D so'ralmagan, lekin canvas qoldirilgan")
    reveal_ok = ".reveal {" in css_text and "initReveal" in scene_js
    # 62-bo'lim: rasm qatlami — kod bilan generatsiya qilingan SVG art.
    image_tags = html_text.count("<img")
    art_files = sorted(name for name in files if name.startswith("assets/art/"))
    photo_files = sorted(
        set([name for name in files if name.startswith("assets/photos/")])
        | set(re.findall(r'src="(assets/photos/[^"]+\.jpg)"', html_text))
    )
    if image_tags < 3:
        warnings.append(f"Rasm qatlami kam: {image_tags} ta <img> (kamida 3 kutilgan)")
    if not art_files and not photo_files:
        warnings.append("Rasm fayllari yo'q (assets/art yoki assets/photos)")
    # 92.6: bitta rasm fayli ikki kontent kartasida takrorlanmasin. Brend
    # logotipi hisobga olinmaydi — u header va footerda qonuniy turadi.
    img_srcs = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', html_text)
    content_srcs = [src for src in img_srcs if not src.startswith("assets/brand/")]
    duplicate_srcs = sorted({src for src in content_srcs if content_srcs.count(src) > 1})
    if duplicate_srcs:
        warnings.append("Takroriy rasm: " + ", ".join(duplicate_srcs))
    images = {
        "count": image_tags,
        "duplicates": duplicate_srcs,
        "unique": not duplicate_srcs,
        "files": art_files + photo_files,
        # 64-bo'lim: internetdan olingan haqiqiy foto bo'lsa "web", aks holda "code".
        "provider": "web" if photo_files else "code",
        "photos": len([name for name in photo_files if name.endswith(".jpg")]),
        "credits": bool("photo-credits" in html_text and "Rasmlar:" in html_text),
        "generated_by": "code",
        "lazy": 'loading="lazy"' in html_text,
        "alt": f'<img class="work-img"' in html_text and "alt=" in html_text,
    }
    layers = ["icosahedron", "orbit_ring", "starfield", "tilt", "scroll_dolly"]
    if "buildRing" not in scene_js or "gl.LINE_LOOP" not in scene_js:
        layers = ["icosahedron"]
    elif world_mode and "satellites" in scene_js and "shards" in scene_js:
        layers = ["world", "satellites", "shards", "orbit_ring", "starfield", "tilt", "scroll_journey"]
    three_d = {
        "requested": requested_3d,
        "canvas": canvas_present,
        "script": scene_script and scene_linked,
        "premium": premium,
        "source": brief.get("three_d_source", "requested" if requested_3d else "plain"),
        "mode": "world" if world_mode else ("hero" if canvas_present else "none"),
        "viewport_cover": viewport_cover,
        "camera_journey": camera_journey,
        "layers": layers,
        "reveal": reveal_ok,
    }

    hero_variant = brief.get("hero_variant", "split")
    spec_info = brief.get("design_spec") if isinstance(brief.get("design_spec"), dict) else {}
    spec_blocks = [str(name) for name in (spec_info.get("blocks") or [])]
    if spec_blocks and len(spec_blocks) < 5:
        warnings.append(f"Kompozitsiya juda qisqa: {len(spec_blocks)} blok (kamida 5 kutilgan)")
    if spec_blocks and spec_blocks[0] != "hero":
        warnings.append("Kompozitsiya hero bilan boshlanmaydi")
    if hero_variant not in HERO_TEMPLATES:
        warnings.append(f"Noma'lum hero varianti: {hero_variant}")

    # 68-bo'lim: animatsiya qatlami (anime.js savdolangan + motion.js).
    motion_js = files.get("assets/motion.js", "")
    motion = {
        "vendor": "assets/vendor/anime.min.js" in files,
        "script": "assets/motion.js" in files,
        "linked": "assets/motion.js" in html_text,
        "guarded": "window.anime" in motion_js,
        "reduced_motion": "prefers-reduced-motion" in motion_js,
    }
    if premium and not (motion["vendor"] and motion["linked"]):
        warnings.append("Animatsiya qatlami ulanmagan (anime.js + motion.js)")

    # 92.7: mahalliy tipografiya — Google Fonts havolasi yo'q, @font-face bor.
    fonts = {
        "files": font_paths,
        "faces": bool(font_paths) and all(
            f"fonts/{os.path.basename(path)}" in css_text for path in font_paths
        ),
        "preload": bool(font_paths) and all(
            f"assets/fonts/{os.path.basename(path)}" in html_text for path in font_paths
        ),
        "external": "fonts.googleapis.com" in html_text or "fonts.gstatic.com" in html_text,
    }
    if fonts["external"]:
        warnings.append("Tashqi shrift havolasi (Google Fonts) qoldi")
    if not fonts["faces"]:
        warnings.append("Mahalliy @font-face topilmadi")
    if font_paths and not fonts["preload"]:
        warnings.append("Shrift preload havolasi yo'q")

    # 92.5: shablon (generic) iboralar — nishaga aloqasi yo'q SaaS matni.
    lowered_html = html_text.lower()
    generic_hits = [phrase for phrase in GENERIC_COPY if phrase.lower() in lowered_html]
    if generic_hits:
        warnings.append("Shablon matni qoldi: " + ", ".join(generic_hits))

    # Flagship v2: statik xavfsizlik auditi (eval, innerHTML, hotlink, rel).
    try:
        import security_guard  # noqa: PLC0415

        security = security_guard.audit_web_files(files)
    except Exception as exc:  # noqa: BLE001 - audit yiqilsa sayt yashirinmaydi
        security = {"ok": False, "issues": [{"rule": "audit_xato", "detail": str(exc)}], "files": 0}
    if not security.get("ok"):
        rules = sorted({str(item.get("rule")) for item in security.get("issues", [])})
        warnings.append("Xavfsizlik auditi: " + ", ".join(rules[:6]))
    if "assets/photos/" not in html_text:
        # Bu xato emas: oflayn rejimda SVG art ishlatiladi, lekin holat ochiq
        # qayd etiladi (fallback_art), yashirin PASS yo'q.
        pass

    return {
        "contrast_ok": ink_ratio >= 4.5 and muted_ratio >= 4.5,
        "ink_ratio": ink_ratio,
        "muted_ratio": muted_ratio,
        "assets_ok": not missing,
        "tokens_ok": not absent_tokens,
        "structure": structure,
        "layout": brief.get("layout", "classic"),
        "premium": premium,
        "images": images,
        "fonts": fonts,
        "three_d": three_d,
        "hero": {"variant": hero_variant},
        "spec": {
            "blocks": spec_blocks,
            "density": (spec_info.get("theme") or {}).get("density", "regular"),
            "rhythm": spec_info.get("rhythm", 0),
        },
        "motion": motion,
        # 77-bo'lim: three.js sahna (vendor + skript + variant).
        "three": {
            "vendor": "assets/vendor/three.min.js" in files,
            "scene": "assets/scene3d_three.js" in files,
            "variant": brief.get("three_variant", ""),
            "linked": "assets/scene3d_three.js" in html_text,
        },
        # 75-bo'lim: ko'p sahifali sayt.
        "copy": {
            "source": brief.get("copy_source", "template"),
            "generic": generic_hits,
        },
        "pages": {
            "count": len([name for name in files if name.endswith(".html")]),
            "linked": "about.html" in html_text and "contact.html" in html_text,
        },
        "archetype": {
            "name": brief.get("archetype", ""),
            "mood": brief.get("palette_mood", ""),
            "band_rhythm": brief.get("band_rhythm", "single"),
            "scene3d": brief.get("scene3d", ""),
            "modules": list(brief.get("_module_names") or brief.get("interactive_modules") or []),
        },
        "fallback_art": "assets/photos/" not in html_text,
        "security": security,
        "warnings": warnings,
    }


def _site_model_source(model_path: Optional[str] = None) -> Optional[str]:
    """Saytga qo'yiladigan GLB manbasi: aniq yo'l yoki kutubxonadagi eng yangisi."""
    if model_path and os.path.isfile(model_path) and model_path.lower().endswith(".glb"):
        return model_path
    try:
        import models_store  # noqa: PLC0415 - ixtiyoriy

        items = models_store.list_models(None, 1)
    except Exception as exc:  # noqa: BLE001 - kutubxona yo'q bo'lsa sayt baribir yasaladi
        LOGGER.debug("Model kutubxonasi o'qilmadi: %s", exc)
        return None
    if not items:
        return None
    candidate = (items[0] or {}).get("path") or ""
    return candidate if candidate and os.path.isfile(candidate) else None


def _embed_site_model(out_dir: str, brief: Dict[str, Any], model_path: Optional[str]) -> Optional[Dict[str, Any]]:
    """58.7: GLB ni sayt ichiga nusxalaydi — statik sayt `/api/models` 401 ni chetlab o'tadi.

    Nusxa `assets/models/<nom>.glb` ga tushadi, `index.html` dagi canvas
    `data-model` atributini oladi, `site.json` ga `model` yoziladi. Egasi shu
    funksiya: har chaqiruvda bitta nusxa (takror yozilmaydi).
    """
    if brief.get("three_variant") != "model" and not brief.get("scene3d"):
        return None
    source = _site_model_source(model_path)
    if not source:
        return None
    try:
        size = os.path.getsize(source)
    except OSError as exc:
        LOGGER.warning("Model hajmi o'qilmadi (%s): %s", source, exc)
        return None
    if size > MAX_SITE_MODEL_BYTES:
        LOGGER.warning("Model juda katta (%s B > %s B): %s", size, MAX_SITE_MODEL_BYTES, source)
        return None
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.basename(source)).lstrip("._") or "model.glb"
    if not name.lower().endswith(".glb"):
        name += ".glb"
    models_dir = os.path.join(out_dir, "assets", "models")
    os.makedirs(models_dir, exist_ok=True)
    target = os.path.join(models_dir, name)
    try:
        shutil.copyfile(source, target)
    except OSError as exc:
        LOGGER.warning("Model nusxalanmadi: %s", exc)
        return None
    rel = f"assets/models/{name}"
    index_path = os.path.join(out_dir, "index.html")
    try:
        with open(index_path, encoding="utf-8") as handle:
            html = handle.read()
        if 'data-variant="model"' in html and "data-model=" not in html:
            html = html.replace(
                'data-variant="model"', f'data-variant="model" data-model="{rel}"', 1
            )
            with open(index_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(html)
        elif 'data-scene3d="' in html and "data-model=" not in html:
            # Flagship v2: arxetip sahnasi (turntable_studio va h.k.) ham
            # Conduit tomonidan yasalgan GLB ni yuklashi mumkin.
            html = re.sub(
                r'(<canvas\b[^>]*\bdata-scene3d="[^"\n]*"[^>]*?)(>)',
                r'\1 data-model="' + rel + r'"\2',
                html,
                count=1,
            )
            with open(index_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(html)
    except OSError as exc:
        LOGGER.warning("index.html ga model atributi yozilmadi: %s", exc)
    meta_path = os.path.join(out_dir, "site.json")
    try:
        if os.path.isfile(meta_path):
            with open(meta_path, encoding="utf-8") as handle:
                meta = json.load(handle)
            meta["model"] = rel
            with open(meta_path, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(meta, handle, ensure_ascii=False, indent=2)
    except (OSError, ValueError) as exc:
        LOGGER.warning("site.json ga model yozilmadi: %s", exc)
    return {"path": rel, "bytes": size, "source": os.path.basename(source)}


def write_site(
    goal: str,
    out_dir: str,
    agent_id: str = "designer",
    llm_copy: bool = False,
    fetch_images: bool = True,
    llm_spec: bool = False,
    design_spec: Optional[Dict[str, Any]] = None,
    copy_overrides: Optional[Dict[str, str]] = None,
    prebuilt_photos: Optional[Dict[str, Any]] = None,
    logo_path: Optional[str] = None,
    model_path: Optional[str] = None,
    bespoke: bool = False,
) -> Dict[str, Any]:
    """Saytni `out_dir` ga yozadi va natija haqida hisobot qaytaradi.

    `llm_copy=True` bo'lsa matn faol CLI engine orqali yoziladi (site_copy);
    engine ishlamasa xatosiz shablon matniga qaytadi — sayt baribir yaratiladi.
    `fetch_images=True` bo'lsa internetdan (Openverse) haqiqiy fotolar olinadi
    (site_images); topilmasa mavjud kod SVG rasmlari qoladi.
    `llm_spec=True` bo'lsa sahifa TUZILISHI (bloklar tartibi) ham engine'dan
    olinadi (site_spec, 69-bo'lim); ishlamasa deterministik standart qoladi.

    B2 (studio editor): `design_spec` berilsa u tekshirilib qo'llanadi
    (foydalanuvchi tahriri engine'dan ustun), `copy_overrides` esa
    headline/subhead/brand kabi matnlarni almashtiradi.
    """
    # Flagship v2: opt-in bespoke rejim — mavjud CLI LLM engine orqali
    # maxsus HTML/CSS/JS yoziladi, sanitizatsiyadan o'tadi. Muvaffaqiyatsiz
    # bo'lsa sabab ochiq qayd etiladi va standart generator ishlaydi.
    codegen_fallback = False
    codegen_reason = ""
    if bespoke or os.environ.get("CONDUIT_SITE_BESPOKE") == "1":
        try:
            import site_codegen  # noqa: PLC0415

            generated = site_codegen.generate_bespoke_site(goal, out_dir)
            if generated.get("ok"):
                generated["tool"] = "site_build"
                generated["agent"] = agent_id
                generated["bespoke"] = True
                generated["codegen_fallback"] = False
                return generated
            codegen_fallback = True
            codegen_reason = str(generated.get("reason") or "noma'lum sabab")
        except Exception as exc:  # noqa: BLE001 - bespoke qatlami saytni to'xtatmaydi
            codegen_fallback = True
            codegen_reason = f"{type(exc).__name__}: {exc}"
        LOGGER.warning("Bespoke codegen ishlamadi: %s", codegen_reason)
    brief = parse_site_brief(goal)
    brief["copy_source"] = "template"
    # 85.8: brend logotipi (ixtiyoriy) — nusxalanadi va brend belgisi o'rnida ko'rsatiladi.
    if logo_path and os.path.isfile(logo_path):
        try:
            ext = os.path.splitext(logo_path)[1].lower() or ".png"
            if ext not in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
                ext = ".png"
            brand_dir = os.path.join(out_dir, "assets", "brand")
            os.makedirs(brand_dir, exist_ok=True)
            shutil.copyfile(logo_path, os.path.join(brand_dir, "logo" + ext))
            brief["logo"] = "assets/brand/logo" + ext
        except OSError as exc:
            LOGGER.warning("Logo nusxalanmadi: %s", exc)
    if copy_overrides:
        for key in ("brand", "headline", "subhead", "primary", "secondary", "label"):
            value = str(copy_overrides.get(key) or "").strip()
            if value:
                brief[key] = value[:240]
        brief["copy_source"] = "edited"
        brief["initial"] = (brief.get("brand") or "N")[:1].upper()
    if design_spec:
        import site_spec  # noqa: PLC0415

        chosen = site_spec.validate_spec(design_spec, brief)
        brief["design_spec"] = chosen or site_spec.default_spec(brief)
    if llm_spec:
        try:
            import site_copy  # noqa: PLC0415
            import site_spec  # noqa: PLC0415

            brief["design_spec"] = site_spec.build_spec(
                goal, brief, runner=site_copy._run_engine_with_fallback
            )
            print(f"[site] Tuzilma: {brief['design_spec'].get('blocks')}")
        except Exception as exc:  # noqa: BLE001 - tuzilma qatlami saytni to'xtatmaydi
            print(f"[site] LLM tuzilmasi ishlamadi ({type(exc).__name__}): {exc}")
    if llm_copy:
        try:
            import site_copy  # noqa: PLC0415 - ixtiyoriy qatlam

            copy = site_copy.generate_copy(goal, brief)
            if copy:
                brief = site_copy.apply_copy(brief, copy)
        except Exception as exc:  # noqa: BLE001 - matn qatlami saytni to'xtatmaydi
            print(f"[site] LLM matni ishlamadi ({type(exc).__name__}): {exc}")

    photos: Dict[str, Any] = prebuilt_photos if prebuilt_photos else {"ok": False}
    if fetch_images and not prebuilt_photos:
        try:
            import site_images  # noqa: PLC0415 - tarmoq qatlami ixtiyoriy

            photos = site_images.fetch_for_brief(brief, goal, out_dir)
            if not photos.get("ok"):
                print(f"[site] Foto topilmadi ({photos.get('reason')}): SVG rasmlar ishlatiladi.")
        except Exception as exc:  # noqa: BLE001 - tarmoq/API saytni to'xtatmaydi
            print(f"[site] Foto qatlami ishlamadi ({type(exc).__name__}): {exc}")

    if photos.get("ok"):
        # Yozish oqimida real fotolar bor sayt SVG'ni foto sifatida ko'rsatmaydi:
        # yetishmagan kartalar gradient placeholder oladi (jim PASS yo'q).
        photos = dict(photos)
        photos["strict_real"] = True
    files = build_site_files(brief, photos=photos)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)
    written: List[str] = []
    for rel_path, content in files.items():
        path = os.path.join(out_dir, rel_path)
        os.makedirs(os.path.dirname(path) or out_dir, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        written.append(path)
    # 64-bo'lim: fotolar alohida yozilgan (turli formatda), ro'yxatga qo'shamiz.
    for rel_path in photos.get("files") or []:
        path = os.path.join(out_dir, rel_path)
        if os.path.isfile(path) and path not in written:
            written.append(path)
    # 92.7: mahalliy shriftlar (WOFF2) sayt ichiga nusxalanadi.
    font_paths = font_asset_paths(brief)
    font_bytes = 0
    for rel_path in font_paths:
        src = os.path.join(_ASSETS_DIR, "fonts", os.path.basename(rel_path))
        if not os.path.isfile(src):
            LOGGER.warning("Shrift fayli topilmadi: %s", rel_path)
            continue
        dst = os.path.join(out_dir, rel_path)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        font_bytes += os.path.getsize(dst)
        if dst not in written:
            written.append(dst)
    # 58.7: 3D modelni sayt ichiga ko'chiramiz — statik saytda /api/models 401 bo'ladi.
    model_info = _embed_site_model(out_dir, brief, model_path)
    result = {
        "success": True,
        "tool": "site_build",
        "agent": agent_id,
        "brand": brief["brand"],
        "niche": brief["niche"],
        "layout": brief.get("layout", "classic"),
        "three_d": bool(brief.get("three_d")),
        "premium": bool(brief.get("premium")),
        "three_d_source": brief.get("three_d_source", ""),
        "offer": brief.get("offer", ""),
        "copy_source": brief.get("copy_source", "template"),
        "images_source": "web" if photos.get("ok") else "code",
        "fallback_art": not bool(photos.get("ok")),
        "archetype": brief.get("archetype", ""),
        "palette_mood": brief.get("palette_mood", ""),
        "band_rhythm": brief.get("band_rhythm", "single"),
        "scene3d": brief.get("scene3d", ""),
        "interactive_modules": list(brief.get("_module_names") or []),
        "codegen_fallback": codegen_fallback,
        "codegen_reason": codegen_reason,
        "model": model_info,
        "photo_credits": len(photos.get("credits") or []),
        "fonts": font_paths,
        "font_bytes": font_bytes,
        "quality": {
            **site_quality(
                brief,
                files,
                extra_files=(photos.get("files") or []) + font_paths,
            ),
            "blocks": site_block_qa(brief, files),
            # 58.7: model sayt ichiga ko'chirilgan bo'lsa — o'lchanadigan dalil.
            "models": {
                "count": 1 if model_info else 0,
                "path": (model_info or {}).get("path", ""),
                "bytes": (model_info or {}).get("bytes", 0),
            },
        },
        "sections": [name for name, enabled in brief["sections"].items() if enabled],
        "site_dir": out_dir,
        "index_path": os.path.join(out_dir, "index.html"),
        "files": written,
        "bytes": sum(os.path.getsize(p) for p in written),
        "brief": {k: v for k, v in brief.items() if k != "theme"},
    }
    q = result["quality"]
    q["passed"] = bool(
        q.get("contrast_ok")
        and q.get("assets_ok")
        and q.get("tokens_ok")
        and all(q.get("structure", {}).values())
        and not q.get("images", {}).get("duplicates")
        and q.get("images", {}).get("count", 0) >= 3
        and q.get("blocks", {}).get("passed")
        and q.get("security", {}).get("ok", True)
    )
    return result


#: 92.14: slug uchun mazmunsiz so'zlar — talabdan papka nomi yasashda tashlanadi.
_SLUG_STOPWORDS = frozenset({
    "menga", "men", "bizga", "biz", "uchun", "sayt", "sayti", "yarat", "yarating",
    "qil", "qilib", "bilan", "va", "hamda", "kerak", "iltimos", "bir", "yangi",
})


def slug_for(goal: str) -> str:
    """Sayt uchun barqaror papka nomi.

    92.14: brend talabda oshkor bo'lsa — undan; bo'lmasa shablon brendi
    ("zafar-osh-markazi") emas, talab so'zlaridan. Aks holda brendsiz har xil
    bizneslar bitta papkaga yozilib, bir-birini ustidan yozib yuborardi.
    """
    brief = parse_site_brief(goal)
    if (brief.get("overrides") or {}).get("brand"):
        return _slug(brief["brand"])
    words = [w for w in re.findall(r"[a-z0-9]+", (goal or "").lower()) if w not in _SLUG_STOPWORDS]
    if words:
        slug = _slug(" ".join(words[:4]))
        if slug and slug != "site":
            return slug
    return _slug(brief["brand"])
