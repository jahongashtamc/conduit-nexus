"""Sayt tuzilma (blok yig'ish) sifati: site_block_qa tekshiruvi.

Nega kerak: `site_builder.write_site` earlier faqat ogohlantirish (warning)
yig'erdi va "jim PASS" berardi. Endi har spec bo'limi render qilinganmi,
birinchi bo'lim hero, cta bor va `band_rhythm` to'g'ri qo'llanilganmi —
haqiqiy, o'lchanishga e'tiborlangan `passed` verikt bor.
"""
import os
import re
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import site_builder


def _brief(goal: str, **overrides) -> dict:
    brief = site_builder.parse_site_brief(goal)
    brief.update(overrides)
    return brief


def test_block_qa_passes_for_standard_site():
    brief = _brief("Kapitan Coffee uchun sayt: kofe va nonushta, narxlar va FAQ")
    files = site_builder.build_site_files(brief)
    qa = site_builder.site_block_qa(brief, files)
    assert qa["passed"] is True, qa["issues"]
    assert qa["hero_first"] is True
    assert qa["blocks"] >= 5


def test_single_rhythm_disables_band_alt_and_still_passes():
    brief = _brief("menga oddiy sayt kerak: portfolio, frontend dasturchiman")
    brief["band_rhythm"] = "single"
    files = site_builder.build_site_files(brief)
    assert "band-alt" not in files["index.html"]
    qa = site_builder.site_block_qa(brief, files)
    assert qa["passed"] is True, qa["issues"]
    assert qa["rhythm"] == "single"


def test_alternate_rhythm_keeps_band_alt():
    brief = _brief("Nexus Studio uchun agentlik sayti: xizmatlar, portfel, narxlar")
    files = site_builder.build_site_files(brief)
    assert "band-alt" in files["index.html"]


def test_invalid_spec_falls_back_to_standard_order():
    brief = _brief("Nexus Studio uchun agentlik sayti: xizmatlar, portfel, narxlar")
    brief["design_spec"] = {
        "blocks": ["pricing", "pricing"],
        "theme": {"density": "regular"},
    }
    files = site_builder.build_site_files(brief)
    html = files["index.html"]
    first = re.findall(r'<section\s+class="([^"]*)"', html)[0]
    assert "hero" in first, "Birinchi bo'lim hero bo'lishi kerak"
    assert 'id="narxlar"' in html
    assert 'id="savollar"' in html
    assert 'id="aloqa"' in html


def test_write_site_quality_has_real_passed_verdict(tmp_path):
    result = site_builder.write_site(
        "Zafar osh markazi sayti: milliy taomlar, narxlar", str(tmp_path)
    )
    q = result["quality"]
    assert q["passed"] is True, q
    assert q["warnings"] == [], q["warnings"]
    assert q["blocks"]["passed"] is True, q["blocks"]
    assert q["contrast_ok"] is True
    assert q["structure"] == {
        "title": True,
        "description": True,
        "lang": True,
        "h1": True,
        "sections": True,
    }
