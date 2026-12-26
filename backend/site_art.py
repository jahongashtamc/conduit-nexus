"""Sayt uchun protsedural SVG rasm generatori (62-bo'lim).

Nima uchun kod bilan: tashqi rasm modeli, tarmoq va litsenziya kerak emas —
har bir sayt o'z brend palitrasidan deterministik, yengil (bir necha KB) va
o'tkir (vektor) "art" oladi. Rasm URL'lari sayt ichida nisbiy: oflayn ishlaydi.

Har bir rasm: gradient fon + yumshoq dog'lar + halqalar + nuqta to'r + sohaga
mos sodda motiv (kofe, noutbuk, kitob...) + grain. Matn yozilmaydi (shrift va
tillar muammosi bo'lmasin), faqat `<title>` va `role="img"`.
"""
from __future__ import annotations

import hashlib
import html
from typing import Any, Dict, List, Tuple


def _seed(text: str) -> int:
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)


class _Rng:
    """Kichik deterministik generator (random moduliga bog'lanmaydi)."""

    def __init__(self, seed: int) -> None:
        self.state = seed & 0xFFFFFFFF or 1

    def next(self) -> float:
        # xorshift32
        x = self.state
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        self.state = x & 0xFFFFFFFF
        return self.state / 0xFFFFFFFF

    def between(self, lo: float, hi: float) -> float:
        return lo + (hi - lo) * self.next()


def _rgb(value: str) -> Tuple[int, int, int]:
    value = value.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        return (128, 128, 128)
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _hex(rgb: Tuple[int, int, int]) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c))) for c in rgb)


def _mix(a: str, b: str, t: float) -> str:
    ra, rb = _rgb(a), _rgb(b)
    return _hex(tuple(ra[i] * (1 - t) + rb[i] * t for i in range(3)))


