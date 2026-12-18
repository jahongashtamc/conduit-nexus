"""92.13: Windows Proactor accept guard — WinError 64 da server o'lmasligi."""
from __future__ import annotations

import asyncio
import logging
import os

import pytest

import win_accept_guard


class _Win64Error(OSError):
    """Windows'da AcceptEx "network name no longer available" (cross-platform test uchun)."""

    winerror = 64


class _FakeSock:
    def __init__(self) -> None:
        self.closed = False

    def fileno(self) -> int:
        return 1234

    def close(self) -> None:
        self.closed = True


class _FakeLoop:
    """`_resilient_start_serving` kutadigan minimal loop + proactor."""

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._debug = False
        self._accept_futures = {}
        self._proactor = self
        self._transport_socket = None
        self.closed = False
        self.calls = 0
        self.transports = []
        self.fail_first = True

    # --- proactor API ---
    def accept(self, sock):
        self.calls += 1
        fut = self._loop.create_future()
        if self.fail_first and self.calls == 1:
            fut.set_exception(_Win64Error(22, "netname deleted"))
        else:
            fut.set_result(("CONN", ("127.0.0.1", 5555)))
        return fut

    # --- loop API ---
    def create_future(self):
        return self._loop.create_future()

    def call_soon(self, callback, *args):
        self._loop.call_soon(callback, *args)

    def is_closed(self) -> bool:
        return self.closed

    def _make_socket_transport(self, conn, protocol, extra=None, server=None):
        self.transports.append((conn, protocol, extra, server))

    def _make_ssl_transport(self, *args, **kwargs):  # pragma: no cover
        raise AssertionError("ssl bo'lmasligi kerak")


def test_start_serving_rearms_accept_after_winerror_64():
    """Birinchi accept WinError 64 bilan yiqilsa soket yopilmasin, accept qayta qurolsin."""
    fake = _FakeLoop()
    sock = _FakeSock()
    win_accept_guard._resilient_start_serving(fake, lambda: "PROTO", sock)
    for _ in range(8):
        fake._loop.run_until_complete(asyncio.sleep(0))
    fake._loop.close()

    assert fake.calls >= 2, "accept qayta qurolmadi"
    assert sock.closed is False, "tinglash soketi yopilib qolgan — server o'ladi"
    assert fake.transports and fake.transports[0][0] == "CONN"
    assert fake.transports[0][1] == "PROTO"


def test_start_serving_closes_socket_on_unknown_oserror():
    """Boshqa OSError (masalan, soket buzuq) — standart xatti-harakat: soket yopiladi."""
    fake = _FakeLoop()
    fake.fail_first = False
    sock = _FakeSock()

    real_accept = fake.accept

    def broken_accept(s):
        fake.calls += 1
        fut = fake._loop.create_future()
        fut.set_exception(OSError(10038, "not a socket"))
        return fut

    fake.accept = broken_accept  # type: ignore[method-assign]
    errors = []
    fake.call_exception_handler = lambda ctx: errors.append(ctx)  # type: ignore[attr-defined]
    win_accept_guard._resilient_start_serving(fake, lambda: "PROTO", sock)
    for _ in range(5):
        fake._loop.run_until_complete(asyncio.sleep(0))
    fake._loop.close()

    assert sock.closed is True
    assert errors and errors[0]["message"] == "Accept failed on a socket"
    assert fake.accept is broken_accept
    assert real_accept is not None


@pytest.mark.skipif(os.name != "nt", reason="Windows ProactorEventLoop")
def test_install_patches_proactor_loop_class():
    assert win_accept_guard.install() is True
    from asyncio import proactor_events

    assert proactor_events.BaseProactorEventLoop._start_serving is win_accept_guard._resilient_start_serving
    assert win_accept_guard._INSTALLED is True
    # Idempotent
    assert win_accept_guard.install() is True


@pytest.mark.skipif(os.name != "nt", reason="Windows ProactorEventLoop")
def test_proactor_loop_accepts_normal_connections_after_install(caplog):
    """Patch o'rnatilgach oddiy accept ishlashda davom etadi."""
    win_accept_guard.install()

    async def handle(reader, writer):
        data = await reader.read(64)
        writer.write(b"ECHO:" + data)
        await writer.drain()
        writer.close()

    async def scenario():
        server = await asyncio.start_server(handle, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        writer.write(b"ping")
        await writer.drain()
        reply = await asyncio.wait_for(reader.read(32), timeout=5)
        writer.close()
        server.close()
        await server.wait_closed()
        return reply

    loop = asyncio.new_event_loop()
    try:
        assert loop.run_until_complete(scenario()) == b"ECHO:ping"
    finally:
        loop.close()


@pytest.mark.skipif(os.name != "nt", reason="Windows ProactorEventLoop")
def test_exception_handler_filters_win64_task_noise(caplog):
    win_accept_guard.install()
    loop = asyncio.new_event_loop()
    try:
        with caplog.at_level(logging.ERROR, logger="asyncio"):
            loop.call_exception_handler({
                "message": "Task exception was never retrieved",
                "exception": _Win64Error(22, "netname deleted"),
            })
            assert "netname deleted" not in caplog.text
            loop.call_exception_handler({
                "message": "Task exception was never retrieved",
                "exception": ValueError("boshqa xato"),
            })
            assert "boshqa xato" in caplog.text
    finally:
        loop.close()


@pytest.mark.skipif(os.name != "nt", reason="Windows ProactorEventLoop")
def test_real_proactor_server_survives_abort_storm():
    """Loop band paytida connect→RST yomg'iri WinError 64 beradi — server tirik qoladi."""
    import socket
    import struct
    import threading
    import time

    win_accept_guard.install()

    async def handle(reader, writer):
        try:
            data = await reader.read(16)
            writer.write(b"OK:" + data)
            await writer.drain()
        finally:
            writer.close()

    async def scenario():
        server = await asyncio.start_server(handle, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]

        def storm():
            for _ in range(40):
                sock = socket.socket()
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("hh", 1, 0))
                try:
                    sock.connect(("127.0.0.1", port))
                except OSError:
                    pass
                sock.close()

        thread = threading.Thread(target=storm)
        thread.start()
        time.sleep(0.4)  # event loop bloklanadi — accept kechikadi, mijozlar RST yuboradi
        thread.join()
        await asyncio.sleep(0.1)

        reader, writer = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", port), timeout=5)
        writer.write(b"hi")
        await writer.drain()
        reply = await asyncio.wait_for(reader.read(16), timeout=5)
        writer.close()
        server.close()
        await server.wait_closed()
        return reply

    loop = asyncio.new_event_loop()
    try:
        assert loop.run_until_complete(scenario()) == b"OK:hi"
    finally:
        loop.close()
