"""A1 (wave 88): repo-guard — test paytida repo fayllari o'zgarmasligi.

Guard `conftest.py` da: sessiya boshida `git status --porcelain` + `git diff --numstat`
barmoq izi olinadi, oxirida farq bo'lsa sessiya `exit=1` bilan yopiladi.
Bu fayl faqat yordamchi funksiyalarni tekshiradi (mutatsiya sinovi README'da).
"""

from __future__ import annotations

import importlib.util
import pathlib
import subprocess

CONFTEST = pathlib.Path(__file__).resolve().parent / "conftest.py"


def _conftest():
    spec = importlib.util.spec_from_file_location("nexus_conftest_under_test", CONFTEST)
    if spec is None or spec.loader is None:
        raise RuntimeError("conftest yuklanmadi")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_snapshot_diff_detects_new_changes():
    conf = _conftest()
    before = ["status:--porcelain: M backend/main.py"]
    after = before + ["status:--porcelain:?? backend/static/sites/probe.txt"]
    assert conf._snapshot_diff(before, after) == ["status:--porcelain:?? backend/static/sites/probe.txt"]


def test_snapshot_diff_ignores_pre_existing_dirt():
    """Sessiya boshida iflos repo bo'lsa ham, guard faqat YANGI o'zgarishni ko'rsatadi."""
    conf = _conftest()
    dirty = ["status:--porcelain: M README.md", "diff:--numstat:3\t1\tREADME.md"]
    assert conf._snapshot_diff(dirty, list(dirty)) == []


def test_snapshot_diff_ignores_removals():
    conf = _conftest()
    assert conf._snapshot_diff(["a", "b"], ["a"]) == []


def test_git_fingerprint_is_available_in_repo():
    conf = _conftest()
    fingerprint = conf._git_fingerprint()
    # Git bo'lmasa bo'sh ro'yxat — test muhitida git bor.
    assert fingerprint, "git fingerprint bo'sh: guard ishlamaydi"
    assert any(row.startswith("status:--porcelain:") for row in fingerprint)
    assert any(row.startswith("diff:--numstat:") for row in fingerprint)
    assert any(row.startswith("tree:backend/static/sites:") for row in fingerprint)


def test_git_fingerprint_sentinels_on_clean_repo(tmp_path, monkeypatch):
    """Toza daraxtda ham status/diff bo'limlari sentinel bilan qaytadi (CI regressiyasi).

    CI toza checkout'da `git status --porcelain` bo'sh bo'ladi; guard baribir bo'lim
    qatorini berishi shart, aks holda sessiya-boshi/oxiri diff'i ko'r bo'lib qoladi.
    """
    repo = tmp_path / "clean"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(
        ["git", "-c", "user.email=test@example.com", "-c", "user.name=test", "commit",
         "--allow-empty", "-q", "-m", "init"],
        cwd=repo, check=True,
    )

    conf = _conftest()
    monkeypatch.setattr(conf, "_REPO_ROOT", repo)
    fingerprint = conf._git_fingerprint()

    assert "status:--porcelain:<clean>" in fingerprint
    assert "diff:--numstat:<clean>" in fingerprint
    assert not any(row.startswith("error:git:") for row in fingerprint)


def test_tree_digest_catches_content_change(tmp_path, monkeypatch):
    """Git stat-keshiga bog'lanmaydigan digest: mazmun o'zgarsa — barmoq izi o'zgaradi."""
    conf = _conftest()
    base = tmp_path / "sites"
    base.mkdir()
    (base / "a.css").write_text("v1", encoding="utf-8")
    monkeypatch.setattr(conf, "_REPO_ROOT", tmp_path)
    first = conf._tree_digest(("sites",))
    (base / "a.css").write_text("v2", encoding="utf-8")
    second = conf._tree_digest(("sites",))
    assert first and first[0].startswith("tree:sites:")
    assert first != second


def test_hooks_are_registered():
    conf = _conftest()
    assert callable(conf.pytest_sessionstart)
    assert callable(conf.pytest_sessionfinish)
