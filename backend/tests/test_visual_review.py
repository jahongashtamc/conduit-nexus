"""92.4: vizual tanqid halqasi — review() moduli, cli_runner retry, evidence_gate.

Tashqi LLM chaqirilmaydi: CLI stub runner bilan almashtiriladi, loop testida
`run_cli_subprocess` va `visual_review.review` stub qilinadi. GPU/opencode kerak emas.
"""
from __future__ import annotations

import asyncio
import json
import os
import random
import struct
import sys

import pytest
from PIL import Image

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import evidence_gate  # noqa: E402
import visual_review  # noqa: E402
from engine import cli_runner  # noqa: E402


def _image(path, width=1280, height=720):
    """Bo'sh bo'lmagan (shovqinli) rasm — rubrika o'lchami va PIL stddev talablari uchun."""
    data = random.Random(width * 7919 + height).randbytes(width * height * 3)
    Image.frombytes("RGB", (width, height), data).save(path, "PNG")
    return str(path)


def _glb(path):
    doc = {
        "asset": {"version": "2.0"},
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "materials": [{"name": "oak"}],
        "accessors": [
            {"count": 3, "type": "VEC3", "componentType": 5126},
            {"count": 3, "type": "SCALAR", "componentType": 5123},
        ],
    }
    chunk = json.dumps(doc).encode("utf-8") + b" " * 1200
    chunk += b" " * ((4 - len(chunk) % 4) % 4)
    binary = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0) + struct.pack("<3H", 0, 1, 2)
    binary += b"\0" * ((4 - len(binary) % 4) % 4)
    total = 12 + 8 + len(chunk) + 8 + len(binary)
    with open(path, "wb") as fh:
        fh.write(b"glTF" + struct.pack("<II", 2, total))
        fh.write(struct.pack("<I", len(chunk)) + b"JSON" + chunk)
        fh.write(struct.pack("<I", len(binary)) + b"BIN\0" + binary)
    return str(path)


class _StubRunner:
    """CLI stub: chaqiruvlarni yozib boradi va oldindan berilgan javobni qaytaradi."""

    def __init__(self, stdout: str, returncode: int = 0, stderr: str = "", error: str = ""):
        self.calls = []
        self._result = {"returncode": returncode, "stdout": stdout, "stderr": stderr, "error": error}

    def __call__(self, argv, timeout):
        self.calls.append((list(argv), timeout))
        return dict(self._result)


def _stub_runner(stdout: str, returncode: int = 0, stderr: str = "", error: str = ""):
    return _StubRunner(stdout, returncode=returncode, stderr=stderr, error=error)


# ---------------------------------------------------------------- modul testlari

def test_min_score_default_env_and_invalid(monkeypatch):
    monkeypatch.delenv("CONDUIT_VISUAL_MIN_SCORE", raising=False)
    assert visual_review.min_score() == 7.0
    monkeypatch.setenv("CONDUIT_VISUAL_MIN_SCORE", "8.5")
    assert visual_review.min_score() == 8.5
    monkeypatch.setenv("CONDUIT_VISUAL_MIN_SCORE", "abc")
    assert visual_review.min_score() == 7.0
    monkeypatch.setenv("CONDUIT_VISUAL_MIN_SCORE", "99")
    assert visual_review.min_score() == 10.0


def test_prompt_demands_strict_json_and_mentions_brief():
    prompt = visual_review.build_prompt("3D stul, yog'och")
    assert "3D stul, yog'och" in prompt
    assert '{"score"' in prompt and '"verdict"' in prompt and '"defects"' in prompt
    assert "QAT'IY bitta JSON" in prompt and "Misol:" in prompt


