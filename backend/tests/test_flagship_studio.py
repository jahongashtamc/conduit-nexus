"""Flagship Studio v2 testlari: arxetiplar, modullar, xavfsizlik, 3D, media,
dizayn studiyasi, spec v2, kodgen fallback va vizual tanqid halqasi.
"""
from __future__ import annotations

import json
import os
import random
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import design_studio  # noqa: E402
import evidence_gate  # noqa: E402
import media_presets  # noqa: E402
import model_gen  # noqa: E402
import security_guard  # noqa: E402
import site_archetypes  # noqa: E402
import site_builder  # noqa: E402
import site_codegen  # noqa: E402
import site_copy  # noqa: E402
import site_modules  # noqa: E402
import site_qa  # noqa: E402
import site_spec  # noqa: E402
import visual_review  # noqa: E402

EXPECTED_ARCHETYPES = {
    "travel", "hardware_pc", "real_estate", "automotive", "restaurant_cafe",
    "ecommerce_fashion", "saas_ai", "agency_portfolio", "medical_beauty",
    "edtech_course", "fitness_sports", "event_conference", "fintech_banking",
    "logistics_industrial",
}


# ------------------------------------------------------------------ arxetiplar

def test_archetype_registry_has_14_complete_archetypes():
    assert EXPECTED_ARCHETYPES <= set(site_archetypes.ARCHETYPES)
    assert len(site_archetypes.ARCHETYPES) >= 14
    for key, arch in site_archetypes.ARCHETYPES.items():
        assert arch.get("theme"), key
        assert arch.get("copy") or arch.get("own_copy") is False, key
        assert arch.get("scene3d"), key
        assert arch.get("modules"), key
        assert arch.get("mood"), key
        assert key in site_archetypes.ARCHETYPE_PHOTOS, key
        assert len(site_archetypes.ARCHETYPE_PHOTOS[key]) >= 3, key


def test_archetype_themes_pass_wcag_contrast():
    for key in site_archetypes.ARCHETYPES:
        issues = site_archetypes.contrast_issues(key)
        assert issues == [], (key, issues)


def test_archetype_fonts_are_local_woff2_set():
    fonts_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")
    available = {name.split(".")[0].lower() for name in os.listdir(fonts_dir)} if os.path.isdir(fonts_dir) else set()
    for key, arch in site_archetypes.ARCHETYPES.items():
        display, body = arch["theme"]["fonts"]
        assert display.lower().replace(" ", "-") in available, (key, display)
        assert body.lower().replace(" ", "-") in available, (key, body)


@pytest.mark.parametrize("goal,expected", [
    ("Bali va Maldiv orollariga lyuks sayohat sayti kerak: turlar, bron qilish", "travel"),
    ("Gaming kompyuter va PC hardware do'koni: RTX vidokartalar, konfigurator", "hardware_pc"),
    ("Toshkentda turar-joy majmuasi uchun ko'chmas mulk sayti, ipoteka kalkulyatori", "real_estate"),
    ("Ayollar kiyimlari moda do'koni: kolleksiya, o'lcham, savat", "ecommerce_fashion"),
    ("AI analytics SaaS platforma uchun sayt: API, narxlar, terminal", "saas_ai"),
    ("Texnologiya konferensiyasi uchun tadbir sayti: chiptalar, spikerlar, jadval", "event_conference"),
    ("menga kafe uchun sayt yarat, menyu bilan", "restaurant_cafe"),
])
def test_detect_archetype_from_brief(goal, expected):
    assert site_archetypes.detect_archetype(goal) == expected


def test_token_schema_is_shared_design_contract():
    for key in ("travel", "hardware_pc", "ecommerce_fashion"):
        tokens = site_archetypes.token_schema(key)
        assert tokens["archetype"] == key
        assert tokens["mood"]
        assert tokens["typography"]
        assert tokens["radius"]
        assert tokens["colors"]["bg"].startswith("#")


# ------------------------------------------------------------------ matn trim

def test_smart_trim_never_breaks_word():
    trimmed = site_copy.smart_trim("Conduit Studio.exe ni yuklab olish uchun bosing", 28)
    assert len(trimmed) <= 28
    assert not trimmed.rstrip("…").split()[-1] == "o"
    assert "yuklab" in trimmed
    assert site_copy.smart_trim("Qisqa matn", 40) == "Qisqa matn"
    long_text = "Bu juda uzun sarlavha bolib kesilishi kerak boladi albatta"
    cut = site_copy.smart_trim(long_text, 24)
    assert len(cut) <= 24
    core = cut[:-1].rstrip() if cut.endswith("…") else cut
    assert core in long_text
    assert all(word in long_text.split() for word in core.split())
    # So'z o'rtasidan kesilmaydi: natija butun so'z bilan tugaydi.
    assert core.endswith(tuple(long_text.split()))


