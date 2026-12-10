"""Terminal: POSIX PTY adapteri va `{"type":"restart"}` (toza sessiya) tarmog'i.

58-bo'lim: terminal faqat Windows/ConPTY'ga tayanardi — loyiha boshqa PC'ga
(Linux/macOS) ko'chirilganda umuman ochilmasdi, TUI ichida qolib ketganda esa
chiqish yo'li yo'q edi. Bu testlar ikkala tuzatishni qulflaydi.
"""
from __future__ import annotations

import asyncio
import os
import time

import pytest

import terminal_session


def test_posix_adapter_matches_winpty_interface():
    """Adapter winpty.PtyProcess bilan bir xil metodlarni berishi shart."""
    for name in ("isalive", "read", "write", "sendintr", "setwinsize", "terminate"):
        assert callable(getattr(terminal_session._PosixPty, name, None)), name


@pytest.mark.skipif(os.name == "nt", reason="POSIX PTY faqat Linux/macOS da mavjud")
def test_posix_pty_spawns_shell_and_echoes(tmp_path):
    shell = os.environ.get("SHELL") or "/bin/sh"
    pty = terminal_session._PosixPty([shell, "-i"], cwd=str(tmp_path), env=dict(os.environ))
    try:
        assert pty.isalive()
        marker = f"posix-pty-{int(time.time())}"
        pty.write(f"echo {marker}\n")
        out = b""
        deadline = time.time() + 10
        while time.time() < deadline and marker.encode() not in out:
            out += pty.read(2048)
        assert marker.encode() in out, out.decode("utf-8", "replace")[:400]
        pty.setwinsize(40, 120)
    finally:
        pty.terminate()
    assert not pty.isalive()


def test_prompt_detection_tolerates_ansi_after_prompt():
    """PowerShell promptidan keyin ANSI keladi — aniqlash baribir ishlashi kerak."""
    assert terminal_session._looks_like_shell_prompt("PS C:\\work>\x1b[0K\x1b[60G") is True
    assert terminal_session._looks_like_shell_prompt("user@host:~/x$ \x1b[0K") is True
    assert terminal_session._looks_like_shell_prompt("# ") is True
    assert terminal_session._looks_like_shell_prompt("Building project... 42%") is False
    assert terminal_session._looks_like_shell_prompt("") is False


def test_restart_recreates_clean_session(monkeypatch):
    """`restart` eski PTY'ni yopadi, buferni tozalaydi va yangisini ochadi."""
    session = terminal_session.TerminalSession()
    calls: list = []

    async def fake_shutdown():
        calls.append("shutdown")

    monkeypatch.setattr(session, "shutdown", fake_shutdown)
    monkeypatch.setattr(session, "_clear_scrollback", lambda: calls.append("clear"))

    def fake_ensure():
        calls.append("ensure")
        return True

    monkeypatch.setattr(session, "_ensure_pty", fake_ensure)

    async def fake_broadcast(text, record=True):
        calls.append(("broadcast", text))

    monkeypatch.setattr(session, "broadcast", fake_broadcast)

    asyncio.run(session.handle_input('{"type":"restart"}'))

    assert calls[0] == "shutdown" and calls[1] == "clear" and calls[2] == "ensure"
    assert isinstance(calls[3], tuple) and "Yangi sessiya" in calls[3][1]


def test_restart_reports_failure_honestly(monkeypatch):
    session = terminal_session.TerminalSession()
    texts: list = []

    async def fake_shutdown():
        return None

    monkeypatch.setattr(session, "shutdown", fake_shutdown)
    monkeypatch.setattr(session, "_clear_scrollback", lambda: None)
    monkeypatch.setattr(session, "_ensure_pty", lambda: False)

    async def fake_broadcast(text, record=True):
        texts.append(text)

    monkeypatch.setattr(session, "broadcast", fake_broadcast)

    asyncio.run(session.handle_input('{"type":"restart"}'))

    assert any("ochilmadi" in text for text in texts), texts
