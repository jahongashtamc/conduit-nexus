"""Swarm bosqichlarining parallel ijrosi (DEBUG.md 53-bo'lim).

Dekompozitsiyadagi barcha bosqichlar mustaqil — ular bitta parallel
to'lqinda yurishi kerak. Ketma-ket ijro superagentni 1112s gacha
cho'zardi.
"""

import asyncio
import time
import uuid

import pytest

import database
from engine.kernel import ConduitKernel

GOAL = "Figma dizayn spec yarat, 3D model render qil va brauzerda skrinshot ol"


def _kernel_with_mission() -> tuple[ConduitKernel, str]:
    kernel = ConduitKernel()
    mission_id = f"test_parallel_{uuid.uuid4().hex[:6]}"
    database.create_task(
        task_id=mission_id,
        title="Parallel swarm mission",
        prompt=GOAL,
        target_agent="super_agent",
        execution_mode="super_agent",
    )
    return kernel, mission_id


def test_stage_waves_are_fully_parallel():
    stages = [
        {"id": "s1", "target_agent": "designer"},
        {"id": "s2", "target_agent": "scout"},
        {"id": "s3", "target_agent": "inspector"},
        {"id": "s4", "target_agent": "sculptor"},
    ]
    waves = ConduitKernel._stage_waves(stages)
    assert len(waves) == 1
    assert [s["id"] for s in waves[0]] == ["s1", "s2", "s3", "s4"]


def test_stage_waves_empty():
    assert ConduitKernel._stage_waves([]) == []


@pytest.mark.anyio
async def test_all_stages_run_in_parallel(monkeypatch):
    from engine import cli_runner

    kernel, mission_id = _kernel_with_mission()
    started: dict[str, float] = {}
    finished: dict[str, float] = {}
    calls: list[str] = []

    async def slow_loop(task_id, subagent, task_goal, ws_broadcast=None):
        calls.append(subagent)
        started[subagent] = time.monotonic()
        await asyncio.sleep(0.35)
        finished[subagent] = time.monotonic()
        return {"status": "PASS", "evidence": f"{subagent} haqiqiy dalil matni"}

    monkeypatch.setattr(cli_runner, "run_agent_loop", slow_loop)

    begin = time.monotonic()
    await kernel.run_super_agent_swarm(mission_id=mission_id, goal=GOAL)
    elapsed = time.monotonic() - begin

    expected = ["designer", "scout", "inspector", "sculptor"]
    assert set(expected).issubset(started), calls

    # Barcha bosqichlar bir vaqtda boshlanishi shart (ketma-ket emas).
    first_starts = [started[a] for a in expected]
    # Barcha bosqichlar birinchi bosqich TUGASHIDAN oldin boshlangan bo'lishi shart —
    # bu ketma-ket ijroni aniq rad etadi va yuklangan mashinada ham barqaror
    # (avval qat'iy 0.2s oyna ishlatilgan edi -> sekin mashinada beqaror test).
    assert max(first_starts) < min(finished.values()), (started, finished)

    # To'lqin davomiyligi ~0.35s; ketma-ket bo'lsa 1.4s bo'lardi. Chegara keng:
    # maqsad "parallel" faktini isbotlash, aniq vaqtni o'lchash emas.
    wave_duration = max(finished.values()) - min(first_starts)
    assert wave_duration < 1.2, f"bosqichlar parallel ishlamadi: {wave_duration:.2f}s"
    assert elapsed < 6.0, f"swarm kutilmagan darajada sekin: {elapsed:.2f}s"


@pytest.mark.anyio
async def test_failed_stage_fails_mission(monkeypatch):
    from engine import cli_runner

    kernel, mission_id = _kernel_with_mission()
    calls: list[str] = []

    async def failing_designer(task_id, subagent, task_goal, ws_broadcast=None):
        calls.append(subagent)
        if subagent == "designer":
            return {"status": "FAIL", "evidence": "Dizayn yiqildi"}
        return {"status": "PASS", "evidence": f"{subagent} dalili"}

    monkeypatch.setattr(cli_runner, "run_agent_loop", failing_designer)

    res = await kernel.run_super_agent_swarm(mission_id=mission_id, goal=GOAL)

    assert res["status"] == "FAIL"
    assert "Dizayn yiqildi" in res["stages"][0]["evidence"]
    stages = {s["target_agent"]: s["status"] for s in database.get_swarm_stages(mission_id)}
    assert stages["designer"] == "failed"
    # Parallel to'lqinda qolgan bosqichlar ham tugaydi — bekor qilinmaydi.
    assert stages["scout"] == "passed"
