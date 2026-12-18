"""92.8: dizayn studiyasi — HTML/CSS mockup (SVG o'rniga).

Tekshiriladi: ekran/brend/palitra aniqlash; 4 ekran (login, dashboard, landing,
pricing) real matnli, 12 ustunli grid'li HTML beradi, placeholder yo'q; mahalliy
shriftlar base64 bilan ichida; `build_mockup` HTML yozadi va Playwright bilan
PNG 1600x1000 render qiladi (Playwright yo'q bo'lsa skip); `figma_local_spec`
HTML yo'lida ishlaydi, SVG zaxira saqlanadi; dalil darvozasi designerdan
`mockup.html` ni talab qiladi va placeholder matnli HTML ni rad etadi.
"""
from __future__ import annotations

import json
import os
import random
import sys

import pytest
from PIL import Image

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import design_studio  # noqa: E402
import evidence_gate  # noqa: E402
import tools  # noqa: E402

LOGIN_GOAL = "login sahifa dizayni"


def _noise_png(path, width=1280, height=720):
    rng = random.Random(width * 7919 + height)
    data = rng.randbytes(width * height * 3)
    Image.frombytes("RGB", (width, height), data).save(path, "PNG")
    return str(path)


# ------------------------------------------------------------------ aniqlash


@pytest.mark.parametrize(
    "goal,screen",
    [
        ("login sahifa dizayni", "login"),
        ("dizayn qil: login form", "login"),
        ("dashboard 1440x900, to'q fon, ko'k va yashil kartalar", "dashboard"),
        ("admin panel statistikasi", "dashboard"),
        ("Kapitan Coffee uchun landing sahifa", "landing"),
        ("SaaS uchun pricing sahifasi, yashil aksent", "pricing"),
        ("tariflar va obuna sahifasi", "pricing"),
        ("yangi mahsulot uchun sayt", "landing"),
    ],
)
def test_detect_screen(goal, screen):
    assert design_studio.detect_screen(goal) == screen


@pytest.mark.parametrize(
    "goal,brand",
    [
        ("login sahifa dizayni", "Nexus"),
        ("Kapitan Coffee uchun landing sahifa", "Kapitan Coffee"),
        ("«Bahor» do'koni login sahifasi", "Bahor"),
        ("dashboard 1440x900, to'q fon, ko'k va yashil kartalar", "Nexus"),
        ("SaaS uchun pricing sahifasi", "Nexus"),
        ("Nexus Bank dashboard", "Nexus Bank"),
    ],
)
def test_detect_brand(goal, brand):
    assert design_studio.detect_brand(goal) == brand


def test_palette_uses_goal_colors_and_dark_background():
    light = design_studio.build_palette(LOGIN_GOAL)
    assert light["accent"] == design_studio.DEFAULT_PALETTE["accent"]
    assert light["bg"] == design_studio.DEFAULT_PALETTE["bg"]

    green = design_studio.build_palette("SaaS uchun pricing sahifasi, yashil aksent")
    assert green["accent"] == "#16A34A"

    hexed = design_studio.build_palette("portfolio login, aksent #FF5500")
    assert hexed["accent"] == "#FF5500"

    dark = design_studio.build_palette("dashboard, to'q fon, ko'k kartalar")
    assert design_studio._luminance(dark["bg"]) < 0.25
    assert design_studio._luminance(dark["surface"]) < 0.30
    assert dark["ink"] == design_studio.DARK_PALETTE["ink"]
    assert dark["accent"] == "#2563EB" and dark["accent2"] == design_studio.DARK_PALETTE["accent2"]


# ------------------------------------------------------------- HTML tuzilmasi


def test_login_mockup_html_has_real_content_grid_and_local_fonts():
    document = design_studio.build_mockup_html(LOGIN_GOAL)
    assert document.startswith("<!doctype html>")
    assert "grid-template-columns:repeat(12,minmax(0,1fr))" in document  # 12 ustun
    for text in (
        "Hisobingizga kiring", "sardor@kapitan.uz", "Parolni unutdingizmi?",
        "Google bilan davom etish", "Meni eslab qol", "Ro'yxatdan o'ting",
        "12 000+", "99.98%",
    ):
        assert text in document, text
    assert "data:font/woff2;base64," in document and "@font-face" in document
    assert "fonts.googleapis" not in document
    assert design_studio.find_placeholder_text(document) == []
    # Placeholder atributi ishlatilmaydi — maydonlarda real qiymat ko'rinadi.
    assert "placeholder=" not in document.lower()