# ------------------------------------------------------------------ spec v2

def test_spec_v2_migrates_v1_and_roundtrips():
    assert site_spec.SPEC_VERSION == 2
    old = {"version": 1, "layout": "classic", "blocks": ["hero", "features", "pricing"], "density": "cozy"}
    migrated = site_spec.migrate_spec(old)
    assert migrated["version"] == 2
    assert migrated["blocks"] == old["blocks"]
    assert "archetype" in migrated and "interactive_modules" in migrated
    brief = site_builder.parse_site_brief(
        "Bali va Maldiv orollariga lyuks sayohat sayti kerak: turlar, bron qilish"
    )
    default = site_spec.default_spec(brief)
    assert default["version"] == 2
    assert default["archetype"] == "travel"
    assert default["scene_3d"] == "globe_routes"
    assert "trip_finder" in default["interactive_modules"]
    assert site_spec.validate_spec(default, brief) == default


# ------------------------------------------------------------------ modullar

def test_modules_are_safe_and_rendered_for_every_archetype():
    js = site_modules.MODULES_JS
    for forbidden in ("innerHTML", "eval(", "new Function", "document.write", "javascript:"):
        assert forbidden not in js, forbidden
    for key, arch in site_archetypes.ARCHETYPES.items():
        brief = {"archetype": key, "interactive_modules": arch["modules"]}
        rendered = site_modules.render_modules(brief)
        assert rendered["names"], key
        assert 'data-mod-card="' in rendered["html"]
        assert "onclick=" not in rendered["html"]


def test_modules_booking_cart_calc_have_real_hooks():
    travel = site_modules.render_modules({"archetype": "travel", "interactive_modules": ["booking_modal", "day_night_toggle"]})
    assert "data-modal-form" in travel["html"] and "data-confirm" in travel["html"]
    cart = site_modules.render_modules({"archetype": "ecommerce_fashion", "interactive_modules": ["cart_drawer", "wishlist"]})
    for hook in ("data-add-cart", "data-cart-drawer", "data-promo-form", "data-wish", "data-checkout"):
        assert hook in cart["html"], hook
    calc = site_modules.render_modules({"archetype": "real_estate", "interactive_modules": ["mortgage_calc"]})
    assert 'data-calc="mortgage_calc"' in calc["html"] and "data-calc-out" in calc["html"]
    unknown = site_modules.render_modules({"archetype": "travel", "interactive_modules": ["yoq_modul"]})
    assert unknown["html"] == ""


def test_site_builder_sets_flagship_fields_and_band_tokens():
    brief = site_builder.parse_site_brief(
        "Gaming kompyuter va PC hardware do'koni uchun sayt kerak: RTX vidokartalar, konfigurator"
    )
    assert brief["archetype"] == "hardware_pc"
    assert brief["band_rhythm"] == "alternate"
    assert brief["scene3d"] in ("product_rig_rgb", "particles")
    assert brief["band_tokens"].get("bg") and brief["band_tokens"].get("ink")


def test_write_site_offline_is_honest_and_warning_free(tmp_path):
    out = tmp_path / "site"
    result = site_builder.write_site(
        "Bali va Maldiv orollariga lyuks sayohat sayti kerak: turlar, bron qilish", str(out), fetch_images=False
    )
    assert (out / "index.html").is_file()
    assert result["archetype"] == "travel"
    assert result["quality"]["warnings"] == []
    meta = json.loads((out / "site.json").read_text(encoding="utf-8"))
    assert meta["fallback_art"] is True
    assert meta["archetype"] == "travel"
    assert meta["interactive_modules"]


# ------------------------------------------------------------------ xavfsizlik

