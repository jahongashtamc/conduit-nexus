"""`site_spec` — kompozitsiya spetsifikatsiyasi (69-bo'lim)."""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import site_builder
import site_spec


def _brief(goal="Kapitan Coffee uchun sayt: kofe va nonushta, narxlar"):
    return site_builder.parse_site_brief(goal)


def test_default_spec_is_valid():
    brief = _brief()
    spec = site_spec.default_spec(brief)
    assert site_spec.validate_spec(spec, brief) == spec
    assert spec["blocks"][0] == "hero"
    assert spec["blocks"][-1] in ("cta", "contact")
    assert 4 <= len(spec["blocks"]) <= 11
    assert spec["rhythm"] in site_spec.RHYTHM.values()


def test_default_spec_is_deterministic():
    brief = _brief()
    assert site_spec.default_spec(brief) == site_spec.default_spec(brief)


def test_eight_brands_produce_varied_orders():
    orders = set()
    for name in ("Kapitan Coffee", "Nexus Studio", "Bahor Gullari", "Sardor Barber",
                 "Toshkent Fitness", "Yangi Brend", "Alfa Ta'lim", "Omega Do'kon"):
        brief = _brief(f"{name} uchun sayt: xizmatlar, narxlar")
        orders.add(tuple(site_spec.default_spec(brief)["blocks"]))
    assert len(orders) >= 3, orders


def test_invalid_specs_are_rejected():
    brief = _brief()
    assert site_spec.validate_spec({"blocks": ["hero", "nope", "cta"]}) is None
    assert site_spec.validate_spec({"blocks": ["hero", "features", "features", "cta"]}) is None
    assert site_spec.validate_spec({"blocks": ["stats", "features", "pricing", "cta"]}) is None
    assert site_spec.validate_spec({"blocks": ["hero", "features", "pricing"]}) is None
    assert site_spec.validate_spec({"blocks": ["hero", "features", "stats", "pricing", "faq", "cta"], "theme": {"density": "huge"}})["theme"]["density"] == "regular"


def test_runner_json_is_used():
    brief = _brief()
    blocks = ["hero", "quote", "features", "pricing", "faq", "cta"]

    def runner(prompt):
        assert "faq" in prompt
        return json.dumps({"blocks": blocks, "density": "airy"})

    spec = site_spec.build_spec("brief", brief, runner=runner)
    assert spec["blocks"] == blocks
    assert spec["theme"]["density"] == "airy"
    assert spec["rhythm"] == site_spec.RHYTHM["airy"]


def test_broken_llm_output_falls_back():
    brief = _brief()
    fallback = site_spec.default_spec(brief)
    assert site_spec.build_spec("b", brief, runner=lambda _p: "kechirasiz, JSON yo'q") == fallback
    assert site_spec.build_spec("b", brief, runner=lambda _p: '{"blocks": ["hero", "x"]}') == fallback

    def boom(_p):
        raise RuntimeError("CLI yo'q")

    assert site_spec.build_spec("b", brief, runner=boom) == fallback


def test_section_flags_drop_optional_blocks():
    goal = "Kapitan Coffee uchun sayt: kofe, narxlar kerak emas, faq kerak emas"
    brief = _brief(goal)
    brief["sections"] = {"pricing": False, "faq": False, "showcase": True}
    spec = site_spec.default_spec(brief)
    assert "pricing" not in spec["blocks"]
    assert "faq" not in spec["blocks"]
    assert spec["blocks"][0] == "hero"


def test_built_site_exposes_design_spec():
    brief = _brief()
    files = site_builder.build_site_files(brief)
    assert "assets/design-spec.json" in files
    spec = json.loads(files["assets/design-spec.json"])
    assert spec["blocks"][0] == "hero"
    assert 4 <= len(spec["blocks"]) <= 11
    # Sifat bloki ham specni ko'rsatadi (UI/diagnostika uchun).
    quality = files["_quality"] if "_quality" in files else None
    if quality is None:
        quality = site_builder.site_quality(brief, files)
    assert quality["spec"]["blocks"] == spec["blocks"]
    assert quality["spec"]["density"] in site_spec.DENSITIES
