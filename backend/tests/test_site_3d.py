"""Super sayt rejimi: standart 3D, opt-out, WebGL sahna, fallback va sifat.

Nega kerak: avval 3D faqat "3D" so'zi yozilganda yoqilardi va foydalanuvchi
"oddiy sayt" olardi. 60-bo'limdan boshlab standart — super sayt (3D sahna +
scroll-reveal); 3D faqat aniq opt-out so'zida o'chadi. Bu testlar shu
shartnomani qulflaydi.
"""

import json
import os
import re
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
    assert 'class="scene3d scene3d--world"' in files_super["index.html"]
    assert "assets/scene3d.js" in files_super["index.html"]
    # 66-bo'lim: hero sinfida variant ham bor (hero--split/center/editorial/band).
    assert re.search(r'class="hero hero--[a-z]+ hero--immersive"', files_super["index.html"]), (
        "hero sinfida variant + immersive kutilgan"
    )

    files_plain = site_builder.build_site_files(site_builder.parse_site_brief(GOAL_PLAIN))
    assert "assets/scene3d.js" not in files_plain
    assert 'class="scene3d' not in files_plain["index.html"]
    assert "hero--immersive" not in files_plain["index.html"]


def test_scene_uses_only_vendored_library():
    """77-bo'lim: three.js repo ichida (assets/vendor), tashqi CDN yo'q."""
    files = site_builder.build_site_files(site_builder.parse_site_brief(GOAL_3D))
    html = files["index.html"].lower()
    assert "assets/vendor/three.min.js" in html
    assert "assets/vendor/three.min.js" in files
    for needle in ("cdn.", "unpkg", "jsdelivr", "https://threejs", "http://"):
        assert needle not in html, needle
    legacy = files["assets/scene3d.js"].lower()
    for needle in ("cdn.", "unpkg", "jsdelivr", "http://", "https://"):
        assert needle not in legacy, needle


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
    broken["index.html"] = files["index.html"].replace(
        'class="scene3d scene3d--world"', 'class="scene-missing"'
    )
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

def test_world_canvas_covers_viewport_and_sits_outside_hero():
    """61-bo'lim: canvas body boshida, fixed va butun ekran."""
    files = site_builder.build_site_files(site_builder.parse_site_brief(GOAL_SUPER))
    html_text = files["index.html"]
    css = files["assets/styles.css"]
    body_index = html_text.index("<body")
    canvas_index = html_text.index('data-scene="world"')
    hero_index = html_text.index('class="hero')
    assert body_index < canvas_index < hero_index, "canvas body ichida, hero'dan oldin bo'lishi kerak"
    assert '.scene3d--world' in css
    world_block = css.split('.scene3d--world', 1)[1].split('}', 1)[0]
    assert 'position: fixed' in world_block
    # Viewportni to'liq qoplama: `inset: 0` (skrollbarsiz) yoki `100vw/100vh`.
    assert 'inset: 0' in world_block or ('100vw' in world_block and '100vh' in world_block)
    assert 'body.has-3d-world' in css and '--veil' in css


def test_world_scene_has_satellites_shards_and_camera_journey():
    script = site_builder.SCENE3D_JS
    assert 'satellites' in script and 'shards' in script
    assert 'mat4Scale' in script
    assert 'worldProgress' in script and 'scrollProgress' in script
    assert 'updateProgress' in script
    assert 'data-scene' in script


def test_quality_reports_world_mode_and_viewport():
    brief = site_builder.parse_site_brief(GOAL_SUPER)
    files = site_builder.build_site_files(brief)
    quality = site_builder.site_quality(brief, files)
    three_d = quality["three_d"]
    assert three_d["mode"] == "world"
    assert three_d["viewport_cover"] is True
    assert three_d["camera_journey"] is True
    assert "satellites" in three_d["layers"] and "shards" in three_d["layers"]
    assert quality["warnings"] == []


def test_quality_warns_when_world_is_not_fixed():
    brief = site_builder.parse_site_brief(GOAL_SUPER)
    files = site_builder.build_site_files(brief)
    broken = dict(files)
    broken["assets/styles.css"] = files["assets/styles.css"].replace(
        "position: fixed; inset: 0; z-index: 0;", "position: relative;"
    )
    quality = site_builder.site_quality(brief, broken)
    assert quality["three_d"]["viewport_cover"] is False
    assert any("viewportni qoplamaydi" in warning for warning in quality["warnings"])
