"""100.2: o'zbekcha qo'shimchali so'rovlar arxetipni topadi.

Ildiz sabab (o'lchangan, 2026-12-25): `_keyword_hit` ASCII kalit so'zlarni
so'z chegarasi bilan qidirardi (`(?<![a-z0-9])klinika(?![a-z0-9])`). O'zbek tili
agglyutinativ: "klinikasi", "stomatologiya", "kafesi", "restoranimiz",
"avtosalonim" — chegarani buzadi, moslik yo'q. Natijada 16 real so'rovdan
9 tasi arxetipsiz (legacy oqim) qolardi: sayt "umumiy" shablon bilan chiqardi.
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import site_archetypes  # noqa: E402


@pytest.mark.parametrize(
    "goal,expected",
    [
        ("kafesi uchun sayt", "restaurant_cafe"),
        ("restoranimiz uchun sayt", "restaurant_cafe"),
        ("qurilish kompaniyasi sayti", "real_estate"),
        ("nur stomatologiyasi", "medical_beauty"),
        ("tish klinikasi", "medical_beauty"),
        ("xususiy klinika", "medical_beauty"),
        ("onlayn kurs", "edtech_course"),
        ("sport zalim", "fitness_sports"),
        ("mehmonxona", "travel"),
        ("avtosalonim", "automotive"),
        ("internet magazin", "ecommerce_fashion"),
        ("onlayn do'kon", "ecommerce_fashion"),
        ("sayohat agentligi", "travel"),
        ("fitness klubi", "fitness_sports"),
        ("Toshkent markazida stomatologiya klinikasi uchun sayt yarat", "medical_beauty"),
    ],
)
def test_uzbek_suffixed_keywords_detect_archetype(goal, expected):
    assert site_archetypes.detect_archetype(goal) == expected


@pytest.mark.parametrize(
    "goal",
    [
        "shaxsiy blogim",
        "ob-havo ilovasi",
        "musiqa pleer",
        "stul kursi",       # "kurs" + "i" — edtech bo'lmasligi kerak
        "spam xabarlar",    # "spa" (3 harf) aniq so'z bo'yicha qoladi
        "salom dunyo sahifasi",
    ],
)
def test_no_false_archetype_on_non_matching_requests(goal):
    assert site_archetypes.detect_archetype(goal) == ""


def test_finance_rate_request_goes_to_fintech_not_edtech():
    """"valyuta kursi" — "kursi" emas, "valyuta" bo'yicha fintech bo'lishi kerak."""
    assert site_archetypes.detect_archetype("valyuta kursi va bank xizmatlari") == "fintech_banking"


def test_short_keywords_stay_exact():
    """"ai", "pc", "spa", "gym" — qisqa kalitlar qo'shimcha bilan moslashmaydi."""
    assert site_archetypes.detect_archetype("ai platforma") == "saas_ai"
    assert site_archetypes.detect_archetype("pc yig'ish") == "hardware_pc"
    assert site_archetypes.detect_archetype("spam xabarlar") == ""
