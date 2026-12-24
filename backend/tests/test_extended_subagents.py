"""97: kengaytirilgan subagentlar — 5 yangi rol-agent regressiya testlari.

Har bir yangi agent (code_reviewer, web_researcher, data_analyst,
devops_engineer, qa_engineer) mavjud mexanizm bilan ishlaydi:
`app.json` + `role.md` + `inner.md` + `rubric.json` -> `agent_rubric.DEFAULT_KINDS`
-> `cli_runner.DELIVERABLE_CONTRACT` -> `evidence_gate` -> `manager_router`
-> `native_subagents.sync_native_subagents` -> `subagent_scanner`.
"""

from __future__ import annotations

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import agent_rubric  # noqa: E402
import evidence_gate  # noqa: E402
import manager_router  # noqa: E402
import native_subagents  # noqa: E402
import security_guard  # noqa: E402
import subagent_scanner  # noqa: E402
import tools  # noqa: E402
from engine import cli_runner  # noqa: E402

EXTENDED = {
    "code_reviewer": "review.md",
    "web_researcher": "research.md",
    "data_analyst": "analysis.md",
    "devops_engineer": "devops_report.md",
    "qa_engineer": "qa_report.md",
}

SUBAGENT_DIR = security_guard.SUBAGENTS_DIR
IMPLEMENTED_TOOLS = {spec[0] for spec in tools.TOOL_SPECS} | {
    alias for spec in tools.TOOL_SPECS for alias in spec[1]
}

ROUTE_CASES = [
    ("pytest uchun test yoz: login sahifasi", "qa_engineer"),
    ("Playwright bilan avtotest qo'sh", "qa_engineer"),
    ("backend/agent_rubric.py ga code review qil", "code_reviewer"),
    ("shu faylni kod auditi qilib chiq", "code_reviewer"),
    ("sotuv csv faylini ma'lumot tahlili qil", "data_analyst"),
    ("statistika va diagramma tayyorla", "data_analyst"),
    ("Docker va CI/CD workflow yoz", "devops_engineer"),
    ("kubernetes deploy rejasini tuz", "devops_engineer"),
    ("FastAPI haqida manbalar bilan tadqiqot qil", "web_researcher"),
    ("arxiv maqolasini research qilib chiq", "web_researcher"),
]


def _report_text(agent: str, fname: str) -> str:
    return (
        f"# {agent} hisoboti\n\n"
        f"Tekshirilgan fayllar: backend/agent_rubric.py, backend/manager_router.py.\n"
        f"Topilmalar: 2 ta o'rtacha darajadagi uslub izohi (fayl:qator bilan).\n"
        f"Xulosa: kritik yoki yuqori darajadagi xato topilmadi; tavsiyalar {fname} da.\n"
        f"Manifest: {{\"status\": \"PASS\", \"deliverables\": [{{\"path\": \"{fname}\", "
        f"\"kind\": \"report\"}}]}}\n"
    )


@pytest.mark.parametrize("agent", sorted(EXTENDED))
def test_extended_folder_has_four_files(agent):
    folder = os.path.join(SUBAGENT_DIR, agent)
    assert os.path.isdir(folder), f"{agent}: papka yo'q"
    for fname in ("app.json", "role.md", "inner.md", "rubric.json"):
        assert os.path.isfile(os.path.join(folder, fname)), f"{agent}: {fname} yo'q"