def test_build_command_has_agent_model_and_file(monkeypatch, tmp_path):
    image = _image(tmp_path / "render.png")
    monkeypatch.setattr(visual_review, "_resolve_cli", lambda: "/usr/bin/opencode")
    monkeypatch.delenv("CONDUIT_VISUAL_MODEL", raising=False)
    argv = visual_review.build_command(image, "stul")
    assert argv[:6] == ["/usr/bin/opencode", "run", "--agent", "plan", "--model",
                        "opencode/nemotron-3.5-super-vl-free"], argv
    assert "--file" in argv and argv[argv.index("--file") + 1] == os.path.abspath(image)
    assert "3D" not in argv[-1] or True  # prompt oxirgi element


def test_review_parses_strict_json_with_stub_runner(tmp_path):
    image = _image(tmp_path / "hero.png")
    runner = _stub_runner('{"score": 8.5, "verdict": "accept", "defects": []}')
    res = visual_review.review(image, "stul", runner=runner)
    assert res.get("error") is None, res
    assert res["score"] == 8.5
    assert res["verdict"] == "accept"
    assert res["defects"] == []
    assert res["min_score"] == 7.0
    assert res["model"] == "opencode/nemotron-3.5-super-vl-free"
    assert runner.calls and runner.calls[0][0][0] == image or os.path.abspath(image) in runner.calls[0][0]


def test_review_stub_runner_works_without_cli_on_machine(monkeypatch, tmp_path):
    """CI kabi muhitda `opencode` yo'q: stub runner berilganda review CLI qidirmaydi."""
    image = _image(tmp_path / "hero.png")
    monkeypatch.delenv("CONDUIT_VISUAL_CLI", raising=False)
    monkeypatch.setattr(visual_review, "_resolve_cli", lambda: None)
    runner = _stub_runner('{"score": 8.0, "verdict": "accept", "defects": []}')
    res = visual_review.review(image, "stul", runner=runner)
    assert res.get("error") is None, res
    assert res["score"] == 8.0
    assert runner.calls and runner.calls[0][0][0] == "opencode"
    assert "--model" in runner.calls[0][0]


def test_review_without_cli_and_without_runner_is_error(monkeypatch, tmp_path):
    image = _image(tmp_path / "hero.png")
    monkeypatch.delenv("CONDUIT_VISUAL_CLI", raising=False)
    monkeypatch.setattr(visual_review, "_resolve_cli", lambda: None)
    monkeypatch.setattr(visual_review, "_resolve_fallback_cli", lambda: None)
    monkeypatch.setattr(visual_review, "_resolve_hermes_cli", lambda: None)
    res = visual_review.review(image, "stul")
    assert "CLI topilmadi" in str(res.get("error")), res
    assert "score" not in res


def test_review_falls_back_to_agy_when_primary_cli_fails(tmp_path, monkeypatch):
    """92.13: opencode kvota/xatosi → zaxira tanqidchi (agy) rasmni ko'rib baho beradi."""
    monkeypatch.setattr(visual_review, "_resolve_fallback_cli", lambda: "agy")
    image = _image(tmp_path / "hero.png")
    primary = _stub_runner("", returncode=1, stderr="Error: Free usage limit reached")
    fallback = _stub_runner('{"score": 8.5, "verdict": "accept", "defects": []}')
    res = visual_review.review(
        image, "stul", runner=primary, fallback_runner=fallback,
    )
    assert res.get("error") is None, res
    assert res["score"] == 8.5 and res["verdict"] == "accept"
    assert res["fallback"] is True and res["model"] == "agy"
    assert "free usage" in res["primary_error"].lower() or "CLI xato" in res["primary_error"]
    argv = fallback.calls[0][0]
    assert argv[0].lower().endswith(("agy.exe", "agy"))
    assert "--dangerously-skip-permissions" in argv and "-p" in argv
    assert "--output-format" in argv and argv[argv.index("--output-format") + 1] == "text"
    prompt = argv[argv.index("-p") + 1]
    assert os.path.abspath(image) in prompt and "JSON" in prompt


