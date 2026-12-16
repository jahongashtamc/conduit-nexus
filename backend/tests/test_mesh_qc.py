"""Mesh sifat nazorati testlari (89.3): GLB o'qish, validatsiya, LOD talablari.

Testlar GPU/torch talab qilmaydi — GLB fayllari `model_gen` bilan yasaladi.
"""
from __future__ import annotations

import os
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import model_gen  # noqa: E402
from ai3d import mesh_qc  # noqa: E402


def _glb(tmp_path, kind: str = "robot") -> str:
    path = str(tmp_path / f"{kind}.glb")
    info = model_gen.build_model(kind, path)
    assert info["triangles"] > 0
    return path


def test_inspect_reads_real_glb(tmp_path):
    info = mesh_qc.inspect(_glb(tmp_path, "chair"))
    assert info["triangles"] > 0
    assert info["vertices"] > 0
    assert info["bytes"] > 100
    assert info["dimensions"] is not None
    assert all(value > 0 for value in info["dimensions"])


def test_validate_accepts_good_mesh(tmp_path):
    ok, reasons, info = mesh_qc.validate(_glb(tmp_path, "robot"), min_triangles=10)
    assert ok is True, reasons
    assert not reasons
    assert info["triangles"] >= 10


def test_validate_rejects_truncated_file(tmp_path):
    import struct

    path = tmp_path / "broken.glb"
    # Sarlavha 9999 B deb e'lon qiladi, fayl esa 20 B — uzilgan yuklab olishga o'xshaydi.
    path.write_bytes(b"glTF" + struct.pack("<II", 2, 9999) + b"\x00" * 8)
    ok, reasons, info = mesh_qc.validate(str(path))
    assert ok is False
    assert info == {}
    assert any("sarlavhadagi uzunlik" in reason or "chunk" in reason or "JSON" in reason for reason in reasons)


def test_validate_rejects_too_small_file(tmp_path):
    path = tmp_path / "tiny.glb"
    path.write_bytes(b"glTF\x02\x00")
    ok, reasons, _info = mesh_qc.validate(str(path))
    assert ok is False
    assert any("juda kichik" in reason for reason in reasons)


def test_validate_rejects_not_glb(tmp_path):
    path = tmp_path / "note.txt.glb"
    path.write_bytes(b"just a text file, not a mesh at all")
    ok, reasons, _info = mesh_qc.validate(str(path))
    assert ok is False
    assert any("GLB sarlavhasi" in reason for reason in reasons)


def test_validate_rejects_too_few_triangles(tmp_path):
    path = _glb(tmp_path, "cube")  # 12 uchburchak
    ok, reasons, _info = mesh_qc.validate(path, min_triangles=1000)
    assert ok is False
    assert any("uchburchak kam" in reason for reason in reasons)


def test_validate_rejects_oversized_file(tmp_path):
    path = _glb(tmp_path, "cube")
    ok, reasons, _info = mesh_qc.validate(path, min_triangles=1, max_bytes=100)
    assert ok is False
    assert any("juda katta" in reason for reason in reasons)


def test_inspect_reports_material_flag(tmp_path):
    """Material bor-yo'qligi o'lchanadi (`has_material`), lekin rad etish sababi emas.

    Protsedural GLB material yozmaydi va baribir yaroqli; AI chiqishida esa
    vertex-color kutiladi — bu rubrika 5-mezoni, geometry validatsiyasi emas.
    """
    info = mesh_qc.inspect(_glb(tmp_path, "vase"))
    assert isinstance(info["has_material"], bool)
    assert "materials" in info and "colored_primitives" in info
    ok, reasons, _info = mesh_qc.validate(_glb(tmp_path, "vase"), min_triangles=1)
    assert ok is True, reasons


def test_inspect_does_not_import_trimesh_or_torch(tmp_path, monkeypatch):
    """Conduit muhitida trimesh/torch o'rnatilmagan — ular import qilinmasligi shart."""
    import builtins

    real_import = builtins.__import__

    def guarded(name, *args, **kwargs):
        if name.split(".")[0] in ("trimesh", "torch"):
            raise ImportError(f"taqiqlangan import: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    info = mesh_qc.inspect(_glb(tmp_path, "robot"))
    assert info["triangles"] > 0
    assert "generator" in info
