"""Publikatsiya qilingan saytlar ombori (`static/sites`).

Sayt generatori har bir saytni `static/sites/<slug>/` ga yozadi; bu modul
o'sha papkalarni ro'yxatlaydi, bittasini o'qiydi/o'chiradi va yangi sayt
generatsiya qiladi. Alohida baza yo'q — `site.json` yagona manba, shuning
uchun disk bilan holat hech qachon ajralib ketmaydi.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
from typing import Any, Dict, List, Optional

LOGGER = logging.getLogger("site_store")

# Slug ham papka nomi, ham URL bo'lagi: faqat kichik harf, raqam va `-`.
# Bu path traversal (`../`) va Windows'da taqiqlangan belgilarni bir zarbada yopadi.
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
PREVIEW_PREFIX = "site_"


def default_root() -> str:
    """Standart ombor: `CONDUIT_SITES_ROOT`, aks holda `<backend>/static/sites`.

    Env override testlar (va CI) uchun: repo-guard test yugurishida repo fayllari
    o'zgarmasligini talab qiladi, shuning uchun ombor vaqtinchalik papkaga ko'chiriladi.
    """
    override = os.environ.get("CONDUIT_SITES_ROOT")
    if override:
        return override
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "static", "sites")


def _check_slug(slug: str) -> str:
    value = (slug or "").strip().lower()
    if not SLUG_RE.match(value):
        raise ValueError(f"Noto'g'ri sayt slug: {slug!r}")
    return value


def _preview_path(slug: str) -> str:
    """Preview PNG yo'li: `static/screenshots/site_<slug>.png`."""
    static_dir = os.path.dirname(default_root())
    return os.path.join(static_dir, "screenshots", f"{PREVIEW_PREFIX}{slug}.png")