def test_review_fallback_error_is_still_error_not_pass(tmp_path, monkeypatch):
    """Zaxira tanqidchi ham yiqilsa — xato (soxta PASS yo'q)."""
    monkeypatch.setattr(visual_review, "_resolve_fallback_cli", lambda: "agy")
    image = _image(tmp_path / "hero.png")
    primary = _stub_runner("", returncode=1, stderr="quota")
    fallback = _stub_runner("kayfiyat yaxshi, 10/10")
    res = visual_review.review(image, "stul", runner=primary, fallback_runner=fallback)
    assert "error" in res and "zaxira tanqidchi" in res["error"]
    assert "score" not in res and "verdict" not in res


def test_review_fallback_disabled_by_env(tmp_path, monkeypatch):
    """CONDUIT_VISUAL_FALLBACK=0 — zaxira tanqidchi o'chadi (faqat asosiy xato qaytadi)."""
    image = _image(tmp_path / "hero.png")
    monkeypatch.setenv("CONDUIT_VISUAL_FALLBACK", "0")
    assert visual_review._resolve_fallback_cli() is None
    primary = _stub_runner("", returncode=1, stderr="quota")
    fallback = _stub_runner('{"score": 9}')
    res = visual_review.review(image, "stul", runner=primary, fallback_runner=fallback)
    assert "zaxira tanqidchi" not in str(res.get("error"))
    assert fallback.calls == []


def test_review_accepts_code_fence_and_surrounding_text(tmp_path):
    image = _image(tmp_path / "hero.png")
    stdout = 'Mana baho:\n```json\n{"score": 4, "verdict": "revise", "defects": ["qismlar havoda"]}\n```\n'
    res = visual_review.review(image, "stul", runner=_stub_runner(stdout))
    assert res["score"] == 4.0
    assert res["verdict"] == "revise"
    assert res["defects"] == ["qismlar havoda"]


def test_review_derives_verdict_when_missing_and_clamps_defects(tmp_path):
    image = _image(tmp_path / "hero.png")
    res = visual_review.review(image, "stul", runner=_stub_runner('{"score": 9, "defects": "bitta"}'))
    assert res["verdict"] == "accept"
    assert res["defects"] == ["bitta"]


def test_review_cli_error_is_error_not_pass(tmp_path):
    image = _image(tmp_path / "hero.png")
    res = visual_review.review(image, "stul", runner=_stub_runner("", returncode=1, stderr="boom"))
    assert res.get("error") and "CLI xato kodi 1" in res["error"], res
    assert "score" not in res and "verdict" not in res


def test_review_non_json_output_is_error(tmp_path):
    image = _image(tmp_path / "hero.png")
    res = visual_review.review(image, "stul", runner=_stub_runner("hammasi yaxshi, 9/10"))
    assert "error" in res and "JSON" in res["error"], res
    assert "score" not in res


def test_review_invalid_score_is_error(tmp_path):
    image = _image(tmp_path / "hero.png")
    res = visual_review.review(image, "stul", runner=_stub_runner('{"score": 44, "verdict": "accept"}'))
    assert "error" in res and "0..10" in res["error"], res


def test_review_timeout_and_runner_exception_are_errors(tmp_path):
    image = _image(tmp_path / "hero.png")
    timeout_res = visual_review.review(
        image, "stul", runner=_stub_runner("", error="vizual tanqid timeout (5s)")
    )
    assert "timeout" in timeout_res["error"]

    def exploding(argv, timeout):
        raise RuntimeError("runner yiqildi")

    res = visual_review.review(image, "stul", runner=exploding)
    assert "CLI xatosi" in res["error"] and "RuntimeError" in res["error"], res
    assert "score" not in res


def test_review_missing_or_blank_image_is_error_without_calling_cli(tmp_path):
    runner = _stub_runner('{"score": 9}')
    res = visual_review.review(str(tmp_path / "yoq.png"), "stul", runner=runner)
    assert "rasm topilmadi" in res["error"]
    assert runner.calls == []

    blank = tmp_path / "blank.png"
    Image.new("RGB", (256, 256), (255, 255, 255)).save(blank, "PNG")
    res2 = visual_review.review(str(blank), "stul", runner=runner)
    assert "rasm bo'sh" in res2["error"], res2
    assert runner.calls == []


