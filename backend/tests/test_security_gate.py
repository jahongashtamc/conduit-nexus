r"""Xavfsizlik chegarasi testlari (P0).

Har bir test HAQIQIY protokolni tekshiradi: tokensiz 401, begona Host 400,
`\` bilan traversal 400 va fayl yozilmaydi, WS auth'siz 1008.
Shim (`conftest`) bu testlarda `authenticate=False` yoki bo'sh sarlavha bilan
chetlab o'tiladi.
"""

import os

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

import security
from main import app

TEST_API_TOKEN = os.environ["CONDUIT_API_TOKEN"]
TOKEN = {"X-Conduit-Token": TEST_API_TOKEN}
NO_TOKEN = {"X-Conduit-Token": ""}


@pytest.fixture()
def client():
    client = TestClient(app)
    yield client
    client.close()


# --- sof funksiyalar -------------------------------------------------------

def test_safe_join_allows_inside(tmp_path):
    inside = security.safe_join(tmp_path, "a", "b.txt")
    assert inside.startswith(os.path.realpath(str(tmp_path)))


@pytest.mark.parametrize(
    "bad",
    [
        "..",
        "../x",
        r"..\\..\\config\\tokens",
        "C:/Windows/win.ini",
        "\\\\?\\C:\\Windows",
        "file.txt:stream",
        "x\x00y",
    ],
)
def test_safe_join_rejects_escape(tmp_path, bad):
    with pytest.raises(ValueError):
        security.safe_join(tmp_path, bad)


# --- Host / Origin ---------------------------------------------------------

def test_host_allowed_loopback_and_test():
    assert security.host_allowed("127.0.0.1:8000")
    assert security.host_allowed("localhost:3000")
    assert security.host_allowed("testserver")
    assert security.host_allowed("[::1]:8000")


def test_host_rejects_dns_rebinding():
    assert not security.host_allowed("evil.example.com")
    assert not security.host_allowed("")
    assert not security.host_allowed(None)


def test_origin_defaults_and_missing():
    assert security.origin_allowed("http://127.0.0.1:3000")
    assert security.origin_allowed(None)  # CLI/test mijoz
    assert not security.origin_allowed("http://evil.example.com")


# --- HTTP chegara ----------------------------------------------------------

def test_health_is_public(client):
    assert client.get("/api/health").status_code == 200


def test_api_requires_token(client):
    assert client.get("/api/apps", headers=NO_TOKEN).status_code == 401


def test_api_with_token_works(client):
    response = client.get("/api/apps", headers=TOKEN)
    assert response.status_code == 200


def test_bad_token_is_rejected(client):
    response = client.get("/api/apps", headers={"X-Conduit-Token": "not-the-token"})
    assert response.status_code == 401


def test_foreign_host_rejected(client):
    response = client.get("/api/health", headers={"Host": "evil.example.com"})
    assert response.status_code == 400


def test_cross_site_fetch_rejected(client):
    response = client.get(
        "/api/apps",
        headers={**TOKEN, "Sec-Fetch-Site": "cross-site"},
    )
    assert response.status_code == 403


def test_ws_ticket_returns_token(client):
    response = client.get("/api/ws-ticket", headers=TOKEN)
    assert response.status_code == 200
    assert response.json()["token"] == TEST_API_TOKEN


# --- WebSocket chegara -----------------------------------------------------

def test_ws_requires_auth_message(client):
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/ws/live", authenticate=False) as ws:
            ws.send_json({"type": "auth", "token": "wrong"})
            ws.receive_json()
    assert exc_info.value.code == 1008


def test_ws_accepts_valid_auth_then_init(client):
    with client.websocket_connect("/ws/live", authenticate=False) as ws:
        ws.send_json({"type": "auth", "token": TEST_API_TOKEN})
        assert ws.receive_json()["type"] == "auth_ok"
        assert ws.receive_json()["type"] == "init"


# --- Traversal (haqiqiy vektor) -------------------------------------------

def test_memory_traversal_is_blocked_and_writes_nothing(client):
    target = os.path.join(os.path.dirname(__file__), "..", "..", "config", "tokens.md")
    target = os.path.abspath(target)
    existed = os.path.exists(target)
    response = client.post(
        "/api/memory/..%5C..%5Cconfig%5Ctokens",
        json={"content": "LEAK"},
        headers=TOKEN,
    )
    assert response.status_code == 400, response.text
    assert os.path.exists(target) == existed


def test_research_traversal_is_blocked(client):
    response = client.get("/api/research/..%5C..%5Cconfig%5Ctokens", headers=TOKEN)
    assert response.status_code == 400, response.text


def test_artifact_traversal_rejected():
    import artifacts

    with pytest.raises(ValueError):
        artifacts.safe_artifact_path(r"..\\..\\config\\tokens.md")
