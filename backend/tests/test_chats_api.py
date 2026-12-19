"""93.1: chatlar API si va sxema migratsiyasi (v1 -> v2) testlari.

Qamrov: CRUD (yaratish / ro'yxat / ochish / PATCH / DELETE), xabar qo'shish,
auto-sarlavha (40 belgi), xabarga vazifa biriktirish, tokensiz 401, v1 bazadan
v2 ga migratsiya.
"""
from __future__ import annotations

import os
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import database  # noqa: E402
from main import app  # noqa: E402

NO_TOKEN = {"X-Conduit-Token": ""}


@pytest.fixture()
def client():
    client = TestClient(app)
    yield client
    client.close()


@pytest.fixture()
def chat(client):
    """Test oxirida o'chiriladigan yangi chat."""
    res = client.post("/api/chats", json={"engine": "opencode"})
    assert res.status_code == 200
    data = res.json()
    yield data
    client.delete(f"/api/chats/{data['id']}")


# --- CRUD ------------------------------------------------------------------

def test_create_chat_returns_empty_chat(client, chat):
    assert isinstance(chat["id"], int)
    assert chat["title"] == ""
    assert chat["engine"] == "opencode"
    assert chat["pinned"] is False
    assert chat["messages"] == []
    assert chat["message_count"] == 0


def test_chat_appears_in_list(client, chat):
    res = client.get("/api/chats")
    assert res.status_code == 200
    ids = [row["id"] for row in res.json()["chats"]]
    assert chat["id"] in ids


def test_add_message_auto_title_and_get_chat(client, chat):
    long_text = "  Salom   dunyo,\nbu juda uzun birinchi xabar bo'lib qoladi va qisqaradi  "
    res = client.post(f"/api/chats/{chat['id']}/messages", json={"content": long_text})
    assert res.status_code == 200
    payload = res.json()
    message = payload["message"]
    assert message["role"] == "user"
    assert message["content"] == long_text.strip()
    assert message["task_id"] is None
    # Avto-sarlavha: bo'shliqlar bitta probelga, 40 belgi.
    assert payload["chat"]["title"] == "Salom dunyo, bu juda uzun birinchi xabar"
    assert len(payload["chat"]["title"]) == 40

    detail = client.get(f"/api/chats/{chat['id']}").json()
    assert detail["title"] == payload["chat"]["title"]
    assert detail["message_count"] == 1
    assert len(detail["messages"]) == 1
    assert detail["messages"][0]["task"] is None


def test_second_message_does_not_overwrite_title(client, chat):
    client.post(f"/api/chats/{chat['id']}/messages", json={"content": "Birinchi xabar"})
    second = client.post(f"/api/chats/{chat['id']}/messages", json={"content": "Ikkinchi xabar"}).json()
    assert second["chat"]["title"] == "Birinchi xabar"
    detail = client.get(f"/api/chats/{chat['id']}").json()
    assert [m["content"] for m in detail["messages"]] == ["Birinchi xabar", "Ikkinchi xabar"]


def test_patch_title_and_pin(client, chat):
    res = client.patch(f"/api/chats/{chat['id']}", json={"title": "  Mening   chatim  "})
    assert res.status_code == 200
    assert res.json()["title"] == "Mening chatim"
    res = client.patch(f"/api/chats/{chat['id']}", json={"pinned": True})
    assert res.status_code == 200
    assert res.json()["pinned"] is True
    # Pin'dan keyin ro'yxat boshida turadi.
    listed = client.get("/api/chats").json()["chats"]
    assert listed[0]["id"] == chat["id"]
    # PATCH hech narsa bermasa — 400.
    assert client.patch(f"/api/chats/{chat['id']}", json={}).status_code == 400
    # Mavjud bo'lmagan chat — 404.
    assert client.patch("/api/chats/999999", json={"title": "x"}).status_code == 404


def test_delete_chat_removes_messages(client, chat):
    client.post(f"/api/chats/{chat['id']}/messages", json={"content": "O'chiriladi"})
    res = client.delete(f"/api/chats/{chat['id']}")
    assert res.status_code == 200
    assert res.json()["success"] is True
    assert client.get(f"/api/chats/{chat['id']}").status_code == 404
    ids = [row["id"] for row in client.get("/api/chats").json()["chats"]]
    assert chat["id"] not in ids
    conn = database.get_connection()
    try:
        left = conn.execute(
            "SELECT COUNT(*) FROM chat_messages WHERE chat_id = ?", (chat["id"],)
        ).fetchone()[0]
    finally:
        conn.close()
    assert left == 0
    assert client.delete(f"/api/chats/{chat['id']}").status_code == 404


