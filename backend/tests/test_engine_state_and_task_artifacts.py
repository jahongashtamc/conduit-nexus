"""93.2: dvigatel holati (ok/auth/quota/missing) va vazifa artefaktlari testlari."""
from __future__ import annotations

import json
import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import artifacts  # noqa: E402
import workspace_manager  # noqa: E402
from engine import cli_runner  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture()
def client():
    client = TestClient(app)
    yield client
    client.close()


@pytest.fixture()
def isolated_state(tmp_path, monkeypatch):
    """Har test uchun toza `engine_state.json` (repo `config/` ga tegmaydi)."""
    state_file = tmp_path / "engine_state.json"
    monkeypatch.setattr(cli_runner, "ENGINE_STATE_FILE", str(state_file))
    monkeypatch.setattr(cli_runner, "ENGINE_STATES", {})
    monkeypatch.setattr(cli_runner, "_ENGINE_STATES_LOADED", False)
    yield state_file


# --- xato matnidan holat ----------------------------------------------------

@pytest.mark.parametrize(
    "text,expected",
    [
        ("Free usage limit reached for this model", "quota"),
        ("Model xatosi: quota exceeded", "quota"),
        ("Out of credits. Subscribe to opencode go", "quota"),
        ("Kvota xatosi: modelning bepul limiti tugagan", "quota"),
        ("Auth xatosi: API kalit yaroqsiz (401)", "auth"),
        ("Failed to authenticate. No active credentials", "auth"),
        ("invalid api key provided", "auth"),
        ("Provider blocked the response", ""),
        ("Umumiy vaqt limiti", ""),
        ("", ""),
    ],
)
def test_engine_state_from_error(text, expected):
    assert cli_runner.engine_state_from_error(text) == expected


# --- saqlash / o'qish --------------------------------------------------------

def test_record_engine_state_roundtrip(isolated_state):
    cli_runner.record_engine_state("opencode", "quota", "free usage limit reached")
    raw = json.loads(isolated_state.read_text(encoding="utf-8"))
    assert raw["opencode"]["state"] == "quota"
    assert "free usage limit" in raw["opencode"]["message"]
    assert raw["opencode"]["updated_at"]

    # Yangi jarayon: kesh tozalanadi, fayldan qayta o'qiladi.
    cli_runner.ENGINE_STATES.clear()
    cli_runner._ENGINE_STATES_LOADED = False
    loaded = cli_runner.reload_engine_states()
    assert loaded["opencode"]["state"] == "quota"


def test_record_engine_state_ignores_unknown_state(isolated_state):
    cli_runner.record_engine_state("opencode", "banana", "x")
    cli_runner.record_engine_state("", "quota", "x")
    assert not isolated_state.exists()


def test_record_engine_state_handles_broken_file(tmp_path, monkeypatch):
    state_file = tmp_path / "engine_state.json"
    state_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(cli_runner, "ENGINE_STATE_FILE", str(state_file))
    monkeypatch.setattr(cli_runner, "ENGINE_STATES", {})
    monkeypatch.setattr(cli_runner, "_ENGINE_STATES_LOADED", False)
    assert cli_runner.reload_engine_states() == {}
    cli_runner.record_engine_state("agy", "ok")
    assert json.loads(state_file.read_text(encoding="utf-8"))["agy"]["state"] == "ok"


# --- /api/engine/status -------------------------------------------------------

def _fake_config():
    return {
        "active_engine": "opencode",
        "engines": {
            "opencode": {"name": "OpenCode", "binary": "opencode"},
            "agy": {"name": "Antigravity", "binary": "agy"},
            "claude_code": {"name": "Claude", "binary": "claude"},
        },
    }


def test_engine_status_states(isolated_state, monkeypatch):
    monkeypatch.setattr(cli_runner, "load_engine_config", _fake_config)
    monkeypatch.setattr(
        cli_runner.shutil,
        "which",
        lambda binary: f"/usr/bin/{binary}" if binary in ("opencode", "agy") else None,
    )
    cli_runner.record_engine_state("opencode", "quota", "free usage limit reached")

    status = cli_runner.get_engine_status()
    engines = status["engines"]
    assert engines["opencode"]["state"] == "quota"
    assert "free usage limit" in engines["opencode"]["state_message"]
    assert engines["agy"]["state"] == "ok"
    assert engines["agy"]["state_message"] == ""
    assert engines["claude_code"]["state"] == "missing"
    assert engines["claude_code"]["available"] is False
    assert status["active_engine"] == "opencode"


