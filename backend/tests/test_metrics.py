"""B5: ko'rsatkichlar DB'dan hisoblanadi (qo'lda yozilgan raqam yo'q).

Test o'z vaqtinchalik bazasini yaratadi — jonli `conduit.db` ga tegmaydi,
shuning uchun parallel ishlayotgan backend bilan lock bo'lmaydi.
"""
from __future__ import annotations

import sqlite3

import pytest

import metrics


@pytest.fixture()
def seeded(tmp_path, monkeypatch):
    db_path = tmp_path / "metrics.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "CREATE TABLE tasks (task_id TEXT PRIMARY KEY, target_agent TEXT, status TEXT, "
            "total_duration REAL, created_at TEXT)"
        )
        conn.execute(
            "CREATE TABLE resource_ledger (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT, "
            "agent_id TEXT, total_tokens INTEGER, cost_usd REAL, timestamp TEXT)"
        )
        rows = [
            ("painter", "PASS", 100.0),
            ("painter", "PASS", 200.0),
            ("painter", "FAIL", 50.0),
            ("scout", "BLOCKED", 0.0),
            ("scout", "PASS", 90.0),
        ]
        for index, (agent, status, duration) in enumerate(rows):
            task_id = f"task_metrics_{index}"
            conn.execute(
                "INSERT INTO tasks (task_id, target_agent, status, total_duration, created_at) "
                "VALUES (?, ?, ?, ?, datetime('now'))",
                (task_id, agent, status, duration),
            )
            conn.execute(
                "INSERT INTO resource_ledger (task_id, agent_id, total_tokens, cost_usd, timestamp) "
                "VALUES (?, ?, ?, ?, datetime('now'))",
                (task_id, agent, 100, 0.01),
            )
        conn.commit()
    finally:
        conn.close()
    monkeypatch.setattr(metrics, "DB_PATH", str(db_path))
    return db_path


def test_summary_counts_from_db(seeded):
    data = metrics.summary(days=30)
    assert data["total"] == 5
    assert data["counts"]["PASS"] == 3
    assert data["counts"]["FAIL"] == 1
    assert data["counts"]["BLOCKED"] == 1
    assert data["pass_rate"] == 60.0
    assert data["source"] == "conduit.db"
    assert data["cost_usd"] == pytest.approx(0.05)
    assert data["tokens"] == 500


def test_agent_stats_split_by_agent(seeded):
    rows = {row["agent"]: row for row in metrics.agent_stats(days=30)}
    assert rows["painter"]["total"] == 3
    assert rows["painter"]["PASS"] == 2
    assert rows["painter"]["pass_rate"] == 66.7
    assert rows["scout"]["total"] == 2
    assert rows["scout"]["BLOCKED"] == 1


def test_snapshot_shape(seeded):
    data = metrics.snapshot(days=7)
    assert set(data) == {"summary", "agents"}
    assert data["summary"]["days"] == 7
    assert isinstance(data["agents"], list)


def test_metrics_endpoint_returns_db_numbers(seeded):
    from starlette.testclient import TestClient

    import main

    client = TestClient(main.app)
    response = client.get("/api/metrics?days=30")
    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["total"] == 5
    assert payload["summary"]["counts"]["PASS"] == 3
