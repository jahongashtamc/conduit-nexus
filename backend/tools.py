#!/usr/bin/env python3
"""
Conduit Tools CLI - agent-studio-plugin funksiyalariga to'g'ridan-to'g'ri qobiq.
MCP ishlatilmaydi. Har bir amal toza JSON qaytaradi.
"""

import sys
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import json
import logging
import subprocess
import shutil
import hashlib
import math
import pathlib
import random
import re
import time
import threading
import tempfile
from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import unquote

LOGGER = logging.getLogger("conduit.tools")

# Ensure backend directory is in sys.path for app_adapter import
_backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
if os.path.exists(_backend_dir) and _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)
_curr_dir = os.path.abspath(os.path.dirname(__file__))
if os.path.exists(os.path.join(_curr_dir, "app_adapter.py")) and _curr_dir not in sys.path:
    sys.path.insert(0, _curr_dir)

PLUGIN_LIB = os.path.expanduser(r"~/.gemini/config/plugins/agent-studio-plugin/lib")
PLUGIN_SRC = os.path.join(os.path.dirname(PLUGIN_LIB), "src")

# CLI orqali chaqiriladigan barcha tool'lar. Har bir subagentning role.md
# faylida e'lon qilingan nom aliases orqali kanonik nomga o'tkaziladi.
TOOL_SPECS = (
    ("screenshot", ("screenshot",), "url [output_path]", "Veb-sahifa skrinshotini oladi (Conduit dashboardi taqiqlangan)."),
    ("interact_web", ("interact_web",), "url", "Sahifa konsoli/tarmog'ini tekshiradi."),
    ("web_search", ("web_search", "search"), "query", "Vebdan sarlavha, havola va qisqa matn bilan qidiruv natijalarini oladi."),
    ("model_create", ("model_create", "create_model", "model"), "kind [out_path]",
     "Parametrik 3D model (cube/chair/table/lamp/cup/vase/robot) ni GLB sifatida yaratadi."),
    ("site_build", ("site_build", "build_site", "website"), "goal [out_dir]", "Talab bo'yicha to'liq HTML/CSS/JS sayt yaratadi va skrinshot oladi."),
    ("run_process", ("run_process",), "command", "Tizim jarayonini ishga tushiradi."),
    ("get_logs", ("get_logs",), "[target]", "Jarayon loglarini qaytaradi."),
    ("check_goal", ("check_goal",), "goal evidence_json", "Maqad dalil asosida tekshiradi (eski dalil rad etiladi)."),
    ("blender_headless_exec", ("blender_headless_exec", "blender", "sculpt"), "bpy_code|recipe:<nom> [model] [preview|final]", "Blender headless 3D model/render yaratadi (bitta render, sifat profili bilan). Tayyor retseptlar: recipe:stul, recipe:stol."),
    ("blender_video", ("blender_video", "blender_anim"), "script.py [out.mp4] [fps]", "Haqiqiy Blender animatsiya videosini render qiladi."),
    ("blender_anim_scene", ("blender_anim_scene", "anim_scene"), "goal [seconds] [out.mp4] [fps]", "Vazifa matnidan 3D animatsiya MP4 (kamera orbitasi) render qiladi — bpy skript yozish shart emas."),
    ("blender_turntable", ("blender_turntable", "turntable"), "model.glb [output_dir] [frames]", "GLB modeldan 360° turntable video (MP4/WebM) va frame sheet render qiladi (Blender headless + FFmpeg)."),
    ("runscript", ("runscript", "run_script"), "subagent script.py code", "Izolyatsiyalangan workspace'da skript bajaradi."),
    ("figma_sync", ("figma_sync", "figma"), "[file_key] [requirement] [local]", "Figma dizayn: lokal SVG/JSON/HTML/PNG yoki token bilan REST ma'lumotlari."),
    ("gen_image", ("gen_image", "genimage", "paint"), "prompt [w] [h] [out]", "Haqiqiy PNG rasm yaratadi."),
    ("video_render", ("video_render", "video"), "spec_with_clip_paths [seconds] [audio_path] [--transition nom] [--music fayl]", "Haqiqiy kirish kliplaridan MP4 montaj qiladi (xfade o'tishlar, musiqa/ducking bilan)."),
    ("anim_render", ("anim_render", "animate"), "keyframes_json [seconds]", "Haqiqiy GIF animatsiya yaratadi."),
    ("notion_api", ("notion_api", "notion"), "action", "Notion API (token bo'lmasa xato qaytaradi)."),
    ("security_scan", ("security_scan", "secscan"), "path [max_files]", "Loyiha kodini statik xavfsizlik qoidalari bilan tekshiradi (fayl:qator bilan topilmalar)."),
    ("slack_api", ("slack_api", "slack"), "action channel text", "Slack API (token bo'lmasa xato qaytaradi)."),
    ("voice_speak", ("voice_speak", "speak", "tts"), "text [category] [language] [out.wav]", "Lokal ovoz bilan matnni WAV ga aylantiradi."),
    ("voice_clone", ("voice_clone", "clone_voice"), "text reference.wav [category] [out.wav]", "Namuna ovoz uslubini matnga o'tkazadi."),
    ("voice_convert", ("voice_convert", "convert_voice"), "input.wav category [out.wav]", "Mavjud WAV ovozini toifaga o'zgartiradi."),
    ("voice_doctor", ("voice_doctor", "voice_check"), "", "Ovoz dvigatelining holatini tekshiradi."),
    ("voice_catalog", ("voice_catalog", "voices"), "", "Mavjud ovoz modellari va toifalarini ro'yxatlaydi."),
    ("voice_stream", ("voice_stream", "stream_voice"), "text [category] [language] [out_dir]", "Matnni ketma-ket WAV bo'laklariga oqim qilib chiqaradi."),
    ("creative_tool", ("creative_tool", "creative", "ucti", "ae_motion", "resolve_timeline", "premiere_cut", "maya_rig", "maya_anim", "ps_image_edit"), "tool project output [--app ae|davinci|premiere|maya|ps] [--cmd command]", "Universal Creative Tool Interface — After Effects, DaVinci, Premiere, Maya, Photoshop vositalarini subagent-instrument sifatida chaqiradi. Real ilova mavjud bo'lsa uni ishlatadi, yo'q bo'lsa ochiq fallback (Blender/FFmpeg/PIL) orqali natija beradi."),
)
TOOL_ALIASES = {alias: canonical for canonical, aliases, _usage, _desc in TOOL_SPECS for alias in aliases}


def canonical_tool_name(name: str) -> Optional[str]:
    """CLI nomi yoki alias'ini kanonik nomga o'tkazadi. Noma'lum -> None."""
    if not isinstance(name, str):
        return None
    return TOOL_ALIASES.get(name.strip().lower())


def _deliver_voice_artifact(result: dict) -> dict:
    """Agent vazifasida yaratilgan WAV'ni workspace ichiga ko'chiradi.

    Ovoz dvigateli standart holatda paket ichidagi `voice/output/` ga yozadi.
    Agent esa o'z workspace'ida ishlaydi; natija yo'li workspace'dan tashqarida
    qolsa, foydalanuvchi va keyingi tekshiruvlar uni topa olmaydi. Shu sababli
    vazifa kontekstida (`CONDUIT_TASK_ID`) fayl workspace nusxasi bilan
    qaytariladi. Manba fayl o'chirilmaydi.
    """
    if not isinstance(result, dict) or not result.get("success"):
        return result
    raw_path = str(result.get("wav_path") or "").strip()
    if not raw_path or not _current_task_id():
        return result
    source = os.path.abspath(raw_path)
    if not os.path.isfile(source):
        return result
    workspace = os.path.abspath(
        os.environ.get("CONDUIT_VOICE_OUTPUT_DIR", "").strip() or os.getcwd()
    )
    try:
        inside = os.path.commonpath([source, workspace]) == workspace
    except ValueError:
        inside = False
    if inside:
        result["wav_path"] = os.path.relpath(source, workspace).replace("\\", "/")
        return result
    os.makedirs(workspace, exist_ok=True)
    target = os.path.join(workspace, os.path.basename(source))
    try:
        shutil.copy2(source, target)
    except OSError as exc:
        result["delivery_warning"] = f"{type(exc).__name__}: {exc}"
        return result
    result["wav_source"] = source
    result["wav_path"] = os.path.relpath(target, workspace).replace("\\", "/")
    return result


def _voice_tool(name: str, args: list):
    """Ovoz plaginini asl ildizdan yoki subagent workspace'idan topib chaqiradi."""
    candidates: list = []
    env_root = os.environ.get("CONDUIT_ROOT", "").strip()
    if env_root:
        candidates.append(env_root)
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(6):
        candidates.append(d)
        if os.path.isfile(os.path.join(d, "voice", "models.json")):
            break
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    for root in candidates:
        if root and os.path.isfile(os.path.join(root, "voice", "models.json")):
            if root not in sys.path:
                sys.path.insert(0, root)
            from voice.tools_adapter import voice_tool as _dispatch
            return _deliver_voice_artifact(_dispatch(name, args))
    return {
        "success": False,
        "tool": name,
        "error": "voice paketi topilmadi. CONDUIT_ROOT ni conduit ildiziga o'rnating.",
    }


def list_tools() -> list:
    """Asosiy agent uchun to'liq, mashinada o'qiladigan tool katalogi."""
    declared = set()
    try:
        import security_guard
        for folder in os.listdir(security_guard.SUBAGENTS_DIR):
            declared.update(a.lower() for a in security_guard.get_allowed_tools(folder))
    except Exception as exc:
        LOGGER.warning("Tool katalogi uchun role.md o'qilmadi: %s: %s", type(exc).__name__, exc)

    tools_out = []
    for canonical, aliases, usage, desc in TOOL_SPECS:
        tools_out.append({
            "name": canonical,
            "aliases": list(aliases),
            "declared_by_subagents": sorted(a for a in declared if TOOL_ALIASES.get(a) == canonical),
            "usage": f"python tools.py {canonical} {usage}".strip(),
            "description": desc,
        })
    missing = sorted(a for a in declared if a not in TOOL_ALIASES)
    if missing:
        LOGGER.error("Role.md'da e'lon qilingan, lekin CLI'da yo'q tool'lar: %s", missing)
    return tools_out


def run_node_eval(script_code: str, args: list = None) -> dict:
    """Node.js orqali agent-studio-plugin funksiyasini to'g'ridan-to'g'ri chaqiradi.

    Node stdout'ni DOIM UTF-8 da yozadi. `text=True` Windows'da tizim kod
    sahifasi bilan (bu mashinada cp1251) dekodlaydi va kirill/aksentli yo'llar
    mojibake bo'ladi: fayl diskda bor bo'lsa ham `os.path.exists` False
    qaytaradi. Natijada "success: true" bilan birga yaroqsiz dalil yo'li
    qaytarilib, vazifa soxta PASS oladi. Shu sababli dekodlash aniq UTF-8.
    """
    try:
        cmd = ["node", "-e", script_code, "--"] + (args or [])
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30
        )
        if res.returncode == 0:
            try:
                return json.loads(res.stdout.strip())
            except json.JSONDecodeError:
                return {"success": True, "raw_output": res.stdout.strip()}
        else:
            return {"success": False, "error": res.stderr.strip() or res.stdout.strip()}
    except Exception as e:
        return {"success": False, "error": str(e)}


def run_node_script(script_code: str, args: list | None = None, timeout: int = 30, base_dir: str = None) -> dict:
    """Node skriptini vaqtinchalik FAYL sifatida ishga tushiradi (argv bilan).

    Nega `-e` emas: avval URL va yo'l kod matniga f-string bilan qo'shilardi,
    ya'ni `'` yoki `;` bo'lgan qiymat JS in'yeksiyasiga aylanardi. Endi
    qiymatlar faqat `process.argv` orqali uzatiladi, kod matni esa
    o'zgarmas.

    `base_dir` berilsa, vaqtinchalik skript o'sha papka ostida yaratiladi —
    `require('playwright')` kabi modullar `node_modules` dan topilishi uchun
    (aks holda skript %TEMP% da turadi va modul ko'rinmaydi).
    """
    tmp_dir = tempfile.mkdtemp(prefix="conduit-node-", dir=base_dir)
    try:
        script_path = os.path.join(tmp_dir, "script.js")
        with open(script_path, "w", encoding="utf-8") as handle:
            handle.write(script_code)
        cmd = ["node", script_path] + [str(item) for item in (args or [])]
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        if res.returncode == 0:
            try:
                return json.loads(res.stdout.strip())
            except json.JSONDecodeError:
                return {"success": True, "raw_output": res.stdout.strip()}
        return {"success": False, "error": res.stderr.strip() or res.stdout.strip()}
    except Exception as exc:  # noqa: BLE001 - chaqiruvchi success=False ni ko'radi
        return {"success": False, "error": str(exc)}
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

def get_static_screenshots_dir() -> str:
    """Asosiy backend'ning static/screenshots papkasini topadi.

    tools.py hemda asl joyida (backend/), hemda subagent workspace'lariga
    nusxalangan holda ishlaydi. Papkalarni yuqoriga qarab bosib, asl
    backend'ni aniqlaymiz — bu oldin qo'llanilgan nisbiy '../..' hisobidan
    kelib chiqadigan 'backend/backend/' kabi strandir papkalarni yo'q qiladi.
    """
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(6):
        # 1) Asl backend papkasi: tools.py yonida main.py turadi
        if os.path.isfile(os.path.join(d, "main.py")) and os.path.basename(d) == "backend":
            return os.path.join(d, "static", "screenshots")
        # 2) Nusxa: yuqorida backend/main.py bor ildizni topamiz
        if os.path.isfile(os.path.join(d, "backend", "main.py")):
            return os.path.join(d, "backend", "static", "screenshots")
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    # Fallback: eski xulq (asl joyida static yonida)
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "static", "screenshots"))

def _mirror_to_live_browser(url: str, wait: bool = True) -> None:
    """Opens `url` in the watched browser without disturbing any running loop.

    tools.py is called both from plain scripts and from FastAPI workers that
    already own an event loop, so this never uses asyncio.run() on the calling
    thread. When `wait` is set we block briefly so callers observe a ready URL.
    """
    import threading

    holder: dict = {}

    def worker() -> None:
        import asyncio as _asyncio
        try:
            import live_browser
            holder["ok"] = _asyncio.run(live_browser.goto(url))
        except Exception as exc:  # noqa: BLE001
            holder["err"] = str(exc)[:200]

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    if wait:
        t.join(timeout=30)


def _mirror_to_backend(url: str) -> None:
    """When tools.py runs as its own process, the backend owns the watched
    browser, so tell it over HTTP instead of opening a second one.

    Token: env yoki `config/api_token` (backend/security.py yaratadi). Tokensiz
    POST 401 bo'lib jimgina yutilardi — endi sarlavha yuboriladi.
    """
    try:
        import httpx

        base = (os.environ.get("CONDUIT_API") or "http://127.0.0.1:8000").rstrip("/")
        headers = {}
        token = (os.environ.get("CONDUIT_API_TOKEN") or "").strip()
        if not token:
            # 92.14: vazifa papkasidagi tools.py nusxasi uchun `config/api_token`
            # ildizda bo'ladi — yuqoriga qarab qidiramiz. Avval faqat 2 daraja
            # qaralardi: workspaces/<agent>/tasks/<id>/tools.py topa olmay,
            # POST 401 bo'lardi va skrinshot "Jonli" oynaga chiqmasdi.
            here = os.path.dirname(os.path.abspath(__file__))
            probes = []
            for _ in range(8):
                probes.append(os.path.join(here, "config", "api_token"))
                parent = os.path.dirname(here)
                if parent == here:
                    break
                here = parent
            for candidate in probes:
                try:
                    with open(candidate, "r", encoding="utf-8") as handle:
                        token = handle.read().strip()
                except OSError:
                    continue
                if token:
                    break
        if token:
            headers["X-Conduit-Token"] = token

        httpx.post(
            f"{base}/api/browser/navigate",
            json={"url": url},
            headers=headers,
            timeout=35.0,
        )
    except Exception as exc:
        # Backend o'chik bo'lishi mumkin — CLI mustaqil ishlayveradi, lekin sabab loglanadi.
        LOGGER.debug("Browser navigate API chaqiruvi bajarilmadi (standalone rejim): %s: %s", type(exc).__name__, exc)


def tool_screenshot(url: str, output_path: str = None) -> dict:
    """Veb-sahifaning to'liq skrinshotini oladi. Conduit (localhost:3000) taqiqlangan.

    `output_path` — KUTILGAN FAYL yo'li (`.../example.png`). Node yordamchisi
    (`visualCapture.screen`) ikkinchi argumentni PAPKA deb qabul qiladi va
    ichiga `screenshot_<ts>.png` yozadi; shu sababli unga har doim `dirname`
    beriladi, natija esa `output_path` ga ko'chiriladi. Avval to'g'ridan-to'g'ri
    `output_path` berilardi va papka yaratilardi: `example_screenshot.png`
    ichida haqiqiy fayl, ya'ni dalil yo'q edi.
    """
    is_self = "localhost:3000" in url or "127.0.0.1:3000" in url
    # Inspector aynan shu dashboardni tekshirishi mumkin; boshqa agentlar uchun
    # o'z dashboardini skrinshot qilish soxta "ishladim" daliliga aylanadi.
    if not url or (is_self and os.environ.get("CONDUIT_AGENT") != "inspector"):
        return {
            "success": False,
            "tool": "screenshot",
            "url": url,
            "error": "Xato: Conduit dashboardining o'zi (localhost:3000) skrinshot qilinmaydi. Vazifa nishoni bo'lgan tashqi sayt yoki ilova skrinshot qilinishi shart."
        }

    want_dir = os.path.dirname(os.path.abspath(output_path)) if output_path else None
    if want_dir:
        os.makedirs(want_dir, exist_ok=True)
    # Open the target in the watched browser first, so the operator can see the
    # robot working instead of only the final still.
    if os.environ.get("CONDUIT_IN_BACKEND") == "1":
        _mirror_to_live_browser(url)
    else:
        _mirror_to_backend(url)

    # 1. First try agent_studio python tool if available
    try:
        sys.path.insert(0, PLUGIN_SRC)
        from agent_studio.tools.screen import screenshot as as_screenshot
        s_res = as_screenshot(url)
        if s_res.get("status") == "success":
            spath = s_res.get("path")
            if output_path and spath:
                shutil.copyfile(spath, output_path)
                spath = os.path.abspath(output_path)
            res = {
                "success": True,
                "tool": "screenshot",
                "url": url,
                "screenshot_path": spath,
                "bytes": s_res.get("size_bytes", 0),
                "mime_type": "image/png"
            }
            static_screenshots = get_static_screenshots_dir()
            os.makedirs(static_screenshots, exist_ok=True)
            dest_filename = os.path.basename(spath)
            dest = os.path.join(static_screenshots, dest_filename)
            latest_dest = os.path.join(static_screenshots, "latest.png")
            try:
                shutil.copyfile(spath, dest)
                shutil.copyfile(spath, latest_dest)
                res["web_preview_url"] = f"/static/screenshots/{dest_filename}"
                res["latest_url"] = "/static/screenshots/latest.png"
            except Exception:
                res["web_preview_url"] = spath
            return res
    except Exception as exc:
        LOGGER.debug("Playwright screenshot ishlamadi, Node fallback ishlatiladi: %s: %s", type(exc).__name__, exc)

    node_script = """
    const { screenshot } = require(process.argv[2]);
    const url = process.argv[3];
    const outDir = process.argv[4] === "null" ? null : process.argv[4];
    screenshot(url, outDir)
        .then(res => console.log(JSON.stringify({
            success: true,
            tool: "screenshot",
            url: url,
            screenshot_path: res.path,
            bytes: res.bytes,
            mime_type: res.mime_type
        })))
        .catch(err => console.log(JSON.stringify({
            success: false,
            tool: "screenshot",
            url: url,
            error: err.message || String(err)
        })));
    """
    visual_capture = PLUGIN_LIB.replace(chr(92), '/') + "/visualCapture.js"
    res = run_node_script(node_script, [
        visual_capture,
        url,
        want_dir.replace(chr(92), '/') if want_dir else "null",
    ])
    # Node yordamchisi papkaga `screenshot_<ts>.png` yozadi; chaqiruvchi
    # aniq fayl yo'lini so'ragan bo'lsa, natijani o'sha yerga ko'chiramiz.
    if res.get("success") and res.get("screenshot_path") and output_path:
        src = res["screenshot_path"]
        try:
            if os.path.isfile(src) and os.path.abspath(src) != os.path.abspath(output_path):
                shutil.copyfile(src, output_path)
            if os.path.isfile(output_path):
                res["screenshot_path"] = os.path.abspath(output_path)
                res["bytes"] = os.path.getsize(output_path)
        except OSError as exc:
            LOGGER.warning("Skrinshot nusxalanmadi (%s -> %s): %s", src, output_path, exc)
    # Soxta muvaffaqiyatni yopish: qaytarilgan yo'l diskda mavjud va bo'sh
    # bo'lmasligi shart. Aks holda chaqiruvchi "success: true" olib, mavjud
    # bo'lmagan dalil yo'lini keyingi bosqichga uzatardi.
    shot_path = res.get("screenshot_path")
    if res.get("success") and shot_path:
        try:
            real_file = os.path.isfile(shot_path) and os.path.getsize(shot_path) > 0
        except OSError:
            real_file = False
        if not real_file:
            return {
                "success": False,
                "tool": "screenshot",
                "url": url,
                "error": (
                    "Skrinshot fayli yaratilmadi yoki bo'sh — natija dalil emas. "
                    f"Qaytarilgan yo'l: {shot_path}"
                ),
                "requested_output": output_path,
            }
    # Agar screenshot muvaffaqiyatli bo'lsa va backend static papkasi mavjud bo'lsa, preview uchun nusxalaymiz
    if res.get("success") and res.get("screenshot_path"):
        src = res.get("screenshot_path")
        static_screenshots = get_static_screenshots_dir()
        os.makedirs(static_screenshots, exist_ok=True)
        dest_filename = os.path.basename(src)
        dest = os.path.join(static_screenshots, dest_filename)
        latest_dest = os.path.join(static_screenshots, "latest.png")
        try:
            shutil.copyfile(src, dest)
            shutil.copyfile(src, latest_dest)
            res["web_preview_url"] = f"/static/screenshots/{dest_filename}"
            res["latest_url"] = "/static/screenshots/latest.png"
        except Exception:
            res["web_preview_url"] = src
    return res

def tool_interact_web(url: str) -> dict:
    """Sahifani tekshiradi, konsol xatolarini va tarmoq statuslarini oladi."""
    try:
        sys.path.insert(0, PLUGIN_SRC)
        from agent_studio.tools.screen import interact_web as as_interact
        i_res = as_interact(url, [])
        return {
            "success": i_res.get("status") == "success",
            "tool": "interact_web",
            "url": url,
            "console_errors": i_res.get("console_errors", []),
            "console_warnings": [],
            "network_failures": i_res.get("network_failures", []),
            "is_clean": len(i_res.get("console_errors", [])) == 0 and len(i_res.get("network_failures", [])) == 0
        }
    except Exception as exc:
        LOGGER.debug("Playwright inspect ishlamadi, Node fallback ishlatiladi: %s: %s", type(exc).__name__, exc)

    node_script = """
    const { probeRuntimeHealth } = require(process.argv[2]);
    const url = process.argv[3];
    probeRuntimeHealth(url)
        .then(res => console.log(JSON.stringify({
            success: true,
            tool: "interact_web",
            url: url,
            console_errors: res.console_errors || [],
            console_warnings: res.console_warnings || [],
            network_failures: res.network_failures || [],
            is_clean: res.is_clean
        })))
        .catch(err => console.log(JSON.stringify({
            success: false,
            tool: "interact_web",
            url: url,
            error: err.message || String(err)
        })));
    """
    return run_node_script(
        node_script,
        [PLUGIN_LIB.replace(chr(92), '/') + "/browserDiagnostics.js", url],
    )

# run_process tomonidan boshlangan jarayonlarning HAQIQIY chiqishi.
# Avval Popen handle'lari tashlab yuborilardi va get_logs doimiy
# "No active process errors reported" degan soxta matn qaytarardi.
_PROCESS_REGISTRY: Dict[str, Dict[str, Any]] = {}
_PROCESS_LOCK = threading.Lock()
_MAX_LOG_LINES = 500
_MAX_TRACKED_PROCESSES = 50
# tools.py har tool chaqiruvida alohida Python jarayoni sifatida ishga tushadi.
# Shuning uchun registry faqat xotirada emas, umumiy vaqtinchalik faylda ham saqlanadi.
_REGISTRY_PATH = os.path.join(tempfile.gettempdir(), "nexus_process_registry.json")


