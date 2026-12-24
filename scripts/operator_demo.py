#!/usr/bin/env python3
"""Operator demo: maqsad -> opencode planner -> Playwright amallar (87.4).

Ishlatish:

    python scripts/operator_demo.py --goal "Saytlar bo'limiga o't" --steps 3
    python scripts/operator_demo.py --goal "..." --steps 10 --engine opencode --model opencode/big-pickle

Har qadam skrinshoti `workspaces/operator/<session>/` ga yoziladi, jurnal —
`steps.jsonl`. Natija JSON: success, steps, stopped, seconds.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import operator_agent  # noqa: E402
import operator_planner  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Conduit operator demo (opencode planner)")
    parser.add_argument("--goal", required=True)
    parser.add_argument("--steps", type=int, default=3)
    parser.add_argument("--url", default="http://127.0.0.1:3000/")
    parser.add_argument("--session", default="demo")
    parser.add_argument("--engine", default="opencode")
    parser.add_argument("--model", default="")
    parser.add_argument("--timeout", type=int, default=0)
    parser.add_argument("--no-verify", action="store_true",
                        help="finish dan keyin skrinshotni tekshiruvchi so'rovni o'chirish")
    args = parser.parse_args(argv)

    planner = operator_planner.make_planner(
        args.goal,
        engine_key=args.engine,
        model=args.model or None,
        timeout=args.timeout or None,
    )
    verifier = None
    if not args.no_verify:
        verifier = operator_planner.make_verifier(
            args.goal,
            engine_key=args.engine,
            model=args.model or None,
            timeout=args.timeout or None,
        )
    result = operator_agent.run(
        args.goal,
        planner,
        session=args.session,
        url=args.url,
        max_steps=args.steps,
        verifier=verifier,
    )
    summary = {key: value for key, value in result.items() if key != "history"}
    history = [
        {
            "step": row.get("step"),
            "action": row.get("action"),
            "shot": os.path.basename(str(row.get("shot") or "")),
        }
        for row in result.get("history") or []
    ]
    print(json.dumps({"summary": summary, "history": history}, ensure_ascii=False, indent=2), flush=True)
    return 0 if result.get("success") else 1


if __name__ == "__main__":
    sys.exit(main())