@pytest.mark.parametrize(
    "goal,screen,markers",
    [
        (LOGIN_GOAL, "login", ("Hisobingizga kiring", "Kirish", "Xush kelibsiz")),
        ("dashboard 1440x900, to'q fon", "dashboard",
         ("Bosh panel", "Daromad dinamikasi", "So'nggi buyurtmalar", "Kanal ulushi")),
        ("Kapitan Coffee uchun landing sahifa", "landing",
         ("Hisobotlaringiz o'zi yig'iladi", "Tez ishga tushish", "Xavfsizlik", "Kapitan Coffee")),
        ("SaaS uchun pricing sahifasi", "pricing",
         ("Oddiy va tushunarli tariflar", "Eng ommabop", "299 000", "14 kun bepul")),
    ],
)
def test_each_screen_has_own_real_content(tmp_path, goal, screen, markers):
    result = design_studio.build_mockup(goal, str(tmp_path / screen), render=False)
    document = open(result["html_path"], encoding="utf-8").read()
    assert result["screen"] == screen
    assert result["render_ok"] is False and result["png_path"] == ""
    assert result["placeholders"] == []
    assert result["grid_columns"] == 12
    assert result["bytes"] == len(document.encode("utf-8")) and result["bytes"] > 50_000
    for marker in markers:
        assert marker in document, (screen, marker)
    tokens = result["tokens"]
    assert {"colors", "spacing", "radius", "typography", "grid"} <= set(tokens)
    assert tokens["grid"]["columns"] == 12
    assert tokens["grid"]["canvas"] == [1600, 1000]
    assert tokens["colors"]["accent"] == result["palette"]["accent"]


def test_placeholder_text_is_detected():
    clean = design_studio.build_mockup_html(LOGIN_GOAL)
    assert design_studio.find_placeholder_text(clean) == []
    dirty = clean.replace("Hisobingizga kiring", "Lorem ipsum dolor sit amet")
    assert "lorem" in design_studio.find_placeholder_text(dirty)
    assert "placeholder" in design_studio.find_placeholder_text(
        clean.replace("<body>", '<body><input placeholder="Email">')
    )


# ------------------------------------------------------------- PNG render


def test_build_mockup_renders_png_1600x1000(tmp_path):
    result = design_studio.build_mockup(LOGIN_GOAL, str(tmp_path))
    if not result["render_ok"]:
        pytest.skip("Playwright/Chromium mavjud emas — PNG render o'tkazib yuborildi")
    assert os.path.isfile(result["png_path"])
    assert Image.open(result["png_path"]).size == (1600, 1000)
    assert os.path.getsize(result["png_path"]) > 20_000
    assert os.path.isfile(result["html_path"])
    assert result["placeholders"] == []


# ------------------------------------------------------- figma_local_spec


