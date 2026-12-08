"""Katta loyihalar uchun ko'p bosqichli loyiha quvuri.

Nima uchun kerak: bitta vazifa (task) — bitta agent, bitta mahsulot. Katta
ishlar esa bosqichma-bosqich boradi: tadqiqot -> dizayn -> qurish -> tekshiruv,
har bosqich natijasi keyingisiga kontekst bo'ladi va butun jarayon server
qayta ishga tushganda ham davom eta olishi kerak.

Shu modul:
- `projects` / `project_phases` jadvallarini yaratadi (DB, restartga chidamli);
- bosqichlarni ketma-ket ishga tushiradi (mavjud `execute_task_lifecycle`);
- har bosqich xulosasini `memory` jadvaliga yozadi va keyingi bosqich promptiga
  qo'shadi (loyiha xotirasi);
- resurs limiti tugasa yoki bosqich FAIL bo'lsa to'xtaydi va `blocked` holatida
  qoladi — `resume` bilan davom etadi (bajarilgan bosqichlar qayta ishlamaydi).
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import sqlite3
import uuid
from datetime import datetime
from typing import Any, Awaitable, Callable, Dict, List, Optional

import database

LOGGER = logging.getLogger("conduit.projects")

Lifecycle = Callable[[str, str, str], Awaitable[Any]]

# Standart bosqichlar: katta loyihaning minimal ishlaydigan zanjiri.
DEFAULT_PHASES: List[Dict[str, str]] = [
    {
        "agent": "scout",
        "title": "Tadqiqot",
        "extra": "Maqsadni o'rgan: mavjud resurslar, raqobat, xatarlar. Dalil bilan qisqa report ber.",
    },
    {
        "agent": "designer",
        "title": "Dizayn",
        "extra": "Yechimning birinchi ekranini loyihala: layout, ranglar, asosiy oqim. Preview qoldir.",
    },
    {
        "agent": "sentinel",
        "title": "Xavfsizlik",
        "extra": "Reja va artefaktlarni xavfsizlik nuqtai nazaridan tekshir: traversal, shell, sirlar.",
    },
    {
        "agent": "inspector",
        "title": "Yakuniy tekshiruv",
        "extra": "Barcha oldingi bosqich dalillarini tekshir va VERDICT bilan yakunla.",
    },
]

TERMINAL = {"PASS", "FAIL", "BLOCKED", "NEEDS_INSPECTION", "INTERRUPTED"}
SEMAPHORE = asyncio.Semaphore(2)


def _now() -> str:
    return datetime.now().isoformat()


def _conn():
    conn = database.get_connection()
    _ensure_tables(conn)
    return conn


def _ensure_tables(conn) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS projects (
            project_id TEXT PRIMARY KEY,
            name TEXT,
            goal TEXT,
            status TEXT,
            current_phase INTEGER DEFAULT 0,
            budget_tokens INTEGER DEFAULT 0,
            tokens_used INTEGER DEFAULT 0,
            created_at TEXT,
            updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS project_phases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id TEXT NOT NULL,
            idx INTEGER NOT NULL,
            agent TEXT NOT NULL,
            title TEXT NOT NULL,
            extra TEXT,
            status TEXT DEFAULT 'pending',
            task_id TEXT,
            output TEXT,
            updated_at TEXT,
            UNIQUE(project_id, idx)
        );
        """
    )


def create_project(
    goal: str,
    name: Optional[str] = None,
    phases: Optional[List[Dict[str, Any]]] = None,
    budget_tokens: int = 0,
) -> Dict[str, Any]:
    goal = (goal or "").strip()
    if not goal:
        raise ValueError("Maqsad bo'sh bo'lishi mumkin emas")
    plan = phases or DEFAULT_PHASES
    if not plan:
        raise ValueError("Kamida bitta bosqich kerak")
    project_id = f"prj_{uuid.uuid4().hex[:8]}"
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO projects (project_id, name, goal, status, current_phase, budget_tokens, tokens_used, created_at, updated_at)"
            " VALUES (?, ?, ?, 'created', 0, ?, 0, ?, ?)",
            (project_id, (name or goal[:60]).strip(), goal, int(budget_tokens), _now(), _now()),
        )
        for idx, phase in enumerate(plan):
            agent = str(phase.get("agent") or "").strip().lower()
            title = str(phase.get("title") or f"Bosqich {idx + 1}").strip()
            if not agent:
                raise ValueError(f"{idx + 1}-bosqichda agent ko'rsatilmagan")
            cur.execute(
                "INSERT INTO project_phases (project_id, idx, agent, title, extra, status, updated_at)"
                " VALUES (?, ?, ?, ?, ?, 'pending', ?)",
                (project_id, idx, agent, title, str(phase.get("extra") or ""), _now()),
            )
        conn.commit()
    finally:
        conn.close()
    return get_project(project_id)


