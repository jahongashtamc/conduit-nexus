"""Windows Proactor accept guard (92.13).

Muammo: CPython `BaseProactorEventLoop._start_serving.loop()` `accept()` dan
kelgan OSError ni ko'rganda **tinglash soketini yopadi** (`sock.close()`):

    except OSError as exc:
        if sock.fileno() != -1:
            self.call_exception_handler({'message': 'Accept failed on a socket', ...})
            sock.close()

Windows'da mijoz accept tugaguncha ulanishni uzsa (brauzer `<img>` ni qayta
yuklayotib eskisini bekor qilsa, curl `-m` timeout, httpx timeout) AcceptEx
`WinError 64` ("Указанное сетевое имя более недоступно") bilan tugaydi va
server boshqa HECH QANDAY ulanish qabul qilmaydi — jarayon tirik, vazifalar
davom etadi, lekin API "connection refused" bo'ladi.

`install()` `_start_serving` ni almashtiradi: OSError da soket tirik bo'lsa
accept qayta quroladi, soketni yopmaydi. Faqat Windows'da va idempotent.
"""
from __future__ import annotations

import asyncio
import logging
import os
import time
from typing import Any, Callable, Optional

LOGGER = logging.getLogger("conduit.win_accept_guard")

_INSTALLED = False
_HANDLER_INSTALLED = False
_last_warn_at = 0.0


def _resilient_start_serving(self: Any, protocol_factory: Callable[[], Any], sock: Any,
                             sslcontext: Any = None, server: Any = None, backlog: int = 100,
                             ssl_handshake_timeout: Optional[float] = None,
                             ssl_shutdown_timeout: Optional[float] = None) -> None:
    """CPython `_start_serving` nusxasi, lekin OSError da accept qayta quroladi."""

    def loop(f: Any = None) -> None:
        try:
            if f is not None:
                conn, addr = f.result()
                if self._debug:
                    LOGGER.debug("%r got a new connection from %r: %r", server, addr, conn)
                protocol = protocol_factory()
                if sslcontext is not None:
                    self._make_ssl_transport(
                        conn, protocol, sslcontext, server_side=True,
                        extra={"peername": addr}, server=server,
                        ssl_handshake_timeout=ssl_handshake_timeout,
                        ssl_shutdown_timeout=ssl_shutdown_timeout,
                    )
                else:
                    self._make_socket_transport(
                        conn, protocol, extra={"peername": addr}, server=server,
                    )
            if self.is_closed():
                return
            f = self._proactor.accept(sock)
        except OSError as exc:
            if sock.fileno() == -1 or self.is_closed():
                # Soket allaqachon yopilgan (yoki loop yopilmoqda) — qayta qurolmaymiz.
                return
            winerror = getattr(exc, "winerror", None)
            # 64 = ERROR_NETNAME_DELETED (mijoz accept tugashidan oldin uzdi),
            # 995 = ERROR_OPERATION_ABORTED, 10054 = WSAECONNRESET.
            if winerror in (64, 995, 10054):
                global _last_warn_at
                now = time.monotonic()
                if now - _last_warn_at > 5.0:
                    _last_warn_at = now
                    LOGGER.warning(
                        "accept bekor qilindi (WinError %s) — tinglash soketi tirik, accept qayta quroladi",
                        winerror,
                    )
                self.call_soon(loop)
                return
            self.call_exception_handler({
                "message": "Accept failed on a socket",
                "exception": exc,
                "socket": sock,
            })
            sock.close()
            return
        except asyncio.CancelledError:
            # server.close() kutilayotgan accept future'ini bekor qiladi — jim yopamiz.
            sock.close()
            return
        except Exception:  # noqa: BLE001 - kutilmagan xato: standart xatti-harakat
            sock.close()
            return
        else:
            self._accept_futures[sock.fileno()] = f
            f.add_done_callback(loop)

    self.call_soon(loop)


def install() -> bool:
    """Windows proactor loop uchun guard'ni o'rnatadi. O'rnatildi → True."""
    global _INSTALLED
    if _INSTALLED:
        return True
    if os.name != "nt":
        return False
    try:
        from asyncio import proactor_events
    except ImportError:  # pragma: no cover - Windows bo'lmagan muhit
        return False
    cls = proactor_events.BaseProactorEventLoop
    setattr(cls, "_start_serving", _resilient_start_serving)
    # accept_coro future'i OSError ni ko'rsa asyncio "Task exception was never
    # retrieved" deb shovqin qiladi — shu bitta xabarni filtrlaydigan handler.
    global _HANDLER_INSTALLED
    if not _HANDLER_INSTALLED:
        original = cls.default_exception_handler

        def default_exception_handler(self: Any, context: dict) -> None:
            exc = context.get("exception")
            if (context.get("message") == "Task exception was never retrieved"
                    and isinstance(exc, OSError)
                    and getattr(exc, "winerror", None) in (64, 995, 10054)):
                return
            original(self, context)

        setattr(cls, "default_exception_handler", default_exception_handler)
        _HANDLER_INSTALLED = True
    _INSTALLED = True
    return True
