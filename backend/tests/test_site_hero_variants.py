"""66-bo'lim: hero variantlari — bir xil qolipdagi saytlar o'xshamasin.

Tekshiriladi: har bir variant o'z tuzilmasi bilan chiqadi (h1 bor, `$` qoldiq
yo'q), variant tanlash deterministik va turli brendlar uchun kamida 3 xil
variant beriladi, `site_quality` variantni hisobotga qo'shadi.
"""
from __future__ import annotations

import re

import pytest

import site_builder


def _brief(goal: str) -> dict:
    return site_builder.parse_site_brief(goal)


def test_parse_brief_assigns_known_hero_variant():
    brief = _brief("Kapitan Coffee uchun sayt: kofe va nonushta, narxlar")
    assert brief["hero_variant"] in site_builder.HERO_VARIANTS


@pytest.mark.parametrize("variant", site_builder.HERO_VARIANTS)
def test_each_variant_renders_own_hero(variant):
    brief = _brief("Kapitan Coffee uchun sayt: kofe va nonushta, narxlar")
    brief["hero_variant"] = variant
    files = site_builder.build_site_files(brief)
    html = files["index.html"]
    assert f'class="hero hero--{variant}' in html
    assert "<h1" in html
    leftovers = re.findall(r"\$[a-z_][a-z0-9_]*", html)
    assert leftovers == []


def test_variant_is_deterministic_for_same_brief():
    goal = "Sardor Barber uchun sayt: soch olish, soqol, narxlar"
    assert site_builder._pick_hero(_brief(goal)) == site_builder._pick_hero(_brief(goal))


def test_brands_produce_at_least_three_layouts():
    goals = [
        "Kapitan Coffee uchun sayt: kofe va nonushta",
        "Sardor Barber uchun sayt: soch olish",
        "Bahor gullar do'koni uchun sayt: buketlar",
        "Nexus Studio uchun sayt: AI agentlar",
        "Quyosh Fitness uchun sayt: mashg'ulotlar",
        "Zafar Osh Markazi uchun sayt: milliy taomlar",
        "Sardor Aliyev portfolio uchun sayt: loyihalar",
        "Advokatlar byurosi uchun sayt: xizmatlar",
    ]
    variants = {_brief(goal)["hero_variant"] for goal in goals}
    assert len(variants) >= 3, variants


def test_quality_reports_hero_variant():
    brief = _brief("Kapitan Coffee uchun sayt: kofe va nonushta, narxlar")
    files = site_builder.build_site_files(brief)
    quality = site_builder.site_quality(brief, files)
    assert quality["hero"]["variant"] == brief["hero_variant"]
    assert quality["warnings"] == []


def test_unknown_variant_falls_back_and_warns():
    brief = _brief("Kapitan Coffee uchun sayt: kofe va nonushta")
    brief["hero_variant"] = "aylanma"
    files = site_builder.build_site_files(brief)
    assert 'class="hero hero--split' in files["index.html"]
    quality = site_builder.site_quality(brief, files)
    assert any("Noma'lum hero varianti" in warning for warning in quality["warnings"])


@pytest.mark.parametrize(
    "variant,feature_class,showcase_class",
    [
        ("split", "cards", "showcase"),
        ("center", "feature-rows", "showcase"),
        ("editorial", "feature-list", "showcase showcase--stack"),
        ("band", "feature-band", "showcase showcase--strip"),
    ],
)
def test_sections_follow_hero_variant(variant, feature_class, showcase_class):
    """67-bo'lim: faqat hero emas, bo'limlar tuzilmasi ham variantga mos."""
    brief = _brief("Kapitan Coffee uchun sayt: kofe va nonushta, narxlar")
    brief["hero_variant"] = variant
    html = site_builder.build_site_files(brief)["index.html"]
    assert f'data-hero="{variant}"' in html
    assert f'class="{feature_class}"' in html
    assert f'class="{showcase_class}"' in html
    assert re.findall(r"\$[a-z_][a-z0-9_]*", html) == []


def test_variant_containers_do_not_mix():
    brief = _brief("Kapitan Coffee uchun sayt: kofe va nonushta")
    brief["hero_variant"] = "center"
    html = site_builder.build_site_files(brief)["index.html"]
    assert 'class="feature-rows"' in html
    assert 'class="cards"' not in html
    assert 'class="feature-list"' not in html
