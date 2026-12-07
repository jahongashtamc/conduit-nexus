"""tools_stub.py qidiruv regressiyasi.

Nima uchun: 9.1 da workspace'lar `workspaces/<agent>/tasks/<task_id>/` ga
ko'chirilganda stub `..\\..\\backend\\tools.py` ni hisoblab xato yo'l oldi va
real vazifa 600s da BLOCKED bo'ldi (task_fc85212a). Stub endi yuqoriga qarab
qidiradi va `CONDUIT_PROJECT_ROOT` ni birinchi tekshiradi.
"""
import os
import shutil
import subprocess
import sys

import pytest

STUB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools_stub.py")


def _run(stub_dir, expected_root, monkeypatch):
    proc = subprocess.run(
        [sys.executable, "tools.py"],
        cwd=str(stub_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        env={
            **os.environ,
            "CONDUIT_PROJECT_ROOT": str(expected_root) if expected_root else "",
            "PYTHONIOENCODING": "utf-8",
        },
    )
    return proc


@pytest.fixture
def fake_repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "backend").mkdir(parents=True)
    (repo / "backend" / "tools.py").write_text(
        "import sys\nprint('MASTER_OK', *sys.argv[1:])\n", encoding="utf-8"
    )
    return repo


def test_stub_finds_master_two_levels_up(fake_repo, monkeypatch):
    ws = fake_repo / "workspaces" / "painter"
    ws.mkdir(parents=True)
    shutil.copyfile(STUB_PATH, ws / "tools.py")

    proc = _run(ws, "", monkeypatch)
    assert proc.returncode == 0, proc.stderr
    assert "MASTER_OK" in proc.stdout


def test_stub_finds_master_from_task_workspace(fake_repo, monkeypatch):
    """Vazifa papkasi 2 pog'ona chuqurroq — aynan shu holat 9.1 da buzilgan edi."""
    task_dir = fake_repo / "workspaces" / "painter" / "tasks" / "task_abc123"
    task_dir.mkdir(parents=True)
    shutil.copyfile(STUB_PATH, task_dir / "tools.py")

    proc = _run(task_dir, "", monkeypatch)
    assert proc.returncode == 0, proc.stderr
    assert "MASTER_OK" in proc.stdout


def test_stub_uses_project_root_env_first(fake_repo, tmp_path, monkeypatch):
    """Env berilgan bo'lsa, stub chuqurlikdan qat'i nazar o'sha ildizni ishlatadi."""
    elsewhere = tmp_path / "detached"
    elsewhere.mkdir()
    shutil.copyfile(STUB_PATH, elsewhere / "tools.py")

    proc = _run(elsewhere, fake_repo, monkeypatch)
    assert proc.returncode == 0, proc.stderr
    assert "MASTER_OK" in proc.stdout


def test_stub_reports_stub_path_when_master_missing(tmp_path, monkeypatch):
    lonely = tmp_path / "nowhere"
    lonely.mkdir()
    shutil.copyfile(STUB_PATH, lonely / "tools.py")

    proc = _run(lonely, "", monkeypatch)
    assert proc.returncode != 0
    assert "master tools.py topilmadi" in proc.stderr
    assert str(lonely) in proc.stderr
