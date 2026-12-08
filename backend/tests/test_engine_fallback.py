"""Engine darajasidagi zaxira: kvota tugasa boshqa CLI'ga o'tish.

Kontekst: OpenCode bepul kvotasi tugaganda model zanjiri ham ishlamaydi
(2026-12-08 benchmark). Endi `run_agent_loop` BLOCKED + kvota xatosini ko'rsa
`agy` bilan bir marta qayta urinadi.
"""
from __future__ import annotations

import asyncio

import database
from engine import cli_runner


class _Recorder:
    def __init__(self, results):
        self.results = list(results)
        self.calls = []

    async def __call__(self, task_id, subagent, task_goal, engine_key=None, ws_broadcast=None):
        self.calls.append(engine_key)
        return self.results.pop(0)


def _patch(monkeypatch, recorder, active="opencode"):
    monkeypatch.setattr(cli_runner, "_run_agent_loop_inner", recorder)
    monkeypatch.setattr(cli_runner, "load_engine_config", lambda: {"active_engine": active})
    monkeypatch.setattr(database, "add_log", lambda *a, **k: {"status": "ok"})


def test_quota_block_retries_with_agy(monkeypatch):
    recorder = _Recorder(
        [
            {
                "status": "BLOCKED",
                "evidence": "Model xatosi (429/tanilmadi): Kvota xatosi: modelning bepul limiti tugagan",
            },
            {"status": "PASS", "evidence": "PASS: agy bajardi"},
        ]
    )
    _patch(monkeypatch, recorder)
    result = asyncio.run(cli_runner.run_agent_loop("task_x", "sentinel", "audit qil"))
    assert recorder.calls == [None, "agy"]
    assert result["status"] == "PASS"
    assert result["engine_fallback"] == "agy"


def test_non_quota_block_does_not_retry(monkeypatch):
    recorder = _Recorder([{"status": "BLOCKED", "evidence": "CLI xato kodi 1"}])
    _patch(monkeypatch, recorder)
    result = asyncio.run(cli_runner.run_agent_loop("task_y", "editor", "montaj qil"))
    assert recorder.calls == [None]
    assert result["status"] == "BLOCKED"
    assert "engine_fallback" not in result


def test_agy_block_does_not_loop(monkeypatch):
    recorder = _Recorder([{"status": "BLOCKED", "evidence": "Kvota xatosi: limit tugagan"}])
    _patch(monkeypatch, recorder, active="agy")
    result = asyncio.run(cli_runner.run_agent_loop("task_z", "scout", "qidir", engine_key="agy"))
    assert recorder.calls == ["agy"]
    assert result["status"] == "BLOCKED"