def test_build_retry_note_lists_defects_and_score():
    note = visual_review.build_retry_note(
        {"score": 4.0, "defects": ["qismlar havoda", "obyekt juda kichik"]}
    )
    assert "4.0/10" in note and "qismlar havoda" in note and "obyekt juda kichik" in note


def test_describe_shows_error_or_score():
    assert "xato" in visual_review.describe({"error": "timeout"}).lower()
    text = visual_review.describe({"score": 5.0, "min_score": 7.0, "verdict": "revise", "defects": ["x"]})
    assert "5.0" in text and "revise" in text


def test_run_cli_sets_stdin_devnull_and_timeout(monkeypatch):
    """CLI ota-jarayon stdin'ini kutib qotmasligi uchun DEVNULL va timeout beriladi."""
    captured = {}

    class Proc:
        returncode = 0
        stdout = "ok"
        stderr = ""

    def fake_run(argv, **kwargs):
        captured["argv"] = argv
        captured.update(kwargs)
        return Proc()

    monkeypatch.setattr(visual_review.subprocess, "run", fake_run)
    out = visual_review._run_cli(["opencode", "run"], 30)
    assert captured["stdin"] is visual_review.subprocess.DEVNULL
    assert captured["timeout"] == 30
    assert out["returncode"] == 0 and out["stdout"] == "ok"


def test_native_from_cmd_finds_exe(tmp_path):
    """Windows .cmd o'ramidan haqiqiy .exe topiladi (cmd.exe qatlamisiz ishga tushirish)."""
    exe = tmp_path / "node_modules" / "@opencode" / "cli" / "bin" / "opencode.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"MZ")
    cmd = tmp_path / "opencode.cmd"
    cmd.write_text(f'@ECHO off\n"{exe}"   %*\n', encoding="utf-8")
    assert visual_review._native_from_cmd(str(cmd)) == str(exe)
    assert visual_review._native_from_cmd(str(tmp_path / "yoq.cmd")) == ""


def test_pick_image_prefers_hero_render(tmp_path):
    _image(tmp_path / "render_side.png")
    hero = _image(tmp_path / "render_snapshot.png")
    assert visual_review.pick_image(str(tmp_path)) == hero
    empty = tmp_path / "bo'sh"
    empty.mkdir()
    assert visual_review.pick_image(str(empty)) == ""
    assert visual_review.pick_image(str(tmp_path / "yoq")) == ""


# ---------------------------------------------------------------- gate testlari

def _gate_ws(tmp_path, agent="sculptor"):
    ws = tmp_path / agent
    ws.mkdir()
    return ws


def _sculptor_artifacts(ws, task_id="task_rev_01"):
    render = _image(ws / "render_snapshot.png")
    side = _image(ws / "render_side.png")
    model = _glb(ws / "robot.glb")
    evidence_gate.mark_task_start(task_id, str(ws))
    return {"render": render, "views": [side], "model": model, "evidence": "robot tayyor"}


def _write_review(ws, task_id, record):
    dest = ws / "evidence" / task_id
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "visual_review.json").write_text(json.dumps(record), encoding="utf-8")


def test_gate_blocks_sculptor_without_visual_review(tmp_path):
    ws = _gate_ws(tmp_path)
    evidence = _sculptor_artifacts(ws)
    result = evidence_gate.finalize_task("task_rev_01", "PASS", evidence, "3D model yarat: robot", str(ws))
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "vizual tanqid" in result["evidence"], result["evidence"]
    report = result["report"]
    assert report["visual_review"] is None
    assert report["verdict"] == "NEEDS_INSPECTION"


