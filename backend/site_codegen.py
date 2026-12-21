"""Opt-in bespoke sayt kodi (LLM codegen) — Flagship v2.

Oddiy oqim (site_builder) 14 arxetip bo'yicha ishonchli sayt yasaydi. Bu modul
esa nostandart briflar uchun faol CLI LLM engine'dan TO'LIQ HTML/CSS/JS
yasashni so'raydi va natijani QAT'IY tekshiradi:

  - faqat JSON `{"files": {"index.html": "...", "assets/styles.css": "..."}}`
  - yo'l traversal yo'q; faqat `index.html` va `assets/*.{css,js,svg}`
  - `security_guard.audit_web_files`: eval/new Function/innerHTML/inline
    handler/hotlink/secret/javada truncatsiya — birortasi bo'lsa RAD
  - har bir JS fayl `node --check` bilan sintaksis tekshiriladi
  - `index.html` doctype, CSP meta va mahalliy assetlarga ega bo'lishi shart

Engine yo'q, timeout yoki tekshiruv yiqilsa `{"ok": False, "reason": ...}`
qaytadi — `site_builder.write_site` buni `codegen_fallback: True` bilan
standart generatorga aylantiradi. Jim PASS yo'q.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
from typing import Any, Callable, Dict, List, Optional

LOGGER = logging.getLogger("conduit.site_codegen")

ALLOWED_JS_EXT = (".js", ".mjs")
ALLOWED_ASSET_EXT = (".css", ".js", ".svg")


def build_prompt(goal: str) -> str:
    return (
        "Sen katta darajadagi veb-muhandis va dizaynersan. Quyidagi brif uchun "
        "TO'LIQ, o'ziga xos, bitta sahifali statik sayt yoz.\n\n"
        f"BRIF: {goal}\n\n"
        "Qat'iy talablar:\n"
        "- Faqat JSON qaytar: {\"files\": {\"index.html\": \"...\", \"assets/styles.css\": \"...\", "
        "\"assets/app.js\": \"...\"}} — boshqa matn yo'q.\n"
        "- HTML to'liq hujjat: <!doctype html>, lang=\"uz\", viewport, <title>, "
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'self'; img-src 'self' data:; "
        "style-src 'self'; script-src 'self'; font-src 'self'\">.\n"
        "- CSS va JS alohida fayllarda (inline <style>/<script> ishlatma). Tashqi CDN, shrift yoki rasm "
        "havolasi (http/https) TAQIQLANADI. Faqat mahalliy `assets/...` yoki data: URI.\n"
        "- JS: faqat vanilla, `textContent`/`createElement`; `eval`, `new Function`, `innerHTML`, "
        "`document.write`, inline `onclick` va `javascript:` TAQIQLANADI.\n"
        "- Kontrast WCAG AA: asosiy matn >= 4.5:1, sarlavhalar >= 3:1. Kamida 5 bo'lim, "
        "mobil (390px) va desktop (1440px) uchun moslashuvchan.\n"
        "- Real, mazmunli o'zbekcha matn; so'z o'rtasidan qisqartirish yo'q; to'liq so'z bilan tugasin.\n"
        "- Tugmalar ishlashi kerak (modal, filtr, kalkulyator yoki savat — brifga mos).\n"
    )


def _safe_rel(path: str) -> Optional[str]:
    if not isinstance(path, str):
        return None
    rel = path.replace("\\", "/").strip().lstrip("./")
    if not rel or rel.startswith("/") or ".." in rel.split("/"):
        return None
    if rel == "index.html":
        return rel
    if not rel.startswith("assets/"):
        return None
    if not rel.lower().endswith(ALLOWED_ASSET_EXT):
        return None
    if len(rel) > 120:
        return None
    return rel


def _parse_payload(raw: str) -> Optional[Dict[str, str]]:
    """LLM javobidan `files` lug'atini ajratib oladi."""
    if not isinstance(raw, str):
        return None
    start = raw.find("{")
    while start != -1:
        depth = 0
        in_str = False
        escape = False
        for index in range(start, len(raw)):
            char = raw[index]
            if in_str:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_str = False
                continue
            if char == '"':
                in_str = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    try:
                        payload = json.loads(raw[start:index + 1])
                    except json.JSONDecodeError:
                        break
                    files = payload.get("files") if isinstance(payload, dict) else None
                    if not isinstance(files, dict):
                        return None
                    cleaned: Dict[str, str] = {}
                    for name, content in files.items():
                        rel = _safe_rel(name)
                        if not rel or not isinstance(content, str):
                            continue
                        if len(content) > 600_000:
                            continue
                        cleaned[rel] = content
                    return cleaned or None
        start = raw.find("{", start + 1)
    return None


