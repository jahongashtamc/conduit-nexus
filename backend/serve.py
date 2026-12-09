"""Conduit backend supervisor (Windows uchun).

Nima uchun: `uvicorn main:app` ba'zan Windows'da `OSError: [WinError 64]`
bilan butunlay o'ladi (proactor accept halqasi yopilgan ulanishdan keyin
qayta tiklanmaydi) — natijada barcha subagent vazifalari "connection reset"
bo'ladi. Supervisor server yiqilsa 2 soniyada qayta ko'taradi; startup
`reconcile_orphaned_tasks()` va `project_runner.recover_interrupted()` bilan
osilib qolgan ishlarni INTERRUPTED/paused holatiga o'tkazadi, `resume` bilan
davom etish mumkin.

Ishlatish:
    python serve.py            # odatiy
    python serve.py --port 8001
"""
from __future__ import annotations

import argparse
import sys
import time
import traceback

import uvicorn


def install_accept_guard() -> None:
    """Windows proactor accept halqasini WinError 64 da o'ldirmaslik.

    Python 3.14 + uvicorn: mijoz ulanishni keskin uzsa, `_start_serving` ichidagi
    accept `OSError(winerror=64)` beradi va asyncio TINGLOVCHI SOCKETNI YOPADI —
    server jarayoni tirik qoladi, lekin hech kimni qabul qilmaydi (health DOWN,
    agentlar "connection reset"). Shuning uchun shu holatda socketni yopmaymiz,
    faqat accept'ni qayta ro'yxatga olamiz.

    POSIX'da `asyncio.proactor_events` umuman yo'q (epoll selector ishlaydi),
    shuning uchun bu qo'riqchi faqat Windows'da o'rnatiladi (58-bo'lim).
    """
    if sys.platform != "win32":
        return
    from asyncio import proactor_events

    original = proactor_events.BaseProactorEventLoop._start_serving

    def guarded(self, protocol_factory, sock, sslcontext=None, server=None, backlog=100,
                ssl_handshake_timeout=None, ssl_shutdown_timeout=None):
        def loop(f=None):
            try:
                if f is not None:
                    conn, addr = f.result()
                    protocol = protocol_factory()
                    if sslcontext is not None:
                        self._make_ssl_transport(
                            conn, protocol, sslcontext, server_side=True,
                            extra={'peername': addr}, server=server,
                            ssl_handshake_timeout=ssl_handshake_timeout,
                            ssl_shutdown_timeout=ssl_shutdown_timeout,
                        )
                    else:
                        self._make_socket_transport(
                            conn, protocol, extra={'peername': addr}, server=server
                        )
                if self.is_closed():
                    return
                f = self._proactor.accept(sock)
            except OSError as exc:
                # WinError 64 (ERROR_NETNAME_DELETED) — mijoz uzildi.
                if getattr(exc, 'winerror', None) == 64 and sock.fileno() != -1 and not self.is_closed():
                    try:
                        retry = self._proactor.accept(sock)
                    except OSError:
                        original(self, protocol_factory, sock, sslcontext, server, backlog,
                                 ssl_handshake_timeout, ssl_shutdown_timeout)
                        return
                    self._accept_futures[sock.fileno()] = retry
                    retry.add_done_callback(loop)
                    return
                if sock.fileno() != -1:
                    self.call_exception_handler({
                        'message': 'Accept failed on a socket',
                        'exception': exc,
                        'socket': sock,
                    })
                    sock.close()
            except Exception:  # noqa: BLE001 - accept halqasi hech qachon o'lmasin
                self.call_exception_handler({
                    'message': 'Accept kutilmagan xato',
                    'exception': sys.exc_info()[1],
                    'socket': sock,
                })
            else:
                self._accept_futures[sock.fileno()] = f
                f.add_done_callback(loop)

        self.call_soon(loop)

    proactor_events.BaseProactorEventLoop._start_serving = guarded



def main() -> int:
    parser = argparse.ArgumentParser(description="Conduit backend supervisor")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--log-level", default="info")
    args = parser.parse_args()

    install_accept_guard()

    attempt = 0
    while True:
        attempt += 1
        started = time.time()
        try:
            print(f"[supervisor] uvicorn start (urinish {attempt}) {args.host}:{args.port}", flush=True)
            uvicorn.run("main:app", host=args.host, port=args.port, log_level=args.log_level, reload=False)
            print("[supervisor] uvicorn to'xtadi (normal)", flush=True)
            return 0
        except KeyboardInterrupt:
            print("[supervisor] Ctrl+C — to'xtatildi", flush=True)
            return 0
        except SystemExit:
            raise
        except BaseException:  # noqa: BLE001 - server o'lsa ham supervisor qolishi shart
            lived = round(time.time() - started, 1)
            print(f"[supervisor] server yiqildi ({lived}s yashadi):", file=sys.stderr, flush=True)
            traceback.print_exc()
            time.sleep(2)


if __name__ == "__main__":
    sys.exit(main())