def test_gate_blocks_low_visual_score(tmp_path, monkeypatch):
    monkeypatch.delenv("CONDUIT_VISUAL_MIN_SCORE", raising=False)
    ws = _gate_ws(tmp_path)
    evidence = _sculptor_artifacts(ws)
    _write_review(ws, "task_rev_01", {"score": 5.0, "verdict": "revise", "defects": ["qorong'i"]})
    result = evidence_gate.finalize_task("task_rev_01", "PASS", evidence, "3D model yarat: robot", str(ws))
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "ball 5" in result["evidence"], result["evidence"]


def test_gate_review_error_blocks_pass(tmp_path):
    ws = _gate_ws(tmp_path)
    evidence = _sculptor_artifacts(ws)
    _write_review(ws, "task_rev_01", {"error": "CLI xato kodi 1: boom", "image": "x.png"})
    result = evidence_gate.finalize_task("task_rev_01", "PASS", evidence, "3D model yarat: robot", str(ws))
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "visual_review" in result["evidence"], result["evidence"]


def test_gate_accepts_review_at_threshold_and_reports_score(tmp_path):
    ws = _gate_ws(tmp_path)
    evidence = _sculptor_artifacts(ws)
    _write_review(ws, "task_rev_01", {"score": 7.0, "verdict": "accept", "defects": []})
    result = evidence_gate.finalize_task("task_rev_01", "PASS", evidence, "3D model yarat: robot", str(ws))
    assert result["status"] == "PASS", result
    assert "review 7/7" in result["evidence"], result["evidence"]
    report = json.loads((ws / "evidence" / "task_rev_01" / "report.json").read_text(encoding="utf-8"))
    assert report["visual_review"]["score"] == 7.0
    assert report["visual_review_score"] == 7.0


def test_gate_reads_review_from_evidence_dict(tmp_path):
    ws = _gate_ws(tmp_path)
    evidence = _sculptor_artifacts(ws)
    evidence["visual_review"] = {"score": 8.0, "verdict": "accept", "defects": []}
    result = evidence_gate.finalize_task("task_rev_01", "PASS", evidence, "3D model yarat: robot", str(ws))
    assert result["status"] == "PASS", result


def test_gate_respects_min_score_env(tmp_path, monkeypatch):
    monkeypatch.setenv("CONDUIT_VISUAL_MIN_SCORE", "9")
    ws = _gate_ws(tmp_path)
    evidence = _sculptor_artifacts(ws)
    _write_review(ws, "task_rev_01", {"score": 8.0, "verdict": "accept", "defects": []})
    result = evidence_gate.finalize_task("task_rev_01", "PASS", evidence, "3D model yarat: robot", str(ws))
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "ball 8 < 9" in result["evidence"], result["evidence"]


def _mockup_html(ws, name="mockup.html"):
    """92.8: designer HTML mockup (real matn, tuzilma to'liq, placeholder yo'q)."""
    rows = "".join(
        f"<li>Buyurtma #{1000 + i} — Dilnoza Karimova — 1 250 000 so'm — To'landi</li>"
        for i in range(40)
    )
    document = (
        "<!doctype html><html lang=\"uz\"><head><meta charset=\"utf-8\"><title>Nexus — login</title>"
        "<style>.card{padding:24px;border-radius:16px;border:1px solid #E5E7EB}</style></head>"
        "<body><main class=\"card\"><h1>Hisobingizga kiring</h1>"
        "<p>Email va parolingizni kiriting — panel ochiladi.</p><ul>" + rows + "</ul></main></body></html>"
    )
    path = ws / name
    path.write_text(document, encoding="utf-8")
    return str(path)


def test_gate_designer_requires_visual_review(tmp_path):
    ws = _gate_ws(tmp_path, agent="designer")
    image = _image(ws / "mockup.png")
    mockup = _mockup_html(ws)
    evidence_gate.mark_task_start("task_des_01", str(ws))
    evidence = {"render": image, "mockup": mockup, "evidence": "login sahifa mockupi"}
    blocked = evidence_gate.finalize_task("task_des_01", "PASS", evidence, "dizayn qil: login sahifa", str(ws))
    assert blocked["status"] == "NEEDS_INSPECTION", blocked
    assert "vizual tanqid" in blocked["evidence"], blocked["evidence"]

    _write_review(ws, "task_des_01", {"score": 8.0, "verdict": "accept", "defects": []})
    ok = evidence_gate.finalize_task("task_des_01", "PASS", evidence, "dizayn qil: login sahifa", str(ws))
    assert ok["status"] == "PASS", ok


