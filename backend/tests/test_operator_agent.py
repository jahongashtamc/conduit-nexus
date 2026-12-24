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
    # To'xtatish 0 qadamda — bu muvaffaqiyat emas (hech narsa bajarilmagan).
    assert result["success"] is False
    assert result["stopped"] == "stop_file"
    assert result["steps"] == 0


def test_stop_file_after_one_step_is_success(fake, tmp_path):
    """Bitta amal bajarilgandan keyin to'xtatilsa — natija muvaffaqiyatli."""
    stop = tmp_path / "STOP"
    calls = {"n": 0}

    def planner(shot, hist):
        calls["n"] += 1
        if calls["n"] == 1:
            # Birinchi amaldan keyin to'xtatamiz: tsikl boshida stop faylni ko'radi.
            stop.write_text("1", encoding="utf-8")
        return {"action": "wait", "ms": 5}

    result = operator_agent.run("to'xta", planner, stop_file=str(stop))
    assert result["steps"] == 1
    assert result["stopped"] == "stop_file"
    assert result["success"] is True


def test_immediate_done_is_not_success(fake):
    """Model 0 qadamda DONE desa — soxta muvaffaqiyat, sabab qayd etiladi."""
    result = operator_agent.run("hech narsa", lambda shot, hist: None)
    assert result["success"] is False
    assert result["steps"] == 0
    assert result["stopped"] == "planner_done_immediately"


def test_empty_goal_is_rejected(fake):
    with pytest.raises(ui_operator.OperatorError):
        operator_agent.run("   ", lambda shot, hist: None)


def test_planner_exception_is_captured(fake):
    def boom(shot, hist):
        raise RuntimeError("planner timeout")

    result = operator_agent.run("xato", boom)
    assert result["success"] is False
    assert result["stopped"].startswith("planner_error")
    assert fake.instances[0].closed is True


def test_finish_with_verifier_true_is_success(fake):
    plan = [{"action": "click", "target": "#a"}]
    seen = []

    def verifier(shot):
        seen.append(shot)
        return True

    result = operator_agent.run("ochish", lambda shot, hist: plan.pop(0) if plan else None,
                                verifier=verifier)
    assert result["success"] is True
    assert result["stopped"] == "planner_done"
    assert result["verified"] is True
    assert seen


def test_finish_with_verifier_false_is_not_success(fake):
    plan = [{"action": "click", "target": "#a"}]
    result = operator_agent.run("ochish", lambda shot, hist: plan.pop(0) if plan else None,
                                verifier=lambda shot: False)
    assert result["success"] is False
    assert result["stopped"] == "goal_not_verified"
    assert result["verified"] is False


def test_finish_with_verifier_error_is_not_success(fake):
    plan = [{"action": "click", "target": "#a"}]
    result = operator_agent.run("ochish", lambda shot, hist: plan.pop(0) if plan else None,
                                verifier=lambda shot: None)
    assert result["success"] is False
    assert result["stopped"] == "goal_verify_error"
