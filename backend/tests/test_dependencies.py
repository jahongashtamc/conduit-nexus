"""Bog'liqlik nazorati: `requirements.txt` haqiqatan import bo'ladimi (86.3).

Nima uchun: `python-multipart` lokal o'rnatilgan, lekin requirements'da yo'q edi —
CI'da `/api/inputs` 500 bo'lardi. Bu sinf (mcp, onnxruntime ham bir marta shunday
qolgan) qaytmasligi uchun har paket import qilib ko'riladi.
"""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
REQUIREMENTS = BACKEND / "requirements.txt"

# Tarqatish nomi -> import nomi (faqat farq qiladiganlar).
IMPORT_NAMES = {
    "python-multipart": "multipart",
    "pywinpty": "winpty",
    "pillow": "PIL",
    "pytest-timeout": "pytest_timeout",
    "beautifulsoup4": "bs4",
    "pyyaml": "yaml",
    "opencv-python": "cv2",
}


def _marker_relevant(marker: str) -> bool:
    """Oddiy marker tekshiruvi: `sys_platform == "win32"` kabi qatorlar."""
    marker = marker.strip().lower()
    if not marker:
        return True
    if "win32" in marker:
        return os.name == "nt"
    if "linux" in marker or "darwin" in marker:
        return os.name != "nt"
    return True


def requirement_names() -> list[str]:
    names: list[str] = []
    for raw in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        spec, _, marker = line.partition(";")
        if not _marker_relevant(marker):
            continue
        name = spec.split("==")[0].split(">=")[0].split("~=")[0].split("<")[0].strip()
        if name:
            names.append(name)
    return names


def test_requirements_file_is_parsed():
    names = requirement_names()
    assert len(names) >= 10, f"requirements juda qisqa: {names}"
    assert "fastapi" in names and "uvicorn" in names
    # 62.2: `/api/inputs` multipart parserisiz CI'da yiqiladi.
    assert "python-multipart" in names


def test_all_requirements_are_importable():
    missing: list[str] = []
    for name in requirement_names():
        module = IMPORT_NAMES.get(name.lower(), name.replace("-", "_"))
        try:
            importlib.import_module(module)
        except ImportError as exc:
            missing.append(f"{name} (import {module}): {exc}")
    assert not missing, "O'rnatilmagan bog'liqliklar: " + "; ".join(missing)


def test_core_backend_modules_import():
    """Asosiy yo'llar (API, omborlar, darvoza) importda hech narsaga tayanmaydi."""
    if str(BACKEND) not in sys.path:
        sys.path.insert(0, str(BACKEND))
    for module in (
        "database",
        "security",
        "inputs_store",
        "models_store",
        "site_store",
        "site_builder",
        "agent_rubric",
        "evidence_gate",
    ):
        importlib.import_module(module)


def test_api_routes_are_registered():
    """`/api/inputs` va `/api/models` haqiqatan routerda (import vaqtida qo'shiladi)."""
    if str(BACKEND) not in sys.path:
        sys.path.insert(0, str(BACKEND))
    main = importlib.import_module("main")
    paths = {getattr(route, "path", "") for route in main.app.routes}
    for expected in ("/api/inputs", "/api/models", "/api/models/file", "/api/health"):
        assert expected in paths, f"route yo'q: {expected}"
