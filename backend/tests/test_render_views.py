"""92.3: 3D sifat pasporti va 3 ko'rinishli render.

GPU talab qilmaydi: wrapper matni, pasport mantiqi va dalil darvozasi sof
Python'da tekshiriladi; haqiqiy Blender smoke'i (EEVEE preview, uch ko'rinish)
faqat Blender o'rnatilgan muhitda yuriladi — CI'da skip.
"""
from __future__ import annotations

import json
import os
import random
import shutil
import struct
import sys

import pytest
from PIL import Image

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import app_adapter  # noqa: E402
import evidence_gate  # noqa: E402
from ai3d import mesh_qc  # noqa: E402


def _blender_exe() -> str:
    return app_adapter.find_app_executable("blender") or shutil.which("blender") or ""


def _png(path, width=1280, height=720):
    rng = random.Random(width * 7919 + height)
    data = rng.randbytes(width * height * 3)
    Image.frombytes("RGB", (width, height), data).save(path, "PNG")
    return str(path)


def _glb(path):
    doc = {
        "asset": {"version": "2.0"},
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "materials": [{"name": "metal"}],
        "accessors": [
            {"count": 3, "type": "VEC3", "componentType": 5126},
            {"count": 3, "type": "SCALAR", "componentType": 5123},
        ],
    }
    json_chunk = json.dumps(doc).encode("utf-8")
    json_chunk += b" " * max(1200 - len(json_chunk), (4 - len(json_chunk) % 4) % 4)
    json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)
    bin_chunk = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0) + struct.pack("<3H", 0, 1, 2)
    bin_chunk += b"\0" * ((4 - len(bin_chunk) % 4) % 4)
    total = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)
    with open(path, "wb") as fh:
        fh.write(b"glTF" + struct.pack("<II", 2, total))
        fh.write(struct.pack("<I", len(json_chunk)) + b"JSON" + json_chunk)
        fh.write(struct.pack("<I", len(bin_chunk)) + b"BIN\0" + bin_chunk)
    return str(path)


def test_view_specs_are_three_quarter_and_side():
    assert app_adapter.VIEW_SPECS == (
        ("three_quarter", 45.0, "render_three_quarter.png"),
        ("side", 90.0, "render_side.png"),
    )


def test_wrapper_emits_view_specs_and_rotates_camera():
    script = app_adapter.build_blender_headless_script("import bpy\n", output_path="C:/tmp/x/hero.png")
    for token in ("render_three_quarter.png", "render_side.png", "'three_quarter', 45.0",
                  "_nexus_view_specs", "_nexus_math.cos(", "_nexus_math.sin(",
                  "to_track_quat('-Z', 'Y')", '"views": _nexus_views'):
        assert token in script, token
    compile(script, "blender_wrapper", "exec")


def test_wrapper_auto_zooms_when_object_is_tiny_in_frame():
    """92.3: obyekt kadr ichida bo'lsa ham juda kichik qolsa kamera yaqinlashtiriladi."""
    assert app_adapter.FRAMING_MIN_FILL == 0.5
    script = app_adapter.build_blender_headless_script("import bpy\n", output_path="C:/tmp/x/hero.png")
    for token in ("_fill = max(max(_xs) - min(_xs), max(_ys) - min(_ys))",
                  "if _fill < 0.5:", '_nexus_framing["fill"] = round(_fill, 3)',
                  '"fill": round(_fill, 3)', "clip_start"):
        assert token in script, token
    compile(script, "blender_wrapper", "exec")


def test_wrapper_renders_views_after_hero_and_before_floor_removal():
    script = app_adapter.build_blender_headless_script("import bpy\n", output_path="C:/tmp/x/hero.png")
    hero_render_at = script.index("_nexus_bpy.ops.render.render(write_still=True)")
    views_at = script.index("_nexus_views = []")
    floor_removal_at = script.index("if _nexus_floor_added:")
    assert hero_render_at < views_at < floor_removal_at


