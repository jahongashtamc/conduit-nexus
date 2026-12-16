"""`model_create` sifat darvozasi (89.3): AI chiqishi yaroqsiz bo'lsa parametrikka tushadi."""
from __future__ import annotations

import os
import sys

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import tools  # noqa: E402
from ai3d import mesh_qc  # noqa: E402


def test_ai3d_dry_output_passes_qc(monkeypatch, tmp_path):
    """Dry AI 3D chiqishi sifat nazoratidan o'tadi va `provider=ai3d` bo'lib qaytadi."""
    monkeypatch.setenv("AI3D_BACKEND", "dry")
    result = tools.tool_create_model("vase", "qc_ok.glb", agent_id="test_qc")
    assert result["success"] is True, result
    assert result.get("provider") == "ai3d"
    assert result["metrics"]["triangles"] >= mesh_qc.MIN_TRIANGLES
    assert os.path.isfile(result["path"])
    # GLB haqiqatan model: markaziy o'qish ham tasdiqlaydi.
    ok, reasons, _info = mesh_qc.validate(result["path"], min_triangles=10)
    assert ok is True, reasons


def test_invalid_ai3d_output_falls_back_to_parametric(monkeypatch):
    """QC rad etsa `model_gen` ishlatiladi — foydalanuvchi buzuq mesh olmaydi."""
    monkeypatch.setenv("AI3D_BACKEND", "dry")

    def reject(path, min_triangles=0, max_bytes=0):
        return False, ["sinov: yaroqsiz mesh"], {}

    original = mesh_qc.validate
    monkeypatch.setattr(mesh_qc, "validate", reject)
    result = tools.tool_create_model("chair", "qc_fallback.glb", agent_id="test_qc")
    monkeypatch.setattr(mesh_qc, "validate", original)
    assert result["success"] is True, result
    assert "provider" not in result
    assert os.path.isfile(result["path"])
    ok, reasons, _info = original(result["path"], min_triangles=10)
    assert ok is True, reasons