def test_security_guard_flags_dangerous_patterns():
    files = {
        "index.html": (
            "<!doctype html><html><body><a href='javascript:alert(1)' onclick='x()'>x</a>"
            "<a target='_blank' href='https://example.com'>e</a>"
            "<img src='https://cdn.example.com/a.jpg'>"
            "<script>eval(userCode); new Function('return 1'); el.innerHTML = data; document.write(x);</script>"
            "</body></html>"
        ),
        "assets/app.js": "var token = 'sk-abcdefghijklmnopqrstuvwxyz123456';\n",
    }
    audit = security_guard.audit_web_files(files)
    rules = {item["rule"] for item in audit["issues"]}
    for expected in ("eval", "new_function", "innerHTML", "document_write",
                     "javascript_url", "inline_handler", "target_blank_rel", "hotlink", "secret_leak"):
        assert expected in rules, (expected, sorted(rules))


def test_security_guard_clean_site_passes():
    files = {
        "index.html": (
            "<!doctype html><html><body><a target='_blank' rel='noopener noreferrer' href='https://example.com'>x</a>"
            "<p data-x='1'>Toza matn</p><script src='assets/app.js'></script></body></html>"
        ),
        "assets/app.js": "var node = document.createElement('p'); node.textContent = 'ok'; document.body.appendChild(node);\n",
    }
    audit = security_guard.audit_web_files(files)
    assert audit["ok"] is True, audit


def test_truncated_cta_is_detected():
    bad = "<button class='btn'>Conduit Studio.exe ni yuklab o</button>"
    good = "<button class='btn'>Conduit Studio.exe ni yuklab olish</button>"
    assert security_guard.truncated_text_issues(bad)
    assert security_guard.truncated_text_issues(good) == []


def test_negative_static_gate_truncated_cta(tmp_path):
    filler = "".join(f"<p>Bo'lim {i} matni to'liq.</p>" for i in range(1, 9))
    index = tmp_path / "index.html"
    index.write_text(
        "<!doctype html><html><body><header><nav><a href='#x'>Bosh</a></nav></header><main>"
        "<h1>Sarlavha</h1>" + filler + "<a class='btn' href='#aloq'>Yuklab o</a></main></body></html>",
        encoding="utf-8",
    )
    static = site_qa.static_site_checks(str(tmp_path))
    assert any(item["rule"] == "truncated_cta" for item in static["issues"])
    gate = evidence_gate._validate_html_page(str(index))
    assert gate["valid"] is False
    assert any("kesilgan" in issue.lower() for issue in gate["issues"])


def test_negative_static_gate_duplicate_svg_claimed_real(tmp_path):
    art = tmp_path / "assets" / "art"
    art.mkdir(parents=True)
    (art / "hero.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")
    (tmp_path / "index.html").write_text(
        '<!doctype html><html><body><img src="assets/art/hero.svg" alt="a">'
        '<img src="assets/art/hero.svg" alt="b"><h1>X</h1></body></html>',
        encoding="utf-8",
    )
    (tmp_path / "site.json").write_text('{"fallback_art": false}', encoding="utf-8")
    static = site_qa.static_site_checks(str(tmp_path))
    rules = {item["rule"] for item in static["issues"]}
    assert "duplicate_image" in rules
    assert "svg_fallback_claimed_real" in rules


def test_negative_static_gate_eval_innerhtml(tmp_path):
    (tmp_path / "index.html").write_text(
        "<!doctype html><html><body><main><h1>X</h1><div id='o'></div></main>"
        "<script src='app.js'></script></body></html>",
        encoding="utf-8",
    )
    (tmp_path / "app.js").write_text(
        "document.getElementById('o').innerHTML = '<b>' + x + '</b>'; var r = eval(x);\n",
        encoding="utf-8",
    )
    static = site_qa.static_site_checks(str(tmp_path))
    rules = {item["rule"] for item in static["issues"]}
    assert {"eval", "innerHTML"} <= rules


@pytest.mark.skipif(not site_qa.node_probe_available(), reason="node playwright npm paketi yo'q")
def test_negative_probe_blank_canvas_fails(tmp_path):
    site = tmp_path / "blank"
    site.mkdir()
    (site / "index.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'><title>Neg</title>"
        "<style>body{margin:0;background:#0b1020}canvas.scene3d{display:block;width:100%;height:220px;background:#0b1020}</style>"
        "</head><body><main><h1>Bo'sh</h1><p>Skriptsiz canvas.</p>"
        "<canvas class='scene3d' data-scene3d='globe_routes' data-variant='particles'></canvas></main></body></html>",
        encoding="utf-8",
    )
    probed = site_qa.probe_site(str(site), str(tmp_path / "ev"))
    assert not probed.get("skipped"), f"probe o'tkazib yuborildi: {probed.get('reason')}"
    assert probed.get("ok") is False
    three = probed.get("three_d") or {}
    assert three.get("ok") is False
    assert (three.get("active_pixels") or 0) <= 2000


