"""Bepul kvota tugaganda zaxira modelga o'tish (2026-12-08 benchmark sababi).

`opencode` bepul modeli "Free usage limit reached" qaytarganida `check_model_error`
buni model xatosi deb tanimasa, `run_agent_loop` zaxira zanjirini ishga
tushirmaydi va vazifa sababsiz BLOCKED bo'ladi (editor/notion/slack/sentinel).
"""
from __future__ import annotations

import json
import os

from engine import cli_runner

CONFIG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "config", "engine.json"))


def test_free_usage_limit_is_model_error():
    text = (
        "> build · big-pickle\n"
        "Error: Free usage limit reached. Connect a provider or subscribe to "
        "OpenCode Go to keep going, or switch models."
    )
    err = cli_runner.check_model_error(text)
    assert err, "bepul kvota xatosi model xatosi sifatida tanilmadi"
    assert "Kvota" in err


def test_quota_markers_variants_are_detected():
    for text in (
        "quota exceeded for this model",
        "You are out of credits",
        "insufficient credits remaining",
        "Subscribe to OpenCode Go to keep going",
    ):
        assert cli_runner.check_model_error(text), f"aniqlanmadi: {text}"


def test_clean_output_is_not_flagged():
    assert cli_runner.check_model_error("PASS: dalil tekshirildi, report.json yozildi") is None


def test_engine_declares_multiple_fallback_models():
    with open(CONFIG, encoding="utf-8") as fh:
        data = json.load(fh)
    engine = data["engines"]["opencode"]
    models = engine.get("fallback_models") or []
    assert len(models) >= 3, "zaxira model zanjiri juda qisqa"
    assert models[0] != engine["model"], "zaxira birinchi navbatda asosiy modelni takrorlamasin"

def test_merged_config_keeps_fallback_models():
    """agents.json ustuvor bo'lsa ham fallback_models yo'qolmasin (49-bo'lim)."""
    from engine import cli_runner

    engines = cli_runner.load_engine_config()["engines"]
    assert len(engines["opencode"].get("fallback_models") or []) >= 3
    assert len(engines["opencode_agent"].get("fallback_models") or []) >= 3


def test_provider_blocked_response_is_model_error():
    """92.11: opencode JSON `error` hodisasi — provayder javobni blokladi.

    E2E-2 (kafe sayt) da ish tugagach yakuniy xabar shu bilan qaytdi va CLI
    exit 1 bilan chiqdi; tanilmasa vazifa artefaktlari bilan BLOCKED bo'lardi.
    """
    err = cli_runner.check_model_error("[opencode xato] Provider blocked the response")
    assert err, "provider blocked xatosi model xatosi sifatida tanilmadi"
    assert "blokladi" in err
    assert cli_runner.check_model_error("PASS: report.json yozildi") is None
