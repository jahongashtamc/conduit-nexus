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
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

LOGGER = logging.getLogger("site.images")

API_URL = "https://api.openverse.org/v1/images/"
USER_AGENT = "ConduitSiteBuilder/1.0 (https://github.com/jahongashtamc/conduit-nexus)"
MAX_BYTES = 8 * 1024 * 1024
MIN_SIDE = 600
MAX_WIDTH = 1280
TARGET_HEIGHT = 720
TIMEOUT = 15
PEXELS_API = "https://api.pexels.com/v1/search"
UNSPLASH_API = "https://api.unsplash.com/search/photos"
WIKIMEDIA_API = "https://commons.wikimedia.org/w/api.php"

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

# 92.6: karta NOMI ichidagi o'zbekcha kalit so'z -> qidiruv so'rovi (inglizcha).
# Tartib muhim: aniqroq kalit oldin turadi ("oshxona" "osh" dan oldin, "tandir
# osh" "osh" dan oldin). Nom bo'yicha mos so'rov topilmasa — soha to'plamidan
# nom hash'i bo'yicha tanlanadi.
TITLE_HINTS: Tuple[Tuple[str, str], ...] = (
    # restoran
    ("tandir osh", "pilaf rice dish"),
    ("oshxona", "kitchen utensils"),
    ("shirinlik", "dessert plate"),
    ("qovurma", "grilled meat dish"),
    ("nonushta", "breakfast table"),
    ("tandir non", "fresh baked bread"),
    ("kofe", "fresh coffee cup"),
    ("qahva", "fresh coffee cup"),
    ("non", "fresh baked bread"),
    ("osh", "pilaf rice dish"),
    # do'kon
    ("gul", "fresh flowers bouquet"),
    ("sovg'a", "product display"),
    ("uy uchun", "shop interior shelves"),
    ("katalog", "store counter"),
    # portfolio / agentlik
    ("brend", "brainstorming whiteboard"),
    ("ilova", "laptop design work"),
    ("sayt", "laptop design work"),
    ("foto", "creative studio"),
    ("jamoa", "creative team meeting"),
    # saas
    ("vazifa", "saas dashboard"),
    ("hujjat", "startup office desk"),
    ("hisobot", "laptop analytics screen"),
    # tadbir
    ("amaliyot", "concert stage lights"),
    ("networking", "event celebration"),
    ("ma'ruza", "concert stage lights"),
    ("kechki", "party table"),
    # fitnes
    ("kuch", "fitness equipment"),
    ("funksional", "gym training"),
    ("tiklanish", "stretching exercise"),
    # sartarosh
    ("soqol", "beard shave barber"),
    ("soch", "haircut barber"),
    # ta'lim
    ("frontend", "student learning"),
    ("kod", "student learning"),
    ("dizayn", "design workspace desk"),
    ("tahlil", "classroom study"),
)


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


def _name_seed(text: str) -> int:
    """Karta nomidan barqaror son (sha256 boshidan)."""
    return int(hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:8], 16)


def _hint_query(title: str) -> str:
    """Karta nomidagi o'zbekcha kalit so'zga mos inglizcha so'rov (bo'lmasa "").

    Kalit so'z so'z boshidan qidiriladi: "osh" "boshqa" ichida mos kelmaydi,
    "shirinlik" esa "shirinliklari" boshida mos keladi.
    """
    low = (title or "").lower()
    if not low:
        return ""
    for key, query in TITLE_HINTS:
        if re.search(r"(?<![a-z'])" + re.escape(key), low):
            return query
    return ""


