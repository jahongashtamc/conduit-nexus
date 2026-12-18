"""92.11: Referens rasm -> dizayn (dizayn tashlansa, shundan HTML/CSS mockup).

Operator: "men senga dizayn tashasam qilib bera olasanmi". Bu testlar vision
tahlil (stub runner), palitra ko'chirish, ekran/sarlavha va xato yo'lini qulflaydi.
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
import tools  # noqa: E402


def _noise_png(path, width=640, height=400):
    rng = random.Random(width * 31 + height)
    Image.frombytes("RGB", (width, height), rng.randbytes(width * height * 3)).save(path, "PNG")
    return str(path)


VISION_PAYLOAD = {
    "screen": "login",
    "brand": "Bahor",
    "headline": "Xush kelibsiz, qaytdingizmi?",
    "colors": {
        "background": "#F3F1EC", "surface": "#FFFFFF", "accent": "#7A1F2B",
        "accent2": "#B08968", "ink": "#1A1A1A", "muted": "#6B6B6B",
    },
}


def _runner(stdout: str, returncode: int = 0, stderr: str = ""):
    def run(argv, timeout):
        run.argv = argv
        return {"returncode": returncode, "stdout": stdout, "stderr": stderr}
    return run


def test_normalize_reference_filters_bad_fields():
    ref = design_studio.normalize_reference({
        "screen": "LOGIN", "brand": "  Bahor  ", "headline": "Salom   dunyo",
        "colors": {"background": "#f3f1ec", "accent": "rgb(1,2,3)", "ink": "#1A1A1A", "muted": "#abc"},
    })
    assert ref["screen"] == "login"
    assert ref["brand"] == "Bahor"
    assert ref["headline"] == "Salom dunyo"
    assert ref["colors"]["background"] == "#F3F1EC"
    assert ref["colors"]["ink"] == "#1A1A1A"
    assert ref["colors"]["muted"] == "#AABBCC"
    assert "accent" not in ref["colors"]
    assert design_studio.normalize_reference("not a dict")["screen"] == ""


def test_palette_from_reference_maps_colors_and_line():
    base = design_studio.build_palette("login sahifa dizayni")
    palette = design_studio.palette_from_reference(
        {"colors": {"background": "#101418", "surface": "#181D25", "accent": "#35D0BA", "ink": "#EDF0F5"}},
        base,
    )
    assert palette["bg"] == "#101418"
    assert palette["surface"] == "#181D25"
    assert palette["accent"] == "#35D0BA"
    assert palette["ink"] == "#EDF0F5"
    assert palette["muted"] == design_studio.DARK_PALETTE["muted"]  # referensda yo'q; qora fon uchun mos muted
    assert palette["line"].startswith("rgba(255,255,255")
    assert palette["accent_ink"] in ("#FFFFFF", "#0B1220")


def test_palette_from_reference_without_colors_keeps_base():
    base = design_studio.build_palette("login sahifa dizayni")
    palette = design_studio.palette_from_reference({}, base)
    assert palette["accent"] == base["accent"]
    assert palette["bg"] == base["bg"]
    assert palette["line"] == "rgba(20,22,26,0.10)"


def test_describe_reference_parses_fenced_vision_json(tmp_path):
    image = _noise_png(tmp_path / "design.png")
    stdout = "Mana tahlil:\n```json\n" + json.dumps(VISION_PAYLOAD, ensure_ascii=False) + "\n```\n"
    runner = _runner(stdout)
    result = design_studio.describe_reference(image, "login sahifa", runner=runner)
    assert "error" not in result, result
    assert result["screen"] == "login"
    assert result["brand"] == "Bahor"
    assert result["colors"]["accent"] == "#7A1F2B"
    assert "--file" in runner.argv and image in runner.argv


@pytest.mark.parametrize(
    "result,needle",
    [
        ({"returncode": 1, "stdout": "", "stderr": "boom"}, "CLI xato kodi"),
        ({"returncode": 0, "stdout": "matn, JSON yo'q", "stderr": ""}, "JSON qaytarmadi"),
    ],
)
def test_describe_reference_errors_are_reported(tmp_path, result, needle):
    image = _noise_png(tmp_path / "design.png")
    out = design_studio.describe_reference(image, runner=lambda argv, timeout: result)
    assert out.get("error") and needle in out["error"]


def test_describe_reference_missing_or_blank_image(tmp_path):
    out = design_studio.describe_reference(str(tmp_path / "yo'q.png"), runner=lambda a, t: {})
    assert "rasm topilmadi" in out["error"]
    blank = tmp_path / "blank.png"
    Image.new("RGB", (320, 240), (255, 255, 255)).save(blank)
    out = design_studio.describe_reference(str(blank), runner=lambda a, t: {})
    assert "bo'sh yoki o'qilmaydi" in out["error"]


def test_build_from_reference_applies_screen_palette_headline(tmp_path):
    image = _noise_png(tmp_path / "ref.png")
    out = design_studio.build_from_reference(
        image, "dizayn", out_dir=str(tmp_path / "out"), render=False, reference=VISION_PAYLOAD
    )
    assert out["ok"] is True and out["render_ok"] is False
    assert out["screen"] == "login"
    assert out["brand"] == "Bahor"
    assert out["palette"]["accent"] == "#7A1F2B"
    assert out["palette"]["bg"] == "#F3F1EC"
    assert out["reference_error"] == ""
    document = open(out["html_path"], encoding="utf-8").read()
    assert "Xush kelibsiz, qaytdingizmi?" in document
    assert "<h1>Xush kelibsiz, qaytdingizmi?</h1>" in document  # h1 almashtirildi
    assert "Ishingizni bir joyda jamlang" not in document      # standart h1 ketdi
    assert design_studio.find_placeholder_text(document) == []
    assert out["placeholders"] == []


def test_build_from_reference_end_to_end_with_stub_runner(tmp_path):
    image = _noise_png(tmp_path / "ref.png")
    runner = _runner(json.dumps(VISION_PAYLOAD))
    out = design_studio.build_from_reference(
        image, "login dizayni", out_dir=str(tmp_path / "out"), render=False, runner=runner
    )
    assert out["screen"] == "login" and out["brand"] == "Bahor"
    assert out["palette"]["accent"] == "#7A1F2B"
    assert out["reference"]["colors"]["accent"] == "#7A1F2B"
    assert os.path.isfile(out["html_path"])


def test_build_from_reference_falls_back_without_vision(tmp_path):
    image = _noise_png(tmp_path / "ref.png")
    out = design_studio.build_from_reference(
        image, "dashboard 1440x900, to'q fon", out_dir=str(tmp_path / "out"), render=False,
        reference={"error": "vision CLI topilmadi"},
    )
    assert out["screen"] == "dashboard"          # goal dan
    assert out["palette"]["bg"] == "#111827"     # goal ("to'q fon") dan
    assert out["reference_error"] == "vision CLI topilmadi"
    assert out["reference"] == {}


def test_find_reference_image_resolves_from_text(tmp_path):
    image = _noise_png(tmp_path / "skrinshot.png")
    assert tools._find_reference_image(f"shu dizaynni qil: {image}") == os.path.abspath(image)
    assert tools._find_reference_image("login sahifa dizayni") == ""


def test_tool_figma_sync_uses_reference_image(tmp_path, monkeypatch):
    image = _noise_png(tmp_path / "mockup_ref.png")
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    monkeypatch.setattr(
        design_studio, "describe_reference",
        lambda *args, **kwargs: {**VISION_PAYLOAD, "image": image, "model": "stub", "seconds": 0.01},
    )
    res = tools.tool_figma_sync("", f"login sahifa dizayni, referens: {image}", mode="local")
    assert res["success"] is True
    assert res["reference_image"] == os.path.abspath(image)
    assert res["reference"]["colors"]["accent"] == "#7A1F2B"
    assert res["design_tokens"]["colors"]["accent"] == "#7A1F2B"
    assert res["screen"] == "login"
    spec = json.load(open(res["spec_path"], encoding="utf-8"))
    assert spec["mockup"]["reference_image"] == os.path.abspath(image)


def test_palette_from_reference_fixes_broken_contrast():
    """Jonli referensda vision bg va ink ni bir xil berdi — matn ko'rinmasdi."""
    base = design_studio.build_palette("login sahifa dizayni")
    palette = design_studio.palette_from_reference(
        {"colors": {"background": "#111111", "surface": "#F7F5F2", "accent": "#1E3A8A",
                    "ink": "#111111", "muted": "#6B7280"}},
        base,
    )
    assert palette["ink"] == "#EDF0F5"                      # ink bg dan ajraldi
    assert design_studio._luminance(palette["surface"]) < 0.25  # surface temaga mos (dark)
    assert design_studio._contrast_ratio(palette["ink"], palette["bg"]) > 7
    assert design_studio._contrast_ratio(palette["muted"], palette["bg"]) >= 4.5
    # aksent qora fonga juda yaqin edi — ohang saqlanib oqartirildi, kontrast o'sdi
    assert palette["accent"] != "#1E3A8A"
    assert design_studio._contrast_ratio(palette["accent"], palette["bg"]) >= 3.5
    assert design_studio._contrast_ratio(palette["accent_ink"], palette["accent"]) >= 4.5
    # light temada: ink bg bilan bir xil bo'lsa — standart ink qo'yiladi
    light = design_studio.palette_from_reference(
        {"colors": {"background": "#F6F5F2", "ink": "#F6F5F2"}}, base
    )
    assert light["ink"] == design_studio.DEFAULT_PALETTE["ink"]
    assert light["accent"] == base["accent"]


def test_palette_from_reference_separates_identical_surface_and_bg():
    base = design_studio.build_palette("login sahifa dizayni")
    palette = design_studio.palette_from_reference(
        {"colors": {"background": "#0A0A0A", "surface": "#0A0A0A", "accent": "#2563EB",
                    "ink": "#FFFFFF", "muted": "#9CA3AF"}},
        base,
    )
    assert palette["surface"] != palette["bg"]
    assert design_studio._luminance(palette["surface"]) < 0.25
    assert design_studio._contrast_ratio(palette["surface"], palette["bg"]) > 1.05
