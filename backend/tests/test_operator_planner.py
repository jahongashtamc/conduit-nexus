"""`operator_planner` — LLM javobini amalga aylantirish (87.1).

Testlar tarmoqsiz va LLM'siz: `opencode` chaqiruvi monkeypatch qilinadi.
"""

from __future__ import annotations

import json
import os

import pytest

import operator_planner
import ui_operator


# --------------------------------------------------------------------------- #
# parse_action
# --------------------------------------------------------------------------- #
def test_parse_action_plain_json():
    action = operator_planner.parse_action('{"action": "click", "target": "#new-site"}')
    assert action == {"action": "click", "target": "#new-site"}


def test_parse_action_fenced_json():
    text = 'Mana amal:\n```json\n{"action": "type", "target": "#goal", "text": "yangi sayt"}\n```'
    action = operator_planner.parse_action(text)
    assert action["action"] == "type" and action["text"] == "yangi sayt"


def test_parse_action_with_surrounding_prose():
    text = 'O\'yladim: tugma ko\'rinadi.\n{"action": "scroll", "dy": 300}\nTayyor.'
    assert operator_planner.parse_action(text) == {"action": "scroll", "dy": 300}


def test_parse_action_done_word():
    assert operator_planner.parse_action("DONE") is None
    assert operator_planner.parse_action("  done. ") is None


def test_parse_action_done_json():
    assert operator_planner.parse_action('{"action": "done"}') is None
    assert operator_planner.parse_action('{"action": "finish"}') is None


def test_parse_action_unknown_action_raises():
    with pytest.raises(operator_planner.PlannerError):
        operator_planner.parse_action('{"action": "teleport", "target": "x"}')


def test_parse_action_broken_json_raises():
    with pytest.raises(operator_planner.PlannerError):
        operator_planner.parse_action('{"action": "click", "target": }')


def test_parse_action_empty_raises():
    with pytest.raises(operator_planner.PlannerError):
        operator_planner.parse_action("   ")


def test_parse_action_missing_target_raises():
    with pytest.raises(operator_planner.PlannerError):
        operator_planner.parse_action('{"action": "click"}')


def test_parse_action_non_local_goto_raises():
    with pytest.raises(operator_planner.PlannerError):
        operator_planner.parse_action('{"action": "goto", "url": "https://evil.example"}')
    assert operator_planner.parse_action('{"action": "goto", "url": "http://127.0.0.1:3000/sites"}')[
        "url"
    ].endswith("/sites")


# --------------------------------------------------------------------------- #
# extract_text (opencode --format json)
# --------------------------------------------------------------------------- #
def test_extract_text_collects_text_parts():
    raw = "\n".join(
        [
            '{"type":"step_start","part":{"type":"step-start"}}',
            'buzilgan qator',
            '{"type":"text","part":{"type":"text","text":"OK"}}',
            '{"type":"step_finish","part":{"type":"step-finish"}}',
        ]
    )
    assert operator_planner.extract_text(raw) == "OK"


def test_extract_text_plain_passthrough():
    """JSON oqimi bo'lmasa (oddiy matn rejimi) — xom matn qaytadi."""
    assert operator_planner.extract_text("DONE") == "DONE"


def test_extract_text_only_non_text_events_is_empty():
    raw = '{"type":"step_start"}\n{"type":"error","part":{"message":"kvota"}}'
    assert operator_planner.extract_text(raw) == ""


# --------------------------------------------------------------------------- #
# buyruq va prompt
# --------------------------------------------------------------------------- #
def test_build_command_has_json_format_and_no_auto(tmp_path):
    shot = tmp_path / "shot.png"
    shot.write_bytes(b"\x89PNG")
    command = operator_planner.build_command("prompt", "opencode/big-pickle", str(shot), "opencode")
    assert command[0].lower().endswith("opencode") or command[0].lower().endswith("opencode.cmd")
    assert command[1] == "run"
    # opencode v2.4.5: message variadic positional — prompt OXIRIDA turadi,
    # aks holda undan keyingi bayroqlar matn ichida qolib ketadi.
    assert command[-1] == "prompt"
    assert command[2] == "--format" and "json" in command
    assert "--model" in command and "opencode/big-pickle" in command
    assert command[command.index("--file") + 1] == str(shot)
    # Xavfsizlik: read-only agent, `--auto` yo'q.
    assert command[command.index("--agent") + 1] == operator_planner.PLANNER_AGENT == "conduit_planner"
    assert "--auto" not in command


