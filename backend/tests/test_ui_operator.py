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


class _FakeLocator:
    def __init__(self, page, kind, count):
        self.page = page
        self.kind = kind
        self._count = count

    def count(self):
        return self._count

    @property
    def first(self):
        return self

    def click(self, timeout=None):
        self.page.clicked.append(self.kind)


class _FakePage:
    """Playwright page stub: click target qidiruv tartibini tekshiradi."""

    def __init__(self, css=0, role=0, aria=0, label=0, text=1):
        self.counts = {"css": css, "role": role, "aria": aria, "label": label, "text": text}
        self.clicked = []

    def locator(self, selector):
        if selector.startswith("[aria-label="):
            return _FakeLocator(self, "aria", self.counts["aria"])
        return _FakeLocator(self, "css", self.counts["css"])

    def get_by_role(self, role, name=None, exact=None):
        return _FakeLocator(self, "role", self.counts["role"])

    def get_by_label(self, text, exact=None):
        return _FakeLocator(self, "label", self.counts["label"])

    def get_by_text(self, text, exact=None):
        return _FakeLocator(self, "text", self.counts["text"])


def test_click_target_prefers_css_selector():
    page = _FakePage(css=1, role=1, aria=1)
    ui_operator.resolve_click_target(page, "#run").click(timeout=1000)
    assert page.clicked == ["css"]


def test_click_target_falls_back_to_role_button():
    page = _FakePage(css=0, role=1, aria=1)
    ui_operator.resolve_click_target(page, "Bo'limlar menyusi").click()
    assert page.clicked == ["role"]


def test_click_target_falls_back_to_aria_label():
    page = _FakePage(css=0, role=0, aria=1, label=1)
    ui_operator.resolve_click_target(page, "Bo'limlar menyusi").click()
    assert page.clicked == ["aria"]


def test_click_target_falls_back_to_label_then_text():
    page = _FakePage(css=0, role=0, aria=0, label=1)
    ui_operator.resolve_click_target(page, "Qidirish").click()
    assert page.clicked == ["label"]
    page = _FakePage(css=0, role=0, aria=0, label=0, text=1)
    ui_operator.resolve_click_target(page, "Saytlar").click()
    assert page.clicked == ["text"]
