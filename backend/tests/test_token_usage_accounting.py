"""92.10: Token hisobi — opencode `step_finish` dan haqiqiy token/cost.

Muammo: `resource_ledger` da 100-190 token kabi taxminlar yozilardi (prompt/3),
opencode esa har qadamda haqiqiy `tokens` va `cost` e'lon qiladi. Bu testlar
JSONL hodisalarini o'qish, QADAM sarfini qo'shish (opencode) va jami sarfni
almashtirish (agy/claude) qoidalarini hamda ledger yozuvini qulflaydi.
"""
from __future__ import annotations

import json
import os
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

from engine import cli_runner  # noqa: E402
import database  # noqa: E402

ROOT = os.path.abspath(os.path.join(BACKEND, ".."))
ENGINE_JSON = os.path.join(ROOT, "config", "engine.json")

# Haqiqiy opencode v2.4.5 javobi (qisqartirilgan) — 2026-12-18 da o'lchangan.
OPENCODE_STEP_FINISH = {
    "type": "step_finish",
    "timestamp": 1797551679790,
    "sessionID": "ses_test",
    "part": {
        "id": "prt_test",
        "sessionID": "ses_test",
        "messageID": "msg_test",
        "type": "step-finish",
        "reason": "stop",
        "cost": 0,
        "tokens": {"input": 23050, "output": 3, "reasoning": 0, "cache": {"read": 768, "write": 0}},
    },
}


def test_extract_opencode_step_finish_real_numbers():
    usage = cli_runner.extract_token_usage(OPENCODE_STEP_FINISH)
    assert usage["prompt_tokens"] == 23050 + 768  # input + cache.read
    assert usage["completion_tokens"] == 3
    assert usage["cost_usd"] == 0.0


def test_extract_step_finish_cache_write_and_reasoning():
    event = {
        "type": "step_finish",
        "part": {
            "type": "step-finish",
            "cost": 0.0012,
            "tokens": {"input": 100, "output": 20, "reasoning": 7, "cache": {"read": 10, "write": 5}},
        },
    }
    usage = cli_runner.extract_token_usage(event)
    assert usage["prompt_tokens"] == 115
    assert usage["completion_tokens"] == 27
    assert usage["cost_usd"] == 0.0012


def test_step_finish_without_tokens_is_ignored():
    event = {"type": "step_finish", "part": {"type": "step-finish", "reason": "stop"}}
    assert cli_runner.extract_token_usage(event) == {}


def test_merge_sums_opencode_steps_instead_of_replacing():
    snapshot = {"prompt_tokens": 0, "completion_tokens": 0}
    cli_runner.merge_usage_snapshot(snapshot, OPENCODE_STEP_FINISH)
    second = {
        "type": "step_finish",
        "part": {
            "type": "step-finish",
            "cost": 0.002,
            "tokens": {"input": 400, "output": 100, "reasoning": 0, "cache": {"read": 0, "write": 0}},
        },
    }
    cli_runner.merge_usage_snapshot(snapshot, second)
    assert snapshot["prompt_tokens"] == (23050 + 768) + 400
    assert snapshot["completion_tokens"] == 3 + 100
    assert snapshot["cost_usd"] == pytest.approx(0.002)


def test_merge_keeps_last_for_cumulative_agy_claude_events():
    snapshot = {"prompt_tokens": 0, "completion_tokens": 0}
    first = {"type": "result", "result": {"usage": {"input_tokens": 100, "output_tokens": 50}}}
    second = {"type": "result", "result": {"usage": {"input_tokens": 300, "output_tokens": 120}}}
    cli_runner.merge_usage_snapshot(snapshot, first)
    cli_runner.merge_usage_snapshot(snapshot, second)
    assert snapshot["prompt_tokens"] == 300
    assert snapshot["completion_tokens"] == 120


@pytest.mark.parametrize(
    "event,expected",
    [
        ({"usage": {"input_tokens": 11, "output_tokens": 7}}, (11, 7)),
        ({"message": {"usage": {"prompt_tokens": 12, "completion_tokens": 8}}}, (12, 8)),
        ({"result": {"usage": {"inputTokens": 13, "outputTokens": 9}}}, (13, 9)),
        ({"usage": {"prompt_token_count": 14, "candidates_token_count": 10}}, (14, 10)),
    ],
)
def test_extract_existing_provider_shapes_unchanged(event, expected):
    usage = cli_runner.extract_token_usage(event)
    assert (usage["prompt_tokens"], usage["completion_tokens"]) == expected


def test_extract_usage_empty_for_unrelated_events():
    for event in ({}, {"type": "text", "part": {"text": "OK"}}, {"type": "step_start"}, {"usage": {}}):
        assert cli_runner.extract_token_usage(event) == {}


def test_opencode_engines_enable_json_stream_flag():
    with open(ENGINE_JSON, encoding="utf-8") as fh:
        cfg = json.load(fh)
    for key in ("opencode", "opencode_agent"):
        flag = cfg["engines"][key].get("stream_json_flag")
        assert flag == "--format json", f"{key}: stream_json_flag = {flag!r}"


def test_stream_flag_is_split_into_argv_tokens():
    """cli_runner `--format json` kabi ikki so'zli bayroqni bo'laklab qo'shishi kerak."""
    source = open(cli_runner.__file__, encoding="utf-8", errors="replace").read()
    assert "for token in str(sj_flag).split():" in source
    assert 'elif etype == "text":' in source and 'elif etype == "step_finish":' in source


def test_prompt_size_is_measured_and_logged_not_truncated():
    source = open(cli_runner.__file__, encoding="utf-8", errors="replace").read()
    assert "Prompt hajmi:" in source
    assert "qisqartirilmaydi" in source


def _ledger_last_row() -> dict:
    con = database.get_connection()
    row = con.execute(
        "SELECT task_id, agent_id, prompt_tokens, completion_tokens, total_tokens, cost_usd "
        "FROM resource_ledger ORDER BY id DESC LIMIT 1"
    ).fetchone()
    con.close()
    return dict(row)


def test_record_resource_usage_uses_provider_cost_when_given():
    res = database.record_resource_usage("t_92_10_a", "designer", 23818, 3, 12.5, cost_usd=0.0)
    assert res["cost_usd"] == 0.0
    row = _ledger_last_row()
    assert row["prompt_tokens"] == 23818 and row["completion_tokens"] == 3
    assert row["total_tokens"] == 23821
    assert row["cost_usd"] == 0.0


def test_record_resource_usage_falls_back_to_formula_without_cost():
    res = database.record_resource_usage("t_92_10_b", "scout", 2000, 1000, 5.0)
    expected = round(2000 * 3.0 / 1_000_000 + 1000 * 15.0 / 1_000_000, 6)
    assert res["cost_usd"] == expected
    row = _ledger_last_row()
    assert row["cost_usd"] == expected
    assert row["total_tokens"] == 3000


def test_record_resource_usage_ignores_invalid_cost():
    res = database.record_resource_usage("t_92_10_c", "scout", 1000, 500, 1.0, cost_usd=-5)
    expected = round(1000 * 3.0 / 1_000_000 + 500 * 15.0 / 1_000_000, 6)
    assert res["cost_usd"] == expected
