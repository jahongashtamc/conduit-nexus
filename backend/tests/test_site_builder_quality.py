"""Sayt generatori sifati: brend, soha, taklif, tuzilma va o'lchanadigan sifat.

Nega kerak: foydalanuvchi "Kapitan Coffee uchun sayt" deb yozsa, generator
"Nova Studio" agentlik saytini berardi (brend ham, soha ham noto'g'ri), va
hamma sayt bir xil tartibda chiqardi. Bu testlar shu uch nuqsonni qulflaydi.
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import site_builder


def test_brand_and_niche_from_natural_phrase():
    brief = site_builder.parse_site_brief(
        "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar va FAQ kerak, brend rangi #C99A47"
    )
    assert brief["brand"] == "Kapitan Coffee"
    assert brief["niche"] == "restaurant"
    assert brief["overrides"]["brand"] is True
    assert brief["theme"]["colors"]["accent"] == "#C99A47"


def test_brand_keeps_capitalised_second_word():
    brief = site_builder.parse_site_brief(
        "Nexus Studio uchun AI agentlar studiyasi sayti: xizmatlar, portfel, narxlar"
    )
    assert brief["brand"] == "Nexus Studio"
    assert brief["niche"] == "agency"


def test_offer_from_request_reaches_subhead_and_html():
    goal = "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar va FAQ kerak"
    brief = site_builder.parse_site_brief(goal)
    assert brief["offer"] == "kofe va nonushta"
    assert "kofe va nonushta" in brief["subhead"].lower()
    files = site_builder.build_site_files(brief)
    assert "kofe va nonushta" in files["index.html"].lower()


def test_layout_changes_section_order():
    # 60-bo'lim: standart super sayt immersive layout beradi; tuzilma
    # variantlarini tekshirish uchun ataylab "oddiy sayt" (opt-out).
    shop = site_builder.build_site_files(
        site_builder.parse_site_brief(
            "menga oddiy sayt kerak: onlayn do'kon, katalog, mahsulot va narxlar bilan"
        )
    )["index.html"]
    portfolio = site_builder.build_site_files(
        site_builder.parse_site_brief(
            "menga oddiy sayt kerak: portfolio, frontend dasturchiman"
        )
    )["index.html"]

    # Katalog: narxlar imkoniyatlardan OLDIN. Portfolio: iqtibos imkoniyatlardan oldin.
    assert shop.index('id="narxlar"') < shop.index('id="imkoniyatlar"')
    assert portfolio.index('class="quote') < portfolio.index('id="imkoniyatlar"')
    # Portfolio narx so'ramagan, shuning uchun narx bo'limi umuman chiqmaydi.
    assert 'id="narxlar"' not in portfolio


def test_editor_script_is_opt_in(tmp_path):
    result = site_builder.write_site("Nexus Studio uchun agentlik sayti", str(tmp_path))
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    editor = (tmp_path / "assets" / "editor.js").read_text(encoding="utf-8")
    meta = json.loads((tmp_path / "site.json").read_text(encoding="utf-8"))

    assert "assets/editor.js" in html
    # Skript faqat ?edit=1 da ishlaydi, oddiy tashrifda sahifa statik qoladi.
    assert "edit=1" in editor and "contenteditable" in editor
    assert meta["editable"] is True
    assert result["quality"]["assets_ok"] is True


def test_no_unresolved_placeholders(tmp_path):
    site_builder.write_site("Kapitan Coffee uchun sayt: kofe va nonushta, narxlar", str(tmp_path))
    html_text = (tmp_path / "index.html").read_text(encoding="utf-8")
    # shablon joyi to'ldirilmasa sahifada "$primary" kabi matn qolib ketadi
    # (haqiqiy hodisa: sarlavhadagi tugma shunday chiqqan edi).
    assert not re.search(r"\$[a-z_][a-z0-9_]*", html_text), "to'ldirilmagan shablon joyi qoldi"


def test_quality_block_is_measured_not_guessed(tmp_path):
    result = site_builder.write_site("Zafar osh markazi sayti: milliy taomlar, narxlar", str(tmp_path))
    quality = result["quality"]

    assert quality["contrast_ok"] is True, quality["warnings"]
    assert quality["ink_ratio"] >= 4.5
    assert quality["tokens_ok"] is True
    assert quality["structure"] == {
        "title": True, "description": True, "lang": True, "h1": True, "sections": True,
    }
    assert quality["warnings"] == []
    assert quality["layout"] in site_builder.LAYOUTS


def test_barber_brief_is_not_a_grocery_shop():
    """65-bo'lim: "Barber Shop" ichidagi "shop" do'kon nishasini tanlardi."""
    brief = site_builder.parse_site_brief(
        "Barber Shop Sardor uchun sayt: soch olish, soqol, bolalar uchun, narxlar"
    )
    assert brief["niche"] == "barber"
    assert brief["label"] == "Sartaroshxona"
    html = site_builder.build_site_files(brief)["index.html"]
    assert "Xizmat narxlari" in html
    assert "SLA kafolati" not in html


def test_barber_pricing_preset_replaces_saas_plans():
    brief = site_builder.parse_site_brief("Sartaroshxona uchun sayt: soch va soqol, narxlar")
    html = site_builder.build_site_files(brief)["index.html"]
    for needle in ("Soch olish", "80 000", "Soch + soqol", "Bolalar uchun"):
        assert needle in html, needle
    assert "foydalanuvchi" not in html
