# -*- mode: python ; coding: utf-8 -*-
"""Nexus Studio — PyInstaller (onedir) spetsifikatsiyasi.

Bu spec faqat **Python tomonini** paketlaydi: launcher (`serve.py`) va backend
uchun uchinchi tomon paketlari. Ilova fayllari (`backend/`, `frontend/`,
`node/`, `subagents/`, `agents.json` ...) `scripts/build_app.py` tomonidan
`dist/Conduit Studio/` ichiga ko'chiriladi — shuning uchun ular o'qiladigan
manba bo'lib qoladi (backend `__file__` bo'yicha ildizni topadi).

Muhim: `serve.py` ichidagi `importlib.import_module("main")` statik tahlilga
tushmaydi, shuning uchun `pathex` ga `backend/` qo'shiladi va `main` moduli
`hiddenimports` ga qo'lda kiritiladi — u orqali butun backend grafi
(fastapi, pydantic, httpx, psutil, PIL ...) yig'iladi.
"""

import os

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

BACKEND_DIR = os.path.join(SPECPATH, "backend")

# pywinpty PTY uchun binar fayllar: `_winpty` pyd yonida winpty-agent.exe va
# OpenConsole.exe bo'lmasa `_winpty.PTY()` "agent executable does not exist"
# beradi -> frozen ilovada terminal "PTY ochilmadi." (dist tekshiruvi, 2026-12-19).
# collect_submodules faqat .py modullarni oladi; exe/dll'larni hooklar topmaydi.
WINPTY_DATAS = collect_data_files("winpty")


def _submodules(packages):
    """Mavjud paketlarning dinamik import qilinadigan submodullari."""
    names = []
    for package in packages:
        try:
            names.extend(collect_submodules(package))
        except Exception:  # paket o'rnatilmagan bo'lsa — o'tkazib yuboramiz
            pass
    return names


hiddenimports = [
    # Backendning kirish moduli (dinamik import) — grafi shu yerdan ochiladi.
    "main",
    "database",
    # `Conduit Studio.exe --cli ...` (serve.py::run_cli) — dist/bin/conduit.bat
    # shu rejimga keladi; conduit.py stdlib + HTTP API, PYZ ichida yashaydi.
    "conduit",
    "uvicorn.logging",
    "uvicorn.loops.auto",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.protocols.websockets.websockets_impl",
    "uvicorn.lifespan.on",
    "uvicorn.lifespan.off",
]
hiddenimports += _submodules(
    [
        "webview",
        "onnxruntime",
        "playwright",
        "mcp",
        "multipart",
        "winpty",
        "websockets",
        "httpx",
    ]
)

a = Analysis(
    ["serve.py"],
    pathex=[BACKEND_DIR, SPECPATH],
    binaries=[],
    datas=WINPTY_DATAS,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "pytest",
        "_pytest",
        "matplotlib",
        "pandas",
        "IPython",
        "notebook",
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Conduit Studio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,  # antivirus windowed bootloaderni o'chiradi — konsol yashiriladi
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=["conduit.ico"],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Conduit Studio",
)
