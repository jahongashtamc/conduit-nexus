"""ui_operator: amal validatsiyasi va sessiya yo'llari (85.4)."""
from __future__ import annotations

import os
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import ui_operator


def test_session_dir_rejects_unsafe_names(tmp_path, monkeypatch):
    monkeypatch.setattr(ui_operator, "SESSIONS_ROOT", str(tmp_path))
    for bad in ("", "..", "../x", "a/b", "a\\b", "a:b"):
        with pytest.raises(ui_operator.OperatorError):
            ui_operator.session_dir(bad)
    created = ui_operator.session_dir("task_01")
    assert os.path.isdir(created)


def test_normalize_click_and_type():
    assert ui_operator.normalize_action({"action": "click", "target": "#run"}) == {
        "action": "click", "target": "#run"
    }
    assert ui_operator.normalize_action({"action": "type", "text": "salom"}) == {
        "action": "type", "text": "salom"
    }
    with pytest.raises(ui_operator.OperatorError):
        ui_operator.normalize_action({"action": "click"})
    with pytest.raises(ui_operator.OperatorError):
        ui_operator.normalize_action({"action": "type"})


def test_normalize_limits():
    assert ui_operator.normalize_action({"action": "wait", "ms": 999999})["ms"] == 15000
    assert ui_operator.normalize_action({"action": "scroll", "dy": "-300"})["dy"] == -300
    with pytest.raises(ui_operator.OperatorError):
        ui_operator.normalize_action({"action": "scroll", "dy": "past"})
    with pytest.raises(ui_operator.OperatorError):
        ui_operator.normalize_action({"action": "goto", "url": "https://evil.example"})
    assert ui_operator.normalize_action(
        {"action": "goto", "url": "http://127.0.0.1:3000/"}
    )["url"].startswith("http://127.0.0.1")


def test_unknown_action_rejected():
    with pytest.raises(ui_operator.OperatorError):
        ui_operator.normalize_action({"action": "rm -rf"})
    with pytest.raises(ui_operator.OperatorError):
        ui_operator.normalize_action("click")
