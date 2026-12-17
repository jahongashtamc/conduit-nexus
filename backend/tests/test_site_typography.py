"""92.7: sayt tipografiyasi va kompozitsiyasi.

Tekshiriladi: Google Fonts havolasi yo'q — mahalliy WOFF2 (`@font-face` +
`preload`, SIL OFL litsenziya fayli bilan); har tema oilasi uchun fayl bor;
FAQ ikki ustun (toq oxirgi savol butun qator); bo'lim sarlavhasi va iqtibos
markazda; `--muted` kontrasti barcha temalarda >= 4.5 (WCAG AA); CSS'da
aniqlanmagan token qolmagan; `halfEmpty` o'lchovi JS metrikada va
`site_store.generate_site(measure=True)` hisobotida.
"""
from __future__ import annotations

import os
import re
import sys

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import site_builder  # noqa: E402
import site_store  # noqa: E402
import tools  # noqa: E402

KAFE_GOAL = "menga kafe uchun sayt yarat, menyu bilan"
FONTS_DIR = os.path.join(BACKEND, "assets", "fonts")

NICHE_GOALS = {
    "portfolio": "portfolio sayt yarat: loyihalar va rezyume",
    "agency": "agentlik sayti kerak: xizmatlar va keyslar",
    "saas": "saas platforma uchun sayt: tariflar va imkoniyatlar",
    "restaurant": "menga kafe uchun sayt yarat, menyu bilan",
    "shop": "onlayn do'kon sayti: katalog va narxlar",
    "event": "tadbir uchun sayt: dastur va chiptalar",
    "fitness": "fitnes zal uchun sayt: mashg'ulotlar va tariflar",
    "barber": "sartarosh sayti: soch olish va soqol",
    "education": "o'quv kursi uchun sayt: dastur va narxlar",
    "default": "menga sayt yarat",
}


def test_every_theme_font_has_local_woff2_and_license():
    families = {family for theme in site_builder.THEMES.values() for family in theme["fonts"]}
    assert len(families) == 7
    for family in sorted(families):
        name = site_builder.font_file(family)
        assert name, family
        path = os.path.join(FONTS_DIR, name)
        assert os.path.isfile(path), path
        data = open(path, "rb").read()
        assert data[:4] == b"wOF2" and len(data) > 10_000, (family, len(data))
        license_path = os.path.join(FONTS_DIR, name.replace(".woff2", ".OFL.txt"))
        assert os.path.isfile(license_path), license_path
        license_text = open(license_path, encoding="utf-8").read()
        assert "SIL OPEN FONT LICENSE" in license_text.upper(), family


def test_write_site_embeds_local_fonts(tmp_path):
    out = tmp_path / "site"
    result = site_builder.write_site(KAFE_GOAL, str(out), llm_copy=False, fetch_images=False)
    html_text = (out / "index.html").read_text(encoding="utf-8")
    css_text = (out / "assets" / "styles.css").read_text(encoding="utf-8")

    assert "fonts.googleapis" not in html_text
    assert "fonts.gstatic" not in html_text
    assert result["fonts"] == [
        "assets/fonts/playfair-display.woff2",
        "assets/fonts/inter.woff2",
    ]
    assert result["font_bytes"] > 50_000
    for rel in result["fonts"]:
        path = out / rel
        assert path.is_file(), rel
        bundled = os.path.join(FONTS_DIR, os.path.basename(rel))
        assert path.read_bytes() == open(bundled, "rb").read()
        assert f'href="{rel}"' in html_text
        assert f'url("fonts/{os.path.basename(rel)}")' in css_text
    assert 'rel="preload"' in html_text and 'as="font"' in html_text
    assert "@font-face" in css_text and "font-display: swap" in css_text
    assert result["quality"]["fonts"] == {
        "files": result["fonts"], "faces": True, "preload": True, "external": False,
    }
    assert result["quality"]["warnings"] == []
    # Ichki sahifalarda ham Google Fonts yo'q, preload bor.
    for page_name in ("about.html", "contact.html"):
        page = (out / page_name).read_text(encoding="utf-8")
        assert "fonts.googleapis" not in page and "fonts.gstatic" not in page
        for rel in result["fonts"]:
            assert f'href="{rel}"' in page


def test_every_niche_gets_own_theme_fonts_locally():
    for niche, goal in NICHE_GOALS.items():
        brief = site_builder.parse_site_brief(goal)
        assert brief["niche"] == niche
        display_font, body_font = brief["theme"]["fonts"]
        files = site_builder.build_site_files(brief)
        css_text = files["assets/styles.css"]
        html_text = files["index.html"]
        assert f'--font-display: "{display_font}"' in css_text
        assert f'--font-body: "{body_font}"' in css_text
        for family in (display_font, body_font):
            name = site_builder.font_file(family)
            assert name, (niche, family)
            assert f'font-family: "{family}"' in css_text, (niche, family)
            assert f'url("fonts/{name}")' in css_text, (niche, family)
            assert f'href="assets/fonts/{name}"' in html_text, (niche, family)
        assert "fonts.googleapis" not in html_text