def test_build_command_skips_missing_shot(tmp_path):
    missing = str(tmp_path / "yoq.png")
    command = operator_planner.build_command("p", "m", missing, "opencode")
    assert "--file" not in command


def test_build_command_resolves_npm_shim(monkeypatch):
    """Windows'da `opencode` -> `opencode.CMD` (aks holda WinError 2)."""
    monkeypatch.setattr(
        operator_planner.shutil, "which", lambda name: r"C:\npm\opencode.CMD" if name == "opencode" else None
    )
    command = operator_planner.build_command("p", "m", None, "opencode")
    assert command[0] == r"C:\npm\opencode.CMD"


def test_build_prompt_contains_goal_shot_and_finish_action():
    prompt = operator_planner.build_prompt("Saytlar bo'limiga o't", "/tmp/shot.png", [])
    assert "Saytlar bo'limiga o't" in prompt
    assert "/tmp/shot.png" in prompt
    assert '{"action":"finish"}' in prompt
    assert "click" in prompt and "goto" in prompt


def test_build_prompt_has_no_done_token():
    """Regressiya: promptda `DONE` bo'lsa opencode plagini sessiyani qisqa tutashtiradi.

    O'lchandi (2026-12-15): bir xil buyruq, faqat `DONE` so'zi qo'shilganda
    model javobi bo'sh qaytdi. Shuning uchun promptda bu token bo'lmasligi shart.
    """
    prompt = operator_planner.build_prompt("Saytlar bo'limiga o't", "/tmp/shot.png", [])
    assert "DONE" not in prompt
    assert " DONE" not in prompt
    # Tarix qo'shilganda ham tokenga o'xshash so'z paydo bo'lmasin.
    history = [{"step": 0, "action": {"action": "click", "target": "Saytlar"}}]
    assert "DONE" not in operator_planner.build_prompt("goal", "/tmp/s.png", history)


def test_build_prompt_caps_history():
    history = [{"step": i, "action": {"action": "wait", "ms": 10}} for i in range(20)]
    prompt = operator_planner.build_prompt("goal", "/tmp/s.png", history, max_history=6)
    assert prompt.count("wait: 10 ms") == 6
    assert "0. " not in prompt


def test_describe_action_is_readable():
    assert operator_planner.describe_action({"action": "click", "target": "#x"}) == "click: #x"
    assert operator_planner.describe_action({"action": "key", "key": "Enter"}) == "key: Enter"
    assert operator_planner.describe_action(None) == "tugadi"


def test_load_engine_defaults_reads_agents_json():
    defaults = operator_planner.load_engine_defaults("opencode")
    assert defaults["model"].startswith("opencode/")
    # Planner rasmni ko'rishi shart — matn-only model bilan ishlamaydi.
    assert "vl" in defaults["model"], "planner modeli vision emas"
    assert defaults["timeout"] >= 10


def test_operator_model_env_override(monkeypatch):
    monkeypatch.setenv("CONDUIT_OPERATOR_MODEL", "opencode/test-vl")
    assert operator_planner.load_engine_defaults("opencode")["model"] == "opencode/test-vl"


# --------------------------------------------------------------------------- #
# make_planner (subprocess monkeypatch)
# --------------------------------------------------------------------------- #
class _Proc:
    def __init__(self, stdout: str = "", stderr: str = "", code: int = 0):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = code


def _shot(tmp_path, monkeypatch) -> str:
    monkeypatch.setattr(ui_operator, "SESSIONS_ROOT", str(tmp_path))
    path = tmp_path / "step.png"
    path.write_bytes(b"\x89PNG")
    return str(path)