def test_figma_local_spec_goes_html_first(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    res = tools.tool_figma_sync("", LOGIN_GOAL, mode="local")
    assert res["success"] is True
    assert res["mode"] == "local_spec" and res["synced"] is False
    assert res["screen"] == "login"
    assert res["grid_columns"] == 12
    assert res["placeholders"] == []
    assert res["mockup_path"].endswith("mockup.html") and os.path.isfile(res["mockup_path"])
    assert os.path.isfile(res["html_path"])
    assert len(res["svg_paths"]) >= 1 and all(os.path.isfile(p) for p in res["svg_paths"])
    spec = json.load(open(res["spec_path"], encoding="utf-8"))
    assert spec["mockup"]["screen"] == "login"
    assert spec["design_tokens"]["grid"]["columns"] == 12
    if res["mockup_render_ok"]:
        assert res["design"] == "local_html"
        assert res["preview_ok"] is True
        assert res["html_path"] == res["mockup_path"]
        assert res["preview_path"] == res["mockup_png"]
        assert res["mockup_png"].endswith("mockup.png")
        assert Image.open(res["preview_path"]).size == (1600, 1000)
        assert spec["design"] == "local_html"
        document = open(res["mockup_path"], encoding="utf-8").read()
        assert "Hisobingizga kiring" in document
    else:  # Playwright yo'q — SVG zaxira yo'li halol ishlaydi
        assert res["design"] == "local_svg"
        assert res["preview_path"].endswith("figma_preview_%s.png" % res["spec_path"].split("_")[-1])
        assert spec["design"] == "local_svg"


# ----------------------------------------------------------- dalil darvozasi


def _designer_workspace(tmp_path):
    ws = tmp_path / "designer"
    ws.mkdir()
    return ws


def _review_ok(ws, task_id, score=8.5):
    dest = ws / "evidence" / task_id
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "visual_review.json").write_text(
        json.dumps({"score": score, "verdict": "accept", "defects": []}), encoding="utf-8"
    )


def test_validate_html_mockup_rejects_tiny_and_placeholder(tmp_path):
    tiny = tmp_path / "tiny.html"
    tiny.write_text("<!doctype html><html><body><p>Salom</p></body></html>", encoding="utf-8")
    check = evidence_gate._validate_html_mockup(str(tiny))
    assert check["valid"] is False
    assert any("kichik" in issue for issue in check["issues"])

    real = design_studio.build_mockup_html(LOGIN_GOAL)
    good = tmp_path / "good.html"
    good.write_text(real, encoding="utf-8")
    ok = evidence_gate._validate_html_mockup(str(good))
    assert ok["valid"] is True, ok["issues"]
    assert ok["elements"] >= 10

    bad = tmp_path / "bad.html"
    bad.write_text(real.replace("Hisobingizga kiring", "Lorem ipsum"), encoding="utf-8")
    rejected = evidence_gate._validate_html_mockup(str(bad))
    assert rejected["valid"] is False
    assert any("placeholder" in issue for issue in rejected["issues"])


def test_designer_gate_requires_mockup_html_and_rejects_placeholder(tmp_path):
    ws = _designer_workspace(tmp_path)
    task_id = "task_des_928"
    png = _noise_png(ws / "render_snapshot.png")
    evidence_gate.mark_task_start(task_id, str(ws))
    _review_ok(ws, task_id)
    evidence = {"render": png, "evidence": "login sahifa mockupi"}

    # 1) HTML mockup yo'q — PASS bo'lmaydi.
    missing = evidence_gate.finalize_task(task_id, "PASS", evidence, "dizayn qil: login sahifa", str(ws))
    assert missing["status"] == "NEEDS_INSPECTION", missing
    assert "HTML mockup" in missing["evidence"], missing["evidence"]

    # 2) Vazifa papkasida mockup.html paydo bo'ldi (discovery) — PASS.
    built = design_studio.build_mockup(LOGIN_GOAL, str(ws), render=False)
    assert os.path.basename(built["html_path"]) == "mockup.html"
    passed = evidence_gate.finalize_task(task_id, "PASS", evidence, "dizayn qil: login sahifa", str(ws))
    assert passed["status"] == "PASS", passed
    copied = ws / "evidence" / task_id / "mockup.html"
    assert copied.is_file() and copied.read_text(encoding="utf-8").startswith("<!doctype html>")
    report = json.loads((ws / "evidence" / task_id / "report.json").read_text(encoding="utf-8"))
    assert report["artifacts"]["mockup"]["copy"].endswith("mockup.html")

    # 3) Placeholder matnli mockup — rad etiladi.
    placeholder_html = open(built["html_path"], encoding="utf-8").read().replace(
        "Hisobingizga kiring", "Lorem ipsum"
    )
    (ws / "mockup.html").write_text(placeholder_html, encoding="utf-8")
    broken = evidence_gate.finalize_task(task_id, "PASS", evidence, "dizayn qil: login sahifa", str(ws))
    assert broken["status"] == "NEEDS_INSPECTION", broken
    assert "placeholder" in broken["evidence"], broken["evidence"]