def _motif(niche: str, accent: str, accent2: str, ink: str) -> str:
    """Sohaga mos geometrik motiv (markazda, ~240x240 maydon).

    105-bo'lim: motivlar boyitildi — bir nechta qatlam (asosiy shakl +
    atribut + detallar), shunda katta hero rasmda "abstrakt dog'" emas,
    aniq nishaga mos kompozitsiya ko'rinadi.
    """
    a, b, i = accent, accent2, ink
    if niche == "restaurant":
        return (
            f'<g transform="translate(0,10)">'
            # Tarmoq (plate) — ikki qatlamli.
            f'<ellipse cx="0" cy="10" rx="88" ry="58" fill="{a}" opacity="0.92"/>'
            f'<ellipse cx="0" cy="10" rx="62" ry="40" fill="{b}" opacity="0.55"/>'
            # Vilka (3 tish).
            f'<g stroke="{i}" stroke-width="6" stroke-linecap="round" fill="none" opacity="0.72">'
            f'<path d="M-120 -34 v74 M-129 -34 v36 M-111 -34 v36"/>'
            f'</g>'
            # Qoshiq.
            f'<g stroke="{i}" stroke-width="6" stroke-linecap="round" fill="none" opacity="0.72">'
            f'<path d="M120 -34 v74"/><ellipse cx="120" cy="-42" rx="11" ry="17"/>'
            f'</g>'
            # Buhar (3 chiziq).
            f'<path d="M-30 -86 c14 -18 -14 -28 0 -46 M2 -86 c14 -18 -14 -28 0 -46 M34 -86 c14 -18 -14 -28 0 -46" '
            f'fill="none" stroke="{i}" stroke-width="7" opacity="0.5" stroke-linecap="round"/>'
            f"</g>"
        )
    if niche == "shop":
        return (
            f'<g transform="translate(0,8)">'
            f'<path d="M-62 -30 h124 l12 92 h-148 z" fill="{a}" opacity="0.9"/>'
            f'<path d="M-30 -30 a30 34 0 0 1 60 0" fill="none" stroke="{b}" stroke-width="10"/>'
            f'<rect x="-40" y="10" width="80" height="8" rx="4" fill="{b}" opacity="0.65"/>'
            f"</g>"
        )
    if niche == "saas":
        return (
            f'<g transform="translate(0,4)">'
            f'<rect x="-92" y="-62" width="184" height="124" rx="16" fill="{a}" opacity="0.92"/>'
            f'<circle cx="-70" cy="-40" r="6" fill="{b}"/><circle cx="-52" cy="-40" r="6" fill="{b}" opacity="0.7"/>'
            f'<rect x="-70" y="-18" width="110" height="9" rx="4.5" fill="#ffffff" opacity="0.75"/>'
            f'<rect x="-70" y="0" width="80" height="9" rx="4.5" fill="#ffffff" opacity="0.45"/>'
            f'<rect x="-70" y="26" width="46" height="18" rx="9" fill="{b}"/>'
            f"</g>"
        )
    if niche == "portfolio":
        return (
            f'<g transform="translate(0,4)">'
            f'<rect x="-96" y="-66" width="192" height="132" rx="14" fill="{a}" opacity="0.9"/>'
            f'<path d="M-96 44 L-38 -10 L2 30 L36 -2 L96 52 L96 66 L-96 66 Z" fill="{b}" opacity="0.85"/>'
            f'<circle cx="52" cy="-32" r="16" fill="{b}" opacity="0.9"/>'
            f"</g>"
        )
    if niche == "fitness":
        return (
            f'<g transform="translate(0,10) rotate(-14)">'
            # Shtanga — markaziy bar + og'irliklar.
            f'<rect x="-26" y="-8" width="52" height="16" rx="8" fill="{a}"/>'
            f'<rect x="-78" y="-34" width="28" height="68" rx="10" fill="{a}" opacity="0.9"/>'
            f'<rect x="50" y="-34" width="28" height="68" rx="10" fill="{a}" opacity="0.9"/>'
            f'<rect x="-96" y="-20" width="16" height="40" rx="8" fill="{b}"/>'
            f'<rect x="80" y="-20" width="16" height="40" rx="8" fill="{b}"/>'
            # Disklar (ikki tomonda halqa).
            f'<circle cx="-132" cy="0" r="26" fill="none" stroke="{b}" stroke-width="8" opacity="0.7"/>'
            f'<circle cx="132" cy="0" r="26" fill="none" stroke="{b}" stroke-width="8" opacity="0.7"/>'
            f"</g>"
        )
    if niche == "education":
        return (
            f'<g transform="translate(0,12)">'
            # Ochiq kitob — ikki varaq.
            f'<path d="M-96 -40 h48 a26 26 0 0 1 26 26 v72 a20 20 0 0 0 -20 -20 h-54 z" fill="{a}" opacity="0.92"/>'
            f'<path d="M96 -40 h-48 a26 26 0 0 0 -26 26 v72 a20 20 0 0 1 20 -20 h54 z" fill="{b}" opacity="0.92"/>'
            f'<path d="M0 -40 v72" stroke="{i}" stroke-width="4" opacity="0.35"/>'
            # Qalam.
            f'<path d="M70 -78 l22 22 -52 52 -28 6 6 -28 z" fill="{a}" opacity="0.9"/>'
            f'<path d="M70 -78 l22 22" stroke="{i}" stroke-width="3" opacity="0.4"/>'
            # Akademik shapka.
            f'<path d="M-86 -96 l44 -22 44 22 -44 22 z" fill="{b}" opacity="0.9"/>'
            f"</g>"
        )
    if niche == "event":
        return (
            f'<g transform="translate(0,2)">'
            f'<path d="M0 -76 L19 -22 L76 -22 L30 12 L48 66 L0 32 L-48 66 L-30 12 L-76 -22 L-19 -22 Z" '
            f'fill="{a}" opacity="0.9"/>'
            f'<circle cx="72" cy="58" r="10" fill="{b}" opacity="0.8"/>'
            f'<circle cx="-78" cy="-52" r="7" fill="{b}" opacity="0.7"/>'
            f"</g>"
        )
    if niche == "agency":
        return (
            f'<g transform="translate(0,2)">'
            f'<rect x="-84" y="-62" width="112" height="112" rx="22" fill="{a}" opacity="0.9"/>'
            f'<rect x="-16" y="-18" width="100" height="100" rx="22" fill="{b}" opacity="0.85"/>'
            f'<circle cx="46" cy="-42" r="20" fill="{i}" opacity="0.35"/>'
            f"</g>"
        )
    # default: abstrakt poligon
    return (
        f'<g transform="translate(0,2)">'
        f'<path d="M0 -78 L68 -38 L68 38 L0 78 L-68 38 L-68 -38 Z" fill="{a}" opacity="0.9"/>'
        f'<path d="M0 -78 L0 78 M-68 -38 L68 38 M68 -38 L-68 38" stroke="{b}" stroke-width="5" opacity="0.55"/>'
        f"</g>"
    )


