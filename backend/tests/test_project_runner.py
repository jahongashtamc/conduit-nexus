"""Katta loyiha quvuri: bosqichlar, xotira, to'xtash va resume.

Muhim: haqiqiy CLI agent ishlatilmaydi — `execute_lifecycle` fake bilan
almashtiriladi, shuning uchun test tarmoqsiz va tez ishlaydi.
"""
from __future__ import annotations

import asyncio

import database
import project_runner


def _fake_lifecycle(statuses, calls):
    index = {"i": 0}

    async def fake(task_id: str, agent: str, prompt: str) -> None:
        calls.append({"task_id": task_id, "agent": agent, "prompt": prompt})
        status = statuses[min(index["i"], len(statuses) - 1)]
        index["i"] += 1
        database.update_task_step(task_id, "doer", "PASS", output=f"{agent} bajarildi")
        database.update_task_step(
            task_id,
            "completed",
            status,
            evidence=f"{status}: {agent} bosqichi dalili",
        )

    return fake


def test_create_project_writes_default_phases():
    project = project_runner.create_project("Sun'iy yo'ldosh paneli MVP")
    assert project["status"] == "created"
    assert len(project["phases"]) == len(project_runner.DEFAULT_PHASES)
    assert [p["agent"] for p in project["phases"]][0] == "scout"
    assert all(p["status"] == "pending" for p in project["phases"])


def test_project_runs_all_phases_and_remembers_lessons():
    calls: list = []
    project = project_runner.create_project(
        "Kichik landing sahifa",
        phases=[
            {"agent": "scout", "title": "Tadqiqot", "extra": "manbalarni yig'"},
            {"agent": "designer", "title": "Dizayn", "extra": "birinchi ekran"},
        ],
    )
    result = asyncio.run(project_runner.run_project(project["project_id"], _fake_lifecycle(["PASS"], calls)))
    assert result["status"] == "done"
    assert [p["status"] for p in result["phases"]] == ["done", "done"]
    assert len(calls) == 2
    # Ikkinchi bosqich promptida birinchi bosqich xulosasi bo'lishi shart.
    assert "Tadqiqot" in calls[1]["prompt"]
    assert "Oldingi bosqichlar xulosasi" in calls[1]["prompt"]
    digest = project_runner._memory_digest(project["project_id"])
    assert "Dizayn" in digest


def test_failed_phase_blocks_project_and_resume_continues():
    calls: list = []
    project = project_runner.create_project(
        "Ikki bosqichli loyiha",
        phases=[
            {"agent": "scout", "title": "Tadqiqot"},
            {"agent": "designer", "title": "Dizayn"},
        ],
    )
    first = asyncio.run(project_runner.run_project(project["project_id"], _fake_lifecycle(["PASS", "FAIL"], calls)))
    assert first["status"] == "blocked"
    assert [p["status"] for p in first["phases"]] == ["done", "failed"]

    calls.clear()
    resumed = asyncio.run(
        project_runner.run_project(project["project_id"], _fake_lifecycle(["PASS"], calls))
    )
    assert resumed["status"] == "done"
    assert [p["status"] for p in resumed["phases"]] == ["done", "done"]
    # Bajarilgan birinchi bosqich qayta ishga tushmaydi.
    assert len(calls) == 1
    assert calls[0]["agent"] == "designer"


def test_recover_interrupted_marks_stalled_phases():
    project = project_runner.create_project("Restart sinovi", phases=[{"agent": "scout", "title": "Tadqiqot"}])
    project_runner._update_project(project["project_id"], status="running")
    project_runner._update_phase(project["project_id"], 0, status="running", task_id="prj_x_0")
    assert project_runner.recover_interrupted() >= 1
    after = project_runner.get_project(project["project_id"])
    assert after["status"] == "paused"
    assert after["phases"][0]["status"] == "interrupted"
    database.update_task_status("prj_x_0", "INTERRUPTED", "test") if hasattr(database, "update_task_status") else None
