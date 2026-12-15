"""Masofaviy GPU (ijara) rejimi: Conduit -> GPU server -> GLB.

Bu rejim lokal GPU talab qilmaydi: ai3d ishchi jarayoni ijara GPU serverida
ishlaydi va HTTP orqali vazifa qabul qiladi. Conduit faqat klient.

Env:
  AI3D_REMOTE_URL            ishchi server bazaviy manzili (masalan http://gpu.local:8080)
  AI3D_REMOTE_TOKEN          ixtiyoriy Bearer token
  AI3D_GPU_RATE_USD_PER_MIN  ijara narxi, daqiqasiga USD (default 0.35)
  AI3D_REMOTE_TIMEOUT        umumiy kutish, sekund (default 900)
"""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict

RATE = float(os.environ.get("AI3D_GPU_RATE_USD_PER_MIN") or 0.35)
TIMEOUT = int(os.environ.get("AI3D_REMOTE_TIMEOUT") or 900)
POLL = float(os.environ.get("AI3D_REMOTE_POLL") or 3.0)


def _base() -> str:
    url = (os.environ.get("AI3D_REMOTE_URL") or "").strip().rstrip("/")
    if not url:
        raise RuntimeError("AI3D_REMOTE_URL ko'rsatilmagan")
    return url


def _headers() -> Dict[str, str]:
    headers = {"Content-Type": "application/json", "User-Agent": "ConduitAI3D/1.0"}
    token = (os.environ.get("AI3D_REMOTE_TOKEN") or "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _json(url: str, payload: Any = None, method: str = "GET") -> Dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers=_headers(), method=method)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def status() -> Dict[str, Any]:
    """Masofaviy GPU rejimi sozlanganmi — kod yozmasdan tekshirish.

    `AI3D_REMOTE_URL` bo'sh bo'lsa Conduit 3D AI ishlamaydi (parametrik modelga
    tushadi). Bu funksiya sababni aniq aytadi: URL/token bor-yo'qligi, timeout,
    daqiqa narxi.
    """
    url = (os.environ.get("AI3D_REMOTE_URL") or "").strip().rstrip("/")
    token = (os.environ.get("AI3D_REMOTE_TOKEN") or "").strip()
    return {
        "configured": bool(url),
        "url": url or None,
        "token_set": bool(token),
        "timeout_seconds": TIMEOUT,
        "poll_seconds": POLL,
        "rate_usd_per_min": RATE,
        "hint": "" if url else "AI3D_REMOTE_URL ko'rsatilmagan (docs/AI_3D_LOKAL.md, 81-bo'lim)",
    }


def generate(backend: str, image: str, prompt: str, out_path: str) -> Dict[str, Any]:
    """Ishchi serverga vazifa yuboradi va GLB ni yuklab oladi."""
    payload: Dict[str, Any] = {"backend": backend, "prompt": prompt}
    if image:
        with open(image, "rb") as handle:
            payload["image_b64"] = base64.b64encode(handle.read()).decode("ascii")
        payload["image_name"] = os.path.basename(image)

    started = time.time()
    job = _json(_base() + "/jobs", payload, method="POST")
    job_id = str(job.get("id") or "")
    if not job_id:
        raise RuntimeError(f"server job id qaytarmadi: {job}")

    deadline = started + TIMEOUT
    status: Dict[str, Any] = {}
    while time.time() < deadline:
        status = _json(_base() + f"/jobs/{urllib.parse.quote(job_id)}")
        state = str(status.get("status") or "").lower()
        if state in ("done", "success"):
            break
        if state in ("failed", "error"):
            raise RuntimeError(f"GPU job xato: {status.get('error') or status}")
        time.sleep(POLL)
    else:
        raise RuntimeError(f"GPU job {job_id} {TIMEOUT}s ichida tugamadi")

    file_url = str(status.get("url") or status.get("glb") or "")
    if not file_url:
        raise RuntimeError("server natija fayli manzilini bermadi")
    if not file_url.startswith("http"):
        file_url = _base() + "/" + file_url.lstrip("/")
    request = urllib.request.Request(file_url, headers=_headers())
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    if data[:4] != b"glTF":
        raise RuntimeError("yuklangan fayl GLB emas")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as handle:
        handle.write(data)

    seconds = round(time.time() - started, 2)
    return {
        "success": True,
        "path": out_path,
        "bytes": len(data),
        "backend": f"remote:{backend}",
        "job": job_id,
        "seconds": seconds,
        "gpu_minutes": round(seconds / 60, 2),
        "cost_usd": round((seconds / 60) * RATE, 4),
        "rate_usd_per_min": RATE,
    }
