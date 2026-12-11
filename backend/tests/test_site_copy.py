"""Sayt matni LLM qatlami (62b-bo'lim) — oflayn testlar.

Haqiqiy CLI engine chaqirilmaydi: runner in'ektsiya qilinadi yoki
`site_copy.generate_copy` monkeypatch qilinadi. Bu testlar uch qayd etilgan
xatoni qulflaydi: `.cmd` shim, ko'p qatorli prompt kesilishi, `quote`
dict/tuple nomuvofiqligi.
"""
from __future__ import annotations

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import site_builder  # noqa: E402
import site_copy  # noqa: E402

PAYLOAD = {
    "brand": "Bahor gullar",
    "label": "Gul do'koni",
    "headline": "Har bir buket — o'z hikoyasi bilan",
    "subhead": "Yangi gullar har kuni, to'y va tug'ilgan kun uchun buyurtma.",
    "primary": "Buyurtma berish",
    "secondary": "Narxlar",
    "stats": [["10+", "yil tajriba"], ["5000+", "buket"], ["24/7", "qabul"], ["1 kun", "yetkazish"]],
    "features": [
        {"icon": "leaf", "title": "Yangi gullar", "text": "Har kuni yangilanadi."},
        {"icon": "truck", "title": "Yetkazib berish", "text": "Shahar bo'ylab 1 kunda."},
        {"icon": "heart", "title": "To'y gullari", "text": "Bezak va buketlar."},
    ],
    "showcase": [["To'y buketi", "Oq atirgul"], ["Bahor", "Lola va nargis"], ["Sovg'a", "Quti kompozitsiya"]],
    "quote": {"text": "Buket aytgandan ham chiroyli chiqdi.", "author": "Dilnoza", "role": "Mijoz"},
    "faq": [["Qancha vaqtda?", "1 kun."], ["To'lov?", "Naqd yoki karta."], ["Rasm yuborsam?", "Ha, Telegram."]],
}


def test_normalize_builds_template_shapes():
    brief = site_copy.normalize(PAYLOAD)
    assert brief is not None
    assert brief["headline"].startswith("Har bir buket")
    # Template `brief["quote"][0..2]` deb indekslaydi: dict emas, tuple bo'lishi shart.
    assert isinstance(brief["quote"], tuple) and len(brief["quote"]) == 3
    assert brief["quote"][1] == "Dilnoza"
    assert len(brief["stats"]) == 4 and len(brief["features"]) == 3
    assert len(brief["showcase"]) == 3 and len(brief["faq"]) == 3
    assert brief["features"][0][0] in site_copy.ICONS


def test_normalize_rejects_incomplete_payload():
    bad = dict(PAYLOAD)
    bad.pop("headline")
    assert site_copy.normalize(bad) is None
    no_quote = dict(PAYLOAD)
    no_quote["quote"] = {"text": "", "author": ""}
    assert site_copy.normalize(no_quote) is None


def test_extract_json_ignores_prose_and_handles_braces_in_strings():
    text = 'Mana natija:\n```json\n' + json.dumps({"a": "}", "b": 1}) + "\n```\nTayyor."
    assert site_copy.extract_json(text) == {"a": "}", "b": 1}
    assert site_copy.extract_json("JSON yo'q") is None


def test_generate_copy_uses_injected_runner():
    captured = {}

    def runner(prompt):
        captured["prompt"] = prompt
        return json.dumps(PAYLOAD)

    copy = site_copy.generate_copy("Gul do'koni uchun sayt", {}, runner=runner)
    assert copy is not None and copy["source"] == "llm"
    assert "headline" in captured["prompt"] and "faq" in captured["prompt"]


def test_generate_copy_falls_back_on_broken_output():
    assert site_copy.generate_copy("Sayt", {}, runner=lambda prompt: "javob bermadi") is None
    assert site_copy.generate_copy("Sayt", {}, runner=lambda prompt: '{"headline": "x"}') is None


def test_write_site_without_llm_never_calls_engine(tmp_path, monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("LLM chaqirilmasligi kerak edi")

    monkeypatch.setattr(site_copy, "generate_copy", boom)
    result = site_builder.write_site("Kapitan Coffee uchun sayt: kofe va nonushta", str(tmp_path / "site"))
    assert result["copy_source"] == "template"
    assert result["brief"]["headline"]


def test_write_site_with_llm_applies_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(
        site_copy, "generate_copy", lambda goal, brief, runner=None: dict(PAYLOAD, source="llm")
    )
    result = site_builder.write_site(
        "Bahor gullar dokoni uchun sayt", str(tmp_path / "site"), llm_copy=True
    )
    assert result["copy_source"] == "llm"
    html = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert PAYLOAD["headline"] in html
    assert PAYLOAD["brand"] in html
    # 62-bo'lim: rasmlar kod bilan generatsiya qilinadi, LLM matni bilan birga.
    assert html.count("<img") >= 4


def test_prompt_carries_schema_and_icon_list():
    prompt = site_copy.build_prompt("Gul do'koni", {"brand": "X", "label": "Gul"})
    for key in ("brand", "headline", "subhead", "stats", "features", "showcase", "quote", "faq"):
        assert key in prompt
    assert "leaf" in prompt and "sparkles" in prompt
