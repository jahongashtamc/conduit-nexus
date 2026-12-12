"""83.2/83.3: video agentlar uchun ochiq kontrakt va vaqt byudjetlari."""
from __future__ import annotations

import json
import os
import sys

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

from engine import cli_runner  # noqa: E402


def test_editor_prompt_has_video_contract():
    text = cli_runner.build_deliverable_contract("editor")
    for needle in ("xfade", "yuv420p", "out.mp4", "_inputs", "libx264"):
        assert needle in text, f"kontraktda yo'q: {needle}"


def test_animator_prompt_has_video_contract():
    text = cli_runner.build_deliverable_contract("animator")
    assert "out." in text and "yuv420p" in text


def test_non_video_agent_has_no_video_contract():
    text = cli_runner.build_deliverable_contract("painter")
    assert "xfade" not in text


def test_video_agent_budgets():
    for agent, expected in (("editor", 900), ("animator", 600)):
        path = os.path.join(BACKEND, "..", "subagents", agent, "app.json")
        with open(path, encoding="utf-8") as handle:
            meta = json.load(handle)
        assert meta.get("timeout_seconds") == expected, f"{agent}: {meta.get('timeout_seconds')}"
