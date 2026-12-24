"""Vazifalar orasidagi izolyatsiya testlari.

Nima uchun: 531 BLOCKED vazifa va soxta PASS'larning bir sababi — bir agentning
ikki vazifasi bitta papkaga yozardi va bir vazifaning eski artefakti
ikkinchisiga "yangi dalil" bo'lib o'tardi (gate faqat mtime'ni ko'rardi).
"""
import json
import os
import random

import pytest
from PIL import Image

import evidence_gate
import tools
import workspace_manager
from workspace_manager import SecurityViolation


def _png(path, width=256, height=144):
    rng = random.Random(width * 7919 + height)
    Image.frombytes("RGB", (width, height), rng.randbytes(width * height * 3)).save(path, "PNG")
    return path


def _norm(path):
    return str(path).replace("\\", "/")


def test_task_workspaces_are_distinct_and_prepared():
    first = workspace_manager.get_task_workspace("sculptor", "task_alpha")
    second = workspace_manager.get_task_workspace("sculptor", "task_beta")

    assert _norm(first) != _norm(second)
    assert _norm(first).endswith("/sculptor/tasks/task_alpha")
    assert _norm(second).endswith("/sculptor/tasks/task_beta")
    for path in (first, second):
        assert os.path.isdir(path)
        assert os.path.isfile(os.path.join(path, "tools.py"))


@pytest.mark.parametrize("bad_id", ["../escape", "task/../../x", "", "a b", "x" * 65])
def test_unsafe_task_id_is_rejected(bad_id):
    with pytest.raises(SecurityViolation):
        workspace_manager.get_task_workspace("sculptor", bad_id)


def test_resolve_safe_path_uses_task_boundary():
    inside = workspace_manager.resolve_safe_path("sculptor", "robot.png", task_id="task_alpha")
    assert "/tasks/task_alpha/robot.png" in _norm(inside)

    with pytest.raises(SecurityViolation):
        workspace_manager.resolve_safe_path("sculptor", "../../agent_root.png", task_id="task_alpha")


def test_tool_output_dir_follows_current_task(monkeypatch):
    monkeypatch.setenv("CONDUIT_TASK_ID", "task_env")
    out = _norm(tools._agent_out_dir("painter"))
    assert out.endswith("/painter/tasks/task_env")


def test_other_task_artifact_is_not_accepted_as_evidence():
    agent_ws = workspace_manager.get_agent_workspace("painter")
    mine = workspace_manager.get_task_workspace("painter", "task_mine")
    other = workspace_manager.get_task_workspace("painter", "task_other")
    assert os.path.isdir(mine)

    foreign = _png(os.path.join(other, "art.png"), 1280, 720)
    evidence_gate.mark_task_start("task_mine", agent_ws)

    result = evidence_gate.finalize_task(
        "task_mine",
        "PASS",
        {"image": str(foreign), "evidence": "rasm chizildi"},
        "Rasm chiz: quyoshli tog' manzarasi",
        agent_ws,
    )

    assert result["status"] != "PASS", result
    assert "boshqa vazifa" in result["evidence"], result["evidence"]


def test_own_task_artifact_is_accepted():
    agent_ws = workspace_manager.get_agent_workspace("painter")
    task_ws = workspace_manager.get_task_workspace("painter", "task_own")
    render = _png(os.path.join(task_ws, "art.png"), 1280, 720)
    evidence_gate.mark_task_start("task_own", agent_ws)

    result = evidence_gate.finalize_task(
        "task_own",
        "PASS",
        {"image": str(render), "evidence": "rasm chizildi"},
        "Rasm chiz: quyoshli tog' manzarasi",
        agent_ws,
    )

    assert result["status"] == "PASS", result
    assert "sha256" in result["evidence"]


def test_bare_filename_resolves_inside_current_task():
    """Agent faqat fayl nomini yozsa, qidiruv joriy vazifa papkasidan boshlanadi."""
    agent_ws = workspace_manager.get_agent_workspace("painter")
    task_ws = workspace_manager.get_task_workspace("painter", "task_bare")
    other = workspace_manager.get_task_workspace("painter", "task_bare_other")
    mine = _png(os.path.join(task_ws, "art.png"), 1280, 720)
    # Boshqa vazifada bir xil nomli, kattaroq va yangiroq fayl bor.
    _png(os.path.join(other, "art.png"), 1920, 1080)
    evidence_gate.mark_task_start("task_bare", agent_ws)

    result = evidence_gate.finalize_task(
        "task_bare",
        "PASS",
        {"image": "art.png", "evidence": "rasm tayyor: art.png"},
        "Rasm chiz: quyoshli tog' manzarasi",
        agent_ws,
    )

    assert result["status"] == "PASS", result
    assert result["report"]["image_validation"]["width"] == 1280, result["report"]
    assert os.path.getsize(mine) > 0