def _read_meta(site_dir: str) -> Dict[str, Any]:
    meta_path = os.path.join(site_dir, "site.json")
    try:
        with open(meta_path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _list_files(site_dir: str) -> List[str]:
    files: List[str] = []
    for dirpath, _dirnames, filenames in os.walk(site_dir):
        for name in filenames:
            rel = os.path.relpath(os.path.join(dirpath, name), site_dir).replace("\\", "/")
            files.append(rel)
    files.sort()
    return files


def _summarize(site_dir: str, slug: str) -> Dict[str, Any]:
    meta = _read_meta(site_dir)
    files = _list_files(site_dir)
    preview_exists = os.path.exists(_preview_path(slug))
    return {
        "slug": slug,
        "brand": meta.get("brand") or slug,
        "label": meta.get("label", ""),
        "niche": meta.get("niche", ""),
        "layout": meta.get("layout", "classic"),
        "three_d": bool(meta.get("three_d")),
        # 60-bo'lim: premium = super sayt; manba: default/requested/plain.
        "premium": bool(meta.get("premium", meta.get("three_d"))),
        "three_d_source": meta.get("three_d_source", ""),
        "goal": meta.get("goal", ""),
        "created_at": meta.get("created_at", ""),
        "url": f"/static/sites/{slug}/index.html",
        "preview_url": f"/static/screenshots/{PREVIEW_PREFIX}{slug}.png" if preview_exists else "",
        "file_count": len(files),
        "files": files,
    }


def list_sites(root: Optional[str] = None) -> List[Dict[str, Any]]:
    """Barcha publikatsiya qilingan saytlar (yangidan eskiga)."""
    base = root or default_root()
    if not os.path.isdir(base):
        return []
    sites: List[Dict[str, Any]] = []
    for entry in os.scandir(base):
        if not entry.is_dir() or not SLUG_RE.match(entry.name):
            continue
        if not os.path.exists(os.path.join(entry.path, "index.html")):
            continue
        sites.append(_summarize(entry.path, entry.name))
    sites.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return sites


def get_site(slug: str, root: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Bitta sayt haqida ma'lumot; topilmasa `None`."""
    value = _check_slug(slug)
    site_dir = os.path.join(root or default_root(), value)
    if not os.path.exists(os.path.join(site_dir, "index.html")):
        return None
    return _summarize(site_dir, value)


def delete_site(slug: str, root: Optional[str] = None) -> bool:
    """Sayt papkasini o'chiradi (preview PNG bilan birga)."""
    value = _check_slug(slug)
    site_dir = os.path.join(root or default_root(), value)
    if not os.path.isdir(site_dir):
        return False
    shutil.rmtree(site_dir)
    preview = _preview_path(value)
    try:
        if os.path.exists(preview):
            os.remove(preview)
    except OSError as exc:
        # Preview o'chmasa sayt baribir o'chgan: bu xato emas, faqat ortiqcha fayl.
        LOGGER.warning("Sayt preview fayli o'chmadi (%s): %s", preview, exc)
    return True


def generate_site(
    goal: str,
    root: Optional[str] = None,
    agent: str = "designer",
    measure: bool = False,
) -> Dict[str, Any]:
    """Talabdan sayt yaratadi va `static/sites/<slug>/` ga yozadi.

    `measure=True` bo'lsa brauzer (Playwright) orqali gorizontal toshib
    ketish, JS xatolari va 3D FPS o'lchanadi; preview PNG ham olinadi.
    Brauzer bo'lmasa sayt baribir yaratiladi — o'lchov `skipped` bo'ladi.
    """
    text = (goal or "").strip()
    if not text:
        raise ValueError("Sayt talabi bo'sh")

    import site_builder  # og'ir modul: faqat kerak bo'lganda yuklanadi

    slug = site_builder.slug_for(text)
    target = os.path.join(root or default_root(), slug)
    # 62-bo'lim 2-bosqich: LLM matni (muvaffaqiyatsiz bo'lsa shablon qoladi).
    llm_copy = os.environ.get("CONDUIT_SITE_COPY", "1") != "0"
    # 64-bo'lim: fotolar internetdan; topilmasa kod SVG ishlatiladi.
    fetch_images = os.environ.get("CONDUIT_SITE_IMAGES", "web").lower() != "code"
    result = site_builder.write_site(
        text, target, agent, llm_copy=llm_copy, fetch_images=fetch_images, llm_spec=llm_copy
    )

    summary = _summarize(target, slug)
    summary["preview_url"] = ""
    payload: Dict[str, Any] = {
        "success": True,
        "slug": slug,
        "agent": agent,
        "written": True,
        "quality": result.get("quality", {}),
        "bytes": result.get("bytes", 0),
        "images_source": result.get("images_source", "code"),
        "photo_credits": result.get("photo_credits", 0),
        "copy_source": result.get("copy_source", "template"),
        **summary,
    }

    if not measure:
        payload["measure"] = {"skipped": True}
        return payload

    try:
        import tools  # noqa: PLC0415 - brauzer o'lchovi ixtiyoriy

        metrics = tools.measure_site_layout(result["index_path"])
        quality = payload.setdefault("quality", {})
        if metrics.get("success"):
            quality["overflow"] = metrics.get("overflow")
            quality["console_errors"] = metrics.get("errors", [])
            # 92.7: yarim bo'sh, chapga tiqilgan bo'limlar (kontent < 50%, markazda emas).
            quality["halfEmpty"] = metrics.get("halfEmpty", 0)
            if metrics.get("halfEmpty"):
                quality.setdefault("warnings", []).append(
                    f"Yarim bo'sh bo'limlar: {metrics['halfEmpty']} ta (kontent < 50% va markazda emas)"
                )
            quality.setdefault("three_d", {})["runtime"] = {
                "canvas": metrics.get("canvas3d", 0),
                "webgl": metrics.get("webgl", False),
                "fps": metrics.get("fps", 0),
                "frames": metrics.get("scene_frames", 0),
            }
        payload["measure"] = {
            "skipped": False,
            "success": bool(metrics.get("success")),
            "metrics": metrics,
        }

        preview = _preview_path(slug)
        os.makedirs(os.path.dirname(preview), exist_ok=True)
        file_url = "file:///" + os.path.abspath(result["index_path"]).replace("\\", "/")
        shot = tools.tool_screenshot(file_url, preview)
        if shot.get("success"):
            payload["preview_url"] = f"/static/screenshots/{PREVIEW_PREFIX}{slug}.png"
    except Exception as exc:  # noqa: BLE001 - o'lchov yiqilsa sayt baribir yaroqli
        payload["measure"] = {"skipped": False, "success": False, "error": f"{type(exc).__name__}: {exc}"[:200]}

    return payload


# ---------------------------------------------------------------- B2: spec
SPEC_FILE = "site-spec.json"


def _existing_photos(site_dir: str) -> dict:
    """Diskdagi fotolarni qayta ishlatish uchun `photos` dict (tarmoqsiz)."""
    photos_dir = os.path.join(site_dir, "assets", "photos")
    if not os.path.isdir(photos_dir):
        return {"ok": False}
    works = sorted(
        f"assets/photos/{name}"
        for name in os.listdir(photos_dir)
        if name.startswith("work-") and name.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
    )
    cta = ""
    for name in ("cta.jpg", "cta.jpeg", "cta.png", "cta.webp"):
        if os.path.exists(os.path.join(photos_dir, name)):
            cta = f"assets/photos/{name}"
            break
    credits = []
    credits_path = os.path.join(photos_dir, "CREDITS.json")
    if os.path.exists(credits_path):
        try:
            with open(credits_path, encoding="utf-8") as handle:
                loaded = json.load(handle)
            if isinstance(loaded, list):
                credits = loaded
        except (OSError, json.JSONDecodeError) as exc:
            LOGGER.warning("CREDITS.json o'qilmadi: %s: %s", type(exc).__name__, exc)
    if not works and not cta:
        return {"ok": False}
    return {
        "ok": True,
        "provider": "web",
        "works": works,
        "cta": cta,
        "credits": credits,
        "files": works + ([cta] if cta else []) + ["assets/photos/CREDITS.json"],
    }


def read_spec(slug: str, root: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Saytning tahrirlanadigan spetsifikatsiyasi (bloklar + matn)."""
    value = _check_slug(slug)
    site_dir = os.path.join(root or default_root(), value)
    meta = _read_meta(site_dir)
    if not meta:
        return None
    spec_path = os.path.join(site_dir, SPEC_FILE)
    blocks = (meta.get("design_spec") or {}).get("blocks") or []
    density = (meta.get("design_spec") or {}).get("density") or "regular"
    if os.path.exists(spec_path):
        try:
            with open(spec_path, encoding="utf-8") as handle:
                saved = json.load(handle)
            blocks = saved.get("blocks") or blocks
            density = saved.get("density") or density
        except (OSError, json.JSONDecodeError) as exc:
            LOGGER.warning("site-spec.json o'qilmadi: %s: %s", type(exc).__name__, exc)
    return {
        "slug": value,
        "blocks": blocks,
        "density": density,
        "copy": {
            "brand": meta.get("brand", ""),
            "label": meta.get("label", ""),
            "headline": meta.get("headline", ""),
            "subhead": meta.get("subhead", ""),
        },
    }


def save_spec(
    slug: str,
    spec: Dict[str, Any],
    root: Optional[str] = None,
    logo_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Specni saqlaydi va saytni qayta yig'adi (fotosuratlarni saqlab qoladi).

    `logo_path` berilsa brend logotipi ham yangilanadi (86.4: studio'dan yuklash).
    """
    import site_builder  # noqa: PLC0415
    import site_spec  # noqa: PLC0415

    value = _check_slug(slug)
    site_dir = os.path.join(root or default_root(), value)
    meta = _read_meta(site_dir)
    if not meta:
        raise ValueError("Sayt topilmadi")
    goal = str(meta.get("goal") or "").strip()
    if not goal:
        raise ValueError("Sayt tavsifi (goal) topilmadi")
    payload = spec if isinstance(spec, dict) else {}
    existing = meta.get("design_spec") if isinstance(meta.get("design_spec"), dict) else {}
    candidate = {
        "blocks": payload.get("blocks"),
        "theme": {"density": payload.get("density")},
        # Flagship v2: tahrirda arxetip/sahna/modul maydonlari saqlanadi.
        "archetype": existing.get("archetype", ""),
        "palette_mood": existing.get("palette_mood", ""),
        "band_rhythm": existing.get("band_rhythm", "alternate"),
        "font_pair": existing.get("font_pair", []),
        "scene_3d": existing.get("scene_3d", ""),
        "interactive_modules": existing.get("interactive_modules", []),
    }
    chosen = site_spec.validate_spec(candidate)
    if not chosen:
        raise ValueError("Spetsifikatsiya noto'g'ri: hero birinchi, cta bor, 4-11 blok kerak")
    copy = payload.get("copy") if isinstance(payload.get("copy"), dict) else {}
    kept = _existing_photos(site_dir)
    result = site_builder.write_site(
        goal,
        site_dir,
        meta.get("agent", "designer"),
        llm_copy=False,
        fetch_images=False,
        design_spec=chosen,
        copy_overrides=copy,
        prebuilt_photos=kept,
        logo_path=logo_path,
    )
    with open(os.path.join(site_dir, SPEC_FILE), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(
            {"blocks": chosen["blocks"], "density": chosen["theme"]["density"], "copy": copy},
            handle,
            ensure_ascii=False,
            indent=2,
        )
    return {
        "success": True,
        "slug": value,
        "spec": read_spec(value, root),
        "quality": result.get("quality", {}),
        "photos_kept": bool(kept.get("ok")),
    }
