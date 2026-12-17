"""92.1: Blender studiya sahnasi retsepti — HDRI, AgX, EEVEE sifat, fon.

Testlar GPU talab qilmaydi: wrapper matni va meta maydonlari sof Python'da
tekshiriladi; haqiqiy Blender smoke'i faqat Blender o'rnatilgan muhitda
(Cycles CPU, kichik o'lcham) yuriladi — CI'da Blender yo'q, shuning uchun skip.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import app_adapter  # noqa: E402

HDRI_PATH = os.path.join(BACKEND, "assets", "hdri", "studio_small_03_1k.hdr")
HDRI_SHA256 = "30933d55e45f0795daf49f3cbefbe0e5ebcb821ee04fb0a2818c02ffc3938817"


def _blender_exe() -> str:
    return app_adapter.find_app_executable("blender") or shutil.which("blender") or ""


def test_studio_hdri_asset_is_pinned():
    assert os.path.isfile(HDRI_PATH), "studiota HDRI fayli yo'q"
    with open(HDRI_PATH, "rb") as fh:
        data = fh.read()
    assert data[:16].startswith(b"#?RADIANCE")
    assert len(data) > 500_000
    assert hashlib.sha256(data).hexdigest() == HDRI_SHA256


def test_wrapper_contains_studio_recipe():
    script = app_adapter.build_blender_headless_script("import bpy\n")
    assert "studio_small_03_1k.hdr" in script
    assert "view_transform = 'AgX'" in script
    assert "'use_raytracing'" in script
    assert "NexusStudioFloor" in script
    assert "film_transparent = False" in script
    compile(script, "blender_wrapper", "exec")


def test_wrapper_meta_has_studio_fields():
    script = app_adapter.build_blender_headless_script("import bpy\n")
    for field in ('"view_transform"', '"look"', '"hdri"', '"floor"', '"raytracing"'):
        assert field in script, field


def test_studio_hdri_can_be_disabled(monkeypatch):
    monkeypatch.setenv("CONDUIT_STUDIO_HDRI", "0")
    assert app_adapter.studio_hdri_path() == ""
    script = app_adapter.build_blender_headless_script("import bpy\n")
    assert "_nexus_hdri_path = ''" in script


def test_studio_hdri_missing_override_returns_empty(monkeypatch, tmp_path):
    monkeypatch.setenv("CONDUIT_STUDIO_HDRI", str(tmp_path / "yoq.hdr"))
    assert app_adapter.studio_hdri_path() == ""


def test_studio_hdri_custom_override(monkeypatch, tmp_path):
    custom = tmp_path / "mine.hdr"
    custom.write_bytes(b"#?RADIANCE\n")
    monkeypatch.setenv("CONDUIT_STUDIO_HDRI", str(custom))
    assert app_adapter.studio_hdri_path() == str(custom)


@pytest.mark.skipif(not _blender_exe(), reason="Blender o'rnatilmagan (CI) — smoke skip")
def test_blender_studio_smoke_cycles_cpu(tmp_path):
    """Haqiqiy smoke GPU'siz: Cycles CPU 320x180 — meta AgX/HDRI/pol bo'lishi shart."""
    code = (
        "import bpy\n"
        "bpy.context.scene.render.resolution_x = 320\n"
        "bpy.context.scene.render.resolution_y = 180\n"
        "bpy.ops.mesh.primitive_cube_add(size=0.5)\n"
    )
    out = str(tmp_path / "studio_smoke.png")
    wrapper = app_adapter.build_blender_headless_script(
        code,
        output_path=out,
        profile_override={"name": "smoke", "engine": "CYCLES", "samples": 4, "min_dimension": 160},
    )
    script = tmp_path / "studio_smoke.py"
    script.write_text(wrapper, encoding="utf-8")
    proc = subprocess.run(
        [_blender_exe(), "--background", "--python-exit-code", "1", "--python", str(script)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240,
    )
    assert proc.returncode == 0, proc.stdout[-500:] + proc.stderr[-300:]
    assert os.path.isfile(out), "render fayli yozilmadi"
    meta_lines = [ln for ln in (proc.stdout or "").splitlines() if ln.startswith("NEXUS_RENDER_META ")]
    assert meta_lines, proc.stdout[-500:]
    meta = json.loads(meta_lines[-1].split(" ", 1)[1])
    assert meta["view_transform"] == "AgX"
    assert meta["hdri"] == "studio_small_03_1k.hdr"
    assert meta["floor"] == "NexusStudioFloor"
    assert meta["engine"] == "CYCLES"
    assert meta["render_ok"] is True