def _load_process_registry() -> None:
    """Oldingi CLI chaqiruvining jarayon loglarini diskdan o'qish."""
    if not os.path.isfile(_REGISTRY_PATH):
        return
    try:
        with open(_REGISTRY_PATH, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        LOGGER.warning("Jarayon registry fayli o'qilmadi: %s", exc)
        return
    if not isinstance(data, dict):
        return
    with _PROCESS_LOCK:
        for pid, rec in data.items():
            existing = _PROCESS_REGISTRY.get(pid)
            if existing and existing.get("proc") is not None:
                continue  # tirik jarayon obyekti disk nusxasidan ustun
            if not isinstance(rec, dict):
                continue
            _PROCESS_REGISTRY[pid] = {
                "proc": None,
                "command": str(rec.get("command") or ""),
                "events": deque(rec.get("events") or [], maxlen=_MAX_LOG_LINES),
                "started_at": float(rec.get("started_at") or 0),
                "returncode": rec.get("returncode"),
            }


def _save_process_registry() -> None:
    """Registry ni atomik tarzda diskka yozish (xatolik yutulmaydi)."""
    with _PROCESS_LOCK:
        items = sorted(
            _PROCESS_REGISTRY.items(),
            key=lambda kv: kv[1].get("started_at", 0),
            reverse=True,
        )[:_MAX_TRACKED_PROCESSES]
        snapshot = {
            pid: {
                "command": entry.get("command", ""),
                "started_at": entry.get("started_at", 0),
                "events": list(entry.get("events") or [])[-_MAX_LOG_LINES:],
                "returncode": entry.get("returncode")
                if entry.get("proc") is None
                else entry["proc"].poll(),
            }
            for pid, entry in items
        }
        stale = [pid for pid in _PROCESS_REGISTRY if pid not in snapshot]
        for pid in stale:
            _PROCESS_REGISTRY.pop(pid, None)
    try:
        tmp_path = _REGISTRY_PATH + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as handle:
            json.dump(snapshot, handle, ensure_ascii=False)
        os.replace(tmp_path, _REGISTRY_PATH)
    except OSError as exc:
        LOGGER.warning("Jarayon registry fayli yozilmadi: %s", exc)


def _capture_process_stream(proc: subprocess.Popen, stream, key: str) -> None:
    """Jarayon chiqishini cheklangan buferga oqim bo'yicha yozadi."""
    try:
        for line in iter(stream.readline, ""):
            with _PROCESS_LOCK:
                entry = _PROCESS_REGISTRY.get(str(proc.pid))
                if entry is None:
                    return
                entry["events"].append({"stream": key, "line": line.rstrip()})
            _save_process_registry()
    except Exception as exc:  # o'qish xatosi loglanadi, jim yutilmaydi
        LOGGER.warning("Jarayon %s %s oqimi o'qilmadi: %s", proc.pid, key, exc)
    finally:
        stream.close()
        _save_process_registry()


def tool_run_process(command: str) -> dict:
    """Tizim jarayonini ishga tushiradi va uning chiqishini saqlaydi."""
    try:
        proc = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        entry = {
            "proc": proc,
            "command": command,
            "events": deque(maxlen=_MAX_LOG_LINES),
            "started_at": time.time(),
        }
        with _PROCESS_LOCK:
            _PROCESS_REGISTRY[str(proc.pid)] = entry
        capture_threads = []
        for key, stream in (("stdout", proc.stdout), ("stderr", proc.stderr)):
            thread = threading.Thread(
                target=_capture_process_stream,
                args=(proc, stream, key),
                daemon=True,
            )
            thread.start()
            capture_threads.append(thread)
            entry[key + "_thread"] = thread
        # Qisqa umrli jarayonlarda CLI chiqib ketishidan oldin chiqishni yozib olamiz.
        # Uzoq ishlaydigan jarayonlar kutmaydi (faqat qisqa pauza).
        try:
            proc.wait(timeout=0.3)
        except subprocess.TimeoutExpired:
            LOGGER.debug(
                "Jarayon %s 0.3s ichida tugamadi, log oqimi fonda davom etadi",
                proc.pid,
            )
        for thread in capture_threads:
            thread.join(timeout=0.5)
        _save_process_registry()
        return {
            "success": True,
            "tool": "run_process",
            "pid": proc.pid,
            "command": command,
            "message": f"Process started with PID {proc.pid}",
        }
    except Exception as e:
        return {"success": False, "tool": "run_process", "error": str(e)}


def tool_get_logs(pid_or_name: str = None) -> dict:
    """Boshlangan jarayonning haqiqiy stdout/stderr chiqishini qaytaradi."""
    _load_process_registry()
    with _PROCESS_LOCK:
        target = str(pid_or_name).strip() if pid_or_name is not None else ""
        if target:
            entry = _PROCESS_REGISTRY.get(target)
            if entry is None:
                entry = next(
                    (e for e in _PROCESS_REGISTRY.values() if target in e["command"]),
                    None,
                )
            if entry is None:
                return {
                    "success": False,
                    "tool": "get_logs",
                    "target": target,
                    "error": f"Jarayon topilmadi: {target}",
                }
            chosen = [(target, entry)]
        else:
            chosen = list(_PROCESS_REGISTRY.items())

        if not chosen:
            return {
                "success": True,
                "tool": "get_logs",
                "target": "system",
                "logs": "Faol jarayon yo'q.",
                "error_count": 0,
                "processes": [],
            }

        all_events: List[Dict[str, str]] = []
        processes = []
        for key, item in chosen:
            all_events.extend(list(item["events"]))
            processes.append({
                "pid": key,
                "command": item["command"],
                "lines": len(item["events"]),
                "returncode": (
                    item["proc"].poll() if item.get("proc") is not None
                    else item.get("returncode")
                ),
            })

    error_count = sum(
        1 for e in all_events
        if e["stream"] == "stderr" or "error" in e["line"].lower() or "traceback" in e["line"].lower()
    )
    logs = "\n".join(f"[{e['stream']}] {e['line']}" for e in all_events)
    return {
        "success": True,
        "tool": "get_logs",
        "target": target or "all",
        "logs": logs,
        "error_count": error_count,
        "processes": processes,
    }

def _parse_timestamp(value: object) -> Optional[float]:
    """Datetime/ISO/epoch -> epoch soniyasi. Noto'g'ri format -> None."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    try:
        return float(raw)
    except ValueError:
        # Soniyalik ko'rinish emas — ISO formatini sinab ko'ramiz.
        LOGGER.debug("Vaqt belgisi son emas, ISO sinovda: %r", raw[:80])
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except ValueError:
        LOGGER.debug("Vaqt belgisi parserlanmadi: %r", raw[:80])
        return None


def _task_started_at() -> Optional[float]:
    """cli_runner vazifani boshlagan vaqt (env orqali uzatiladi)."""
    return _parse_timestamp(os.environ.get("CONDUIT_TASK_STARTED_AT"))


def _local_file_path(value: object) -> str:
    """`file:///E:/...` kabi dalil URL'ini mahalliy fayl yo'liga aylantiradi."""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if text.lower().startswith("file://"):
        text = unquote(text[7:])
        if re.match(r"^/[A-Za-z]:", text):
            text = text[1:]
        text = os.path.normpath(text.replace("/", os.sep))
    return text


def _fresh_evidence_issue(evidence: dict, screenshot_paths: list) -> Optional[str]:
    """Dalil joriy vazifa boshlanganidan keyin yaratilganini tekshiradi.

    Server yozgan marker mavjud bo'lsa, fayl vaqti ``st_mtime_ns`` bilan
    solishtiriladi — DB ISO matni yoki soat farqiga ishonilmaydi.
    """
    marker_ns = None
    task_id = evidence.get("task_id") if isinstance(evidence, dict) else None
    workspace = evidence.get("workspace") if isinstance(evidence, dict) else None
    if task_id and workspace:
        try:
            import evidence_gate
            marker_ns = evidence_gate.task_start_ns(str(task_id), str(workspace))
        except (ImportError, OSError, ValueError):
            marker_ns = None
    started = _task_started_at() if marker_ns is None else marker_ns / 1_000_000_000
    if started is None:
        return None

    captured = None
    for key in ("captured_at", "generated_at", "created_at", "timestamp"):
        if key in evidence:
            captured = _parse_timestamp(evidence[key])
            if captured is not None:
                break
    # 5 soniyalik bardosh: vaqt belgilari/fayl tizimi orasidagi kichik farq.
    if captured is not None and captured < started - 5:
        return "Dalil eski: yaratilgan vaqti joriy vazifa boshlanishidan oldin."

    existing = []
    for value in screenshot_paths:
        local = _local_file_path(value)
        if local and os.path.isfile(local):
            existing.append(local)
    if existing:
        if marker_ns is not None:
            stale = [p for p in existing if os.stat(p).st_mtime_ns < marker_ns - 5_000_000_000]
        else:
            stale = [p for p in existing if os.path.getmtime(p) < started - 5]
        if stale:
            return f"Dalil eski: {len(stale)} ta fayl joriy vazifadan oldin yaratilgan."
        return None

    if captured is None:
        return "Dalil vaqti ko'rsatilmagan: captured_at yoki mavjud artefakt fayli kerak."
    return None


def _evidence_reports_failure(evidence: object) -> Optional[str]:
    """Dalil matni bajarilmagan ishni ko'rsatsa, sababni qaytaradi.

    Evaluator faqat fayl mavjudligini ko'radi, matn mazmunini emas. Natijada
    "video_render xato: kirish fayli kerak" kabi dalil PASS olardi. Bu yerda
    aniq muvaffaqiyatsizlik belgilarini qidiramiz. Faqat SHAKL bo'yicha
    tekshiriladi — mazmunni talqin qilmaymiz, shuning uchun soxta FAIL
    ehtimoli past.
    """
    if not isinstance(evidence, dict):
        return None
    parts = []
    for key in ("evidence", "output", "result", "summary", "log"):
        value = evidence.get(key)
        if isinstance(value, str) and value.strip():
            parts.append(value)
    if not parts:
        return None
    text = "\n".join(parts).lower()
    # `check_goal` o'zi plugin topilmasa shu diagnostika satrini yozadi va
    # Node evaluator bilan davom etadi. Bu — ichki ogohlantirish, vazifa
    # muvaffaqiyatsizligi emas; aks holda har bir PASS dalil "ishlamadi"
    # so'zi uchun soxta FAIL oladi.
    text = re.sub(r"(?m)^.*agent_studio plugin ishlamadi.*$", "", text)

    def _looks_like_code(line: str) -> bool:
        """Agent o'qigan manba kodi/qoralamasi natija satri emas."""
        head = line.lstrip()
        if not head:
            return True
        if head.startswith(("#", "//", "/*", "*/", "*", "```", '"""', "'''", "}")):
            return True
        if re.match(
            r"^(def|class|import|from|return|if|elif|else|for|while|with|try|except|raise|yield|async|await|@)\b",
            head,
        ):
            return True
        if " = " in head and not head.startswith(("amal:", "verdict:")):
            return True
        if "logger." in head or ".warning(" in head or ".error(" in head:
            return True
        return False

    clean_lines = []
    for raw_line in text.splitlines():
        # Kod ichidagi izohlar (`# eski xato: ...`) natija emas.
        line = re.sub(r"\s+#.*$", "", raw_line).strip()
        line = re.sub(r"\s+//.*$", "", line).strip()
        if _looks_like_code(line):
            continue
        clean_lines.append(line)
    text = "\n".join(clean_lines)

    # "xato:" / "error:" bilan boshlangan yoki tugagan aniq nosozlik satri.
    # `topilmadi`/`not found` ataylab YO'Q: ular muvaffaqiyatli natijada ham
    # uchraydi ("eski fayl topilmadi -> yangisi yaratildi") va soxta FAIL beradi.
    failure_patterns = (
        r"\bxato\s*:",             # "gen_image xato:", "video_render xato:"
        r"\berror\s*:",
        r"\bfailed\b",
        r"\bmuvaffaqiyatsiz\b",
        r"\bishlamadi\b",
        r"\btraceback \(most recent call last\)",
        r"\bexception\b",
        r"\bcrash(ed)?\b",
        r"\bkirish (?:video |audio )?fayli kerak\b",  # video_render aniq matni
    )
    for pattern in failure_patterns:
        match = re.search(pattern, text)
        if match:
            # Xato satridan qisqa parcha — hisobotda ko'rinadigan dalil.
            start = max(0, match.start() - 40)
            snippet = text[start:match.end() + 80].replace("\n", " ").strip()
            return f"Dalil bajarilmagan ishni ko'rsatadi: ...{snippet}..."

    # Aniq yaroqsiz natija bayroqlari.
    for key in ("success", "ok", "passed"):
        if evidence.get(key) is False:
            return f"Dalil `{key}: false` deb belgilangan — PASS berilmaydi."
    return None


def _builtin_goal_evaluator(goal_text: str, evidence: dict) -> dict:
    """Repo ichidagi deterministik evaluator — tashqi plugin zaxirasi.

    `goalEvaluator.js` foydalanuvchining global Gemini plagin papkasida yashaydi
    (`~/.gemini/config/plugins/...`). Toza checkout'da va CI'da u yo'q, natijada
    `tool_check_goal` `verdict` maydonisiz qaytarardi va PASS/FAIL darvozasi
    butunlay ishlamay qolardi. Bu funksiya o'sha shartnomani takrorlaydi:
    dalil matnida xato belgisi bo'lmasa PASS, aks holda NEEDS_FIX.
    """
    screenshots = evidence.get("screenshots")
    if screenshots is None:
        screenshots = evidence.get("screenshot")
    if isinstance(screenshots, str):
        screenshots = [screenshots]
    if not isinstance(screenshots, list):
        screenshots = []

    logs = evidence.get("logs") or ""
    audio_stats = evidence.get("audio_stats") or evidence.get("audio") or None
    loop_count = evidence.get("loop_iteration") or 1

    issues: list = []
    error_indicators = (
        "Error:", "Exception:", "TypeError", "ReferenceError", "SyntaxError",
        "UnhandledPromiseRejection", "FATAL", "panic:",
    )
    if isinstance(logs, str):
        for marker in error_indicators:
            if marker in logs:
                issues.append(f'Runtime error detected in logs: "{marker}"')
                break

    if isinstance(audio_stats, dict):
        if audio_stats.get("is_silent"):
            issues.append("Audio is completely silent (level below audible threshold).")
        if audio_stats.get("is_clipped"):
            issues.append("Audio is clipped (distortion at 0 dBFS peak).")

    checks = [
        f"Visual evidence: {'OK' if screenshots else 'none'} ({len(screenshots)} ta)",
        f"Logs: {'OK' if not issues else 'xato bor'}",
        f"Audio: {'N/A' if not audio_stats else 'tekshirildi'}",
    ]

    if issues:
        verdict = "MAX_ITERATIONS_REACHED" if loop_count >= 5 else "NEEDS_FIX"
    else:
        verdict = "PASS"

    summary = (
        f"GOAL: {goal_text}\n"
        f"VERDICT: {verdict}\n"
        f"Dalil: {len(screenshots)} skrinshot, loglar {'toza' if not issues else 'xatoli'}\n"
        + ("Muammolar:\n" + "\n".join(f"  * {i}" for i in issues) if issues else "Muammo yo'q.")
    )
    return {
        "verdict": verdict,
        "goal": goal_text,
        "issues": issues,
        "checks": checks,
        "evidence_summary": summary,
    }


def tool_check_goal(goal_text: str, evidence_json_str: str = "{}") -> dict:
    """
    Agent-studio-plugin goalEvaluator.js orqali maqsad bajarilganini tekshiradi.
    Faqat dalil (skrinshot + toza loglar) bo'lganda PASS beradi!

    EVIDENCE-MANDATORY: dalil bo'sh bo'lsa yoki ko'rsatilgan skrinshot fayli
    diskda mavjud bo'lmasa PASS qaytarilmaydi — oldin bunday holatlarda ham
    PASS chiqarar edi va agentlar ish qilmay PASS yig'ardi.
    """
    try:
        evidence = json.loads(evidence_json_str) if isinstance(evidence_json_str, str) else evidence_json_str
    except Exception:
        evidence = {"screenshot": str(evidence_json_str)}

    # Bo'sh dalilni aniqlash: dict bo'sh yoki faqat bo'sh qiymatlar.
    def _has_evidence(ev) -> bool:
        if isinstance(ev, list):
            return len(ev) > 0
        if isinstance(ev, dict):
            if not ev:
                return False
            return any(isinstance(v, str) and v.strip() for v in ev.values()) or any(
                not isinstance(v, str) for v in ev.values()
            )
        return bool(str(ev).strip())

    evidence_present = _has_evidence(evidence)
    if not evidence_present:
        # ESKI XATO: bo'sh dalil bo'lsa test_screenshot.png / latest.png kabi
        # oldingi vazifalardan qolgan fayllarga tashlanar va ularni "yangi dalil"
        # deb PASS qaytarar edi. Endi buning aksi: dalilsiz hech qachon PASS yo'q.
        return {
            "success": True,
            "tool": "check_goal",
            "verdict": "FAIL",
            "goal": goal_text,
            "issues": ["Dalil taqdim etilmadi (bo'sh evidence). Eski fayllar dalil hisoblanmaydi."],
            "checks": ["Dalilsiz PASS berilmaydi: avval screenshot yoki boshqa artefakt yaratib, yo'lini evidence'ga kiriting."],
            "evidence_summary": "Dalil yo'q.",
        }

    # Ko'rsatilgan skrinshot fayllari HAQIQATAN diskda borligini tekshiramiz.
    # Faqat bo'sh qiymatlarni tekshirish etarli emas: {"screenshot": "test.png"}
    # to'ldirilgan ko'rinadi, lekin fayl yo'q — bu holatda evaluator PASS berardi.
    screenshots = evidence.get("screenshots") if isinstance(evidence, dict) else None
    if screenshots is None and isinstance(evidence, dict):
        screenshots = evidence.get("screenshot")
    if isinstance(screenshots, str):
        screenshots = [screenshots]
    if not isinstance(screenshots, list):
        screenshots = []

    def _evidence_file_exists(path: object) -> bool:
        if not isinstance(path, str) or not path.strip():
            return False
        p = _local_file_path(path)
        if p.startswith(("http://", "https://", "data:")):
            return True  # URL/data-URI — evaluator o'zi tekshiradi
        if os.path.isfile(p):
            return True
        # Nisbiy nom skrinshotlar papkasida saqlangan bo'lishi mumkin
        return os.path.isfile(os.path.join(get_static_screenshots_dir(), p))

    missing_files = [p for p in screenshots if not _evidence_file_exists(p)]
    if missing_files:
        return {
            "success": True,
            "tool": "check_goal",
            "verdict": "FAIL",
            "goal": goal_text,
            "issues": [f"Dalil fayli topilmadi: {p}" for p in missing_files],
            "checks": ["Dalil (skrinshot) fayli mavjud bo'lmagani uchun PASS berilmaydi."],
            "evidence_summary": f"{len(missing_files)} ta dalil fayli diskda topilmadi."
        }

    # 3D artefaktlari uchun qo'shimcha sifat tekshiruvi: render bo'sh/qora
    # bo'lsa yoki model fayli yo'q/bo'sh bo'lsa PASS berilmaydi.
    if isinstance(evidence, dict):
        render_path = evidence.get("render") or evidence.get("blender_render")
        if isinstance(render_path, str) and render_path.strip() and not render_path.startswith(("http://", "https://")):
            if not os.path.isfile(render_path):
                return {
                    "success": True, "tool": "check_goal", "verdict": "FAIL", "goal": goal_text,
                    "issues": [f"Render fayli topilmadi: {render_path}"],
                    "checks": ["3D render dalili diskda mavjud emas."],
                    "evidence_summary": "Render fayli topilmadi.",
                }
            import app_adapter as _app_adapter
            render_check = _app_adapter.validate_render_image(render_path)
            if not render_check.get("valid"):
                return {
                    "success": True, "tool": "check_goal", "verdict": "FAIL", "goal": goal_text,
                    "issues": list(render_check.get("issues") or []),
                    "checks": ["3D render sifat tekshiruvidan o'tmadi."],
                    "evidence_summary": "Render bo'sh, qora yoki juda kichik.",
                }
        model_path = evidence.get("model") or evidence.get("glb")
        if isinstance(model_path, str) and model_path.strip():
            if not os.path.isfile(model_path) or os.path.getsize(model_path) < 1024:
                return {
                    "success": True, "tool": "check_goal", "verdict": "FAIL", "goal": goal_text,
                    "issues": [f"Model fayli topilmadi yoki bo'sh: {model_path}"],
                    "checks": ["3D model dalili haqiqiy fayl bo'lishi shart."],
                    "evidence_summary": "Model fayli yo'q.",
                }
            import app_adapter as _app_adapter
            model_info = _app_adapter.inspect_model_file(model_path)
            if model_path.lower().endswith((".glb", ".gltf")) and int(model_info.get("triangles") or 0) <= 0:
                return {
                    "success": True, "tool": "check_goal", "verdict": "FAIL", "goal": goal_text,
                    "issues": [f"Modelda poligon topilmadi: {model_path}"],
                    "checks": ["GLB/GLTF model geometriyasi bo'sh."],
                    "evidence_summary": "Model geometriyasi bo'sh.",
                }

    fresh_issue = _fresh_evidence_issue(evidence if isinstance(evidence, dict) else {}, screenshots)
    if fresh_issue:
        return {
            "success": True,
            "tool": "check_goal",
            "verdict": "FAIL",
            "goal": goal_text,
            "issues": [fresh_issue],
            "checks": ["Faqat joriy vazifa davomida yaratilgan dalil PASS bo'lishi mumkin."],
            "evidence_summary": fresh_issue,
        }

    # Dalil MATNIDA bajarilmagan ish ko'rsatilgan bo'lsa PASS berilmaydi.
    #
    # Bu eng qimmat nuqson edi: `inst_video` dalili "video_render xato: kamida
    # bitta mavjud kirish video fayli kerak" bo'lsa ham PASS olardi, chunki
    # evaluator faqat fayl bor-yo'qligini ko'rardi. Agent halol yozgan, tizim
    # esa uni muvaffaqiyat deb e'lon qilgan — "soxta PASS" aynan shu.
    failure_issue = _evidence_reports_failure(evidence)
    if failure_issue:
        return {
            "success": True,
            "tool": "check_goal",
            "verdict": "FAIL",
            "goal": goal_text,
            "issues": [failure_issue],
            "checks": ["Dalil matni bajarilmagan ishni ko'rsatadi — PASS berilmaydi."],
            "evidence_summary": failure_issue,
        }

    try:
        sys.path.insert(0, PLUGIN_SRC)
        from agent_studio.tools.goal import check_goal as as_check_goal
        res = as_check_goal(goal_text, evidence)
        verdict = res.get("verdict", "PASS")
        if not evidence_present and verdict == "PASS":
            # Dalilsiz PASS — rubber-stamp. Haqiqiy holat: tekshiruv o'tkazilmadi.
            verdict = "NEEDS_INSPECTION"
            res = dict(res)
            res["warnings"] = list(res.get("warnings", [])) + [
                "Dalil (screenshot/log/fayl) taqdim etilmadi — PASS dalilsiz qabul qilinmaydi."
            ]
        return {
            "success": True,
            "tool": "check_goal",
            "verdict": verdict,
            "goal": res.get("goal", goal_text),
            "issues": res.get("blockers", []),
            "checks": res.get("warnings", []),
            "evidence_summary": res.get("summary", "")
        }
    except Exception as exc:
        # Jim o'tib yubormaslik: import/plugin xatosini ko'rinadigan qilamiz,
        # so'ng Node evaluator'ga qaytamiz.
        LOGGER.warning("check_goal: agent_studio plugin ishlamadi (%s), Node evaluator sinovda", exc)

    node_script = f"""
    const {{ checkGoal }} = require('{PLUGIN_LIB.replace(chr(92), '/')}/goalEvaluator.js');
    try {{
        const goal = process.argv[1];
        const ev = JSON.parse(process.argv[2]);
        const res = checkGoal(goal, ev);
        console.log(JSON.stringify({{
            success: true,
            tool: "check_goal",
            verdict: res.verdict,
            goal: res.goal,
            issues: res.issues || [],
            checks: res.checks,
            evidence_summary: res.evidence_summary
        }}));
    }} catch(e) {{
        console.log(JSON.stringify({{ success: false, tool: "check_goal", error: e.message }}));
    }}
    """
    res = run_node_eval(node_script, [goal_text, json.dumps(evidence)])
    if not isinstance(res, dict) or "verdict" not in res:
        # Node yo'q, plugin fayli yo'q yoki skript yiqildi. Darvoza jim
        # o'tkazib yuborilmaydi: repo ichidagi evaluator bilan HALOL hukm
        # chiqaramiz, xato matni esa ko'rinadigan bo'lib qoladi.
        _err = res.get("error") if isinstance(res, dict) else res
        LOGGER.warning(
            "check_goal: Node/plugin evaluator javob bermadi (%s), ichki evaluator ishlatildi",
            str(_err or "verdict yo'q").strip().splitlines()[0][:160],
        )
        fallback = _builtin_goal_evaluator(goal_text, evidence)
        fallback["success"] = True
        fallback["tool"] = "check_goal"
        if not evidence_present:
            fallback["verdict"] = "NEEDS_INSPECTION"
            fallback["checks"] = list(fallback["checks"]) + [
                "Dalil (screenshot/log/fayl) taqdim etilmadi — PASS dalilsiz qabul qilinmaydi."
            ]
        fallback["evaluator"] = "builtin"
        return fallback

    if not evidence_present and res.get("verdict") == "PASS":
        # Node evaluator ham bo'sh dalilni rubber-stamp qilmasligi shart
        res = dict(res)
        res["verdict"] = "NEEDS_INSPECTION"
        checks = list(res.get("checks") or [])
        checks.append("Dalil (screenshot/log/fayl) taqdim etilmadi — PASS dalilsiz qabul qilinmaydi.")
        res["checks"] = checks
    return res

def tool_blender_headless(script_code: str, model_name: str = "3d_scene", agent_id: str = "sculptor",
                          quality: Optional[str] = None) -> dict:
    """Blender headless 3D sahnasini shakllantiradi va bitta render oladi.

    quality: "preview" (EEVEE, tez) yoki "final" (Cycles, sekin/yuqori sifat).
    `script_code` = "recipe:stul" / "recipe:stol" bo'lsa — tayyor deterministik
    retsept manbasi ishlatiladi (LLM skripti yozilmaydi, 92.11b).
    """
    try:
        import blender_recipes
        recipe_key = blender_recipes.is_recipe_code(script_code)
        if recipe_key:
            script_code = blender_recipes.build_source(recipe_key)
    except Exception as exc:
        LOGGER.warning("blender retsepti o'qilmadi: %s", exc)
    try:
        import app_adapter
        return app_adapter.execute_blender_headless(
            script_code, model_name=model_name, agent_id=agent_id, quality=quality
        )
    except Exception as e:
        return {"success": False, "tool": "blender_headless_exec", "error": str(e)}

def tool_blender_turntable(model_path: str, output_dir: str = None,
                           agent_id: str = "sculptor", frames: int = 60,
                           quality: str = "preview") -> dict:
    """GLB modeldan 360° turntable video (MP4/WebM) va frame sheet render qiladi.

    `backend/render_turntable.py` ni Blender headless rejimida ishga tushiradi:
    60 kadr (6° qadam) atrofida aylanadigan kamera, FFmpeg orqali MP4 (H.264)
    va WebM (VP9) eksport, 8 kadrdan 4x2 frame_sheet.png.
    `quality` — "preview" (1280x720, 64 namunasi) yoki "final" (1920x1080, 128 namunasi).
    """
    model = (model_path or "").strip()
    if not model:
        return {"success": False, "tool": "blender_turntable", "error": "model.glb yo'li bo'sh"}
    if not os.path.isfile(model):
        # Nisbiy nom — agent workspace'idan qidiramiz.
        try:
            candidate = os.path.join(_agent_out_dir(agent_id), os.path.basename(model))
        except Exception as exc:
            LOGGER.warning("agent workspace olinmadi (%s): %s", agent_id, exc)
            candidate = ""
        if candidate and os.path.isfile(candidate):
            model = candidate
        else:
            return {"success": False, "tool": "blender_turntable",
                    "error": f"Model fayli topilmadi: {model_path}"}
    try:
        import app_adapter
        blender_exe = app_adapter.find_app_executable("blender")
    except Exception as exc:
        return {"success": False, "tool": "blender_turntable", "error": f"app_adapter: {exc}"}
    if not blender_exe or not os.path.isfile(blender_exe):
        return {"success": False, "tool": "blender_turntable",
                "error": "Blender topilmadi — turntable render imkonsiz"}
    out_dir = os.path.abspath(output_dir) if output_dir else os.path.join(_agent_out_dir(agent_id), "turntable")
    os.makedirs(out_dir, exist_ok=True)
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "render_turntable.py")
    if not os.path.isfile(script):
        return {"success": False, "tool": "blender_turntable", "error": f"render_turntable.py topilmadi: {script}"}

    try:
        frames_int = min(max(int(frames or 60), 8), 360)
    except (TypeError, ValueError):
        frames_int = 60
    cmd = [blender_exe, "--background", "--python", script, "--", os.path.abspath(model), out_dir]
    env = dict(os.environ)
    env["CONDUIT_TURNTABLE_FRAMES"] = str(frames_int)
    env["CONDUIT_TURNTABLE_QUALITY"] = quality
    start_t = time.time()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=1200, env=env)
    except subprocess.TimeoutExpired:
        return {"success": False, "tool": "blender_turntable", "error": "Turntable render timeout (1200s)"}

    payload = None
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{") and "mp4" in line and "success" in line:
            try:
                payload = json.loads(line)
                break
            except json.JSONDecodeError:
                continue
    if not isinstance(payload, dict) or not payload.get("success"):
        return {"success": False, "tool": "blender_turntable",
                "error": f"Turntable natijasi o'qilmadi (rc={proc.returncode})",
                "log": (proc.stdout or proc.stderr or "")[-600:]}

    mp4_path = payload.get("mp4") or ""
    if not mp4_path or not os.path.isfile(mp4_path) or os.path.getsize(mp4_path) <= 0:
        return {"success": False, "tool": "blender_turntable",
                "error": f"Turntable MP4 yaratilmadi: {mp4_path}"}

    frame_sheet = payload.get("frame_sheet")
    if not frame_sheet or not os.path.isfile(str(frame_sheet)):
        # Blender embedded Python'da PIL bo'lmasligi mumkin — backend PIL bilan yasaymiz.
        try:
            from PIL import Image
            frame_files = sorted(f for f in os.listdir(out_dir)
                                 if f.startswith("frame_") and f.endswith(".png"))
            if frame_files:
                n = len(frame_files)
                idxs = sorted(set(i for i in (0, n // 4, n // 2, 3 * n // 4,
                                               max(0, n - 2), n - 1) if 0 <= i < n))
                imgs = [Image.open(os.path.join(out_dir, frame_files[i])).convert("RGB") for i in idxs]
                w, h = imgs[0].size
                sheet = Image.new("RGB", (w * 3, h * 2), (20, 20, 24))
                for img, pos in zip(imgs, [(0, 0), (w, 0), (2 * w, 0), (0, h), (w, h), (2 * w, h)]):
                    sheet.paste(img, pos)
                frame_sheet = os.path.join(out_dir, "frame_sheet.png")
                sheet.save(frame_sheet, "PNG", optimize=True)
        except Exception as exc:
            LOGGER.warning("frame_sheet yasalmadi: %s", exc)

    return {
        "success": True,
        "tool": "blender_turntable",
        "video_path": mp4_path,
        "mp4_bytes": os.path.getsize(mp4_path),
        "webm_path": payload.get("webm"),
        "webm_bytes": int(payload.get("webm_bytes") or 0),
        "frame_sheet": frame_sheet,
        "frames": payload.get("frames"),
        "quality": quality,
        "output_dir": out_dir,
        "execution_time_seconds": round(time.time() - start_t, 1),
        "evidence": f"turntable MP4 {os.path.getsize(mp4_path)} B, {payload.get('frames')} kadr, sifat {quality}",
    }


def tool_run_script(subagent: str, script_name: str, code: str = None, language: str = "python") -> dict:
    """Subagentning xavfsiz muhiti chegarasida skript yaratadi va ishga tushiradi."""
    try:
        import app_adapter
        if not code:
            code = f"# Auto-generated {language} script by {subagent}\nprint('Execution verified in workspace.')\n"
        return app_adapter.run_isolated_script(subagent, script_name, code, language=language)
    except Exception as e:
        return {"success": False, "tool": "runScript", "error": str(e)}

def tool_figma_sync(file_key: str = "", requirement: str = "", mode: str = "api", agent_id: str = "designer") -> dict:
    """Figma REST API'dan haqiqiy fayl ma'lumotlarini oladi.

    Token yoki file key yo'q bo'lsa `needs_config` qaytaradi; soxta spec yo'q.
    `mode="local"` — token shart emas: lokal spec (frames/tokens) yaraladi,
    `synced: false` (Figma'ga yuborilmagan).
    """
    if (mode or "").strip().lower() in {"local", "offline", "draft"}:
        return tool_figma_local_spec(requirement, file_key, agent_id=agent_id)
    try:
        import app_adapter
        result = app_adapter.get_figma_project_info(file_key, requirement)
        if not result.get("success") and result.get("status") == "needs_config":
            result["hint"] = ("Token bo'lmasa ham ishlaydi: python tools.py figma_sync "
                              "\"\" \"<talab>\" local — lokal spec (synced: false).")
        return result
    except Exception as e:
        return {"success": False, "tool": "figma_sync", "error": str(e)}


def _current_task_id(agent_id: str = "") -> str:
    """Joriy vazifa ID si: avval `CONDUIT_TASK_ID` env, bo'lmasa cwd dan.

    2026-12-23 (hermes engine): Hermes CLI terminal subprocessiga env'ni
    tozalab beradi — `CONDUIT_TASK_ID` bolaga yetib bormaydi va artefaktlar
    `workspaces/<agent>/` ga tushib qolardi. Conduit esa CLI ni
    `cwd=workspaces/<agent>/tasks/<task_id>` bilan ishga tushiradi, shuning
    uchun joriy papkadagi `.../workspaces/<agent>/tasks/<task_id>` naqshidan
    task_id ni aniqlaymiz.
    """
    task_id = (os.environ.get("CONDUIT_TASK_ID") or "").strip()
    if task_id:
        return task_id
    try:
        parts = os.path.abspath(os.getcwd()).replace("\\", "/").split("/")
        if "workspaces" in parts and "tasks" in parts:
            wi = parts.index("workspaces")
            ti = parts.index("tasks")
            if ti == wi + 2 and ti + 1 < len(parts) and parts[ti + 1]:
                if agent_id and parts[wi + 1] != agent_id:
                    return ""
                return parts[ti + 1]
    except (OSError, ValueError) as exc:
        LOGGER.debug("cwd dan task_id aniqlanmadi (%s): %s", agent_id, exc)
    return ""


def _agent_out_dir(agent_id: str) -> str:
    """Artefaktlarni chaqiruvchi agentning o'z workspace'iga saqlash.

    Backend'da ishlaganda workspace_manager orqali absolut yo'l; workspace'ga
    ko'chirilgan nusxada (tools.py standalone) loyiha ildizini __file__ dan
    topamiz. Nisbiy fallback ishlatilmaydi — aks holda CWD'ga bog'liq holda
    workspaces/<agent>/workspaces/<boshqa>/ kabi ichma-ich noto'ri papkalar
    yaratilardi.
    """
    try:
        import workspace_manager
        task_id = _current_task_id(agent_id)
        if task_id:
            try:
                return workspace_manager.get_task_workspace(agent_id, task_id)
            except Exception as exc:
                # Noto'g'ri task ID: izolyatsiya buzilmasin, agent papkasiga qaytamiz.
                LOGGER.warning("Task workspace olinmadi (%s, %s): %s", agent_id, task_id, exc)
        return workspace_manager.get_agent_workspace(agent_id)
    except Exception:
        # tools.py loyihada workspaces/<agent>/tools.py sifatida yashaydi:
        # ildiz = o'z papkasidan ikki pog'ona yuqorida.
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(project_root, "workspaces", agent_id)


def tool_gen_image(prompt: str, width: int = 512, height: int = 512, style: str = "auto", output_path: str = None, agent_id: str = "painter") -> dict:
    """Talab matnidan shakl/rang/son olib, deterministik haqiqiy PNG yaratadi.

    Endi tasodifiy grid chizilmaydi: foydalanuvchi "qizil kub" desa qizil kub,
    "3 ta ko'k shar" desa uchta ko'k shar chiziladi. Artefakt izlanadigan bo'lishi
    uchun talab matni pastki qismda yoziladi.
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return {"success": False, "tool": "gen_image", "error": "PIL o'rnatilmagan"}

    if not (prompt or "").strip():
        return {"success": False, "tool": "gen_image", "error": "Prompt bo'sh"}

    width = max(64, min(2048, int(width)))
    height = max(64, min(2048, int(height)))
    seed = int(hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed)

    import app_adapter
    spec = app_adapter.parse_visual_spec(prompt)
    colors = [tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)) for value in spec["colors"]]
    bg_hex = spec["background"].lstrip("#")
    background = tuple(int(bg_hex[i:i + 2], 16) for i in (0, 2, 4))

    img = Image.new("RGB", (width, height), background)
    draw = ImageDraw.Draw(img)

    # "Tekstura/pattern/abstrakt" so'rovi uchun kub chizish noto'g'ri edi:
    # painter vazifasi rangli naqsh kutadi. Bu tarmoq deterministik marble/noise
    # pattern yaratadi va pastdagi standart kub yo'liga tushmaydi.
    prompt_l = prompt.lower()
    is_texture = any(
        marker in prompt_l
        for marker in ("tekstura", "texture", "pattern", "naqsh", "abstrakt", "abstract", "gradient", "plasma")
    )
    if is_texture:
        import colorsys

        first = colors[0]
        if len(colors) > 1:
            # Foydalanuvchi ikki rangni aniq so'ragan bo'lsa, ikkinchisini
            # hurmat qilamiz; hue-shift faqat bitta rang berilganda ishlaydi.
            second = colors[1]
            if second == first:
                hue, sat, val = colorsys.rgb_to_hsv(*(channel / 255.0 for channel in first))
                second = tuple(int(channel * 255) for channel in colorsys.hsv_to_rgb((hue + 0.38) % 1.0, min(1.0, sat + 0.15), max(0.35, val)))
        else:
            hue, sat, val = colorsys.rgb_to_hsv(*(channel / 255.0 for channel in first))
            second = tuple(int(channel * 255) for channel in colorsys.hsv_to_rgb((hue + 0.38) % 1.0, min(1.0, sat + 0.15), max(0.35, val)))
        pixels = []
        for y in range(height):
            v = y / max(height - 1, 1)
            for x in range(width):
                u = x / max(width - 1, 1)
                wave = (
                    math.sin(9.0 * u + 2.4 * math.sin(6.5 * v))
                    + math.sin(11.0 * v + 2.0 * math.sin(4.5 * u))
                    + 0.55 * math.sin(17.0 * (u + v))
                ) / 2.55
                blend = max(0.0, min(1.0, 0.5 + 0.5 * wave))
                grain = rng.randint(-14, 14)
                pixels.append(tuple(
                    max(0, min(255, int(first[i] * (1.0 - blend) + second[i] * blend) + grain))
                    for i in range(3)
                ))
        img.putdata(pixels)
        out_dir = output_path and os.path.dirname(output_path)
        if not out_dir:
            out_dir = _agent_out_dir(agent_id)
        os.makedirs(out_dir, exist_ok=True)
        fname = os.path.basename(output_path) if output_path else f"gen_{seed % 100000}.png"
        if not fname.lower().endswith((".png", ".jpg")):
            fname += ".png"
        final_path = os.path.join(out_dir, fname)
        img.save(final_path)
        res = {
            "success": True,
            "tool": "gen_image",
            "mode": "texture",
            "prompt": prompt[:120],
            "spec": spec,
            "image_path": os.path.abspath(final_path),
            "width": width,
            "height": height,
            "seed": seed % 100000,
            "bytes": os.path.getsize(final_path),
        }
        try:
            static_dir = get_static_screenshots_dir()
            os.makedirs(static_dir, exist_ok=True)
            dest = os.path.join(static_dir, f"painter_{fname}")
            shutil.copyfile(final_path, dest)
            shutil.copyfile(dest, os.path.join(static_dir, "latest.png"))
            res["web_preview_url"] = f"/static/screenshots/painter_{fname}"
        except Exception as exc:
            LOGGER.debug("Painter preview nusxalanmadi: %s: %s", type(exc).__name__, exc)
        return res

    def shade(color_tuple, factor):
        return tuple(max(0, min(255, int(c * factor))) for c in color_tuple)

    def polygon_points(cx, cy, radius, sides, rotation=0.0):
        """Muntazam ko'pburchak uchlari (math import qilinmagan — lokal)."""
        points = []
        for k in range(sides):
            angle = rotation + 2.0 * math.pi * k / sides
            points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
        return points

    def star_points(cx, cy, outer, inner, spikes=5, rotation=-math.pi / 2):
        points = []
        for k in range(spikes * 2):
            radius = outer if k % 2 == 0 else inner
            angle = rotation + math.pi * k / spikes
            points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
        return points

    # 100.1: shakl chizish yordamchi funksiyaga ajratildi. Ilgari `count == 1`
    # bo'lganda `shapes` ro'yxatining faqat BIRINCHISI chizilardi: "ko'k kvadrat
    # ichida oq doira" so'rovidan faqat ko'k to'rtburchak chiqardi (oq doira
    # umuman yo'q), agent esa baribir PASS olardi. Endi bir nechta shakl
    # ichma-ich (tashqi + markazda ichki) chiziladi; "kvadrat" 1:1 bo'ladi.
    square = bool(spec.get("square"))
    line_w = max(2, width // 180)

    def draw_shape(shape, cx, cy, r, color):
        outline = tuple(min(255, c + 40) for c in color)
        if shape in ("sphere", "shar"):
            # Soddalashtirilgan soya: markazga qarab yorug'roq halqalar.
            for step in range(6, 0, -1):
                rr = max(2, int(r * step / 6))
                tone = 0.82 + 0.18 * (6 - step) / 6
                draw.ellipse(
                    [cx - rr, cy - rr, cx + rr, cy + rr],
                    fill=shade(color, tone),
                )
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=outline, width=line_w)
        elif shape == "circle":
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color, outline=outline, width=line_w)
        elif shape == "triangle":
            draw.polygon(polygon_points(cx, cy, r, 3, rotation=-math.pi / 2),
                         fill=color, outline=outline)
        elif shape == "pentagon":
            draw.polygon(polygon_points(cx, cy, r, 5, rotation=-math.pi / 2),
                         fill=color, outline=outline)
        elif shape == "hexagon":
            draw.polygon(polygon_points(cx, cy, r, 6, rotation=-math.pi / 2),
                         fill=color, outline=outline)
        elif shape == "star":
            draw.polygon(star_points(cx, cy, r, r * 0.42), fill=color, outline=outline)
        elif shape == "rect":
            half_h = r if square else int(r * 0.75)
            draw.rectangle([cx - r, cy - half_h, cx + r, cy + half_h],
                           fill=color, outline=outline, width=line_w)
        elif shape == "cylinder":
            half_h = int(r * 0.75)
            draw.rectangle([cx - r, cy - half_h, cx + r, cy + half_h],
                           fill=color, outline=outline, width=line_w)
            draw.ellipse([cx - r, cy - half_h - r // 3, cx + r, cy - half_h + r // 3],
                         fill=shade(color, 1.25), outline=outline, width=line_w)
        elif shape == "cone":
            draw.polygon([(cx, cy - r), (cx + r, cy + int(r * 0.8)),
                          (cx - r, cy + int(r * 0.8))], fill=color, outline=outline)
            draw.ellipse([cx - r, cy + int(r * 0.8) - r // 4,
                          cx + r, cy + int(r * 0.8) + r // 4],
                         fill=shade(color, 0.8), outline=outline, width=line_w)
        elif shape == "pyramid":
            top = (cx, cy - r)
            left = (cx - r, cy + int(r * 0.8))
            right = (cx + r, cy + int(r * 0.8))
            draw.polygon([top, left, right], fill=color, outline=outline)
            draw.polygon([top, (cx, cy + int(r * 0.45)), right],
                         fill=shade(color, 0.72), outline=outline)
        elif shape == "torus":
            outer = [cx - r, cy - r, cx + r, cy + r]
            draw.ellipse(outer, fill=color, outline=outline, width=line_w)
            inner = int(r * 0.45)
            draw.ellipse([cx - inner, cy - inner, cx + inner, cy + inner],
                         fill=background, outline=shade(color, 0.7), width=line_w)
        else:
            # Kub: old yuz + yuqori va yon tomon soyalari.
            draw.rectangle([cx - r, cy - r, cx + r, cy + r], fill=color, outline=outline, width=line_w)
            dx = max(6, r // 3)
            draw.polygon(
                [(cx - r, cy - r), (cx - r + dx, cy - r - dx), (cx + r + dx, cy - r - dx), (cx + r, cy - r)],
                fill=shade(color, 1.28),
                outline=outline,
            )
            draw.polygon(
                [(cx + r, cy - r), (cx + r + dx, cy - r - dx), (cx + r + dx, cy + r - dx), (cx + r, cy + r)],
                fill=shade(color, 0.68),
                outline=outline,
            )

    count = max(1, min(12, int(spec["count"])))
    shape_names = spec["shapes"]
    if count == 1 and len(shape_names) > 1:
        # Kompozitsiya: "A ichida B" — tashqi shakl katta, ichidagilar markazda.
        margin = max(20, width // 10)
        cx = width // 2
        cy = height // 2
        outer_r = int(min(width - 2 * margin, height) * 0.34)
        draw_shape(shape_names[0], cx, cy, outer_r, colors[0])
        inner_r = int(outer_r * 0.45)
        for j, inner_shape in enumerate(shape_names[1:], start=1):
            draw_shape(inner_shape, cx, cy, inner_r, colors[j % len(colors)])
            inner_r = int(inner_r * 0.55)
    else:
        for index in range(count):
            shape = shape_names[index % len(shape_names)]
            color = colors[index % len(colors)]
            margin = max(20, width // 10)
            cell_w = (width - 2 * margin) / max(count, 1)
            cx = int(margin + cell_w * (index + 0.5))
            cy = height // 2 + rng.randint(-height // 12, height // 12)
            r = int(min(cell_w, height) * 0.34)
            draw_shape(shape, cx, cy, r, color)

    if spec["material"] in ("metal", "glass"):
        draw.line([(width // 8, height // 4), (width - width // 8, height // 4)], fill=(255, 255, 255), width=max(2, width // 200))

    try:
        font = ImageFont.truetype("arial.ttf", max(16, height // 18))
    except OSError:
        font = ImageFont.load_default()
    label = (spec["text"] or prompt)[:60]
    tw = int(draw.textlength(label, font=font))
    th = getattr(font, "size", 16)
    pad = max(6, height // 40)
    x0 = max(pad, (width - tw) // 2 - pad)
    y0 = max(pad, height - th - 2 * pad)
    draw.rectangle([x0 - pad, y0 - pad, x0 + tw + pad, height - pad], fill=(0, 0, 0))
    draw.text((x0, y0), label, fill=(255, 255, 255), font=font)

    out_dir = output_path and os.path.dirname(output_path)
    if not out_dir:
        out_dir = _agent_out_dir(agent_id)
    os.makedirs(out_dir, exist_ok=True)
    fname = os.path.basename(output_path) if output_path else f"gen_{seed % 100000}.png"
    if not fname.lower().endswith((".png", ".jpg")):
        fname += ".png"
    final_path = os.path.join(out_dir, fname)
    img.save(final_path)

    res = {
        "success": True,
        "tool": "gen_image",
        "prompt": prompt[:120],
        "spec": spec,
        "image_path": os.path.abspath(final_path),
        "width": width,
        "height": height,
        "seed": seed % 100000,
        "bytes": os.path.getsize(final_path),
    }
    # Dashboard preview uchun statik nusxa.
    try:
        static_dir = get_static_screenshots_dir()
        os.makedirs(static_dir, exist_ok=True)
        dest = os.path.join(static_dir, f"painter_{fname}")
        shutil.copyfile(final_path, dest)
        shutil.copyfile(dest, os.path.join(static_dir, "latest.png"))
        res["web_preview_url"] = f"/static/screenshots/painter_{fname}"
    except Exception as exc:
        LOGGER.debug("Painter preview nusxalanmadi: %s: %s", type(exc).__name__, exc)
    return res


def _ffmpeg_path() -> Optional[str]:
    return shutil.which("ffmpeg")


VIDEO_EXTENSIONS = ("mp4", "mov", "mkv", "webm", "avi", "m4v")
_AUDIO_EXTENSIONS = ("mp3", "wav", "aac", "m4a", "flac", "ogg")


def extract_media_paths(text: str, extensions: tuple = VIDEO_EXTENSIONS) -> list:
    """Vazifa matnidan haqiqiy media fayl yo'llarini ajratadi.

    Yo'llarda probel va kirill harflar bo'lishi mumkin
    (`C:\\Users\\...\\Проект по умолчанию\\clip.mp4`). Avvalgi regex
    `[\\w.\\-]+[\\\\/]` probelni yo'l belgisi deb bilmasdi va yo'lni birinchi
    probelda kesib tashlardi — natijada `video_render` har doim "kirish fayli
    topilmadi" bilan FAIL bo'lardi. Endi uch bosqichda ajratamiz:
    1) qo'shtirnoq ichidagi yo'llar (eng ishonchli),
    2) absolut Windows yo'llari — probel/kirill bilan,
    3) nisbiy yo'llar (probel yo'q).
    """
    if not text:
        return []
    ext = "|".join(extensions)
    ext_re = re.compile(r"\.(?:" + ext + r")$", re.IGNORECASE)
    found: list = []

    def add(value: str) -> None:
        path = (value or "").strip().strip("\"'`,;()[]").rstrip()
        if path and path not in found:
            found.append(path)

    # 1) Qo'shtirnoq ichidagi yo'llar: "C:\papka nomi\klip.mp4" yoki '...'.
    for match in re.finditer(r'"([^"\r\n]+)"|\'([^\'\r\n]+)\'', text):
        candidate = (match.group(1) or match.group(2) or "").strip()
        if not ext_re.search(candidate):
            continue
        # Qo'shtirnoq ichida izoh ham bo'lishi mumkin: "montaj: /e/vt/klip.mp4".
        # Yo'l prefiksi ("montaj: ") probelli bo'lsa, yo'lni o'sha joydan olamiz.
        start = re.search(r"(?:[A-Za-z]:[\\/]|/)", candidate)
        if start and " " in candidate[: start.start()]:
            candidate = candidate[start.start():].strip()
        add(candidate)

    # 2) Absolut Windows yo'llari. `(?![A-Za-z]:[\\\\/])` keyingi disk harfi
    #    kelganda to'xtaydi — bitta satrdagi bir nechta yo'l to'g'ri bo'linadi.
    abs_pattern = re.compile(
        r"[A-Za-z]:[\\/](?:(?![A-Za-z]:[\\/])[^<>|\r\n])*?\." + r"(?:" + ext + r")(?![A-Za-z0-9])",
        re.IGNORECASE,
    )
    for match in abs_pattern.finditer(text):
        add(match.group(0))

    # 2b) Absolut POSIX yo'llari: /e/vt/klip.mp4, /home/user/klip.mp4.
    #     Avval yo'lning boshidagi "/" faqat nisbiy pattern bilan ushlanib,
    #     kesib tashlanardi ("tmp/vt/a.mp4") va fayl topilmay FAIL bo'lardi.
    posix_abs_pattern = re.compile(
        r"(?<![\w:/.\\-])/(?:(?![A-Za-z]:[\\/])[^\s\"'<>|,;\r\n])*?\." + r"(?:" + ext + r")(?![A-Za-z0-9])",
        re.IGNORECASE,
    )
    for match in posix_abs_pattern.finditer(text):
        add(match.group(0))

    # 3) Nisbiy yo'llar (probel yo'q): workspaces/editor/clip.mp4
    #    Absolut yo'lning bir qismi (`...\conduit\workspaces\editor\x.mp4`)
    #    nisbiy sifatida ham mos keladi; shuning uchun allaqachon topilgan
    #    absolut yo'lning oxiri bilan mos kelsa, tashlab yuboriladi.
    rel_pattern = re.compile(
        r"(?:[\w.\-]+[\\/])+[\w.\-]+\.(?:" + ext + r")(?![A-Za-z0-9])",
        re.IGNORECASE,
    )
    for match in rel_pattern.finditer(text):
        value = match.group(0)
        if re.match(r"^[A-Za-z]:", value) or value.startswith("/"):
            continue
        if any(existing.endswith(value) or existing.endswith(value.replace("/", "\\"))
               or existing.endswith(value.replace("\\", "/")) for existing in found):
            continue
        add(value)

    return found


def _even(value: float, minimum: int = 2) -> int:
    """libx264 uchun juft o'lcham (toq piksel yuqoriligini oldini oladi)."""
    try:
        return max(minimum, int(round(float(value) / 2.0)) * 2)
    except (TypeError, ValueError):
        return minimum


def _probe_video_meta(video_path: str) -> Dict[str, Any]:
    """ffprobe orqali video metama'lumoti: o'lcham, fps, davomiylik, ovoz.

    Video oqimi bo'lmasa (audio-only, buzilgan fayl) bo'sh dict qaytadi —
    montaj bunday faylni kirish sifatida qabul qilmasligi kerak.
    """
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {}
    try:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-print_format", "json",
             "-show_format", "-show_streams", video_path],
            capture_output=True, text=True, timeout=30,
        )
    except subprocess.SubprocessError as exc:
        LOGGER.warning("ffprobe ishlamadi (%s): %s", type(exc).__name__, exc)
        return {}
    if proc.returncode != 0 or not (proc.stdout or "").strip():
        return {}
    try:
        data = json.loads(proc.stdout)
    except (ValueError, TypeError):
        return {}
    if not isinstance(data, dict):
        return {}
    streams = [s for s in (data.get("streams") or []) if isinstance(s, dict)]
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video:
        return {}
    meta: Dict[str, Any] = {
        "width": int(video.get("width") or 0),
        "height": int(video.get("height") or 0),
        "codec_name": video.get("codec_name") or "",
        "profile": video.get("profile") or "",
        "pix_fmt": video.get("pix_fmt") or "",
        "color_space": video.get("color_space") or "",
        "color_transfer": video.get("color_transfer") or "",
        "color_primaries": video.get("color_primaries") or "",
        "bit_rate": int((data.get("format") or {}).get("bit_rate") or 0),
        "has_audio": any(s.get("codec_type") == "audio" for s in streams),
        "duration": 0.0,
        "fps": 0.0,
        "rotation": 0,
    }
    # Telefon kliplarida metadata aylanishi (tags.rotate yoki side_data
    # Display Matrix): 90/180/270 gradusni aniqlaymiz.
    try:
        rot_raw = video.get("tags", {}).get("rotate") or video.get("rotate")
        if rot_raw is not None:
            rotation = int(float(str(rot_raw)))
        else:
            rotation = 0
            for sd in video.get("side_data_list") or []:
                if isinstance(sd, dict) and sd.get("side_data_type") == "Display Matrix":
                    matrix = str(sd.get("displaymatrix") or "")
                    vals = [int(matrix[i:i + 8], 16) for i in range(0, min(len(matrix), 72), 8)]
                    if len(vals) >= 4:
                        import math
                        a = vals[0] / 65536.0
                        c = vals[4] / 65536.0
                        rotation = round(math.degrees(math.atan2(c, a)))
                        break
        meta["rotation"] = rotation % 360
    except (TypeError, ValueError, IndexError):
        meta["rotation"] = 0
    duration = (data.get("format") or {}).get("duration") or video.get("duration")
    try:
        meta["duration"] = round(float(duration), 3) if duration else 0.0
    except (TypeError, ValueError):
        meta["duration"] = 0.0
    rate = str(video.get("avg_frame_rate") or video.get("r_frame_rate") or "0/1")
    try:
        num, _, den = rate.partition("/")
        meta["fps"] = round(float(num) / float(den or 1), 3)
    except (TypeError, ValueError, ZeroDivisionError):
        meta["fps"] = 0.0
    return meta


def _montage_target_size(metas: List[Dict[str, Any]], max_dim: int) -> tuple:
    """Chiqish o'lchami: eng katta klip o'lchami, `max_dim` bilan cheklangan.

    Avval 1280x720 qattiq kodlangan edi: 1080p/4K manba kichraytirilar va
    vertikal (9:16) klip kadr o'rtasida ingichka chiziq bo'lib qolardi.
    """
    best = max(metas, key=lambda m: int(m.get("width") or 0) * int(m.get("height") or 0))
    width = _even(best.get("width") or 1280)
    height = _even(best.get("height") or 720)
    limit = max(int(max_dim or 0), 16)
    scale = min(1.0, float(limit) / float(max(width, height)))
    if scale < 1.0:
        width, height = _even(width * scale), _even(height * scale)
    return width, height


def _probe_video_frames(video_path: str) -> int:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return 0
    try:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=nb_frames", "-of", "csv=p=0", video_path],
            capture_output=True, text=True, timeout=30,
        )
        return int(str(proc.stdout).strip().splitlines()[0]) if proc.returncode == 0 and proc.stdout.strip() else 0
    except (ValueError, IndexError, subprocess.SubprocessError) as exc:
        LOGGER.warning("Video kadrlari aniqlanmadi (%s): %s", type(exc).__name__, exc)
        return 0


def tool_video_render(spec: str, duration: float = 3.0, output_path: str = None,
                      fmt: str = "mp4", inputs: list = None, audio_path: str = None,
                      max_dimension: int = 0, transition: str = "",
                      transition_seconds: float = 0.5, music_path: str = None,
                      music_volume: float = 0.25, duck: bool = True,
                      quality: str = "balanced") -> dict:
    """Haqiqiy kirish videolaridan FFmpeg bilan montaj qiladi (ovoz bilan).

    `spec` ichidagi video fayl yo'llari yoki `inputs` ishlatiladi. Kirish
    fayli bo'lmasa soxta gradient yaratilmaydi — halol FAIL qaytariladi.

    - `duration` — HAR BIR klip uchun maksimal soniya (0 = to'liq uzunlik).
    - Chiqish o'lchami eng katta klipdan olinadi (`max_dimension` yoki
      `NEXUS_MONTAGE_MAX_DIM`, standart 1920) — vertikal klip ham to'g'ri
      nisbatda qoladi.
    - Klip ovozi saqlanadi; ovozsiz kliplar jim audio bilan to'ldiriladi.
    - `transition` (masalan `fade`, `dissolve`, `wipeleft`) berilsa kliplar
      `xfade` + `acrossfade` bilan kesishadi; standart holat — qattiq kesim.
    - `music_path` berilsa musiqa klip ovozi ostiga aralashtiriladi va
      `duck=True` bo'lsa klip ovozi chiqqanda avtomatik pasaytiriladi.
    - `audio_path` berilsa u klip ovozlari o'rnini butunlay bosadi.
    - Natija ffprobe bilan tekshiriladi (o'lcham, davomiylik, ovoz).
    """
    if not (spec or "").strip():
        return {"success": False, "tool": "video_render", "error": "Spec bo'sh"}

    # Kirish fayllarini FFmpeg'dan OLDIN tekshiramiz: foydalanuvchi klip
    # bermagan bo'lsa, "FFmpeg topilmadi" xabari yashirib qo'ymasin.
    candidates = list(inputs or []) + extract_media_paths(spec)
    sources = []
    for path in candidates:
        if not isinstance(path, str) or not path.strip():
            continue
        p = path.strip().strip("\"'`,;()")
        if p.startswith(("http://", "https://")) or p in sources:
            continue
        sources.append(p)
    valid: List[str] = []
    for p in sources:
        if os.path.isfile(p) and os.path.getsize(p) > 0:
            valid.append(p)
            continue
        # 83.4: nisbiy nom vazifa papkasida yo'q bo'lsa, umumiy _inputs dan qidiriladi.
        if not os.path.isabs(p):
            try:
                import workspace_manager

                resolved = workspace_manager.resolve_input(p)
            except (ValueError, OSError):
                resolved = ""
            if resolved and os.path.getsize(resolved) > 0:
                valid.append(resolved)
    if not valid:
        return {
            "success": False,
            "tool": "video_render",
            "error": (
                "Haqiqiy montaj uchun kamida bitta mavjud kirish video fayli kerak. "
                f"Topilmadi: {sources[:3] or 'yo‘q'}. Soxta gradient video yaratilmaydi."
            ),
            "input_candidates": sources[:10],
        }

    ffmpeg = _ffmpeg_path()
    if not ffmpeg:
        return {
            "success": False,
            "tool": "video_render",
            "error": "FFmpeg topilmadi (PATH'da yo'q). O'rnatish: winget install Gyan.FFmpeg",
        }

    workdir = output_path and os.path.dirname(output_path) or _agent_out_dir("editor")
    os.makedirs(workdir, exist_ok=True)
    out_name = os.path.basename(output_path) if output_path else "montage.mp4"
    if not out_name.endswith((".mp4", ".gif")):
        out_name += ".mp4"
    out_path = os.path.join(workdir, out_name)

    # Kirish metama'lumoti: o'lcham/fps/davomiylik/ovoz bor-yo'qligi.
    metas: List[Dict[str, Any]] = []
    usable: List[str] = []
    skipped: List[Dict[str, Any]] = []
    for path in valid:
        meta = _probe_video_meta(path)
        if meta.get("width") and meta.get("height"):
            metas.append(meta)
            usable.append(path)
        else:
            skipped.append({"path": path, "reason": "video oqimi yo'q yoki fayl o'qilmadi"})
    if not usable:
        return {
            "success": False,
            "tool": "video_render",
            "error": (
                "Kirish fayllarida o'qiladigan video oqimi yo'q: "
                f"{', '.join(os.path.basename(s['path']) for s in skipped[:3])}"
            ),
            "skipped": skipped[:10],
        }

    # Metadata aylanishi (telefon kliplarda 90/180/270 gradus): pikselni
    # transpose filtri bilan to'g'rilaymiz va o'lchamlarni almashtiramiz,
    # shunda vertikal klip kichrayib chiqmaydi va qat'iy qora qatori bo'lmaydi.
    _TRANSPOSE = {90: "1", 180: "hflip,vflip", 270: "2"}
    for meta in metas:
        try:
            meta["rotation"] = int(meta.get("rotation") or 0) % 360
        except (TypeError, ValueError):
            meta["rotation"] = 0
        if meta["rotation"] in _TRANSPOSE:
            meta["width"], meta["height"] = (
                int(meta.get("height") or 0),
                int(meta.get("width") or 0),
            )
    _HAS_ZSCALE = False
    try:
        _flt = subprocess.run(
            [ffmpeg, "-hide_banner", "-filters"],
            capture_output=True, text=True, timeout=30,
        ).stdout
        _HAS_ZSCALE = ("zscale" in _flt) and ("tone" in _flt)
    except (OSError, subprocess.SubprocessError):
        _HAS_ZSCALE = False

    is_gif = out_name.endswith(".gif")
    quality = (quality or "balanced").strip().lower()
    if quality not in {"fast", "balanced", "high"}:
        quality = "balanced"
    _enc_preset, _enc_crf = "veryfast", "20"
    try:
        max_dim = int(max_dimension or os.environ.get("NEXUS_MONTAGE_MAX_DIM") or 0)
    except (TypeError, ValueError):
        max_dim = 0
    width, height = _montage_target_size(metas, max_dim or (480 if is_gif else 1920))

    # fps: manba kliplar orasidagi eng yuqori qiymat (24-60 oralig'ida),
    # shunda 30/60fps material sekinlashtirilmaydi.
    source_fps = max([float(m.get("fps") or 0.0) for m in metas] + [0.0])
    fps = int(min(max(round(source_fps) if source_fps else 24, 24), 60))

    # `duration` — HAR BIR klip uchun yuqori chegara (0 = to'liq uzunlik).
    limit = max(float(duration or 0.0), 0.0)
    clip_seconds: List[float] = []
    for meta in metas:
        seconds = float(meta.get("duration") or 0.0)
        clip_seconds.append(min(seconds, limit) if (limit > 0 and seconds > 0) else seconds)

    audio_source = None
    if audio_path and os.path.isfile(audio_path) and os.path.getsize(audio_path) > 0:
        audio_source = audio_path

    music_source = None
    if music_path and os.path.isfile(music_path) and os.path.getsize(music_path) > 0:
        music_source = music_path
    try:
        music_gain = min(max(float(music_volume), 0.0), 2.0)
    except (TypeError, ValueError):
        music_gain = 0.25

    # O'tishlar (xfade): faqat foydalanuvchi so'rasa. Kesish davomiyligi eng
    # qisqa klipning yarmidan oshmaydi va 2s bilan cheklanadi — aks holda
    # xfade offset manfiy bo'lib filtergraph buziladi.
    transition_name = (transition or "").strip().lower()
    if transition_name in {"none", "cut", "qattiq", "yo'q"}:
        transition_name = ""
    fade_seconds = 0.0
    if transition_name and len(metas) > 1 and all(s > 0 for s in clip_seconds):
        try:
            fade_seconds = float(transition_seconds or 0.5)
        except (TypeError, ValueError):
            fade_seconds = 0.5
        shortest = min(clip_seconds)
        fade_seconds = min(max(fade_seconds, 0.1), 2.0, shortest / 2.0)
    if fade_seconds <= 0:
        transition_name = ""

    # Kutilgan yakuniy davomiylik: kesishmalar umumiy vaqtni qisqartiradi.
    total_seconds = sum(s for s in clip_seconds if s > 0)
    if transition_name and len(clip_seconds) > 1:
        total_seconds -= fade_seconds * (len(clip_seconds) - 1)
    total_seconds = max(total_seconds, 0.0)

    cmd = [ffmpeg, "-y"]
    for p in usable:
        cmd += ["-i", p]
    next_input = len(usable)
    audio_index = None
    if audio_source and not is_gif:
        audio_index = next_input
        cmd += ["-i", audio_source]
        next_input += 1
    music_index = None
    if music_source and not is_gif and not audio_source:
        music_index = next_input
        cmd += ["-i", music_source]
        next_input += 1

    # Ovozsiz kliplar uchun jim (silent) audio qo'shamiz — aks holda concat
    # a=1 bo'lganda ovozli va ovozsiz kliplarni birga ulab bo'lmaydi.
    filters: List[str] = []
    silence_index: Dict[int, int] = {}
    if not is_gif and not audio_source:
        for idx, meta in enumerate(metas):
            if meta.get("has_audio"):
                continue
            seconds = max(clip_seconds[idx] or 0.0, 0.1)
            cmd += ["-f", "lavfi", "-t", f"{seconds:.3f}", "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=48000"]
            silence_index[idx] = next_input
            next_input += 1

    for idx in range(len(metas)):
        chain: List[str] = []
        if limit > 0:
            chain.append(f"trim=start=0:end={limit:.3f}")
        chain += [
            "setpts=PTS-STARTPTS",
            f"fps={fps}",
        ]
        if meta.get("rotation") in (90, 270):
            chain.append("transpose=" + _TRANSPOSE[int(meta["rotation"])])
        hdr = str(meta.get("color_transfer") or "") in {
            "smpte2084", "smpte2086", "smpte428", "arib-std-b67",
        }
        chain += [
            f"scale={width}:{height}:force_original_aspect_ratio=increase",
            f"crop={width}:{height}",
            "setsar=1",
        ]
        if hdr and _HAS_ZSCALE:
            chain += [
                "zscale=transfer=linear",
                "tone=hable",
                "zscale=primaries=bt709:matrix=bt709:transfer=bt709",
            ]
        chain.append("format=yuv420p")
        filters.append(f"[{idx}:v]" + ",".join(chain) + f"[v{idx}]")

    if not is_gif and not audio_source:
        # Har bir klip ovozi: tekshirilgan davomiylikka trim, qisqa ovoz
        # `apad` bilan to'ldiriladi, keyin 48kHz stereo AAC uchun tekislanadi.
        for idx, meta in enumerate(metas):
            seconds = clip_seconds[idx]
            if idx in silence_index:
                chain = []
                if seconds > 0:
                    chain.append(f"atrim=start=0:end={seconds:.3f}")
                chain += ["asetpts=PTS-STARTPTS", "aresample=48000",
                          "aformat=sample_fmts=fltp:channel_layouts=stereo"]
                filters.append(f"[{silence_index[idx]}:a]" + ",".join(chain) + f"[a{idx}]")
                continue
            chain = []
            if limit > 0:
                chain.append(f"atrim=start=0:end={limit:.3f}")
            chain.append("asetpts=PTS-STARTPTS")
            if seconds > 0:
                chain.append(f"apad=whole_dur={seconds:.3f}")
            chain += ["aresample=48000", "aformat=sample_fmts=fltp:channel_layouts=stereo"]
            filters.append(f"[{idx}:a]" + ",".join(chain) + f"[a{idx}]")

    # Har bir trim zanjirining chiqishi [vN]/[aN] bilan belgilangan; keyingi
    # bosqich ularni shu tartibda iste'mol qiladi (concat yoki xfade).
    if transition_name and len(metas) > 1:
        previous = "[v0]"
        cumulative = clip_seconds[0]
        for idx in range(1, len(metas)):
            offset = max(cumulative - fade_seconds, 0.0)
            label = "[vout]" if idx == len(metas) - 1 else f"[vx{idx}]"
            filters.append(
                f"{previous}[v{idx}]xfade=transition={transition_name}"
                f":duration={fade_seconds:.3f}:offset={offset:.3f}{label}"
            )
            previous = label
            cumulative += clip_seconds[idx] - fade_seconds
    else:
        concat_inputs = "".join(f"[v{i}]" for i in range(len(metas)))
        filters.append(f"{concat_inputs}concat=n={len(metas)}:v=1:a=0[vout]")

    audio_out = None
    if not is_gif and not audio_source:
        if transition_name and len(metas) > 1:
            previous = "[a0]"
            for idx in range(1, len(metas)):
                label = "[aout]" if idx == len(metas) - 1 else f"[ax{idx}]"
                filters.append(
                    f"{previous}[a{idx}]acrossfade=d={fade_seconds:.3f}:c1=tri:c2=tri{label}"
                )
                previous = label
        else:
            concat_inputs = "".join(f"[a{i}]" for i in range(len(metas)))
            filters.append(f"{concat_inputs}concat=n={len(metas)}:v=0:a=1[aout]")
        audio_out = "[aout]"

    # Musiqa: klip ovozi ostiga aralashtiriladi. `duck` yoqilgan bo'lsa
    # sidechaincompress klip ovozi chiqqanda musiqani avtomatik pasaytiradi.
    if music_index is not None:
        music_chain = []
        if total_seconds > 0:
            music_chain.append(f"atrim=start=0:end={total_seconds:.3f}")
        music_chain += [
            "asetpts=PTS-STARTPTS",
            f"volume={music_gain:.2f}",
            "aresample=48000",
            "aformat=sample_fmts=fltp:channel_layouts=stereo",
        ]
        filters.append(f"[{music_index}:a]" + ",".join(music_chain) + "[mus]")
        if duck and audio_out:
            filters.append(f"{audio_out}asplit=2[amain][akey]")
            filters.append(
                "[mus][akey]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=300[musduck]"
            )
            filters.append("[amain][musduck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[afin]")
        else:
            filters.append(f"{audio_out}[mus]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[afin]")
        audio_out = "[afin]"

    # Quruq (ovozsiz) kliplarda loudnorm "NaN" beradi va aac kodchi ayblaydi:
    # faqat haqiqiy audio oqimi bor holda normallaishni qo'llaymiz.
    if not is_gif and not audio_source:
        real_audio = music_source or any(m.get("has_audio") for m in metas)
        if real_audio:
            filters.append(
                f"{audio_out}loudnorm=I=-14:TP=-1.5:LRA=11:linear=true[aout]"
            )
            audio_out = "[aout]"
    # xfade natijasi yuv444p chiqaradi, lekin `-profile:v high` 4:4:4 ni
    # qabul qilmaydi — oxirgi format=yuv420p qismini qo'shamiz.
    filters.append("[vout]format=yuv420p[vout2]")
    cmd += ["-filter_complex", ";".join(filters), "-map", "[vout2]"]
    if not is_gif:
        if audio_source:
            cmd += ["-map", f"{audio_index}:a", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-ac", "2", "-shortest"]
        else:
            cmd += ["-map", audio_out, "-c:a", "aac",
                    "-b:a", "256k" if music_source else "192k",
                    "-ar", "48000", "-ac", "2"]
    if is_gif:
        cmd += ["-loop", "0", out_path]
    else:
        _enc_preset, _enc_crf = {"fast": ("veryfast", "23"),
                                 "balanced": ("medium", "18"),
                                 "high": ("slow", "16")}.get(
            quality, ("medium", "18"))
        _enc_level = "4.1" if max(width, height) <= 1080 else "5.1"
        cmd += [
            "-c:v", "libx264", "-preset", _enc_preset, "-crf", _enc_crf,
            "-profile:v", "high", "-level", _enc_level,
            "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-color_range", "tv",
            "-movflags", "+faststart", out_path,
        ]

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    except subprocess.SubprocessError as exc:
        return {"success": False, "tool": "video_render", "error": f"FFmpeg ishga tushmadi: {exc}"}
    if proc.returncode != 0 or not os.path.exists(out_path) or os.path.getsize(out_path) == 0:
        return {"success": False, "tool": "video_render", "error": (proc.stderr or "ffmpeg xato")[-600:]}

    # Chiqishni tekshiramiz: davomiylik, o'lcham va ovoz haqiqatan ham
    # kutilganidek bo'lishi shart. Avval "success: true" faqat FFmpeg kodiga
    # qarab berilardi — ovoz butunlay yo'qolgan (jim) montaj ham PASS olardi.
    out_meta = _probe_video_meta(out_path)
    expected_seconds = round(total_seconds, 3)
    wants_audio = bool(audio_source or music_source) or any(m.get("has_audio") for m in metas)
    issues: List[str] = []
    if not out_meta:
        issues.append("chiqish fayli o'qilmadi (buzilgan MP4)")
    else:
        if not is_gif and (int(out_meta.get("width") or 0) != width
                           or int(out_meta.get("height") or 0) != height):
            issues.append(
                f"o'lcham kutilgandan farq qiladi: {out_meta.get('width')}x{out_meta.get('height')} != {width}x{height}"
            )
        if expected_seconds > 0:
            actual = float(out_meta.get("duration") or 0.0)
            tolerance = max(1.0, expected_seconds * 0.1)
            if abs(actual - expected_seconds) > tolerance:
                issues.append(f"davomiylik kutilgandan farq qiladi: {actual}s != {expected_seconds}s")
        if not is_gif and wants_audio and not out_meta.get("has_audio"):
            issues.append("ovoz oqimi chiqishda yo'q — ovozli montaj jim chiqdi")

    enc_quality = {}
    if out_meta and not is_gif:
        try:
            _br = int((out_meta.get("format") or {}).get("bit_rate") or 0)
        except (TypeError, ValueError):
            _br = 0
        _score = 50
        if width >= 1920:
            _score += 15
        elif width >= 1280:
            _score += 8
        try:
            _crf_i = int(_enc_crf)
        except (TypeError, ValueError):
            _crf_i = 20
        if _crf_i <= 18:
            _score += 12
        elif _crf_i <= 20:
            _score += 6
        if _enc_preset in {"medium", "slow", "slower", "placebo"}:
            _score += 8
        if out_meta.get("has_audio") or audio_source or music_source:
            _score += 7
        _color = (f"{out_meta.get('color_space') or 'bt709'}"
                  f"/{out_meta.get('color_transfer') or 'bt709'}"
                  f"/{out_meta.get('color_primaries') or 'bt709'}")
        if "bt709" in _color:
            _score += 5
        enc_quality = {
            "codec": out_meta.get("codec_name") or "h264",
            "profile": out_meta.get("profile") or "high",
            "pix_fmt": out_meta.get("pix_fmt") or "yuv420p",
            "color": _color,
            "bitrate_kbps": round(_br / 1000.0, 1),
            "duration": round(float(out_meta.get("duration") or 0.0), 3),
            "frames": _probe_video_frames(out_path),
            "quality_score": min(100, max(0, _score)),
        }

    res = {
        "success": not issues,
        "tool": "video_render",
        "spec": spec[:120],
        "inputs": [os.path.abspath(p) for p in usable],
        "audio": os.path.abspath(audio_source) if audio_source else None,
        "video_path": os.path.abspath(out_path),
        "frames": _probe_video_frames(out_path),
        "fps": fps,
        "width": width,
        "height": height,
        "bytes": os.path.getsize(out_path),
        "transition": transition_name or None,
        "transition_seconds": round(fade_seconds, 3) if transition_name else 0.0,
        "music": os.path.abspath(music_source) if music_source else None,
        "music_volume": round(music_gain, 2) if music_index is not None else 0.0,
        "quality": enc_quality,
        "clips": [
            {"path": os.path.abspath(p), "width": m.get("width"), "height": m.get("height"),
             "seconds": clip_seconds[i], "has_audio": bool(m.get("has_audio"))}
            for i, (p, m) in enumerate(zip(usable, metas))
        ],
        "validation": {
            "valid": not issues,
            "issues": issues,
            "expected_seconds": expected_seconds,
            "duration": round(float(out_meta.get("duration") or 0.0), 3) if out_meta else 0.0,
            "has_audio": bool(out_meta.get("has_audio")) if out_meta else False,
        },
    }
    if skipped:
        res["skipped"] = skipped[:10]
    if issues:
        res["error"] = "Montaj sifat tekshiruvidan o'tmadi: " + "; ".join(issues)
        return res
    try:
        from PIL import Image
        static_dir = get_static_screenshots_dir()
        os.makedirs(static_dir, exist_ok=True)
        Image.open(_first_frame_of(out_path, workdir)).save(os.path.join(static_dir, "editor_preview.png"))
        shutil.copyfile(os.path.join(static_dir, "editor_preview.png"), os.path.join(static_dir, "latest.png"))
        res["web_preview_url"] = "/static/screenshots/editor_preview.png"
    except Exception as exc:
        LOGGER.warning("Editor preview nusxalanmadi: %s: %s", type(exc).__name__, exc)
    return res


def _first_frame_of(video_path: str, workdir: str) -> str:
    ffmpeg = _ffmpeg_path()
    frame = os.path.join(workdir, "_preview.png")
    subprocess.run([ffmpeg, "-y", "-i", video_path, "-frames:v", "1", frame],
                   capture_output=True, timeout=30)
    return frame


def tool_blender_video(script_code: str, output_path: str, fps: int = 24,
                       agent_id: str = "sculptor") -> dict:
    """bpy skriptdan haqiqiy MP4 render qiladi (kadrlar -> FFmpeg).

    `execute_blender_video` atrofidagi yupqa qatlam: bitta joyda tekshiruv va
    aniq xato matni qaytaradi (skript bo'sh bo'lsa Blender'da 30s kutmaslik
    uchun avval to'xtaydi).
    """
    if not (script_code or "").strip():
        return {"success": False, "tool": "blender_video", "error": "Skript bo'sh"}
    if "frame_end" not in script_code:
        return {
            "success": False, "tool": "blender_video",
            "error": "Skriptda frame_start/frame_end yo'q — animatsiya diapazoni noma'lum",
        }
    try:
        from app_adapter import execute_blender_video
    except ImportError as exc:
        return {"success": False, "tool": "blender_video", "error": f"app_adapter yuklanmadi: {exc}"}
    out_path = os.path.abspath(output_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    return execute_blender_video(script_code, out_path, fps=fps, agent_id=agent_id)


def tool_blender_anim_scene(goal: str, seconds: float = 3.0, output_path: str = None,
                            fps: int = 24, agent_id: str = "sculptor") -> dict:
    """Matndan haqiqiy 3D animatsiya MP4 render qiladi (kamera orbitasi).

    Agentdan to'liq bpy skript yozish talab qilinmaydi: sahna vazifa matnidan
    quriladi (`build_scene_script_from_goal`), kamera orbitasi va kadr
    diapazoni avtomatik qo'shiladi. Natija — montaj uchun tayyor klip.
    """
    if not (goal or "").strip():
        return {"success": False, "tool": "blender_anim_scene", "error": "Vazifa matni bo'sh"}
    try:
        from app_adapter import build_animated_scene_script, parse_duration_seconds, parse_visual_spec
    except ImportError as exc:
        return {"success": False, "tool": "blender_anim_scene", "error": f"app_adapter yuklanmadi: {exc}"}
    try:
        seconds_value = float(seconds or 0.0)
    except (TypeError, ValueError):
        seconds_value = 0.0
    if seconds_value <= 0:
        seconds_value = parse_duration_seconds(goal, default=3.0)
    script = build_animated_scene_script(goal, seconds_value, fps)
    if output_path:
        out_path = output_path
    else:
        out_path = os.path.join(_agent_out_dir(agent_id), "blender_anim.mp4")
    res = tool_blender_video(script, out_path, fps=fps, agent_id=agent_id)
    res["tool"] = "blender_anim_scene"
    if res.get("success"):
        res["scene"] = {
            "shapes": parse_visual_spec(goal)["shapes"],
            "seconds": round(float(seconds_value), 2),
        }
    return res


def tool_anim_render(keyframes_json: str, duration: float = 2.0, output_path: str = None,
                     width: int = 0, height: int = 0, fps: int = 0) -> dict:
    """Keyframe JSON'dan haqiqiy animatsiya (GIF/MP4) render qiladi.

    keyframes_json — masalan: '[{"t":0,"color":"#101828"},{"t":1,"color":"#38bdf8"}]'
    yoki fayl yo'li.

    O'lcham va fps ixtiyoriy: berilmasa 480x270 @12fps (tez). Ilgari ular
    qattiq kodlangan edi — agent "1280x720" so'rasa ham 480x270 chiqardi va
    natija jimgina kichik bo'lib qolardi.
    """
    ffmpeg = _ffmpeg_path()
    if not ffmpeg:
        return {"success": False, "tool": "anim_render", "error": "FFmpeg topilmadi (PATH'da yo'q)"}
    try:
        from PIL import Image, ImageDraw
        import colorsys
    except ImportError:
        return {"success": False, "tool": "anim_render", "error": "PIL o'rnatilmagan"}

    raw = keyframes_json
    if raw and os.path.exists(raw):
        raw = open(raw, "r", encoding="utf-8").read()
    try:
        kfs = json.loads(raw) if raw else []
    except Exception:
        return {"success": False, "tool": "anim_render", "error": "Keyframe JSON noto'g'ri"}
    if not isinstance(kfs, list) or not kfs:
        return {
            "success": False,
            "tool": "anim_render",
            "error": "Keyframes bo'sh: animatsiya uchun kamida 2 ta keyframe bering "
                     "(masalan obyekt/shakl, harakat va ranglar).",
        }

    fps = int(fps) if fps and int(fps) > 0 else 12
    fps = min(max(fps, 4), 60)
    # Juft o'lchamlar (GIF/h264 uchun) va oqilona chegara: 8..1920 / 8..1080.
    W = _even(min(max(int(width or 480), 8), 1920))
    H = _even(min(max(int(height or 270), 8), 1080))
    try:
        duration_value = float(duration or 0.0)
    except (TypeError, ValueError):
        duration_value = 2.0
    duration_value = min(max(duration_value, 0.2), 30.0)
    frames = max(int(round(duration_value * fps)), fps)
    workdir = output_path and os.path.dirname(output_path) or _agent_out_dir("animator")
    os.makedirs(workdir, exist_ok=True)
    frames_dir = os.path.join(workdir, "_anim")
    shutil.rmtree(frames_dir, ignore_errors=True)
    os.makedirs(frames_dir, exist_ok=True)

    def _parse_color(c) -> tuple:
        if isinstance(c, (list, tuple)) and len(c) >= 3:
            return tuple(int(v) for v in c[:3])
        s = str(c).lstrip("#")
        if len(s) == 3:
            s = "".join(ch * 2 for ch in s)
        try:
            return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
        except Exception:
            return (16, 24, 40)

    def _state(item: dict) -> dict:
        return {
            "t": float(item.get("t", 0)) % 1.0,
            "color": _parse_color(item.get("color")),
            "x": min(max(float(item.get("x", 0.5)), 0.05), 0.95),
            "y": min(max(float(item.get("y", 0.5)), 0.08), 0.92),
            "r": min(max(float(item.get("r", 0.12)), 0.02), 0.35),
            "shape": str(item.get("shape") or "circle").lower(),
        }

    states = sorted((_state(item) for item in kfs if isinstance(item, dict)), key=lambda s: s["t"])
    if not states:
        return {"success": False, "tool": "anim_render", "error": "Keyframe'larda obyekt holati yo'q."}
    explicit_motion = any("x" in item or "y" in item for item in kfs if isinstance(item, dict))

    def _sample(t: float) -> dict:
        prev = states[-1]
        nxt = states[0]
        for first, second in zip(states, states[1:] + [states[0]]):
            if first["t"] <= t <= second["t"] or (first is states[-1] and t >= first["t"]):
                prev, nxt = first, second
                break
        span = (nxt["t"] - prev["t"]) % 1.0 or 1.0
        k = ((t - prev["t"]) % 1.0) / span
        return {
            "color": tuple(int(prev["color"][j] + (nxt["color"][j] - prev["color"][j]) * k) for j in range(3)),
            "x": prev["x"] + (nxt["x"] - prev["x"]) * k,
            "y": prev["y"] + (nxt["y"] - prev["y"]) * k,
            "r": prev["r"] + (nxt["r"] - prev["r"]) * k,
            "shape": prev["shape"],
        }

    def _star_points(cx, cy, outer, inner, spikes=5, rotation=-math.pi / 2):
        points = []
        for index in range(spikes * 2):
            radius = outer if index % 2 == 0 else inner
            angle = rotation + math.pi * index / spikes
            points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
        return points

    star_rng = random.Random(1337)
    stars = [(star_rng.random(), star_rng.random(), star_rng.randint(1, 3)) for _ in range(70)]
    for i in range(frames):
        t = i / max(frames - 1, 1)
        state = _sample(t)
        col = state["color"]
        # Orqa fon: rangdan qoraroq gradient (tekis rangdan ko'ra jonliroq).
        top = tuple(max(0, int(channel * 0.22)) for channel in col)
        bottom = tuple(max(0, int(channel * 0.55)) for channel in col)
        column = Image.new("RGB", (1, H))
        cpx = column.load()
        for y in range(H):
            k = y / max(H - 1, 1)
            cpx[0, y] = tuple(int(top[j] + (bottom[j] - top[j]) * k) for j in range(3))
        img = column.resize((W, H))
        d = ImageDraw.Draw(img, "RGBA")
        for sx, sy, sr in stars:
            alpha = 90 + int(80 * (0.5 + 0.5 * math.sin(t * 6.28 + sx * 9)))
            d.ellipse([sx * W - sr, sy * H - sr, sx * W + sr, sy * H + sr],
                      fill=(255, 255, 255, max(25, min(190, alpha))))
        if not explicit_motion:
            state["x"] = 0.5 + 0.30 * math.sin(t * 2.0 * math.pi)
            state["y"] = 0.50 + 0.22 * math.sin(t * 4.0 * math.pi)
        # Harakat izi.
        for back in range(1, 9):
            past = max(0.0, t - back * 0.012)
            trail = _sample(past)
            if not explicit_motion:
                trail["x"] = 0.5 + 0.30 * math.sin(past * 2.0 * math.pi)
                trail["y"] = 0.50 + 0.22 * math.sin(past * 4.0 * math.pi)
            alpha = max(12, 150 - back * 17)
            radius = max(2, int(trail["r"] * min(W, H) * (1.0 - back * 0.07)))
            d.ellipse([trail["x"] * W - radius, trail["y"] * H - radius,
                       trail["x"] * W + radius, trail["y"] * H + radius],
                      fill=tuple(trail["color"]) + (alpha,))
        radius = int(state["r"] * min(W, H))
        cx, cy = int(state["x"] * W), int(state["y"] * H)
        if state["shape"] in ("square", "rect", "box"):
            d.rectangle([cx - radius, cy - radius, cx + radius, cy + radius],
                        fill=tuple(col) + (245,), outline=(255, 255, 255, 230), width=max(2, radius // 12))
        elif state["shape"] in ("star", "yulduz"):
            points = _star_points(cx, cy, radius, radius * 0.45, 5, rotation=-math.pi / 2 + t * math.pi)
            d.polygon(points, fill=tuple(col) + (245,), outline=(255, 255, 255, 230))
        else:
            for step in range(6, 0, -1):
                rr = max(2, int(radius * step / 6))
                tone = 0.55 + 0.45 * (6 - step) / 6
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                          fill=tuple(min(255, int(channel * tone)) for channel in col) + (245,))
            d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                      outline=(255, 255, 255, 220), width=max(2, radius // 14))
        img.save(os.path.join(frames_dir, f"a_{i:05d}.png"))

    out_name = os.path.basename(output_path) if output_path else "animation.gif"
    if not out_name.endswith((".gif", ".mp4")):
        out_name += ".gif"
    out_path = os.path.join(workdir, out_name)
    cmd = [ffmpeg, "-y", "-framerate", str(fps), "-i", os.path.join(frames_dir, "a_%05d.png")]
    if out_name.endswith(".gif"):
        cmd += ["-loop", "0", out_path]
    else:
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", out_path]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    shutil.rmtree(frames_dir, ignore_errors=True)
    if proc.returncode != 0 or not os.path.exists(out_path) or os.path.getsize(out_path) == 0:
        return {"success": False, "tool": "anim_render", "error": (proc.stderr or "ffmpeg xato")[:300]}

    # Chiqishni tekshiramiz: fayl mavjud, o'lcham kutilganidek.
    anim_meta = _probe_video_meta(out_path)
    if not anim_meta:
        return {"success": False, "tool": "anim_render",
                "error": "Chiqish fayli o'qilmadi (buzilgan animatsiya)"}
    if not out_name.endswith(".gif") and (int(anim_meta.get("width") or 0) != W
                                          or int(anim_meta.get("height") or 0) != H):
        return {
            "success": False, "tool": "anim_render",
            "error": (f"O'lcham kutilgandan farq qiladi: "
                      f"{anim_meta.get('width')}x{anim_meta.get('height')} != {W}x{H}"),
        }

    return {
        "success": True,
        "tool": "anim_render",
        "keyframes": len(kfs),
        "frames": frames,
        "width": W,
        "height": H,
        "fps": fps,
        "nominal_seconds": round(frames / fps, 2),
        "animation_path": os.path.abspath(out_path),
        "bytes": os.path.getsize(out_path),
    }


SECURITY_SCAN_SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache",
    "dist", "build", ".next", ".mypy_cache", ".ruff_cache", "video_frames", "_anim",
}

SECURITY_SCAN_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs", ".json", ".yml",
    ".yaml", ".toml", ".ini", ".cfg", ".env", ".sh", ".bat", ".ps1", ".html",
}

# Har bir qoida: (severity, title, regex, tavsiya)
SECURITY_SCAN_RULES = (
    ("critical", "Hardcoded secret",
     re.compile(r"(?i)\b(api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|"
                r"client[_-]?secret|password|passwd|private[_-]?key)\b\s*[:=]\s*"
                r"[\"'][^\"'\s]{8,}[\"']"),
     "Sirni .env/env o'zgaruvchisiga ko'chiring, kodda qoldirmang."),
    ("critical", "eval/exec with input",
     re.compile(r"(?<![\w.\"'\\])(?<!async\s)(?<!function\s)(?<!def\s)(eval|exec)\s*\(\s*(?![\"']{3})"),
     "eval/exec o'rniga xavfsiz parser ishlatilsin."),
    ("high", "shell=True",
     re.compile(r"subprocess\.[A-Za-z_]+\([^\n]*shell\s*=\s*True"),
     "Argumentlarni ro'yxat sifatida bering, shell=True dan qoching."),
    ("high", "TLS verification disabled",
     re.compile(r"verify\s*=\s*False"),
     "TLS tekshiruvini o'chirmang."),
    ("high", "SQL built by concatenation",
     re.compile(r"(?i)execute\s*\(\s*(f[\"']|[\"'][^\"']*[\"']\s*(\+|%)\s*)"
                r"[^\n]*(select|insert|update|delete)"),
     "Parametrlangan so'rov (?, %s) ishlatilsin."),
    ("high", "os.system call",
     re.compile(r"(?<![\"'\\])os\.system\s*\("),
     "subprocess.run(args_list) ishlatilsin."),
    ("medium", "Wildcard CORS",
     re.compile(r"allow_origins\s*=\s*\[\s*[\"']\*[\"']"),
     "Ruxsat etilgan domenlar ro'yxatini aniq bering."),
    ("medium", "Debug mode on",
     re.compile(r"(?<![A-Za-z0-9_])debug\s*=\s*True"),
     "Ishlab chiqarishda debug o'chirilgan bo'lsin."),
    ("medium", "Path traversal pattern",
     re.compile(r"[\"']\.\.[\\/]\.\.[\\/]"),
     "Yo'lni `resolve()` + ildiz tekshiruvi bilan cheklang."),
    ("low", "Broad exception swallow",
     re.compile(r"except\s+Exception\s*:\s*(pass|\n\s*pass)"),
     "Xatoni logga yozing — jimgina yutib yubormang."),
)


def tool_security_scan(target: str = "", max_files: int = 2000, max_findings: int = 200) -> dict:
    """Loyiha kodini statik xavfsizlik qoidalari bilan tekshiradi.

    Sentinel agentining asosiy instrumenti: haqiqiy fayllarni o'qiydi va
    taxmin qilmasdan `fayl:qator` bilan topilmalarni qaytaradi. Faqat matnli
    kod fayllari, cheklangan hajm va fayl soni (katta repo'da ham tez).
    """
    root = os.path.abspath(target or "")
    if not target or target in (".", "./", ".\\"):
        # Agent ish papkasida (workspaces/<agent>) turadi; sentinel esa butun
        # loyihani tekshirishi kerak. Loyiha ildizi env orqali beriladi
        # (CONDUIT_PROJECT_ROOT), aks holda app_adapter'dan aniqlanadi.
        env_root = os.environ.get("CONDUIT_PROJECT_ROOT", "").strip()
        if env_root and os.path.isdir(env_root):
            root = os.path.abspath(env_root)
        else:
            # Ish papkasi vaqtinchalik bo'lishi mumkin (test izolyatsiyasi).
            # Standart nishon har doim shu fayl joylashgan loyiha ildizi.
            root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    if not os.path.isdir(root):
        return {"success": False, "tool": "security_scan",
                "error": f"Papka topilmadi: {root}"}

    findings: List[Dict[str, Any]] = []
    files_scanned = 0
    skipped_large = 0
    truncation = None

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SECURITY_SCAN_SKIP_DIRS]
        for name in filenames:
            if files_scanned >= max(1, int(max_files)):
                truncation = f"Fayl chegarasi ({max_files}) yetdi — skan to'xtatildi"
                break
            ext = os.path.splitext(name)[1].lower()
            if ext not in SECURITY_SCAN_EXTENSIONS:
                continue
            path = os.path.join(dirpath, name)
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            if size == 0 or size > 512 * 1024:
                skipped_large += 1
                continue
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as handle:
                    lines = handle.read().splitlines()
            except OSError as exc:
                LOGGER.warning("Skan faylini o'qib bo'lmadi (%s): %s", name, exc)
                continue
            files_scanned += 1
            relative = os.path.relpath(path, root)
            normalized = relative.replace(os.sep, "/")
            # Test fayllaridagi "yomon kod" namunalari va `workspaces/` dagi
            # generatsiya qilingan sandbox fayllari ataylab shunday yoziladi —
            # ularni kritik deb ko'rsatish haqiqiy muammoni ko'mib tashlaydi.
            normalized_lower = f"/{normalized.lower()}"
            is_test_file = (
                "/tests/" in normalized_lower
                or os.path.basename(normalized).startswith("test_")
            )
            is_workspace_artifact = normalized_lower.startswith("/workspaces/")
            severity_floor = None
            if is_test_file:
                severity_floor = "test fayl"
            elif is_workspace_artifact:
                severity_floor = "workspace artefakt"
            for number, line in enumerate(lines, start=1):
                if len(line) > 2000:
                    line = line[:2000]
                # Inline istisno: `# nosec` / `# secscan:ignore` — shu qatorda
                # yoki undan bir qator yuqorida. Har bir istisno sababi bir
                # qatorda yozilishi shart, shunda u ko'zdan qochmaydi.
                marker = line
                if number >= 2:
                    marker += "\n" + lines[number - 2]
                if "# nosec" in marker or "# secscan:ignore" in marker:
                    continue
                for severity, title, pattern, advice in SECURITY_SCAN_RULES:
                    if not pattern.search(line):
                        continue
                    findings.append({
                        "severity": "low" if severity_floor else severity,
                        "rule": f"{title} ({severity_floor})" if severity_floor else title,
                        "file": relative,
                        "line": number,
                        "code": line.strip()[:200],
                        "advice": advice,
                    })
                    if len(findings) >= max(1, int(max_findings)):
                        truncation = f"Topilma chegarasi ({max_findings}) yetdi"
                        break
                if truncation and len(findings) >= max(1, int(max_findings)):
                    break
            if truncation and len(findings) >= max(1, int(max_findings)):
                break
        if truncation and len(findings) >= max(1, int(max_findings)):
            break

    weights = {"critical": 10, "high": 5, "medium": 2, "low": 1}
    counts = {level: sum(1 for f in findings if f["severity"] == level)
              for level in ("critical", "high", "medium", "low")}
    score = max(0, 100 - sum(weights[level] * count for level, count in counts.items()))

    return {
        "success": True,
        "tool": "security_scan",
        "target": root,
        "files_scanned": files_scanned,
        "skipped_large_files": skipped_large,
        "counts": counts,
        "score": score,
        "verdict": "clean" if not findings else "issues",
        "findings": findings,
        "truncated": truncation,
        "warning": (
            f"Faqat {files_scanned} fayl skan qilindi — nishon juda tor bo'lishi mumkin "
            "(to'liq loyiha tekshirildi deb hisoblamang)."
            if files_scanned < 5 else None
        ),
        "note": "Statik skan — runtime test emas. Topilmalar fayl:qator bilan beriladi.",
    }

def _local_artifact_path(agent_id: str, prefix: str, ext: str, seed: str = "") -> str:
    """Lokal artefakt yo'li (token yo'q bo'lganda qoralama uchun)."""
    import hashlib as _hashlib

    out_dir = _agent_out_dir(agent_id)
    os.makedirs(out_dir, exist_ok=True)
    digest = _hashlib.sha256((seed or prefix).encode("utf-8")).hexdigest()[:8]
    return os.path.join(out_dir, f"{prefix}_{digest}.{ext}")


def _notion_draft_blocks(text: str) -> list:
    """Matnni Notion API'ga mos bloklar ro'yxatiga aylantiradi.

    Faqat lokal qoralama uchun — API'ga yuborilmaydi, lekin struktura
    `POST /v1/pages` formatiga mos bo'ladi (foydalanuvchi keyin import qiladi).
    """
    blocks: list = []
    for raw_line in (text or "").splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        if line.startswith("### "):
            blocks.append({"object": "block", "type": "heading_3",
                           "heading_3": {"rich_text": [{"type": "text", "text": {"content": line[4:][:2000]}}]}})
        elif line.startswith("## "):
            blocks.append({"object": "block", "type": "heading_2",
                           "heading_2": {"rich_text": [{"type": "text", "text": {"content": line[3:][:2000]}}]}})
        elif line.startswith("# "):
            blocks.append({"object": "block", "type": "heading_1",
                           "heading_1": {"rich_text": [{"type": "text", "text": {"content": line[2:][:2000]}}]}})
        elif line.lstrip().startswith(("- ", "* ")):
            blocks.append({"object": "block", "type": "bulleted_list_item",
                           "bulleted_list_item": {"rich_text": [{"type": "text", "text": {"content": line.lstrip()[2:][:2000]}}]}})
        else:
            blocks.append({"object": "block", "type": "paragraph",
                           "paragraph": {"rich_text": [{"type": "text", "text": {"content": line.strip()[:2000]}}]}})
    return blocks


def tool_notion_draft(title: str, body: str, agent_id: str = "notion") -> dict:
    """Notion'ga yubormasdan lokal qoralama yaratadi (token shart emas).

    Qaytaradi: Markdown fayl (import uchun) + Notion bloklari JSON.
    `synced: false` — hech qachon "Notion'ga yozildi" deb da'vo qilinmaydi.
    """
    text = (body or "").strip()
    # LLM ba'zan matnni bitta satrda `\n` literal bilan yuboradi. Uni
    # haqiqiy satr ko'chirishga aylantirmasak, Markdown sarlavhalari
    # ko'rinmaydi va qoralama o'qib bo'lmaydi.
    text = text.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", "\t")
    raw_lines = text.splitlines()
    first_line = raw_lines[0].strip() if raw_lines else ""
    first_plain = re.sub(r"^#{1,6}\s*", "", first_line).strip()
    heading = (title or first_plain or "Conduit qoralamasi").strip()[:120]
    # LLM ko'pincha sarlavhani ham body ichida qaytaradi. Markdown faylda
    # `# Sarlavha` ikki marta chiqmasligi uchun takroriy birinchi qatorni olib tashlaymiz.
    if first_line.startswith("#") and re.match(r"^#{1,6}\s+", first_line):
        if re.sub(r"\s+", " ", first_plain).casefold() == re.sub(r"\s+", " ", heading).casefold():
            text = "\n".join(raw_lines[1:]).lstrip()
    if not text:
        return {"success": False, "tool": "notion_draft", "error": "Qoralama matni bo'sh"}
    if len(text) < 20:
        return {"success": False, "tool": "notion_draft", "error": "Qoralama juda qisqa — mazmunli matn bering"}
    if "bu qoralama matni" in text.lower() or ("## bo'lim" in text.lower() and len(text) < 120):
        return {"success": False, "tool": "notion_draft",
                "error": "Shablon/bo'sh qoralama rad etildi — haqiqiy mazmun yozing"}
    blocks = _notion_draft_blocks(text)
    md_lines = [
        f"# {heading}",
        "",
        "> Conduit lokal qoralamasi — Notion'ga yuborilmagan (NOTION_TOKEN yo'q).",
        "> Import: Notion → Import → Markdown / Text.",
        "",
        text,
        "",
    ]
    # Manifest (`subagents/notion/app.json`) aynan `draft.md` va `blocks.json`
    # nomlarini talab qiladi; avval hashli nom yozilardi va dalil darvozasi
    # "fayl topilmadi" deb NEEDS_INSPECTION berardi (bench, 2026-12-08).
    out_dir = _agent_out_dir(agent_id)
    os.makedirs(out_dir, exist_ok=True)
    md_path = os.path.join(out_dir, "draft.md")
    json_path = os.path.join(out_dir, "blocks.json")
    with open(md_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(md_lines))
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump({"title": heading, "synced": False,
                   "children": blocks}, handle, ensure_ascii=False, indent=2)
    return {
        "success": True,
        "tool": "notion_draft",
        "mode": "local_draft",
        "synced": False,
        "title": heading,
        "blocks": len(blocks),
        "markdown_path": os.path.abspath(md_path),
        "blocks_json_path": os.path.abspath(json_path),
        "bytes": os.path.getsize(md_path),
        "note": "Bu fayl Notion'ga yuborilmadi — NOTION_TOKEN sozlanmagan.",
    }


def tool_slack_draft(channel: str, text: str, agent_id: str = "slack") -> dict:
    """Slack'ka yubormasdan lokal xabar qoralamasini yaratadi."""
    message = (text or "").strip()
    if not message:
        return {"success": False, "tool": "slack_draft", "error": "Xabar matni bo'sh"}
    target = (channel or "#general").strip()
    payload = {
        "channel": target,
        "text": message[:3000],
        "mrkdwn": True,
        "blocks": [{"type": "section",
                    "text": {"type": "mrkdwn", "text": message[:3000]}}],
        "synced": False,
    }
    json_path = _local_artifact_path(agent_id, "slack_draft", "json", target + message)
    md_path = _local_artifact_path(agent_id, "slack_draft", "md", target + message)
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    with open(md_path, "w", encoding="utf-8") as handle:
        handle.write(f"# Slack qoralama\n\n- Kanal: {target}\n- Holat: yuborilmagan (SLACK_BOT_TOKEN yo'q)\n\n{message}\n")
    return {
        "success": True,
        "tool": "slack_draft",
        "mode": "local_draft",
        "synced": False,
        "channel": target,
        "payload_path": os.path.abspath(json_path),
        "preview_path": os.path.abspath(md_path),
        "bytes": os.path.getsize(json_path),
        "note": "Xabar yuborilmadi — SLACK_BOT_TOKEN sozlanmagan.",
    }


def _figma_escape(value: object) -> str:
    return (str(value or "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _figma_rgba(value: str, opacity: float = 1.0) -> str:
    color = (value or "#0F172A").strip()
    if not color.startswith("#"):
        color = "#0F172A"
    return f"{color} opacity=\"{max(0.0, min(1.0, opacity)):.2f}\""


def _figma_svg_element(el: dict, palette: dict) -> str:
    """Bitta semantik elementni SVG shakliga aylantiradi."""
    kind = str(el.get("type") or "rect")
    x = float(el.get("x", 0))
    y = float(el.get("y", 0))
    w = max(1.0, float(el.get("width", 1)))
    h = max(1.0, float(el.get("height", 1)))
    fill = str(el.get("fill") or "#FFFFFF")
    stroke = el.get("stroke") or el.get("border")
    radius = float(el.get("radius", 0) or 0)
    opacity = float(el.get("opacity", 1) or 1)
    common = (f'fill="{_figma_escape(fill)}" opacity="{max(0.0, min(1.0, opacity)):.2f}"')
    if stroke:
        common += f' stroke="{_figma_escape(stroke)}" stroke-width="{el.get("stroke_width", 1)}"'
    if kind == "text":
        fs = float(el.get("font_size", 16) or 16)
        weight = el.get("weight", 600)
        color = str(el.get("color") or fill or palette.get("text") or "#0F172A")
        align = str(el.get("align") or "start")
        anchor = {"center": "middle", "right": "end"}.get(align, "start")
        tx = x + (w / 2 if align == "center" else (w if align == "right" else 0))
        lines = str(el.get("text") or "").splitlines() or [""]
        spans = "".join(
            f'<tspan x="{tx:.1f}" dy="{fs * 1.28 if i else 0:.1f}">{_figma_escape(line)}</tspan>'
            for i, line in enumerate(lines)
        )
        return (f'<text x="{tx:.1f}" y="{y + fs:.1f}" font-family="Inter, Segoe UI, Arial, sans-serif" '
                f'font-size="{fs:.1f}" font-weight="{weight}" fill="{_figma_escape(color)}" '
                f'text-anchor="{anchor}">{spans}</text>')
    if kind == "circle":
        return (f'<ellipse cx="{x + w / 2:.1f}" cy="{y + h / 2:.1f}" rx="{w / 2:.1f}" ry="{h / 2:.1f}" '
                f'{common}/>')
    if kind == "line":
        return (f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x + w:.1f}" y2="{y + h:.1f}" '
                f'stroke="{_figma_escape(stroke or fill)}" stroke-width="{el.get("stroke_width", 2)}" '
                f'opacity="{max(0.0, min(1.0, opacity)):.2f}"/>')
    if kind == "chart":
        left, top = x + 28, y + 42
        cw, ch = w - 56, h - 82
        points = el.get("points")
        if not isinstance(points, list) or len(points) < 2:
            points = [0.08, 0.32, 0.26, 0.50, 0.43, 0.64, 0.59, 0.72, 0.78, 0.70, 0.91, 0.86]
        coords = [(left + cw * i / (len(points) - 1), top + ch * (1 - float(v))) for i, v in enumerate(points)]
        poly = " ".join(f"{px:.1f},{py:.1f}" for px, py in coords)
        area = f"{left:.1f},{top + ch:.1f} " + poly + f" {left + cw:.1f},{top + ch:.1f}"
        grid = "".join(
            f'<line x1="{left:.1f}" y1="{top + ch * i / 4:.1f}" x2="{left + cw:.1f}" '
            f'y2="{top + ch * i / 4:.1f}" stroke="#E2E8F0" stroke-width="1"/>'
            for i in range(5)
        )
        return (f'<g><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                f'rx="{radius:.1f}" fill="{_figma_escape(fill)}" opacity="{max(0.0, min(1.0, opacity)):.2f}"/>'
                f'{grid}<polygon points="{area}" fill="{_figma_escape(palette.get("secondary", "#38BDF8"))}" '
                f'opacity="0.14"/><polyline points="{poly}" fill="none" '
                f'stroke="{_figma_escape(palette.get("primary", "#0F172A"))}" stroke-width="3" '
                f'stroke-linecap="round" stroke-linejoin="round"/>'
                + "".join(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="{_figma_escape(palette.get("primary", "#0F172A"))}"/>' for px, py in coords[::3])
                + '</g>')
    if kind in ("image", "avatar"):
        return (f'<g><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{radius or w / 2:.1f}" '
                f'fill="{_figma_escape(fill)}" opacity="{max(0.0, min(1.0, opacity)):.2f}"/>'
                f'<circle cx="{x + w / 2:.1f}" cy="{y + h / 2:.1f}" r="{min(w, h) * 0.18:.1f}" '
                f'fill="#FFFFFF" opacity="0.72"/></g>')
    # frame, card, input, button, badge, nav, rect
    text = el.get("text") or el.get("placeholder")
    if kind in ("button", "badge") and text:
        fs = float(el.get("font_size", 15) or 15)
        return (f'<g><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                f'rx="{radius or h / 2:.1f}" {common}/>'
                f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + fs * 0.35:.1f}" '
                f'font-family="Inter, Segoe UI, Arial, sans-serif" font-size="{fs:.1f}" '
                f'font-weight="700" fill="{_figma_escape(el.get("text_color") or "#FFFFFF")}" '
                f'text-anchor="middle">{_figma_escape(text)}</text></g>')
    if kind == "input":
        return (f'<g><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                f'rx="{radius or 8:.1f}" fill="{_figma_escape(fill)}" '
                f'stroke="{_figma_escape(stroke or "#CBD5E1")}" stroke-width="1"/>'
                f'<text x="{x + 16:.1f}" y="{y + h / 2 + 5:.1f}" font-family="Inter, Segoe UI, Arial, sans-serif" '
                f'font-size="14" fill="#94A3B8">{_figma_escape(text or "")}</text></g>')
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'rx="{radius:.1f}" {common}/>')


def _figma_frame_svg(frame: dict, palette: dict) -> str:
    width = int(frame.get("width") or 1440)
    height = int(frame.get("height") or 900)
    background = str(frame.get("background") or "#F8FAFC")
    body = "".join(_figma_svg_element(el, palette) for el in (frame.get("elements") or []))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">'
            f'<rect width="{width}" height="{height}" fill="{_figma_escape(background)}"/>'
            f'{body}</svg>')


def _figma_tokens(palette: dict) -> dict:
    return {
        "colors": palette,
        "spacing": {"xs": 4, "sm": 8, "md": 16, "lg": 24, "xl": 32, "2xl": 48},
        "radius": {"sm": 4, "md": 8, "lg": 16, "xl": 24, "pill": 999},
        "typography": {
            "display": {"size": 48, "weight": 700, "line_height": 1.08},
            "h1": {"size": 32, "weight": 700, "line_height": 1.15},
            "h2": {"size": 24, "weight": 600, "line_height": 1.2},
            "body": {"size": 16, "weight": 400, "line_height": 1.5},
            "caption": {"size": 12, "weight": 500, "line_height": 1.4},
        },
        "shadows": {"card": "0 18px 50px rgba(15,23,42,0.10)", "button": "0 8px 20px rgba(56,189,248,0.35)"},
    }


def _figma_login_frame(width: int, height: int, palette: dict, mobile: bool = False) -> dict:
    p, s, bg, surface, ink = (palette["primary"], palette["secondary"],
                              palette["background"], palette["surface"], palette["text"])
    elements = []
    if mobile:
        elements += [
            {"id": "brand", "type": "frame", "x": 0, "y": 0, "width": width, "height": 220,
             "fill": p, "radius": 0},
            {"id": "brand-orb", "type": "circle", "x": width - 90, "y": -30, "width": 170, "height": 170,
             "fill": s, "opacity": 0.35},
            {"id": "brand-name", "type": "text", "x": 26, "y": 32, "width": 220, "height": 24,
             "text": "NEXUS DESIGN", "font_size": 13, "fill": "#FFFFFF", "weight": 700},
            {"id": "brand-title", "type": "text", "x": 26, "y": 84, "width": width - 52, "height": 70,
             "text": "Yangi avlod\ndizayn tizimi", "font_size": 28, "fill": "#FFFFFF", "weight": 700},
            {"id": "brand-copy", "type": "text", "x": 26, "y": 164, "width": width - 52, "height": 40,
             "text": "Tez, izchil va importga tayyor.", "font_size": 13, "fill": "#DBEAFE"},
            {"id": "card", "type": "frame", "x": 18, "y": 246, "width": width - 36, "height": 470,
             "fill": surface, "radius": 24},
            {"id": "title", "type": "text", "x": 42, "y": 276, "width": width - 84, "height": 34,
             "text": "Tizimga kirish", "font_size": 24, "fill": ink, "weight": 700},
            {"id": "subtitle", "type": "text", "x": 42, "y": 316, "width": width - 84, "height": 20,
             "text": "Hisobingizga davom eting", "font_size": 13, "fill": "#64748B"},
            {"id": "email", "type": "input", "x": 42, "y": 360, "width": width - 84, "height": 48,
             "placeholder": "Email manzil", "fill": "#F8FAFC", "border": "#E2E8F0", "radius": 10},
            {"id": "password", "type": "input", "x": 42, "y": 424, "width": width - 84, "height": 48,
             "placeholder": "Parol", "fill": "#F8FAFC", "border": "#E2E8F0", "radius": 10},
            {"id": "submit", "type": "button", "x": 42, "y": 496, "width": width - 84, "height": 50,
             "text": "Kirish", "fill": p, "radius": 10},
            {"id": "divider", "type": "line", "x": 42, "y": 574, "width": width - 84, "height": 1,
             "stroke": "#E2E8F0", "stroke_width": 1},
            {"id": "google", "type": "button", "x": 42, "y": 594, "width": width - 84, "height": 44,
             "text": "Google bilan", "fill": "#F1F5F9", "text_color": ink, "radius": 10},
            {"id": "help", "type": "text", "x": 42, "y": 660, "width": width - 84, "height": 20,
             "text": "Parolni tiklash", "font_size": 13, "fill": p, "align": "center"},
        ]
        return {"name": "Mobile / Login", "width": width, "height": height,
                "background": bg, "elements": elements}
    split = int(width * 0.46)
    elements += [
        {"id": "brand", "type": "frame", "x": 0, "y": 0, "width": split, "height": height,
         "fill": p, "radius": 0},
        {"id": "brand-orb-1", "type": "circle", "x": -120, "y": height - 260, "width": 420, "height": 420,
         "fill": s, "opacity": 0.22},
        {"id": "brand-orb-2", "type": "circle", "x": split - 160, "y": -80, "width": 260, "height": 260,
         "fill": "#FFFFFF", "opacity": 0.10},
        {"id": "brand-name", "type": "text", "x": 64, "y": 54, "width": 280, "height": 30,
         "text": "NEXUS / DESIGN", "font_size": 15, "fill": "#FFFFFF", "weight": 700},
        {"id": "brand-title", "type": "text", "x": 64, "y": 220, "width": split - 120, "height": 150,
         "text": "Dizaynni\nbirga yarating.", "font_size": 44, "fill": "#FFFFFF", "weight": 700},
        {"id": "brand-copy", "type": "text", "x": 64, "y": 392, "width": split - 140, "height": 70,
         "text": "Komponentlar, tokenlar va tayyor ekranlar — bir tizimda.", "font_size": 17,
         "fill": "#DBEAFE"},
        {"id": "feature-1", "type": "badge", "x": 64, "y": 510, "width": 190, "height": 34,
         "text": "◆  Avtomatik layout", "fill": "#FFFFFF", "text_color": p, "radius": 17, "opacity": 0.16},
        {"id": "feature-2", "type": "badge", "x": 64, "y": 556, "width": 176, "height": 34,
         "text": "▣  Design tokens", "fill": "#FFFFFF", "text_color": p, "radius": 17, "opacity": 0.16},
        {"id": "card", "type": "frame", "x": split + (width - split - 440) // 2, "y": (height - 560) // 2,
         "width": 440, "height": 560, "fill": surface, "radius": 28},
    ]
    cx = split + (width - split - 440) // 2
    cy = (height - 560) // 2
    elements += [
        {"id": "title", "type": "text", "x": cx + 44, "y": cy + 48, "width": 352, "height": 38,
         "text": "Tizimga kirish", "font_size": 28, "fill": ink, "weight": 700},
        {"id": "subtitle", "type": "text", "x": cx + 44, "y": cy + 92, "width": 352, "height": 24,
         "text": "Hisobingizga davom eting", "font_size": 14, "fill": "#64748B"},
        {"id": "email-label", "type": "text", "x": cx + 44, "y": cy + 146, "width": 352, "height": 18,
         "text": "EMAIL", "font_size": 11, "fill": "#64748B", "weight": 700},
        {"id": "email", "type": "input", "x": cx + 44, "y": cy + 170, "width": 352, "height": 50,
         "placeholder": "siz@kompaniya.uz", "fill": "#F8FAFC", "border": "#E2E8F0", "radius": 10},
        {"id": "password-label", "type": "text", "x": cx + 44, "y": cy + 240, "width": 352, "height": 18,
         "text": "PAROL", "font_size": 11, "fill": "#64748B", "weight": 700},
        {"id": "password", "type": "input", "x": cx + 44, "y": cy + 264, "width": 352, "height": 50,
         "placeholder": "••••••••", "fill": "#F8FAFC", "border": "#E2E8F0", "radius": 10},
        {"id": "submit", "type": "button", "x": cx + 44, "y": cy + 342, "width": 352, "height": 52,
         "text": "Kirish", "fill": p, "radius": 10},
        {"id": "divider", "type": "line", "x": cx + 44, "y": cy + 420, "width": 352, "height": 1,
         "stroke": "#E2E8F0", "stroke_width": 1},
        {"id": "google", "type": "button", "x": cx + 44, "y": cy + 442, "width": 168, "height": 44,
         "text": "Google", "fill": "#F1F5F9", "text_color": ink, "radius": 10},
        {"id": "github", "type": "button", "x": cx + 228, "y": cy + 442, "width": 168, "height": 44,
         "text": "GitHub", "fill": "#F1F5F9", "text_color": ink, "radius": 10},
        {"id": "help", "type": "text", "x": cx + 44, "y": cy + 508, "width": 352, "height": 18,
         "text": "Parolni tiklash yoki yangi hisob yaratish", "font_size": 12, "fill": "#64748B",
         "align": "center"},
    ]
    return {"name": "Desktop / Login", "width": width, "height": height,
            "background": bg, "elements": elements}


def _figma_dashboard_frame(width: int, height: int, palette: dict, mobile: bool = False) -> dict:
    p, s, surface, ink = palette["primary"], palette["secondary"], palette["surface"], palette["text"]
    elements = []
    if mobile:
        elements += [
            {"id": "bg", "type": "frame", "x": 0, "y": 0, "width": width, "height": height,
             "fill": "#F1F5F9", "radius": 0},
            {"id": "hero", "type": "frame", "x": 0, "y": 0, "width": width, "height": 228,
             "fill": p, "radius": 0},
            {"id": "hello", "type": "text", "x": 24, "y": 44, "width": 250, "height": 18,
             "text": "Xayrli tong, Kapitan", "font_size": 13, "fill": "#DBEAFE"},
            {"id": "title", "type": "text", "x": 24, "y": 76, "width": width - 48, "height": 36,
             "text": "Bugungi natijalar", "font_size": 24, "fill": "#FFFFFF", "weight": 700},
            {"id": "balance", "type": "text", "x": 24, "y": 126, "width": 260, "height": 54,
             "text": "$24,860", "font_size": 38, "fill": "#FFFFFF", "weight": 700},
            {"id": "trend", "type": "badge", "x": width - 118, "y": 132, "width": 86, "height": 30,
             "text": "+12.4%", "fill": "#22C55E", "radius": 15},
            {"id": "card-1", "type": "card", "x": 18, "y": 252, "width": width - 36, "height": 96,
             "fill": surface, "radius": 18},
            {"id": "card-1-label", "type": "text", "x": 36, "y": 270, "width": 180, "height": 18,
             "text": "Oylik daromad", "font_size": 12, "fill": "#64748B"},
            {"id": "card-1-value", "type": "text", "x": 36, "y": 294, "width": 180, "height": 30,
             "text": "$8,420", "font_size": 24, "fill": ink, "weight": 700},
            {"id": "card-2", "type": "card", "x": 18, "y": 360, "width": width - 36, "height": 96,
             "fill": surface, "radius": 18},
            {"id": "card-2-label", "type": "text", "x": 36, "y": 378, "width": 180, "height": 18,
             "text": "Yangi mijozlar", "font_size": 12, "fill": "#64748B"},
            {"id": "card-2-value", "type": "text", "x": 36, "y": 402, "width": 180, "height": 30,
             "text": "1,284", "font_size": 24, "fill": ink, "weight": 700},
            {"id": "chart", "type": "chart", "x": 18, "y": 474, "width": width - 36, "height": 230,
             "fill": surface, "radius": 18},
            {"id": "chart-title", "type": "text", "x": 36, "y": 492, "width": 180, "height": 18,
             "text": "Haftalik o'sish", "font_size": 13, "fill": ink, "weight": 700},
            {"id": "nav", "type": "frame", "x": 12, "y": height - 76, "width": width - 24, "height": 58,
             "fill": p, "radius": 22},
            {"id": "nav-home", "type": "text", "x": 0, "y": height - 56, "width": width / 4, "height": 20,
             "text": "⌂", "font_size": 22, "fill": "#FFFFFF", "align": "center"},
            {"id": "nav-chart", "type": "text", "x": width / 4, "y": height - 56, "width": width / 4,
             "height": 20, "text": "◫", "font_size": 22, "fill": "#93C5FD", "align": "center"},
            {"id": "nav-user", "type": "text", "x": width / 2, "y": height - 56, "width": width / 4,
             "height": 20, "text": "◉", "font_size": 22, "fill": "#93C5FD", "align": "center"},
        ]
        return {"name": "Mobile / Dashboard", "width": width, "height": height,
                "background": "#F1F5F9", "elements": elements}
    elements += [
        {"id": "bg", "type": "frame", "x": 0, "y": 0, "width": width, "height": height,
         "fill": "#F1F5F9", "radius": 0},
        {"id": "sidebar", "type": "frame", "x": 0, "y": 0, "width": 248, "height": height,
         "fill": p, "radius": 0},
        {"id": "logo", "type": "text", "x": 28, "y": 34, "width": 190, "height": 28,
         "text": "NEXUS / OS", "font_size": 16, "fill": "#FFFFFF", "weight": 700},
        {"id": "nav-title", "type": "text", "x": 30, "y": 104, "width": 160, "height": 18,
         "text": "ASOSIY", "font_size": 10, "fill": "#93C5FD", "weight": 700},
        {"id": "nav-1", "type": "badge", "x": 24, "y": 132, "width": 200, "height": 42,
         "text": "  ▦   Boshqaruv", "fill": "#FFFFFF", "text_color": p, "radius": 10, "opacity": 0.16},
        {"id": "nav-2", "type": "text", "x": 36, "y": 190, "width": 180, "height": 20,
         "text": "◫   Analitika", "font_size": 14, "fill": "#BFDBFE"},
        {"id": "nav-3", "type": "text", "x": 36, "y": 232, "width": 180, "height": 20,
         "text": "◉   Mijozlar", "font_size": 14, "fill": "#BFDBFE"},
        {"id": "nav-4", "type": "text", "x": 36, "y": 274, "width": 180, "height": 20,
         "text": "▣   Hisobotlar", "font_size": 14, "fill": "#BFDBFE"},
        {"id": "nav-5", "type": "text", "x": 36, "y": 316, "width": 180, "height": 20,
         "text": "⚙   Sozlamalar", "font_size": 14, "fill": "#BFDBFE"},
        {"id": "user-card", "type": "frame", "x": 20, "y": height - 96, "width": 208, "height": 64,
         "fill": "#FFFFFF", "radius": 12, "opacity": 0.12},
        {"id": "avatar", "type": "avatar", "x": 34, "y": height - 82, "width": 36, "height": 36,
         "fill": s},
        {"id": "user-name", "type": "text", "x": 80, "y": height - 78, "width": 130, "height": 18,
         "text": "Kapitan", "font_size": 13, "fill": "#FFFFFF", "weight": 700},
        {"id": "user-role", "type": "text", "x": 80, "y": height - 58, "width": 130, "height": 16,
         "text": "Administrator", "font_size": 10, "fill": "#93C5FD"},
        {"id": "header", "type": "frame", "x": 248, "y": 0, "width": width - 248, "height": 80,
         "fill": surface, "radius": 0},
        {"id": "header-title", "type": "text", "x": 288, "y": 26, "width": 400, "height": 30,
         "text": "Boshqaruv paneli", "font_size": 22, "fill": ink, "weight": 700},
        {"id": "search", "type": "input", "x": width - 480, "y": 20, "width": 260, "height": 40,
         "placeholder": "Qidirish...", "fill": "#F8FAFC", "border": "#E2E8F0", "radius": 10},
        {"id": "notify", "type": "circle", "x": width - 188, "y": 20, "width": 40, "height": 40,
         "fill": "#F1F5F9"},
        {"id": "header-user", "type": "avatar", "x": width - 132, "y": 18, "width": 44, "height": 44,
         "fill": s},
        {"id": "stat-1", "type": "card", "x": 288, "y": 112, "width": 300, "height": 138,
         "fill": surface, "radius": 18},
        {"id": "stat-1-label", "type": "text", "x": 312, "y": 132, "width": 220, "height": 18,
         "text": "UMUMIY DAROMAD", "font_size": 10, "fill": "#64748B", "weight": 700},
        {"id": "stat-1-value", "type": "text", "x": 312, "y": 158, "width": 220, "height": 40,
         "text": "$84,240", "font_size": 30, "fill": ink, "weight": 700},
        {"id": "stat-1-trend", "type": "badge", "x": 312, "y": 204, "width": 76, "height": 26,
         "text": "+18.2%", "fill": "#DCFCE7", "text_color": "#15803D", "radius": 13},
        {"id": "stat-2", "type": "card", "x": 604, "y": 112, "width": 300, "height": 138,
         "fill": surface, "radius": 18},
        {"id": "stat-2-label", "type": "text", "x": 628, "y": 132, "width": 220, "height": 18,
         "text": "FAOL MIJOZLAR", "font_size": 10, "fill": "#64748B", "weight": 700},
        {"id": "stat-2-value", "type": "text", "x": 628, "y": 158, "width": 220, "height": 40,
         "text": "12,842", "font_size": 30, "fill": ink, "weight": 700},
        {"id": "stat-2-trend", "type": "badge", "x": 628, "y": 204, "width": 76, "height": 26,
         "text": "+6.8%", "fill": "#DCFCE7", "text_color": "#15803D", "radius": 13},
        {"id": "stat-3", "type": "card", "x": 920, "y": 112, "width": 300, "height": 138,
         "fill": surface, "radius": 18},
        {"id": "stat-3-label", "type": "text", "x": 944, "y": 132, "width": 220, "height": 18,
         "text": "KONVERSIYA", "font_size": 10, "fill": "#64748B", "weight": 700},
        {"id": "stat-3-value", "type": "text", "x": 944, "y": 158, "width": 220, "height": 40,
         "text": "4.92%", "font_size": 30, "fill": ink, "weight": 700},
        {"id": "stat-3-trend", "type": "badge", "x": 944, "y": 204, "width": 76, "height": 26,
         "text": "+2.1%", "fill": "#DCFCE7", "text_color": "#15803D", "radius": 13},
        {"id": "chart", "type": "chart", "x": 288, "y": 278, "width": 632, "height": 330,
         "fill": surface, "radius": 18},
        {"id": "chart-title", "type": "text", "x": 312, "y": 298, "width": 300, "height": 22,
         "text": "Daromad dinamikasi", "font_size": 15, "fill": ink, "weight": 700},
        {"id": "chart-legend", "type": "text", "x": 760, "y": 300, "width": 130, "height": 18,
         "text": "● 2026", "font_size": 11, "fill": "#64748B", "align": "right"},
        {"id": "table", "type": "card", "x": 944, "y": 278, "width": 276, "height": 330,
         "fill": surface, "radius": 18},
        {"id": "table-title", "type": "text", "x": 968, "y": 298, "width": 220, "height": 22,
         "text": "So'nggi harakatlar", "font_size": 15, "fill": ink, "weight": 700},
        {"id": "row-1", "type": "line", "x": 968, "y": 338, "width": 228, "height": 1,
         "stroke": "#E2E8F0", "stroke_width": 1},
        {"id": "row-1-name", "type": "text", "x": 968, "y": 354, "width": 160, "height": 18,
         "text": "Yangi buyurtma", "font_size": 12, "fill": ink, "weight": 600},
        {"id": "row-1-value", "type": "text", "x": 968, "y": 376, "width": 160, "height": 16,
         "text": "+$1,240", "font_size": 11, "fill": "#15803D"},
        {"id": "row-2", "type": "line", "x": 968, "y": 404, "width": 228, "height": 1,
         "stroke": "#E2E8F0", "stroke_width": 1},
        {"id": "row-2-name", "type": "text", "x": 968, "y": 420, "width": 160, "height": 18,
         "text": "Yangi mijoz", "font_size": 12, "fill": ink, "weight": 600},
        {"id": "row-2-value", "type": "text", "x": 968, "y": 442, "width": 160, "height": 16,
         "text": "+48 ta", "font_size": 11, "fill": "#15803D"},
        {"id": "row-3", "type": "line", "x": 968, "y": 470, "width": 228, "height": 1,
         "stroke": "#E2E8F0", "stroke_width": 1},
        {"id": "row-3-name", "type": "text", "x": 968, "y": 486, "width": 160, "height": 18,
         "text": "To'lov qabul qilindi", "font_size": 12, "fill": ink, "weight": 600},
        {"id": "row-3-value", "type": "text", "x": 968, "y": 508, "width": 160, "height": 16,
         "text": "+$560", "font_size": 11, "fill": "#15803D"},
    ]
    return {"name": "Desktop / Analytics", "width": width, "height": height,
            "background": "#F1F5F9", "elements": elements}


def _figma_landing_frame(width: int, height: int, palette: dict, mobile: bool = False) -> dict:
    p, s, surface, ink = palette["primary"], palette["secondary"], palette["surface"], palette["text"]
    elements = []
    if mobile:
        elements += [
            {"id": "hero", "type": "frame", "x": 0, "y": 0, "width": width, "height": 520,
             "fill": p, "radius": 0},
            {"id": "orb", "type": "circle", "x": width - 160, "y": -80, "width": 280, "height": 280,
             "fill": s, "opacity": 0.30},
            {"id": "brand", "type": "text", "x": 24, "y": 28, "width": 240, "height": 24,
             "text": "NEXUS", "font_size": 14, "fill": "#FFFFFF", "weight": 700},
            {"id": "menu", "type": "text", "x": width - 68, "y": 28, "width": 44, "height": 20,
             "text": "☰", "font_size": 20, "fill": "#FFFFFF", "align": "right"},
            {"id": "title", "type": "text", "x": 24, "y": 104, "width": width - 48, "height": 110,
             "text": "Ishingizni\ntezlashtiring.", "font_size": 38, "fill": "#FFFFFF", "weight": 700},
            {"id": "copy", "type": "text", "x": 24, "y": 232, "width": width - 48, "height": 56,
             "text": "Bir platformada g'oya, dizayn va natija.", "font_size": 14, "fill": "#DBEAFE"},
            {"id": "cta", "type": "button", "x": 24, "y": 310, "width": width - 48, "height": 48,
             "text": "Bepul boshlash", "fill": s, "text_color": "#082F49", "radius": 10},
            {"id": "preview", "type": "card", "x": 24, "y": 390, "width": width - 48, "height": 180,
             "fill": surface, "radius": 18},
            {"id": "preview-title", "type": "text", "x": 42, "y": 410, "width": 160, "height": 18,
             "text": "Bugungi natija", "font_size": 12, "fill": "#64748B"},
            {"id": "preview-value", "type": "text", "x": 42, "y": 436, "width": 160, "height": 34,
             "text": "$12,480", "font_size": 26, "fill": ink, "weight": 700},
            {"id": "preview-chart", "type": "chart", "x": 42, "y": 480, "width": width - 84, "height": 70,
             "fill": "#F8FAFC", "radius": 10},
            {"id": "feature-1", "type": "card", "x": 18, "y": 548, "width": width - 36, "height": 96,
             "fill": surface, "radius": 16},
            {"id": "feature-1-title", "type": "text", "x": 38, "y": 566, "width": 200, "height": 18,
             "text": "Tezkor ish oqimi", "font_size": 14, "fill": ink, "weight": 700},
            {"id": "feature-1-copy", "type": "text", "x": 38, "y": 590, "width": width - 76, "height": 34,
             "text": "Vazifani bir necha daqiqada yakunlang.", "font_size": 11, "fill": "#64748B"},
            {"id": "feature-2", "type": "card", "x": 18, "y": 656, "width": width - 36, "height": 96,
             "fill": surface, "radius": 16},
            {"id": "feature-2-title", "type": "text", "x": 38, "y": 674, "width": 200, "height": 18,
             "text": "Bir tizim", "font_size": 14, "fill": ink, "weight": 700},
            {"id": "feature-2-copy", "type": "text", "x": 38, "y": 698, "width": width - 76, "height": 34,
             "text": "Dizayn, kod va natija bir joyda.", "font_size": 11, "fill": "#64748B"},
        ]
        return {"name": "Mobile / Landing", "width": width, "height": height,
                "background": "#F8FAFC", "elements": elements}
    elements += [
        {"id": "hero", "type": "frame", "x": 0, "y": 0, "width": width, "height": 620,
         "fill": p, "radius": 0},
        {"id": "orb-1", "type": "circle", "x": width - 420, "y": -180, "width": 620, "height": 620,
         "fill": s, "opacity": 0.22},
        {"id": "orb-2", "type": "circle", "x": -180, "y": 360, "width": 460, "height": 460,
         "fill": "#FFFFFF", "opacity": 0.06},
        {"id": "brand", "type": "text", "x": 72, "y": 36, "width": 220, "height": 28,
         "text": "NEXUS", "font_size": 17, "fill": "#FFFFFF", "weight": 700},
        {"id": "nav-product", "type": "text", "x": 420, "y": 40, "width": 100, "height": 20,
         "text": "Mahsulot", "font_size": 13, "fill": "#BFDBFE"},
        {"id": "nav-solutions", "type": "text", "x": 540, "y": 40, "width": 100, "height": 20,
         "text": "Yechimlar", "font_size": 13, "fill": "#BFDBFE"},
        {"id": "nav-pricing", "type": "text", "x": 660, "y": 40, "width": 100, "height": 20,
         "text": "Narxlar", "font_size": 13, "fill": "#BFDBFE"},
        {"id": "nav-cta", "type": "button", "x": width - 196, "y": 28, "width": 128, "height": 40,
         "text": "Boshlash", "fill": s, "text_color": "#082F49", "radius": 8},
        {"id": "title", "type": "text", "x": 72, "y": 156, "width": 620, "height": 180,
         "text": "G'oyadan natijagacha\nbir platformada.", "font_size": 56, "fill": "#FFFFFF", "weight": 700},
        {"id": "copy", "type": "text", "x": 76, "y": 356, "width": 540, "height": 64,
         "text": "Dizayn, avtomatlashtirish va jamoa ishini birlashtirgan\nstudio — tezroq natija uchun.", "font_size": 17,
         "fill": "#DBEAFE"},
        {"id": "cta-primary", "type": "button", "x": 76, "y": 452, "width": 188, "height": 54,
         "text": "Bepul boshlash", "fill": s, "text_color": "#082F49", "radius": 10},
        {"id": "cta-secondary", "type": "button", "x": 280, "y": 452, "width": 164, "height": 54,
         "text": "Demo ko'rish", "fill": "#FFFFFF", "text_color": p, "radius": 10, "opacity": 0.12},
        {"id": "proof", "type": "text", "x": 76, "y": 540, "width": 520, "height": 20,
         "text": "500+ jamoa ishonadi  ·  4.9/5 reyting", "font_size": 12, "fill": "#93C5FD"},
        {"id": "hero-card", "type": "card", "x": 828, "y": 116, "width": 540, "height": 408,
         "fill": surface, "radius": 24},
        {"id": "hero-card-title", "type": "text", "x": 858, "y": 144, "width": 260, "height": 22,
         "text": "Studio / Umumiy ko'rinish", "font_size": 14, "fill": ink, "weight": 700},
        {"id": "hero-card-badge", "type": "badge", "x": 1208, "y": 142, "width": 130, "height": 28,
         "text": "LIVE", "fill": "#DCFCE7", "text_color": "#15803D", "radius": 14},
        {"id": "hero-stat-1", "type": "text", "x": 858, "y": 190, "width": 160, "height": 18,
         "text": "Daromad", "font_size": 11, "fill": "#64748B"},
        {"id": "hero-stat-1-value", "type": "text", "x": 858, "y": 214, "width": 200, "height": 34,
         "text": "$84,240", "font_size": 26, "fill": ink, "weight": 700},
        {"id": "hero-chart", "type": "chart", "x": 858, "y": 266, "width": 480, "height": 180,
         "fill": "#F8FAFC", "radius": 12},
        {"id": "hero-row-1", "type": "text", "x": 858, "y": 466, "width": 240, "height": 18,
         "text": "●  Faol vazifalar        24", "font_size": 12, "fill": "#475569"},
        {"id": "hero-row-2", "type": "text", "x": 1128, "y": 466, "width": 210, "height": 18,
         "text": "●  Yakunlangan        128", "font_size": 12, "fill": "#475569"},
        {"id": "logos", "type": "text", "x": 72, "y": 668, "width": width - 144, "height": 22,
         "text": "ACME      NORTHSTAR      VERTEX      LUMEN      ORBIT", "font_size": 12,
         "fill": "#64748B"},
        {"id": "section-title", "type": "text", "x": 72, "y": 724, "width": 600, "height": 36,
         "text": "Nega Nexus?", "font_size": 28, "fill": ink, "weight": 700},
        {"id": "feature-1", "type": "card", "x": 72, "y": 782, "width": 380, "height": 150,
         "fill": surface, "radius": 18},
        {"id": "feature-1-icon", "type": "circle", "x": 96, "y": 806, "width": 42, "height": 42,
         "fill": "#E0F2FE"},
        {"id": "feature-1-title", "type": "text", "x": 96, "y": 858, "width": 300, "height": 22,
         "text": "Tezkor ish oqimi", "font_size": 15, "fill": ink, "weight": 700},
        {"id": "feature-1-copy", "type": "text", "x": 96, "y": 884, "width": 320, "height": 32,
         "text": "G'oyadan natijagacha bir necha daqiqa.", "font_size": 11, "fill": "#64748B"},
        {"id": "feature-2", "type": "card", "x": 476, "y": 782, "width": 380, "height": 150,
         "fill": surface, "radius": 18},
        {"id": "feature-2-icon", "type": "circle", "x": 500, "y": 806, "width": 42, "height": 42,
         "fill": "#DCFCE7"},
        {"id": "feature-2-title", "type": "text", "x": 500, "y": 858, "width": 300, "height": 22,
         "text": "Bir tizim", "font_size": 15, "fill": ink, "weight": 700},
        {"id": "feature-2-copy", "type": "text", "x": 500, "y": 884, "width": 320, "height": 32,
         "text": "Dizayn, kod va natija bir joyda.", "font_size": 11, "fill": "#64748B"},
    ]
    return {"name": "Desktop / Landing", "width": width, "height": height,
            "background": "#F8FAFC", "elements": elements}


def _figma_render_preview(html_path: str, png_path: str) -> bool:
    """HTML preview'ni haqiqiy PNG'ga aylantiradi (token talab qilmaydi).

    Playwright'ning sync API'si backendning asyncio oqimida ishlamaydi
    ("Sync API inside asyncio loop"). Shuning uchun render alohida oqimda
    bajariladi — CLI va server ikkalasi ham ishlaydi.
    """
    import concurrent.futures

    def _render() -> bool:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
            page.goto(pathlib.Path(html_path).as_uri(), wait_until="load", timeout=20000)
            page.wait_for_timeout(300)
            page.screenshot(path=png_path, full_page=True)
            browser.close()
        return os.path.isfile(png_path) and os.path.getsize(png_path) > 5000

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return bool(pool.submit(_render).result(timeout=60))
    except Exception as exc:
        LOGGER.warning("Figma preview render xatosi: %s: %s", type(exc).__name__, exc)
        return False


def _figma_render_html(frames: list, palette: dict, title: str) -> str:
    cards = []
    for frame in frames:
        svg = _figma_frame_svg(frame, palette)
        cards.append(
            f'<section class="frame"><div class="label">{_figma_escape(frame.get("name"))} '
            f'· {frame.get("width")}×{frame.get("height")}</div>'
            f'<div class="canvas">{svg}</div></section>'
        )
    colors = "".join(
        f'<span class="swatch" style="background:{_figma_escape(c)}"><i>{_figma_escape(k)}</i></span>'
        for k, c in palette.items()
    )
    return f"""<!doctype html>
<html lang="uz"><head><meta charset="utf-8"><title>{_figma_escape(title)}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:#0B1220; color:#E2E8F0;
         font-family: Inter, "Segoe UI", Arial, sans-serif; }}
  header {{ padding:28px 36px 18px; display:flex; align-items:end; justify-content:space-between; }}
  h1 {{ margin:0; font-size:26px; letter-spacing:-0.02em; }}
  header p {{ margin:6px 0 0; color:#94A3B8; font-size:13px; }}
  .tokens {{ display:flex; gap:8px; flex-wrap:wrap; justify-content:flex-end; max-width:640px; }}
  .swatch {{ width:88px; height:42px; border-radius:8px; display:flex; align-items:end;
             padding:6px; font-size:9px; color:#0F172A; box-shadow:0 0 0 1px #ffffff22 inset; }}
  .swatch i {{ font-style:normal; opacity:.75; }}
  main {{ padding:14px 36px 42px; display:flex; gap:34px; align-items:flex-start; flex-wrap:wrap; }}
  .frame {{ display:flex; flex-direction:column; gap:10px; }}
  .label {{ font-size:11px; color:#94A3B8; letter-spacing:.08em; text-transform:uppercase; }}
  .canvas {{ background:#fff; border-radius:18px; overflow:hidden;
             box-shadow:0 24px 70px #00000066, 0 0 0 1px #ffffff18; }}
  .canvas svg {{ display:block; width:100%; height:auto; }}
  footer {{ padding:0 36px 34px; color:#64748B; font-size:11px; }}
</style></head><body>
<header><div><h1>{_figma_escape(title)}</h1>
<p>Tokenless local design · SVG importga tayyor · Figma cloud'ga yuborilmagan</p></div>
<div class="tokens">{colors}</div></header>
<main>{''.join(cards)}</main>
<footer>Har bir frame alohida SVG sifatida saqlangan. Figma'da File → Import yoki drag &amp; drop orqali oching.</footer>
</body></html>"""


_REF_IMAGE_RE = re.compile(r"[A-Za-z0-9_./\\-]+\.(?:png|jpe?g|webp)\b", re.I)


def _find_reference_image(text: str, agent_id: str = "designer") -> str:
    """92.11: talab matnida ko'rsatilgan mavjud rasm yo'lini topadi (referens dizayn).

    Operator dizaynni rasm qilib tashlasa (skrinshot/Figma eksport), designer
    `figma_sync ... local` orqali shu rasmni referens sifatida ishlatadi.
    Nomzodlar: aytilgan yo'l (abs yoki nisbiy), vazifa papkasi, agent papkasi,
    `_inputs` papkasi — fayl nomi bo'yicha ham.
    """
    roots: List[str] = []
    try:
        import workspace_manager  # noqa: PLC0415 - ixtiyoriy
        task_id = _current_task_id(agent_id)
        if task_id:
            roots.append(workspace_manager.get_task_workspace(agent_id, task_id))
        roots.append(workspace_manager.get_agent_workspace(agent_id))
        inputs_dir = getattr(workspace_manager, "INPUTS_ROOT", "")
        if inputs_dir:
            roots.append(inputs_dir)
    except Exception as exc:  # noqa: BLE001 - workspace yo'llari bo'lmasa ham davom etamiz
        LOGGER.debug("Reference uchun workspace yo'llari olinmadi: %s", exc)
    for match in _REF_IMAGE_RE.finditer(text or ""):
        token = match.group(0).strip("'\"`")
        candidates = [token]
        for root in roots:
            candidates.append(os.path.join(root, token))
            candidates.append(os.path.join(root, os.path.basename(token)))
        for candidate in candidates:
            try:
                if os.path.isfile(candidate):
                    return os.path.abspath(candidate)
            except OSError:
                continue
    return ""


def tool_figma_local_spec(requirement: str, file_key: str = "", agent_id: str = "designer") -> dict:
    """Tokenless Figma-import dizayn to'plamini yaratadi.

    REST token yoki Figma desktop kerak emas. Natija: ko'p ekranli SVG
    fayllar, importga tayyor JSON spec, HTML va PNG preview. `synced: false`
    — bu Figma cloud'ga yozilgan degani emas, lekin Figma'ga qo'lda import
    qilish mumkin.
    """
    text = (requirement or "").strip()
    if not text:
        return {"success": False, "tool": "figma_local_spec", "error": "Talab matni bo'sh"}
    try:
        import app_adapter
        parsed = app_adapter.parse_visual_spec(text)
    except Exception:
        parsed = {"colors": ["#101828", "#38BDF8"], "background": "#F8FAFC"}
    colors = [c for c in (parsed.get("colors") or []) if isinstance(c, str) and c.startswith("#")]
    if not colors:
        colors = ["#2563EB"]
    elif len(colors) == 1:
        # Bitta rang ("yashil aksent") yo'qolmasin: ikkinchi rang faqat
        # kontrast uchun qo'shiladi, asosiy rang saqlanadi.
        colors.append("#D4AF37" if colors[0] != "#D4AF37" else "#2563EB")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
    size_match = re.search(r"(\d{3,4})\s*[x×]\s*(\d{3,4})", text)
    width, height = (int(size_match.group(1)), int(size_match.group(2))) if size_match else (1440, 900)
    width, height = max(320, min(2560, width)), max(480, min(1600, height))
    palette = {
        "primary": colors[0],
        "secondary": colors[1],
        "background": parsed.get("background") or "#F8FAFC",
        "surface": "#FFFFFF",
        "text": "#0F172A",
    }
    lowered = text.lower()
    if any(key in lowered for key in ("login", "kirish", "auth", "sign in")):
        frames = [_figma_login_frame(width, height, palette)]
        if width > 700:
            frames.append(_figma_login_frame(390, 844, palette, mobile=True))
    elif any(key in lowered for key in ("dashboard", "panel", "statistika", "analitika", "admin")):
        frames = [_figma_dashboard_frame(width, height, palette)]
        if width > 700:
            frames.append(_figma_dashboard_frame(390, 844, palette, mobile=True))
    elif any(key in lowered for key in ("mobil", "mobile", "ios", "android", "telefon")):
        frames = [_figma_landing_frame(390, 844, palette, mobile=True),
                  _figma_dashboard_frame(390, 844, palette, mobile=True)]
    elif any(key in lowered for key in ("do'kon", "dokon", "shop", "ecommerce", "mahsulot", "catalog")):
        frames = [_figma_landing_frame(width, height, palette)]
        frames[0]["name"] = "Desktop / Storefront"
        frames.append(_figma_landing_frame(390, 844, palette, mobile=True))
        frames[-1]["name"] = "Mobile / Storefront"
    else:
        frames = [_figma_landing_frame(width, height, palette)]
        if width > 700:
            frames.append(_figma_landing_frame(390, 844, palette, mobile=True))

    safe_title = re.sub(r"[^A-Za-z0-9_-]+", "_", text.splitlines()[0][:48]).strip("_") or "design"
    out_dir = _agent_out_dir(agent_id)
    os.makedirs(out_dir, exist_ok=True)
    spec_path = os.path.join(out_dir, f"figma_spec_{digest}.json")
    html_path = os.path.join(out_dir, f"figma_preview_{digest}.html")
    preview_path = os.path.join(out_dir, f"figma_preview_{digest}.png")
    svg_paths = []
    for index, frame in enumerate(frames):
        svg_path = os.path.join(out_dir, f"figma_{digest}_{index + 1}_{safe_title}.svg")
        with open(svg_path, "w", encoding="utf-8") as handle:
            handle.write(_figma_frame_svg(frame, palette))
        svg_paths.append(os.path.abspath(svg_path))
    # 92.8: asosiy yo'l — HTML/CSS mockup (login/dashboard/landing/pricing, 12 ustun,
    # real matn, dizayn tokenlari) va undan Playwright bilan PNG 1600x1000.
    # Render bo'lmasa (Playwright yo'q) — eski SVG galereya yo'li zaxira bo'lib qoladi.
    mockup: dict = {}
    reference_image = _find_reference_image(text, agent_id)
    try:
        import design_studio  # noqa: PLC0415 - ixtiyoriy qatlam
        if reference_image:
            # Operator dizaynni rasm qilib tashlagan: vision tahlil -> ekran/palitra/sarlavha.
            mockup = design_studio.build_from_reference(reference_image, text, out_dir, filename="mockup.html")
        else:
            mockup = design_studio.build_mockup(text, out_dir, filename="mockup.html")
    except Exception as exc:  # noqa: BLE001 - mockup yiqilsa SVG zaxira ishlaydi
        LOGGER.warning("HTML mockup yaratilmadi: %s: %s", type(exc).__name__, exc)
        mockup = {}
    html_design = bool(mockup.get("render_ok") and mockup.get("html_path") and mockup.get("png_path"))
    if html_design:
        design_mode = "local_html"
        primary_html = os.path.abspath(str(mockup["html_path"]))
        primary_preview = os.path.abspath(str(mockup["png_path"]))
        preview_ok = True
        note = ("Lokal HTML/CSS mockup (12 ustun, real matn) + PNG 1600x1000 — "
                "Figma cloud'ga yuborilmagan; SVG'lar Figma'ga import qilish mumkin.")
    else:
        design_mode = "local_svg"
        primary_html = os.path.abspath(html_path)
        with open(html_path, "w", encoding="utf-8") as handle:
            handle.write(_figma_render_html(frames, palette, text.splitlines()[0][:80]))
        preview_ok = _figma_render_preview(html_path, preview_path)
        primary_preview = os.path.abspath(preview_path) if preview_ok else ""
        note = ("Lokal SVG/JSON dizayn (HTML render qilinmadi) — Figma cloud'ga yuborilmagan; "
                "Figma'ga import qilish mumkin.")
    payload = {
        "name": text.splitlines()[0][:60],
        "synced": False,
        "mode": "local_spec",
        "design": design_mode,
        "file_key": (file_key or "").strip() or None,
        "frames": frames,
        "tokens": _figma_tokens(palette),
        "design_tokens": mockup.get("tokens") or {},
        "mockup": {
            "screen": mockup.get("screen") or "",
            "brand": mockup.get("brand") or "",
            "grid_columns": mockup.get("grid_columns") or 0,
            "placeholders": mockup.get("placeholders") or [],
            "reference_image": mockup.get("reference_image") or "",
            "reference": mockup.get("reference") or {},
            "reference_error": mockup.get("reference_error") or "",
        },
        "assets": {
            "spec": os.path.abspath(spec_path),
            "html": primary_html,
            "preview": primary_preview or None,
            "mockup": os.path.abspath(str(mockup.get("html_path") or "")) or None,
            "svg": svg_paths,
        },
        "note": note,
        "seed": digest,
    }
    with open(spec_path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    return {
        "success": True,
        "tool": "figma_local_spec",
        "mode": "local_spec",
        "design": design_mode,
        "synced": False,
        "spec_path": os.path.abspath(spec_path),
        "svg_paths": svg_paths,
        "html_path": primary_html,
        "mockup_path": os.path.abspath(str(mockup.get("html_path") or "")),
        "mockup_png": os.path.abspath(str(mockup.get("png_path") or "")),
        "preview_path": primary_preview or None,
        "preview_ok": bool(preview_ok),
        "screen": mockup.get("screen") or "",
        "grid_columns": mockup.get("grid_columns") or 0,
        "mockup_render_ok": bool(html_design),
        "placeholders": mockup.get("placeholders") or [],
        "reference_image": mockup.get("reference_image") or "",
        "reference": mockup.get("reference") or {},
        "reference_error": mockup.get("reference_error") or "",
        "frames": len(frames),
        "elements": sum(len(f.get("elements") or []) for f in frames),
        "tokens": len(palette) + 4,
        "design_tokens": mockup.get("tokens") or {},
        "bytes": os.path.getsize(spec_path),
        "note": note,
    }

def tool_notion_api(action: str = "search", payload: str = "", title: str = "") -> dict:
    """Notion API. NOTION_TOKEN bo'lsa haqiqiy so'rov, bo'lmasa halol xato.

    `action="draft"` — token shart emas: lokal qoralama (Markdown + Notion
    bloklari) yaraladi. Bu hech qachon "Notion'ga yozildi" deb da'vo qilinmaydi.
    """
    if (action or "").strip().lower() in {"draft", "local", "local_draft"}:
        return tool_notion_draft(title or "Conduit qoralamasi", payload)
    token = os.environ.get("NOTION_TOKEN", "").strip()
    if not token:
        return {
            "success": False,
            "tool": "notion_api",
            "error": "NOTION_TOKEN sozlanmagan. Sozlash: NOTION_TOKEN=secret-... env qo'shing (notion.so/my-integrations).",
            "configured": False,
            "hint": "Token bo'lmasa ham ishlaydi: python tools.py notion_api draft \"<sarlavha>\" \"<matn>\" — lokal qoralama (synced: false).",
        }
    import urllib.request

    url = "https://api.notion.com/v1/databases" if action == "search" else f"https://api.notion.com/v1/{action}"
    body = json.dumps({"page_size": 5} if action == "search" else {}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Notion-Version", "2022-06-28")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {"success": True, "tool": "notion_api", "action": action, "results": len(data.get("results", []))}
    except Exception as exc:
        return {"success": False, "tool": "notion_api", "error": str(exc)[:200], "configured": True}


def tool_slack_api(action: str = "post", channel: str = "", text: str = "Conduit xabari") -> dict:
    """Slack API. SLACK_BOT_TOKEN bo'lsa haqiqiy xabar, bo'lmasa halol xato.

    `action="draft"` — token shart emas: yuborilmagan xabar qoralamasi
    (JSON payload + ko'rinish) yaraladi.
    """
    if (action or "").strip().lower() in {"draft", "local", "local_draft"}:
        return tool_slack_draft(channel, text)
    token = os.environ.get("SLACK_BOT_TOKEN", "").strip()
    if not token:
        return {
            "success": False,
            "tool": "slack_api",
            "error": "SLACK_BOT_TOKEN sozlanmagan. Sozlash: api.slack.com/apps -> Bot Token.",
            "configured": False,
            "hint": "Token bo'lmasa ham ishlaydi: python tools.py slack_api draft \"#kanal\" \"<xabar>\" — lokal qoralama (synced: false).",
        }
    import urllib.request
    import urllib.parse

    data = urllib.parse.urlencode({"channel": channel or "#general", "text": text[:500]}).encode("utf-8")
    req = urllib.request.Request("https://slack.com/api/chat.postMessage", data=data, method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        ok = bool(data.get("ok"))
        return {"success": ok, "tool": "slack_api", "error": data.get("error", "") if not ok else ""}
    except Exception as exc:
        return {"success": False, "tool": "slack_api", "error": str(exc)[:200], "configured": True}


_SEARCH_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def _clean_text(raw: str) -> str:
    """HTML fragmentdan teglarni olib tashlab, bo'sh joyni normallashtiradi."""
    import html as _html

    text = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", _html.unescape(text)).strip()


def _unwrap_ddg_url(url: str) -> str:
    """DuckDuckGo redirect (`/l/?uddg=...`) havolasini asl manzilga aylantiradi."""
    from urllib.parse import unquote

    match = re.search(r"uddg=([^&]+)", url or "")
    if match:
        return unquote(match.group(1))
    if url.startswith("//"):
        return "https:" + url
    return url


def _parse_ddg_html(html_text: str, limit: int) -> list:
    """DuckDuckGo HTML natijalari: sarlavha + havola + snippet."""
    results = []
    anchors = list(re.finditer(
        r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html_text, re.S
    ))
    for index, match in enumerate(anchors[:limit]):
        url = _unwrap_ddg_url(match.group(1))
        title = _clean_text(match.group(2))
        end = anchors[index + 1].start() if index + 1 < len(anchors) else len(html_text)
        block = html_text[match.end():end]
        snippet_match = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', block, re.S)
        snippet = _clean_text(snippet_match.group(1)) if snippet_match else ""
        if title and url.startswith("http"):
            results.append({"title": title[:140], "url": url[:400], "snippet": snippet[:280]})
    return results


def _parse_ddg_lite(html_text: str, limit: int) -> list:
    """lite.duckduckgo.com jadval ko'rinishidagi natijalar."""
    results = []
    rows = re.findall(
        r"<a[^>]+class=['\"]result-link['\"][^>]+href=['\"]([^'\"]+)['\"][^>]*>(.*?)</a>"
        r".*?(?:class=['\"]result-snippet['\"][^>]*>(.*?)</td>)?",
        html_text, re.S,
    )
    for url, title, snippet in rows[:limit]:
        title = _clean_text(title)
        if title and url.startswith("http"):
            results.append({
                "title": title[:140],
                "url": _unwrap_ddg_url(url)[:400],
                "snippet": _clean_text(snippet)[:280],
            })
    return results


def _parse_bing(html_text: str, limit: int) -> list:
    """Bing HTML natijalari (DDG javob bermasa ishlatiladigan zaxira)."""
    results = []
    for block in re.findall(r'<li class="b_algo".*?</li>', html_text, re.S):
        link = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not link:
            continue
        url = _unwrap_ddg_url(link.group(1))
        snippet = ""
        para = re.search(r"<p[^>]*>(.*?)</p>", block, re.S)
        if para:
            snippet = _clean_text(para.group(1))
        if url.startswith("http"):
            results.append({
                "title": _clean_text(link.group(2))[:140],
                "url": url[:400],
                "snippet": snippet[:280],
            })
        if len(results) >= limit:
            break
    return results


def tool_web_search(query: str, limit: int = 5) -> dict:
    """Veb qidiruv: DuckDuckGo (html → lite) va zaxira Bing.

    Natija endi faqat havola emas — `snippet` ham qaytadi, chunki agent
    sahifani ochmasdan ham javobni shu yerdan olishi mumkin. Birinchi manba
    javob bermasa keyingisiga o'tiladi, shuning uchun qidiruv "ishlamayapti"
    holati kamayadi.
    """
    if not (query or "").strip():
        return {"success": False, "tool": "web_search", "error": "So'rov bo'sh"}
    try:
        import httpx
    except ImportError:
        return {"success": False, "tool": "web_search", "error": "httpx o'rnatilmagan"}

    want = max(1, min(10, int(limit or 5)))
    attempts = (
        ("https://html.duckduckgo.com/html/", _parse_ddg_html),
        ("https://lite.duckduckgo.com/lite/", _parse_ddg_lite),
        ("https://www.bing.com/search", _parse_bing),
    )
    errors = []
    for endpoint, parser in attempts:
        try:
            resp = httpx.get(
                endpoint,
                params={"q": query},
                headers={"User-Agent": _SEARCH_UA, "Accept-Language": "uz,en;q=0.8,ru;q=0.6"},
                timeout=20.0,
                follow_redirects=True,
            )
            results = parser(resp.text, want)
        except Exception as exc:  # noqa: BLE001 - har bir manba mustaqil sinaladi
            errors.append(f"{endpoint.split('/')[2]}: {type(exc).__name__}")
            continue
        if results:
            return {
                "success": True,
                "tool": "web_search",
                "query": query[:120],
                "source": endpoint.split("/")[2],
                "count": len(results),
                "results": results,
            }
        errors.append(f"{endpoint.split('/')[2]}: natija yo'q")

    return {
        "success": False,
        "tool": "web_search",
        "error": "Qidiruv manbalari natija bermadi: " + "; ".join(errors)[:220],
        "query": query[:120],
    }

SITE_METRICS_JS = r"""
const { chromium } = require('playwright');

(async () => {
  const url = process.argv[2];
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    const errors = [];
    page.on('pageerror', (err) => errors.push(String(err).slice(0, 200)));
    await page.goto(url, { waitUntil: 'load', timeout: 30000 });
    const metrics = await page.evaluate(async () => {
      const root = document.documentElement;
      const h1 = document.querySelector('h1');
      const canvas = document.querySelector('canvas.scene3d');
      let frames = 0;
      if (canvas) {
        const start = performance.now();
        await new Promise((resolve) => {
          function step() {
            frames += 1;
            if (performance.now() - start >= 1000) { resolve(); return; }
            requestAnimationFrame(step);
          }
          requestAnimationFrame(step);
        });
      }
      return {
        overflow: root.scrollWidth - root.clientWidth,
        scrollWidth: root.scrollWidth,
        clientWidth: root.clientWidth,
        h1: h1 ? (h1.textContent || '').trim().slice(0, 120) : '',
        title: document.title,
        canvas3d: document.querySelectorAll('canvas.scene3d').length,
        webgl: canvas ? canvas.dataset.webgl === '1' : null,
        scene_frames: canvas ? Number(canvas.dataset.frames || 0) : null,
        fps: canvas ? frames : null,
        // 92.7: bo'lim kontenti konteynerning 50% dan kami va markazda emas — sanaladi.
        halfEmpty: (() => {
          let count = 0;
          document.querySelectorAll('main section').forEach((section) => {
            const container = section.querySelector('.container');
            if (!container) { return; }
            const box = container.getBoundingClientRect();
            const style = getComputedStyle(container);
            const padL = parseFloat(style.paddingLeft) || 0;
            const padR = parseFloat(style.paddingRight) || 0;
            const innerLeft = box.left + padL;
            const innerRight = box.right - padR;
            const inner = innerRight - innerLeft;
            if (inner <= 0) { return; }
            let left = Infinity;
            let right = -Infinity;
            Array.from(container.children).forEach((child) => {
              const r = child.getBoundingClientRect();
              if (r.width <= 0 || r.height <= 0) { return; }
              const pos = getComputedStyle(child).position;
              if (pos === 'absolute' || pos === 'fixed') { return; }
              left = Math.min(left, r.left);
              right = Math.max(right, r.right);
            });
            if (!isFinite(left) || !isFinite(right)) { return; }
            const content = right - left;
            const centerDelta = Math.abs((left + right) / 2 - (innerLeft + innerRight) / 2);
            const centered = centerDelta <= Math.max(24, inner * 0.06);
            if (content < inner * 0.5 && !centered) { count += 1; }
          });
          return count;
        })(),
      };
    });
    console.log(JSON.stringify(Object.assign({ success: true }, metrics, { errors })));
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.log(JSON.stringify({ success: false, error: String(err).slice(0, 300) }));
  process.exit(1);
});
"""


SITE_PREVIEW_JS = r"""
// 64-bo'lim: to'liq sahifa preview. lazy rasmlar va scroll-reveal faqat
// sahifani aylanib chiqqach faollashadi, shuning uchun skrinshotdan oldin
// pastga qadar scroll qilamiz (aks holda preview'da bo'sh kartalar qoladi).
const { chromium } = require('playwright');

(async () => {
  const url = process.argv[2];
  const out = process.argv[3];
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    await page.goto(url, { waitUntil: 'load', timeout: 30000 });
    await page.waitForTimeout(700);
    const height = await page.evaluate(() => document.documentElement.scrollHeight);
    for (let y = 0; y < height; y += 700) {
      await page.evaluate((top) => window.scrollTo(0, top), y);
      await page.waitForTimeout(120);
    }
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    await page.waitForTimeout(500);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(250);
    await page.screenshot({ path: out, fullPage: true });
    console.log(JSON.stringify({ success: true, height }));
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.log(JSON.stringify({ success: false, error: String(err).slice(0, 300) }));
  process.exit(1);
});
"""


def measure_site_layout(index_path: str) -> dict:
    """Saytni 1440px da ochib, gorizontal toshib ketishni o'lchaydi.

    Brauzer bo'lmasa (CI'da Playwright yo'q) halol `success: False` qaytadi —
    sayt yaratilishi bekor qilinmaydi, faqat `quality.overflow` o'lchanmaydi.
    """
    file_url = "file:///" + os.path.abspath(index_path).replace("\\", "/")
    return run_node_script(
        SITE_METRICS_JS,
        [file_url],
        timeout=60,
        base_dir=os.path.dirname(os.path.abspath(__file__)),
    )



def tool_create_model(kind: str, out_path: str = None, agent_id: str = None) -> dict:
    """Parametrik 3D modelni GLB qilib yozadi (78-bo'lim)."""
    try:
        import model_gen
    except ImportError as exc:
        return {"success": False, "tool": "model_create", "error": f"model_gen yuklanmadi: {exc}"}
    agent = agent_id or os.environ.get("CONDUIT_AGENT") or "sculptor"
    try:
        out_dir = _agent_out_dir(agent)
        os.makedirs(out_dir, exist_ok=True)
        name = (out_path or f"{kind}.glb").strip()
        if not name.lower().endswith(".glb"):
            name += ".glb"
        target = os.path.join(out_dir, name)
        # 80-bo'lim: AI3D_BACKEND berilgan bo'lsa avval lokal AI 3D provayderi sinaladi.
        backend = (os.environ.get("AI3D_BACKEND") or "").strip()
        if backend:
            wrapper = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ai3d", "generate.py")
            cmd = [sys.executable, wrapper, "--backend", backend, "--out", target, "--kind", kind]
            prompt = (os.environ.get("AI3D_PROMPT") or "").strip()
            image = (os.environ.get("AI3D_IMAGE") or "").strip()
            if prompt:
                cmd += ["--prompt", prompt]
            if image:
                cmd += ["--image", image]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=420)
                payload = json.loads((proc.stdout or "").strip().splitlines()[-1])
                if payload.get("success"):
                    # 89.3: AI chiqishi ishonchsiz — GLB sifat nazoratidan o'tadi.
                    try:
                        from ai3d import mesh_qc  # noqa: PLC0415 - ixtiyoriy

                        ok, reasons, metrics = mesh_qc.validate(target)
                    except Exception as exc:  # noqa: BLE001 - QC bo'lmasa ham model qaytadi
                        LOGGER.warning("mesh_qc ishlamadi (%s): natija tekshirilmasdan qaytadi", exc)
                        ok, reasons, metrics = True, [], {}
                    if ok:
                        payload.update(
                            {"tool": "model_create", "agent": agent, "provider": "ai3d", "metrics": metrics}
                        )
                        return payload
                    LOGGER.warning(
                        "ai3d chiqishi yaroqsiz (%s): parametrik modelga o'tildi", "; ".join(reasons)[:200]
                    )
                else:
                    LOGGER.warning("ai3d ishlamadi (%s): parametrik modelga o'tildi", payload.get("error"))
            except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError, IndexError) as exc:
                LOGGER.warning("ai3d chaqiruvi xato (%s): parametrik modelga o'tildi", exc)
        result = model_gen.build_model(kind, target)
        result["tool"] = "model_create"
        result["agent"] = agent
        return result
    except Exception as exc:  # noqa: BLE001 - foydalanuvchi kiritishi
        return {"success": False, "tool": "model_create", "error": str(exc)[:300]}

def tool_creative_base(tool: str, project: str, output: str = None,
                       app: str = None, command: str = None,
                       agent_id: str = None) -> dict:
    """Universal Creative Tool Interface (UCTI) — asosiy darvoza.

    Creative vositalarni (After Effects, DaVinci Resolve, Premiere Pro,
    Autodesk Maya, Photoshop) subagent-instrument sifatida chaqiradi.

    Jarayon:
      1. `tool` — creative tool nomi (ae_motion, resolve_timeline,
         premiere_cut, maya_rig, maya_anim, ps_image_edit).
      2. `app` — ilova nomi (ae, davinci, premiere, maya, ps). Berilmasa,
         `tool` dan avtomatik aniqlanadi.
      3. Agar real ilova o'rnatilgan bo'lsa — adapter orqali uni ishlatadi.
      4. Agar yo'q bo'lsa — ochiq fallback (Blender / FFmpeg / PIL) orqali
         xuddi shu interfeysda natija beradi.
      5. Har bir natija real fayl/URL/log sifatida qaytariladi (evidence).

    Qaytaradi: dict {success, tool, app_used, output_path, evidence, ...}
    """
    agent = (agent_id or os.environ.get("CONDUIT_AGENT") or "sculptor").strip().lower()
    tool = (tool or "").strip().lower()
    project = (project or "").strip()
    if not project:
        return {"success": False, "tool": "creative_tool", "error": "Project bo'sh"}

    # Tool -> app avtomatik mapping (apps.json id'lari bilan mos)
    TOOL_APP_MAP = {
        "ae_motion": "after_effects",
        "resolve_timeline": "davinci",
        "premiere_cut": "premiere",
        "maya_rig": "maya",
        "maya_anim": "maya",
        "ps_image_edit": "photoshop",
    }
    if not app and tool in TOOL_APP_MAP:
        app = TOOL_APP_MAP[tool]
    app = (app or "").strip().lower()
    # Qisqa nomlar (CLI --app ae|ps) -> apps.json id
    APP_ALIASES = {"ae": "after_effects", "ps": "photoshop"}
    app = APP_ALIASES.get(app, app)

    # Fallback mapping (ilsa real app yo'q bo'lsa)
    FALLBACK_MAP = {
        "after_effects": "anim_render",
        "ae": "anim_render",
        "davinci": "video_render",
        "premiere": "video_render",
        "maya": "blender_headless_exec",
        "photoshop": "gen_image",
        "ps": "gen_image",
    }

    # Bosqich 7: engine tokeni (config/api_token) creative tool uchun foydalanilmoqda.
    try:
        import app_adapter
        app_adapter.mark_creative_token_borrowed(agent, tool)
    except Exception as exc:
        LOGGER.warning("creative_token_borrowed belgisi yozilmadi: %s", exc)

    # Real ilova mavjudligini tekshirish (apps.json orqali)
    app_used = "fallback"
    try:
        import app_adapter
        app_status = app_adapter.check_app_status(app)
        if app_status.get("installed"):
            app_used = "real"
    except Exception as exc:
        LOGGER.warning("check_app_status ishlamadi (%s): %s", app, exc)

    if app_used == "real":
        try:
            import app_adapter
            return app_adapter.run_creative_tool(tool, project, output,
                                                 app=app, command=command,
                                                 agent_id=agent)
        except Exception as exc:
            LOGGER.warning("Real creative adapter ishlamadi (%s): fallbackga o'tildi", exc)

    # Fallback jarayon (real adapter artefakt bermasa yoki ilova yo'q bo'lsa)
    app_used = "fallback"
    fallback_tool = FALLBACK_MAP.get(app, "video_render")
    fallback_result = None
    try:
        if fallback_tool == "anim_render":
            # project JSON keyframes yoki .json fayli bo'lsa — o'shandan; aks holda
            # deterministik 3 keyframe (harakat + rang o'tishi) yasaladi.
            kf = project.strip()
            if not (kf.startswith("[") or kf.lower().endswith(".json")):
                kf = json.dumps([
                    {"t": 0.0, "x": 0.25, "y": 0.50, "color": "#38bdf8"},
                    {"t": 0.5, "x": 0.50, "y": 0.30, "color": "#818cf8"},
                    {"t": 1.0, "x": 0.75, "y": 0.50, "color": "#22d3ee"},
                ])
            fallback_result = tool_anim_render(
                keyframes_json=kf, duration=2.0,
                output_path=output or os.path.join(_agent_out_dir(agent), f"{tool}_fallback.gif"),
            )
        elif fallback_tool == "video_render":
            fallback_result = tool_video_render(
                spec=project, duration=3.0,
                output_path=output or os.path.join(_agent_out_dir(agent), f"{tool}_fallback.mp4"),
            )
        elif fallback_tool == "blender_headless_exec":
            # project "import bpy..." skript, "recipe:..." yoki matn (retsept qidiriladi).
            code = project
            if not (project.strip().startswith("recipe:") or "import bpy" in project):
                try:
                    import blender_recipes
                    key = blender_recipes.find_recipe(project)
                    if key:
                        code = f"recipe:{key}"
                except Exception as exc:
                    LOGGER.warning("blender_recipes qidirilmadi (%s): %s", tool, exc)
            fallback_result = tool_blender_headless(
                script_code=code, model_name=tool,
                agent_id=agent, quality="preview",
            )
        elif fallback_tool == "gen_image":
            fallback_result = tool_gen_image(
                prompt=project, width=1024, height=1024,
                output_path=output or os.path.join(_agent_out_dir(agent), f"{tool}_fallback.png"),
                agent_id=agent,
            )
    except Exception as exc:
        return {"success": False, "tool": "creative_tool",
                "error": f"Fallback ham ishlamadi: {exc}",
                "app_used": app_used}

    if fallback_result is not None and isinstance(fallback_result, dict):
        fallback_result["app_used"] = app_used
        return fallback_result

    return {"success": False, "tool": "creative_tool",
            "error": f"Noma'lum creative tool: '{tool}'",
            "app_used": app_used}


def tool_build_site(goal: str, out_dir: str = None, agent_id: str = None) -> dict:
    """Talab matnidan to'liq sayt yaratadi: HTML + CSS + JS + dizayn spec.

    Avval "sayt yarat" vazifasi uchun generator yo'q edi — agent Google'ni
    ochib skrinshot olardi, natijada foydalanuvchi dabdala ish olardi. Endi
    sayt haqiqiy fayl sifatida yoziladi, ilova ichida ko'rish uchun nusxasi
    `static/sites/<slug>/` ga qo'yiladi va birinchi ekrani skrinshot qilinadi.
    """
    goal = (goal or "").strip()
    if not goal:
        return {"success": False, "tool": "site_build", "error": "Sayt talabi bo'sh"}

    try:
        import site_builder
    except ImportError as exc:
        return {"success": False, "tool": "site_build", "error": f"site_builder yuklanmadi: {exc}"}

    agent = (agent_id or os.environ.get("CONDUIT_AGENT") or "designer").strip().lower()
    slug = site_builder.slug_for(goal)
    site_dir = os.path.abspath(out_dir) if out_dir else os.path.join(_agent_out_dir(agent), "sites", slug)

    try:
        # 62-bo'lim 2-bosqich: matn faol CLI engine orqali yoziladi;
        # engine ishlamasa generator shablon matniga xatosiz qaytadi.
        llm_copy = os.environ.get("CONDUIT_SITE_COPY", "1") != "0"
        # 64-bo'lim: internetdan haqiqiy foto (topilmasa SVG qoladi).
        fetch_images = os.environ.get("CONDUIT_SITE_IMAGES", "web").lower() != "code"
        result = site_builder.write_site(
            goal, site_dir, agent, llm_copy=llm_copy, fetch_images=fetch_images, llm_spec=llm_copy
        )
    except Exception as exc:  # noqa: BLE001 - xato agentga aniq qaytariladi
        LOGGER.error("Sayt generatsiyasi muvaffaqiyatsiz: %s: %s", type(exc).__name__, exc)
        return {"success": False, "tool": "site_build", "error": str(exc)[:300]}

    # Ilova ichida ochish uchun nusxa (file:// o'rniga http orqali ko'riladi).
    # Nusxa ildizi ham `CONDUIT_SITES_ROOT`ga bo'ysunadi — testlarda repo `static/sites`
    # ga yozilmaydi (repo-guard A1 shartnomasi).
    published_root = os.environ.get("CONDUIT_SITES_ROOT") or os.path.join(
        os.path.dirname(get_static_screenshots_dir()), "sites"
    )
    published_dir = os.path.join(published_root, slug)
    try:
        shutil.copytree(site_dir, published_dir, dirs_exist_ok=True)
        result["published_url"] = f"/static/sites/{slug}/index.html"
        result["published_dir"] = published_dir
    except Exception as exc:  # noqa: BLE001 - nusxa muvaffaqiyatsizligi saytni bekor qilmaydi
        LOGGER.warning("Sayt nusxasi static/sites ga yozilmadi: %s: %s", type(exc).__name__, exc)
        result["publish_warning"] = str(exc)[:200]

    preview_png = os.path.join(get_static_screenshots_dir(), "site_preview.png")
    # 64-bo'lim: `?static=1` scroll-reveal'ni o'chiradi — aks holda to'liq
    # sahifa skrinshotida (fullPage) ekrandan pastdagi bo'limlar ko'rinmaydi.
    file_url = (
        "file:///" + os.path.abspath(result["index_path"]).replace("\\", "/") + "?static=1"
    )
    shot = run_node_script(
        SITE_PREVIEW_JS, [file_url, preview_png], timeout=120, base_dir=os.path.dirname(os.path.abspath(__file__))
    )
    if not shot.get("success"):
        # Zaxira: eski skrinshot yo'li (agar maxsus preview skripti ishlamasa).
        fallback = tool_screenshot(file_url, preview_png)
        if fallback.get("success"):
            shot = fallback

    # Sifat: gorizontal toshib ketish va JS xatolari (brauzer mavjud bo'lsa).
    layout = measure_site_layout(result["index_path"])
    quality = result.setdefault("quality", {})
    if layout.get("success"):
        quality["overflow"] = layout.get("overflow", 0)
        quality["viewport"] = {"width": layout.get("clientWidth"), "height": None}
        quality["console_errors"] = layout.get("errors", [])
        if layout.get("overflow"):
            quality.setdefault("warnings", []).append(
                f"Gorizontal toshib ketish: {layout['overflow']}px (1440px oynada)"
            )
        # 92.7: yarim bo'sh, chapga tiqilgan bo'limlar.
        quality["halfEmpty"] = layout.get("halfEmpty", 0)
        if layout.get("halfEmpty"):
            quality.setdefault("warnings", []).append(
                f"Yarim bo'sh bo'limlar: {layout['halfEmpty']} ta (kontent < 50% va markazda emas)"
            )
        if not layout.get("h1"):
            quality.setdefault("warnings", []).append("Hero sarlavhasi bo'sh")
        # 3D: canvas bor-u WebGL ishlamasa yoki kadrlar to'xtab qolsa — soxta 3D.
        three = quality.get("three_d") or {}
        three["runtime"] = {
            "canvas": layout.get("canvas3d", 0),
            "webgl": layout.get("webgl"),
            "fps": layout.get("fps"),
            "frames": layout.get("scene_frames"),
        }
        quality["three_d"] = three
        if three.get("requested"):
            if not layout.get("canvas3d"):
                quality.setdefault("warnings", []).append("3D so'ralgan, canvas topilmadi")
            elif not layout.get("webgl"):
                quality.setdefault("warnings", []).append("WebGL konteksti olinmadi (fallback ishladi)")
            elif layout.get("fps") is not None and layout.get("fps") < 10:
                quality.setdefault("warnings", []).append(
                    f"3D sahna kadrlari juda kam: {layout.get('fps')} fps"
                )
    else:
        quality["overflow"] = None
        quality["layout_error"] = (layout.get("error") or "brauzer o'lchovi olinmadi")[:200]

    if shot.get("success") and os.path.isfile(preview_png):
        result["screenshot_path"] = preview_png
        result["web_preview_url"] = "/static/screenshots/site_preview.png"
        result["preview_url"] = file_url
    else:
        result["screenshot_path"] = ""
        result["preview_warning"] = (shot.get("error") or "skrinshot olinmadi")[:200]
    return result


def main():
    if len(sys.argv) < 2 or sys.argv[1].lower() in ("--help", "-h", "help", "list_tools", "list"):
        print(json.dumps({
            "success": True,
            "tool": "list_tools",
            "usage": "python tools.py <tool> [args...]  |  python tools.py list_tools",
            "tools": list_tools(),
        }, indent=2, ensure_ascii=False))
        return

    raw_cmd = sys.argv[1]
    cmd = canonical_tool_name(raw_cmd)
    args = sys.argv[2:]
    if not cmd:
        print(json.dumps({
            "success": False,
            "tool": "unknown",
            "error": f"Noma'lum tool: '{raw_cmd}'. Ruxsat etilgan toollar: {', '.join(t[0] for t in TOOL_SPECS)}",
            "tools": [t[0] for t in TOOL_SPECS],
        }, ensure_ascii=False))
        sys.exit(1)

    # Real darvoza: agent tomonidan chaqirilganda role.md allowlist shu yerda
    # tekshiriladi. cli_runner'dagi matn skaneri faqat qo'shimcha himoya.
    agent_id = os.environ.get("CONDUIT_AGENT", "").strip()
    if agent_id:
        try:
            import security_guard
            access_name = cmd
            creative_names = {"ae_motion", "resolve_timeline", "premiere_cut",
                              "maya_rig", "maya_anim", "ps_image_edit"}
            if cmd == "creative_tool":
                raw_low = raw_cmd.strip().lower()
                if raw_low in creative_names:
                    access_name = raw_low
                elif args and args[0].strip().lower() in creative_names:
                    access_name = args[0].strip().lower()
            security_guard.verify_tool_access(agent_id, access_name)
        except Exception as exc:
            print(json.dumps({
                "success": False,
                "tool": cmd,
                "error": str(exc),
            }, ensure_ascii=False))
            sys.exit(2)

    result = {}
    if cmd == "screenshot":
        url = args[0] if args else "http://localhost:3000"
        out_path = args[1] if len(args) > 1 else None
        result = tool_screenshot(url, out_path)
    elif cmd == "interact_web":
        url = args[0] if args else "http://localhost:3000"
        result = tool_interact_web(url)
    elif cmd in ["web_search", "search"]:
        query = " ".join(args) if args else "conduit ai studio"
        limit = 5
        result = tool_web_search(query, limit)
    elif cmd in ["site_build", "build_site", "website"]:
        # Sayt talabi bir necha so'zdan iborat bo'ladi, shuning uchun qolgan
        # argumentlar birlashtiriladi. Ixtiyoriy ikkinchi argument — papka.
        goal = " ".join(args) if args else ""
        result = tool_build_site(goal)
    elif cmd in ["model_create", "create_model", "model"]:
        kind = args[0] if args else "cube"
        out_path = args[1] if len(args) > 1 else None
        result = tool_create_model(kind, out_path)
    elif cmd == "run_process":
        command = " ".join(args) if args else "echo ok"
        result = tool_run_process(command)
    elif cmd == "get_logs":
        target = args[0] if args else None
        result = tool_get_logs(target)
    elif cmd == "check_goal":
        goal = args[0] if args else "Verify UI execution"
        evidence_str = args[1] if len(args) > 1 else "{}"
        result = tool_check_goal(goal, evidence_str)
    elif cmd in ["blender_headless_exec", "blender", "sculpt"]:
        code = args[0] if args else "import bpy\nbpy.ops.mesh.primitive_cube_add()"
        model = args[1] if len(args) > 1 else "cube_model"
        quality = args[2] if len(args) > 2 else os.environ.get("NEXUS_BLENDER_QUALITY")
        result = tool_blender_headless(code, model, quality=quality)
    elif cmd in ["blender_video", "blender_anim"]:
        # Haqiqiy Blender video render: skript fayli workspace'da bo'lishi kerak.
        # Masalan: python tools.py blender_video spin_scene.py my_video.mp4 24
        script_file = args[0] if args else ""
        out_name = args[1] if len(args) > 1 else "blender_video.mp4"
        fps = int(args[2]) if len(args) > 2 else 24
        if not script_file or not os.path.isfile(script_file):
            result = {"success": False, "tool": "blender_video",
                      "error": f"Skript fayl topilmadi: '{script_file}'. Avval bpy skriptni workspace'ga yozing (frame_start/frame_end o'rnatilgan bo'lishi shart)."}
        else:
            from app_adapter import execute_blender_video
            out_path = os.path.join(os.path.dirname(os.path.abspath(script_file)), out_name)
            with open(script_file, encoding="utf-8") as _sf:
                _code = _sf.read()
            result = tool_blender_video(
                _code, out_path, fps=fps,
                agent_id=os.environ.get("CONDUIT_AGENT", "sculptor"),
            )
    elif cmd in ["blender_anim_scene", "anim_scene"]:
        # Matndan video: `python tools.py blender_anim_scene "qizil shar 3d video" 3 out.mp4 24`
        goal_text = args[0] if args else ""
        seconds_arg = 0.0
        out_arg = None
        fps_arg = 24
        for extra in args[1:]:
            if re.fullmatch(r"\d+(?:[.,]\d+)?", str(extra)) and not seconds_arg:
                seconds_arg = float(str(extra).replace(",", "."))
            elif re.fullmatch(r"\d+", str(extra)) and seconds_arg and not out_arg:
                fps_arg = int(extra)
            elif str(extra).lower().endswith(".mp4"):
                out_arg = extra
        result = tool_blender_anim_scene(
            goal_text, seconds_arg, output_path=out_arg, fps=fps_arg,
            agent_id=os.environ.get("CONDUIT_AGENT", "sculptor"),
        )
    elif cmd in ["blender_turntable", "turntable"]:
        model_arg = args[0] if args else ""
        out_dir_arg = args[1] if len(args) > 1 else None
        try:
            frames_arg = int(args[2]) if len(args) > 2 else 60
        except (TypeError, ValueError):
            frames_arg = 60
        result = tool_blender_turntable(model_arg, out_dir_arg,
                                        agent_id=os.environ.get("CONDUIT_AGENT", "sculptor"),
                                        frames=frames_arg)
    elif cmd in ["runscript", "run_script"]:
        subagent = args[0] if args else "sculptor"
        s_name = args[1] if len(args) > 1 else "script.py"
        code = args[2] if len(args) > 2 else "print('Script executed')"
        result = tool_run_script(subagent, s_name, code)
    elif cmd in ["figma_sync", "figma"]:
        f_key = args[0] if args else ""
        # `spec` main() ning lokal o'zgaruvchisi emas — avval `spec = args[0]`
        # faqat video_render shoxobchasida bog'lanardi va bu yerda
        # UnboundLocalError berardi (designer agenti umuman ishlamasdi).
        requirement = args[1] if len(args) > 1 else (args[0] if args else "")
        figma_mode = args[2] if len(args) > 2 else "api"
        result = tool_figma_sync(f_key, requirement, mode=figma_mode)
    elif cmd in ["gen_image", "genimage", "paint"]:
        prompt = args[0] if args else "abstract art"
        width = int(args[1]) if len(args) > 1 else 512
        height = int(args[2]) if len(args) > 2 else 512
        out_path = args[3] if len(args) > 3 else None
        result = tool_gen_image(prompt, width, height, output_path=out_path)
    elif cmd in ["video_render", "video"]:
        # Ko'p klip: `python tools.py video_render a.mp4 b.mp4 --out result.mp4 3.5 audio.wav`
        # Yoki flag'siz: `... a.mp4 b.mp4 3.5 audio.wav` — chiqish fayli
        # `--out` bilan yoki mavjud bo'lmagan media yo'li sifatida aniqlanadi.
        # Avvalgi kod faqat args[0] ni olardi — ikkinchi klip butunlay
        # yo'qolardi va natija `workspaces/editor/montage.mp4` ga yozilib,
        # `output_path` umuman ishlatilmasdi.
        positional = list(args)
        duration = 0.0
        audio = None
        explicit_out = None

        # --out / -o flag (eng aniq usul).
        for flag in ("--out", "-o", "--output"):
            if flag in positional:
                idx = positional.index(flag)
                if idx + 1 < len(positional):
                    explicit_out = positional[idx + 1]
                    del positional[idx:idx + 2]
                else:
                    del positional[idx]
                break

        # Ixtiyoriy flag'lar: o'tish (xfade) va musiqa.
        def _take_flag(name: str, default=None):
            if name in positional:
                flag_idx = positional.index(name)
                value = positional[flag_idx + 1] if flag_idx + 1 < len(positional) else None
                del positional[flag_idx:flag_idx + (2 if value is not None else 1)]
                return value if value is not None else default
            return default

        transition_name = _take_flag("--transition", "") or ""
        transition_seconds = _take_flag("--transition-seconds", 0.5)
        music = _take_flag("--music")
        music_volume = _take_flag("--music-volume", 0.25)
        try:
            transition_seconds = float(transition_seconds)
        except (TypeError, ValueError):
            transition_seconds = 0.5
        try:
            music_volume = float(music_volume)
        except (TypeError, ValueError):
            music_volume = 0.25

        if len(positional) >= 2 and re.fullmatch(r"\d+(?:[.,]\d+)?", positional[-1]):
            duration = float(positional[-1].replace(",", "."))
            positional.pop()
        if len(positional) >= 2 and positional[-1].lower().endswith(
            tuple("." + ext for ext in _AUDIO_EXTENSIONS)
        ):
            audio = positional[-1]
            positional.pop()

        # Bitta argument ichida bir nechta yo'l bo'lsa (probel bilan) ham ajratamiz.
        clips: list = []
        for item in positional:
            item = (item or "").strip()
            if not item:
                continue
            parsed = extract_media_paths(item)
            if len(parsed) > 1:
                clips.extend(parsed)
            elif parsed:
                clips.append(parsed[0])
            else:
                clips.append(item)

        output_path = explicit_out
        if output_path is None and len(clips) >= 2:
            # Oxirgi "klip" mavjud bo'lmasa, u chiqish fayli sifatida berilgan.
            last = clips[-1]
            looks_media = bool(re.search(r"\.(?:mp4|mov|mkv|webm|avi|m4v|gif)$", last, re.I))
            if looks_media and not os.path.isfile(last):
                output_path = clips.pop()

        spec = " ".join(clips) if clips else "clip1.mp4 clip2.mp4"
        result = tool_video_render(
            spec, duration, output_path=output_path, audio_path=audio,
            inputs=clips or None, transition=transition_name,
            transition_seconds=transition_seconds, music_path=music,
            music_volume=music_volume,
        )
    elif cmd in ["anim_render", "animate"]:
        # Sintaksis: anim_render "<keyframes>" [soniya] [WxH] [fps]
        kfs = args[0] if args else ''
        duration = 2.0
        width = height = 0
        fps = 0
        for extra in args[1:]:
            raw = str(extra).strip().lower()
            if re.fullmatch(r"\d{2,4}x\d{2,4}", raw):
                width, height = (int(v) for v in raw.split("x"))
            elif re.fullmatch(r"\d{1,2}", raw) and width:
                fps = int(raw)
            else:
                try:
                    duration = float(raw.replace(",", "."))
                except ValueError:
                    continue
        result = tool_anim_render(kfs, duration, width=width, height=height, fps=fps)
    elif cmd in ["security_scan", "secscan"]:
        scan_target = args[0] if args else os.getcwd()
        scan_max = 2000
        if len(args) > 1 and str(args[1]).isdigit():
            scan_max = int(args[1])
        result = tool_security_scan(scan_target, scan_max)
    elif cmd in ["notion_api", "notion"]:
        notion_action = args[0] if args else "search"
        if notion_action.strip().lower() in {"draft", "local", "local_draft"}:
            # notion_api draft "<sarlavha>" "<matn>"
            result = tool_notion_api(
                notion_action,
                args[2] if len(args) > 2 else (args[1] if len(args) > 1 else ""),
                title=args[1] if len(args) > 1 else "",
            )
        else:
            result = tool_notion_api(notion_action, args[1] if len(args) > 1 else "")
    elif cmd in ["slack_api", "slack"]:
        result = tool_slack_api(args[0] if args else "post", args[1] if len(args) > 1 else "", args[2] if len(args) > 2 else "Conduit xabari")
    elif cmd in ("voice_speak", "voice_clone", "voice_convert", "voice_doctor", "voice_catalog", "voice_stream"):
        result = _voice_tool(cmd, args)
    elif cmd in ("creative_tool", "creative", "ucti"):
        creative_direct = {"ae_motion", "resolve_timeline", "premiere_cut",
                           "maya_rig", "maya_anim", "ps_image_edit"}
        if raw_cmd.strip().lower() in creative_direct:
            # `python tools.py ae_motion "<loyiha>" [chiqish]` — tool nomi bilan bevosita
            c_tool = raw_cmd.strip().lower()
            c_project = args[0] if args else ""
            c_output = args[1] if len(args) > 1 else None
            i = 2
        else:
            c_tool = args[0] if args else ""
            c_project = args[1] if len(args) > 1 else ""
            c_output = args[2] if len(args) > 2 else None
            i = 3
        c_app = None
        c_command = None
        while i < len(args):
            if args[i] == "--app" and i + 1 < len(args):
                c_app = args[i + 1]
                i += 2
            elif args[i] == "--cmd" and i + 1 < len(args):
                c_command = args[i + 1]
                i += 2
            else:
                i += 1
        result = tool_creative_base(tool=c_tool, project=c_project, output=c_output,
                                    app=c_app, command=c_command,
                                    agent_id=os.environ.get("CONDUIT_AGENT", ""))
    else:
        result = {
            "success": False,
            "error": f"Noma'lum tool: '{cmd}'. Ruxsat etilgan toollar: screenshot, interact_web, web_search, site_build, run_process, get_logs, check_goal, blender_headless_exec, runScript, figma_sync, gen_image, video_render, anim_render, notion_api, slack_api"
        }

    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