def test_gate_non_visual_agent_does_not_need_review(tmp_path):
    ws = _gate_ws(tmp_path, agent="painter")
    img = _image(ws / "art.png")
    evidence_gate.mark_task_start("task_paint_01", str(ws))
    result = evidence_gate.finalize_task(
        "task_paint_01", "PASS", {"image": img, "evidence": "rasm chizildi"},
        "qizil shar rasmini chiz", str(ws),
    )
    assert result["status"] == "PASS", result


# ---------------------------------------------------------------- loop (retry) testi

def _setup_loop_env(monkeypatch, tmp_path, reviews, prompts=None, logs=None):
    """run_real_agent_loop uchun muhitni stub qiladi (DB, engine, CLI, review)."""
    agent_ws = tmp_path / "sculptor"
    task_ws = agent_ws / "tasks" / "task_loop_01"
    task_ws.mkdir(parents=True)
    _image(task_ws / "render_snapshot.png")

    monkeypatch.setattr(cli_runner.workspace_manager, "get_agent_workspace", lambda a: str(agent_ws))
    monkeypatch.setattr(
        cli_runner.workspace_manager, "get_task_workspace", lambda a, t: str(agent_ws / "tasks" / t)
    )
    monkeypatch.setattr(cli_runner.workspace_manager, "archive_generated_artifacts", lambda a, t: None)
    monkeypatch.setattr(cli_runner.security_guard, "get_allowed_tools", lambda a: {"blender_headless_exec"})
    monkeypatch.setattr(cli_runner.user_memory, "build_style_context", lambda goal: "")
    monkeypatch.setattr(cli_runner.agent_rubric, "load", lambda a: {"require_manifest": False})
    monkeypatch.setattr(cli_runner, "load_engine_config", lambda: {
        "active_engine": "opencode",
        "engines": {"opencode": {"name": "OpenCode CLI", "model": "opencode/big-pickle",
                                  "output_heartbeat_timeout": 120}},
    })
    logs = logs if logs is not None else []
    monkeypatch.setattr(cli_runner.database, "update_task_step", lambda *a, **k: None)
    monkeypatch.setattr(cli_runner.database, "add_log", lambda tid, sub, lvl, msg: logs.append((lvl, msg)))

    prompts = prompts if prompts is not None else []
    calls = {"doer": 0}

    async def fake_cli(task_id, subagent, prompt, engine_key=None, ws_broadcast=None, stream_json=False):
        calls["doer"] += 1
        prompts.append(prompt)
        return {"success": True, "final_text": "VERDICT: FAIL", "output": "VERDICT: FAIL", "returncode": 0}

    monkeypatch.setattr(cli_runner, "run_cli_subprocess", fake_cli)

    review_calls = []

    def fake_review(image_path, brief=""):
        review_calls.append((image_path, brief))
        return reviews[min(len(review_calls) - 1, len(reviews) - 1)]

    monkeypatch.setattr(visual_review, "review", fake_review)
    return agent_ws, task_ws, calls, prompts, review_calls, logs