def test_designer_gate_accepts_site_index_for_site_goal(tmp_path):
    """92.11 (E2E topdi): sayt vazifasi -> tasks/<id>/sites/<slug>/index.html.

    Saytda CSS tashqi (`assets/styles.css`), inline `<style>` yo'q — mockup
    validatori rad etardi. Endi sayt vazifasi `index.html` ni talab qiladi.
    """
    ws = _designer_workspace(tmp_path)
    task_id = "task_des_site"
    png = _noise_png(ws / "render_snapshot.png")
    evidence_gate.mark_task_start(task_id, str(ws))
    _review_ok(ws, task_id)
    site_dir = ws / "tasks" / task_id / "sites" / "kafe"
    (site_dir / "assets").mkdir(parents=True)
    (site_dir / "assets" / "styles.css").write_text("body{margin:0}", encoding="utf-8")
    rows = "".join(
        f"<li>Taom {i} — {i * 10} 000 so'm — yangi tayyorlangan, issiq holda beriladi</li>"
        for i in range(40)
    )
    document = (
        '<!doctype html><html lang="uz"><head><meta charset="utf-8"><title>Kafe</title>'
        '<link rel="stylesheet" href="assets/styles.css"></head>'
        "<body><header><h1>Zafar Osh Markazi</h1></header>"
        f"<main><ul>{rows}</ul></main></body></html>"
    )
    (site_dir / "index.html").write_text(document, encoding="utf-8")
    evidence = {"render": png, "evidence": "Sayt yaratildi: index.html, about.html"}
    result = evidence_gate.finalize_task(
        task_id, "PASS", evidence, "Menga kafe uchun sayt yarat, menyu bilan", str(ws)
    )
    assert result["status"] == "PASS", result
    copied = ws / "evidence" / task_id / "index.html"
    assert copied.is_file() and "Zafar Osh Markazi" in copied.read_text(encoding="utf-8")
    report = json.loads((ws / "evidence" / task_id / "report.json").read_text(encoding="utf-8"))
    assert report["artifacts"]["site"]["copy"].endswith("index.html")


def test_design_mockup_goal_still_requires_inline_style_mockup(tmp_path):
    """Dizayn vazifasi (sayt emas) uchun tashqi CSS'li sahifa mockup hisoblanmaydi."""
    ws = _designer_workspace(tmp_path)
    task_id = "task_des_inline"
    png = _noise_png(ws / "render_snapshot.png")
    evidence_gate.mark_task_start(task_id, str(ws))
    _review_ok(ws, task_id)
    document = (
        '<!doctype html><html><head><link rel="stylesheet" href="a.css"></head><body>'
        + "".join(f"<p>Qator {i} — sahifa matni to'liq</p>" for i in range(80))
        + "</body></html>"
    )
    (ws / "mockup.html").write_text(document, encoding="utf-8")
    evidence = {"render": png, "evidence": "login sahifa mockup"}
    result = evidence_gate.finalize_task(task_id, "PASS", evidence, "login sahifa dizayni", str(ws))
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "mockup" in result["evidence"], result["evidence"]


def test_validate_html_page_accepts_external_css_and_rejects_placeholder(tmp_path):
    doc = (
        '<!doctype html><html><head><link rel="stylesheet" href="s.css"></head><body>'
        '<h1>Zafar Osh Markazi</h1>'
        + "".join(f"<p>Taom {i} — mazali va yangi tayyorlanadi</p>" for i in range(40))
        + "</body></html>"
    )
    good = tmp_path / "index.html"
    good.write_text(doc, encoding="utf-8")
    assert evidence_gate._validate_html_page(str(good))["valid"] is True
    bad = tmp_path / "bad.html"
    bad.write_text(doc.replace("Taom 3 — mazali", "Lorem ipsum"), encoding="utf-8")
    check = evidence_gate._validate_html_page(str(bad))
    assert check["valid"] is False and any("placeholder" in i for i in check["issues"])
    assert evidence_gate._is_site_build_goal("Menga kafe uchun sayt yarat") is True
    assert evidence_gate._is_site_build_goal("login sahifa dizayni") is False
