"""Fon operatori: maqsad -> screenshot -> amal -> yangi screenshot (85.5).

Bu modul LLM'ni o'zi chaqirmaydi: chaqiruvchi (agent loop yoki API) `planner`
funksiyasini beradi (`planner(shot_path, history) -> action|None`). Shu bilan
testlar tarmoqsiz, deterministik bo'ladi va operator siklidan mustaqil bo'ladi.
"""
from __future__ import annotations

import json
import logging
import os
import time
from typing import Any, Callable, Dict, List, Optional

import ui_operator

LOGGER = logging.getLogger("conduit.operator")

MAX_STEPS = 40
DEFAULT_URL = "http://127.0.0.1:3000/"


def _load_steps(session: str) -> List[Dict[str, Any]]:
    path = os.path.join(ui_operator.session_dir(session), "steps.jsonl")
    if not os.path.exists(path):
        return []
    rows: List[Dict[str, Any]] = []
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    return rows


def run(
    goal: str,
    planner: Callable[[str, List[Dict[str, Any]]], Optional[Dict[str, Any]]],
    session: str = "operator",
    url: str = DEFAULT_URL,
    max_steps: int = MAX_STEPS,
    stop_file: Optional[str] = None,
    verifier: Optional[Callable[[str], Optional[bool]]] = None,
) -> Dict[str, Any]:
    """Maqsadni bajaradi. `planner` None qaytarsa yoki chegara tugasa to'xtaydi."""
    if not isinstance(goal, str) or not goal.strip():
        raise ui_operator.OperatorError("maqsad bo'sh")
    limit = max(1, min(int(max_steps or MAX_STEPS), MAX_STEPS))
    op = ui_operator.Operator(session, url)
    started = time.time()
    history: List[Dict[str, Any]] = []
    stopped = "max_steps"
    verified: Optional[bool] = None
    try:
        op.start()
        shot = op.screenshot("start")
        for index in range(limit):
            if stop_file and os.path.exists(stop_file):
                stopped = "stop_file"
                break
            try:
                action = planner(shot, list(history))
            except Exception as exc:  # noqa: BLE001 - planner xatosi sikl yiqilmasin, sababi qayd etilsin
                LOGGER.warning("Planner xato: %s: %s", type(exc).__name__, exc)
                stopped = f"planner_error: {type(exc).__name__}: {str(exc)[:200]}"
                break
            if not action:
                # 0 qadamda DONE — maqsad bajarilgan bo'lishi mumkin emas:
                # bu soxta muvaffaqiyat (o'lchangan: model darhol DONE dedi).
                if not history:
                    stopped = "planner_done_immediately"
                    break
                if verifier is None:
                    stopped = "planner_done"
                    break
                try:
                    verified = verifier(shot)
                except Exception as exc:  # noqa: BLE001 - verifier xatosi sikl yiqmasin
                    LOGGER.warning("Verifier xato: %s: %s", type(exc).__name__, exc)
                    verified = None
                if verified is True:
                    stopped = "planner_done"
                elif verified is False:
                    stopped = "goal_not_verified"
                else:
                    stopped = "goal_verify_error"
                break
            try:
                record = op.act(action)
            except ui_operator.OperatorError as exc:
                stopped = f"bad_action: {exc}"
                break
            except Exception as exc:  # noqa: BLE001 - kutilmagan Playwright xatosi siklni yiqitmasin
                LOGGER.warning("Operator amali xato: %s: %s", type(exc).__name__, exc)
                stopped = f"action_error: {type(exc).__name__}: {str(exc)[:150]}"
                break
            history.append({"step": index, **record})
            shot = record.get("shot") or shot
        else:
            stopped = "max_steps"
    finally:
        try:
            op.close()
        except Exception as exc:  # noqa: BLE001 - yopishda xato bo'lsa ham natija qaytadi
            LOGGER.warning("Operator sessiyasi yopilmadi: %s: %s", type(exc).__name__, exc)
    return {
        "success": bool(history) and stopped in ("planner_done", "stop_file"),
        "goal": goal,
        "session": session,
        "steps": len(history),
        "stopped": stopped,
        "verified": verified,
        "seconds": round(time.time() - started, 2),
        "history": history,
        "steps_file": os.path.join(ui_operator.session_dir(session), "steps.jsonl"),
    }
