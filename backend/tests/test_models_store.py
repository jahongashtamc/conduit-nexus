"""Model kutubxonasi testlari (82-bo'lim): GLB indeks, traversal himoyasi."""
from __future__ import annotations

import os
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import model_gen
import models_store


@pytest.fixture()
def workspace(tmp_path, monkeypatch):
    root = tmp_path / "workspaces"
    (root / "sculptor").mkdir(parents=True)
    model_gen.build_model("chair", str(root / "sculptor" / "chair.glb"))
    model_gen.build_model("vase", str(root / "sculptor" / "vase.glb"))
    monkeypatch.setattr(models_store, "WORKSPACES_ROOT", str(root))
    return root


def test_list_models_reads_glb_metrics(workspace):
    items = models_store.list_models()
    assert len(items) == 2
    chair = next(item for item in items if item["name"] == "chair.glb")
    assert chair["agent"] == "sculptor"
    assert chair["triangles"] > 0
    assert chair["vertices"] > 0
    assert chair["bytes"] > 100


def test_list_models_sorted_newest_first(workspace):
    items = models_store.list_models()
    assert [item["mtime"] for item in items] == sorted(
        [item["mtime"] for item in items], reverse=True
    )


def test_get_model_returns_metadata(workspace):
    info = models_store.get_model("sculptor/vase.glb")
    assert info is not None
    assert info["triangles"] > 0


def test_get_model_rejects_traversal(workspace):
    with pytest.raises(ValueError):
        models_store.get_model("../secret.glb")


def test_get_model_ignores_non_glb(workspace):
    (workspace / "sculptor" / "notes.txt").write_text("x", encoding="utf-8")
    assert models_store.get_model("sculptor/notes.txt") is None


def test_broken_glb_reports_zero(workspace):
    broken = workspace / "sculptor" / "broken.glb"
    broken.write_bytes(b"not-a-glb-file")
    info = models_store.get_model("sculptor/broken.glb")
    assert info is not None
    assert info["triangles"] == 0


def test_list_models_skips_broken_glb(workspace):
    """Buzuq/bo'sh GLB ro'yxatga tushmasligi shart (0 uchburchakli asset yaroqsiz).

    Ildiz sabab (2026-12-15): `list_models` har qanday `.glb` ni indeksga qo'shardi;
    `sculptor/history/.../cube.glb` (172 B, 0 uchburchak) `/api/models` da turardi.
    """
    (workspace / "sculptor" / "broken.glb").write_bytes(b"glTF\x02\x00\x00\x00" + b"\x00" * 8)
    items = models_store.list_models()
    names = [item["name"] for item in items]
    assert "broken.glb" not in names
    assert "chair.glb" in names and "vase.glb" in names
    assert all(item["triangles"] > 0 for item in items)
