"""Foto qatlami: Openverse qidiruvi, yuklash, litsenziya va fallback (64-bo'lim).

Testlar TARMOQQA CHIQMAYDI: qidiruvchi va yuklovchi funksiyalar in'ektsiya
qilinadi (conftest `CONDUIT_SITE_IMAGES=code` ham qo'yadi).
"""
from __future__ import annotations

import io
import json
import os

from PIL import Image

import site_builder
import site_images


def _jpeg(width: int = 900, height: int = 600, tone: int = 0) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), (30 + tone % 160, 90, 160)).save(buf, "JPEG")
    return buf.getvalue()


def _hit(url: str, license_name: str = "by-sa") -> dict:
    return {
        "title": "Coffee shop interior",
        "creator": "Test Author",
        "license": license_name,
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source": "https://example.org/source",
        "image_url": url,
        "width": 1200,
        "height": 800,
    }


def _brief() -> dict:
    return site_builder.parse_site_brief(
        "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar"
    )


def test_queries_follow_niche_and_showcase_titles():
    brief = _brief()
    queries = site_images.build_queries(brief, "Kapitan Coffee uchun sayt: kofe")
    # 65-bo'lim: so'rovlar soha uchun tayyor inglizcha to'plamdan olinadi —
    # o'zbekcha karta sarlavhasi API'ga yuborilmaydi (tasodifiy foto kelardi).
    # 92.6: karta nomidagi kalit so'zga mos `TITLE_HINTS` so'rovi ham qonuniy.
    allowed = set(site_images.NICHE_PHOTOS["restaurant"]) | {
        query for _key, query in site_images.TITLE_HINTS
    }
    assert queries["cta"] in site_images.NICHE_PHOTOS["restaurant"]
    work_keys = [key for key in queries if key.startswith("work-")]
    assert len(work_keys) == len(brief["showcase"])
    for key in work_keys:
        assert queries[key] in allowed, key
    assert len(set(queries[key] for key in work_keys)) == len(work_keys)


def test_small_image_is_rejected(tmp_path):
    dest = str(tmp_path / "tiny.jpg")
    assert site_images.save_photo(_jpeg(300, 300), dest) is False
    assert not os.path.exists(dest)


def test_fetch_writes_photos_and_credits(tmp_path, monkeypatch):
    monkeypatch.delenv("CONDUIT_SITE_IMAGES", raising=False)
    calls = {"n": 0}

    def searcher(query, count=3):
        calls["n"] += 1
        return [_hit(f"https://img.example/{calls['n']}.jpg")]

    result = site_images.fetch_for_brief(
        _brief(), "Kapitan Coffee uchun sayt", str(tmp_path),
        searcher=searcher, downloader=lambda url: _jpeg(tone=sum(url.encode())),
    )

    assert result["ok"] is True and result["provider"] == "openverse"
    assert result["cta"].endswith(".jpg")
    assert result["works"], result
    for rel in result["files"]:
        assert os.path.exists(os.path.join(str(tmp_path), rel)), rel
    credits = json.load(open(os.path.join(str(tmp_path), "assets", "photos", "CREDITS.json"), encoding="utf-8"))
    assert credits and credits[0]["license"] == "by-sa"
    assert credits[0]["creator"] == "Test Author"


def test_unsafe_license_is_skipped(tmp_path, monkeypatch):
    monkeypatch.delenv("CONDUIT_SITE_IMAGES", raising=False)
    result = site_images.fetch_for_brief(
        _brief(), "Kapitan Coffee", str(tmp_path),
        searcher=lambda query, count=3: [_hit("https://img.example/nc.jpg", "by-nc")],
        downloader=lambda url: _jpeg(),
    )
    assert result["ok"] is False
    assert not os.path.exists(os.path.join(str(tmp_path), "assets", "photos", "cta.jpg"))


def test_no_results_is_graceful(tmp_path, monkeypatch):
    monkeypatch.delenv("CONDUIT_SITE_IMAGES", raising=False)
    result = site_images.fetch_for_brief(
        _brief(), "x", str(tmp_path), searcher=lambda query, count=3: [], downloader=lambda url: None
    )
    assert result["ok"] is False and "reason" in result


def test_code_mode_disables_network(tmp_path, monkeypatch):
    monkeypatch.setenv("CONDUIT_SITE_IMAGES", "code")

    def boom(query, count=3):
        raise AssertionError("tarmoqqa chiqmasligi kerak")

    result = site_images.fetch_for_brief(_brief(), "x", str(tmp_path), searcher=boom, downloader=boom)
    assert result["ok"] is False and result["provider"] == "code"


def test_site_html_uses_photos_and_credits(tmp_path):
    brief = _brief()
    photos = {
        "ok": True,
        "cta": "assets/photos/cta.jpg",
        "works": ["assets/photos/work-1.jpg", "assets/photos/work-2.jpg"],
        "credits": [{"title": "Coffee shop", "creator": "Test Author", "license": "by-sa", "file": "assets/photos/cta.jpg"}],
    }
    files = site_builder.build_site_files(brief, photos=photos)
    html = files["index.html"]
    assert 'src="assets/photos/work-1.jpg"' in html
    assert 'src="assets/photos/cta.jpg"' in html
    assert 'class="photo-credits' in html and "Rasmlar:" in html
    quality = site_builder.site_quality(brief, files)
    assert quality["images"]["provider"] == "web"
    assert quality["images"]["photos"] >= 1
    assert quality["images"]["credits"] is True
    assert not any("Rasm" in warning for warning in quality["warnings"]), quality["warnings"]


def test_write_site_without_images_falls_back_to_code(tmp_path):
    result = site_builder.write_site(
        "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar",
        str(tmp_path / "site"), fetch_images=False,
    )
    assert result["images_source"] == "code"
    assert result["quality"]["images"]["provider"] == "code"
    assert "assets/art/hero.svg" in "\n".join(result["files"])

def test_reveal_hides_content_only_after_js_ready():
    """64-bo'lim: JS o'lgan/chop etishda bo'limlar ko'rinib turishi shart."""
    files = site_builder.build_site_files(
        site_builder.parse_site_brief("Kapitan Coffee uchun sayt: kofe va nonushta")
    )
    css = files["assets/styles.css"]
    js = files["assets/scene3d.js"]
    assert "html[data-reveal-ready] .reveal {" in css
    assert "\n.reveal {\n  opacity: 0;" not in css  # faqat gating ostida yashiriladi
    assert "dataset.revealReady" in js
    assert "static=1" in js


def test_cta_scrim_keeps_text_readable():
    """CTA fotosi ustida fon rangidan boshlanadigan qatlam bo'lishi kerak."""
    files = site_builder.build_site_files(
        site_builder.parse_site_brief("Kapitan Coffee uchun sayt: kofe va nonushta")
    )
    css = files["assets/styles.css"]
    assert ".cta::after" in css
    block = css.split(".cta::after", 1)[1][:600]
    assert "linear-gradient" in block
    assert "var(--surface)" in block


def test_preview_shot_scrolls_through_page():
    """Preview skrinshoti lazy rasmlar uchun sahifani aylanib chiqishi kerak."""
    import tools

    assert "scrollTo" in tools.SITE_PREVIEW_JS
    assert "fullPage: true" in tools.SITE_PREVIEW_JS
    assert "waitForTimeout" in tools.SITE_PREVIEW_JS
