"""A2: `scripts/release.py` — darvoza qadamlarining shartnomasi (statik test)."""

from __future__ import annotations

import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "scripts", "release.py")


def _source() -> str:
    with open(SCRIPT, encoding="utf-8") as handle:
        return handle.read()


def test_release_script_runs_the_required_gates():
    source = _source()
    for needle in (
        '"-m", "pytest"',
        '"tsc", "--noEmit"',
        '"next", "lint"',
        '"scripts/build_app.py"',
        '"verify", "--json"',
    ):
        assert needle in source, f"release.py da qadam yo'q: {needle}"


def test_release_script_writes_machine_report():
    source = _source()
    assert "release-report.json" in source
    assert '"ok": ok' in source
    assert "return 0 if ok else 1" in source


def test_release_script_has_skip_flags():
    source = _source()
    for flag in ("--skip-tests", "--skip-dist", "--skip-gate"):
        assert flag in source, f"bayroq yo'q: {flag}"


def test_release_script_uses_venv_python():
    source = _source()
    assert ".venv" in source and "Scripts" in source
