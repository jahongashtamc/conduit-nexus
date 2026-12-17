"""`backend/verdict.py` — qat'iy VERDICT manifest testlari."""
import json

import pytest

import verdict


def test_legacy_plain_verdict_still_works_when_manifest_not_required():
    parsed = verdict.parse("ish tugadi\nVERDICT: PASS art.png 1024x768")
    assert parsed.status == "PASS"
    assert parsed.reason == "art.png 1024x768"
    assert parsed.manifest is None


def test_plain_pass_is_fail_when_manifest_required():
    parsed = verdict.parse("VERDICT: PASS", require_manifest=True)
    assert parsed.status == "FAIL"
    assert "manifest" in parsed.reason.lower()


def test_plain_fail_is_accepted_even_when_manifest_required():
    parsed = verdict.parse("VERDICT: FAIL rasm chizilmadi", require_manifest=True)
    assert parsed.status == "FAIL"
    assert "rasm chizilmadi" in parsed.reason


def test_json_manifest_parses_deliverables():
    payload = {
        "status": "PASS",
        "deliverables": [{"path": "robot.glb", "kind": "MODEL"}, {"path": "render.png"}],
    }
    parsed = verdict.parse("VERDICT: " + json.dumps(payload), require_manifest=True)
    assert parsed.status == "PASS"
    assert parsed.deliverables[0] == {"path": "robot.glb", "kind": "model"}
    assert parsed.deliverables[1] == {"path": "render.png"}


def test_empty_deliverables_fail_when_manifest_required():
    parsed = verdict.parse('VERDICT: {"status": "PASS"}', require_manifest=True)
    assert parsed.status == "FAIL"
    assert "deliverables" in parsed.reason


def test_unknown_status_is_fail():
    parsed = verdict.parse('VERDICT: {"status": "MAYBE"}', require_manifest=True)
    assert parsed.status == "FAIL"
    assert parsed.malformed is True
    assert "status" in parsed.reason


def test_broken_json_is_fail_not_exception():
    parsed = verdict.parse('VERDICT: {"status": "PASS", ', require_manifest=True)
    assert parsed.status == "FAIL"
    assert parsed.malformed is True


def test_deliverables_list_limit():
    payload = {
        "status": "PASS",
        "deliverables": [{"path": f"f{i}.png"} for i in range(verdict.MAX_DELIVERABLES + 1)],
    }
    parsed = verdict.parse("VERDICT: " + json.dumps(payload), require_manifest=True)
    assert parsed.status == "FAIL"
    assert "deliverables" in parsed.reason


def test_deliverable_without_path_is_rejected():
    parsed = verdict.parse(
        'VERDICT: {"status": "PASS", "deliverables": [{"kind": "model"}]}',
        require_manifest=True,
    )
    assert parsed.status == "FAIL"
    assert "path" in parsed.reason


def test_needs_inspection_status_is_preserved():
    parsed = verdict.parse('VERDICT: {"status": "NEEDS_INSPECTION", "reason": "qo\'lda ko\'rish"}')
    assert parsed.status == "NEEDS_INSPECTION"
    assert parsed.reason == "qo'lda ko'rish"


def test_missing_verdict_line_is_fail():
    parsed = verdict.parse("hech qanday xulosa yozilmadi", require_manifest=True)
    assert parsed.status == "FAIL"
    assert "VERDICT" in parsed.reason


def test_last_verdict_wins():
    text = 'VERDICT: FAIL birinchi\nkeyin\nVERDICT: {"status": "PASS", "deliverables": [{"path": "a.png"}]}'
    parsed = verdict.parse(text, require_manifest=True)
    assert parsed.status == "PASS"


def test_reason_is_truncated():
    parsed = verdict.parse("VERDICT: FAIL " + "x" * 1000)
    assert len(parsed.reason) <= 300


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))

def test_agent_prompt_manifest_rule_matches_deliverable_contract():
    """92.4: manifestli agentlarda 8-qoida ham JSON manifest (matn shakli emas) deydi."""
    from engine import cli_runner

    prompt = cli_runner.build_agent_prompt("sculptor", "rol", "3D stul yarat", "", ["blender_headless_exec"])
    assert 'VERDICT: {"status": "PASS", "deliverables"' in prompt
    assert "kind: model, render" in prompt
    assert "qabul qilinmaydi" in prompt

    painter = cli_runner.build_agent_prompt("painter", "rol", "rasm chiz", "", [])
    assert 'VERDICT: {"status": "PASS", "deliverables"' in painter
    assert "kind: image" in painter


def test_agent_prompt_plain_verdict_kept_when_manifest_not_required():
    from engine import cli_runner

    prompt = cli_runner.build_agent_prompt("some_unknown_agent", "rol", "vazifa", "", [])
    assert "VERDICT: PASS <qisqa dalil>" in prompt
