"""62-bo'lim: kod bilan generatsiya qilingan rasm (SVG art) testlari."""
from __future__ import annotations

import xml.etree.ElementTree as ET

import site_art
import site_builder


def _brief(goal="Kapitan Coffee uchun sayt: kofe va nonushta, narxlar"):
    return site_builder.parse_site_brief(goal)


def test_art_files_cover_hero_and_each_showcase_item():
    brief = _brief()
    files = site_art.build_art_files(brief)
    assert "assets/art/hero.svg" in files
    showcases = len(brief["showcase"])
    assert showcases >= 3
    for index in range(1, showcases + 1):
        assert f"assets/art/work-{index}.svg" in files
    assert all(name.endswith(".svg") for name in files)


def test_art_is_deterministic_and_items_differ():
    brief = _brief()
    first = site_art.build_art_files(brief)
    second = site_art.build_art_files(brief)
    assert first == second
    assert first["assets/art/work-1.svg"] != first["assets/art/work-2.svg"]


def test_art_is_valid_svg_without_external_dependencies():
    files = site_art.build_art_files(_brief())
    for name, content in files.items():
        root = ET.fromstring(content)  # XML sifatida yaroqli bo'lishi shart
        assert root.tag.endswith("svg")
        assert root.get("viewBox")
        assert root.get("role") == "img"
        # Faqat xmlns manzili bo'lishi mumkin: tashqi rasm/skript yo'q.
        assert "<script" not in content
        assert "<image" not in content
        assert "https://" not in content
        # Rasm "qog'oz" emas: gradient, blur, grain va nuqta to'r bor.
        assert "<defs>" in content
        assert "feGaussianBlur" in content
        assert "feTurbulence" in content
        assert 'pattern id="dots"' in content


def test_motif_depends_on_niche():
    coffee = site_art.build_art_files(_brief())["assets/art/hero.svg"]
    saas = site_art.build_art_files(_brief("SaaS uchun sayt: CRM platforma, narxlar"))["assets/art/hero.svg"]
    assert coffee != saas


def test_generated_html_uses_images_with_alt_and_lazy():
    goal = "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar"
    brief = _brief(goal)
    files = site_builder.build_site_files(brief)
    html_text = files["index.html"]
    assert html_text.count("<img") >= 4  # 3 showcase + CTA art
    assert 'class="work-img"' in html_text
    assert 'loading="lazy"' in html_text
    assert "alt=" in html_text
    assert 'src="assets/art/work-1.svg"' in html_text
    assert "assets/art/hero.svg" in html_text
    quality = site_builder.site_quality(brief, files)
    assert quality["images"]["count"] >= 3
    assert quality["images"]["generated_by"] == "code"
    assert quality["images"]["lazy"] is True
    assert quality["images"]["alt"] is True
    assert not [w for w in quality["warnings"] if "Rasm qatlami" in w]


def test_plain_site_also_gets_code_art():
    brief = _brief("Oddiy sayt: gul do'koni, buketlar, narxlar")
    files = site_builder.build_site_files(brief)
    assert brief["three_d"] is False
    assert "assets/art/hero.svg" in files
    assert files["index.html"].count("<img") >= 3
