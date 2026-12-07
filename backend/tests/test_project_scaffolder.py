"""Scaffold generatori: real fayllar, sintaksis va traversal chegarasi."""
from __future__ import annotations

import json
import os
import py_compile
import sqlite3

import pytest

import security
from project_scaffolder import (
    BACKEND_FILES,
    FRONTEND_FILES,
    ROOT_FILES,
    write_minimal_project,
)


def _all_files() -> list[str]:
    return FRONTEND_FILES + BACKEND_FILES + ROOT_FILES


def test_writes_complete_file_set(tmp_path):
    project = tmp_path / "demo"
    manifest = write_minimal_project(str(project), "demo_app", {"frontend_spec": {}})

    for rel_path in _all_files():
        target = project / rel_path
        assert target.is_file(), f"Yetishmayotgan fayl: {rel_path}"

    assert manifest["status"] == "written_unverified"
    assert manifest["runtime_verified"] is False
    assert manifest["install_run"] is False
    assert manifest["file_count"] == len(_all_files())
    assert manifest["syntax_checked"]["syntax_ok"] is True
    assert (project / "SCAFFOLD_MANIFEST.json").is_file()

    # Sintaksis tekshiruvi loyiha papkasini iflos qilmasligi kerak.
    assert not list(project.rglob("__pycache__"))
    assert not list(project.rglob("*.pyc"))
    on_disk = {
        str(path.relative_to(project)).replace("\\", "/")
        for path in project.rglob("*")
        if path.is_file() and path.name != "SCAFFOLD_MANIFEST.json"
    }
    assert on_disk == set(_all_files())


def test_manifest_on_disk_matches_result(tmp_path):
    project = tmp_path / "demo"
    manifest = write_minimal_project(str(project), "demo_app")

    with open(project / "SCAFFOLD_MANIFEST.json", "r", encoding="utf-8") as handle:
        on_disk = json.load(handle)

    assert on_disk["status"] == manifest["status"]
    assert on_disk["runtime_verified"] is False
    assert on_disk["file_count"] == manifest["file_count"]


def test_generated_project_parses_and_runs(tmp_path):
    project = tmp_path / "demo"
    write_minimal_project(str(project), "demo_app")

    with open(project / "package.json", "r", encoding="utf-8") as handle:
        package = json.load(handle)
    assert package["name"] == "demo_app"

    with open(project / "tsconfig.json", "r", encoding="utf-8") as handle:
        tsconfig = json.load(handle)
    assert tsconfig["compilerOptions"]["strict"] is True

    py_compile.compile(str(project / "backend" / "main.py"), doraise=True)

    with open(project / "backend" / "schema.sql", "r", encoding="utf-8") as handle:
        schema = handle.read()
    with sqlite3.connect(":memory:") as conn:
        conn.executescript(schema)
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"users", "events"} <= tables


@pytest.mark.parametrize("bad_name", ["../evil", "C:/Windows", "a b", "", "x" * 65])
def test_rejects_unsafe_project_names(tmp_path, bad_name):
    with pytest.raises(ValueError):
        write_minimal_project(str(tmp_path / "demo"), bad_name)


def test_safe_join_rejects_traversal(tmp_path):
    base = str(tmp_path / "demo")
    os.makedirs(base, exist_ok=True)
    with pytest.raises(ValueError):
        security.safe_join(base, "..", "..", "config", "tokens")
    with pytest.raises(ValueError):
        security.safe_join(base, "C:/Windows/system32")


def test_no_real_secrets_in_generated_env(tmp_path):
    project = tmp_path / "demo"
    write_minimal_project(str(project), "demo_app")
    content = (project / ".env.example").read_text(encoding="utf-8")
    assert "API_BASE_URL=" in content
    assert "token" not in content.lower()