def test_muted_contrast_meets_aa_in_every_theme():
    for niche, theme in site_builder.THEMES.items():
        colors = theme["colors"]
        assert site_builder._contrast_ratio(colors["muted"], colors["bg"]) >= 4.5, niche
        assert site_builder._contrast_ratio(colors["muted"], colors["surface"]) >= 4.5, niche


def test_quality_warns_when_muted_contrast_is_low():
    brief = site_builder.parse_site_brief(KAFE_GOAL)
    brief["theme"]["colors"]["muted"] = "#E8E4D8"  # deyarli bg — past kontrast
    files = site_builder.build_site_files(brief)
    quality = site_builder.site_quality(brief, files)
    assert quality["contrast_ok"] is False
    assert any("Ikkinchi matn kontrasti past" in w for w in quality["warnings"])


def test_quality_reports_fonts_and_flags_external_link():
    brief = site_builder.parse_site_brief(KAFE_GOAL)
    files = site_builder.build_site_files(brief)
    quality = site_builder.site_quality(brief, files)
    assert quality["fonts"]["faces"] is True
    assert quality["fonts"]["preload"] is True
    assert quality["fonts"]["external"] is False
    assert not [w for w in quality["warnings"] if "shrift" in w.lower()]

    broken = dict(files)
    broken["index.html"] = files["index.html"].replace(
        '<link rel="stylesheet"',
        '<link href="https://fonts.googleapis.com/css2?family=Inter" rel="stylesheet">\n<link rel="stylesheet"',
        1,
    )
    quality2 = site_builder.site_quality(brief, broken)
    assert quality2["fonts"]["external"] is True
    assert any("Google Fonts" in w for w in quality2["warnings"])


def test_quality_flags_missing_font_face():
    brief = site_builder.parse_site_brief(KAFE_GOAL)
    files = dict(site_builder.build_site_files(brief))
    files["assets/styles.css"] = re.sub(
        r"@font-face \{.*?\}\n", "", files["assets/styles.css"], flags=re.S
    )
    quality = site_builder.site_quality(brief, files)
    assert quality["fonts"]["faces"] is False
    assert any("@font-face" in w for w in quality["warnings"])


def test_faq_two_columns_and_centered_heads_css():
    css_text = site_builder.build_site_files(site_builder.parse_site_brief(KAFE_GOAL))["assets/styles.css"]
    assert ".faq { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));" in css_text
    assert ".faq details:last-child:nth-child(odd) { grid-column: 1 / -1; }" in css_text
    assert "@media (max-width: 860px) { .faq { grid-template-columns: 1fr; } }" in css_text
    head_block = css_text.split(".section-head {", 1)[1].split("}", 1)[0]
    assert "margin: 0 auto" in head_block and "text-align: center" in head_block
    quote_block = css_text.split(".quote {", 1)[1].split("}", 1)[0]
    assert "text-align: center" in quote_block
    assert ".quote figcaption { display: flex; flex-direction: column; align-items: center;" in css_text
    # Eski variantlar uchun taxallus tokenlar aniqlangan.
    for token in ("--surface-1:", "--border-subtle:", "--text-secondary:", "--font-mono:"):
        assert token in css_text, token


def test_css_uses_no_undefined_tokens():
    css_text = site_builder.build_site_files(site_builder.parse_site_brief(KAFE_GOAL))["assets/styles.css"]
    used = set(re.findall(r"var\((--[a-z0-9-]+)", css_text))
    defined = set(re.findall(r"^\s*(--[a-z0-9-]+)\s*:", css_text, re.M))
    # --tilt-x/--tilt-y ni JS o'rnatadi, CSS da fallback bilan ishlatiladi.
    missing = sorted(used - defined - {"--tilt-x", "--tilt-y"})
    assert missing == []


def test_measure_js_has_half_empty_metric():
    js = tools.SITE_METRICS_JS
    assert "halfEmpty" in js
    assert "main section" in js
    assert "content < inner * 0.5" in js
    assert "centered" in js


def test_generate_site_records_half_empty_measure(tmp_path, monkeypatch):
    metrics = {
        "success": True, "overflow": 0, "halfEmpty": 2, "errors": [], "clientWidth": 1440,
        "canvas3d": 0, "webgl": None, "fps": None, "scene_frames": None, "h1": "Test",
    }
    monkeypatch.setattr(tools, "measure_site_layout", lambda index_path: dict(metrics))
    monkeypatch.setattr(tools, "tool_screenshot", lambda url, dest: {"success": False})
    monkeypatch.setattr(site_store, "_preview_path", lambda slug: str(tmp_path / "shots" / f"{slug}.png"))

    root = str(tmp_path / "sites")
    payload = site_store.generate_site(KAFE_GOAL, root=root, measure=True)
    assert payload["measure"]["skipped"] is False
    assert payload["measure"]["success"] is True
    assert payload["quality"]["halfEmpty"] == 2
    assert any("Yarim bo'sh" in w for w in payload["quality"]["warnings"])

    # halfEmpty=0 bo'lsa ogohlantirish yo'q.
    metrics["halfEmpty"] = 0
    payload2 = site_store.generate_site(KAFE_GOAL, root=root, measure=True)
    assert payload2["quality"]["halfEmpty"] == 0
    assert not any("Yarim bo'sh" in w for w in payload2["quality"]["warnings"])
