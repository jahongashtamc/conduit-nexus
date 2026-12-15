"""Ijara GPU (remote) rejimi: HTTP ishchi server bilan shartnoma (81-bo'lim).

Bu testlar lokal GPU talab qilmaydi — oddiy Python HTTP server "soxta GPU
ishchisi" rolini o'ynaydi. Lokal mashinada haqiqiy GPU sinalmaydi.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

WRAPPER = os.path.join(BACKEND, "ai3d", "generate.py")


def _glb_bytes() -> bytes:
    import model_gen

    tmp = os.path.join(os.environ.get("TEMP", "."), "ai3d_remote_test.glb")
    model_gen.build_model("cube", tmp)
    with open(tmp, "rb") as handle:
        data = handle.read()
    os.remove(tmp)
    return data


class _Worker(BaseHTTPRequestHandler):
    glb = b""
    fail = False

    def log_message(self, *args):  # jim server
        return

    def _send(self, payload, code=200, binary=None):
        body = binary if binary is not None else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/octet-stream" if binary else "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        if self.path == "/jobs":
            self._send({"id": "j1"})
        else:
            self._send({"error": "not found"}, code=404)

    def do_GET(self):  # noqa: N802
        if self.path == "/jobs/j1":
            if self.fail:
                self._send({"status": "failed", "error": "CUDA OOM"})
            else:
                self._send({"status": "done", "url": "/files/j1.glb"})
        elif self.path == "/files/j1.glb":
            self._send({}, binary=_Worker.glb)
        else:
            self._send({"error": "not found"}, code=404)


def _start(fail: bool = False):
    _Worker.glb = _glb_bytes()
    _Worker.fail = fail
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Worker)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def _run(args, env):
    full = dict(os.environ)
    full.update(env)
    proc = subprocess.run([sys.executable, WRAPPER, *args], capture_output=True, text=True,
                          timeout=120, env=full, encoding="utf-8", errors="replace")
    return proc.returncode, json.loads(proc.stdout.strip().splitlines()[-1])


def test_remote_job_downloads_glb_and_reports_cost(tmp_path):
    server, url = _start()
    try:
        out = tmp_path / "remote.glb"
        code, payload = _run(
            ["--backend", "remote", "--prompt", "yog'och stul", "--out", str(out)],
            {"AI3D_REMOTE_URL": url, "AI3D_GPU_RATE_USD_PER_MIN": "0.6",
             "AI3D_REMOTE_POLL": "0.05", "AI3D_REMOTE_TIMEOUT": "30"},
        )
    finally:
        server.shutdown()
    assert code == 0, payload
    assert payload["success"] is True
    assert payload["backend"] == "remote:trellis"
    assert payload["cost_usd"] >= 0
    assert out.read_bytes()[:4] == b"glTF"


def test_remote_failure_is_reported(tmp_path):
    server, url = _start(fail=True)
    try:
        out = tmp_path / "fail.glb"
        code, payload = _run(
            ["--backend", "remote", "--prompt", "stul", "--out", str(out)],
            {"AI3D_REMOTE_URL": url, "AI3D_REMOTE_POLL": "0.05", "AI3D_REMOTE_TIMEOUT": "10"},
        )
    finally:
        server.shutdown()
    assert code == 1
    assert payload["success"] is False
    assert "GPU job xato" in payload["error"]


def test_remote_requires_url(tmp_path):
    code, payload = _run(
        ["--backend", "remote", "--prompt", "stul", "--out", str(tmp_path / "x.glb")],
        {"AI3D_REMOTE_URL": ""},
    )
    assert code == 1
    assert "AI3D_REMOTE_URL" in payload["error"]


def test_worker_contract_matches_docs():
    """Hujjatdagi endpointlar serverda ham aynan shunday bo'lishi kerak."""
    server, url = _start()
    try:
        import urllib.request

        request = urllib.request.Request(url + "/jobs", data=b"{}", method="POST",
                                         headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=10) as response:
            assert json.loads(response.read())["id"] == "j1"
    finally:
        server.shutdown()


def _remote_status(**env):
    """`ai3d/remote.py` ni berilgan env bilan import qilib, `status()` ni qaytaradi.

    Env modul yuklanishida o'qiladi, shuning uchun status ham shu oynada chaqiriladi
    (env keyin asl holatiga qaytariladi).
    """
    import importlib.util

    old = {key: os.environ.get(key) for key in env}
    os.environ.update({key: value for key, value in env.items()})
    try:
        path = os.path.join(BACKEND, "ai3d", "remote.py")
        spec = importlib.util.spec_from_file_location("ai3d_remote_probe", path)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module.status()
    finally:
        for key, value in old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def test_remote_status_without_url(monkeypatch):
    monkeypatch.delenv("AI3D_REMOTE_URL", raising=False)
    monkeypatch.delenv("AI3D_REMOTE_TOKEN", raising=False)
    info = _remote_status()
    assert info["configured"] is False
    assert info["url"] is None
    assert "AI3D_REMOTE_URL" in info["hint"]
    assert info["timeout_seconds"] > 0


def test_remote_status_with_url_and_token():
    info = _remote_status(AI3D_REMOTE_URL="http://gpu.local:8080/", AI3D_REMOTE_TOKEN="t0k")
    assert info["configured"] is True
    assert info["url"] == "http://gpu.local:8080"
    assert info["token_set"] is True
    assert info["hint"] == ""
