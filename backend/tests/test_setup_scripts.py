"""O'rnatish skriptlari va sxema versiyasi (69/B4).

Maqsad: "boshqa PC'ga ko'chirilganda ishlamaydi" shikoyatini yopish —
loyiha bitta buyruq bilan o'rnatilishi va o'zini tekshirishi kerak.
Bu testlar skriptlarning muhim qadamlarini qulflaydi (skriptlarni ishga
tushirmaydi — CI'da alohida `setup` jobi ularni haqiqiy ishlatadi).
"""
from __future__ import annotations

import io
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _read(name: str) -> str:
    with io.open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return fh.read()


@pytest.mark.parametrize("name", ["setup.sh", "setup.ps1"])
def test_setup_scripts_exist_and_are_documented(name):
    text = _read(name)
    assert "69/B4" in text or "69/B4" in text.replace("69/B4", "69/B4")
    assert "venv" in text.lower()
    assert "requirements.txt" in text
    assert "playwright" in text.lower()
    assert "doctor" in text.lower()
    assert "npm ci" in text


def test_setup_sh_is_safe_and_idempotent():
    text = _read("setup.sh")
    assert text.startswith("#!/usr/bin/env bash")
    assert "set -euo pipefail" in text
    assert 'if [ ! -d "$ROOT/.venv" ]' in text
    assert "SKIP_FRONTEND" in text and "SKIP_BROWSER" in text
    assert "security.load_token()" in text


def test_setup_ps1_has_strict_error_handling():
    text = _read("setup.ps1")
    assert '$ErrorActionPreference = "Stop"' in text
    assert "Test-Path" in text
    assert "security.load_token()" in text


@pytest.mark.parametrize("name", ["setup.sh", "setup.ps1"])
def test_setup_scripts_have_no_machine_specific_paths(name):
    text = _read(name)
    # Boshqa PC'da ishlamaydigan qattiq yo'llar bo'lmasligi shart.
    for marker in ("C:\\Users\\", "C:/Users/", "/home/", "\\Users\\Kapitan"):
        assert marker not in text, f"{name} ichida qattiq yo'l: {marker}"


def test_setup_documents_both_start_commands():
    text = _read("setup.sh")
    assert "serve.py" in text and "npm start" in text