def test_quality_passport_fields_are_measured():
    passport = app_adapter.build_quality_passport(
        profile_name="preview",
        render_meta={
            "width": 1920, "height": 1080, "engine": "BLENDER_EEVEE",
            "hdri": "studio_small_03_1k.hdr", "view_transform": "AgX",
            "finishing": {"objects": 13, "subsurf": 13, "bevel": 13, "smooth": 13},
        },
        views=[{"valid": True}, {"valid": True}, {"valid": False}],
        model_info={"triangles": 25152, "meshes": 13, "materials": 3},
        seconds=12.345,
    )
    assert passport == {
        "profile": "preview",
        "triangles": 25152,
        "parts": 13,
        "materials": 3,
        "modifiers": {"subsurf": 13, "bevel": 13, "smooth": 13},
        "views": 2,
        "engine": "BLENDER_EEVEE",
        "hdri": "studio_small_03_1k.hdr",
        "view_transform": "AgX",
        "resolution": [1920, 1080],
        "seconds": 12.35,
    }


def test_quality_passport_without_model_uses_finishing_parts():
    passport = app_adapter.build_quality_passport(
        profile_name="preview",
        render_meta={"finishing": {"objects": 4, "subsurf": 4, "bevel": 4, "smooth": 4}},
        views=[],
        model_info={},
        seconds=1.0,
    )
    assert passport["parts"] == 4
    assert passport["triangles"] == 0
    assert passport["views"] == 0
    assert passport["modifiers"] == {"subsurf": 4, "bevel": 4, "smooth": 4}


def test_mesh_qc_inspect_reports_parts(tmp_path):
    info = mesh_qc.inspect(_glb(tmp_path / "part.glb"))
    assert info["parts"] == 1
    assert info["triangles"] == 1
    assert info["materials"] == 1


def test_task_scope_output_dir_when_env_set(monkeypatch, tmp_path):
    """CONDUIT_TASK_ID bo'lsa chiqish vazifa papkasiga yoziladi (dalil chegarasi)."""
    monkeypatch.setattr(app_adapter, "WORKSPACES_ROOT", str(tmp_path))
    monkeypatch.setattr(app_adapter, "STATIC_SCREENSHOTS", str(tmp_path / "shots"))
    monkeypatch.setattr(app_adapter, "find_app_executable", lambda name: None)
    task_dir = tmp_path / "sculptor" / "tasks" / "task_scope_01"
    task_dir.mkdir(parents=True)
    monkeypatch.setenv("CONDUIT_TASK_ID", "task_scope_01")

    res = app_adapter.execute_blender_headless(
        "import bpy\n", model_name="scope_probe", output_filename="scope_probe.png"
    )

    out = os.path.realpath(res["output_render"] or "")
    assert out.startswith(os.path.realpath(str(task_dir))), out
    assert os.path.basename(out) == "scope_probe.png"

    monkeypatch.delenv("CONDUIT_TASK_ID", raising=False)
    res2 = app_adapter.execute_blender_headless(
        "import bpy\n", model_name="scope_probe2", output_filename="scope_probe2.png"
    )
    out2 = os.path.realpath(res2["output_render"] or "")
    assert os.path.dirname(out2) == os.path.realpath(str(tmp_path / "sculptor")), out2