# ------------------------------------------------------------------ 3D / media

def test_new_blender_recipes_are_single_component():
    import blender_recipes
    import blender_standards

    for key in ("pc_case", "desk_lamp", "minimal_villa_mass", "coffee_cup_plate",
                "product_pedestal", "sleek_speaker", "arch_archway"):
        recipe = blender_recipes.RECIPES[key]
        parts = recipe["parts"]
        assert len(parts) >= 8, key
        boxes = blender_standards.parts_boxes_from_recipe([(n, s, c) for n, s, c, _m in parts])
        report = blender_standards.assembly_report(boxes)
        assert report["connected"] is True and report["components"] == 1, (key, report)
        assert report["floating"] == [], key
        for _n, size, _c, _m in parts:
            assert all(0.005 <= value <= 2.0 for value in size), (key, size)


def test_model_gen_exports_glb_and_thumbnail(tmp_path):
    info = model_gen.export_model("pc_case", str(tmp_path))
    assert info["ok"] is True
    glb_path = info["glb"]
    with open(glb_path, "rb") as handle:
        assert handle.read(4) == b"glTF"
    assert os.path.getsize(glb_path) > 100
    assert info["preview_ok"] is True and os.path.isfile(info["png"])
    assert info["triangles"] > 100


def test_media_presets_image_and_optional_ffmpeg(tmp_path):
    pytest.importorskip("PIL")
    from PIL import Image

    img = tmp_path / "hero.png"
    rng = random.Random(42)
    pixels = Image.new("RGB", (640, 360))
    data = rng.randbytes(640 * 360 * 3)
    pixels = Image.frombytes("RGB", (640, 360), data)
    pixels.save(img)
    raster = media_presets.process_raster(str(img), str(tmp_path / "raster"))
    assert raster["ok"] is True
    assert raster["width"] == 1280 and raster["height"] == 720
    assert raster["path"].endswith(".webp") and raster["exif_entries"] == 0
    assert raster["palette"], raster

    tone = tmp_path / "tone.wav"
    media_presets.make_test_tone(str(tone), seconds=1.5)
    assert os.path.getsize(str(tone)) > 1000

    if media_presets.ffmpeg_available():
        intro = media_presets.make_kinetic_intro(str(tmp_path / "intro.mp4"), "TEST", "sub", seconds=0.8)
        assert intro["ok"] is True and os.path.isfile(intro["path"])
        loop = media_presets.make_hero_loop(intro["path"], str(tmp_path / "loop.mp4"), seconds=0.8)
        assert loop["ok"] is True and loop["muted"] is True and loop["bytes"] <= 4 * 1024 * 1024
        sheet = media_presets.make_contact_sheet(loop["path"], str(tmp_path / "sheet.png"), cols=2, rows=1)
        assert sheet["ok"] is True and os.path.isfile(sheet["path"])
        audio = media_presets.normalize_audio(str(tone), str(tmp_path / "tone.m4a"))
        assert audio["ok"] is True and audio["lufs"] == -14.0
        mp3 = media_presets.normalize_audio(str(tone), str(tmp_path / "tone.mp3"))
        assert mp3["ok"] is True and os.path.getsize(mp3["path"]) > 0
    else:
        missing = media_presets.make_hero_loop(str(tone), str(tmp_path / "loop.mp4"))
        assert missing["ok"] is False and missing.get("reason")


# ------------------------------------------------------------------ dizayn studiyasi

def test_design_studio_new_screens_and_mobile_pair():
    for goal, screen in (
        ("Bali sayohat agentligi uchun bron qilish sahifasi", "booking"),
        ("Moda kiyim kolleksiyasi uchun katalog sahifasi", "catalog"),
        ("Onlayn do'kon uchun checkout sahifasi", "checkout"),
        ("SaaS mahsulot uchun savdo tahlili va KPI hisoboti", "analytics"),
        ("Dizayner portfoliosi uchun portfolio sahifasi", "portfolio"),
    ):
        assert design_studio.detect_screen(goal) == screen, goal
        html_desktop = design_studio.build_mockup_html(goal)
        html_mobile = design_studio.build_mockup_html(goal, mobile=True)
        assert "mobile-mockup" in html_mobile
        assert "lorem ipsum" not in html_desktop.lower()
        assert design_studio.find_placeholder_text(html_desktop) == []


