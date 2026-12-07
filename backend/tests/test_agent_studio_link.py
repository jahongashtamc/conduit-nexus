"""Agent <-> studiya ulanishi: env, PATH, token va prompt kontrakti."""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest

from engine import cli_runner
from agent_contract import build_agent_contract

ROOT = Path(__file__).resolve().parents[2]


def test_agent_env_has_api_but_not_token(tmp_path, monkeypatch):
    monkeypatch.setenv("CONDUIT_API_TOKEN", "leaked-token-value")
    env = cli_runner.build_agent_env(
        "scout",
        "task_envtest",
        str(tmp_path),
        {},
        project_root=str(ROOT),
    )
    assert env["CONDUIT_API"].startswith("http://127.0.0.1")
    assert env["CONDUIT_AGENT"] == "scout"
    assert env["CONDUIT_TASK_ID"] == "task_envtest"
    assert env["CONDUIT_PROJECT_ROOT"] == str(ROOT)
    assert "CONDUIT_API_TOKEN" not in env
    assert str(ROOT / "bin") in env["PATH"].split(os.pathsep)


def test_agent_prompt_contains_studio_contract():
    prompt = cli_runner.build_agent_prompt(
        "superagent",
        "Roling matni",
        "boshqa agentni chaqir",
        allowed=["run_process"],
    )
    assert "Studio API" in prompt
    assert "conduit run" in prompt
    assert "conduit status" in prompt
    assert "hech" in prompt.lower() and "token" in prompt.lower()


def test_universal_contract_mentions_delegation_and_token_rule():
    contract = build_agent_contract()
    assert "conduit wait" in contract
    assert "config/api_token" in contract
    assert "chop etma" in contract


def _load_conduit_module():
    spec = importlib.util.spec_from_file_location("conduit_cli", ROOT / "conduit.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_conduit_cli_honors_token_file_env(tmp_path, monkeypatch):
    token_file = tmp_path / "custom_token"
    token_file.write_text("custom-token-123", encoding="utf-8")
    monkeypatch.delenv("CONDUIT_API_TOKEN", raising=False)
    monkeypatch.setenv("CONDUIT_API_TOKEN_FILE", str(token_file))
    module = _load_conduit_module()
    assert module._api_token() == "custom-token-123"


def test_conduit_cli_reads_project_token_file(monkeypatch):
    token_path = ROOT / "config" / "api_token"
    if not token_path.is_file():
        pytest.skip("config/api_token hali yaratilmagan")
    monkeypatch.delenv("CONDUIT_API_TOKEN", raising=False)
    monkeypatch.delenv("CONDUIT_API_TOKEN_FILE", raising=False)
    module = _load_conduit_module()
    assert module._api_token() == token_path.read_text(encoding="utf-8").strip()


def test_superagent_role_documents_studio_api():
    role = (ROOT / "subagents" / "superagent" / "role.md").read_text(encoding="utf-8")
    assert "## Studio API" in role
    assert "conduit run" in role
    assert "config/api_token" in role
