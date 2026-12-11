"""Byudjet/token chegarasi: nol limit bloklamaydi (69/B3, 71-bo'lim).

Tarixda `max_budget_usd = 0.0` bo'lgani uchun 35 ta vazifa
"Byudjet limiti tugadi! Limit: $0.0" bilan bloklangan edi. Endi 0 yoki
manfiy limit "chegara qo'yilmagan" deb qabul qilinadi.
"""
from __future__ import annotations

import database

LIMIT_REASON = "Byudjet limiti"
TOKEN_REASON = "Token limiti"


def _set_limits(max_budget: float, max_tokens: int) -> None:
    with database.get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO resource_settings (id, max_budget_usd, max_tokens) VALUES (1, 5.0, 200000)"
        )
        conn.execute(
            "UPDATE resource_settings SET max_budget_usd = ?, max_tokens = ?, is_blocked = 0, block_reason = NULL WHERE id = 1",
            (max_budget, max_tokens),
        )
        conn.commit()


def _add_usage(tokens: int, cost: float) -> None:
    with database.get_connection() as conn:
        conn.execute(
            "INSERT INTO resource_ledger (task_id, agent_id, total_tokens, cost_usd, timestamp)"
            " VALUES ('task_budget_test', 'painter', ?, ?, '2026-01-01T00:00:00')",
            (tokens, cost),
        )
        conn.commit()


def test_zero_limits_do_not_block(isolated_runtime):
    _set_limits(0, 0)
    _add_usage(1000, 1.5)
    blocked, reason = database.check_resource_limit()
    assert blocked is False
    assert reason is None


def test_negative_limits_do_not_block(isolated_runtime):
    _set_limits(-1, -1)
    _add_usage(1000, 1.5)
    blocked, reason = database.check_resource_limit()
    assert blocked is False


def test_budget_limit_still_blocks(isolated_runtime):
    _set_limits(0.01, 1000000)
    _add_usage(100, 0.02)
    blocked, reason = database.check_resource_limit()
    assert blocked is True
    assert reason and LIMIT_REASON in reason


def test_token_limit_still_blocks(isolated_runtime):
    _set_limits(100.0, 10)
    _add_usage(11, 0.0)
    blocked, reason = database.check_resource_limit()
    assert blocked is True
    assert reason and TOKEN_REASON in reason
