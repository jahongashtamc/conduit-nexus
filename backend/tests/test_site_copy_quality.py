"""92.5: sayt kontenti — nisha matni, shablon so'zlarni yo'q qilish.

Tekshiriladi: har nishada o'z `hero_badge/note/features_*/cta_*` matni bor;
qotib qolgan SaaS shabloni (GENERIC_COPY) hech bir nishada chiqmaydi va
`site_quality` uni ushlaydi; kafe saytida CTA "Stol band qilish"; nav'da
bitta aloqa havolasi; LLM matni yoqilganda `copy_source` "llm" yoziladi.

Tashqi LLM va tarmoq chaqirilmaydi (runner/monkeypatch, `CONDUIT_SITE_COPY=0`).
"""
from __future__ import annotations

import html
import os
import re
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import site_builder  # noqa: E402
import site_copy  # noqa: E402
import site_store  # noqa: E402

COPY_FIELDS = (
    "hero_badge", "note", "features_title", "features_lede",
    "cta_title", "cta_text", "contact_hint",
)

# Har nisha uchun tabiiy talab (detect_niche aynan shu nishani topishi shart).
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

KAFE_COPY = {
    "brand": "Kapitan Coffee",
    "label": "Kafe",
    "headline": "Ertalabki kofe — nonushta bilan birga",
    "subhead": "Tandir non, uy murabbosi va specialty kofe. Metro yonida, ertalab 8:00 dan.",
    "primary": "Stol band qilish",
    "secondary": "Menyuni ko'rish",
    "stats": [["8:00", "Eshik ochilishi"], ["12", "Nonushta turi"], ["4.8", "Mehmon bahosi"], ["15", "Daqiqada tayyor"]],
    "features": [
        {"icon": "leaf", "title": "Tandir non", "text": "Har kuni ertalab o'zimizda yopiladi."},
        {"icon": "clock", "title": "Tez nonushta", "text": "Buyurtma 15 daqiqada stolda."},
        {"icon": "users", "title": "Oilaviy burchak", "text": "Bolalar menyusi va keng stollar."},
    ],
    "showcase": [
        ["Nonushta to'plami", "Tuxum, pishloq va ko'kat"],
        ["Tandir non", "Har kuni yangi yopilgan"],
        ["Filtr kofe", "Efiopiya va Kolumbiya donalari"],
    ],
    "quote": {"text": "Ertalabki nonushta uchun eng yaxshi joy.", "author": "Dilshod", "role": "Mijoz"},
    "faq": [
        ["Stol band qilish kerakmi?", "Ertalab shart emas, kechqurun tavsiya qilamiz."],
        ["Yetkazib berasizmi?", "Ha, 3 km radiusda."],
        ["To'lov qanday?", "Karta va naqd."],
    ],
    "hero_badge": "Bugun ertalabki menyu — 12 tur",
    "note": "Ertalab 8:00–11:00 nonushta to'plami.",
    "features_title": "Nega Kapitan Coffee",
    "features_lede": "Non, kofe va tezlik — ertalabki eng muhim uchta narsa.",
    "cta_title": "Stol band qilish",
    "cta_text": "Telegram orqali yozing — kechki stolni darhol tasdiqlaymiz.",
}


def _build(goal: str):
    brief = site_builder.parse_site_brief(goal)
    files = site_builder.build_site_files(brief)
    return brief, files


def _nav_block(html_text: str) -> str:
    match = re.search(r'<nav class="nav-links" id="navLinks"[^>]*>(.*?)</nav>', html_text, re.S)
    assert match, "nav-links bloki topilmadi"
    return match.group(1)


def _nav_links(nav_html: str):
    links = re.findall(r"<a [^>]*href=\"([^\"]*)\"[^>]*>(.*?)</a>", nav_html, re.S)
    return [(href, html.unescape(re.sub(r"<[^>]+>", "", label).strip())) for href, label in links]


def _aloqa_links(nav_html: str):
    """Nav ichidagi "Aloqa" deb nomlangan havolalar (aloqa sahifasi/bo'limi)."""
    return [(href, label) for href, label in _nav_links(nav_html) if "aloqa" in label.lower()]


def test_every_niche_has_own_copy_fields():
    for niche, content in site_builder.NICHES.items():
        for field in COPY_FIELDS:
            assert isinstance(content.get(field), str) and content[field].strip(), (niche, field)
    titles = {content["cta_title"] for content in site_builder.NICHES.values()}
    assert len(titles) >= 8, titles


@pytest.mark.parametrize("niche", sorted(NICHE_GOALS))
def test_niche_copy_reaches_html_without_generic_phrases(niche):
    brief, files = _build(NICHE_GOALS[niche])
    assert brief["niche"] == niche
    html_text = files["index.html"]
    for field in ("hero_badge", "note", "features_title", "features_lede", "cta_title"):
        assert html.escape(brief[field]) in html_text, (niche, field)
    lowered = html_text.lower()
    hits = [phrase for phrase in site_builder.GENERIC_COPY if phrase.lower() in lowered]
    assert hits == [], hits
    quality = site_builder.site_quality(brief, files)
    assert quality["copy"] == {"source": "template", "generic": []}
    assert not any("Shablon matni" in warning for warning in quality["warnings"])