def test_evidence_gate_requires_two_valid_views(tmp_path):
    ws = tmp_path / "sculptor"
    ws.mkdir()
    evidence_gate.mark_task_start("task_views_01", str(ws))
    hero = _png(ws / "render_snapshot.png")
    _glb(ws / "robot.glb")
    goal = "3D model yarat: robot"

    only_hero = evidence_gate.finalize_task(
        "task_views_01", "PASS",
        {"render": hero, "model": str(ws / "robot.glb"), "evidence": "robot tayyor"},
        goal, str(ws),
    )
    assert only_hero["status"] == "NEEDS_INSPECTION", only_hero
    assert "ko'rinish" in only_hero["evidence"], only_hero["evidence"]

    side = _png(ws / "render_side.png")
    review_dir = ws / "evidence" / "task_views_01"
    review_dir.mkdir(parents=True, exist_ok=True)
    (review_dir / "visual_review.json").write_text(
        json.dumps({"score": 8.0, "verdict": "accept", "defects": []}), encoding="utf-8"
    )
    both = evidence_gate.finalize_task(
        "task_views_01", "PASS",
        {"render": hero, "views": [side], "model": str(ws / "robot.glb"), "evidence": "robot tayyor"},
        goal, str(ws),
    )
    assert both["status"] == "PASS", both
    report = json.loads((ws / "evidence" / "task_views_01" / "report.json").read_text(encoding="utf-8"))
    assert len(report["views"]) == 2
    assert report["quality"]["views"] == 2
    assert report["quality"]["triangles"] == 1
    assert report["quality"]["parts"] == 1
    assert report["quality"]["materials"] == 1
    assert report["view_copies"] == ["view_1.png", "view_2.png"]
    assert (ws / "evidence" / "task_views_01" / "view_1.png").is_file()
    assert (ws / "evidence" / "task_views_01" / "view_2.png").is_file()
    assert "views 2" in both["evidence"]


def test_evidence_gate_does_not_count_same_view_twice(tmp_path):
    ws = tmp_path / "sculptor"
    ws.mkdir()
    evidence_gate.mark_task_start("task_views_02", str(ws))
    hero = _png(ws / "render_snapshot.png")
    _glb(ws / "robot.glb")
    result = evidence_gate.finalize_task(
        "task_views_02", "PASS",
        {"render": hero, "views": [hero, hero], "model": str(ws / "robot.glb"),
         "evidence": "robot tayyor"},
        "3D model yarat: robot", str(ws),
    )
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "valid 1" in result["evidence"], result["evidence"]


@pytest.mark.skipif(not _blender_exe(), reason="Blender o'rnatilmagan (CI) — smoke skip")
def test_execute_blender_headless_smoke_makes_three_views(monkeypatch, tmp_path):
    """Haqiqiy EEVEE preview: hero + three_quarter + side, pasport to'ldiriladi."""
    monkeypatch.setattr(app_adapter, "WORKSPACES_ROOT", str(tmp_path))
    monkeypatch.setattr(app_adapter, "STATIC_SCREENSHOTS", str(tmp_path / "shots"))
    code = (
        "import bpy\n"
        "bpy.ops.mesh.primitive_cube_add(size=0.6)\n"
        "bpy.context.object.name = 'ViewCube'\n"
    )
    res = app_adapter.execute_blender_headless(
        code, model_name="rv_probe", output_filename="rv_probe.png"
    )
    assert res["success"] is True, res.get("error")
    assert res["validation"]["valid"] is True

    views = res["views"]
    assert [v["name"] for v in views] == ["hero", "three_quarter", "side"], views
    assert all(v["valid"] for v in views), views
    for view in views:
        assert view["path"] and os.path.isfile(view["path"]), view
        assert max(view["width"], view["height"]) >= 1280, view

    # 0.6 m kub standart kamerada (11 m) kichik qolardi — avtomatik yaqinlashtirish ishlashi shart.
    framing = res["render"]["framing"]
    assert framing["adjusted"] is True, framing
    assert framing["fill"] < app_adapter.FRAMING_MIN_FILL, framing
    assert framing["camera_distance"] < 11.0, framing

    passport = res["quality"]
    assert passport["views"] == 3
    assert passport["parts"] >= 1
    assert passport["triangles"] > 0
    assert passport["modifiers"]["subsurf"] >= 1
    assert passport["modifiers"]["bevel"] >= 1
    assert passport["engine"] in ("BLENDER_EEVEE", "CYCLES")
    assert passport["view_transform"] == "AgX"
    assert passport["hdri"] == "studio_small_03_1k.hdr"
    assert passport["resolution"][0] >= 1280
    assert passport["seconds"] > 0