def test_engine_status_success_clears_error(isolated_state, monkeypatch):
    monkeypatch.setattr(cli_runner, "load_engine_config", _fake_config)
    monkeypatch.setattr(cli_runner.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    cli_runner.record_engine_state("opencode", "auth", "401")
    assert cli_runner.get_engine_status()["engines"]["opencode"]["state"] == "auth"
    cli_runner.record_engine_state("opencode", "ok")
    assert cli_runner.get_engine_status()["engines"]["opencode"]["state"] == "ok"


def test_engine_status_endpoint_has_state(client, isolated_state, monkeypatch):
    monkeypatch.setattr(cli_runner, "load_engine_config", _fake_config)
    monkeypatch.setattr(cli_runner.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    res = client.get("/api/engine/status")
    assert res.status_code == 200
    engines = res.json()["engines"]
    assert engines
    for meta in engines.values():
        assert meta["state"] in ("ok", "auth", "quota", "missing")


# --- vazifa artefaktlari ------------------------------------------------------

@pytest.fixture()
def fake_workspaces(tmp_path, monkeypatch):
    root = tmp_path / "workspaces"
    task_dir = root / "sculptor" / "tasks" / "task_abc123"
    evidence_dir = root / "sculptor" / "evidence" / "task_abc123"
    other_dir = root / "scout" / "tasks" / "task_other"
    for folder in (task_dir, evidence_dir, other_dir):
        folder.mkdir(parents=True, exist_ok=True)
    (task_dir / "render.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32)
    (task_dir / "render_side.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 16)
    (task_dir / "model.glb").write_bytes(b"glTF" + b"0" * 32)
    (task_dir / "notes.md").write_text("# eslatma", encoding="utf-8")
    (evidence_dir / "view_1.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 8)
    (other_dir / "render.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 8)
    import models_store

    monkeypatch.setattr(workspace_manager, "WORKSPACES_ROOT", str(root))
    monkeypatch.setattr(models_store, "WORKSPACES_ROOT", str(root))
    return root


def test_task_artifacts_groups(fake_workspaces):
    groups = artifacts.task_artifacts("task_abc123")
    image_paths = [e["path"] for e in groups["images"]]
    assert image_paths[0] == "sculptor/tasks/task_abc123/render.png"
    assert "sculptor/tasks/task_abc123/render_side.png" in image_paths
    assert "sculptor/evidence/task_abc123/view_1.png" in image_paths
    assert all(e["bytes"] > 0 for e in groups["images"])
    assert [e["path"] for e in groups["models"]] == ["sculptor/tasks/task_abc123/model.glb"]
    assert [e["path"] for e in groups["files"]] == ["sculptor/tasks/task_abc123/notes.md"]


def test_task_artifacts_missing_task_is_empty(fake_workspaces):
    groups = artifacts.task_artifacts("task_nope")
    assert groups == {"images": [], "models": [], "files": []}


@pytest.mark.parametrize("bad", ["", "../x", "task/a", "task..x", "task\\x"])
def test_task_artifacts_rejects_bad_task_id(fake_workspaces, bad):
    with pytest.raises(ValueError):
        artifacts.task_artifacts(bad)


def test_task_artifacts_endpoint(client, fake_workspaces):
    res = client.get("/api/tasks/task_abc123/artifacts")
    assert res.status_code == 200
    body = res.json()
    assert body["task_id"] == "task_abc123"
    assert body["models"][0]["path"] == "sculptor/tasks/task_abc123/model.glb"
    assert body["images"]
    assert client.get("/api/tasks/..bad../artifacts").status_code in (400, 404)


def test_task_artifacts_paths_resolve_through_file_endpoints(client, fake_workspaces):
    """`path` maydonlari /api/artifacts/file va /api/models/file bilan ochiladi."""
    body = client.get("/api/tasks/task_abc123/artifacts").json()
    image = body["images"][0]["path"]
    model = body["models"][0]["path"]
    res_img = client.get("/api/artifacts/file", params={"path": image})
    assert res_img.status_code == 200
    assert res_img.headers["content-type"].startswith("image/png")
    res_model = client.get("/api/models/file", params={"path": model})
    assert res_model.status_code == 200