def build_queries(brief: Dict[str, Any], goal: str) -> Dict[str, str]:
    """CTA foni va har showcase elementi uchun qidiruv so'rovlari.

    65-bo'lim: sarlavha o'zbekcha bo'lgani uchun uni API'ga yubormaymiz;
    soha uchun tayyor inglizcha so'rovlar to'plamidan olamiz.

    92.6: har bir showcase elementi so'rovi NOMIGA bog'lanadi:
    1) nomdagi kalit so'z `TITLE_HINTS` da bo'lsa — o'sha aniq inglizcha so'rov
       ("Uy shirinliklari" -> "dessert plate"); bunday so'rovlar birinchi
       bo'lib band qilinadi, to'plamdan tanlash ularni egallab qo'ymaydi;
    2) qolgan kartalar soha to'plamidan nom hash'i bo'yicha bo'sh so'rov oladi
       (tartib o'zgarsa ham o'sha karta o'sha so'rovni oladi);
    3) hammasi band bo'lsa — indeks bilan farqlanadigan zaxira so'rov.
    CTA so'rovi to'plamdan, kartalarnikidan boshqa qilib olinadi. Shunday
    qilib bir xil so'rov (va bir xil foto) ikki kartada takrorlanmaydi.
    """
    niche = str(brief.get("niche") or "default")
    archetype = str(brief.get("archetype") or "")
    pool = None
    if archetype:
        try:
            import site_archetypes  # noqa: PLC0415

            pool = site_archetypes.ARCHETYPE_PHOTOS.get(archetype)
        except Exception:  # noqa: BLE001 - arxetip moduli bo'lmasa legacy pool
            pool = None
    if not pool:
        pool = NICHE_PHOTOS.get(niche) or NICHE_PHOTOS["default"]
    brand = str(brief.get("brand") or "")
    shift = sum(ord(ch) for ch in brand) % len(pool)
    ordered = pool[shift:] + pool[:shift]
    items = list(brief.get("showcase") or [])
    titles: List[str] = []
    for item in items:
        if isinstance(item, (list, tuple)) and item:
            titles.append(str(item[0] or ""))
        elif isinstance(item, str):
            titles.append(item)
        else:
            titles.append("")
    queries: Dict[str, str] = {}
    used: set = set()
    # 1-pass: nom bo'yicha aniq kalit so'zlar.
    for index, title in enumerate(titles, start=1):
        query = _hint_query(title)
        if query and query not in used:
            used.add(query)
            queries[f"work-{index}"] = query
    # 2-pass: qolganlariga soha to'plamidan nom hash'i bo'yicha so'rov.
    for index, title in enumerate(titles, start=1):
        key = f"work-{index}"
        if key in queries:
            continue
        start = _name_seed(title or f"work-{index}") % len(ordered)
        query = ""
        for step in range(len(ordered)):
            candidate = ordered[(start + step) % len(ordered)]
            if candidate not in used:
                query = candidate
                break
        if not query:
            # To'plamdagi barcha so'rovlar band (elementlar to'plamdan ko'p).
            query = f"{ordered[start]} {index}"
        used.add(query)
        queries[key] = query
    cta = ""
    for candidate in ordered:
        if candidate not in used:
            cta = candidate
            break
    # CTA birinchi bo'lib yuklanadi (fon rasmi sayt uchun muhimroq).
    return {"cta": cta or ordered[0], **queries}


