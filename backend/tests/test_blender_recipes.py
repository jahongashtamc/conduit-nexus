"""92.11b: deterministik 3D retseptlar va yig'ilganlik (assembly) tekshiruvi.

Nega: E2E-1 (task_35ea2fc4) da sculptor LLM skripti `primitive_cube_add(size=1)`
dan keyin `obj.scale = size/2` yozgan -> qismlar yarim o'lchamda qolib, "exploded"
ko'rindi (vizual 5.0/7). Endi:
  - `stul` / `stol` uchun tayyor retsept (`recipe:stul`, `recipe:stol`) — LLM'siz;
  - `nexus_assembly_check` wrapper ichida qismlar yig'ilganini AABB bo'yicha tekshiradi;
  - shartnoma matni exploded va `size/2` ni aniq taqiqlaydi.
"""
from __future__ import annotations

import os
import sys

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import app_adapter  # noqa: E402
import blender_recipes  # noqa: E402
import blender_standards  # noqa: E402
import tools  # noqa: E402


def _recipes():
    return sorted(blender_recipes.RECIPES.items())


def test_recipe_aliases_resolve():
    assert blender_recipes.find_recipe("3D stul modelini yaratib render qil") == "chair"
    assert blender_recipes.find_recipe("Menga stol yasab ber") == "table"
    assert blender_recipes.find_recipe("robot yarat") is None
    assert blender_recipes.is_recipe_code("recipe:stul") == "chair"
    assert blender_recipes.is_recipe_code("recipe:table") == "table"
    assert blender_recipes.is_recipe_code("recipe:yo'q") is None
    assert blender_recipes.is_recipe_code("import bpy\n") is None


def test_recipe_sources_compile_and_use_full_scale():
    for key, recipe in _recipes():
        source = blender_recipes.build_source(key)
        compile(source, f"recipe_{key}.py", "exec")
        assert "obj.scale = (size[0], size[1], size[2])" in source
        assert "size[0] / 2" not in source and "size[0]/2" not in source
        assert "def _box(" in source and "def _mat(" in source
        assert source.rstrip().endswith("build()")
        assert f"# {len(recipe['parts'])}" in source or "retsepti" in source


def test_recipes_are_assembled_and_rich():
    for key, recipe in _recipes():
        parts = recipe["parts"]
        names = [name for name, _size, _center, _mat in parts]
        assert len(parts) >= 8, key
        assert len(set(names)) == len(names), key
        assert len(recipe["materials"]) >= 3, key
        assert all(mat_key in recipe["materials"] for _n, _s, _c, mat_key in parts), key
        boxes = blender_standards.parts_boxes_from_recipe(
            [(name, size, center) for name, size, center, _m in parts]
        )
        report = blender_standards.assembly_report(boxes)
        assert report["connected"] is True and report["components"] == 1, (key, report)
        assert report["floating"] == []
        # real metr o'lchamlar: qism 1 sm dan 2 m gacha
        for _name, size, _center, _m in parts:
            assert all(0.005 <= value <= 2.0 for value in size), (key, _name, size)


def test_assembly_report_detects_exploded_parts():
    boxes = [
        ("Baza", (0.0, 0.0, 0.0), (0.5, 0.5, 0.5)),
        ("Havoda", (0.0, 0.0, 0.95), (0.5, 0.5, 1.05)),   # 0.45 m bo'shliq
    ]
    report = blender_standards.assembly_report(boxes)
    assert report["connected"] is False
    assert report["components"] == 2
    assert report["floating"] == ["Havoda"]


def test_assembly_report_tolerance_is_two_cm():
    near = [("A", (0.0, 0.0, 0.0), (0.2, 0.2, 0.2)), ("B", (0.0, 0.0, 0.215), (0.2, 0.2, 0.22))]
    assert blender_standards.assembly_report(near)["connected"] is True     # 1.5 sm bo'shliq
    far = [("A", (0.0, 0.0, 0.0), (0.2, 0.2, 0.2)), ("B", (0.0, 0.0, 0.26), (0.2, 0.2, 0.28))]
    report = blender_standards.assembly_report(far)
    assert report["connected"] is False and report["floating"] == ["B"]      # 6 sm bo'shliq


def test_assembly_report_edge_cases():
    assert blender_standards.assembly_report([]) == {"parts": 0, "components": 0, "connected": True, "floating": []}
    single = blender_standards.assembly_report([("Yolg'iz", (0, 0, 0), (1, 1, 1))])
    assert single == {"parts": 1, "components": 1, "connected": True, "floating": []}


def test_wrapper_runs_assembly_check_and_reports_it():
    script = app_adapter.build_blender_headless_script("import bpy\n")
    assert "def nexus_assembly_check(" in script
    assert "_nexus_assembly = nexus_assembly_check()" in script
    assert '"assembly": _nexus_assembly,' in script
    # finish va assembly bir try ichida; xato bo'lsa bo'sh dict
    assert "_nexus_assembly = {}" in script


def test_quality_contract_forbids_exploded_and_half_scale():
    text = blender_standards.QUALITY_CONTRACT
    assert "YAXLIT YIG'ILGAN" in text
    assert "exploded" in text
    assert "size/2" in text and "EMAS" in text
    assert "obj.scale = (w, d, h)" in text


def test_sculptor_prompt_mentions_recipes_and_assembly():
    import engine.cli_runner as cli_runner
    prompt = cli_runner.build_agent_prompt("sculptor", "rol", "3D stul yarat", "", ["blender_headless_exec"])
    assert "recipe:stul" in prompt
    assert "assembly" in prompt


def test_tool_blender_headless_resolves_recipe_code(monkeypatch):
    captured = {}

    def fake_execute(code, model_name="3d_scene", agent_id="sculptor", quality=None):
        captured.update(code=code, model=model_name, quality=quality)
        return {"success": True}

    monkeypatch.setattr(app_adapter, "execute_blender_headless", fake_execute)
    res = tools.tool_blender_headless("recipe:stul", "stul", quality="final")
    assert res["success"] is True
    assert "OldOyoq_L" in captured["code"] and "_box(" in captured["code"]
    assert captured["model"] == "stul" and captured["quality"] == "final"


def test_tool_blender_headless_passes_plain_code_through(monkeypatch):
    captured = {}

    def fake_execute(code, model_name="3d_scene", agent_id="sculptor", quality=None):
        captured["code"] = code
        return {"success": True}

    monkeypatch.setattr(app_adapter, "execute_blender_headless", fake_execute)
    code = "import bpy\nbpy.ops.mesh.primitive_cube_add()\n"
    tools.tool_blender_headless(code, "kub")
    assert captured["code"] == code

def test_find_recipe_longest_alias_wins_and_new_aliases():
    """17-model benchmark (2026-12-23): eng uzun alias g'olib bo'lishi kerak.

    Avval "stol chirog'i" matnida `stol` (table) birinchi uchrab qolardi.
    """
    assert blender_recipes.find_recipe("stol chirog'i yarat va render ol") == "desk_lamp"
    assert blender_recipes.find_recipe("quloqchin (headphones) yarat") == "headphones"
    assert blender_recipes.find_recipe("zamonaviy uy (villa) yarat") == "minimal_villa_mass"
    assert blender_recipes.find_recipe("kofe krujka yarat va render ol") == "coffee_cup_plate"
