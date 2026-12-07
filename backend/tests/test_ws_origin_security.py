"""`/ws/terminal` Origin tekshiruvi (CSWSH himoyasi).

REGESSIYA (2026-12-06): endpoint faqat client IP'ni tekshirardi. Brauzer
`ws://127.0.0.1:8000/ws/terminal` ga har qanday saytdan ulanib lokal
PowerShell PTY'ni egallashi mumkin edi — Origin umuman tekshirilmagan.
Bu testlar tekshiruvning o'zi va endpointdagi ulanishini qo'riqlaydi.
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import main  # noqa: E402


@pytest.mark.parametrize(
    "origin",
    [
        None,
        "",
        "http://127.0.0.1:3000",
        "http://localhost:3000",
        "http://localhost:3000/",
    ],
)
def test_local_or_missing_origin_is_allowed(origin):
    assert main._origin_is_allowed(origin) is True


@pytest.mark.parametrize(
    "origin",
    [
        "https://evil.example",
        "http://localhost:3001",
        "http://127.0.0.1:9999",
        "null",
    ],
)
def test_foreign_origin_is_rejected(origin):
    assert main._origin_is_allowed(origin) is False


def test_env_can_extend_allowed_origins(monkeypatch):
    monkeypatch.setenv("CONDUIT_ALLOWED_ORIGINS", "https://studio.example")
    assert main._origin_is_allowed("https://studio.example") is True
    assert main._origin_is_allowed("https://other.example") is False


def test_terminal_endpoint_closes_socket_for_foreign_origin():
    """Endpointdagi haqiqiy ulanish: begona Origin 1008 bilan yopiladi."""
    from fastapi.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect

    client = TestClient(main.app)
    with pytest.raises(WebSocketDisconnect) as excinfo:
        with client.websocket_connect(
            "/ws/terminal", headers={"origin": "https://evil.example"}
        ) as ws:
            ws.receive_text()

    assert excinfo.value.code == 1008
