"""22 ta rol-agent barcha uchun ijobiy invariantlar (vizual effektlar + subagent nazorat).

97-sikl faqat 5 yangi agentni tekshiradi. Ushbu test hamma 22 agentda quyidagi
mezonlarni tekshiradi:
  * app.json + role.md + inner.md + rubric.json fayllari to'plami;
  * app.json id papka ismi bilan mos, status active, maydonlar to'ldirilgan;
  * role.md dagi ruxsat etilgan toollar hammasi tools.TOOL_SPECS (kanonik yoki alias) da mavjud;
  * inner.md da 3 bo'lim (REJA/BAJARISH/TEKSHIRISH) va kamida 120 belgi;
  * agent_rubric.load xato bermaydi (fail-closed);
  * role.md da "## Sifat talablari" bo'limi mavjud (mening vizual/subagent nazorat qo'shimchasi).
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import agent_rubric
import security_guard
import subagent_scanner
import tools

SUBAGENT_DIR = security_guard.SUBAGENTS_DIR
AGENTS = sorted(
    name for name in os.listdir(SUBAGENT_DIR)
    if os.path.isdir(os.path.join(SUBAGENT_DIR, name))
)
IMPLEMENTED_TOOLS = {
    spec[0] for spec in tools.TOOL_SPECS
} | {alias for spec in tools.TOOL_SPECS for alias in spec[1]}

REQUIRED_FILES = ("app.json", "role.md", "inner.md", "rubric.json")
REQUIRED_ROLE_SECTIONS = (
    "## Holat",
    "## Vazifasi",
    "## Ruxsat etilgan toollar",
    "## Sifat talablari",
)
REQUIRED_INNER_SECTIONS = (
    "### REJA (planner)",
    "### BAJARISH (doer)",
    "### TEKSHIRISH (checker)",
)
APP_FIELDS = (
    "name", "display_name_uz", "display_name_en",
    "role_desc_uz", "role_desc_en", "target_app", "icon",
)


def _read(role_dir: str, fname: str) -> str:
    with open(os.path.join(role_dir, fname), encoding="utf-8") as fh:
        return fh.read()


def test_all_agents_have_required_files():
    assert len(AGENTS) == 22, f"kutilgan 22 agent, olindi {len(AGENTS)}"
    for agent in AGENTS:
        directory = os.path.join(SUBAGENT_DIR, agent)
        for fname in REQUIRED_FILES:
            assert os.path.isfile(os.path.join(directory, fname)), f"{agent}: {fname} yo'q"


def test_all_app_json_valid():
    for agent in AGENTS:
        directory = os.path.join(SUBAGENT_DIR, agent)
        meta = json.loads(_read(directory, "app.json"))
        assert meta.get("id") == agent, f"{agent}: id={meta.get('id')!r}"
        assert meta.get("status") == "active", f"{agent}: status={meta.get('status')!r}"
        # timeout_seconds ixtiyoriy: yo'q bo'lsa global engine byudjeti amal qiladi
        # (cli_runner.agent_timeout_override -> 0). Bor bo'lsa musbat bo'lsin.
        if "timeout_seconds" in meta:
            assert int(meta["timeout_seconds"]) > 0, f"{agent}: timeout_seconds"
        for key in APP_FIELDS:
            assert str(meta.get(key) or "").strip(), f"{agent}: app.json '{key}' bo'sh"


def test_all_role_declares_only_implemented_tools():
    for agent in AGENTS:
        allowed = security_guard.get_allowed_tools(agent)
        assert allowed, f"{agent}: ruxsat etilgan toollar bo'sh"
        missing = sorted(allowed - IMPLEMENTED_TOOLS)
        assert not missing, f"{agent}: amalga oshirilmagan toollar {missing}"


def test_all_role_has_required_sections():
    for agent in AGENTS:
        text = _read(os.path.join(SUBAGENT_DIR, agent), "role.md")
        for section in REQUIRED_ROLE_SECTIONS:
            assert section in text, f"{agent}: '{section}' bo'limi yo'q"


def test_all_inner_has_three_sections():
    for agent in AGENTS:
        directory = os.path.join(SUBAGENT_DIR, agent)
        text = _read(directory, "inner.md")
        assert len(text.strip()) > 120, f"{agent}: inner.md juda qisqa"
        for section in REQUIRED_INNER_SECTIONS:
            assert section in text, f"{agent}: inner.md da '{section}' yo'q"


def test_all_rubric_loads():
    for agent in AGENTS:
        rubric = agent_rubric.load(agent)
        assert isinstance(rubric["kinds"], (list, tuple)), f"{agent}: kinds noto'g'ri"
        for kind in rubric["kinds"]:
            assert kind in agent_rubric.KNOWN_KINDS, f"{agent}: noma'lum kind {kind}"


def test_scanner_returns_all_active():
    subs = subagent_scanner.scan_subagents()
    by_id = {s["id"]: s for s in subs}
    assert len(subs) == 22, f"kutilgan 22, olindi {len(subs)}"
    for agent in AGENTS:
        assert agent in by_id, f"{agent}: scan_subagents ro'yxatida yo'q"
        assert by_id[agent]["status"] == "active", agent
