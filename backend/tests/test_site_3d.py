"""Super sayt rejimi: standart 3D, opt-out, WebGL sahna, fallback va sifat.

Nega kerak: avval 3D faqat "3D" so'zi yozilganda yoqilardi va foydalanuvchi
"oddiy sayt" olardi. 60-bo'limdan boshlab standart — super sayt (3D sahna +
scroll-reveal); 3D faqat aniq opt-out so'zida o'chadi. Bu testlar shu
shartnomani qulflaydi.
"""

import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import site_builder

GOAL_SUPER = "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar"
GOAL_3D = "Kapitan Coffee uchun 3D sayt: kofe va nonushta, narxlar va FAQ"
GOAL_PLAIN = "Oddiy sayt: Kapitan Coffee uchun kofe va nonushta, narxlar"


def test_three_intent_detected():
    assert site_builder._detect_three("3D sayt yasa") is True
    assert site_builder._detect_three("uch o'lchamli sahna kerak") is True
    assert site_builder._detect_three("WebGL bilan hero") is True
    assert site_builder._detect_three("3-d rejimda ko'rsat") is True


def test_three_words_do_not_match_inside_other_words():
    # "gen3d", "3-daraja" kabi tasodifiy mosliklar 3D rejimni yoqmasligi shart.
    assert site_builder._detect_three("gen3d kompaniyasi uchun sayt") is False
    assert site_builder._detect_three("3-daraja xizmatlar sahifasi") is False
    assert site_builder._detect_three(GOAL_SUPER) is False


def test_plain_opt_out_phrases():
    assert site_builder._detect_plain("oddiy sayt kerak") is True
    assert site_builder._detect_plain("sodda sayt: gul dokoni") is True
    assert site_builder._detect_plain("3dsiz variant") is True
    assert site_builder._detect_plain(GOAL_SUPER) is False
    assert site_builder._detect_plain(GOAL_3D) is False


def test_default_is_super_and_plain_is_opt_out():
    # Standart: 3D so'zi yozilmagan bo'lsa ham super sayt.
    brief = site_builder.parse_site_brief(GOAL_SUPER)
    assert brief["three_d"] is True
    assert brief["premium"] is True
    assert brief["three_d_source"] == "default"
    assert brief["layout"] == "immersive"

    requested = site_builder.parse_site_brief(GOAL_3D)
    assert requested["three_d"] is True
    assert requested["three_d_source"] == "requested"

    plain = site_builder.parse_site_brief(GOAL_PLAIN)
    assert plain["three_d"] is False
    assert plain["premium"] is False
    assert plain["three_d_source"] == "plain"
    assert plain["layout"] == "classic"


def test_scene_assets_only_for_super():
    files_super = site_builder.build_site_files(site_builder.parse_site_brief(GOAL_SUPER))
    assert "assets/scene3d.js" in files_super
    assert 'class="scene3d"' in files_super["index.html"]
    assert "assets/scene3d.js" in files_super["index.html"]
    assert "hero hero--immersive" in files_super["index.html"]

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


def test_scene_has_extra_premium_layers():
    script = site_builder.SCENE3D_JS
    # 60-bo'lim: orbital halqa, yulduz maydoni, scroll dolly, reveal.
    assert "buildRing" in script and "gl.LINE_LOOP" in script
    assert "buildStars" in script and "gl.POINTS" in script
    assert "uDpr" in script
    assert "scrollY" in script
    assert "initReveal" in script and ".reveal" in script


def test_quality_reports_super_state():
    brief = site_builder.parse_site_brief(GOAL_SUPER)
    files = site_builder.build_site_files(brief)
    quality = site_builder.site_quality(brief, files)
    assert quality["premium"] is True
    three = quality["three_d"]
    assert three["requested"] is True
    assert three["canvas"] is True
    assert three["script"] is True
    assert three["premium"] is True
    assert three["source"] == "default"
    assert three["reveal"] is True
    assert "orbit_ring" in three["layers"] and "starfield" in three["layers"]
    assert quality["warnings"] == []

    plain_brief = site_builder.parse_site_brief(GOAL_PLAIN)
    plain_files = site_builder.build_site_files(plain_brief)
    plain_quality = site_builder.site_quality(plain_brief, plain_files)
    assert plain_quality["premium"] is False
    assert plain_quality["three_d"]["requested"] is False
    assert plain_quality["three_d"]["canvas"] is False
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
    assert meta["premium"] is True
    assert meta["layout"] == "immersive"