def get_project(project_id: str) -> Optional[Dict[str, Any]]:
    conn = _conn()
    try:
        conn.row_factory = sqlite3.Row
        project = conn.execute(
            "SELECT * FROM projects WHERE project_id = ?", (project_id,)
        ).fetchone()
        if not project:
            return None
        phases = conn.execute(
            "SELECT * FROM project_phases WHERE project_id = ? ORDER BY idx", (project_id,)
        ).fetchall()
        data = dict(project)
        data["phases"] = [dict(p) for p in phases]
        return data
    finally:
        conn.close()


def list_projects(limit: int = 20) -> List[Dict[str, Any]]:
    conn = _conn()
    try:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM projects ORDER BY created_at DESC LIMIT ?", (int(limit),)
        ).fetchall()
        result = []
        for row in rows:
            data = dict(row)
            phases = conn.execute(
                "SELECT idx, agent, title, status, updated_at FROM project_phases WHERE project_id = ? ORDER BY idx",
                (row["project_id"],),
            ).fetchall()
            data["phases"] = [dict(p) for p in phases]
            result.append(data)
        return result
    finally:
        conn.close()


def _update_project(project_id: str, **fields: Any) -> None:
    allowed = {"status", "current_phase", "tokens_used", "name"}
    unknown = set(fields) - allowed
    if unknown:
        raise ValueError(f"Ruxsat etilmagan maydon: {sorted(unknown)}")
    fields["updated_at"] = _now()
    sets = ", ".join(f"{k} = ?" for k in fields)
    conn = _conn()
    try:
        conn.execute(f"UPDATE projects SET {sets} WHERE project_id = ?", (*fields.values(), project_id))
        conn.commit()
    finally:
        conn.close()


def _update_phase(project_id: str, idx: int, **fields: Any) -> None:
    allowed = {"status", "task_id", "output"}
    unknown = set(fields) - allowed
    if unknown:
        raise ValueError(f"Ruxsat etilmagan maydon: {sorted(unknown)}")
    fields["updated_at"] = _now()
    sets = ", ".join(f"{k} = ?" for k in fields)
    conn = _conn()
    try:
        conn.execute(
            f"UPDATE project_phases SET {sets} WHERE project_id = ? AND idx = ?",
            (*fields.values(), project_id, idx),
        )
        conn.commit()
    finally:
        conn.close()


def _memory_digest(project_id: str, limit: int = 5) -> str:
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT value FROM memory WHERE key = ? ORDER BY id DESC LIMIT ?",
            (f"loyiha:{project_id}", int(limit)),
        ).fetchall()
        return "\n".join(f"- {r[0]}" for r in rows) if rows else ""
    finally:
        conn.close()


def _record_lesson(project_id: str, title: str, status: str, text: str) -> None:
    value = f"{title}: {status} — {(text or '').strip()[:400]}"
    conn = _conn()
    try:
        now = _now()
        conn.execute(
            "INSERT INTO memory (key, value, source_task, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (f"loyiha:{project_id}", value, f"loyiha:{project_id}", now, now),
        )
        conn.commit()
    finally:
        conn.close()


def _tokens_used(project_id: str) -> int:
    """Loyiha vazifalari bo'yicha ledger yig'indisi."""
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT task_id FROM project_phases WHERE project_id = ? AND task_id IS NOT NULL",
            (project_id,),
        ).fetchall()
        ids = [r[0] for r in rows]
        if not ids:
            return 0
        marks = ",".join("?" for _ in ids)
        total = conn.execute(
            f"SELECT COALESCE(SUM(total_tokens), 0) FROM resource_ledger WHERE task_id IN ({marks})",
            ids,
        ).fetchone()[0]
        return int(total or 0)
    finally:
        conn.close()


