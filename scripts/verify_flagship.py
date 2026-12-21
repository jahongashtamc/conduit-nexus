#!/usr/bin/env python3
"""Flagship Studio v2 — real artefakt va piksel tekshiruvi.

Nima qiladi:
  1) 6 xil soha saytini `/api/sites` mantig'i (`site_builder.write_site`) bilan
     real fotosuratlar kaskadi orqali yasaydi va Playwright probi + interaktiv
     oqimlar bilan tekshiradi (`evidence/flagship/sites/<nom>/`).
  2) Cross-pipeline: 3D `.glb` eksport + saytga embed, Design Studio desktop +
     mobil mockup jufti, FFmpeg video/audio presetlari, rastr WebP/scrim/palitra.
  3) Negative-case QA: kesilgan CTA, takroriy/SVG fallback "real" deb ko'rsatish,
     bo'sh 3D canvas va `eval`/`innerHTML` — barchasi FAIL bo'lishi shart.
  4) Natijalarni `evidence/flagship/report.json` va `report.md` ga yozadi.

Ishlatish (backend papkasidan emas, repo ildizidan):
    .venv/Scripts/python.exe -X utf8 scripts/verify_flagship.py
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from typing import Any, Dict, List

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)
os.environ.pop("CONDUIT_SITE_IMAGES", None)

import design_studio  # noqa: E402
import evidence_gate  # noqa: E402
import media_presets  # noqa: E402
import model_gen  # noqa: E402
import security_guard  # noqa: E402
import site_builder  # noqa: E402
import site_qa  # noqa: E402
import visual_review  # noqa: E402

OUT_ROOT = os.path.join(ROOT, "evidence", "flagship")
SITES_DIR = os.path.join(OUT_ROOT, "sites")
CROSS_DIR = os.path.join(OUT_ROOT, "cross")
NEG_DIR = os.path.join(OUT_ROOT, "negative")

MATRIX = {
    "travel": {
        "goal": "Bali va Maldiv orollariga lyuks sayohat sayti kerak: turlar, bron qilish, narxlar",
        "flows": [
            {"name": "trip_filter", "steps": [
                {"click": '[data-mod-card="trip_finder"] [data-filter="tabiat"]', "wait": 100},
                {"expectText": {"selector": '[data-mod-card="trip_finder"] [data-filter-result]', "contains": "2 ta"}},
            ]},
            {"name": "booking_modal", "steps": [
                {"click": '[data-open-modal="booking_modal"]', "wait": 100},
                {"expectVisible": '[data-modal="booking_modal"]'},
                {"fill": '[data-modal="booking_modal"] input[name="sana"]', "value": "2027-05-10"},
                {"fill": '[data-modal="booking_modal"] input[name="mehmon"]', "value": "2"},
                {"fill": '[data-modal="booking_modal"] input[name="ism"]', "value": "Aziz"},
                {"click": '[data-modal-form] button[type="submit"]', "wait": 100},
                {"expectVisible": '[data-modal="booking_modal"] [data-confirm]'},
                {"press": "Escape", "wait": 100},
                {"expectHidden": '[data-modal="booking_modal"]'},
            ]},
            {"name": "currency_daynight", "steps": [
                {"click": '[data-mod-card="currency_switch"] [data-currency="UZS"]', "wait": 80},
                {"expectText": {"selector": "[data-currency-note]", "contains": "UZS"}},
                {"click": "[data-daynight]", "wait": 80},
                {"expectText": {"selector": "[data-daynight-note]", "contains": "tun"}},
                {"expectText": {"selector": "[data-route-distance]", "contains": "km"}},
            ]},
        ],
    },
    "hardware_pc": {
        "goal": "Gaming kompyuter va PC hardware do'koni uchun sayt kerak: RTX vidokartalar, konfigurator, narxlar",
        "flows": [
            {"name": "configurator", "steps": [
                {"select": '[data-configurator] select[name="gpu"]', "value": "4090", "wait": 80},
                {"expectText": {"selector": "[data-cfg-tdp]", "contains": "515 W"}},
                {"expectFilled": {"selector": "[data-cfg-price]"}},
            ]},
            {"name": "cart_promo", "steps": [
                {"click": "[data-add-cart]", "wait": 120},
                {"expectVisible": "[data-cart-drawer]"},
                {"fill": '[data-promo-form] input[name="promo"]', "value": "SAVE10"},
                {"click": '[data-promo-form] button[type="submit"]', "wait": 100},
                {"expectText": {"selector": "[data-cart-total]", "contains": "so'm"}},
                {"click": "[data-checkout]", "wait": 80},
                {"expectVisible": "[data-cart-confirm]"},
                {"press": "Escape", "wait": 100},
                {"expectHidden": "[data-cart-drawer]"},
            ]},
        ],
    },
    "real_estate": {
        "goal": "Toshkentda yangi turar-joy majmuasi uchun ko'chmas mulk sayti: kvartiralar, reja, ipoteka kalkulyatori",
        "flows": [
            {"name": "floorplan", "steps": [
                {"click": '[data-mod-card="floorplan_filter"] [data-filter="3"]', "wait": 80},
                {"expectText": {"selector": '[data-mod-card="floorplan_filter"] [data-filter-result]', "contains": "1 ta"}},
            ]},
            {"name": "mortgage", "steps": [
                {"fill": '[data-calc="mortgage_calc"] input[name="price"]', "value": "1500"},
                {"wait": 80},
                {"expectFilled": {"selector": "[data-calc-out]"}},
            ]},
            {"name": "viewing_booking", "steps": [
                {"click": '[data-open-modal="viewing_booking"]', "wait": 80},
                {"fill": '[data-modal="viewing_booking"] input[name="sana"]', "value": "2027-06-01"},
                {"fill": '[data-modal="viewing_booking"] input[name="telefon"]', "value": "998901234567"},
                {"fill": '[data-modal="viewing_booking"] input[name="ism"]', "value": "Dilnoza"},
                {"click": '[data-modal-form] button[type="submit"]', "wait": 100},
                {"expectVisible": '[data-modal="viewing_booking"] [data-confirm]'},
                {"press": "Escape"},
            ]},
        ],
    },
    "restaurant_cafe": {
        "goal": "menga kafe uchun sayt yarat, menyu bilan",
        "flows": [
            {"name": "menu_filter", "steps": [
                {"click": '[data-mod-card="menu_category_filter"] [data-filter="ichimlik"]', "wait": 80},
                {"expectText": {"selector": '[data-mod-card="menu_category_filter"] [data-filter-result]', "contains": "1 ta"}},
            ]},
            {"name": "reservation", "steps": [
                {"click": '[data-open-modal="table_reservation"]', "wait": 80},
                {"fill": '[data-modal="table_reservation"] input[name="sana"]', "value": "2027-05-11"},
                {"fill": '[data-modal="table_reservation"] input[name="mehmon"]', "value": "4"},
                {"fill": '[data-modal="table_reservation"] input[name="ism"]', "value": "Bekzod"},
                {"click": '[data-modal-form] button[type="submit"]', "wait": 100},
                {"expectVisible": '[data-modal="table_reservation"] [data-confirm]'},
                {"press": "Escape"},
            ]},
            {"name": "cart", "steps": [
                {"click": "[data-add-cart]", "wait": 100},
                {"expectVisible": "[data-cart-drawer]"},
                {"fill": '[data-promo-form] input[name="promo"]', "value": "VIP20"},
                {"click": '[data-promo-form] button[type="submit"]', "wait": 80},
                {"expectFilled": {"selector": "[data-cart-total]"}},
                {"press": "Escape"},
            ]},
        ],
    },
    "ecommerce_fashion": {
        "goal": "Ayollar kiyimlari moda do'koni uchun onlayn savdo sayti: kolleksiya, o'lcham, savat",
        "flows": [
            {"name": "filter_variant", "steps": [
                {"click": '[data-mod-card="filter_grid"] [data-filter="aksessuar"]', "wait": 80},
                {"expectText": {"selector": '[data-mod-card="filter_grid"] [data-filter-result]', "contains": "2 ta"}},
                {"click": '[data-mod-card="variant_picker"] [data-size="L"]', "wait": 60},
                {"click": '[data-mod-card="variant_picker"] [data-variant="#EDE6DA"]', "wait": 60},
                {"expectText": {"selector": "[data-variant-size]", "contains": "L"}},
                {"expectText": {"selector": "[data-variant-color]", "contains": "Krem"}},
            ]},
            {"name": "cart_wishlist", "steps": [
                {"click": '[data-mod-card="cart_drawer"] [data-add-cart]', "wait": 100},
                {"expectVisible": "[data-cart-drawer]"},
                {"fill": '[data-promo-form] input[name="promo"]', "value": "CONDUIT15"},
                {"click": '[data-promo-form] button[type="submit"]', "wait": 80},
                {"expectFilled": {"selector": "[data-cart-total]"}},
                {"click": "[data-checkout]", "wait": 80},
                {"expectVisible": "[data-cart-confirm]"},
                {"press": "Escape", "wait": 80},
                {"click": '[data-mod-card="wishlist"] [data-wish]', "wait": 80},
                {"expectText": {"selector": '[data-mod-card="wishlist"] [data-wish-count]', "contains": "1"}},
            ]},
            {"name": "lookbook", "steps": [
                {"click": '[data-mod-card="lookbook_parallax"] [data-lightbox-open]', "wait": 80},
                {"expectVisible": "[data-lightbox]"},
                {"click": "[data-lightbox-close]", "wait": 80},
                {"expectHidden": "[data-lightbox]"},
            ]},
        ],
    },
    "saas_ai": {
        "goal": "Sun'iy intellekt asosidagi AI analytics SaaS platforma uchun sayt: API, narxlar, terminal",
        "flows": [
            {"name": "pricing_toggle", "steps": [
                {"click": '[data-mod-card="pricing_toggle"] [data-billing="annual"]', "wait": 80},
                {"expectText": {"selector": '[data-mod-card="pricing_toggle"] [data-monthly]', "contains": "190"}},
            ]},
            {"name": "terminal", "steps": [
                {"fill": '[data-term-form] input[name="cmd"]', "value": "help"},
                {"click": '[data-term-form] button[type="submit"]', "wait": 120},
                {"expectText": {"selector": "[data-term-out]", "contains": "help"}},
            ]},
        ],
    },
}


def _reset_dir(path: str) -> None:
    if os.path.isdir(path):
        shutil.rmtree(path)
    os.makedirs(path, exist_ok=True)


def run_matrix() -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    for name, cfg in MATRIX.items():
        t0 = time.time()
        site_dir = os.path.join(SITES_DIR, name, "site")
        ev_dir = os.path.join(SITES_DIR, name, "evidence")
        _reset_dir(site_dir)
        _reset_dir(ev_dir)
        built = site_builder.write_site(cfg["goal"], site_dir, fetch_images=True)
        evaluated = site_qa.evaluate_site(site_dir, ev_dir, flows=cfg["flows"])
        probe = evaluated.get("probe") or {}
        three = probe.get("three_d") or {}
        meta: Dict[str, Any] = {}
        meta_path = os.path.join(site_dir, "site.json")
        if os.path.isfile(meta_path):
            with open(meta_path, encoding="utf-8") as handle:
                meta = json.load(handle)
        viewports = {}
        for vname, vinfo in (probe.get("viewports") or {}).items():
            viewports[vname] = {
                "size": vinfo.get("size"),
                "issues": vinfo.get("issues") or [],
                "console_errors": vinfo.get("console_errors") or [],
                "network_failures": vinfo.get("network_failures") or [],
                "overflow": vinfo.get("overflow"),
                "images": vinfo.get("images"),
                "contrast_fails": (vinfo.get("contrast") or {}).get("fails") or [],
                "stuck_reveal": vinfo.get("stuckReveal") or [],
            }
        record = {
            "ok": bool(evaluated.get("ok")),
            "elapsed_s": round(time.time() - t0, 1),
            "archetype": built.get("archetype") or meta.get("archetype"),
            "scene3d": built.get("scene3d") or meta.get("scene3d"),
            "palette_mood": built.get("palette_mood") or meta.get("palette_mood"),
            "band_rhythm": built.get("band_rhythm") or meta.get("band_rhythm"),
            "interactive_modules": built.get("interactive_modules") or meta.get("interactive_modules"),
            "fallback_art": meta.get("fallback_art"),
            "warnings": (built.get("quality") or {}).get("warnings") or [],
            "issues": evaluated.get("issues") or [],
            "static": evaluated.get("static"),
            "screenshots": evaluated.get("screenshots") or [],
            "three_d": {
                "present": three.get("present"),
                "ok": three.get("ok"),
                "active_pixels": three.get("active_pixels"),
                "animation": three.get("animation"),
                "edge": three.get("edge"),
                "issues": three.get("issues") or [],
            },
            "viewports": viewports,
            "flows": probe.get("flows") or [],
            "site_dir": site_dir,
            "evidence_dir": ev_dir,
        }
        results[name] = record
        print(f"[matrix] {name}: ok={record['ok']} arch={record['archetype']} scene={record['scene3d']} "
              f"fallback_art={record['fallback_art']} active={record['three_d']['active_pixels']} "
              f"flows={sum(1 for f in record['flows'] if f.get('ok'))}/{len(record['flows'])} "
              f"({record['elapsed_s']}s)")
        if record["issues"]:
            print("   issues:", record["issues"][:5])
    return results


def _write(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def run_cross(matrix: Dict[str, Any]) -> Dict[str, Any]:
    _reset_dir(CROSS_DIR)
    out: Dict[str, Any] = {}

    # 1) 3D: yangi retseptlar, .glb + thumbnail, saytga embed.
    recipes = ["pc_case", "desk_lamp", "minimal_villa_mass", "coffee_cup_plate",
               "product_pedestal", "sleek_speaker", "arch_archway"]
    recipe_report = {}
    try:
        import blender_recipes  # noqa: PLC0415
        import blender_standards  # noqa: PLC0415
        for kind in recipes:
            spec = blender_recipes.RECIPES.get(kind) if hasattr(blender_recipes, "RECIPES") else None
            if not spec:
                recipe_report[kind] = {"connected": False, "error": "retsept yo'q"}
                continue
            parts = spec.get("parts") or []
            boxes = blender_standards.parts_boxes_from_recipe([(n, s, c) for n, s, c, _m in parts])
            report = blender_standards.assembly_report(boxes)
            recipe_report[kind] = {
                "parts": len(parts),
                "connected": report.get("connected"),
                "components": report.get("components"),
                "floating": report.get("floating"),
                "materials": len(spec.get("materials") or {}),
            }
    except Exception as exc:  # noqa: BLE001
        recipe_report["error"] = f"{type(exc).__name__}: {exc}"
    exports = {}
    for kind in ("pc_case", "pedestal", "speaker"):
        dest = os.path.join(CROSS_DIR, "3d", kind)
        try:
            info = model_gen.export_model(kind, dest)
        except Exception as exc:  # noqa: BLE001
            info = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        exports[kind] = info
    glb_path = ""
    for info in exports.values():
        if isinstance(info, dict) and info.get("glb") and os.path.isfile(str(info.get("glb"))):
            glb_path = str(info.get("glb"))
            break
    embed = {"ok": False, "reason": "glb topilmadi"}
    if glb_path:
        site_dir = os.path.join(CROSS_DIR, "3d", "embedded_site")
        ev_dir = os.path.join(CROSS_DIR, "3d", "embedded_evidence")
        _reset_dir(site_dir)
        _reset_dir(ev_dir)
        built = site_builder.write_site(
            "Ayollar kiyimlari moda do'koni uchun onlayn savdo sayti: kolleksiya, o'lcham, savat",
            site_dir, fetch_images=False, model_path=glb_path,
        )
        html = open(os.path.join(site_dir, "index.html"), encoding="utf-8").read()
        evaluated = site_qa.evaluate_site(site_dir, ev_dir)
        embed = {
            "ok": bool(evaluated.get("ok")) and 'data-model="assets/models/' in html,
            "model_attr": 'data-model="assets/models/' in html,
            "evaluation_ok": bool(evaluated.get("ok")),
            "issues": evaluated.get("issues") or [],
            "screenshots": evaluated.get("screenshots") or [],
            "archetype": built.get("archetype"),
            "site_dir": site_dir,
        }
    out["three_d"] = {
        "recipes": recipe_report,
        "exports": exports,
        "embed": embed,
    }
    print(f"[cross] 3d: exports={sum(1 for v in exports.values() if isinstance(v, dict) and v.get('ok'))}/{len(exports)} "
          f"embed_ok={embed.get('ok')}")

    # 2) Design Studio: desktop + mobil juftlik, yangi ekranlar.
    design = {}
    for key, goal in (
        ("booking", "Bali sayohat agentligi uchun bron qilish sahifasi"),
        ("catalog", "Moda kiyim kolleksiyasi uchun katalog sahifasi"),
    ):
        dest = os.path.join(CROSS_DIR, "design", key)
        os.makedirs(dest, exist_ok=True)
        try:
            res = design_studio.build_mockup_pair(goal, dest, render=True)
        except Exception as exc:  # noqa: BLE001
            res = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        design[key] = res
    out["design"] = design
    print("[cross] design:", {k: bool(v.get("ok")) if isinstance(v, dict) else False for k, v in design.items()})

    # 3) Media: FFmpeg video/audio presetlari.
    media_dir = os.path.join(CROSS_DIR, "media")
    os.makedirs(media_dir, exist_ok=True)
    intro_path = os.path.join(media_dir, "kinetic_intro.mp4")
    intro = media_presets.make_kinetic_intro(intro_path, "CONDUIT STUDIO", "Flagship v2")
    loop_path = os.path.join(media_dir, "hero_loop.mp4")
    loop = media_presets.make_hero_loop(intro_path, loop_path, seconds=3.0) if intro.get("ok") else {"ok": False, "reason": "intro yo'q"}
    sheet_path = os.path.join(media_dir, "contact_sheet.png")
    sheet = media_presets.make_contact_sheet(loop_path, sheet_path, cols=4, rows=2) if loop.get("ok") else {"ok": False, "reason": "loop yo'q"}
    reel_path = os.path.join(media_dir, "vertical_reel.mp4")
    reel = media_presets.make_vertical_reel(loop_path, reel_path, seconds=3.0) if loop.get("ok") else {"ok": False, "reason": "loop yo'q"}
    tone = os.path.join(media_dir, "tone.wav")
    media_presets.make_test_tone(tone, seconds=1.2)
    audio_out = os.path.join(media_dir, "tone_norm.mp3")
    audio = media_presets.normalize_audio(tone, audio_out)
    out["media"] = {
        "ffmpeg": media_presets.ffmpeg_available(),
        "intro": intro, "hero_loop": loop, "contact_sheet": sheet,
        "vertical_reel": reel, "audio": audio,
    }
    print(f"[cross] media: ffmpeg={bool(out['media']['ffmpeg'])} loop={loop.get('ok')} sheet={sheet.get('ok')} audio={audio.get('ok')}")

    # 4) Rastr: WebP + scrim + palitra (real fotodan).
    raster_src = ""
    travel_hero = os.path.join(matrix.get("travel", {}).get("site_dir", ""), "assets", "photos", "hero.jpg")
    if os.path.isfile(travel_hero):
        raster_src = travel_hero
    else:
        alt = os.path.join(matrix.get("travel", {}).get("site_dir", ""), "assets", "photos")
        if os.path.isdir(alt):
            for fname in sorted(os.listdir(alt)):
                if fname.endswith(".jpg"):
                    raster_src = os.path.join(alt, fname)
                    break
    raster = {"ok": False, "reason": "manba foto yo'q"}
    if raster_src:
        raster = media_presets.process_raster(raster_src, os.path.join(CROSS_DIR, "raster"))
    out["raster"] = raster
    print(f"[cross] raster: ok={raster.get('ok')} palette={raster.get('palette')} scrim={raster.get('scrim')}")

    # 5) Vizual tanqid halqasi (vision CLI bo'lsa ishlaydi, bo'lmasa halol).
    review = {
        "available": False,
        "cli_unavailable": True,
        "reason": "vision CLI sozlanmagan yoki topilmadi",
    }
    shots = matrix.get("travel", {}).get("screenshots") or []
    if shots:
        try:
            resolved = None
            for probe_fn in ("_resolve_cli", "_resolve_fallback_cli"):
                fn = getattr(visual_review, probe_fn, None)
                if callable(fn) and fn():
                    resolved = fn()
                    break
            if resolved is None:
                review = visual_review.critique_and_patch(
                    shots[:1], "sayohat sayti hero", lambda defects, i: shots[:1], max_iterations=1
                )
                review["available"] = False
                review["cli_unavailable"] = True
            elif os.environ.get("CONDUIT_RUN_VISUAL_REVIEW") == "1":
                review = visual_review.critique_and_patch(
                    shots[:1], "sayohat sayti hero", lambda defects, i: shots[:1], max_iterations=1
                )
                review["available"] = True
                review["cli"] = str(resolved)
            else:
                # CLI o'rnatilgan, lekin uzoq model chaqiruvi faqat explicit
                # `CONDUIT_RUN_VISUAL_REVIEW=1` bilan bajariladi (halol bayon).
                review = {
                    "available": False,
                    "cli_unavailable": False,
                    "cli_detected": os.path.basename(str(resolved)),
                    "reason": "vision CLI topildi, lekin bu yugurishda chaqirilmadi; "
                              "yoqish uchun CONDUIT_RUN_VISUAL_REVIEW=1 qo'ying",
                }
        except Exception as exc:  # noqa: BLE001
            review = {"available": True, "ok": False, "error": f"{type(exc).__name__}: {exc}"}
    out["visual_review"] = review
    print(f"[cross] visual_review: available={review.get('available')} ok={review.get('ok')}")
    return out


def run_negative() -> Dict[str, Any]:
    _reset_dir(NEG_DIR)
    results: Dict[str, Any] = {}

    # (a) Kesilgan CTA "yuklab o"
    a_dir = os.path.join(NEG_DIR, "truncated_cta")
    os.makedirs(a_dir, exist_ok=True)
    filler = "".join(f"<p>Bo'lim {i} matni to'liq va tushunarli.</p>" for i in range(1, 9))
    _write(os.path.join(a_dir, "index.html"), (
        "<!doctype html><html lang='uz'><head><meta charset='utf-8'><title>Neg</title></head><body>"
        "<header><nav><a href='#x'>Bosh</a></nav></header><main><h1>Sayt sarlavhasi</h1>" + filler +
        "<a class='btn btn-primary' href='#aloqa'>Conduit Studio.exe ni yuklab o</a></main></body></html>"
    ))
    static_a = site_qa.static_site_checks(a_dir)
    gate_a = evidence_gate._validate_html_page(os.path.join(a_dir, "index.html"))
    rule_a = "truncated_cta" in {i.get("rule") for i in static_a.get("issues", [])}
    results["truncated_cta"] = {
        "ok": (not static_a["ok"]) and (not gate_a.get("valid")) and rule_a,
        "static_issues": static_a.get("issues"),
        "gate_issues": gate_a.get("issues"),
    }

    # (b) Takroriy rasm + SVG fallback "real" deb ko'rsatilgan
    b_dir = os.path.join(NEG_DIR, "duplicate_svg_claimed_real")
    os.makedirs(os.path.join(b_dir, "assets", "art"), exist_ok=True)
    _write(os.path.join(b_dir, "assets", "art", "hero.svg"), "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'><rect width='10' height='10'/></svg>")
    _write(os.path.join(b_dir, "index.html"), (
        "<!doctype html><html lang='uz'><head><meta charset='utf-8'><title>Neg</title></head><body>"
        "<img src='assets/art/hero.svg' alt='hero'><img src='assets/art/hero.svg' alt='takror'>"
        "<h1>Sayt</h1><p>Matn.</p></body></html>"
    ))
    _write(os.path.join(b_dir, "site.json"), json.dumps({"fallback_art": False, "archetype": "travel"}))
    static_b = site_qa.static_site_checks(b_dir)
    rules_b = {i.get("rule") for i in static_b.get("issues", [])}
    results["duplicate_svg_claimed_real"] = {
        "ok": (not static_b["ok"]) and {"duplicate_image", "svg_fallback_claimed_real"} <= rules_b,
        "static_issues": static_b.get("issues"),
    }

    # (c) Bo'sh / o'lchamsiz 3D canvas — probe FAIL bo'lishi kerak
    c_dir = os.path.join(NEG_DIR, "blank_canvas")
    ev_c = os.path.join(NEG_DIR, "blank_canvas_ev")
    os.makedirs(c_dir, exist_ok=True)
    _write(os.path.join(c_dir, "index.html"), (
        "<!doctype html><html lang='uz'><head><meta charset='utf-8'><title>Neg canvas</title>"
        "<style>body{margin:0;background:#0b1020;color:#f4f5f7;font-family:sans-serif}"
        "canvas.scene3d{display:block;width:100%;height:220px;background:#0b1020}</style></head><body>"
        "<main><h1>Bo'sh canvas</h1><p>Skriptlar ulanmagan, WebGL narsa chizmaydi.</p>"
        "<canvas class='scene3d' data-scene3d='globe_routes' data-variant='particles'></canvas></main></body></html>"
    ))
    probed_c = site_qa.probe_site(c_dir, ev_c)
    three_c = probed_c.get("three_d") or {}
    results["blank_canvas"] = {
        "ok": (not probed_c.get("ok")) and (not three_c.get("ok", True)),
        "probe_ok": probed_c.get("ok"),
        "three_ok": three_c.get("ok"),
        "active_pixels": three_c.get("active_pixels"),
        "issues": probed_c.get("issues"),
        "three_issues": three_c.get("issues"),
    }

    # (d) In'ektsiya qilingan eval( va unsafe innerHTML
    d_dir = os.path.join(NEG_DIR, "injected_eval_innerhtml")
    os.makedirs(d_dir, exist_ok=True)
    _write(os.path.join(d_dir, "index.html"), (
        "<!doctype html><html lang='uz'><head><meta charset='utf-8'><title>Neg</title></head><body>"
        "<main><h1>Sayt</h1><div id='out'></div></main><script src='app.js'></script></body></html>"
    ))
    _write(os.path.join(d_dir, "app.js"), "var q = new URLSearchParams(location.search);\n"
                                          "var code = q.get('c') || '1+1';\n"
                                          "document.getElementById('out').innerHTML = '<b>' + code + '</b>';\n"
                                          "var r = eval(code);\n")
    static_d = site_qa.static_site_checks(d_dir)
    rules_d = {i.get("rule") for i in static_d.get("issues", [])}
    gate_d = evidence_gate._validate_html_page(os.path.join(d_dir, "index.html"))
    audit_d = security_guard.audit_web_files({
        "index.html": "<main><h1>Sayt</h1><div id='out'></div></main><script>eval(userCode); el.innerHTML = data;</script>"
    })
    rules_audit = {i.get("rule") for i in audit_d.get("issues", [])}
    results["injected_eval_innerhtml"] = {
        "ok": (not static_d["ok"]) and {"eval", "innerHTML"} <= rules_d and {"eval", "innerHTML"} <= rules_audit,
        "static_issues": static_d.get("issues"),
        "audit_rules": sorted(rules_audit),
        "gate_valid": gate_d.get("valid"),
    }

    for key, value in results.items():
        print(f"[negative] {key}: ok={value['ok']}")
    return results


def main() -> int:
    os.makedirs(OUT_ROOT, exist_ok=True)
    matrix = run_matrix()
    cross = run_cross(matrix)
    negative = run_negative()

    matrix_ok = all(item.get("ok") for item in matrix.values())
    recipes_ok = all(
        isinstance(v, dict) and v.get("connected") is True
        for v in cross["three_d"]["recipes"].values()
    ) and len([v for v in cross["three_d"]["recipes"].values() if isinstance(v, dict)]) >= 7
    exports_ok = sum(
        1 for v in cross["three_d"]["exports"].values()
        if isinstance(v, dict) and v.get("ok") and v.get("glb") and v.get("preview_ok")
    ) >= 2
    design_ok = all(
        isinstance(v, dict) and v.get("ok") and v.get("render_ok") and not v.get("placeholders")
        for v in cross["design"].values()
    )
    cross_ok = (
        recipes_ok
        and exports_ok
        and bool(cross["three_d"]["embed"].get("ok"))
        and design_ok
        and bool(cross["media"]["hero_loop"].get("ok"))
        and bool(cross["media"]["contact_sheet"].get("ok"))
        and bool(cross["media"]["audio"].get("ok"))
        and bool(cross["raster"].get("ok"))
    )
    negative_ok = all(item.get("ok") for item in negative.values())
    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "ok": bool(matrix_ok and cross_ok and negative_ok),
        "matrix_ok": matrix_ok,
        "cross_ok": cross_ok,
        "negative_ok": negative_ok,
        "matrix": matrix,
        "cross": cross,
        "negative": negative,
    }
    report_path = os.path.join(OUT_ROOT, "report.json")
    _write(report_path, json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n")

    lines: List[str] = [
        "# Conduit Flagship Studio v2 — tekshiruv hisoboti",
        "",
        f"Vaqt: {report['generated_at']}",
        f"Umumiy: **{'PASS' if report['ok'] else 'FAIL'}** "
        f"(matrix={matrix_ok}, cross={cross_ok}, negative={negative_ok})",
        "",
        "## 1. Ko'p sohali saytlar matritsasi",
        "",
        "| Soha | Arxetip | Sahna | fallback_art | 3D aktiv px | Motion | Oqimlar | Holat |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, item in matrix.items():
        td = item["three_d"]
        flows_ok = sum(1 for f in item["flows"] if f.get("ok"))
        lines.append(
            f"| {name} | {item['archetype']} | {item['scene3d']} | {item['fallback_art']} | "
            f"{td.get('active_pixels')} | {(td.get('animation') or {}).get('delta')} | "
            f"{flows_ok}/{len(item['flows'])} | {'PASS' if item['ok'] else 'FAIL'} |"
        )
    lines += ["", "### Skrinshotlar", ""]
    for name, item in matrix.items():
        for shot in item.get("screenshots", []):
            rel = os.path.relpath(shot, ROOT).replace("\\", "/")
            lines.append(f"- `{rel}`")
    lines += ["", "## 2. Cross-pipeline", ""]
    exports = cross["three_d"]["exports"]
    lines.append("- 3D eksport: " + ", ".join(
        f"{k}={'ok' if isinstance(v, dict) and v.get('ok') else 'fail'}" for k, v in exports.items()
    ))
    lines.append(f"- 3D embed saytga: {'PASS' if cross['three_d']['embed'].get('ok') else 'FAIL'}")
    for key, val in cross["design"].items():
        lines.append(f"- Design Studio `{key}`: {'PASS' if isinstance(val, dict) and val.get('ok') else 'FAIL'}")
    for key in ("intro", "hero_loop", "contact_sheet", "vertical_reel", "audio"):
        val = cross["media"].get(key) or {}
        lines.append(f"- Media `{key}`: {'PASS' if val.get('ok') else 'FAIL'} — `{val.get('path', val.get('reason', ''))}`")
    lines.append(f"- Rastr WebP + scrim + palitra: {'PASS' if cross['raster'].get('ok') else 'FAIL'} — "
                 f"palette={cross['raster'].get('palette')}")
    lines.append(f"- Vizual tanqid: available={cross['visual_review'].get('available')}, "
                 f"cli_unavailable={cross['visual_review'].get('cli_unavailable')}, "
                 f"reason={cross['visual_review'].get('error') or cross['visual_review'].get('reason', '')}")
    lines += ["", "## 3. Negative-case QA (FAIL kutilgan)", ""]
    for key, val in negative.items():
        label = "PASS (rad etildi)" if val.get("ok") else "FAIL (o'tib ketdi)"
        lines.append(f"- `{key}`: {label}")
    lines += ["", f"To'liq JSON: `{os.path.relpath(report_path, ROOT).replace(os.sep, '/')}`", ""]
    _write(os.path.join(OUT_ROOT, "report.md"), "\n".join(lines))

    print("\n=== YAKUNIY ===")
    print(f"matrix={matrix_ok} cross={cross_ok} negative={negative_ok} overall={report['ok']}")
    print("report:", report_path)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
