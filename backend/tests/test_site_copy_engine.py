"""100.3: hermes engine buyrug'i `command_template` dan yig'iladi.

Ildiz sabab (o'lchangan, 2026-12-25): `site_copy._engine_command` faqat
opencode/agy/claude_code uchun tarmoqqa ega edi; hermes oxirgi `else` ga tushib
`-p <prompt>` olardi. Hermes CLI buni buyruq deb o'qiydi:
`hermes: '...' is not a `hermes` command.` (exit 2). Natijada sayt matni doim agy
zaxirasiga tushardi, `site_spec.build_spec` esa `_run_engine` (zaxirasiz) bilan
chaqirilgani uchun LLM tuzilmasi umuman olinmasdi.
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import site_builder  # noqa: E402
import site_copy  # noqa: E402
import site_spec  # noqa: E402


def _hermes_cfg():
    return {
        "active_engine": "hermes",
        "engines": {
            "hermes": {
                "binary": "hermes",
                "command_template": 'hermes -z "{prompt}" -t terminal,file --ignore-rules',
                "model": "",
            }
        },
    }


@pytest.fixture()
def hermes_engine(monkeypatch):
    from engine import cli_runner

    monkeypatch.setattr(cli_runner, "load_engine_config", lambda: _hermes_cfg())
    monkeypatch.setattr(
        cli_runner,
        "resolve_engine",
        lambda cfg, key=None: (
            "hermes",
            cfg["engines"]["hermes"],
            "hermes",
            "",
        ),
    )
    return "hermes"


def test_hermes_command_comes_from_template(hermes_engine):
    cmd = site_copy._engine_command("salom", "hermes")
    assert cmd
    assert "-z" in cmd, cmd
    assert "salom" in cmd
    assert "-p" not in cmd, "hermes `-p` ni bilmaydi (exit 2)"
    assert "terminal,file" in cmd and "--ignore-rules" in cmd


def test_hermes_prompt_with_quotes_and_newlines_is_single_arg(hermes_engine):
    prompt = 'katta prompt: "qo\'shtirnoq" & {JSON}\nyangi qator'
    cmd = site_copy._engine_command(prompt, "hermes")
    assert cmd
    assert cmd.count(prompt) == 1
    # Prompt ichidagi qavslar `str.format` kabi talqin qilinmaydi va bo'linmaydi.
    assert any(part == prompt for part in cmd)


def test_unknown_engine_without_template_keeps_legacy_p_flag(monkeypatch):
    from engine import cli_runner

    cfg = {"active_engine": "custom", "engines": {"custom": {"binary": "custom-cli"}}}
    monkeypatch.setattr(cli_runner, "load_engine_config", lambda: cfg)
    monkeypatch.setattr(cli_runner, "resolve_engine", lambda c, k=None: ("custom", {"binary": "custom-cli"}, "custom-cli", ""))
    cmd = site_copy._engine_command("salom", "custom")
    assert cmd[-2:] == ["-p", "salom"]


def test_write_site_uses_fallback_runner_for_spec(monkeypatch, tmp_path):
    captured = {}

    def fake_build_spec(goal, brief, runner=None):
        captured["runner"] = runner
        return site_spec.default_spec(brief)

    monkeypatch.setattr(site_spec, "build_spec", fake_build_spec)
    site_builder.write_site(
        "kafe uchun sayt, menyu bilan",
        str(tmp_path / "site"),
        "designer",
        llm_copy=False,
        fetch_images=False,
        llm_spec=True,
    )
    assert captured.get("runner") is site_copy._run_engine_with_fallback


def test_fallback_runner_recovers_when_hermes_fails(monkeypatch):
    """hermes yiqilsa (exit 2) `_run_engine_with_fallback` agy natijasini qaytaradi."""
    from engine import cli_runner

    cfg = {
        "active_engine": "hermes",
        "engines": {"hermes": {}, "agy": {}},
    }
    monkeypatch.setattr(cli_runner, "load_engine_config", lambda: cfg)
    monkeypatch.setattr(cli_runner, "_fallback_candidates", lambda c, a: ["agy"])
    calls = []

    def fake_run(prompt, timeout=None, engine_key=None):
        calls.append(engine_key)
        if engine_key == "hermes":
            raise RuntimeError("Engine xato kodi 2: is not a hermes command")
        return '{"ok": true}'

    monkeypatch.setattr(site_copy, "_run_engine", fake_run)
    assert site_copy._run_engine_with_fallback("PROMPT") == '{"ok": true}'
    assert calls == ["hermes", "agy"]
