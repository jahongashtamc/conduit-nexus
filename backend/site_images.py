"""Sayt uchun haqiqiy fotolarni internetdan topib qo'yish (64-bo'lim).

Nega: kod bilan chizilgan SVG abstrakt grafika, foydalanuvchi esa "aniq rasm"
(brendga mos real foto) so'radi. Bu modul Openverse API'dan (kalit talab
qilmaydi) faqat **tijoriy foydalanish va o'zgartirishga ruxsat berilgan**
litsenziyali rasmlarni qidiradi, yuklab oladi, JPEG'ga keltiradi va
`assets/photos/CREDITS.json` hamda sayt footerida atributsiya yozadi.

Muhim qoidalar:
- Tarmoq, API yoki rasm ishlamasa -> `ok: False`; sayt mavjud kod SVG
  rasmlari bilan baribir yaratiladi (hech qachon yiqilmaydi).
- Litsenziya filtri: `commercial,modification` + litsenziya oq ro'yxati.
- Hotlink yo'q: rasm bir marta yuklab olinadi va sayt papkasida saqlanadi.
- Rasm o'lchami: qisqa tomoni >= 600px, fayl <= 8 MB; JPEG sifat 82,
  maksimal kenglik 1600px (sayt og'irligi uchun).
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import re
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional

LOGGER = logging.getLogger("site.images")

API_URL = "https://api.openverse.org/v1/images/"
USER_AGENT = "ConduitSiteBuilder/1.0 (https://github.com/jahongashtamc/conduit-nexus)"
MAX_BYTES = 8 * 1024 * 1024
MIN_SIDE = 600
MAX_WIDTH = 1600
TIMEOUT = 15

# Openverse `license_type=commercial,modification` bersa ham, natijadagi
# litsenziya nomini o'zimiz tekshiramiz (NC/ND tasodifan o'tib ketmasin).
SAFE_LICENSES = {"by", "by-sa", "cc0", "pdm"}

NICHE_SEED = {
    "restaurant": "restaurant food table",
    "shop": "store products",
    "portfolio": "creative workspace",
    "agency": "creative studio team",
    "saas": "software dashboard office",
    "fitness": "gym training",
    "education": "study classroom",
    "event": "celebration event",
    "default": "business office",
}

# 65-bo'lim: Openverse ingliz tilidagi metama'lumot bilan qidiradi. O'zbekcha
# karta sarlavhasi ("Erkaklar soch") bilan qidirilsa tasodifiy foto kelardi
# (o'rmon yo'li, supermarket peshtaxtasi). Shuning uchun soha uchun aniq
# inglizcha so'rovlar to'plami saqlanadi va kartalar bo'ylab aylanadi.
NICHE_PHOTOS = {
    "restaurant": ["restaurant interior", "grilled meat dish", "dessert plate", "fresh coffee cup"],
    "shop": ["shop interior shelves", "product display", "fresh flowers bouquet", "store counter"],
    "portfolio": ["design workspace desk", "creative studio", "laptop design work", "art prints wall"],
    "agency": ["creative team meeting", "design studio office", "brainstorming whiteboard", "modern office desk"],
    "saas": ["laptop analytics screen", "saas dashboard", "startup office desk", "team working laptop"],
    "fitness": ["gym training", "personal trainer", "fitness equipment", "stretching exercise"],
    "barber": ["barbershop interior", "haircut barber", "beard shave barber", "hair salon chair"],
    "education": ["classroom study", "books desk", "student learning", "library shelves"],
    "event": ["event celebration", "wedding decoration", "party table", "concert stage lights"],
    "default": ["modern office desk", "business team", "workspace laptop", "handshake meeting"],
}

_STOP = {
    "uchun", "sayt", "sayti", "bilan", "hamda", "yangi", "kerak", "bo'lsin",
    "the", "and", "for", "with", "site", "website", "page", "that", "this",
}


def _latin_keywords(goal: str, limit: int = 3) -> List[str]:
    """Brifdan lotin harfli mazmunli so'zlar (API ingliz tilida yaxshiroq)."""
    words = re.findall(r"[A-Za-z][A-Za-z'-]{3,}", (goal or "").lower())
    out: List[str] = []
    for word in words:
        if word in _STOP or word in out:
            continue
        out.append(word)
        if len(out) >= limit:
            break
    return out


