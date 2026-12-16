"""WSL ko'prigi testlari (89.2): yo'l o'girish va xato yo'llari.

Testlar GPU talab qilmaydi — haqiqiy inference `backend/tests/test_ai3d_wsl_gpu.py`
da `AI3D_GPU_TEST=1` bilan (ixtiyoriy) yuguriladi.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

from ai3d import wsl_bridge  # noqa: E402


def test_to_wsl_path_translates_drive_paths():
    assert wsl_bridge.to_wsl_path(r"C:\Users\Kapitan\a.png") == "/mnt/c/Users/Kapitan/a.png"
    assert wsl_bridge.to_wsl_path("D:/data/b.glb") == "/mnt/d/data/b.glb"
    assert wsl_bridge.to_wsl_path("/home/user/x.png") == "/home/user/x.png"
    assert wsl_bridge.to_wsl_path("") == ""


def test_generate_requires_image(tmp_path):
    with pytest.raises(RuntimeError) as exc:
        wsl_bridge.generate("triposr", "", "", str(tmp_path / "out.glb"))
    assert "rasm kerak" in str(exc.value)


def test_generate_rejects_non_glb_output(tmp_path):
    image = tmp_path / "img.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n")
    with pytest.raises(RuntimeError) as exc:
        wsl_bridge.generate("triposr", str(image), "", str(tmp_path / "out.obj"))
    assert ".glb" in str(exc.value)


@pytest.mark.skipif(os.name != "nt", reason="WSL faqat Windows'da")
def test_status_reports_environment(monkeypatch):
    info = wsl_bridge.status()
    assert "wsl_available" in info and "gpu" in info
    assert info["python"] and info["script"]


def test_build_command_requests_glb(monkeypatch):
    """89.2c: TripoSR standart holatda `.obj` yozadi — ko'prik GLB so'rashi shart."""
    monkeypatch.setattr(wsl_bridge, "_wsl_exe", lambda: "wsl")
    command = wsl_bridge.build_command("/mnt/c/a.png", "/mnt/c/out")
    script = command[-1]
    assert command[-3:-1] == ["bash", "-lc"]
    assert "--model-save-format glb" in script
    assert "'/mnt/c/a.png'" in script
    assert "--output-dir '/mnt/c/out'" in script


def test_cli_accepts_wsl_backend(tmp_path):
    """89.2c regressiya: `--backend wsl` backend tekshiruvidan o'tishi shart.

    Avval `noma'lum backend: wsl` bilan wrapper darhol yiqilardi — haqiqiy GPU
    yo'liga umuman yetib bo'lmasdi. Rasm berilmagani uchun subprocess ochilmaydi
    (muhitdan mustaqil test).
    """
    wrapper = os.path.join(BACKEND, "ai3d", "generate.py")
    proc = subprocess.run(
        [sys.executable, wrapper, "--backend", "wsl", "--out", str(tmp_path / "x.glb")],
        capture_output=True, text=True, timeout=60,
    )
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    assert proc.returncode == 1
    assert "rasm kerak" in payload["error"]
    assert "noma'lum backend" not in payload["error"]


def test_build_command_without_extra_args(monkeypatch):
    monkeypatch.setattr(wsl_bridge, "_wsl_exe", lambda: "wsl")
    monkeypatch.setattr(wsl_bridge, "DEFAULT_ARGS", "")
    script = wsl_bridge.build_command("/mnt/c/a.png", "/mnt/c/out")[-1]
    assert script == wsl_bridge.DEFAULT_PYTHON + " " + wsl_bridge.DEFAULT_SCRIPT + " '/mnt/c/a.png' --output-dir '/mnt/c/out'"