def _glb(path):
    """Minimal, lekin haqiqiy GLB (1 uchburchak) — gate poligonni tekshiradi."""
    doc = {
        "asset": {"version": "2.0"},
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "materials": [{"name": "metal"}],
        "accessors": [
            {"count": 3, "type": "VEC3", "componentType": 5126},
            {"count": 3, "type": "SCALAR", "componentType": 5123},
        ],
    }
    import json
    import struct

    json_chunk = json.dumps(doc).encode("utf-8")
    # tools.check_goal 1 KB dan kichik modelni rad etadi.
    json_chunk += b" " * max(1200 - len(json_chunk), (4 - len(json_chunk) % 4) % 4)
    json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)
    bin_chunk = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0) + struct.pack("<3H", 0, 1, 2)
    bin_chunk += b"\0" * ((4 - len(bin_chunk) % 4) % 4)
    total = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)
    with open(path, "wb") as fh:
        fh.write(b"glTF" + struct.pack("<II", 2, total))
        fh.write(struct.pack("<I", len(json_chunk)) + b"JSON" + json_chunk)
        fh.write(struct.pack("<I", len(bin_chunk)) + b"BIN\0" + bin_chunk)
    return path


def test_3d_model_discovery_stays_inside_current_task():
    """Matnda model nomi yo'q bo'lsa ham, faqat joriy vazifa papkasidan topiladi."""
    agent_ws = workspace_manager.get_agent_workspace("sculptor")
    task_ws = workspace_manager.get_task_workspace("sculptor", "task_3d")
    other = workspace_manager.get_task_workspace("sculptor", "task_3d_other")
    render = _png(os.path.join(task_ws, "render.png"), 1280, 720)
    view_side = _png(os.path.join(task_ws, "render_side.png"), 1280, 720)
    model = _glb(os.path.join(task_ws, "robot.glb"))
    # Boshqa vazifada ham model bor — u tanlanmasligi kerak.
    _glb(os.path.join(other, "robot.glb"))
    evidence_gate.mark_task_start("task_3d", agent_ws)
    review_dir = os.path.join(agent_ws, "evidence", "task_3d")
    os.makedirs(review_dir, exist_ok=True)
    with open(os.path.join(review_dir, "visual_review.json"), "w", encoding="utf-8") as fh:
        json.dump({"score": 8.0, "verdict": "accept", "defects": []}, fh)

    result = evidence_gate.finalize_task(
        "task_3d",
        "PASS",
        {"render": render, "views": [view_side], "evidence": "robot tayyor, render qilindi"},
        "3D model yarat: robot",
        agent_ws,
    )

    assert result["status"] == "PASS", result
    assert result["report"]["model_validation"]["triangles"] > 0, result["report"]
    assert os.path.normcase(os.path.dirname(os.path.realpath(model))) == os.path.normcase(
        os.path.realpath(task_ws)
    )


def test_current_task_id_falls_back_to_cwd_when_env_missing(monkeypatch):
    """Hermes CLI terminal subprocessi env'ni tozalaydi — CONDUIT_TASK_ID yetib bormaydi.

    Conduit CLI ni cwd=workspaces/<agent>/tasks/<task_id> bilan ishga tushiradi;
    shu papkadan task_id aniqlanishi kerak (aks holda artefaktlar agent papkasiga
    tushib, vizual tanqid topilmaydi).
    """
    task_ws = workspace_manager.get_task_workspace("sculptor", "task_cwd_fallback")
    monkeypatch.delenv("CONDUIT_TASK_ID", raising=False)
    monkeypatch.chdir(task_ws)
    assert tools._current_task_id("sculptor") == "task_cwd_fallback"
    assert _norm(tools._agent_out_dir("sculptor")) == _norm(task_ws)
    # `tasks` ildizining o'zida task_id yo'q
    monkeypatch.chdir(os.path.dirname(task_ws))
    assert tools._current_task_id("sculptor") == ""


def test_current_task_id_env_wins_over_cwd(monkeypatch):
    task_ws = workspace_manager.get_task_workspace("sculptor", "task_cwd_other")
    monkeypatch.setenv("CONDUIT_TASK_ID", "task_env_wins")
    monkeypatch.chdir(task_ws)
    assert tools._current_task_id("sculptor") == "task_env_wins"
