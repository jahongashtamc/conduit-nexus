"""Vazifa hayot sikli: restart, vaqt limiti va CAPTCHA degradatsiyasi testlari.

Nima uchun: 531 BLOCKED vazifaning ko'pchiligi backend qayta ishga tushganda
"working" qatorlarni BLOCKED qilib belgilashdan tug'ilgan edi. Ular aslida
baholanmagan — INTERRUPTED bo'lishi va qayta yuborilishi kerak.
"""
import os

import database
import evidence_gate
import scout_executor
import workspace_manager


def test_orphaned_working_task_becomes_interrupted(isolated_runtime):
    database.init_db()
    task_id = "task_orphan_01"
    database.create_task(task_id, "Orphan test", "prompt", "scout")
    database.update_task_step(task_id, "doer", "working")

    count = database.reconcile_orphaned_tasks()

    assert count >= 1
    task = database.get_task(task_id)
    assert task["status"] == "INTERRUPTED", task
    assert task["current_step"] == "interrupted"
    assert "qayta ishga tushdi" in (task["evidence"] or "").lower()


def test_interrupted_task_can_be_retried(isolated_runtime):
    database.init_db()
    task_id = "task_orphan_02"
    database.create_task(task_id, "Retry test", "prompt", "painter")
    database.update_task_step(task_id, "doer", "working")
    database.reconcile_orphaned_tasks()

    task = database.get_task(task_id)
    assert task["status"] == "INTERRUPTED"
    # Retry mantiqi har qanday "working" bo'lmagan holatni qabul qiladi.
    database.update_task_status(task_id, "working")
    assert database.get_task(task_id)["status"] == "working"


def test_total_timeout_reads_engine_config():
    from engine import cli_runner

    assert cli_runner.total_timeout_seconds({"timeout_seconds": 900}, {}) == 900
    assert cli_runner.total_timeout_seconds({}, {"timeout_seconds": 600}) == 600
    assert cli_runner.total_timeout_seconds({"timeout_seconds": "bad"}, {}) == 0
    assert cli_runner.total_timeout_seconds({}, {}) == 0


class _FakeBrowser:
    """Playwright o'rniga haqiqiy PNG yozadigan soxta brauzer."""

    def __init__(self, path, fail=False):
        self.path = path
        self.fail = fail

    async def take_screenshot_if_needed(self, output_path):
        if self.fail:
            raise OSError("brauzer yopilgan")
        from PIL import Image

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        Image.new("RGB", (1280, 720), (30, 40, 90)).save(self.path, "PNG")


def test_access_wall_degrades_to_needs_inspection(isolated_runtime):
    database.init_db()
    task_id = "task_wall_01"
    database.create_task(task_id, "CAPTCHA test", "saytni och", "scout")
    browser = _FakeBrowser("ignored.png")
    ws = workspace_manager.get_agent_workspace("scout")
    shot = os.path.join(ws, "screenshots", f"{task_id}_blocked.png")

    # Soxta brauzer aynan shu faylga yozsin.
    browser.path = shot

    evidence = __import__("asyncio").run(
        scout_executor.degrade_on_access_wall(
            task_id,
            "CAPTCHA yoki Login aniqlandi.",
            {"title": "Just a moment...", "text": "Verify you are human"},
            browser,
        )
    )

    task = database.get_task(task_id)
    assert task["status"] == "NEEDS_INSPECTION", task
    assert "NEEDS_INSPECTION" in evidence
    assert "Just a moment" in evidence
    assert os.path.isfile(shot)


def test_access_wall_survives_screenshot_failure(isolated_runtime):
    database.init_db()
    task_id = "task_wall_02"
    database.create_task(task_id, "CAPTCHA fail", "saytni och", "scout")
    browser = _FakeBrowser("unused.png", fail=True)

    evidence = __import__("asyncio").run(
        scout_executor.degrade_on_access_wall(
            task_id, "Login talab qilinadi.", {}, browser,
        )
    )

    task = database.get_task(task_id)
    assert task["status"] == "NEEDS_INSPECTION", task
    assert "Skrinshot olinmadi" in evidence
    assert "Login talab qilinadi" in evidence


def test_report_card_is_not_labelled_pass(tmp_path):
    """Sintetik hisobot kartasi o'zini brauzer skrinshoti deb ko'rsatmasin."""
    source = open(
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "scout_executor.py"),
        encoding="utf-8",
    ).read()

    assert "Status: PASS | Verified at" not in source
    assert "Hisobot kartasi (brauzer skrinshoti emas)" in source