def _svg(title: str, w: int, h: int, body: str, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{html.escape(label, quote=True)}">'
        f"<title>{html.escape(title)}</title>"
        f"{body}</svg>"
    )


def _layers(
    colors: Dict[str, str], seed: int, niche: str, w: int, h: int,
    tilt: float = 0.0, flip: int = 1,
    blob_count: int = 3, ring_count: int = 2,
    motif_divisor: float = 420.0, halo: bool = False,
) -> str:
    rng = _Rng(seed)
    accent = colors.get("accent", "#2563eb")
    accent2 = colors.get("accent2", accent)
    ink = colors.get("ink", "#0f172a")
    surface = colors.get("surface", "#ffffff")
    bg = colors.get("bg", "#f6f8fb")
    deep = _mix(bg, ink, 0.55)
    soft = _mix(surface, accent, 0.18)

    blobs: List[str] = []
    for index in range(blob_count):
        cx = rng.between(0.08, 0.92) * w
        cy = rng.between(0.05, 0.95) * h
        rx = rng.between(0.16, 0.34) * w
        color = (accent, accent2, soft)[index % 3]
        blobs.append(
            f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx:.0f}" ry="{rx * rng.between(0.55, 0.95):.0f}" '
            f'fill="{color}" opacity="{rng.between(0.28, 0.5):.2f}" filter="url(#soft)"/>'
        )

    rings: List[str] = []
    for index in range(ring_count):
        cx = rng.between(0.2, 0.85) * w
        cy = rng.between(0.15, 0.85) * h
        r = rng.between(0.12, 0.3) * min(w, h)
        rings.append(
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="none" stroke="{accent}" '
            f'stroke-width="{rng.between(1.6, 3.2):.1f}" opacity="{rng.between(0.18, 0.34):.2f}"/>'
        )

    # 105-bo'lim: motiv atrofidagi "halo" halqalari va yumshoq soya — chuqurlik.
    halo_layers: List[str] = []
    if halo:
        hx, hy = w * 0.5, h * 0.5
        halo_layers.append(
            f'<ellipse cx="{hx:.0f}" cy="{hy + min(w, h) * 0.30:.0f}" rx="{min(w, h) * 0.34:.0f}" '
            f'ry="{min(w, h) * 0.09:.0f}" fill="{ink}" opacity="0.10" filter="url(#soft)"/>'
        )
        for radius, op in ((0.36, 0.30), (0.30, 0.42), (0.24, 0.24)):
            halo_layers.append(
                f'<circle cx="{hx:.0f}" cy="{hy:.0f}" r="{min(w, h) * radius:.0f}" fill="none" '
                f'stroke="{accent2}" stroke-width="2.2" opacity="{op}"/>'
            )

    streaks: List[str] = []
    for index in range(3):
        y = rng.between(0.1, 0.9) * h
        streaks.append(
            f'<path d="M{-40} {y:.0f} L{w + 40} {y - rng.between(40, 140):.0f}" stroke="{deep}" '
            f'stroke-width="{rng.between(0.8, 1.6):.1f}" opacity="0.12"/>'
        )

    motif_scale = min(w, h) / motif_divisor
    # 92.7: kartalar bir xil ko'rinmasin — motiv har rasmda boshqa burchak/oynada.
    motif_svg = (
        f'<g transform="translate({w * 0.5:.0f},{h * 0.5:.0f}) scale({motif_scale:.2f}) '
        f'rotate({tilt:.1f}) scale({flip}, 1)">'
        + _motif(niche, accent, accent2, ink)
        + "</g>"
        if niche
        else ""
    )
    return (
        '<defs>'
        f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{_mix(surface, accent, 0.06)}"/>'
        f'<stop offset="0.55" stop-color="{bg}"/>'
        f'<stop offset="1" stop-color="{_mix(bg, ink, 0.12)}"/></linearGradient>'
        '<filter id="soft" x="-60%" y="-60%" width="220%" height="220%">'
        '<feGaussianBlur stdDeviation="70"/></filter>'
        '<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" '
        'stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/></filter>'
        '<pattern id="dots" width="34" height="34" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1.4" fill="{ink}" opacity="0.16"/></pattern>'
        "</defs>"
        f'<rect width="{w}" height="{h}" fill="url(#bg)"/>'
        + "".join(blobs)
        + '<rect width="{0}" height="{1}" fill="url(#dots)" opacity="0.5"/>'.format(w, h)
        + "".join(streaks)
        + "".join(rings)
        + "".join(halo_layers)
        + motif_svg
        + f'<rect width="{w}" height="{h}" filter="url(#grain)" opacity="0.07"/>'
    )


