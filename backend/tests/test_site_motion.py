"""68-bo'lim: animatsiya qatlami — savdolangan anime.js + motion.js.

Sayt tashqi CDN'ga murojaat qilmasligi, skript tartibi to'g'ri bo'lishi va
`prefers-reduced-motion` hurmat qilinishi shu testlarda qulflanadi.
"""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import site_builder  # noqa: E402

GOAL = "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar"


def _files(goal: str = GOAL):
    return site_builder.build_site_files(site_builder.parse_site_brief(goal))


def test_vendor_anime_and_motion_are_bundled():
    files = _files()
    assert "assets/vendor/anime.min.js" in files
    assert "assets/motion.js" in files
    assert files["assets/vendor/anime.min.js"].lstrip().startswith("/*")
    assert len(files["assets/vendor/anime.min.js"]) > 5000


def test_scripts_load_offline_in_order():
    html = _files()["index.html"]
    anime_at = html.find("assets/vendor/anime.min.js")
    motion_at = html.find("assets/motion.js")
    scene_at = html.find("assets/scene3d.js")
    assert anime_at != -1 and motion_at != -1
    assert anime_at < motion_at, "anime.js motion.js dan oldin yuklanishi kerak"
    assert scene_at == -1 or motion_at < scene_at
    assert "http://" not in html.split("assets/vendor/anime.min.js")[0][-160:]
    assert "cdn." not in html.lower()


def test_motion_layer_is_guarded_and_respects_reduced_motion():
    motion = _files()["assets/motion.js"]
    assert "window.anime" in motion
    assert "prefers-reduced-motion" in motion
    assert "static=1" in motion
    assert "anime.stagger" in motion


def test_quality_reports_motion_layer():
    files = _files()
    quality = site_builder.site_quality(site_builder.parse_site_brief(GOAL), files)
    motion = quality["motion"]
    assert motion["vendor"] and motion["script"] and motion["linked"]
    assert motion["guarded"] and motion["reduced_motion"]
    assert not any("Animatsiya qatlami" in w for w in quality["warnings"])


def test_missing_vendor_is_reported(monkeypatch):
    original = site_builder._bundled_asset
    monkeypatch.setattr(
        site_builder,
        "_bundled_asset",
        lambda rel: "" if "vendor" in rel.replace("\\", "/") else original(rel),
    )
    files = _files()
    assert "assets/vendor/anime.min.js" not in files
    quality = site_builder.site_quality(site_builder.parse_site_brief(GOAL), files)
    assert quality["motion"]["vendor"] is False
    assert any("Animatsiya qatlami" in w for w in quality["warnings"])
