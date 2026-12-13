"""Operator tsikli: planner -> act -> screenshot (85.5), brauzersiz soxta Operator bilan."""
from __future__ import annotations

import os
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import operator_agent
import ui_operator


class FakeOperator:
    instances = []

    def __init__(self, session, url):
        self.session = session
        self.url = url
        self.actions = []
        self.closed = False
        FakeOperator.instances.append(self)

    def start(self):
        return None

    def screenshot(self, label="step"):
        return f"{label}.png"

    def act(self, action):
        self.actions.append(action)
        return {"action": action.get("action"), "shot": f"shot{len(self.actions)}.png", "seconds": 0.01}

    def close(self):
        self.closed = True


@pytest.fixture
def fake(monkeypatch):
    FakeOperator.instances = []
    monkeypatch.setattr(operator_agent.ui_operator, "Operator", FakeOperator)
    return FakeOperator


def test_planner_done_marks_success(fake):
    plan = [{"action": "click", "target": "#a"}, {"action": "type", "text": "salom"}]
    result = operator_agent.run("ochish", lambda shot, hist: plan.pop(0) if plan else None)
    assert result["success"] is True
    assert result["stopped"] == "planner_done"
    assert result["steps"] == 2
    assert fake.instances[0].closed is True


def test_max_steps_stops_without_success(fake):
    result = operator_agent.run("cheksiz", lambda shot, hist: {"action": "wait", "ms": 10}, max_steps=3)
    assert result["success"] is False
    assert result["stopped"] == "max_steps"
    assert result["steps"] == 3


def test_bad_action_stops_with_reason(fake, monkeypatch):
    def broken_act(self, action):
        raise ui_operator.OperatorError("noma'lum amal")

    monkeypatch.setattr(FakeOperator, "act", broken_act)
    result = operator_agent.run("xato", lambda shot, hist: {"action": "click", "target": "#x"})
    assert result["success"] is False
    assert result["stopped"].startswith("bad_action")


def test_stop_file_breaks_loop(fake, tmp_path):
    stop = tmp_path / "STOP"
    stop.write_text("1", encoding="utf-8")

    def planner(shot, hist):
        return {"action": "wait", "ms": 5}

    result = operator_agent.run("to'xta", planner, stop_file=str(stop))
    assert result["success"] is True
    assert result["stopped"] == "stop_file"
    assert result["steps"] == 0


def test_empty_goal_is_rejected(fake):
    with pytest.raises(ui_operator.OperatorError):
        operator_agent.run("   ", lambda shot, hist: None)
