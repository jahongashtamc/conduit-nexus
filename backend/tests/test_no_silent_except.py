"""Jim yutiladigan xatolar qaytib kelmasligi uchun doimiy eshik.

Ishlab chiqarish kodi (tests/ va __pycache__ bundan mustasno) tekshiriladi.
"""

import ast
import glob
import logging
import os

import main  # noqa: E402  (import qilganda logging sozlanadi)

BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ROOT = os.path.dirname(BACKEND)
SKIP_DIRS = {"tests", "__pycache__", "node_modules", "static"}


def _production_files():
    """backend/ + ildizdagi ishlab chiqarish fayllari (serve.py, scripts/*.py)."""
    for dirpath, dirnames, filenames in os.walk(BACKEND):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for filename in filenames:
            if filename.endswith(".py"):
                yield os.path.join(dirpath, filename)
    for name in ("serve.py", "resume.py"):
        path = os.path.join(ROOT, name)
        if os.path.isfile(path):
            yield path
    for path in sorted(glob.glob(os.path.join(ROOT, "scripts", "*.py"))):
        yield path


def test_no_silent_except_in_production_code():
    offenders = []
    checked = 0
    for path in _production_files():
        checked += 1
        source = open(path, encoding="utf-8", errors="replace").read()
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.ExceptHandler)
                and len(node.body) == 1
                and isinstance(node.body[0], ast.Pass)
            ):
                rel = os.path.relpath(path, ROOT).replace("\\", "/")
                offenders.append(f"{rel}:{node.lineno}")
    assert checked > 30, f"juda kam fayl tekshirildi: {checked} — yo'l noto'g'ri"
    assert not offenders, "Jim yutilgan xatolar: " + ", ".join(offenders)


def test_studio_loggers_are_visible_at_debug_level():
    for name in ("nexus", "conduit"):
        logger = logging.getLogger(name)
        assert logger.level == logging.DEBUG
        assert logger.handlers, f"{name} loggerida handler yo'q — xatolar yana jim qoladi"
        assert logger.propagate is False


def test_supervisor_and_scripts_are_in_scope():
    """A5 regressiyasi: serve.py va scripts/ qamrovdan tushmasin."""
    names = {os.path.basename(path) for path in _production_files()}
    assert "serve.py" in names
    assert "build_app.py" in names
