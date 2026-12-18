"""89.2c: haqiqiy rasm -> GLB (WSL + GPU + TripoSR) — ixtiyoriy, sekin test.

Oddiy to'plamda o'tkazib yuboriladi: GPU, WSL va ~60s vaqt talab qiladi.
Qo'lda yugurish:

    AI3D_GPU_TEST=1 AI3D_GPU_IMAGE=<rasm yo'li> \
        pytest backend/tests/test_ai3d_wsl_gpu.py -q

O'lchangan (2026-12-16, GTX 1080 Ti): 84 160 uchburchak, 1 684 192 B, 61.06s.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

from ai3d import mesh_qc  # noqa: E402

pytestmark = pytest.mark.skipif(
    os.environ.get("AI3D_GPU_TEST") != "1" or not os.environ.get("AI3D_GPU_IMAGE"),
    reason="AI3D_GPU_TEST=1 va AI3D_GPU_IMAGE kerak (haqiqiy GPU inference, ~60s)",
)


def test_real_image_to_glb_on_gpu(tmp_path):
    """Rasm -> TripoSR (WSL, CUDA) -> GLB: wrapper shartnomasi va mesh QC."""
    image = os.environ["AI3D_GPU_IMAGE"]
    assert os.path.isfile(image), f"rasm topilmadi: {image}"
    out = tmp_path / "image_to_model.glb"
    wrapper = os.path.join(BACKEND, "ai3d", "generate.py")
    env = dict(os.environ)
    env["AI3D_WSL_BACKEND"] = "triposr"  # 92.12: standart endi hunyuan
    proc = subprocess.run(
        [sys.executable, wrapper, "--backend", "wsl", "--image", image, "--out", str(out)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=700, env=env,
    )
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    assert proc.returncode == 0, payload
    assert payload["success"] is True
    assert payload["backend"].startswith("wsl:")
    ok, reasons, metrics = mesh_qc.validate(str(out))
    assert ok, reasons
    assert metrics["triangles"] > 1000
    assert metrics["bytes"] > 500_000


@pytest.mark.skipif(
    os.environ.get("AI3D_GPU_HUNYUAN") != "1" or not os.environ.get("AI3D_GPU_IMAGE"),
    reason="AI3D_GPU_HUNYUAN=1 va AI3D_GPU_IMAGE kerak (Hunyuan3D-2mini, ~2 daq)",
)
def test_real_image_to_glb_hunyuan_on_gpu(tmp_path):
    """92.12: rasm -> Hunyuan3D-2mini (WSL, CUDA) -> GLB, o'sha wrapper shartnomasi bilan."""
    image = os.environ["AI3D_GPU_IMAGE"]
    assert os.path.isfile(image), f"rasm topilmadi: {image}"
    out = tmp_path / "hunyuan.glb"
    wrapper = os.path.join(BACKEND, "ai3d", "generate.py")
    env = dict(os.environ)
    env["AI3D_WSL_BACKEND"] = "hunyuan"
    proc = subprocess.run(
        [sys.executable, wrapper, "--backend", "wsl", "--image", image, "--out", str(out)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900, env=env,
    )
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    assert proc.returncode == 0, payload
    assert payload["success"] is True
    assert payload["backend"] == "wsl:hunyuan"
    ok, reasons, metrics = mesh_qc.validate(str(out))
    assert ok, reasons
    assert metrics["triangles"] > 1000
    assert metrics["bytes"] > 500_000