def hero_art(brief: Dict[str, Any]) -> str:
    """Hero/CTA uchun katta abstrakt kompozitsiya (vektor).

    105-bo'lim: motiv kattaroq (divisor 300), ko'proq dog'/halqa va halo
    halqalari — rasm markazda aniq, chuqur ko'rinadi.
    """
    colors = brief["theme"]["colors"]
    brand = str(brief.get("brand") or "")
    niche = str(brief.get("niche") or "default")
    body = _layers(
        colors, _seed("hero:" + brand + niche), niche, 1600, 1000,
        blob_count=5, ring_count=3, motif_divisor=300.0, halo=True,
    )
    return _svg(
        f"{brand} — vizual",
        1600,
        1000,
        body,
        f"{brand} uchun abstrakt fon rasmi",
    )


def backdrop_art(brief: Dict[str, Any]) -> str:
    """CTA/bo'lim foni uchun motivsiz abstrakt art (matn ustida xotirjam turadi)."""
    colors = brief["theme"]["colors"]
    brand = str(brief.get("brand") or "")
    body = _layers(colors, _seed("backdrop:" + brand), "", 1600, 900)
    return _svg(f"{brand} — fon", 1600, 900, body, "Abstrakt fon")


def shot_art(brief: Dict[str, Any], index: int, title: str = "") -> str:
    """Showcase kartochkasi uchun rasm (brend palitrasida, har xil kompozitsiya).

    92.6: seed karta NOMI hash'idan olinadi (indeks ham qo'shiladi — bir xil
    nomli ikki karta bir xil rasm olmasin). Shu bilan rasm mazmunga bog'lanadi
    va ro'yxat tartibi o'zgarsa ham o'sha karta o'sha rasmni oladi.
    """
    colors = brief["theme"]["colors"]
    brand = str(brief.get("brand") or "")
    niche = str(brief.get("niche") or "default")
    label = str(title or "").strip() or f"namuna {index}"
    seed = _seed(f"shot:{brand}:{index}:{label}")
    rng = _Rng(seed ^ 0x9E3779B9)
    tilt = rng.between(-13.0, 13.0)
    flip = -1 if rng.next() >= 0.5 else 1
    body = _layers(colors, seed, niche, 900, 620, tilt=tilt, flip=flip)
    return _svg(
        f"{brand} — {label}",
        900,
        620,
        body,
        f"{brand}: {label}",
    )


def build_art_files(brief: Dict[str, Any]) -> Dict[str, str]:
    """Sayt papkasiga yoziladigan `assets/art/*.svg` fayllari."""
    files = {
        "assets/art/hero.svg": hero_art(brief),
        "assets/art/backdrop.svg": backdrop_art(brief),
    }
    showcase = list(brief.get("showcase") or [])
    count = max(1, len(showcase))
    for index in range(1, count + 1):
        item = showcase[index - 1] if index <= len(showcase) else None
        title = item[0] if isinstance(item, (list, tuple)) and item else ""
        files[f"assets/art/work-{index}.svg"] = shot_art(brief, index, str(title or ""))
    return files
