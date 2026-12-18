"""92.13: inst_* agentlar — event loop bloklanmasligi va 3D ko'rinishlarning gate'ga yetishi.

Ildiz sabab (DEBUG 92.13):
1. `_run_agent_loop_inner` inst_* tarmog'i `tools.tool_*` (bloklovchi sync) ni
   to'g'ridan-to'g'ri async funksiyada chaqirardi: `inst_web` 50+ sekundga event
   loop'ni qulflab, backend API'ni o'ldirardi (accept OSError -> listen socket
   yopilgan). Endi barcha instrument tool chaqiruvlari `asyncio.to_thread` da.
2. `gate_evidence` ga `shot_res["views"]` uzatilmasdi: 92.3 dan keyin 3D vazifa
   "kamida 2 ta ko'rinish" talab qiladi, inst_blender esa hero'ni yuborib
   three_quarter/side ni yo'qotardi -> NEEDS_INSPECTION ("valid 1").
"""
from __future__ import annotations

import asyncio
import os
import time

from PIL import Image

import database
import evidence_gate
import tools
import user_memory
from engine import cli_runner


def _patch_common(monkeypatch):
    """inst_* yo'li uchun yengil stub'lar: DB yozuvlari tashlab yuboriladi, gate stub."""
    monkeypatch.setattr(database, "add_log", lambda *args, **kwargs: None)
    monkeypatch.setattr(database, "update_task_step", lambda *args, **kwargs: None)
    monkeypatch.setattr(evidence_gate, "mark_task_start", lambda *args, **kwargs: None)
    monkeypatch.setattr(user_memory, "update_response", lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_runner, "MAX_ARTIFACT_ATTEMPTS", 1)


def _fake_png(tmp_path, name: str, size=(640, 480)) -> str:
    path = tmp_path / name
    Image.new("RGB", size, (200, 60, 60)).save(path)
    return str(path)


def test_inst_image_tool_runs_off_event_loop(monkeypatch, tmp_path):
    """Bloklovchi warm tool (0.4s sleep) paytida event loop tick ajratib turishi kerak."""
    _patch_common(monkeypatch)
    image = _fake_png(tmp_path, "red.png")
    called = {}

    def slow_gen_image(prompt, width=512, height=512, style="auto", output_path=None, agent_id="painter"):
        called["agent_id"] = agent_id
        time.sleep(0.4)
        return {"success": True, "tool": "gen_image", "image_path": image, "bytes": os.path.getsize(image)}

    monkeypatch.setattr(tools, "tool_gen_image", slow_gen_image)
    monkeypatch.setattr(tools, "tool_check_goal", lambda goal, evidence: {"success": True, "verdict": "PASS"})
    monkeypatch.setattr(
        cli_runner.evidence_gate, "finalize_task",
        lambda *args, **kwargs: {"status": "PASS", "evidence": "PASS: ok"},
    )
    ticks = 0

    async def scenario():
        nonlocal ticks

        async def ticker():
            nonlocal ticks
            while True:
                ticks += 1
                await asyncio.sleep(0.02)

        task = asyncio.create_task(ticker())
        try:
            return await cli_runner._run_agent_loop_inner(
                "task_inst_image_async", "inst_image", "640x480 png rasm yarat: qizil doira"
            )
        finally:
            task.cancel()

    result = asyncio.run(scenario())
    assert result["status"] == "PASS"
    assert called.get("agent_id") == "inst_image"
    # 0.4s / 0.02s = ~20 tick; event loop bloklansa 0-1 bo'lardi.
    assert ticks >= 6, f"event loop bloklangan: 0.4s ichida {ticks} tick"


def test_inst_blender_views_forwarded_to_gate(monkeypatch, tmp_path):
    """Blender wrapper qaytargan 3 ko'rinish gate'ga `views` bo'lib uzatilishi shart."""
    _patch_common(monkeypatch)
    model = tmp_path / "sphere.glb"
    model.write_bytes(b"glTF" + b"\0" * 32)
    views = [
        {"name": name, "angle": angle, "path": _fake_png(tmp_path, f"{name}.png"), "valid": True}
        for name, angle in (("hero", 0), ("three_quarter", 45), ("side", 90))
    ]

    def fake_blender(script_code, model_name="3d_scene", agent_id="sculptor", quality=None):
        return {
            "success": True, "tool": "blender_headless_exec", "model_name": model_name,
            "output_render": views[0]["path"], "web_preview_url": "/static/screenshots/x.png",
            "views": views, "model_artifacts": [{"path": str(model)}], "quality": {}, "assembly": {},
        }

    monkeypatch.setattr(tools, "tool_blender_headless", fake_blender)
    monkeypatch.setattr(tools, "tool_check_goal", lambda goal, evidence: {"success": True, "verdict": "PASS"})
    captured = {}

    def fake_finalize(task_id, claim, evidence, goal, workspace):
        captured.update(evidence)
        return {"status": "PASS", "evidence": "PASS: ok"}

    monkeypatch.setattr(cli_runner.evidence_gate, "finalize_task", fake_finalize)
    result = asyncio.run(cli_runner._run_agent_loop_inner(
        "task_inst_blender_views", "inst_blender", "Blender'da sfera render qil (preview)"
    ))
    assert result["status"] == "PASS"
    assert captured.get("views") == [item["path"] for item in views]
    assert captured.get("render") == views[0]["path"]
    assert captured.get("model") == str(model)


def test_deliverable_contract_kinds_match_rubric():
    """Har agentning DELIVERABLE_CONTRACT kind'i rubric.json talabiga mos bo'lishi shart."""
    import agent_rubric
    from engine import cli_runner

    mismatched = []
    for agent, spec in cli_runner.DELIVERABLE_CONTRACT.items():
        kinds = set(agent_rubric.load(agent).get("kinds") or ())
        if spec["kind"] not in kinds:
            mismatched.append((agent, spec["kind"], sorted(kinds)))
    assert not mismatched, f"DELIVERABLE_CONTRACT kind rubricga zid: {mismatched}"