def test_kafe_goal_brief_has_own_cta_and_contact_hint():
    brief, files = _build("menga kafe uchun sayt yarat, menyu bilan")
    assert brief["niche"] == "restaurant"
    assert brief["cta_title"] == "Stol band qilish"
    html_text = files["index.html"]
    assert "<h2>Stol band qilish</h2>" in html_text
    # Aloqa ma'lumoti berilmagan: shablon "24 soat ichida" emas, nisha ish vaqti.
    assert html.escape(brief["contact_hint"]) in html_text
    for page_name in ("about.html", "contact.html"):
        page = files[page_name].lower()
        assert not [p for p in site_builder.GENERIC_COPY if p.lower() in page], page_name


def test_nav_has_single_contact_link():
    brief, files = _build("menga kafe uchun sayt yarat, menyu bilan")
    html_text = files["index.html"]
    assert "Aloqa sahifasi" not in html_text
    nav_html = _nav_block(html_text)
    links = _aloqa_links(nav_html)
    assert len(links) == 1, links
    href, label = links[0]
    assert href == "contact.html" and label == "Aloqa"
    # Nav'da bo'lim langariga (#aloqa) aloqa havolasi qolmadi — bitta sahifa havolasi.
    assert 'href="#aloqa"' not in nav_html
    # Sahifaning o'zida #aloqa langari saqlanadi (hero tugmasi uchun).
    assert 'href="#aloqa"' in html_text
    # Aloqa sahifasida ham xuddi shu yakka havola faol belgilanadi.
    contact_nav = _nav_block(files["contact.html"])
    assert len(_aloqa_links(contact_nav)) == 1
    assert 'href="contact.html" aria-current="page"' in contact_nav


def test_generic_copy_is_detected_by_quality():
    brief, files = _build("menga kafe uchun sayt yarat, menyu bilan")
    files = dict(files)
    files["index.html"] = files["index.html"].replace("</main>", "<p>Birinchi qadam bepul</p></main>")
    quality = site_builder.site_quality(brief, files)
    assert quality["copy"]["generic"] == ["Birinchi qadam bepul"]
    assert any("Shablon matni qoldi" in warning for warning in quality["warnings"])


def test_llm_copy_fields_roundtrip():
    copy = site_copy.normalize(KAFE_COPY)
    assert copy is not None
    assert copy["hero_badge"] == KAFE_COPY["hero_badge"]
    assert copy["cta_title"] == "Stol band qilish"
    brief = site_builder.parse_site_brief("menga kafe uchun sayt yarat, menyu bilan")
    applied = site_copy.apply_copy(brief, copy)
    assert applied["copy_source"] == "llm"
    assert applied["cta_title"] == KAFE_COPY["cta_title"]
    assert applied["features_title"] == KAFE_COPY["features_title"]
    assert applied["note"] == KAFE_COPY["note"]


def test_llm_prompt_asks_for_section_copy():
    prompt = site_copy.build_prompt("Kapitan Coffee uchun sayt", {"brand": "Kapitan Coffee", "label": "Kafe"})
    for key in ("hero_badge", "note", "features_title", "features_lede", "cta_title", "cta_text"):
        assert key in prompt


def test_write_site_with_llm_sets_copy_source_and_fields(tmp_path, monkeypatch):
    monkeypatch.setattr(
        site_copy, "generate_copy", lambda goal, brief, runner=None: dict(KAFE_COPY, source="llm")
    )
    result = site_builder.write_site(
        "menga kafe uchun sayt yarat, menyu bilan", str(tmp_path / "site"), llm_copy=True
    )
    assert result["copy_source"] == "llm"
    assert result["quality"]["copy"] == {"source": "llm", "generic": []}
    html_text = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert html.escape(KAFE_COPY["hero_badge"]) in html_text
    assert "<h2>Stol band qilish</h2>" in html_text
    assert KAFE_COPY["brand"] in html_text
    assert "Aloqa sahifasi" not in html_text
    links = _aloqa_links(_nav_block(html_text))
    assert len(links) == 1 and links[0][0] == "contact.html"


def test_site_copy_env_default_is_on(tmp_path, monkeypatch):
    """`CONDUIT_SITE_COPY` berilmasa LLM matni standart yoqilgan bo'lishi shart."""
    monkeypatch.delenv("CONDUIT_SITE_COPY", raising=False)

    class _Stop(Exception):
        pass

    seen = {}

    def fake_write_site(goal, target, agent="designer", **kwargs):
        seen.update(kwargs)
        raise _Stop()

    monkeypatch.setattr(site_builder, "write_site", fake_write_site)
    with pytest.raises(_Stop):
        site_store.generate_site("menga kafe uchun sayt yarat", root=str(tmp_path))
    assert seen.get("llm_copy") is True
