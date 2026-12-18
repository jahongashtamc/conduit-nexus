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


# ---------- 92.12: hunyuan backendi ----------

def test_backend_spec_rejects_unknown_name():
    with pytest.raises(RuntimeError) as exc:
        wsl_bridge.backend_spec("sf3d")
    assert "noma'lum backend" in str(exc.value)
    assert "triposr" in str(exc.value) and "hunyuan" in str(exc.value)


def test_hunyuan_script_lives_in_repo():
    here = os.path.join(BACKEND, "ai3d", "hunyuan_run.py")
    assert os.path.isfile(here)
    assert wsl_bridge.HUNYUAN_SCRIPT.endswith("/backend/ai3d/hunyuan_run.py")


def test_build_command_hunyuan_uses_own_venv_and_script(monkeypatch):
    monkeypatch.setattr(wsl_bridge, "_wsl_exe", lambda: "wsl")
    script = wsl_bridge.build_command("/mnt/c/a.png", "/mnt/c/out", backend="hunyuan")[-1]
    assert script.startswith("~/ai3d-hunyuan-venv/bin/python ")
    assert "hunyuan_run.py" in script
    assert "'/mnt/c/a.png' --output-dir '/mnt/c/out'" in script
    assert "--model-save-format" not in script  # bu TripoSR argumenti


def test_build_command_quotes_script_with_spaces(monkeypatch):
    monkeypatch.setattr(wsl_bridge, "_wsl_exe", lambda: "wsl")
    monkeypatch.setitem(
        wsl_bridge.WSL_BACKENDS, "hunyuan",
        {"python": "~/ai3d-hunyuan-venv/bin/python", "script": "/mnt/c/My Repo/backend/ai3d/hunyuan_run.py", "args": ""},
    )
    script = wsl_bridge.build_command("/mnt/c/a.png", "/mnt/c/out", backend="hunyuan")[-1]
    assert "'/mnt/c/My Repo/backend/ai3d/hunyuan_run.py'" in script


def test_generate_unknown_backend_fails_before_wsl(tmp_path):
    image = tmp_path / "img.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n")
    with pytest.raises(RuntimeError) as exc:
        wsl_bridge.generate("sf3d", str(image), "", str(tmp_path / "out.glb"))
    assert "noma'lum backend" in str(exc.value)


def test_hunyuan_runner_reports_missing_image(tmp_path):
    """Runner og'ir importlardan oldin kirishni tekshiradi (Windows python'da ham yuguradi)."""
    runner = os.path.join(BACKEND, "ai3d", "hunyuan_run.py")
    proc = subprocess.run(
        [sys.executable, runner, str(tmp_path / "yoq.png"), "--output-dir", str(tmp_path)],
        capture_output=True, text=True, timeout=60,
    )
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    assert proc.returncode == 1
    assert payload["success"] is False
    assert "rasm topilmadi" in payload["error"]


def test_hunyuan_runner_reports_missing_repo(tmp_path):
    image = tmp_path / "img.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n")
    runner = os.path.join(BACKEND, "ai3d", "hunyuan_run.py")
    proc = subprocess.run(
        [sys.executable, runner, str(image), "--output-dir", str(tmp_path), "--repo", str(tmp_path / "yoq")],
        capture_output=True, text=True, timeout=60,
    )
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    assert proc.returncode == 1
    assert "repo topilmadi" in payload["error"]


def test_status_surfaces_hunyuan_from_wsl(monkeypatch):
    """`--status` WSL hisobotida hunyuan skripti bor bo'lsa uni ham `present` qiladi."""
    import importlib.util  # noqa: PLC0415

    path = os.path.join(BACKEND, "ai3d", "generate.py")
    spec = importlib.util.spec_from_file_location("ai3d_generate_status_probe", path)
    assert spec is not None and spec.loader is not None
    generate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generate)

    monkeypatch.setattr(generate, "_wsl_status", lambda probe=True: {
        "script_present": True,
        "python_present": True,
        "backends": {
            "triposr": {"python": "~/ai3d-venv/bin/python", "script": "~/ai3d/TripoSR/run.py",
                        "python_present": True, "script_present": True},
            "hunyuan": {"python": "~/ai3d-hunyuan-venv/bin/python", "script": "/mnt/c/hunyuan_run.py",
                        "python_present": True, "script_present": True},
        },
    })
    payload = generate.status(probe=False)
    assert payload["backends"]["triposr"]["present"] is True
    assert payload["backends"]["hunyuan"]["present"] is True
    assert payload["backends"]["hunyuan"]["via"] == "wsl"
    assert payload["backends"]["sf3d"]["present"] is False  # WSL'siz backendlarga tegilmaydi


def test_wsl_status_probe_passes_backend_map_through(monkeypatch):
    """92.12 regressiya: `_wsl_status` `backends` xaritasini tashlab yubormasligi kerak."""
    import importlib.util  # noqa: PLC0415
    import types  # noqa: PLC0415

    path = os.path.join(BACKEND, "ai3d", "generate.py")
    spec = importlib.util.spec_from_file_location("ai3d_generate_probe_map", path)
    assert spec is not None and spec.loader is not None
    generate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generate)

    stub = types.SimpleNamespace(
        DEFAULT_PYTHON="~/ai3d-venv/bin/python",
        DEFAULT_SCRIPT="~/ai3d/TripoSR/run.py",
        DEFAULT_ARGS="--model-save-format glb",
        TIMEOUT=600,
        status=lambda: {
            "script_present": True,
            "python_present": True,
            "gpu": "GTX 1080 Ti",
            "error": "",
            "backends": {
                "triposr": {"python_present": True, "script_present": True},
                "hunyuan": {"python_present": True, "script_present": True},
            },
        },
    )
    monkeypatch.setitem(sys.modules, "wsl_bridge", stub)
    info = generate._wsl_status(probe=True)
    assert info["backends"]["hunyuan"]["script_present"] is True
    assert info["gpu"] == "GTX 1080 Ti"