def test_make_planner_returns_action(tmp_path, monkeypatch):
    shot = _shot(tmp_path, monkeypatch)
    raw = "\n".join(
        [
            '{"type":"step_start"}',
            '{"type":"text","part":{"text":"```json\\n{\\"action\\": \\"click\\", \\"target\\": \\"#sites\\"}\\n```"}}',
            '{"type":"step_finish"}',
        ]
    )
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        return _Proc(stdout=raw)

    monkeypatch.setattr(operator_planner.subprocess, "run", fake_run)
    planner = operator_planner.make_planner("Saytlar bo'limiga o't", timeout=30)
    action = planner(shot, [])
    assert action == {"action": "click", "target": "#sites"}
    assert "--auto" not in captured["command"]
    assert captured["command"].count("--file") == 1


def test_make_planner_rejects_shot_outside_session(tmp_path, monkeypatch):
    monkeypatch.setattr(ui_operator, "SESSIONS_ROOT", str(tmp_path / "sessions"))
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"\x89PNG")
    planner = operator_planner.make_planner("goal", timeout=10)
    with pytest.raises(operator_planner.PlannerError):
        planner(str(outside), [])


def test_make_planner_raises_on_empty_output(tmp_path, monkeypatch):
    shot = _shot(tmp_path, monkeypatch)
    monkeypatch.setattr(operator_planner.subprocess, "run", lambda *a, **k: _Proc(stdout=""))
    planner = operator_planner.make_planner("goal", timeout=10)
    with pytest.raises(operator_planner.PlannerError):
        planner(shot, [])


def test_make_planner_reports_process_failure(tmp_path, monkeypatch):
    shot = _shot(tmp_path, monkeypatch)
    monkeypatch.setattr(
        operator_planner.subprocess, "run", lambda *a, **k: _Proc(stdout="", stderr="auth yo'q", code=2)
    )
    planner = operator_planner.make_planner("goal", timeout=10)
    with pytest.raises(operator_planner.PlannerError) as exc:
        planner(shot, [])
    assert "auth yo'q" in str(exc.value)


def test_make_planner_retries_once_when_model_chats(tmp_path, monkeypatch):
    """Vision model ba'zan JSON o'rniga matn yozadi — bitta qat'iy qayta so'rov."""
    shot = _shot(tmp_path, monkeypatch)
    replies = [
        '{"type":"text","part":{"text":"Kiritdim — UI konteksti aniqlandi."}}',
        '{"type":"text","part":{"text":"{\\"action\\": \\"wait\\", \\"ms\\": 300}"}}',
    ]
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return _Proc(stdout=replies[min(len(calls) - 1, 1)])

    monkeypatch.setattr(operator_planner.subprocess, "run", fake_run)
    planner = operator_planner.make_planner("goal", timeout=10)
    assert planner(shot, []) == {"action": "wait", "ms": 300}
    assert len(calls) == 2
    assert "OLDINGI JAVOB QABUL QILINMADI" in calls[1][-1]


def test_make_planner_gives_up_after_two_bad_answers(tmp_path, monkeypatch):
    shot = _shot(tmp_path, monkeypatch)
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return _Proc(stdout='{"type":"text","part":{"text":"shunchaki matn"}}')

    monkeypatch.setattr(operator_planner.subprocess, "run", fake_run)
    planner = operator_planner.make_planner("goal", timeout=10)
    with pytest.raises(operator_planner.PlannerError):
        planner(shot, [])
    assert len(calls) == 2


def test_make_planner_rejects_done_at_first_step(tmp_path, monkeypatch):
    """0 qadamda DONE — rad etiladi va qat'iyroq qayta so'raladi."""
    shot = _shot(tmp_path, monkeypatch)
    replies = [
        '{"type":"text","part":{"text":"DONE"}}',
        '{"type":"text","part":{"text":"{\\"action\\": \\"click\\", \\"target\\": \\"Saytlar\\"}"}}',
    ]
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return _Proc(stdout=replies[min(len(calls) - 1, 1)])

    monkeypatch.setattr(operator_planner.subprocess, "run", fake_run)
    planner = operator_planner.make_planner("goal", timeout=10)
    assert planner(shot, []) == {"action": "click", "target": "Saytlar"}
    assert "TARIX BO'SH" in calls[1][-1]


