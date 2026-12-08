"""Aniq tanlangan agent global quvur rejimidan ustun turishini qulflaydi.

Regressiya: `kernel_settings.active_mode = 'deepx'` bo'lganda ham foydalanuvchi
"Sentinel" yoki "Painter"ni tanlasa, vazifa 5 bosqichli MVP quvuriga tushib
ketardi va agent o'z ishini bajarmasdan bir xil "17 fayl / 100/100" hisobotini
qaytarardi (DEBUG.md 42-bo'lim).
"""
import asyncio

import pytest

from engine.kernel import ConduitKernel


def test_explicit_agent_bypasses_deepx_pipeline(monkeypatch):
    calls = []

    async def fake_agent_loop(task_id, subagent, task_goal, ws_broadcast=None):
        calls.append((task_id, subagent, task_goal))
        return {"status": "PASS", "evidence": "agent loop"}

    monkeypatch.setattr("engine.kernel.cli_runner.run_agent_loop", fake_agent_loop)

    kernel = ConduitKernel()
    result = asyncio.run(
        kernel.dispatch_task("task_test_42", "sentinel", "security_scan bajaring", mode="deepx")
    )

    assert result["status"] == "PASS"
    assert calls == [("task_test_42", "sentinel", "security_scan bajaring")]


def test_superagent_still_uses_pipeline(monkeypatch):
    async def fake_swarm(self, task_id, prompt):
        return {"status": "PASS", "pipeline": True}

    async def boom(**kwargs):  # pragma: no cover - chaqirilmasligi kerak
        raise AssertionError("super_agent uchun agent loop chaqirilmasligi shart")

    monkeypatch.setattr("engine.kernel.cli_runner.run_agent_loop", boom)
    monkeypatch.setattr(ConduitKernel, "run_super_agent_swarm", fake_swarm)

    kernel = ConduitKernel()
    result = asyncio.run(
        kernel.dispatch_task("task_test_43", "super_agent", "MVP qur", mode="standard")
    )

    assert result["pipeline"] is True
