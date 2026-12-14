"""87.2: `/api/operator/goal` — fon operator API'si.

Haqiqiy opencode yoki Playwright chaqirilmaydi: planner va agent monkeypatch.
"""

from __future__ import annotations

import os
import time

import pytest

import main as backend_main
import operator_agent
import operator_planner


@pytest.fixture(autouse=True)
def _clean_runs():
    backend_main.OPERATOR_RUNS.clear()
    yield
    backend_main.OPERATOR_RUNS.clear()


def _client():
    from fastapi.testclient import TestClient

    return TestClient(backend_main.app)


def test_goal_requires_text():
    with _client() as client:
        response = client.post("/api/operator/goal", json={"goal": "   "})
    assert response.status_code == 400


def test_goal_rejects_long_text():
    with _client() as client:
        response = client.post("/api/operator/goal", json={"goal": "x" * 600})
    assert response.status_code == 400


def test_goal_rejects_unsafe_session():
    with _client() as client:
        response = client.post("/api/operator/goal", json={"goal": "test", "session": "../etc"})
    assert response.status_code == 400


def test_goal_runs_in_background_and_reports_result(monkeypatch):
    calls = {}

    def fake_planner(goal, **kwargs):
        calls["planner_goal"] = goal
        return lambda shot, history: None

    def fake_run(goal, planner, session="operator", url=None, max_steps=10, stop_file=None):
        calls["run"] = {"goal": goal, "session": session, "max_steps": max_steps}
        calls["stop_file"] = stop_file
        return {"success": True, "steps": 2, "stopped": "planner_done", "session": session}

    monkeypatch.setattr(operator_planner, "make_planner", fake_planner)
    monkeypatch.setattr(operator_agent, "run", fake_run)

    with _client() as client:
        response = client.post(
            "/api/operator/goal",
            json={"goal": "Saytlar bo'limiga o'tib yangi sayt yarat", "session": "op-test", "max_steps": 5},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["started"] is True and body["session"] == "op-test"

        deadline = time.time() + 5
        status = {}
        while time.time() < deadline:
            status = client.get("/api/operator/status", params={"session": "op-test"}).json()
            if not status.get("running"):
                break
            time.sleep(0.05)

    assert calls["planner_goal"].startswith("Saytlar bo'limiga")
    assert calls["run"]["max_steps"] == 5
    assert calls["stop_file"].endswith("stop")
    assert status["running"] is False
    assert status["result"]["success"] is True
    assert status["result"]["stopped"] == "planner_done"


def test_second_goal_in_same_session_is_rejected(monkeypatch):
    monkeypatch.setattr(operator_planner, "make_planner", lambda goal, **kw: (lambda shot, history: None))
    backend_main.OPERATOR_RUNS["busy"] = {"done": False, "started": time.time()}
    with _client() as client:
        response = client.post("/api/operator/goal", json={"goal": "yana bir", "session": "busy"})
    assert response.status_code == 409


def test_stop_creates_stop_file():
    with _client() as client:
        response = client.post("/api/operator/op-stop/stop")
        assert response.status_code == 200, response.text
        stop_file = response.json()["stop_file"]
        assert os.path.isfile(stop_file)
        os.unlink(stop_file)


def test_status_without_run_reports_not_running():
    with _client() as client:
        payload = client.get("/api/operator/status", params={"session": "yoq"}).json()
    assert payload == {"session": "yoq", "running": False, "result": None}


def test_planner_error_is_reported_not_swallowed(monkeypatch):
    """Planner yiqilsa xato `status.error` da ko'rinadi (jim yopilmaydi)."""

    def boom(shot, history):
        raise operator_planner.PlannerError("opencode javob bermadi")

    monkeypatch.setattr(operator_planner, "make_planner", lambda goal, **kw: boom)
    monkeypatch.setattr(
        operator_agent,
        "run",
        lambda goal, planner, **kwargs: planner("/tmp/x.png", []),
    )

    with _client() as client:
        assert client.post("/api/operator/goal", json={"goal": "xato test", "session": "op-err"}).status_code == 200
        deadline = time.time() + 5
        status = {}
        while time.time() < deadline:
            status = client.get("/api/operator/status", params={"session": "op-err"}).json()
            if not status.get("running"):
                break
            time.sleep(0.05)

    assert status["running"] is False
    assert "PlannerError" in status["error"]
    assert "opencode javob bermadi" in status["error"]