def test_design_studio_palette_syncs_archetype_tokens():
    palette = design_studio.build_palette("Bali sayohat agentligi uchun landing sahifa")
    assert palette.get("archetype") == "travel"
    assert palette["accent"].upper() == "#D95D39"
    tokens = design_studio.design_tokens(palette)
    assert tokens["archetype"] == "travel"
    assert tokens["band_rhythm"] == "alternate"
    assert tokens["elevation"]


# ------------------------------------------------------------------ kodgen

def test_site_codegen_sanitizer_blocks_unsafe_output():
    safe = {
        "index.html": (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<meta http-equiv='Content-Security-Policy' content=\"default-src 'self'\">"
            "<link rel='stylesheet' href='assets/styles.css'></head><body>"
            "<main><h1>Sarlavha</h1><p>Matn.</p></main><script src='assets/app.js'></script></body></html>"
        ),
        "assets/styles.css": "body{margin:0;background:#fff;color:#111}",
        "assets/app.js": "document.title = 'ok';\n",
    }
    good = site_codegen.sanitize_generated_site(safe)
    assert good["ok"] is True, good
    bad = dict(safe)
    bad["assets/app.js"] = "eval(location.hash);\n"
    assert site_codegen.sanitize_generated_site(bad)["ok"] is False
    hot = dict(safe)
    hot["index.html"] = safe["index.html"].replace("</body>", "<img src='https://cdn.example.com/x.jpg'></body>")
    assert site_codegen.sanitize_generated_site(hot)["ok"] is False
    traversal = dict(safe)
    traversal["../evil.js"] = "var a = 1;\n"
    assert site_codegen.sanitize_generated_site(traversal)["ok"] is False


def test_bespoke_failure_reports_reason_and_falls_back(tmp_path, monkeypatch):
    def boom(prompt):
        raise RuntimeError("CLI yo'q")

    def engine_fail(prompt, timeout=240):
        raise RuntimeError("CLI yo'q")

    monkeypatch.setattr(site_codegen, "_default_runner", engine_fail)
    result = site_codegen.generate_bespoke_site("noodatiy bref", str(tmp_path / "bespoke"), runner=boom)
    assert result["ok"] is False
    assert "CLI yo'q" in result["reason"]

    out = tmp_path / "fallback_site"
    written = site_builder.write_site(
        "Bali va Maldiv orollariga lyuks sayohat sayti kerak: turlar, bron qilish",
        str(out), fetch_images=False, bespoke=True,
    )
    assert (out / "index.html").is_file()
    assert written.get("codegen_fallback") is True
    assert written.get("codegen_reason")


# ------------------------------------------------------------------ vizual tanqid

def test_visual_review_critique_loop_is_bounded(tmp_path):
    pytest.importorskip("PIL")
    from PIL import Image

    image = tmp_path / "hero.png"
    data = random.Random(7).randbytes(640 * 360 * 3)
    Image.frombytes("RGB", (640, 360), data).save(image)
    responses = iter([
        json.dumps({"score": 5.0, "verdict": "revise", "defects": ["kontrast past"]}),
        json.dumps({"score": 8.0, "verdict": "accept", "defects": []}),
    ])

    def runner(argv, timeout):
        return {"returncode": 0, "stdout": next(responses), "stderr": "", "error": ""}

    patches = []
    record = visual_review.critique_and_patch(
        [str(image)], "sayt hero",
        apply_patch=lambda defects, iteration: patches.append(defects) or [str(image)],
        max_iterations=2, runner=runner, min_accept=7.0,
    )
    assert record["ok"] is True
    assert record["iterations"] == 2
    assert patches == [["kontrast past"]]
    assert 'painter' not in visual_review.REVIEW_SUBAGENTS
    assert 'site_builder' in visual_review.VISUAL_OUTPUT_ROLES
    assert 'animator' in visual_review.EXTENDED_REVIEW_SUBAGENTS


def test_scaffold_has_security_headers(tmp_path):
    from project_scaffolder import write_minimal_project

    project = tmp_path / "demo"
    write_minimal_project(str(project), "demo_app")
    next_cfg = (project / "next.config.mjs").read_text(encoding="utf-8")
    main_py = (project / "backend" / "main.py").read_text(encoding="utf-8")
    for header in ("Content-Security-Policy", "X-Frame-Options", "X-Content-Type-Options", "Referrer-Policy"):
        assert header in next_cfg, header
        assert header in main_py, header
