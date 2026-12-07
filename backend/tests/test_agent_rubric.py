"""Agent rubrikasi (subagents/<id>/rubric.json) testlari."""
import json
import os

import pytest
from PIL import Image

import agent_rubric
import evidence_gate
import workspace_manager


def _png(path, width=600, height=600):
    img = Image.new("RGB", (width, height))
    px = img.load()
    for y in range(height):
        for x in range(0, width, 3):
            px[x, y] = (x % 256, y % 256, (x + y) % 256)
    img.save(path, "PNG")
    return path


def test_defaults_are_stable_for_all_agents():
    for agent, kinds in agent_rubric.DEFAULT_KINDS.items():
        rubric = agent_rubric.default_rubric(agent)
        assert rubric["kinds"] == kinds
        assert rubric["require_manifest"] is True
        assert rubric["limits"] == {}


def test_unknown_agent_has_no_requirements():
    rubric = agent_rubric.default_rubric("noma_lum_agent")
    assert rubric["kinds"] == ()
    assert rubric["require_manifest"] is False


def test_repo_rubrics_load_and_tighten_only_known_kinds():
    for agent in agent_rubric.DEFAULT_KINDS:
        rubric = agent_rubric.load(agent)
        assert rubric["source"].endswith("/rubric.json")
        for kind, limits in rubric["limits"].items():
            assert kind in rubric["kinds"]
            for name, value in limits.items():
                assert name in agent_rubric.LIMIT_METRICS
                assert value > 0


def test_broken_json_fails_closed(tmp_path, monkeypatch):
    agent_dir = tmp_path / "painter"
    agent_dir.mkdir()
    (agent_dir / "rubric.json").write_text("{buzuq", encoding="utf-8")
    monkeypatch.setattr(agent_rubric, "SUBAGENTS_DIR", str(tmp_path))
    with pytest.raises(agent_rubric.RubricError):
        agent_rubric.load("painter")


def test_unknown_limit_key_is_rejected(tmp_path, monkeypatch):
    agent_dir = tmp_path / "painter"
    agent_dir.mkdir()
    (agent_dir / "rubric.json").write_text(
        json.dumps({"version": 1, "limits": {"image": {"min_pixels": 10}}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(agent_rubric, "SUBAGENTS_DIR", str(tmp_path))
    with pytest.raises(agent_rubric.RubricError):
        agent_rubric.load("painter")


def test_limit_for_kind_the_agent_does_not_produce_is_rejected(tmp_path, monkeypatch):
    agent_dir = tmp_path / "painter"
    agent_dir.mkdir()
    (agent_dir / "rubric.json").write_text(
        json.dumps({"version": 1, "limits": {"model": {"min_triangles": 10}}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(agent_rubric, "SUBAGENTS_DIR", str(tmp_path))
    with pytest.raises(agent_rubric.RubricError):
        agent_rubric.load("painter")


def test_missing_manifest_kinds_accepts_aliases():
    manifest = {"deliverables": [{"path": "shot.png", "kind": "screenshot"}]}
    assert agent_rubric.missing_manifest_kinds(manifest, ("render",)) == ()
    manifest = {"deliverables": [{"path": "robot.glb"}]}
    assert agent_rubric.missing_manifest_kinds(manifest, ("model",)) == ()
    assert agent_rubric.missing_manifest_kinds(manifest, ("model", "render")) == ("render",)


def test_rubric_threshold_rejects_too_small_image():
    agent_ws = workspace_manager.get_agent_workspace("painter")
    task_ws = workspace_manager.get_task_workspace("painter", "task_rubric_small")
    small = _png(os.path.join(task_ws, "small.png"), 64, 64)
    evidence_gate.mark_task_start("task_rubric_small", agent_ws)

    result = evidence_gate.finalize_task(
        "task_rubric_small",
        "PASS",
        {"image": small, "evidence": "rasm chizildi: small.png"},
        "Rasm chiz: quyoshli tog' manzarasi",
        agent_ws,
    )

    assert result["status"] == "NEEDS_INSPECTION", result
    assert "chegara" in result["evidence"], result["evidence"]


def test_rubric_threshold_accepts_large_image():
    agent_ws = workspace_manager.get_agent_workspace("painter")
    task_ws = workspace_manager.get_task_workspace("painter", "task_rubric_big")
    big = _png(os.path.join(task_ws, "big.png"), 600, 600)
    evidence_gate.mark_task_start("task_rubric_big", agent_ws)

    result = evidence_gate.finalize_task(
        "task_rubric_big",
        "PASS",
        {"image": big, "evidence": "rasm chizildi: big.png"},
        "Rasm chiz: quyoshli tog' manzarasi",
        agent_ws,
    )

    assert result["status"] == "PASS", result


def test_gate_accepts_plain_text_when_cli_runner_owns_manifest_check():
    """Manifest yo'qligini `cli_runner` bloklaydi; gate faqat o'zi olgan da'volarni tekshiradi."""
    agent_ws = workspace_manager.get_agent_workspace("painter")
    task_ws = workspace_manager.get_task_workspace("painter", "task_manifest_missing")
    _png(os.path.join(task_ws, "art.png"), 600, 600)
    evidence_gate.mark_task_start("task_manifest_missing", agent_ws)

    result = evidence_gate.finalize_task(
        "task_manifest_missing",
        "PASS",
        "Rasm tayyor. VERDICT: PASS art.png 600x600",
        "Rasm chiz: quyoshli tog' manzarasi",
        agent_ws,
    )

    assert result["status"] == "PASS", result
    assert "manifest" not in result["report"]


def test_json_manifest_with_real_deliverable_passes():
    agent_ws = workspace_manager.get_agent_workspace("painter")
    task_ws = workspace_manager.get_task_workspace("painter", "task_manifest_ok")
    _png(os.path.join(task_ws, "art.png"), 600, 600)
    evidence_gate.mark_task_start("task_manifest_ok", agent_ws)
    manifest = {"status": "PASS", "deliverables": [{"path": "art.png", "kind": "image"}]}

    result = evidence_gate.finalize_task(
        "task_manifest_ok",
        "PASS",
        "Rasm tayyor: art.png. VERDICT: " + json.dumps(manifest),
        "Rasm chiz: quyoshli tog' manzarasi",
        agent_ws,
    )

    assert result["status"] == "PASS", result
    assert result["report"]["manifest"]["deliverables"][0]["path"] == "art.png"


def test_json_manifest_with_missing_file_is_rejected():
    agent_ws = workspace_manager.get_agent_workspace("painter")
    task_ws = workspace_manager.get_task_workspace("painter", "task_manifest_fake")
    _png(os.path.join(task_ws, "art.png"), 600, 600)
    evidence_gate.mark_task_start("task_manifest_fake", agent_ws)
    manifest = {
        "status": "PASS",
        "deliverables": [
            {"path": "art.png", "kind": "image"},
            {"path": "yoq_fayl.png", "kind": "image"},
        ],
    }

    result = evidence_gate.finalize_task(
        "task_manifest_fake",
        "PASS",
        "Rasm tayyor. VERDICT: " + json.dumps(manifest),
        "Rasm chiz: quyoshli tog' manzarasi",
        agent_ws,
    )

    assert result["status"] == "NEEDS_INSPECTION", result
    assert "yoq_fayl.png" in result["evidence"], result["evidence"]
