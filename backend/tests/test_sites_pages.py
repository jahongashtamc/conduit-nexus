"""75-bo'lim: ko'p sahifali sayt - ichki sahifalar va navigatsiya."""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import site_builder

GOAL = "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar, manzil"


def _build():
    brief = site_builder.parse_site_brief(GOAL)
    return brief, site_builder.build_site_files(brief)


def test_pages_exist():
    _, files = _build()
    assert "about.html" in files
    assert "contact.html" in files
    assert "index.html" in files


def test_nav_links_to_pages_and_marks_active():
    _, files = _build()
    index = files["index.html"]
    assert 'href="about.html"' in index
    assert 'href="contact.html"' in index
    about = files["about.html"]
    assert 'href="about.html" aria-current="page"' in about
    assert 'href="index.html"' not in about  # logo brend havolasi boshqacha


def test_pages_are_complete_documents():
    _, files = _build()
    for name in ("about.html", "contact.html"):
        html_text = files[name]
        assert html_text.lstrip().startswith("<!doctype html>"), name
        assert "</html>" in html_text, name
        assert "assets/styles.css" in html_text, name
        assert not re.search(r"\$[a-z_][a-z0-9_]*", html_text), name


def test_quality_reports_pages():
    brief, files = _build()
    quality = site_builder.site_quality(brief, files)
    assert quality["pages"]["count"] == 3
    assert quality["pages"]["linked"] is True


def test_pages_have_own_heading():
    """76-bo'lim: ichki sahifa o'z h1 va izohiga ega (uy bloklari takrori emas)."""
    brief = site_builder.parse_site_brief(
        "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar, yetkazib berish"
    )
    files = site_builder.build_site_files(brief)
    about = files["about.html"]
    contact = files["contact.html"]
    index = files["index.html"]
    assert "<h1>Biz haqimizda</h1>" in about
    assert "<h1>Aloqa</h1>" in contact
    assert "<h1>Biz haqimizda</h1>" not in index
    assert 'class="lede"' in about