def _auth_headers() -> Dict[str, str]:
    """Openverse so'rov sarlavhalari; token bo'lsa — Bearer.

    Anonim API da `anon_search` limiti 10 qidiruv/kun (o'lchandi: 429 bilan
    `x-ratelimit-limit-anon_search: 10/day` qaytadi). `OPENVERSE_API_TOKEN`
    (yoki `CONDUIT_OPENVERSE_TOKEN`) berilsa limit sezilarli oshadi.
    """
    headers = {"User-Agent": USER_AGENT}
    token = (os.environ.get("OPENVERSE_API_TOKEN") or os.environ.get("CONDUIT_OPENVERSE_TOKEN") or "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _request_json(url: str, timeout: int = TIMEOUT) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers=_auth_headers())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", errors="replace")[:200]
            except Exception:  # noqa: BLE001 - tana o'qilmasa ham asosiy xato qoladi
                detail = ""
            LOGGER.warning(
                "Openverse limiti tugadi (anonim: 10 qidiruv/kun; OPENVERSE_API_TOKEN bilan oshadi): %s",
                detail or "429",
            )
        raise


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
        # 16:9 markaziy kesish + 1280x720 normalizatsiya (yagona standart).
        width, height = image.size
        target_ratio = MAX_WIDTH / float(TARGET_HEIGHT)
        if width / float(height) > target_ratio:
            new_width = max(1, int(round(height * target_ratio)))
            left = (width - new_width) // 2
            image = image.crop((left, 0, left + new_width, height))
        elif width / float(height) < target_ratio:
            new_height = max(1, int(round(width / target_ratio)))
            top = (height - new_height) // 2
            image = image.crop((0, top, width, top + new_height))
        image = image.resize((MAX_WIDTH, TARGET_HEIGHT), Image.LANCZOS)
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        image.save(dest, "JPEG", quality=82, optimize=True, progressive=True)
        return True
    except Exception as exc:  # noqa: BLE001 - buzilgan fayl saytni yiqitmasin
        LOGGER.warning("Rasm o'qilmadi: %s: %s", type(exc).__name__, exc)
        return False


def search_pexels(query: str, count: int = 4, timeout: int = TIMEOUT) -> List[Dict[str, Any]]:
    """Pexels API (PEXELS_API_KEY bo'lsa). Litsenziya: Pexels License (tijoriy ok)."""
    key = (os.environ.get("PEXELS_API_KEY") or "").strip()
    if not key:
        return []
    url = PEXELS_API + "?" + urllib.parse.urlencode({"query": query, "per_page": max(count * 2, 6)})
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Authorization": key})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    found: List[Dict[str, Any]] = []
    for item in payload.get("photos") or []:
        src = item.get("src") or {}
        image_url = src.get("large2x") or src.get("large") or src.get("original")
        if not image_url:
            continue
        found.append({
            "title": (item.get("alt") or query)[:120],
            "creator": (item.get("photographer") or "Pexels")[:80],
            "license": "pexels",
            "license_url": "https://www.pexels.com/license/",
            "source": item.get("url") or "",
            "image_url": image_url,
            "width": int(item.get("width") or 0),
            "height": int(item.get("height") or 0),
        })
        if len(found) >= count:
            break
    return found


def search_unsplash(query: str, count: int = 4, timeout: int = TIMEOUT) -> List[Dict[str, Any]]:
    """Unsplash API (UNSPLASH_ACCESS_KEY bo'lsa)."""
    key = (os.environ.get("UNSPLASH_ACCESS_KEY") or "").strip()
    if not key:
        return []
    url = UNSPLASH_API + "?" + urllib.parse.urlencode({"query": query, "per_page": max(count * 2, 6)})
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Authorization": "Client-ID " + key})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    found: List[Dict[str, Any]] = []
    for item in payload.get("results") or []:
        urls = item.get("urls") or {}
        image_url = urls.get("regular") or urls.get("full")
        if not image_url:
            continue
        user = item.get("user") or {}
        found.append({
            "title": (item.get("alt_description") or item.get("description") or query)[:120],
            "creator": (user.get("name") or "Unsplash")[:80],
            "license": "unsplash",
            "license_url": "https://unsplash.com/license",
            "source": (item.get("links") or {}).get("html") or "",
            "image_url": image_url,
            "width": int(item.get("width") or 0),
            "height": int(item.get("height") or 0),
        })
        if len(found) >= count:
            break
    return found


_WIKI_LICENSE_MAP = {
    "cc0": "cc0",
    "public domain": "pdm",
    "cc by 2.0": "by",
    "cc by 3.0": "by",
    "cc by 4.0": "by",
    "cc by-sa 2.0": "by-sa",
    "cc by-sa 3.0": "by-sa",
    "cc by-sa 4.0": "by-sa",
}


