"""Vazifa uchun engine tanlash va zaxira engine testlari.

Nima uchun: `agents.json`/`config/engine.json` da engine va timeout bor edi,
lekin vazifa yaratishda engine tanlanmasdi — bitta yo'q CLI ("agy topilmadi")
butun vazifani BLOCKED qilardi.
"""
import asyncio

import database
from engine import cli_runner


def _cfg():
    return {
        "active_engine": "missing_one",
        "engines": {
            "missing_one": {"binary": "definitely_absent_binary_xyz"},
            "ready_one": {"binary": "python", "model": "test-model"},
        },
    }


def test_create_task_persists_engine(isolated_runtime):
    database.create_task("task_engine_01", "t", "p", "painter", engine="agy")
    stored = database.get_task("task_engine_01")
    assert stored["engine"] == "agy"


def test_create_task_without_engine_keeps_null(isolated_runtime):
    database.create_task("task_engine_02", "t", "p", "painter")
    assert database.get_task("task_engine_02")["engine"] is None


def test_resolve_engine_falls_back_to_available_binary(monkeypatch):
    monkeypatch.setattr(
        cli_runner.shutil, "which",
        lambda name: None if name == "definitely_absent_binary_xyz" else f"/{name}",
    )
    key, meta, binary, note = cli_runner.resolve_engine(_cfg())
    assert key == "ready_one" and binary == "python"
    assert "zaxira engine" in note and meta["model"] == "test-model"


def test_resolve_engine_keeps_requested_when_available(monkeypatch):
    monkeypatch.setattr(cli_runner.shutil, "which", lambda name: f"/{name}")
    key, _meta, binary, note = cli_runner.resolve_engine(_cfg(), "missing_one")
    assert (key, binary, note) == ("missing_one", "definitely_absent_binary_xyz", "")


def test_resolve_engine_reports_when_nothing_available(monkeypatch):
    monkeypatch.setattr(cli_runner.shutil, "which", lambda name: None)
    key, _meta, binary, note = cli_runner.resolve_engine(_cfg())
    assert key == "missing_one" and binary == "definitely_absent_binary_xyz"
    assert "ishlaydigan zaxira engine yo'q" in note


def test_run_agent_loop_forwards_task_engine(monkeypatch):
    """Vazifada tanlangan engine haqiqiy agent siklida ishlatiladi."""
    captured = {}

    async def fake_loop(task_id, subagent, task_goal, engine_key=None, ws_broadcast=None,
                        start_total_time=None):
        captured.update(task_id=task_id, engine_key=engine_key)
        return {"status": "PASS"}

    monkeypatch.setattr(cli_runner, "run_real_agent_loop", fake_loop)
    result = asyncio.run(
        cli_runner.run_agent_loop("task_engine_03", "painter", "rasm chiz", engine_key="agy")
    )
    assert result == {"status": "PASS"}
    assert captured == {"task_id": "task_engine_03", "engine_key": "agy"}

def test_hermes_engine_registered_in_both_configs():
    """Hermes CLI engine (`hermes -z`) agents.json va engine.json da bir xil bo'lsin."""
    import json
    import os

    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    for rel in ("agents.json", "config/engine.json"):
        with open(os.path.join(base, rel), encoding="utf-8") as fh:
            data = json.load(fh)
        engines = data.get("agents") or data.get("engines") or {}
        entry = engines.get("hermes")
        assert entry, f"{rel} da hermes engine yo'q"
        assert entry["binary"] == "hermes"
        assert entry["command_template"].startswith('hermes -z "{prompt}"')
        assert "-t terminal,file" in entry["command_template"]
        assert "--ignore-rules" in entry["command_template"]