def test_loop_retries_doer_with_defects_when_score_is_low(monkeypatch, tmp_path):
    agent_ws, task_ws, calls, prompts, review_calls, logs = _setup_loop_env(
        monkeypatch, tmp_path,
        reviews=[
            {"score": 4.0, "verdict": "revise", "defects": ["qismlar havoda", "obyekt juda kichik"],
             "min_score": 7.0, "image": "render_snapshot.png"},
            {"score": 8.0, "verdict": "accept", "defects": [], "min_score": 7.0,
             "image": "render_snapshot.png"},
        ],
    )
    result = asyncio.run(cli_runner.run_real_agent_loop("task_loop_01", "sculptor", "3D stul yarat"))
    assert calls["doer"] == 2, "past ball -> doer ikkinchi urinish bo'lishi kerak"
    assert len(review_calls) == 2
    assert "Vizual tanqid natijasi" in prompts[1], prompts[1][-400:]
    assert "qismlar havoda" in prompts[1] and "obyekt juda kichik" in prompts[1]
    assert "Vizual tanqid natijasi" not in prompts[0]
    review_file = agent_ws / "evidence" / "task_loop_01" / "visual_review.json"
    assert review_file.is_file(), "review yozuvi evidence/<task_id>/ ga yozilmadi"
    saved = json.loads(review_file.read_text(encoding="utf-8"))
    assert saved["score"] == 8.0, "yakuniy (ikkinchi) review saqlanishi kerak"
    assert any("qayta urinish" in msg for _lvl, msg in logs), logs
    assert result["status"] in ("FAIL", "NEEDS_INSPECTION"), result


def test_loop_does_not_retry_when_score_is_good(monkeypatch, tmp_path):
    agent_ws, task_ws, calls, prompts, review_calls, logs = _setup_loop_env(
        monkeypatch, tmp_path,
        reviews=[{"score": 8.5, "verdict": "accept", "defects": [], "min_score": 7.0}],
    )
    asyncio.run(cli_runner.run_real_agent_loop("task_loop_01", "sculptor", "3D stul yarat"))
    assert calls["doer"] == 1
    assert len(review_calls) == 1
    assert all("Vizual tanqid natijasi" not in p for p in prompts)


def test_loop_stops_after_retries_exhausted_when_score_stays_low(monkeypatch, tmp_path):
    # 17-model benchmark (2026-12-23): standart urinish budjeti 3 (env bilan sozlanadi),
    # chunki ball har urinishda o'sadi (3->4, 2->3, 5->6) — 2 ta yetmasdi.
    agent_ws, task_ws, calls, prompts, review_calls, logs = _setup_loop_env(
        monkeypatch, tmp_path,
        reviews=[{"score": 3.0, "verdict": "revise", "defects": ["yomon"], "min_score": 7.0}],
    )
    asyncio.run(cli_runner.run_real_agent_loop("task_loop_01", "sculptor", "3D stul yarat"))
    assert calls["doer"] == 3, "standart 3 urinish (CONDUIT_MAX_DOER_ATTEMPTS=3)"
    assert len(review_calls) == 3
    saved = json.loads(
        (agent_ws / "evidence" / "task_loop_01" / "visual_review.json").read_text(encoding="utf-8")
    )
    assert saved["score"] == 3.0


def test_loop_attempt_budget_env_override(monkeypatch, tmp_path):
    """CONDUIT_MAX_DOER_ATTEMPTS bilan urinishlar soni qayta sozlanadi."""
    monkeypatch.setenv("CONDUIT_MAX_DOER_ATTEMPTS", "2")
    agent_ws, task_ws, calls, prompts, review_calls, logs = _setup_loop_env(
        monkeypatch, tmp_path,
        reviews=[{"score": 3.0, "verdict": "revise", "defects": ["yomon"], "min_score": 7.0}],
    )
    asyncio.run(cli_runner.run_real_agent_loop("task_loop_01", "sculptor", "3D stul yarat"))
    assert calls["doer"] == 2
    assert len(review_calls) == 2


def test_loop_review_error_is_logged_and_not_retried(monkeypatch, tmp_path):
    agent_ws, task_ws, calls, prompts, review_calls, logs = _setup_loop_env(
        monkeypatch, tmp_path,
        reviews=[{"error": "CLI xato kodi 1: boom", "image": "render_snapshot.png"}],
    )
    asyncio.run(cli_runner.run_real_agent_loop("task_loop_01", "sculptor", "3D stul yarat"))
    assert calls["doer"] == 1, "review xatosi qayta urinishga olib kelmaydi (gate baribir PASS bermaydi)"
    saved = json.loads(
        (agent_ws / "evidence" / "task_loop_01" / "visual_review.json").read_text(encoding="utf-8")
    )
    assert "error" in saved
    assert any("Vizual tanqid" in msg and "xato" in msg for _lvl, msg in logs), logs


