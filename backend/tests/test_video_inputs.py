"""83.4: video kirish fayllari uchun umumiy `_inputs` papkasi."""
from __future__ import annotations

import os
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import workspace_manager


@pytest.fixture()
def inputs_root(tmp_path, monkeypatch):
    root = tmp_path / "workspaces"
    root.mkdir()
    monkeypatch.setattr(workspace_manager, "WORKSPACES_ROOT", str(root))
    monkeypatch.setattr(workspace_manager, "INPUTS_ROOT", str(root / "_inputs"))
    return root / "_inputs"


def test_inputs_dir_is_created(inputs_root):
    path = workspace_manager.get_inputs_dir()
    assert os.path.isdir(path)
    assert os.path.samefile(path, inputs_root)


def test_resolve_input_blocks_traversal(inputs_root):
    workspace_manager.get_inputs_dir()
    for bad in ("../secret.mp4", "..\\secret.mp4", "C:/Windows/win.ini", "sub/dir.mp4", ""):
        with pytest.raises(ValueError):
            workspace_manager.resolve_input(bad)


def test_resolve_input_accepts_plain_name(inputs_root):
    workspace_manager.get_inputs_dir()
    target = inputs_root / "clip.mp4"
    target.write_bytes(b"not-a-real-video")
    assert workspace_manager.resolve_input("clip.mp4") == os.path.realpath(str(target))


def test_resolve_input_rejects_absolute(inputs_root):
    workspace_manager.get_inputs_dir()
    with pytest.raises(ValueError):
        workspace_manager.resolve_input(str(inputs_root / "clip.mp4"))