async def _wait_task(task_id: str, timeout: float = 1800.0, interval: float = 2.0) -> Dict[str, Any]:
    loop = asyncio.get_event_loop()
    deadline = loop.time() + timeout
    while loop.time() < deadline:
        task = database.get_task(task_id) or {}
        if (task.get("status") or "").upper() in TERMINAL:
            return task
        await asyncio.sleep(interval)
    return {"task_id": task_id, "status": "TIMEOUT", "evidence": "loyiha bosqichi vaqti tugadi"}


async def run_project(project_id: str, execute_lifecycle: Lifecycle) -> Dict[str, Any]:
    project = get_project(project_id)
    if not project:
        return {"error": "loyiha topilmadi", "project_id": project_id}
    async with SEMAPHORE:
        _update_project(project_id, status="running")
        budget = int(project.get("budget_tokens") or 0)
        try:
            for phase in project["phases"]:
                if phase["status"] == "done":
                    continue
                blocked, reason = database.check_resource_limit()
                if blocked:
                    _update_phase(project_id, phase["idx"], status="blocked", output=str(reason))
                    _update_project(project_id, status="blocked", current_phase=phase["idx"], tokens_used=_tokens_used(project_id))
                    return get_project(project_id) or {}
                used = _tokens_used(project_id)
                if budget and used >= budget:
                    reason = f"Loyiha token byudjeti tugadi: {used:,} / {budget:,}"
                    _update_phase(project_id, phase["idx"], status="blocked", output=reason)
                    _update_project(project_id, status="blocked", current_phase=phase["idx"], tokens_used=used)
                    return get_project(project_id) or {}

                digest = _memory_digest(project_id)
                prompt = (
                    f"LOYIHA MAQSADI: {project['goal']}\n\n"
                    f"BOSQICH {phase['idx'] + 1}: {phase['title']} ({phase['agent']})\n"
                    f"{phase.get('extra') or ''}\n"
                )
                if digest:
                    prompt += f"\nOldingi bosqichlar xulosasi:\n{digest}\n"
                prompt += (
                    "\nFaqat shu bosqich ishini bajar. Natijani dalil bilan yakunla; "
                    "agar bajarib bo'lmasa, halol FAIL va sabab yoz."
                )

                task_id = f"prj_{project_id.split('_')[-1]}_{phase['idx']}_{uuid.uuid4().hex[:4]}"
                database.create_task(
                    task_id,
                    f"{project['name']} — {phase['title']}",
                    prompt,
                    phase["agent"],
                    execution_mode="standard",
                )
                _update_phase(project_id, phase["idx"], status="running", task_id=task_id)
                _update_project(project_id, current_phase=phase["idx"])
                LOGGER.info("loyiha %s: bosqich %s (%s) boshlandi", project_id, phase["idx"] + 1, phase["agent"])

                await execute_lifecycle(task_id, phase["agent"], prompt)
                task = await _wait_task(task_id)
                status = (task.get("status") or "FAIL").upper()
                evidence = task.get("evidence") or task.get("doer_output") or ""
                if status == "PASS":
                    _update_phase(project_id, phase["idx"], status="done", output=str(evidence)[-1200:])
                    _record_lesson(project_id, phase["title"], "PASS", str(evidence))
                else:
                    _update_phase(project_id, phase["idx"], status="failed", output=f"{status}: {str(evidence)[-800:]}")
                    _record_lesson(project_id, phase["title"], status, str(evidence))
                    _update_project(
                        project_id, status="blocked", current_phase=phase["idx"], tokens_used=_tokens_used(project_id)
                    )
                    return get_project(project_id) or {}
                _update_project(project_id, tokens_used=_tokens_used(project_id))

            _update_project(project_id, status="done", current_phase=len(project["phases"]), tokens_used=_tokens_used(project_id))
            return get_project(project_id) or {}
        except Exception as exc:  # noqa: BLE001 - loyiha to'xtasa holat saqlanishi shart
            LOGGER.exception("loyiha %s yiqildi", project_id)
            _update_project(project_id, status="blocked", tokens_used=_tokens_used(project_id))
            return {"project_id": project_id, "status": "blocked", "error": f"{type(exc).__name__}: {exc}"}


def recover_interrupted() -> int:
    """Server qayta ko'tsa: tugallanmagan bosqichlar `interrupted` bo'ladi."""
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE project_phases SET status = 'interrupted', updated_at = ? WHERE status = 'running'", (_now(),))
        changed = cur.rowcount
        cur.execute("UPDATE projects SET status = 'paused', updated_at = ? WHERE status = 'running'", (_now(),))
        conn.commit()
        return changed
    finally:
        conn.close()
