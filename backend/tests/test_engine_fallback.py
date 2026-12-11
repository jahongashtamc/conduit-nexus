"""Engine darajasidagi zaxira: kvota tugasa boshqa CLI'ga o'tish.

Kontekst: OpenCode bepul kvotasi tugaganda model zanjiri ham ishlamaydi
(2026-12-08 benchmark). Endi `run_agent_loop` BLOCKED + kvota xatosini ko'rsa
o'rnatilgan engine'lar zanjiri bo'ylab qayta urinadi: `agy` -> `claude_code`
-> `opencode_agent` -> `opencode` (58-bo'lim: ilgari faqat `agy` sinalardi).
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


ENGINES = {
    "opencode": {"binary": "opencode"},
    "opencode_agent": {"binary": "opencode"},
    "agy": {"binary": "agy"},
    "claude_code": {"binary": "claude"},
}


def _patch(monkeypatch, recorder, active="opencode", installed=("agy",)):
    monkeypatch.setattr(cli_runner, "_run_agent_loop_inner", recorder)
    monkeypatch.setattr(
        cli_runner,
        "load_engine_config",
        lambda: {"active_engine": active, "engines": ENGINES},
    )
    monkeypatch.setattr(cli_runner.shutil, "which", lambda binary: f"/usr/bin/{binary}" if binary in installed else None)
    monkeypatch.setattr(database, "add_log", lambda *a, **k: {"status": "ok"})


QUOTA_BLOCK = {
    "status": "BLOCKED",
    "evidence": "Model xatosi (429/tanilmadi): Kvota xatosi: modelning bepul limiti tugagan",
}


def test_quota_block_retries_with_agy(monkeypatch):
    recorder = _Recorder([QUOTA_BLOCK, {"status": "PASS", "evidence": "PASS: agy bajardi"}])
    _patch(monkeypatch, recorder)
    result = asyncio.run(cli_runner.run_agent_loop("task_x", "sentinel", "audit qil"))
    assert recorder.calls == [None, "agy"]
    assert result["status"] == "PASS"
    assert result["engine_fallback"] == "agy"


def test_chain_skips_blocked_engine_and_tries_next(monkeypatch):
    """`agy` ham bloklansa, zanjir keyingi o'rnatilgan engine'ga o'tadi."""
    recorder = _Recorder(
        [
            QUOTA_BLOCK,
            {"status": "BLOCKED", "evidence": "Kvota xatosi: agy limiti tugagan"},
            {"status": "PASS", "evidence": "PASS: claude bajardi"},
        ]
    )
    _patch(monkeypatch, recorder, installed=("agy", "claude"))
    result = asyncio.run(cli_runner.run_agent_loop("task_x2", "editor", "montaj"))
    assert recorder.calls == [None, "agy", "claude_code"]
    assert result["status"] == "PASS"
    assert result["engine_fallback"] == "claude_code"


def test_all_engines_blocked_reports_tried_list(monkeypatch):
    recorder = _Recorder(
        [
            QUOTA_BLOCK,
            {"status": "BLOCKED", "evidence": "Kvota xatosi"},
            {"status": "BLOCKED", "evidence": "Kvota xatosi"},
        ]
    )
    _patch(monkeypatch, recorder, installed=("agy", "claude"))
    result = asyncio.run(cli_runner.run_agent_loop("task_x3", "scout", "qidir"))
    assert result["status"] == "BLOCKED"
    assert result["engine_fallbacks_tried"] == ["agy", "claude_code"]
    assert "zaxira engine'lar sinaldi: agy, claude_code" in result["evidence"]


def test_no_installed_fallback_keeps_single_call(monkeypatch):
    recorder = _Recorder([QUOTA_BLOCK])
    _patch(monkeypatch, recorder, installed=())
    result = asyncio.run(cli_runner.run_agent_loop("task_x4", "scout", "qidir"))
    assert recorder.calls == [None]
    assert result["status"] == "BLOCKED"
    assert "engine_fallbacks_tried" not in result


def test_non_quota_block_does_not_retry(monkeypatch):
    recorder = _Recorder([{"status": "BLOCKED", "evidence": "CLI xato kodi 1"}])
    _patch(monkeypatch, recorder)
    result = asyncio.run(cli_runner.run_agent_loop("task_y", "editor", "montaj qil"))
    assert recorder.calls == [None]
    assert result["status"] == "BLOCKED"
    assert "engine_fallback" not in result


