"""three.js sahna qatlami (77-bo'lim) oflayn testlari."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import site_builder

GOAL = "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar, yetkazib berish"


def _files(goal: str = GOAL):
    brief = site_builder.parse_site_brief(goal)
    return brief, site_builder.build_site_files(brief)


def test_three_assets_are_bundled():
    _, files = _files()
    assert "assets/vendor/three.min.js" in files
    assert "assets/scene3d_three.js" in files
    assert len(files["assets/vendor/three.min.js"]) > 400_000
    assert "THREE" in files["assets/scene3d_three.js"]


def test_three_loads_before_scene_and_scene_before_legacy():
    _, files = _files()
    html = files["index.html"]
    three = html.index("assets/vendor/three.min.js")
    scene = html.index("assets/scene3d_three.js")
    legacy = html.index("assets/scene3d.js")
    assert three < scene < legacy


def test_variant_is_one_of_three_and_matches_canvas():
    variants = set()
    for goal in (
        GOAL,
        "Nexus Studio uchun AI agentlar studiyasi sayti",
        "Sardor Barber uchun sartaroshxona sayti: soch, soqol",
        "Bahor gullar do'koni uchun sayt: buketlar",
        "FitPro fitness klubi uchun sayt: mashg'ulotlar",
    ):
        brief, files = _files(goal)
        variant = brief["three_variant"]
        assert variant in ("particles", "city", "knot", "model")
        assert f'data-variant="{variant}"' in files["index.html"]
        variants.add(variant)
    assert len(variants) >= 2, variants


def test_legacy_scene_skips_when_three_is_active():
    files = site_builder.build_site_files(site_builder.parse_site_brief(GOAL))
    legacy = files["assets/scene3d.js"]
    assert "canvas.dataset.three === '1'" in legacy
    assert "return; }" in legacy or "return;" in legacy


def test_no_cdn_reference_in_pages():
    _, files = _files()
    assert "cdn.jsdelivr.net" not in files["index.html"]
    assert "cdn.jsdelivr.net" not in files["assets/scene3d_three.js"]


def test_quality_reports_three_layer():
    brief, files = _files()
    quality = site_builder.site_quality(brief, files)
    info = quality["three"]
    assert info["vendor"] is True and info["scene"] is True and info["linked"] is True
    assert info["variant"] == brief["three_variant"]


def test_scene_can_show_library_model():
    """84-bo'lim: hero sahnasi kutubxonadagi GLB modelni ko'rsata oladi."""
    brief = site_builder.parse_site_brief("Kapitan Coffee uchun sayt: kofe va nonushta")
    files = site_builder.build_site_files(brief)
    js = files["assets/scene3d_three.js"]
    assert "/api/models?limit=" in js
    assert "glbToMesh" in js
    assert "dataset.model" in js