def test_make_planner_done_at_first_step_twice_raises(tmp_path, monkeypatch):
    shot = _shot(tmp_path, monkeypatch)
    monkeypatch.setattr(
        operator_planner.subprocess,
        "run",
        lambda *a, **k: _Proc(stdout='{"type":"text","part":{"text":"DONE"}}'),
    )
    planner = operator_planner.make_planner("goal", timeout=10)
    with pytest.raises(operator_planner.PlannerError) as exc:
        planner(shot, [])
    assert "0 qadamda tugatish amalini" in str(exc.value)


def test_make_planner_allows_done_after_steps(tmp_path, monkeypatch):
    """Tarix bo'sh bo'lmasa DONE qonuniy — vazifa tugagan."""
    shot = _shot(tmp_path, monkeypatch)
    monkeypatch.setattr(
        operator_planner.subprocess,
        "run",
        lambda *a, **k: _Proc(stdout='{"type":"text","part":{"text":"DONE"}}'),
    )
    planner = operator_planner.make_planner("goal", timeout=10)
    assert planner(shot, [{"step": 0, "action": "click"}]) is None


def test_parse_action_finish_json_is_none():
    assert operator_planner.parse_action('{"action":"finish"}') is None


def test_provider_error_reads_quota_event():
    raw = (
        '{"type":"step_start","part":{}}\n'
        '{"type":"error","error":{"type":"provider.free-limit","message":"Free usage limit reached."}}\n'
    )
    reason = operator_planner.provider_error(raw)
    assert "provider.free-limit" in reason
    assert "Free usage limit" in reason


def test_provider_error_empty_when_no_error_event():
    assert operator_planner.provider_error('{"type":"text","part":{"text":"DONE"}}') == ""
    assert operator_planner.provider_error("") == ""


def test_make_planner_surfaces_provider_error(tmp_path, monkeypatch):
    """Kvota xatosi "bo'sh javob" bo'lib yutilmaydi — sabab ko'rsatiladi."""
    shot = _shot(tmp_path, monkeypatch)
    raw = '{"type":"error","error":{"type":"provider.free-limit","message":"Free usage limit reached."}}'
    monkeypatch.setattr(operator_planner.subprocess, "run", lambda *a, **k: _Proc(stdout=raw))
    planner = operator_planner.make_planner("goal", timeout=10)
    with pytest.raises(operator_planner.PlannerError) as exc:
        planner(shot, [])
    assert "provayder xatosi" in str(exc.value)
    assert "free-limit" in str(exc.value)


def test_build_verify_prompt_and_parse_verify():
    prompt = operator_planner.build_verify_prompt("Saytlar bo'limiga o't", "/tmp/shot.png")
    assert "Saytlar bo'limiga o't" in prompt
    assert "/tmp/shot.png" in prompt
    assert '{"done": true}' in prompt
    assert operator_planner.parse_verify('{"done": true}') is True
    assert operator_planner.parse_verify('{"done": false}') is False
    assert operator_planner.parse_verify('{"done": "ha"}') is True
    assert operator_planner.parse_verify("javob yo'q") is None
    assert operator_planner.parse_verify('{"done": 1}') is None


def test_repo_opencode_json_defines_planner_and_verifier_agents():
    """`opencode.json` — planner/verifier agentlari toolsiz (deny *) bo'lishi shart.

    Regressiya: agent konfiguratsiyasida tool ruxsati ochiq bo'lsa model
    `edit`/`shell` ishlatib repo ichida begona fayllar yozardi (topilgan:
    NEXT_ACTION_SCREENSHOT*.md). V2 sxemada kalit `agents` (ko'plik) va
    `permissions` — `agent`/`prompt` bilan permissions qo'llanilmaydi.
    """
    path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "opencode.json",
    )
    assert os.path.isfile(path), "opencode.json yo'q"
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    agents = data.get("agents") or {}
    for name in (operator_planner.PLANNER_AGENT, operator_planner.VERIFIER_AGENT):
        assert name in agents, f"{name} opencode.json da yo'q"
        perms = agents[name].get("permissions") or []
        assert {"action": "*", "resource": "*", "effect": "deny"} in perms, f"{name} toolsiz emas"
