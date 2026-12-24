"""Sayt QA: Playwright real-piksel probi + statik tekshiruvlar (Flagship v2).

- `probe_site(site_dir, out_dir, flows)`: saytni 127.0.0.1 da vaqtincha
  ko'rsatib `site_qa_probe.js` ni ishga tushiradi (1440/768/390, WebGL
  piksellar, motion delta, reveal, kontrast, overflow, skrinshotlar).
- `static_site_checks(site_dir)`: `security_guard.audit_web_dir`,
  kesilgan CTA, takroriy rasm va "SVG fallback haqiqiy foto deb ko'rsatilgan"
  holatlarini tekshiradi.
- `evaluate_site(site_dir, out_dir, flows)`: ikkalasini birlashtiradi.
"""
from __future__ import annotations

import functools
import http.server
import json
import logging
import os
import re
import socketserver
import subprocess
import threading
import shutil
from typing import Any, Dict, List, Optional

LOGGER = logging.getLogger("conduit.site_qa")

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROBE_SCRIPT = os.path.join(BACKEND_DIR, "site_qa_probe.js")


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_static_server(site_dir: str):
    """Sayt papkasini 127.0.0.1:0 da ko'rsatadi. `(url, server, thread)`."""
    handler = functools.partial(_QuietHandler, directory=os.path.abspath(site_dir))
    server = _Server(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return f"http://127.0.0.1:{port}/index.html", server, thread


def stop_static_server(server: Any) -> None:
    try:
        server.shutdown()
        server.server_close()
    except Exception as exc:  # noqa: BLE001
        LOGGER.debug("statik serverni to'xtatishda xato: %s", exc)


def static_site_checks(site_dir: str) -> Dict[str, Any]:
    """Deterministik statik QA (brauzersiz). Negative-case testlarda ham ishlaydi."""
    import security_guard  # noqa: PLC0415

    issues: List[Dict[str, str]] = []
    audit = security_guard.audit_web_dir(site_dir)
    for item in audit.get("issues") or []:
        issues.append({"rule": str(item.get("rule")), "file": str(item.get("file")), "detail": str(item.get("detail"))})
    index_path = os.path.join(site_dir, "index.html")
    html_text = ""
    if os.path.isfile(index_path):
        with open(index_path, encoding="utf-8", errors="ignore") as handle:
            html_text = handle.read()
    else:
        issues.append({"rule": "missing_index", "file": "index.html", "detail": "index.html yo'q"})

    # Takroriy <img src>.
    srcs = re.findall(r'<img\b[^>]*\bsrc=["\x27]([^"\x27]+)["\x27]', html_text)
    dupes = sorted({src for src in srcs if srcs.count(src) > 1})
    for src in dupes:
        issues.append({"rule": "duplicate_image", "file": "index.html", "detail": src})

    # Foto da'vosi: site.json fallback_art:false, lekin SVG art ishlatilgan.
    meta_path = os.path.join(site_dir, "site.json")
    meta: Dict[str, Any] = {}
    if os.path.isfile(meta_path):
        try:
            with open(meta_path, encoding="utf-8") as handle:
                meta = json.load(handle)
        except ValueError:
            meta = {}
    if meta and meta.get("fallback_art") is False:
        art_refs = [src for src in srcs if src.startswith("assets/art/")]
        if art_refs:
            issues.append({
                "rule": "svg_fallback_claimed_real", "file": "index.html",
                "detail": "fallback_art=false, lekin SVG art ishlatilgan: " + ", ".join(art_refs[:4]),
            })
    if meta and meta.get("fallback_art") is True and any(src.startswith("assets/photos/") for src in srcs):
        # Bu holat xato emas: fallback bayrog'i eskirgan bo'lishi mumkin.
        pass
    for item in security_guard.truncated_text_issues(html_text):
        if not any(existing.get("rule") == "truncated_cta" and existing.get("detail") == item["text"] for existing in issues):
            issues.append({"rule": "truncated_cta", "file": "index.html", "detail": item["text"]})
    return {"ok": not issues, "issues": issues, "meta_fallback_art": meta.get("fallback_art")}


def node_probe_available() -> bool:
    """`node site_qa_probe.js` ishlashi uchun node va playwright npm paketi bormi.

    Probe skripti `require('playwright')` qiladi; u `backend/node_modules` da
    bo'lmasa probe "Cannot find module 'playwright'" bilan yiqiladi (CI'ning
    windows job'i node paketini o'rnatmaydi). Testlar shu shart bo'yicha skip.
    """
    if not (shutil.which("node") or shutil.which("node.exe")):
        return False
    return os.path.isdir(os.path.join(BACKEND_DIR, "node_modules", "playwright"))


def probe_site(site_dir: str, out_dir: Optional[str] = None,
               flows: Optional[List[Dict[str, Any]]] = None, timeout: int = 240) -> Dict[str, Any]:
    """Playwright probi. Node/playwright yo'q bo'lsa halol `skipped` qaytaradi."""
    if not os.path.isdir(site_dir):
        return {"ok": False, "issues": ["sayt papkasi yo'q"], "reason": "sayt papkasi yo'q"}
    if not os.path.isfile(PROBE_SCRIPT):
        return {"ok": False, "reason": "site_qa_probe.js yo'q", "issues": ["probe skripti yo'q"]}
    node = None
    for candidate in ("node", "node.exe"):
        try:
            probe = subprocess.run([candidate, "--version"], capture_output=True, timeout=10)
            if probe.returncode == 0:
                node = candidate
                break
        except (OSError, subprocess.SubprocessError):
            continue
    if not node:
        return {"ok": False, "skipped": True, "reason": "node topilmadi", "issues": ["node topilmadi"]}
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    flows_path = ""
    if flows:
        flows_path = os.path.join(out_dir or site_dir, "_flows.json")
        os.makedirs(os.path.dirname(os.path.abspath(flows_path)), exist_ok=True)
        with open(flows_path, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(flows, handle, ensure_ascii=False)
    url, server, _thread = start_static_server(site_dir)
    try:
        cmd = [node, PROBE_SCRIPT, "--url", url]
        if out_dir:
            cmd += ["--out", out_dir]
        if flows_path:
            cmd += ["--flows", flows_path]
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout, cwd=BACKEND_DIR)
        stdout = proc.stdout.decode("utf-8", errors="replace").strip()
        stderr = proc.stderr.decode("utf-8", errors="replace").strip()
    except subprocess.TimeoutExpired:
        return {"ok": False, "reason": f"probe timeout ({timeout}s)", "issues": ["probe timeout"]}
    except OSError as exc:
        return {"ok": False, "reason": f"probe ishga tushmadi: {exc}", "issues": [str(exc)]}
    finally:
        stop_static_server(server)
    payload: Dict[str, Any] = {}
    for line in reversed(stdout.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                payload = json.loads(line)
                break
            except ValueError:
                continue
    if not payload:
        return {
            "ok": False,
            "reason": "probe JSON qaytarmadi",
            "issues": ["probe JSON yo'q: " + (stderr[-200:] or stdout[-200:])],
        }
    payload["returncode"] = proc.returncode
    return payload


def evaluate_site(site_dir: str, out_dir: Optional[str] = None,
                  flows: Optional[List[Dict[str, Any]]] = None,
                  timeout: int = 240) -> Dict[str, Any]:
    """Statik + brauzer tekshiruvlari (bitta hisobot)."""
    static = static_site_checks(site_dir)
    probe = probe_site(site_dir, out_dir=out_dir, flows=flows, timeout=timeout)
    issues: List[str] = []
    for item in static.get("issues") or []:
        issues.append(f"static/{item.get('rule')}: {item.get('detail')}")
    for item in probe.get("issues") or []:
        issues.append(f"probe: {item}")
    return {
        "ok": bool(static.get("ok")) and bool(probe.get("ok")) and not issues,
        "static": static,
        "probe": probe,
        "issues": issues,
        "screenshots": probe.get("screenshots") or [],
    }
