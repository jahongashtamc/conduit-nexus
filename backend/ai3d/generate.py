"""Lokal AI 3D wrapper: Conduit -> ai3d venv (subprocess) -> GLB.

Shartnoma (docs/AI_3D_LOKAL.md):
  python generate.py --backend triposr --image in.png --out out.glb
  python generate.py --backend trellis --prompt "yog'och stul" --out out.glb
stdout: bitta JSON {"success": bool, ...}

Dry rejim (`AI3D_DRY=1` yoki `--dry`): GPU'siz ham ishlaydi — `model_gen` bilan
haqiqiy GLB yozadi; shu bilan Conduit zanjiri va testlar tekshiriladi.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

DEFAULTS = {
    "triposr": {"needs": "image", "script": "TripoSR/run.py"},
    "sf3d": {"needs": "image", "script": "stable-fast-3d/run.py"},
    "trellis": {"needs": "image", "script": "TRELLIS/example.py"},
}

TIMEOUT = int(os.environ.get("AI3D_TIMEOUT") or 300)
HOME = os.environ.get("AI3D_HOME") or os.path.expanduser("~/ai3d")
PYTHON = os.environ.get("AI3D_PYTHON") or sys.executable


def _fail(message: str) -> int:
    print(json.dumps({"success": False, "error": message}, ensure_ascii=False))
    return 1


def _dry(out_path: str, kind: str) -> int:
    import model_gen

    result = model_gen.build_model(kind, out_path)
    result.update({"backend": "dry", "dry": True})
    print(json.dumps(result, ensure_ascii=False))
    return 0


def _real(backend: str, image: str, prompt: str, out_path: str) -> int:
    spec = DEFAULTS[backend]
    script = os.path.join(HOME, spec["script"])
    if not os.path.isfile(script):
        return _fail(f"{backend}: skript topilmadi ({script}) — AI3D_HOME ni tekshiring")
    if spec["needs"] == "image" and not (image and os.path.isfile(image)):
        return _fail(f"{backend}: rasm kerak (--image)")

    out_dir = tempfile.mkdtemp(prefix="ai3d_")
    argv = [PYTHON, script]
    if image:
        argv.append(image)
    else:
        argv += ["--prompt", prompt]
    argv += ["--output-dir", out_dir]
    started = time.time()
    try:
        proc = subprocess.run(
            argv,
            cwd=os.path.dirname(script),
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        shutil.rmtree(out_dir, ignore_errors=True)
        return _fail(f"{backend}: {TIMEOUT}s ichida tugamadi")
    if proc.returncode != 0:
        shutil.rmtree(out_dir, ignore_errors=True)
        tail = (proc.stderr or proc.stdout or "")[-300:]
        return _fail(f"{backend}: xato kodi {proc.returncode}: {tail}")

    meshes = sorted(glob.glob(os.path.join(out_dir, "**", "*.glb"), recursive=True))
    if not meshes:
        shutil.rmtree(out_dir, ignore_errors=True)
        return _fail(f"{backend}: chiqishda .glb topilmadi")
    shutil.copyfile(meshes[0], out_path)
    size = os.path.getsize(out_path)
    shutil.rmtree(out_dir, ignore_errors=True)
    print(json.dumps({
        "success": True,
        "path": out_path,
        "bytes": size,
        "backend": backend,
        "seconds": round(time.time() - started, 2),
    }, ensure_ascii=False))
    return 0


def status() -> Dict[str, Any]:
    """Lokal AI 3D konfiguratsiyasi holati (nega 3D AI o'chiq/yoqilganini ko'rsatadi).

    GPU yo'q mashinada ham xavfsiz: hech narsa yuklamaydi, faqat env va fayl
    yo'llarini tekshiradi. `python backend/ai3d/generate.py --status`.
    """
    backends: Dict[str, Any] = {}
    for name, spec in DEFAULTS.items():
        script = os.path.join(HOME, spec["script"])
        backends[name] = {
            "script": script,
            "present": os.path.isfile(script),
            "needs": spec["needs"],
        }
    return {
        "home": HOME,
        "python": PYTHON,
        "timeout_seconds": TIMEOUT,
        "dry": (os.environ.get("AI3D_DRY") or "") == "1",
        "backend_env": (os.environ.get("AI3D_BACKEND") or "").strip(),
        "backends": backends,
        "any_present": any(item["present"] for item in backends.values()),
    }


def main() -> int:
    # Windows'da konsol cp1251 bo'lishi mumkin: JSON har doim UTF-8 bo'lib chiqsin.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError) as exc:
        print(f"[ai3d] stdout UTF-8 ga o'tkazilmadi: {exc}")
    parser = argparse.ArgumentParser(description="Lokal AI 3D -> GLB (Conduit)")
    parser.add_argument("--backend", default=os.environ.get("AI3D_BACKEND", ""))
    parser.add_argument("--image", default="")
    parser.add_argument("--prompt", default="")
    parser.add_argument("--out", default="")
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--kind", default="robot", help="dry rejimda shakl turi")
    parser.add_argument("--status", action="store_true", help="konfiguratsiya holatini JSON qilib chiqaradi")
    args = parser.parse_args()

    if args.status:
        print(json.dumps(status(), ensure_ascii=False))
        return 0
    if not args.out:
        return _fail("--out ko'rsatilmagan")

    backend = (args.backend or "").strip().lower()
    if not backend:
        return _fail("backend ko'rsatilmagan (AI3D_BACKEND yoki --backend)")
    dry = args.dry or os.environ.get("AI3D_DRY") == "1"
    if backend != "dry" and backend != "remote" and backend not in DEFAULTS:
        return _fail(f"noma'lum backend: {backend}. Mavjud: {', '.join(DEFAULTS)} (yoki 'dry', 'remote')")
    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    if dry or backend == "dry":
        return _dry(out_path, args.kind)
    if backend == "remote":
        # 81-bo'lim: ijara GPU serveri (HTTP). Lokal GPU talab qilinmaydi.
        import remote

        inner = (os.environ.get("AI3D_REMOTE_BACKEND") or "trellis").strip()
        try:
            result = remote.generate(inner, args.image, args.prompt, out_path)
        except Exception as exc:  # noqa: BLE001 - tashqi xizmat
            return _fail(f"remote: {type(exc).__name__}: {exc}")
        print(json.dumps(result, ensure_ascii=False))
        return 0
    return _real(backend, args.image, args.prompt, out_path)


if __name__ == "__main__":
    sys.exit(main())
