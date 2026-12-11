"""Haqiqiy ko'rsatkichlar (B5 / 69-bo'lim).

Barcha raqamlar `conduit.db` dan hisoblanadi — qo'lda yozilgan ball yo'q.
Frontend "Ko'rsatkichlar" bo'limi shu API'ni o'qiydi.
"""
from __future__ import annotations

import os
import sqlite3
from typing import Any, Dict, List

DB_PATH = os.environ.get("CONDUIT_DB_PATH") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "conduit.db"
)

STATUSES = ("PASS", "FAIL", "BLOCKED", "NEEDS_INSPECTION", "INTERRUPTED", "working")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def _rows(sql: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = _connect()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def agent_stats(days: int = 30) -> List[Dict[str, Any]]:
    """Agent kesimida statuslar, o'rtacha vaqt va pass ulushi."""
    rows = _rows(
        """
        SELECT target_agent AS agent, status, COUNT(*) AS n,
               AVG(COALESCE(total_duration, 0)) AS avg_duration
        FROM tasks
        WHERE created_at >= datetime('now', ?)
        GROUP BY target_agent, status
        """,
        (f"-{int(days)} days",),
    )
    agents: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        agent = row["agent"] or "noma'lum"
        item = agents.setdefault(
            agent,
            {"agent": agent, "total": 0, "avg_duration": 0.0, **{s: 0 for s in STATUSES}},
        )
        status = row["status"] if row["status"] in STATUSES else "working"
        item[status] += row["n"]
        item["total"] += row["n"]
        item["avg_duration"] = round(float(row["avg_duration"] or 0), 1)
    result = sorted(agents.values(), key=lambda item: item["total"], reverse=True)
    for item in result:
        item["pass_rate"] = round(100.0 * item["PASS"] / item["total"], 1) if item["total"] else 0.0
    return result


def summary(days: int = 30) -> Dict[str, Any]:
    """Umumiy holat: statuslar bo'yicha soni, o'rtacha vaqt, xarajat."""
    window = (f"-{int(days)} days",)
    counts = {status: 0 for status in STATUSES}
    for row in _rows(
        "SELECT status, COUNT(*) AS n FROM tasks WHERE created_at >= datetime('now', ?) GROUP BY status",
        window,
    ):
        status = row["status"] if row["status"] in STATUSES else "working"
        counts[status] += row["n"]
    avg = _rows(
        "SELECT AVG(COALESCE(total_duration, 0)) AS v FROM tasks WHERE created_at >= datetime('now', ?)",
        window,
    )[0]["v"]
    usage = _rows(
        "SELECT COALESCE(SUM(cost_usd), 0) AS cost, COALESCE(SUM(total_tokens), 0) AS tokens "
        "FROM resource_ledger WHERE timestamp >= datetime('now', ?)",
        window,
    )[0]
    total = sum(counts.values())
    return {
        "days": days,
        "total": total,
        "counts": counts,
        "pass_rate": round(100.0 * counts["PASS"] / total, 1) if total else 0.0,
        "avg_duration": round(float(avg or 0), 1),
        "cost_usd": round(float(usage["cost"] or 0), 4),
        "tokens": int(usage["tokens"] or 0),
        "source": "conduit.db",
    }


def snapshot(days: int = 30) -> Dict[str, Any]:
    return {"summary": summary(days), "agents": agent_stats(days)}
