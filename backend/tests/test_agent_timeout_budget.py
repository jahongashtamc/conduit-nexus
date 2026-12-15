"""Agent byudjeti va VERDICT shartnomasi regressiya testlari (2026-12-08).

Ildiz sabab: painter/designer 600s global limitda uzilardi, swarm bosqichi esa
agentdan aniq VERDICT JSON shaklini so'ramagani uchun "manifest yo'q" bilan
rad etilardi. Shu ikki xatti-harakat qaytmasligi kerak.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from engine import cli_runner


def test_painter_and_designer_have_own_budget():
    assert cli_runner.agent_timeout_override("painter") == 900
    assert cli_runner.agent_timeout_override("designer") == 900


def test_sentinel_and_voice_have_own_budget():
    # Sentinel auditlari DB'da 982s gacha cho'zilgan, voice 93s.
    assert cli_runner.agent_timeout_override("sentinel") == 1200
    assert cli_runner.agent_timeout_override("voice") == 300


def test_unknown_agent_falls_back_to_global_budget():
    assert cli_runner.agent_timeout_override("scout") == 0
    assert cli_runner.agent_timeout_override("yoq_agent") == 0


def test_contract_shows_exact_verdict_json():
    contract = cli_runner.build_deliverable_contract("designer")
    assert 'VERDICT: {"status": "PASS", "deliverables"' in contract
    assert '"kind": "render"' in contract
    assert 'VERDICT: {"status": "FAIL"' in contract


def test_swarm_stage_honours_agent_budget(monkeypatch):
    """Swarm bosqichi agentning o'z byudjetini qisqartirib qo'ymasligi shart.

    Ildiz sabab: superagent ichida sentinel 600s da qirqilib, "VERDICT
    qaytarmadi" degan soxta FAIL bergan edi (2026-12-09).
    """
    from engine import kernel

    monkeypatch.delenv("NEXUS_SWARM_STAGE_TIMEOUT", raising=False)
    assert kernel._swarm_stage_timeout("sentinel") == 1200
    assert kernel._swarm_stage_timeout("painter") == 900
    assert kernel._swarm_stage_timeout("scout") == 600
    assert kernel._swarm_stage_timeout() == 600


def test_attempt_budget_agent_own_time_wins_over_engine():
    """Engine 600s bo'lsa ham agentning o'z byudjeti (900/1200) ishlatiladi.

    Ildiz sabab: painter/designer opencode engine'ida 600.4-600.5s da BLOCKED
    bo'lgan (conduit.db, 2026-12-06/07) — engine chegarasi agent byudjetini
    bosib ketgan.
    """
    opencode_meta = {"timeout_seconds": 600}
    assert cli_runner.attempt_budget(opencode_meta, {}, "painter") == 900
    assert cli_runner.attempt_budget(opencode_meta, {}, "designer") == 900
    assert cli_runner.attempt_budget(opencode_meta, {}, "sentinel") == 1200


def test_attempt_budget_without_agent_uses_engine_value():
    assert cli_runner.attempt_budget({"timeout_seconds": 600}, {}, "scout") == 600
    assert cli_runner.attempt_budget({"timeout_seconds": 900}, {"timeout_seconds": 300}, "scout") == 900
    assert cli_runner.attempt_budget({}, {}, "scout") == 0
