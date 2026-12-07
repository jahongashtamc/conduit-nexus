"""Evolyutsiya halqasi: saboq -> skill -> prompt in'ektsiyasi."""
from __future__ import annotations

import uuid

import database
import main
from engine import cli_runner


def _unique(prefix: str) -> str:
    return f"{prefix} {uuid.uuid4().hex[:8]}"


def test_enabled_skill_reaches_prompt_block():
    name = _unique("Skill prompt")
    skill = database.create_skill(
        name=name,
        description="Promptga tushishi shart",
        prompt_template="python tools.py check_goal \"x\" \"{}\"",
        target_subagents=["scout"],
        trigger_keywords=["fakt"],
    )
    try:
        block = cli_runner.build_skills_block("scout", "fakt tekshir")
        assert name in block
        assert "python tools.py check_goal" in block
    finally:
        database.delete_skill(skill["id"])


def test_disabled_skill_is_not_injected():
    name = _unique("Disabled skill")
    skill = database.create_skill(
        name=name,
        description="o'chirilgan",
        prompt_template="ko'rinmasligi kerak",
        target_subagents=["scout"],
        trigger_keywords=[],
    )
    try:
        database.toggle_skill(skill["id"], False)
        block = cli_runner.build_skills_block("scout", "istalgan vazifa")
        assert name not in block
    finally:
        database.delete_skill(skill["id"])


def test_skill_targeting_other_agent_is_not_injected():
    name = _unique("Painter skill")
    skill = database.create_skill(
        name=name,
        description="faqat painter uchun",
        prompt_template="rasm chiz",
        target_subagents=["painter"],
        trigger_keywords=[],
    )
    try:
        block = cli_runner.build_skills_block("scout", "rasm haqida")
        assert name not in block
    finally:
        database.delete_skill(skill["id"])


def test_keyword_mismatch_skips_skill():
    name = _unique("Keyword skill")
    skill = database.create_skill(
        name=name,
        description="kalit so'z kerak",
        prompt_template="faqat kalit so'z bilan",
        target_subagents=["scout"],
        trigger_keywords=["kosmik"],
    )
    try:
        assert name not in cli_runner.build_skills_block("scout", "oshxona menyusi")
        assert name in cli_runner.build_skills_block("scout", "kosmik kema")
    finally:
        database.delete_skill(skill["id"])


def test_lesson_approval_creates_skill_and_returns_it():
    skill_name = _unique("Approved skill")
    lesson = database.create_lesson(
        task_id=f"task_{uuid.uuid4().hex[:8]}",
        title="Tasdiq saboqi",
        summary="Dalil bilan",
        proposed_skill={
            "name": skill_name,
            "description": "tasdiqdan keyin faol",
            "prompt_template": "python tools.py check_goal \"x\" \"{}\"",
            "target_subagents": ["scout"],
            "trigger_keywords": ["tasdiq"],
        },
    )
    result = database.approve_lesson(lesson["id"])
    assert result is not None
    assert result["lesson"]["status"] == "approved"
    assert result["skill"] is not None
    assert result["skill"]["name"] == skill_name
    assert skill_name in cli_runner.build_skills_block("scout", "tasdiq vazifasi")
    database.delete_skill(result["skill"]["id"])


def test_duplicate_skill_name_does_not_break_approval():
    skill_name = _unique("Dupe skill")
    existing = database.create_skill(
        name=skill_name,
        description="birinchi",
        prompt_template="birinchi",
        target_subagents=["scout"],
        trigger_keywords=[],
    )
    lesson = database.create_lesson(
        task_id=f"task_{uuid.uuid4().hex[:8]}",
        title="Takror saboq",
        summary="bir xil nom",
        proposed_skill={"name": skill_name, "description": "ikkinchi"},
    )
    try:
        result = database.approve_lesson(lesson["id"])
        assert result is not None
        assert result.get("error") is None
        assert result["skill"]["id"] == existing["id"]
        assert result["lesson"]["status"] == "approved"
    finally:
        database.delete_skill(existing["id"])


def test_fail_task_creates_diagnostic_lesson_without_skill():
    task_id = f"task_{uuid.uuid4().hex[:8]}"
    lesson = main._record_task_lesson(
        task_id,
        "scout",
        "buzilgan vazifa",
        1.5,
        {"status": "FAIL", "evidence": ""},
    )
    assert lesson is not None
    assert lesson["proposed_skill"] == {}
    assert lesson["title"].startswith("Xato saboqi")


def test_pass_task_with_commands_proposes_skill_from_evidence():
    task_id = f"task_{uuid.uuid4().hex[:8]}"
    evidence = (
        "Qadamlar:\n"
        "python tools.py check_goal \"fakt\" \"{}\"\n"
        "python tools.py web_search \"mavzu\"\n"
    )
    lesson = main._record_task_lesson(
        task_id,
        "scout",
        "fakt tekshirish",
        2.0,
        {"status": "PASS", "evidence": evidence},
    )
    assert lesson is not None
    proposed = lesson["proposed_skill"]
    assert proposed.get("name")
    assert "python tools.py web_search" in proposed["prompt_template"]
    assert "fakt tekshirish" not in proposed["prompt_template"]


def test_lesson_recording_is_idempotent():
    task_id = f"task_{uuid.uuid4().hex[:8]}"
    row = {"status": "PASS", "evidence": "python tools.py check_goal \"x\" \"{}\""}
    first = main._record_task_lesson(task_id, "scout", "idempotent", 1.0, row)
    second = main._record_task_lesson(task_id, "scout", "idempotent", 1.0, row)
    assert first is not None
    assert second is None