def build_queries(brief: Dict[str, Any], goal: str) -> Dict[str, str]:
    """CTA foni va 3 ta ish kartasi uchun qidiruv so'rovlari.

    65-bo'lim: sarlavha o'zbekcha bo'lgani uchun uni API'ga yubormaymiz;
    soha uchun tayyor inglizcha so'rovlar to'plamidan olamiz. Brend nomi
    bo'yicha siljitish har xil brendga har xil tartib beradi.
    """
    niche = str(brief.get("niche") or "default")
    pool = NICHE_PHOTOS.get(niche) or NICHE_PHOTOS["default"]
    brand = str(brief.get("brand") or "")
    shift = sum(ord(ch) for ch in brand) % len(pool)
    ordered = pool[shift:] + pool[:shift]
    queries = {"cta": ordered[0]}
    for index in range(1, len(brief.get("showcase") or []) + 1):
        queries[f"work-{index}"] = ordered[index % len(ordered)]
    return queries


def _request_json(url: str, timeout: int = TIMEOUT) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def search_openverse(query: str, count: int = 4, timeout: int = TIMEOUT) -> List[Dict[str, Any]]:
    """Openverse'dan mos, litsenziyasi xavfsiz rasmlar ro'yxati.

    Openverse so'zlarni AND bilan qidiradi: uzun so'rov (masalan 6 so'z) 0
    natija berishi mumkin. Shuning uchun so'rov qisqartirilgan zaxira
    variantlari bilan qayta sinaladi (64-bo'lim, o'lchangan xatti-harakat).
    """
    words = [word for word in query.split() if word]
    candidates: List[str] = []
    for candidate in (" ".join(words), " ".join(words[:2]), " ".join(words[-2:])):
        if candidate and candidate not in candidates:
            candidates.append(candidate)

    for candidate in candidates:
        params = {
            "q": candidate,
            "page_size": max(count * 3, 6),
            "license_type": "commercial,modification",
            "mature": "false",
        }
        url = API_URL + "?" + urllib.parse.urlencode(params)
        payload = _request_json(url, timeout=timeout)
        found: List[Dict[str, Any]] = []
        for item in payload.get("results") or []:
            license_name = str(item.get("license") or "").lower()
            if license_name not in SAFE_LICENSES:
                continue
            image_url = item.get("url") or item.get("thumbnail")
            if not image_url:
                continue
            width = int(item.get("width") or 0)
            height = int(item.get("height") or 0)
            if min(width, height) and min(width, height) < MIN_SIDE:
                continue
            found.append(
                {
                    "title": (item.get("title") or query)[:120],
                    "creator": (item.get("creator") or "noma'lum")[:80],
                    "license": license_name,
                    "license_url": item.get("license_url") or "",
                    "source": item.get("foreign_landing_url") or item.get("detail_url") or "",
                    "image_url": image_url,
                    "width": width,
                    "height": height,
                }
            )
            if len(found) >= count:
                break
        if found:
            return found
    return []


