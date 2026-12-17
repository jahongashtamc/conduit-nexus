"""92.2: geometriya sifati standarti — Bevel + Subsurf + smooth, shartnoma.

GPU talab qilmaydi: qoida matni va wrapper meta maydonlari sof Python'da
tekshiriladi; haqiqiy Blender smoke'i (Cycles CPU, kichik o'lcham) faqat
Blender o'rnatilgan muhitda yuriladi — CI'da skip.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(BACKEND)
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import agent_contract  # noqa: E402
import app_adapter  # noqa: E402
import blender_standards  # noqa: E402


def _blender_exe() -> str:
    return app_adapter.find_app_executable("blender") or shutil.which("blender") or ""


def _run_wrapper(tmp_path, code: str, name: str = "smoke") -> tuple[dict, str]:
    """Wrapper'ni Cycles CPU smoke profili bilan Blender'da yuguritadi.

    Qaytaradi: (NEXUS_RENDER_META, GLB yo'li).
    """
    out = str(tmp_path / f"{name}.png")
    glb = str(tmp_path / f"{name}.glb")
    wrapper = app_adapter.build_blender_headless_script(
        code,
        output_path=out,
        profile_override={"name": "smoke", "engine": "CYCLES", "samples": 4, "min_dimension": 160},
        model_output_path=glb,
    )
    script = tmp_path / f"{name}.py"
    script.write_text(wrapper, encoding="utf-8")
    proc = subprocess.run(
        [_blender_exe(), "--background", "--python-exit-code", "1", "--python", str(script)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240,
    )
    assert proc.returncode == 0, proc.stdout[-600:] + proc.stderr[-400:]
    lines = [ln for ln in (proc.stdout or "").splitlines() if ln.startswith("NEXUS_RENDER_META ")]
    assert lines, proc.stdout[-600:]
    return json.loads(lines[-1].split(" ", 1)[1]), glb


def test_standards_constants_are_sane():
    assert blender_standards.SUBSURF_LEVELS == 2
    assert blender_standards.SUBSURF_RENDER_LEVELS == 2
    assert blender_standards.SUBSURF_HEAVY_TRIS >= 1000
    assert blender_standards.BEVEL_SEGMENTS == 2
    assert 0 < blender_standards.BEVEL_WIDTH_FACTOR < 0.05
    assert 0 < blender_standards.BEVEL_MIN_WIDTH < blender_standards.BEVEL_MAX_WIDTH
    assert blender_standards.BEVEL_ANGLE_DEG == 30.0


def test_finishing_source_is_valid_bpy():
    src = blender_standards.FINISHING_SOURCE
    for token in ("def nexus_finish", "NexusBevel", "NexusSubsurf", "BEVEL", "SUBSURF",
                  "use_smooth", "set_sharp_from_angle", "transform_apply", "skip_words"):
        assert token in src, token
    compile(src + "\nnexus_finish()\n", "finishing_source", "exec")


def test_finishing_source_is_idempotent_by_name():
    """Ikkinchi chaqiriqda mavjud modifierlar qayta qo'shilmaydi."""
    src = blender_standards.FINISHING_SOURCE
    assert 'if "BEVEL" not in existing' in src
    assert 'if "SUBSURF" not in existing' in src
    assert 'existing = [mod.type for mod in obj.modifiers]' in src


def test_finishing_source_subsurf_guard_for_heavy_objects():
    src = blender_standards.FINISHING_SOURCE
    assert "lvl = 2 if base_tris <= 6000 else 1" in src
    assert "mod.levels = lvl" in src and "mod.render_levels = lvl" in src


def test_wrapper_injects_finishing_and_meta():
    script = app_adapter.build_blender_headless_script("import bpy\n")
    assert "def nexus_finish()" in script
    assert "_nexus_finish_stats = nexus_finish()" in script
    assert '"finishing": _nexus_finish_stats' in script
    assert "export_apply=True" in script
    compile(script, "blender_wrapper", "exec")


def test_wrapper_strips_agent_stage_floor_before_finishing():
    """Agent qo'shgan Floor/Plane wrapper tomonidan olib tashlanadi — studiya poli yagona pol."""
    script = app_adapter.build_blender_headless_script("import bpy\n")
    strip_at = script.index("_nexus_stage_words")
    finish_at = script.index("_nexus_finish_stats = nexus_finish()")
    assert strip_at < finish_at, "pol wrapper finishing'dan oldin olib tashlanishi kerak"
    assert "_nexus_bpy.data.objects.remove(_nexus_stage_obj, do_unlink=True)" in script
    for word in ("'floor'", "'plane'", "'ground'", "'backdrop'", "'cyclorama'"):
        assert word in script, word


def test_wrapper_clears_blender_startup_scene_before_body():
    """Blender startup Cube/Camera/Light tozalanadi — agent skripti toza sahnadan boshlanadi."""
    script = app_adapter.build_blender_headless_script("MARKER_AGENT_BODY()\n")
    clear_at = script.index("_nexus_default_obj")
    body_at = script.index("MARKER_AGENT_BODY()")
    assert clear_at < body_at
    assert "_nexus_bpy.data.objects.remove(_nexus_default_obj, do_unlink=True)" in script


def test_quality_contract_has_required_rules():
    text = blender_standards.QUALITY_CONTRACT
    for token in ("8 nomlangan qism", "3 xil material", "nexus_finish()",
                  "export_apply=True", "WRAPPER", "bl_rna"):
        assert token in text, token


def test_sculptor_quality_contract_only_for_sculptor():
    sculpt = agent_contract.build_sculptor_quality_contract("sculptor")
    assert "3D sifat shartnomasi" in sculpt
    assert blender_standards.QUALITY_CONTRACT in sculpt
    assert agent_contract.build_sculptor_quality_contract("painter") == ""


def test_sculptor_prompt_contains_quality_contract():
    import engine.cli_runner as cli_runner

    prompt = cli_runner.build_agent_prompt("sculptor", "rol", "3D stul yarat", "", ["blender_headless_exec"])
    assert "3D sifat shartnomasi" in prompt
    assert "nexus_finish()" in prompt
    other = cli_runner.build_agent_prompt("painter", "rol", "rasm chiz", "", [])
    assert "3D sifat shartnomasi" not in other


def test_sculptor_role_md_has_contract_and_no_conflicting_stage_rules():
    role = open(os.path.join(ROOT, "subagents", "sculptor", "role.md"), encoding="utf-8").read()
    assert "8 nomlangan qism" in role
    assert "nexus_finish()" in role
    assert "export_apply=True" in role
    assert "wrapper beradi" in role.lower()
    # Eski ziddiyatli qoida (kamera + 3 chiroqni agent o'zi qo'yadi) olib tashlangan.
    assert "kamera va 3 ta yorug'lik" not in role


def test_sculptor_inner_md_mentions_finishing_and_export_apply():
    inner = open(os.path.join(ROOT, "subagents", "sculptor", "inner.md"), encoding="utf-8").read()
    assert "render.finishing" in inner
    assert "export_apply=True" in inner


@pytest.mark.skipif(not _blender_exe(), reason="Blender o'rnatilmagan (CI) — smoke skip")
def test_blender_smoke_cube_gets_bevel_subsurf_smooth(tmp_path):
    code = (
        "import bpy\n"
        "bpy.ops.mesh.primitive_cube_add(size=0.6)\n"
        "bpy.context.object.name = 'SmokeCube'\n"
    )
    meta, glb = _run_wrapper(tmp_path, code, "cube_finish")
    fin = meta["finishing"]
    assert fin["objects"] == 1
    assert fin["bevel"] == 1
    assert fin["subsurf"] == 1
    assert fin["smooth"] == 1
    assert fin["triangles_base"] == 12
    assert meta["render_ok"] is True
    assert os.path.isfile(glb)
    from ai3d import mesh_qc
    info = mesh_qc.inspect(glb)
    assert info["triangles"] >= 1000, info


@pytest.mark.skipif(not _blender_exe(), reason="Blender o'rnatilmagan (CI) — smoke skip")
def test_blender_smoke_agent_floor_is_replaced_by_studio_floor(tmp_path):
    """Agent o'z Floor'ini qo'shsa ham: wrapper studiya poli qoladi, GLB toza."""
    code = (
        "import bpy\n"
        "bpy.ops.mesh.primitive_cube_add(size=0.6)\n"
        "bpy.context.object.name = 'ChairLeg'\n"
        "bpy.ops.mesh.primitive_plane_add(size=5, location=(0, 0, 0))\n"
        "bpy.context.object.name = 'Floor'\n"
    )
    meta, glb = _run_wrapper(tmp_path, code, "agent_floor")
    assert meta["floor"] == "NexusStudioFloor"
    assert meta["finishing"]["objects"] == 1, meta["finishing"]
    assert meta["render_ok"] is True
    from ai3d import mesh_qc
    info = mesh_qc.inspect(glb)
    assert info["dimensions"] and max(info["dimensions"]) < 2.0, info["dimensions"]
