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
    """Standart ombor: `<backend>/static/sites`."""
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
