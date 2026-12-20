"""`scripts/accept_first_run.py` — 1-band qabul poligonining sof funksiyalari.

Skriptning o'zi `dist/Conduit Studio/Conduit Studio.exe` bilan jonli ishlaydi
(`python scripts/accept_first_run.py`). Bu yerda faqat tarmoqsiz, exesiz
tekshiriladigan qismlar: JSON ajratish, holat zaxirasi/qaytarish, xulosa.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "accept_first_run.py"


def _load():
    spec = importlib.util.spec_from_file_location("accept_first_run", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


accept_first_run = _load()


# --------------------------------------------------------------------------- #
# parse_last_json
# --------------------------------------------------------------------------- #
def test_parse_last_json_prefers_last_object_after_log_lines():
    text = (
        "Backend ko'tarilmoqda (:8000)...\n"
        "Backend tayyor.\n"
        '{"ok": false, "error": "birinchi urinish"}\n'
        "Frontend tayyor.\n"
        '{"ok": true, "token_created": true, "seconds": 12.5}\n'
    )
    parsed = accept_first_run.parse_last_json(text)
    assert parsed == {"ok": True, "token_created": True, "seconds": 12.5}


def test_parse_last_json_reads_pretty_multiline_print_config():
    payload = {
        "app_root": r"C:\dist\Conduit Studio",
        "frozen": True,
        "backend_port": 8000,
        "frontend_port": 3000,
        "node": r"C:\dist\Conduit Studio\node\node.exe",
    }
    parsed = accept_first_run.parse_last_json(json.dumps(payload, indent=2))
    assert parsed == payload


def test_parse_last_json_returns_none_without_json():
    assert accept_first_run.parse_last_json("faqat log qatorlari\nxato yo'q\n") is None
    assert accept_first_run.parse_last_json("") is None
    assert accept_first_run.parse_last_json("[1, 2, 3]") is None


# --------------------------------------------------------------------------- #
# state_paths / backup_state / restore_state
# --------------------------------------------------------------------------- #
def test_state_paths_cover_user_state_and_keep_staged_config(tmp_path):
    paths = {p.relative_to(tmp_path).as_posix() for p in accept_first_run.state_paths(tmp_path)}
    assert "config/api_token" in paths
    assert "config/engine_state.json" in paths
    assert "backend/conduit.db" in paths
    assert "backend/nexus.db" in paths
    assert "backend/user_memory.db" in paths
    assert "workspaces" in paths
    assert "logs" in paths
    # Staged konfig va tarixiy zaxira toza profilga kirmaydi.
    assert "config/engine.json" not in paths
    assert "config/empty_mcp.json" not in paths
    assert "backend/conduit.db.bak" not in paths


def test_backup_and_restore_roundtrip_keeps_config_and_drops_test_state(tmp_path):
    root = tmp_path / "app"
    (root / "config").mkdir(parents=True)
    (root / "backend").mkdir(parents=True)
    (root / "workspaces" / "task_1").mkdir(parents=True)
    (root / "logs").mkdir(parents=True)

    (root / "config" / "api_token").write_text("OLD-TOKEN\n", encoding="utf-8")
    (root / "config" / "engine.json").write_text('{"active": "opencode"}', encoding="utf-8")
    (root / "backend" / "conduit.db").write_bytes(b"ORIGINAL-DB")
    (root / "backend" / "conduit.db.bak").write_bytes(b"BAK")
    (root / "workspaces" / "task_1" / "render.png").write_bytes(b"PNG")
    (root / "logs" / "backend.log").write_text("eski log\n", encoding="utf-8")

    backup = tmp_path / "backup"
    moved = accept_first_run.backup_state(root, backup)

    assert "config/api_token" in moved
    assert "backend/conduit.db" in moved
    assert "workspaces" in moved
    assert "logs" in moved
    assert not (root / "config" / "api_token").exists()
    assert not (root / "workspaces").exists()
    # Staged konfig va .bak joyida qoladi.
    assert (root / "config" / "engine.json").is_file()
    assert (root / "backend" / "conduit.db.bak").read_bytes() == b"BAK"

    # Sinov (yangi profil) holati.
    (root / "config" / "api_token").write_text("NEW-TOKEN-TEST\n", encoding="utf-8")
    (root / "backend" / "conduit.db").write_bytes(b"TEST-DB")
    (root / "workspaces" / "task_2").mkdir(parents=True)
    (root / "workspaces" / "task_2" / "x.txt").write_text("yangi", encoding="utf-8")

    restored = accept_first_run.restore_state(root, backup)

    assert "config/api_token" in restored
    assert (root / "config" / "api_token").read_text(encoding="utf-8") == "OLD-TOKEN\n"
    assert (root / "backend" / "conduit.db").read_bytes() == b"ORIGINAL-DB"
    assert (root / "workspaces" / "task_1" / "render.png").read_bytes() == b"PNG"
    assert (root / "logs" / "backend.log").read_text(encoding="utf-8") == "eski log\n"
    # Sinovdan qolgan yangi artefakt yo'q.
    assert not (root / "workspaces" / "task_2").exists()
    assert (root / "config" / "engine.json").read_text(encoding="utf-8") == '{"active": "opencode"}'


def test_restore_state_without_backup_only_clears_test_state(tmp_path):
    root = tmp_path / "app"
    (root / "config").mkdir(parents=True)
    (root / "backend").mkdir(parents=True)
    (root / "config" / "api_token").write_text("NEW\n", encoding="utf-8")
    (root / "config" / "engine.json").write_text("{}", encoding="utf-8")
    (root / "backend" / "conduit.db").write_bytes(b"NEW-DB")

    backup = tmp_path / "empty-backup"
    backup.mkdir()
    restored = accept_first_run.restore_state(root, backup)

    assert restored == []
    assert not (root / "config" / "api_token").exists()
    assert not (root / "backend" / "conduit.db").exists()
    assert (root / "config" / "engine.json").is_file()


# --------------------------------------------------------------------------- #
# summarize
# --------------------------------------------------------------------------- #
def test_summarize_ok_only_when_every_step_passed():
    steps = {
        "check": {"ok": True},
        "task": {"ok": True, "status": "PASS"},
    }
    assert accept_first_run.summarize(steps) == {"ok": True, "failed": []}


def test_summarize_lists_failed_and_handles_empty():
    steps = {
        "check": {"ok": True},
        "task": {"ok": False, "status": "FAIL"},
        "weird": "dict emas",
    }
    result = accept_first_run.summarize(steps)
    assert result["ok"] is False
    assert result["failed"] == ["task", "weird"]

    empty = accept_first_run.summarize({})
    assert empty["ok"] is False
    assert empty["failed"] == []


# --------------------------------------------------------------------------- #
# skript shartnomasi
# --------------------------------------------------------------------------- #
def test_script_help_runs_without_side_effects():
    import subprocess
    import sys

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert proc.returncode == 0
    assert "--guards-only" in proc.stdout
    assert "--report" in proc.stdout


def test_script_never_prints_token_value():
    source = SCRIPT.read_text(encoding="utf-8")
    # Token faqat fayldan o'qiladi va sarlavhaga uzatiladi — chop etilmaydi.
    assert 'print(token' not in source
    assert "log(token" not in source


@pytest.mark.parametrize("phrase", ["Nexus backend emas", "Nexus frontend emas"])
def test_guard_messages_are_the_launcher_contract(phrase):
    """Guardlar kutadigan matn `serve.py` ning haqiqiy xato matni bilan bir xil."""
    serve_source = (ROOT / "serve.py").read_text(encoding="utf-8")
    assert phrase in serve_source
