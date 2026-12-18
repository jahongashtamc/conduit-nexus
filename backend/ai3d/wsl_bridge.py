"""Windows -> WSL ko'prigi: AI 3D modelini Linux venvda ishga tushirish (89.2).

Nega kerak: GPU bor, lekin Windows'da MSVC/CUDA kompilyatori yo'q; WSL2 ichida esa
GPU (`nvidia-smi`) ko'rinadi va `pip` bilan tayyor CUDA wheel'lar o'rnatiladi.
Conduit Windows Python'da ishlaydi, shuning uchun bu modul `wsl.exe` ni chaqiradi,
Windows yo'llarini `/mnt/c/...` ga o'giradi va natija GLB ni qaytarib oladi.

Env (Conduit tomonida):
  AI3D_WSL_DISTRO   WSL distro nomi (default: birinchi running distro)
  AI3D_WSL_PYTHON   WSL ichidagi python yo'li (default: ~/ai3d-venv/bin/python)
  AI3D_WSL_SCRIPT   WSL ichidagi skript (default: ~/ai3d/TripoSR/run.py)
  AI3D_WSL_ARGS     skriptga qo'shimcha argumentlar (default: --model-save-format glb)
  AI3D_WSL_TIMEOUT  umumiy kutish, sekund (default 600)

Backendlar (92.12): `triposr` (89.2, yuqoridagi env override'lari bilan) va
`hunyuan` (Hunyuan3D-2mini shape-only, o'z venv'i va repo ichidagi
`hunyuan_run.py` skripti bilan). Nom `AI3D_WSL_BACKEND` orqali beriladi.
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from typing import Any, Dict, List, Optional

DEFAULT_DISTRO = os.environ.get("AI3D_WSL_DISTRO") or ""
DEFAULT_PYTHON = os.environ.get("AI3D_WSL_PYTHON") or "~/ai3d-venv/bin/python"
DEFAULT_SCRIPT = os.environ.get("AI3D_WSL_SCRIPT") or "~/ai3d/TripoSR/run.py"
# TripoSR standart holatda `mesh.obj` yozadi; Conduit zanjiri faqat GLB qabul qiladi.
_ARGS_ENV = os.environ.get("AI3D_WSL_ARGS")
DEFAULT_ARGS: str = _ARGS_ENV if _ARGS_ENV is not None else "--model-save-format glb"
TIMEOUT = int(os.environ.get("AI3D_WSL_TIMEOUT") or 600)

_DRIVE_RE = re.compile(r"^([A-Za-z]):[\\/](.*)$")


def to_wsl_path(path: str) -> str:
    """`C:\\a\\b` -> `/mnt/c/a/b`; allaqachon POSIX bo'lsa tegilmaydi."""
    if not path:
        return path
    value = path.replace("\\", "/")
    match = _DRIVE_RE.match(value)
    if match:
        drive, rest = match.group(1).lower(), match.group(2)
        return f"/mnt/{drive}/{rest}"
    return value


def _shell_path(value: str) -> str:
    """Bo'shliqli yo'lni qo'shtirnoqqa oladi; `~` li yo'l ochiq qoladi (tilde kengayishi uchun)."""
    if " " in value and not value.startswith("~"):
        return f"'{value}'"
    return value


#: Repo ichidagi WSL skriptlari (WSL ham repo yo'lini `/mnt/c/...` orqali ko'radi).
HUNYUAN_SCRIPT = to_wsl_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hunyuan_run.py"))

#: 92.12: backend nomi -> WSL ichidagi python/skript/argumentlar.
#: `triposr` uchun qiymatlar modul darajasidagi DEFAULT_* (env override) dan olinadi.
WSL_BACKENDS: Dict[str, Dict[str, str]] = {
    "triposr": {"python": DEFAULT_PYTHON, "script": DEFAULT_SCRIPT, "args": DEFAULT_ARGS},
    "hunyuan": {
        "python": "~/ai3d-hunyuan-venv/bin/python",
        "script": HUNYUAN_SCRIPT,
        # 92.12 o'lchovi: turbo 5 qadam + FlashVDM topk dekoder (octree 256, chunks 20000).
        "args": "--steps 5 --octree 256 --chunks 20000 --flashvdm",
    },
}


def backend_spec(backend: str) -> Dict[str, str]:
    """Backend nomi -> {python, script, args}. Noma'lum nom -> `RuntimeError` (jim triposr emas)."""
    name = (backend or "triposr").strip().lower()
    if name == "triposr":
        # env override'lari (89.2 shartnomasi) chaqiruv paytida o'qiladi.
        return {"python": DEFAULT_PYTHON, "script": DEFAULT_SCRIPT, "args": DEFAULT_ARGS}
    spec = WSL_BACKENDS.get(name)
    if spec is None:
        raise RuntimeError(f"wsl: noma'lum backend '{name}'. Mavjud: {', '.join(WSL_BACKENDS)}")
    return dict(spec)


def _wsl_exe() -> str:
    found = shutil.which("wsl") or shutil.which("wsl.exe")
    if not found:
        raise RuntimeError("wsl.exe topilmadi — WSL o'rnatilmagan")
    return found


