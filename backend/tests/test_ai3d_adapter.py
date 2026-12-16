"""Lokal AI 3D adapteri: wrapper shartnomasi va Conduit provayder zanjiri (80-bo'lim)."""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

WRAPPER = os.path.join(BACKEND, "ai3d", "generate.py")


def _run(args, env=None):
    full_env = dict(os.environ)
    full_env.update(env or {})
    proc = subprocess.run(
        [sys.executable, WRAPPER, *args],
        capture_output=True, text=True, timeout=120, env=full_env,
    )
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    return proc.returncode, payload


def test_dry_writes_real_glb(tmp_path):
    out = tmp_path / "dry.glb"
    code, payload = _run(["--backend", "dry", "--out", str(out), "--kind", "lamp"])
    assert code == 0, payload
    assert payload["success"] is True
    assert payload["triangles"] > 0
    assert out.read_bytes()[:4] == b"glTF"


def test_dry_env_flag(tmp_path):
    out = tmp_path / "env.glb"
    code, payload = _run(["--backend", "triposr", "--out", str(out), "--kind", "cube"], env={"AI3D_DRY": "1"})
    assert code == 0, payload
    assert payload["dry"] is True and out.exists()


def test_unknown_backend_fails(tmp_path):
    out = tmp_path / "x.glb"
    code, payload = _run(["--backend", "watcha", "--out", str(out)])
    assert code == 1
    assert payload["success"] is False
    assert "noma'lum backend" in payload["error"]


def test_missing_image_is_reported(tmp_path, monkeypatch):
    monkeypatch.setenv("AI3D_HOME", str(tmp_path))
    (tmp_path / "TripoSR").mkdir()
    (tmp_path / "TripoSR" / "run.py").write_text("print('x')", encoding="utf-8")
    out = tmp_path / "m.glb"
    code, payload = _run(["--backend", "triposr", "--out", str(out)], env={"AI3D_HOME": str(tmp_path)})
    assert code == 1
    assert payload["success"] is False
    assert "rasm kerak" in payload["error"]


def test_missing_script_is_reported(tmp_path):
    out = tmp_path / "n.glb"
    code, payload = _run(["--backend", "sf3d", "--image", __file__, "--out", str(out)],
                         env={"AI3D_HOME": str(tmp_path)})
    assert code == 1
    assert payload["success"] is False
    assert "skript topilmadi" in payload["error"]


def test_tool_falls_back_to_parametric_without_ai3d(tmp_path, monkeypatch):
    import tools

    monkeypatch.delenv("AI3D_BACKEND", raising=False)
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    result = tools.tool_create_model("chair")
    assert result["success"] is True
    assert result.get("provider") is None
    assert (tmp_path / "chair.glb").exists()


def test_tool_uses_ai3d_when_backend_is_set(tmp_path, monkeypatch):
    import tools

    monkeypatch.setenv("AI3D_BACKEND", "dry")
    monkeypatch.setenv("AI3D_DRY", "1")
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    result = tools.tool_create_model("vase")
    assert result["success"] is True, result
    assert result.get("provider") == "ai3d"
    assert (tmp_path / "vase.glb").exists()


def test_status_flag_reports_backends_without_gpu(tmp_path):
    """`--status` GPU'siz ham konfiguratsiyani ko'rsatadi (3D AI nega o'chiq)."""
    code, payload = _run(
        ["--status"],
        env={"AI3D_HOME": str(tmp_path / "yoq_home"), "AI3D_STATUS_PROBE": "0"},
    )
    assert code == 0
    assert payload["any_present"] is False
    assert payload["probe"] is False
    assert set(payload["backends"]) == {"triposr", "sf3d", "trellis"}
    assert payload["home"].endswith("yoq_home")
    assert payload["timeout_seconds"] > 0


def test_status_flag_marks_present_backend(tmp_path):
    home = tmp_path / "ai3d"
    (home / "TripoSR").mkdir(parents=True)
    (home / "TripoSR" / "run.py").write_text("print('stub')", encoding="utf-8")
    code, payload = _run(["--status", "--no-probe"], env={"AI3D_HOME": str(home)})
    assert code == 0
    assert payload["any_present"] is True
    assert payload["backends"]["triposr"]["present"] is True
