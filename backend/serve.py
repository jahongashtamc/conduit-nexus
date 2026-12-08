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


def main() -> int:
    parser = argparse.ArgumentParser(description="Conduit backend supervisor")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--log-level", default="info")
    args = parser.parse_args()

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
