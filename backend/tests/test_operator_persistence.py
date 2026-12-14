"""88-A6: operator holati bazada saqlanadi — restartda soxta "running" qolmaydi."""

from __future__ import annotations

import database
import main as backend_main
from conftest import TEST_API_TOKEN


def _client():
    from fastapi.testclient import TestClient

    return TestClient(backend_main.app)


def test_save_and_update_operator_run():
    database.save_operator_run("sess-a6-a", "maqsad", "running", steps_file="steps.jsonl")
    row = database.get_operator_run("sess-a6-a")
    assert row is not None
    assert row["status"] == "running"
    assert row["goal"] == "maqsad"

    database.save_operator_run("sess-a6-a", "maqsad", "done", steps=3)
    updated = database.get_operator_run("sess-a6-a")
    assert updated is not None
    assert updated["status"] == "done"
    assert updated["steps"] == 3


def test_mark_stale_flips_only_running():
    database.save_operator_run("sess-a6-run", "a", "running")
    database.save_operator_run("sess-a6-done", "b", "done", steps=2)

    changed = database.mark_stale_operator_runs()
    assert changed >= 1
    stale = database.get_operator_run("sess-a6-run")
    finished = database.get_operator_run("sess-a6-done")
    assert stale is not None and stale["status"] == "interrupted"
    assert finished is not None and finished["status"] == "done"


def test_list_operator_runs_newest_first() -> None:
    """Ro'yxat haqiqatan `updated_at DESC` bo'yicha tartiblanadi (oldingi assert `any` edi)."""
    database.save_operator_run("sess-order-old", "eski", "done")
    database.save_operator_run("sess-order-new", "yangi", "done")

    ids = [row["session"] for row in database.list_operator_runs(limit=50)]
    assert ids.index("sess-order-new") < ids.index("sess-order-old")


def test_lifespan_marks_stale_runs(monkeypatch) -> None:
    """Startup wiring: `main.lifespan` "running" yozuvni "interrupted" ga o'giradi.

    Test startup'ning boshqa og'ir qadamlarini neytrallashtiradi, lekin tekshirilayotgan
    `database.mark_stale_operator_runs()` chaqiruvi real qoladi — shuning uchun wiring
    o'chirilsa yoki nomi o'zgarsa, test qizil bo'ladi.
    """
    import asyncio

    database.save_operator_run("sess-a6-wire", "wiring", "running")
    monkeypatch.setattr(backend_main.database, "purge_test_tasks", lambda: 0)
    monkeypatch.setattr(backend_main.database, "repair_invalid_resource_limits", lambda: False)
    monkeypatch.setattr(backend_main.database, "reconcile_orphaned_tasks", lambda: 0)
    monkeypatch.setattr(backend_main.project_runner, "recover_interrupted", lambda: 0)

    async def _startup() -> None:
        async with backend_main.lifespan(backend_main.app):
            pass

    asyncio.run(_startup())

    row = database.get_operator_run("sess-a6-wire")
    assert row is not None and row["status"] == "interrupted"


def test_status_endpoint_reads_database_after_restart():
    """Xotira bo'sh (restart) — status bazadan qaytadi, `interrupted` bilan."""
    backend_main.OPERATOR_RUNS.clear()
    database.save_operator_run("sess-a6-restart", "eski maqsad", "interrupted", steps=2)

    response = _client().get(
        "/api/operator/status",
        params={"session": "sess-a6-restart"},
        headers={"x-conduit-token": TEST_API_TOKEN},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["running"] is False
    assert payload["interrupted"] is True
    assert payload["goal"] == "eski maqsad"