def test_active_engine_is_not_retried(monkeypatch):
    """Faol engine zanjirda takrorlanmaydi (cheksiz halqa bo'lmasin)."""
    recorder = _Recorder([QUOTA_BLOCK, {"status": "PASS", "evidence": "PASS: claude"}])
    _patch(monkeypatch, recorder, active="agy", installed=("agy", "claude"))
    result = asyncio.run(cli_runner.run_agent_loop("task_z", "scout", "qidir", engine_key="agy"))
    assert recorder.calls == ["agy", "claude_code"]
    assert result["engine_fallback"] == "claude_code"


def test_loopback_dead_gateway_is_dropped_from_agent_env(monkeypatch):
    """O'lgan `ANTHROPIC_BASE_URL` bolaga uzatilmaydi (claude aks holda yiqiladi)."""
    monkeypatch.delenv("CONDUIT_API_TOKEN", raising=False)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://127.0.0.1:8082")
    monkeypatch.setattr(cli_runner, "_loopback_url_dead", lambda url: True)
    env = cli_runner.build_agent_env("scout", "task_env", "/tmp/ws", {})
    assert "ANTHROPIC_BASE_URL" not in env
    assert env["CONDUIT_AGENT"] == "scout"


def test_live_gateway_url_is_kept(monkeypatch):
    monkeypatch.delenv("CONDUIT_API_TOKEN", raising=False)
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:8000/v1")
    monkeypatch.setattr(cli_runner, "_loopback_url_dead", lambda url: False)
    env = cli_runner.build_agent_env("scout", "task_env2", "/tmp/ws", {})
    assert env["OPENAI_BASE_URL"] == "http://127.0.0.1:8000/v1"


def test_engine_meta_url_is_not_touched(monkeypatch):
    """Engine konfiguratsiyasida ataylab berilgan manzil tegilmaydi."""
    monkeypatch.delenv("CONDUIT_API_TOKEN", raising=False)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://127.0.0.1:8082")
    monkeypatch.setattr(cli_runner, "_loopback_url_dead", lambda url: True)
    env = cli_runner.build_agent_env(
        "scout", "task_env3", "/tmp/ws", {"env": {"ANTHROPIC_BASE_URL": "http://127.0.0.1:9999"}}
    )
    assert env["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:9999"


def test_environment_fail_retries_other_engine(monkeypatch):
    """FAIL + muhit sababi (CLI xato kodi) boshqa engine'da qayta sinaladi (69/B3)."""
    recorder = _Recorder([
        {"status": "FAIL", "evidence": "CLI xato kodi 1: agent javob bermadi"},
        {"status": "PASS", "evidence": "PASS: agy bajardi"},
    ])
    _patch(monkeypatch, recorder)
    result = asyncio.run(cli_runner.run_agent_loop("task_f1", "editor", "montaj qil"))
    assert recorder.calls == [None, "agy"]
    assert result["status"] == "PASS"
    assert result.get("engine_fallback") == "agy"


def test_content_fail_is_not_retried(monkeypatch):
    """Kontent xatosi (agent ishi noto'g'ri) boshqa engine'da takrorlanmaydi."""
    recorder = _Recorder([
        {"status": "FAIL", "evidence": "video_render xato: kirish video fayli kerak"},
    ])
    _patch(monkeypatch, recorder)
    result = asyncio.run(cli_runner.run_agent_loop("task_f2", "editor", "montaj qil"))
    assert recorder.calls == [None]
    assert result["status"] == "FAIL"


def test_all_engines_fail_reports_tried(monkeypatch):
    """Barcha engine'lar muhit xatosidan yiqilsa, sinalganlar ro'yxati qaytadi."""
    recorder = _Recorder([
        {"status": "FAIL", "evidence": "CLI xato kodi 1"},
        {"status": "FAIL", "evidence": "CLI xato kodi 1"},
        {"status": "FAIL", "evidence": "CLI xato kodi 1"},
    ])
    _patch(monkeypatch, recorder, installed=("agy", "claude"))
    result = asyncio.run(cli_runner.run_agent_loop("task_f3", "scout", "qidir"))
    assert recorder.calls == [None, "agy", "claude_code"]
    assert result["status"] == "FAIL"
    assert result.get("engine_fallbacks_tried") == ["agy", "claude_code"]