def _download(url: str, timeout: int = TIMEOUT) -> Optional[bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = resp.headers.get("Content-Type", "")
            if not ctype.startswith("image/"):
                return None
            data = resp.read(MAX_BYTES + 1)
    except OSError as exc:
        LOGGER.warning("Rasm yuklanmadi (%s): %s", url[:80], exc)
        return None
    if len(data) > MAX_BYTES:
        LOGGER.warning("Rasm juda katta, tashlab ketildi: %s", url[:80])
        return None
    return data


def save_photo(data: bytes, dest: str) -> bool:
    """Baytni tekshirib, JPEG sifatida saqlaydi (>=600px, <=1600px)."""
    try:
        from PIL import Image
    except ImportError:  # pragma: no cover - PIL backend talabi
        LOGGER.warning("PIL yo'q: foto saqlanmadi")
        return False
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
        if min(image.size) < MIN_SIDE:
            return False
        image = image.convert("RGB")
        if image.width > MAX_WIDTH:
            ratio = MAX_WIDTH / float(image.width)
            image = image.resize((MAX_WIDTH, int(image.height * ratio)))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        image.save(dest, "JPEG", quality=82, optimize=True, progressive=True)
        return True
    except Exception as exc:  # noqa: BLE001 - buzilgan fayl saytni yiqitmasin
        LOGGER.warning("Rasm o'qilmadi: %s: %s", type(exc).__name__, exc)
        return False


def fetch_for_brief(
    brief: Dict[str, Any],
    goal: str,
    site_dir: str,
    searcher: Optional[Callable[..., List[Dict[str, Any]]]] = None,
    downloader: Optional[Callable[..., Optional[bytes]]] = None,
) -> Dict[str, Any]:
    """Brif uchun fotolar to'plami. Xato bo'lsa `ok: False` (sayt yiqilmaydi)."""
    if os.environ.get("CONDUIT_SITE_IMAGES", "web").lower() == "code":
        return {"ok": False, "provider": "code", "reason": "CONDUIT_SITE_IMAGES=code"}

    search = searcher or search_openverse
    fetch = downloader or _download
    queries = build_queries(brief, goal)
    photos_dir = os.path.join(site_dir, "assets", "photos")

    chosen: Dict[str, Dict[str, Any]] = {}
    used_urls: set = set()
    used_hashes: set = set()
    credits: List[Dict[str, str]] = []

    for key, query in queries.items():
        try:
            results = search(query, 3)
        except Exception as exc:  # noqa: BLE001 - tarmoq/API xatosi
            LOGGER.warning("Qidiruv ishlamadi (%s): %s", query[:50], exc)
            continue
        for item in results or []:
            if item.get("image_url") in used_urls:
                continue
            # Defense-in-depth: qidiruv qatlami filtrini takrorlaymiz (NC/ND rad).
            if str(item.get("license") or "").lower() not in SAFE_LICENSES:
                continue
            data = None
            try:
                data = fetch(item["image_url"])
            except Exception as exc:  # noqa: BLE001
                LOGGER.warning("Yuklash xatosi: %s", exc)
            if not data:
                continue
            digest = hashlib.sha256(data).hexdigest()
            if digest in used_hashes:
                continue
            dest = os.path.join(photos_dir, f"{key}.jpg")
            if not save_photo(data, dest):
                continue
            used_urls.add(item["image_url"])
            used_hashes.add(digest)
            rel = f"assets/photos/{key}.jpg"
            chosen[key] = {"file": rel, **item}
            credits.append(
                {
                    "file": rel,
                    "title": item.get("title", ""),
                    "creator": item.get("creator", ""),
                    "license": item.get("license", ""),
                    "license_url": item.get("license_url", ""),
                    "source": item.get("source", ""),
                }
            )
            break

    works = [chosen[key]["file"] for key in sorted(chosen) if key.startswith("work-")]
    cta = chosen.get("cta", {}).get("file", "")
    if not works and not cta:
        return {"ok": False, "provider": "openverse", "reason": "mos foto topilmadi"}

    os.makedirs(photos_dir, exist_ok=True)
    with open(os.path.join(photos_dir, "CREDITS.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(credits, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    return {
        "ok": True,
        "provider": "openverse",
        "cta": cta,
        "works": works,
        "credits": credits,
        "files": [item["file"] for item in credits] + ["assets/photos/CREDITS.json"],
    }


def credits_html(credits: List[Dict[str, str]]) -> str:
    """Footer uchun qisqa atributsiya (CC litsenziya talabi)."""
    parts = []
    for item in credits[:8]:
        title = item.get("title") or item.get("file", "")
        creator = item.get("creator") or "noma'lum"
        license_name = (item.get("license") or "").upper()
        parts.append(f"{title} — {creator} ({license_name})")
    return "Rasmlar: " + "; ".join(parts) + ". Batafsil: assets/photos/CREDITS.json"