def _base_command(distro: str = "") -> List[str]:
    command = [_wsl_exe()]
    if distro:
        command += ["-d", distro]
    return command + ["--"]


def build_command(wsl_image: str, wsl_out: str, distro: str = "", backend: str = "triposr") -> List[str]:
    """WSL ichida bajariladigan buyruq (test uchun ajratilgan, subprocess chaqirmaydi)."""
    spec = backend_spec(backend)
    extra = f" {spec['args']}" if spec["args"].strip() else ""
    script = _shell_path(spec["script"])
    return _base_command(distro) + [
        "bash", "-lc",
        f"{spec['python']} {script} '{wsl_image}' --output-dir '{wsl_out}'{extra}",
    ]


def _probe_script() -> str:
    """Barcha backendlar uchun python/skript borligini tekshiruvchi bash qatori."""
    parts: List[str] = []
    for name, spec in WSL_BACKENDS.items():
        parts.append(f"test -x {spec['python']} && echo python_ok_{name}")
        parts.append(f"test -f {_shell_path(spec['script'])} && echo script_ok_{name}")
    return "; ".join(parts)


def status() -> Dict[str, Any]:
    """WSL va GPU ko'rinishini tekshiradi (subprocess, 20 s)."""
    info: Dict[str, Any] = {
        "wsl_available": False,
        "distro": DEFAULT_DISTRO or None,
        "python": DEFAULT_PYTHON,
        "script": DEFAULT_SCRIPT,
        "args": DEFAULT_ARGS,
        "timeout_seconds": TIMEOUT,
        "gpu": "",
        "error": "",
        "backends": {},
    }
    try:
        gpu = subprocess.run(
            _base_command(DEFAULT_DISTRO) + ["nvidia-smi", "-L"],
            capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace",
        )
        info["gpu"] = (gpu.stdout or "").strip().splitlines()[0] if gpu.stdout.strip() else ""
        info["wsl_available"] = bool(info["gpu"])
        probe = subprocess.run(
            _base_command(DEFAULT_DISTRO) + ["bash", "-lc", _probe_script()],
            capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace",
        )
        out = probe.stdout or ""
        for name, spec in WSL_BACKENDS.items():
            info["backends"][name] = {
                "python": spec["python"],
                "script": spec["script"],
                "python_present": f"python_ok_{name}" in out,
                "script_present": f"script_ok_{name}" in out,
            }
        info["python_present"] = info["backends"]["triposr"]["python_present"]
        info["script_present"] = info["backends"]["triposr"]["script_present"]
    except subprocess.TimeoutExpired:
        info["error"] = "WSL javob bermadi (20s)"
    except OSError as exc:
        info["error"] = str(exc)
    return info


def generate(backend: str, image: str, prompt: str, out_path: str) -> Dict[str, Any]:
    """WSL ichida AI 3D skriptini ishga tushiradi va GLB ni `out_path` ga ko'chiradi.

    Skript shartnomasi: `python <script> <image> --output-dir <dir>` (GLB yozadi).
    `prompt` ishlatilmaydi (bu backendlar faqat rasm oladi) — API bir xil qolishi uchun.
    """
    if not image or not os.path.isfile(image):
        raise RuntimeError(f"wsl:{backend}: rasm kerak (--image)")
    if not out_path.lower().endswith(".glb"):
        raise RuntimeError("wsl: chiqish .glb bo'lishi shart")
    spec = backend_spec(backend)  # noma'lum nom shu yerda yiqiladi (jim triposr emas)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    started = time.time()
    workdir = tempfile.mkdtemp(prefix="ai3d_wsl_")
    wsl_out = to_wsl_path(workdir)
    wsl_image = to_wsl_path(os.path.abspath(image))
    command = build_command(wsl_image, wsl_out, DEFAULT_DISTRO, backend=backend)
    try:
        proc = subprocess.run(
            command, capture_output=True, text=True, timeout=TIMEOUT,
            encoding="utf-8", errors="replace",
        )
    except subprocess.TimeoutExpired as exc:
        shutil.rmtree(workdir, ignore_errors=True)
        raise RuntimeError(f"wsl:{backend}: {TIMEOUT}s ichida tugamadi") from exc
    meshes = sorted(glob.glob(os.path.join(workdir, "**", "*.glb"), recursive=True))
    if proc.returncode != 0 or not meshes:
        tail = ((proc.stderr or "") + (proc.stdout or "")).strip()[-400:]
        shutil.rmtree(workdir, ignore_errors=True)
        if proc.returncode != 0:
            raise RuntimeError(f"wsl:{backend}: xato kodi {proc.returncode}: {tail}")
        raise RuntimeError(
            f"wsl:{backend}: chiqishda .glb topilmadi "
            f"(skript {spec['args'] or 'argumentsiz'} bilan yozgan bo'lishi kerak): {tail}"
        )
    source = meshes[0]
    shutil.copyfile(source, out_path)
    size = os.path.getsize(out_path)
    shutil.rmtree(workdir, ignore_errors=True)
    return {
        "success": True,
        "path": out_path,
        "bytes": size,
        "backend": f"wsl:{backend}",
        "seconds": round(time.time() - started, 2),
    }