@pytest.mark.parametrize("agent", sorted(EXTENDED))
def test_extended_app_json_fields(agent):
    with open(os.path.join(SUBAGENT_DIR, agent, "app.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    assert meta.get("id") == agent, meta
    assert meta.get("status") == "active", meta
    assert int(meta.get("timeout_seconds", 0)) > 0, meta
    for key in ("name", "display_name_uz", "display_name_en", "role_desc_uz",
                "role_desc_en", "target_app", "icon"):
        assert str(meta.get(key) or "").strip(), f"{agent}: app.json '{key}' bo'sh"


@pytest.mark.parametrize("agent", sorted(EXTENDED))
def test_extended_role_declares_only_implemented_tools(agent):
    allowed = security_guard.get_allowed_tools(agent)
    assert allowed, f"{agent}: ruxsat etilgan toollar bo'sh"
    missing = sorted(allowed - IMPLEMENTED_TOOLS)
    assert not missing, f"{agent}: amalga oshirilmagan toollar {missing}"


@pytest.mark.parametrize("agent", sorted(EXTENDED))
def test_extended_inner_has_three_sections(agent):
    with open(os.path.join(SUBAGENT_DIR, agent, "inner.md"), encoding="utf-8") as fh:
        text = fh.read()
    for title in ("REJA (planner)", "BAJARISH (doer)", "TEKSHIRISH (checker)"):
        assert f"### {title}" in text, f"{agent}: inner.md da '{title}' yo'q"
    assert len(text.strip()) > 120, f"{agent}: inner.md juda qisqa"


@pytest.mark.parametrize("agent", sorted(EXTENDED))
def test_extended_rubric_requires_report(agent):
    rubric = agent_rubric.load(agent)
    assert rubric["kinds"] == ("report",), rubric
    assert rubric["limits"].get("report", {}).get("min_chars") == 200, rubric


@pytest.mark.parametrize("agent", sorted(EXTENDED))
def test_extended_deliverable_contract_matches_report_file(agent):
    contract = cli_runner.DELIVERABLE_CONTRACT[agent]
    assert contract["kind"] == "report", contract
    assert contract["file"] == EXTENDED[agent], contract
    assert agent in cli_runner.REPORT_EVIDENCE_AGENTS


@pytest.mark.parametrize("prompt,expected", ROUTE_CASES)
def test_extended_route_task(prompt, expected):
    agent, reason = manager_router.route_task(prompt)
    assert agent == expected, f"{prompt!r} -> {agent} ({reason})"
    assert reason


@pytest.mark.parametrize("agent", sorted(EXTENDED))
def test_extended_finalize_task_accepts_real_report(tmp_path, agent):
    ws = tmp_path / agent
    ws.mkdir()
    task_id = f"task_{agent}_01"
    report = ws / EXTENDED[agent]
    report.write_text(_report_text(agent, EXTENDED[agent]), encoding="utf-8")
    evidence_gate.mark_task_start(task_id, str(ws))

    result = evidence_gate.finalize_task(
        task_id, "PASS",
        {"report": str(report), "evidence": f"hisobot yozildi: {report.name}"},
        f"{agent} vazifasi: hisobot tayyorla", str(ws),
    )

    assert result["status"] == "PASS", result
    assert (ws / "evidence" / task_id).is_dir()


@pytest.mark.parametrize("agent", sorted(EXTENDED))
def test_extended_finalize_task_rejects_missing_report(tmp_path, agent):
    ws = tmp_path / agent
    ws.mkdir()
    task_id = f"task_{agent}_02"
    evidence_gate.mark_task_start(task_id, str(ws))

    result = evidence_gate.finalize_task(
        task_id, "PASS", {"evidence": "hisobot tayyor"},
        f"{agent} vazifasi: hisobot tayyorla", str(ws),
    )

    assert result["status"] == "NEEDS_INSPECTION", result
    assert "hisobot" in result["evidence"].lower(), result


def test_extended_sync_native_subagents_creates_five_files(tmp_path):
    result = native_subagents.sync_native_subagents(str(tmp_path))
    assert result["count"] >= 22, result
    for agent in EXTENDED:
        path = os.path.join(result["directory"], f"conduit_{agent}.md")
        assert os.path.isfile(path), f"{path} yaratilmadi"
        with open(path, encoding="utf-8") as fh:
            content = fh.read()
        assert f"name: conduit_{agent}" in content, content[:200]
        assert "subagent: true" in content


def test_extended_scan_subagents_returns_22_with_five_new():
    subs = subagent_scanner.scan_subagents()
    by_id = {s["id"]: s for s in subs}
    assert len(subs) == 22, f"kutilgan 22, olindi {len(subs)}"
    for agent in EXTENDED:
        assert agent in by_id, f"{agent}: scan_subagents ro'yxatida yo'q"
        meta = by_id[agent]
        assert meta["status"] == "active", meta
        assert meta["has_planner"] and meta["has_doer"] and meta["has_checker"], meta
