"""Sxema versiyasi (69/B4): yangi baza, qayta init va mavjud baza.

Boshqa PC'ga ko'chirilganda qaysi sxema turganini bilish va migratsiyani
xavfsiz qo'llash uchun `schema_meta` jadvali joriy etildi.
"""
from __future__ import annotations

import sqlite3

import database


def _fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "fresh.db"))
    database.init_db()
    return tmp_path / "fresh.db"


def test_fresh_database_gets_current_schema_version(tmp_path, monkeypatch):
    db_file = _fresh_db(tmp_path, monkeypatch)
    assert db_file.exists()
    assert database.get_schema_version() == database.SCHEMA_VERSION


def test_init_is_idempotent(tmp_path, monkeypatch):
    _fresh_db(tmp_path, monkeypatch)
    before = database.get_schema_version()
    database.init_db()
    database.init_db()
    assert database.get_schema_version() == before == database.SCHEMA_VERSION


def test_schema_meta_table_holds_version_string(tmp_path, monkeypatch):
    db_file = _fresh_db(tmp_path, monkeypatch)
    conn = sqlite3.connect(db_file)
    try:
        row = conn.execute(
            "SELECT value FROM schema_meta WHERE key = 'version'"
        ).fetchone()
    finally:
        conn.close()
    assert row is not None
    assert row[0] == str(database.SCHEMA_VERSION)
