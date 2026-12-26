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
        if "script" in recipe:
            continue
        source = blender_recipes.build_source(key)
        compile(source, f"recipe_{key}.py", "exec")
        assert "obj.scale = (size[0], size[1], size[2])" in source
        assert "size[0] / 2" not in source and "size[0]/2" not in source
        assert "def _box(" in source and "def _mat(" in source
        assert source.rstrip().endswith("build()")
        assert f"# {len(recipe['parts'])}" in source or "retsepti" in source


def _cylinder_aabb(radius, depth, center, axis):
    """Silindrning AABB o'lchami (assembly tekshiruvi uchun) va chegaralari."""
    if axis == "y":
        size = (2.0 * radius, depth, 2.0 * radius)
    elif axis == "x":
        size = (depth, 2.0 * radius, 2.0 * radius)
    else:
        size = (2.0 * radius, 2.0 * radius, depth)
    lo = tuple(center[i] - size[i] / 2.0 for i in range(3))
    hi = tuple(center[i] + size[i] / 2.0 for i in range(3))
    return size, lo, hi


def test_recipes_are_assembled_and_rich():
    for key, recipe in _recipes():
        if "script" in recipe:
            continue  # skript retseptlari — ular assemble_report'ni Blender ichida tekshiradi
        parts = recipe["parts"]
        cyls = recipe.get("cylinders", [])
        names = [name for name, _size, _center, _mat in parts]
        names += [name for name, _r, _d, _c, _axis, _mat in cyls]
        assert len(parts) >= 8, key
        assert len(set(names)) == len(names), key
        assert len(recipe["materials"]) >= 3, key
        assert all(mat_key in recipe["materials"] for _n, _s, _c, mat_key in parts), key
        boxes = blender_standards.parts_boxes_from_recipe(
            [(name, size, center) for name, size, center, _m in parts]
        )
        for name, radius, depth, center, axis, mat_key in cyls:
            assert mat_key in recipe["materials"], (key, name)
            assert axis in ("x", "y", "z"), (key, name, axis)
            size, lo, hi = _cylinder_aabb(radius, depth, center, axis)
            assert all(0.005 <= value <= 2.0 for value in size), (key, name, size)
            boxes.append((name, lo, hi))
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
    assert blender_recipes.find_recipe("zamonaviy uy (villa) yarat") == "villa"
    assert blender_recipes.find_recipe("minimal uy massasi yarat") == "minimal_villa_mass"
    assert blender_recipes.find_recipe("sport mashinasi yarat va render ol") == "sport_car"
    assert blender_recipes.find_recipe("kofe krujka yarat va render ol") == "coffee_cup_plate"


def test_script_recipes_compile():
    """Skript retseptlari (sport_car, villa) bpy skript sifatida yig'iladi."""
    for key in ("sport_car", "villa"):
        recipe = blender_recipes.RECIPES[key]
        assert "script" in recipe and recipe["script"].endswith(".py")
        source = blender_recipes.build_source(key)
        compile(source, f"recipe_{key}.py", "exec")
        assert "bpy" in source
        assert blender_recipes.is_recipe_code("recipe:" + key) == key


def test_sport_car_and_villa_recipes():
    """98.2-98.3: benchmarkda qolgan 2 subyekt uchun deterministik skript-retseptlar."""
    for key in ("sport_car", "villa"):
        recipe = blender_recipes.RECIPES[key]
        assert "script" in recipe and recipe["script"].endswith(".py")
        assert blender_recipes.is_recipe_code("recipe:" + key) == key
        source = blender_recipes.build_source(key)
        compile(source, f"recipe_{key}.py", "exec")
        assert "bpy" in source and "build_scene()" in source or "nexus_finish()" in source
    assert blender_recipes.find_recipe("sport mashinasi yarat va render ol") == "sport_car"
    assert blender_recipes.find_recipe("zamonaviy uy (villa) yarat") == "villa"
    assert "minimal_villa_mass" in blender_recipes.RECIPES


def test_recipe_dict_has_no_duplicate_keys():
    """101: `arch_archway` RECIPES ichida ikki marta e'lon qilingan edi.

    Python dict literalida takroriy kalit oldingisini jimgina bosadi — biri
    o'zgarsa tahrir ko'rinmay qoladi. AST skaneri buni ushlaydi.
    """
    import ast

    with open(os.path.join(BACKEND, "blender_recipes.py"), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    recipes_node = None
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "RECIPES":
            recipes_node = node.value
        elif isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "RECIPES" for t in node.targets
        ):
            recipes_node = node.value
    assert isinstance(recipes_node, ast.Dict), "RECIPES dict topilmadi"
    keys = [k.value for k in recipes_node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
    duplicates = sorted({k for k in keys if keys.count(k) > 1})
    assert not duplicates, f"RECIPES da takroriy kalit: {duplicates}"
    assert "arch_archway" in keys, "arch_archway retsepti yo'q"