def _js_syntax_ok(code: str) -> bool:
    node = shutil.which("node")
    if not node:
        return False
    tmp_dir = tempfile.mkdtemp(prefix="conduit_codegen_")
    path = os.path.join(tmp_dir, "check.js")
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(code)
        proc = subprocess.run([node, "--check", path], capture_output=True, timeout=30)
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def sanitize_generated_site(files: Dict[str, str]) -> Dict[str, Any]:
    """Bespoke fayllarni tekshiradi. `{"ok", "issues", "files", "reason"}`."""
    import security_guard  # noqa: PLC0415

    issues: List[str] = []
    if not isinstance(files, dict) or "index.html" not in files:
        return {"ok": False, "issues": ["index.html yo'q"], "reason": "index.html yo'q", "files": 0}
    html_text = files.get("index.html", "")
    lowered = html_text.lower()
    if not lowered.lstrip().startswith("<!doctype html>"):
        issues.append("doctype yo'q")
    if "content-security-policy" not in lowered:
        issues.append("CSP meta yo'q")
    if re.search(r"<style\b", lowered) or re.search(r"<script(?![^>]*\bsrc=)[^>]*>", lowered):
        issues.append("inline style/script (CSP uchun alohida fayl kerak)")
    if "assets/styles.css" not in files:
        issues.append("assets/styles.css yo'q")
    for name in files:
        if _safe_rel(str(name)) is None:
            issues.append(f"xavfsiz bo'lmagan fayl yo'li: {str(name)[:60]}")
    for name, content in files.items():
        if _safe_rel(str(name)) is None:
            continue
        if name.lower().endswith(ALLOWED_JS_EXT):
            if not _js_syntax_ok(content):
                issues.append(f"JS sintaksis xatosi: {name}")
    audit = security_guard.audit_web_files(files)
    for item in audit.get("issues") or []:
        rule = item.get("rule")
        if rule == "truncated_cta":
            issues.append(f"kesilgan matn: {item.get('detail')}")
        else:
            issues.append(f"{rule}: {item.get('file')} — {item.get('detail')}")
    return {
        "ok": not issues,
        "issues": issues,
        "files": len(files),
        "security": audit,
        "reason": "; ".join(issues[:6]),
    }


def _default_runner(prompt: str, timeout: int = 240) -> str:
    import site_copy  # noqa: PLC0415

    return site_copy._run_engine(prompt, timeout=timeout)


def generate_bespoke_site(
    goal: str,
    out_dir: str,
    runner: Optional[Callable[..., str]] = None,
    timeout: int = 240,
) -> Dict[str, Any]:
    """Bespoke sayt yasaydi. Muvaffaqiyatsizlik sababi ochiq qaytadi."""
    engine = runner or _default_runner
    try:
        raw = engine(build_prompt(goal))
    except Exception as exc:  # noqa: BLE001 - CLI yo'qligi/xatosi oddiy holat
        return {"ok": False, "reason": f"LLM engine mavjud emas yoki xato: {type(exc).__name__}: {exc}"}
    files = _parse_payload(raw if isinstance(raw, str) else "")
    if not files:
        return {"ok": False, "reason": "LLM javobi JSON `files` sxemasiga mos emas"}
    checked = sanitize_generated_site(files)
    if not checked.get("ok"):
        return {"ok": False, "reason": "Sanitizatsiya: " + str(checked.get("reason") or ""), "issues": checked.get("issues")}
    written: List[str] = []
    os.makedirs(out_dir, exist_ok=True)
    for rel, content in files.items():
        target = os.path.join(out_dir, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(target) or out_dir, exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        written.append(target)
    meta = {
        "brand": "",
        "niche": "bespoke",
        "bespoke": True,
        "source": "llm_codegen",
        "codegen_fallback": False,
        "fallback_art": "assets/photos/" not in files.get("index.html", ""),
        "files": sorted(files.keys()),
        "security": checked.get("security", {}),
    }
    with open(os.path.join(out_dir, "site.json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(meta, handle, ensure_ascii=False, indent=2)
    return {
        "ok": True,
        "success": True,
        "bespoke": True,
        "codegen_fallback": False,
        "site_dir": out_dir,
        "index_path": os.path.join(out_dir, "index.html"),
        "files": written,
        "bytes": sum(os.path.getsize(path) for path in written if os.path.isfile(path)),
        "security": checked.get("security", {}),
        "quality": {"warnings": [], "security": checked.get("security", {})},
    }
