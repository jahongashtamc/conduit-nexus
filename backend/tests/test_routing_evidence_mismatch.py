"""12-bo'lim: dalil mosligi, routing va deliverable kontrakt testlari."""
from __future__ import annotations

import os
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import agent_contract  # noqa: E402
import manager_router  # noqa: E402
from engine import cli_runner  # noqa: E402
from engine.kernel import ConduitKernel  # noqa: E402


@pytest.mark.parametrize("subagent", ["designer", "scout", "inspector", "inst_web", "inst_figma"])
def test_visual_agent_without_visual_goal_is_mismatch(subagent: str):
    assert cli_runner._visual_evidence_mismatch(subagent, "conduit list --json audit") is True


@pytest.mark.parametrize("goal", [
    "saytni ochib skrinshot ol",
    "landing page dizaynini chiz",
    "figma maketini tayyorla",
])
def test_visual_agent_with_visual_goal_is_not_mismatch(goal: str):
    assert cli_runner._visual_evidence_mismatch("designer", goal) is False


def test_non_visual_agent_is_never_mismatch():
    assert cli_runner._visual_evidence_mismatch("sentinel", "skrinshot ol") is False
    assert cli_runner._visual_evidence_mismatch("voice", "matn yoz") is False


def test_prompt_contains_sentinel_deliverable_contract():
    prompt = cli_runner.build_agent_prompt("sentinel", "rol", "conduit list --json audit")
    assert "Deliverable contract" in prompt
    assert "security_scan.json" in prompt
    assert 'kind: "report"' in prompt


def test_prompt_contains_designer_render_contract():
    prompt = cli_runner.build_agent_prompt("designer", "rol", "sayt dizayni skrinshot")
    assert "Deliverable contract" in prompt
    assert 'kind: "render"' in prompt


def test_prompt_without_contract_for_unknown_agent():
    prompt = cli_runner.build_agent_prompt("some_unknown_agent", "rol", "vazifa")
    assert "Deliverable contract" not in prompt


def test_prompt_allows_documented_studio_api_commands():
    prompt = cli_runner.build_agent_prompt("sentinel", "rol", "tekshir")
    assert "conduit status --json" in prompt
    assert "Tokenni hech qachon chop etma" in prompt


def test_router_sends_studio_api_tasks_to_sentinel():
    agent, reason = manager_router.route_task(
        "conduit list --json va budget --json ni bajarib hisobot yoz", None
    )
    assert agent == "sentinel", reason


def test_router_keeps_visual_tasks_on_scout():
    agent, _reason = manager_router.route_task("saytni ochib skrinshot ol", None)
    assert agent == "scout"


def test_router_image_request_still_fast_path():
    agent, _reason = manager_router.route_task("png yarat: quyoshli tog' manzarasi", None)
    assert agent in {"inst_image", "painter"}


def test_decompose_api_goal_uses_sentinel_only():
    stages = ConduitKernel()._decompose_mission_into_stages(
        "conduit list --json natijasini audit qilib hisobot yoz"
    )
    agents = [stage["agent"] for stage in stages]
    assert agents == ["sentinel"], agents


def test_decompose_visual_goal_includes_designer_and_inspector():
    stages = ConduitKernel()._decompose_mission_into_stages(
        "landing page uchun dizayn maket va skrinshot tayyorla"
    )
    agents = [stage["agent"] for stage in stages]
    assert "designer" in agents
    assert agents[-1] == "inspector"


def test_decompose_3d_goal_uses_sculptor():
    stages = ConduitKernel()._decompose_mission_into_stages("3d modelni render qil")
    assert stages[0]["agent"] == "sculptor"


def test_decompose_plain_goal_does_not_use_visual_agents():
    stages = ConduitKernel()._decompose_mission_into_stages("foydalanuvchi so'rovini qayta ishla")
    agents = [stage["agent"] for stage in stages]
    assert "inspector" not in agents
    assert "scout" not in agents


def test_goal_is_visual_shared_helper():
    assert cli_runner.goal_is_visual("skrinshot chiz") is True
    assert cli_runner.goal_is_visual("conduit list --json hisobot yoz") is False
    assert agent_contract.goal_is_visual("png render") is True


def test_visual_words_have_single_source():
    # Swarm marshrutlashi va dalil mosligi bir xil ro'yxatdan foydalanishi shart.
    assert cli_runner.VISUAL_GOAL_WORDS is agent_contract.VISUAL_GOAL_WORDS
