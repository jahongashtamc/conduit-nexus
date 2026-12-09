"""3D sayt rejimi: aniqlash, WebGL sahna, fallback va o'lchangan sifat.

Nega kerak: foydalanuvchi "3D sayt" so'rasa sayt oddiy bo'lib chiqardi —
3D faqat marketing so'zi edi. Bu testlar 3D ning haqiqiy ekanini qulflaydi:
canvas markup, WebGL skript, fallback, reduced-motion va sifat bayrog'i.
"""

import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import site_builder

GOAL_3D = "Kapitan Coffee uchun 3D sayt: kofe va nonushta, narxlar va FAQ"
GOAL_PLAIN = "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar"


def test_three_intent_detected():
    assert site_builder._detect_three("3D sayt yasa") is True
    assert site_builder._detect_three("uch o'lchamli sahna kerak") is True
    assert site_builder._detect_three("WebGL bilan hero") is True
    assert site_builder._detect_three("3-d rejimda ko'rsat") is True


def test_three_words_do_not_match_inside_other_words():
    # "gen3d", "3-daraja" kabi tasodifiy mosliklar 3D rejimni yoqmasligi shart.
    assert site_builder._detect_three("gen3d kompaniyasi uchun sayt") is False
    assert site_builder._detect_three("3-daraja xizmatlar sahifasi") is False
    assert site_builder._detect_three(GOAL_PLAIN) is False


def test_three_d_switches_to_immersive_layout():
    brief = site_builder.parse_site_brief(GOAL_3D)
    assert brief["three_d"] is True
    assert brief["layout"] == "immersive"
    plain = site_builder.parse_site_brief(GOAL_PLAIN)
    assert plain["three_d"] is False
    assert plain["layout"] == "classic"


def test_scene_assets_only_for_3d():
    files_3d = site_builder.build_site_files(site_builder.parse_site_brief(GOAL_3D))
    assert "assets/scene3d.js" in files_3d
    assert 'class="scene3d"' in files_3d["index.html"]
    assert "assets/scene3d.js" in files_3d["index.html"]
    assert "hero hero--immersive" in files_3d["index.html"]

    files_plain = site_builder.build_site_files(site_builder.parse_site_brief(GOAL_PLAIN))
    assert "assets/scene3d.js" not in files_plain
    assert 'class="scene3d"' not in files_plain["index.html"]
    assert "hero--immersive" not in files_plain["index.html"]


def test_scene_has_no_external_library():
    files = site_builder.build_site_files(site_builder.parse_site_brief(GOAL_3D))
    source = files["index.html"] + files["assets/scene3d.js"]
    for needle in ("three.min.js", "cdn.", "unpkg", "jsdelivr", "https://threejs"):
        assert needle not in source.lower()


def test_scene_implements_fallback_and_accessibility():
    script = site_builder.SCENE3D_JS
    assert "getContext('webgl'" in script
    assert "scene-fallback" in script
    assert "prefers-reduced-motion" in script
    assert "IntersectionObserver" in script
    assert "visibilitychange" in script
    assert "devicePixelRatio" in script


def test_quality_reports_three_d_state():
    brief = site_builder.parse_site_brief(GOAL_3D)
    files = site_builder.build_site_files(brief)
    quality = site_builder.site_quality(brief, files)
    assert quality["three_d"] == {"requested": True, "canvas": True, "script": True}
    assert quality["warnings"] == []

    plain_brief = site_builder.parse_site_brief(GOAL_PLAIN)
    plain_files = site_builder.build_site_files(plain_brief)
    plain_quality = site_builder.site_quality(plain_brief, plain_files)
    assert plain_quality["three_d"] == {"requested": False, "canvas": False, "script": False}
    assert plain_quality["warnings"] == []


def test_quality_warns_when_canvas_missing():
    brief = site_builder.parse_site_brief(GOAL_3D)
    files = site_builder.build_site_files(brief)
    broken = dict(files)
    broken["index.html"] = files["index.html"].replace('class="scene3d"', 'class="scene-missing"')
    quality = site_builder.site_quality(brief, broken)
    assert quality["three_d"]["canvas"] is False
    assert any("canvas yo'q" in warning for warning in quality["warnings"])


def test_design_spec_and_site_json_document_3d_layer():
    brief = site_builder.parse_site_brief(GOAL_3D)
    files = site_builder.build_site_files(brief)
    assert "## 8. 3D qatlam" in files["design-spec.md"]
    meta = json.loads(files["site.json"])
    assert meta["three_d"] is True
    assert meta["layout"] == "immersive"