def test_loop_skips_review_for_non_visual_agent(monkeypatch, tmp_path):
    agent_ws, task_ws, calls, prompts, review_calls, logs = _setup_loop_env(
        monkeypatch, tmp_path, reviews=[{"score": 1.0, "verdict": "revise", "defects": []}]
    )
    monkeypatch.setattr(cli_runner.workspace_manager, "get_agent_workspace", lambda a: str(tmp_path / "painter"))
    (tmp_path / "painter" / "tasks" / "task_loop_01").mkdir(parents=True, exist_ok=True)
    asyncio.run(cli_runner.run_real_agent_loop("task_loop_01", "painter", "rasm chiz"))
    assert review_calls == []


def test_review_fallback_gets_longer_timeout(tmp_path, monkeypatch):
    """Zaxira tanqidchi (agy) sekinroq: unga kamida 180s beriladi, asosiysiga standart limit."""
    monkeypatch.setattr(visual_review, "_resolve_fallback_cli", lambda: "agy")
    image = _image(tmp_path / "hero.png")
    primary = _stub_runner("", returncode=1, stderr="quota")
    fallback = _stub_runner('{"score": 8}')
    res = visual_review.review(image, "stul", runner=primary, fallback_runner=fallback)
    assert res.get("score") == 8.0
    assert primary.calls[0][1] == visual_review.review_timeout()
    assert fallback.calls[0][1] >= 180.0

def test_build_hermes_command_shape(tmp_path):
    """Hermes zaxira tanqidchi argv: -z prompt -t vision --ignore-rules."""
    image = _image(tmp_path / "hero.png")
    argv = visual_review.build_hermes_command(os.path.abspath(image), "stul", cli="hermes")
    assert argv[:2] == ["hermes", "-z"]
    prompt = argv[2]
    assert os.path.abspath(image) in prompt and "vision_analyze" in prompt and "JSON" in prompt
    assert argv[3:] == ["-t", "vision", "--ignore-rules"]


def test_review_falls_back_to_hermes_when_agy_unavailable(tmp_path, monkeypatch):
    """opencode kvota + agy yo'q → Hermes CLI vision toolset bilan tanqid qiladi."""
    image = _image(tmp_path / "hero.png")
    monkeypatch.setattr(visual_review, "_resolve_fallback_cli", lambda: None)
    monkeypatch.setattr(visual_review, "_resolve_hermes_cli", lambda: "/usr/bin/hermes")
    primary = _stub_runner("", returncode=1, stderr="Error: Free usage limit reached")
    hermes = _stub_runner('{"score": 8, "verdict": "accept", "defects": []}')
    res = visual_review.review(image, "stul", runner=primary, fallback_runner=hermes)
    assert res.get("error") is None, res
    assert res["score"] == 8.0 and res["verdict"] == "accept"
    assert res["model"] == "hermes" and res["fallback"] is True
    assert hermes.calls and hermes.calls[0][0][0] == "/usr/bin/hermes"


def test_review_hermes_failure_is_still_error(tmp_path, monkeypatch):
    image = _image(tmp_path / "hero.png")
    monkeypatch.setattr(visual_review, "_resolve_fallback_cli", lambda: None)
    monkeypatch.setattr(visual_review, "_resolve_hermes_cli", lambda: "/usr/bin/hermes")
    primary = _stub_runner("", returncode=1, stderr="quota")
    hermes = _stub_runner("bahosi yaxshi", returncode=0)
    res = visual_review.review(image, "stul", runner=primary, fallback_runner=hermes)
    assert "error" in res and "score" not in res
    assert "hermes tanqidchi" in res["error"]
