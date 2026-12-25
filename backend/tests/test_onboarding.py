"""99-band: /api/onboarding birinchi-ishga-tushirish holati endpointi.

Tekshiradi:
  - javob 200 bo'ldi;
  - `token.ok` — config/api_token mavjudligi (qiymat CHIQMASDI);
  - `engine.{active,available,state,name,state_message}` — cli_runner.get_engine_status'dan;
  - `ok` — token va engine ikkala ham yaxshiroq bo'lsa true;
  - `hints` — xato sabablari ro'yxati (token yo'q / engine yo'q / state != ok);
  - token qiymati javob matnida yo'q.
"""
from __future__ import annotations

import json
import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from main import app  # noqa: E402
import security  # noqa: E402

client = TestClient(app)

TOKEN_FILE = security.token_path()


def _read_token_file() -> str | None:
    if not TOKEN_FILE.exists():
        return None
    try:
        return TOKEN_FILE.read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        return None


def test_onboarding_shape():
    response = client.get("/api/onboarding")
    assert response.status_code == 200, response.text
    body = response.json()

    for key in ("token", "engine", "ok", "hints"):
        assert key in body, key

    assert isinstance(body["token"]["ok"], bool)
    assert body["token"]["ok"] == bool(_read_token_file())

    engine = body["engine"]
    for key in ("active", "available", "state", "name", "state_message"):
        assert key in engine, key
    assert isinstance(engine["available"], bool)
    assert isinstance(body["ok"], bool)
    assert isinstance(body["hints"], list)

    # Agar hammasi yaxshiroq bo'lsa, ok true bo'lishi kerak.
    if body["token"]["ok"] and engine["available"] and engine["state"] == "ok":
        assert body["ok"] is True
        assert body["hints"] == []


def test_onboarding_token_value_not_leaked():
    response = client.get("/api/onboarding")
    body_text = json.dumps(response.json(), ensure_ascii=False)
    token_value = _read_token_file()
    if token_value:
        assert token_value not in body_text, "token qiymati javobga kirib ketgan"


def test_onboarding_hints_when_token_missing(monkeypatch):
    monkeypatch.setattr(security, "token_path", lambda: __import__("pathlib").Path(
        os.path.join(os.path.dirname(__file__), "nonexistent_token_file")
    ))
    response = client.get("/api/onboarding")
    assert response.status_code == 200
    body = response.json()
    assert body["token"]["ok"] is False
    assert body["ok"] is False
    assert any(h["code"] == "token_missing" for h in body["hints"])