def test_message_validation(client, chat):
    assert client.post(f"/api/chats/{chat['id']}/messages", json={"content": "   "}).status_code == 400
    assert client.post("/api/chats/999999/messages", json={"content": "salom"}).status_code == 404
    bad_role = client.post(
        f"/api/chats/{chat['id']}/messages", json={"content": "salom", "role": "system"}
    )
    assert bad_role.status_code == 400


def test_attach_task_to_message_and_summary(client, chat):
    task_id = f"test_chat_{os.getpid()}"
    database.create_task(task_id, "Chat vazifasi", "Chat vazifasi", "scout")
    try:
        sent = client.post(
            f"/api/chats/{chat['id']}/messages", json={"content": "Vazifa yarat"}
        ).json()["message"]
        res = client.patch(
            f"/api/chats/{chat['id']}/messages/{sent['id']}", json={"task_id": task_id}
        )
        assert res.status_code == 200
        assert res.json()["message"]["task_id"] == task_id

        detail = client.get(f"/api/chats/{chat['id']}").json()
        attached = [m for m in detail["messages"] if m["id"] == sent["id"]][0]
        assert attached["task"]["task_id"] == task_id
        assert attached["task"]["status"] == "working"
        assert attached["task"]["target_agent"] == "scout"

        missing = client.patch(
            f"/api/chats/{chat['id']}/messages/999999", json={"task_id": task_id}
        )
        assert missing.status_code == 404
    finally:
        database.purge_test_tasks()


def test_chats_require_token(client):
    assert client.get("/api/chats", headers=NO_TOKEN).status_code == 401
    assert client.post("/api/chats", json={}, headers=NO_TOKEN).status_code == 401


# --- migratsiya v1 -> v2 ----------------------------------------------------

def _make_v1_db(path: str) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.execute(
            "CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        conn.execute("INSERT INTO schema_meta (key, value) VALUES ('version', '1')")
        conn.execute(
            "CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT UNIQUE NOT NULL, "
            "title TEXT NOT NULL, prompt TEXT NOT NULL, target_agent TEXT NOT NULL, "
            "status TEXT NOT NULL DEFAULT 'idle', current_step TEXT NOT NULL DEFAULT 'idle', "
            "created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT INTO tasks (task_id, title, prompt, target_agent, created_at, updated_at) "
            "VALUES ('task_old', 'Eski', 'Eski vazifa', 'scout', '2026-01-01T00:00:00', '2026-01-01T00:00:00')"
        )
        conn.commit()
    finally:
        conn.close()


def test_v1_database_is_migrated_to_v2(tmp_path, monkeypatch):
    db_file = tmp_path / "v1.db"
    _make_v1_db(str(db_file))
    monkeypatch.setattr(database, "DB_PATH", str(db_file))

    assert database.get_schema_version() == 1
    database.init_db()
    assert database.get_schema_version() == 2 == database.SCHEMA_VERSION

    # Yangi jadvallar ishlaydi, eski ma'lumot joyida.
    chat = database.create_chat(engine="opencode")
    msg = database.add_chat_message(chat["id"], "user", "Birinchi xabar")
    assert msg is not None
    assert msg["chat_id"] == chat["id"]
    old_task = database.get_task("task_old")
    assert old_task is not None and old_task["title"] == "Eski"

    conn = sqlite3.connect(str(db_file))
    try:
        indexes = [r[1] for r in conn.execute("PRAGMA index_list('chat_messages')").fetchall()]
    finally:
        conn.close()
    assert "idx_chat_messages_chat" in indexes


def test_init_after_migration_is_idempotent(tmp_path, monkeypatch):
    db_file = tmp_path / "v1b.db"
    _make_v1_db(str(db_file))
    monkeypatch.setattr(database, "DB_PATH", str(db_file))
    database.init_db()
    chat = database.create_chat()
    database.add_chat_message(chat["id"], "user", "Saqlanadi")
    database.init_db()
    again = database.get_chat(chat["id"])
    assert again is not None and again["message_count"] == 1