def search_wikimedia(query: str, count: int = 4, timeout: int = TIMEOUT) -> List[Dict[str, Any]]:
    """Wikimedia Commons API (kalit kerak emas, xushmuomala User-Agent).

    Uzun so'rov natija bermasa, qisqartirilgan variantlar (2 so'z) sinaladi.
    """
    words = [word for word in query.split() if word]
    candidates: List[str] = []
    for candidate in (query, " ".join(words[:2]), " ".join(words[-2:])):
        if candidate and candidate not in candidates:
            candidates.append(candidate)
    for candidate in candidates:
        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {candidate}",
            "gsrnamespace": "6",
            "gsrlimit": max(count * 3, 9),
            "prop": "imageinfo",
            "iiprop": "url|size|extmetadata",
            "iiurlwidth": str(MAX_WIDTH),
        }
        req = urllib.request.Request(
            WIKIMEDIA_API + "?" + urllib.parse.urlencode(params),
            headers={"User-Agent": USER_AGENT + " (site_images; polite 1 req/query)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
        pages = (payload.get("query") or {}).get("pages") or {}
        found: List[Dict[str, Any]] = []
        for page in pages.values():
            info = (page.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata") or {}
            license_raw = str((meta.get("LicenseShortName") or {}).get("value") or "").strip().lower()
            license_name = _WIKI_LICENSE_MAP.get(license_raw, "")
            if license_name not in SAFE_LICENSES:
                continue
            image_url = info.get("thumburl") or info.get("url")
            if not image_url or "index.php" in image_url:
                continue
            width = int(info.get("width") or 0)
            height = int(info.get("height") or 0)
            if min(width, height) and min(width, height) < MIN_SIDE:
                continue
            artist = re.sub(r"<[^>]+>", "", str((meta.get("Artist") or {}).get("value") or ""))[:80] or "Wikimedia"
            found.append({
                "title": str(page.get("title") or candidate).replace("File:", "")[:120],
                "creator": artist.strip(),
                "license": license_name,
                "license_url": info.get("descriptionurl") or "https://commons.wikimedia.org/",
                "source": info.get("descriptionurl") or "",
                "image_url": image_url,
                "width": width,
                "height": height,
            })
            if len(found) >= count:
                break
        if found:
            return found
    return []


def _local_ai_hook(query: str, count: int = 2) -> List[Dict[str, Any]]:
    """Ixtiyoriy lokal AI rasm generatori hook'i (CONDUIT_IMAGE_HOOK_DIR).

    Hook papkasida oldindan generatsiya qilingan fayllar bo'lsa ular
    ishlatiladi; yo'q bo'lsa bo'sh ro'yxat (soxta foto yo'q).
    """
    hook_dir = (os.environ.get("CONDUIT_IMAGE_HOOK_DIR") or "").strip()
    if not hook_dir or not os.path.isdir(hook_dir):
        return []
    slug = re.sub(r"[^a-z0-9]+", "-", query.lower()).strip("-")[:40]
    found: List[Dict[str, Any]] = []
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        path = os.path.join(hook_dir, slug + ext)
        if os.path.isfile(path):
            found.append({
                "title": slug or query,
                "creator": "Conduit local image generator",
                "license": "generated",
                "license_url": "",
                "source": "local-hook",
                "image_url": "file://" + os.path.abspath(path).replace("\\", "/"),
            })
            break
    return found[:count]


def _provider_cascade() -> List[Tuple[str, Callable[..., List[Dict[str, Any]]]]]:
    """Faol provayderlar kaskadi: Pexels -> Unsplash -> Openverse -> Wikimedia -> local hook."""
    cascade: List[Tuple[str, Callable[..., List[Dict[str, Any]]]]] = []
    if (os.environ.get("PEXELS_API_KEY") or "").strip():
        cascade.append(("pexels", search_pexels))
    if (os.environ.get("UNSPLASH_ACCESS_KEY") or "").strip():
        cascade.append(("unsplash", search_unsplash))
    cascade.append(("openverse", search_openverse))
    cascade.append(("wikimedia", search_wikimedia))
    cascade.append(("local_ai", _local_ai_hook))
    return cascade


def fetch_for_brief(
    brief: Dict[str, Any],
    goal: str,
    site_dir: str,
    searcher: Optional[Callable[..., List[Dict[str, Any]]]] = None,
    downloader: Optional[Callable[..., Optional[bytes]]] = None,
) -> Dict[str, Any]:
    """Brif uchun fotolar to'plami. Xato bo'lsa `ok: False` (sayt yiqilmaydi).

    Provayder kaskadi: Pexels -> Unsplash -> Openverse -> Wikimedia Commons
    -> lokal AI hook -> halol SVG fallback (`fallback_art: True`).
    `searcher` in'ektsiya qilinsa — faqat u ishlatiladi (provider=openverse).
    """
    if os.environ.get("CONDUIT_SITE_IMAGES", "web").lower() == "code":
        return {"ok": False, "provider": "code", "reason": "CONDUIT_SITE_IMAGES=code", "fallback_art": True}

    fetch = downloader or _download
    queries = build_queries(brief, goal)
    alt_pool: List[str] = []
    if searcher is None:
        try:
            import site_archetypes  # noqa: PLC0415
            arch_key = str(brief.get("archetype") or "")
            raw_pool = site_archetypes.ARCHETYPE_PHOTOS.get(arch_key) or []
            alt_pool = [str(item) for item in raw_pool if item]
        except Exception:  # noqa: BLE001 - pool bo'lmasa faqat asosiy so'rovlar
            alt_pool = []
    photos_dir = os.path.join(site_dir, "assets", "photos")
    cascade: List[Tuple[str, Callable[..., List[Dict[str, Any]]]]] = (
        [("openverse", searcher)] if searcher is not None else _provider_cascade()
    )
    dead: set = set()
    used_provider = ""

    chosen: Dict[str, Dict[str, Any]] = {}
    used_urls: set = set()
    used_hashes: set = set()
    credits: List[Dict[str, str]] = []

    def gather(query: str) -> List[Dict[str, Any]]:
        nonlocal used_provider
        for provider_name, provider in cascade:
            if provider_name in dead:
                continue
            try:
                results = provider(query, 3) or []
            except Exception as exc:  # noqa: BLE001 - tarmoq/API xatosi
                LOGGER.warning("Qidiruv ishlamadi [%s] (%s): %s", provider_name, query[:50], exc)
                if provider_name == "openverse":
                    dead.add(provider_name)  # 429 limit qayta urinishdan saqlaydi
                results = []
            if results:
                used_provider = used_provider or provider_name
                return results
        return []

    for key, query in queries.items():
        attempts: List[str] = [query]
        if alt_pool:
            extras = [item for item in alt_pool if item not in queries.values() and item != query]
            attempts.extend(extras[:5])
        results = []
        for attempt in attempts:
            results = gather(attempt)
            if results:
                break
        if not results:
            continue
        for item in results or []:
            if item.get("image_url") in used_urls:
                continue
            # Defense-in-depth: qidiruv qatlami filtrini takrorlaymiz (NC/ND rad).
            license_name = str(item.get("license") or "").lower()
            if license_name not in SAFE_LICENSES and license_name not in ("pexels", "unsplash", "generated"):
                continue
            data = None
            try:
                if str(item.get("image_url") or "").startswith("file://"):
                    local_path = item["image_url"][7:]
                    with open(local_path, "rb") as handle:
                        data = handle.read(MAX_BYTES + 1)
                else:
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
    hero = chosen.get("hero", {}).get("file", "")
    if not works and not cta and not hero:
        return {
            "ok": False,
            "provider": used_provider or "openverse",
            "reason": "mos foto topilmadi",
            "fallback_art": True,
        }

    os.makedirs(photos_dir, exist_ok=True)
    with open(os.path.join(photos_dir, "CREDITS.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(credits, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    return {
        "ok": True,
        "provider": used_provider or "openverse",
        "fallback_art": False,
        "hero": hero,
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
