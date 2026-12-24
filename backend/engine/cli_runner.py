import os
import re
import sys
import json
import logging
import time
import asyncio
import shlex
import shutil
import socket
import subprocess
import urllib.parse
import psutil
from typing import Dict, Any, Optional, Callable, Tuple

# Add parent path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import database
import workspace_manager
import user_memory
import security_guard
import agent_env
import evidence_gate
import agent_rubric
import verdict
import visual_review

try:  # Umumiy agent kontrakti (universallik + halollik) — bitta manbadan.
    from agent_contract import (
        VISUAL_GOAL_WORDS as _VISUAL_GOAL_WORDS,
        build_agent_contract,
        build_sculptor_quality_contract,
        goal_is_visual as _goal_is_visual,
    )
except ImportError:  # modul yo'q bo'lsa prompt kontraktsiz yig'iladi
    _VISUAL_GOAL_WORDS = (
        "skrinshot", "screenshot", "rasm", "surat", "png", "jpg", "render",
        "dizayn", "figma", "maket", "sayt", "veb", "brauzer", "browser",
        "sahifa", "diagram", "infografika",
    )

    def build_agent_contract() -> str:  # type: ignore[misc]
        return ""

    def build_sculptor_quality_contract(subagent: str) -> str:  # type: ignore[misc]
        return ""

    def _goal_is_visual(task_goal: str) -> bool:  # type: ignore[misc]
        text = (task_goal or "").lower()
        return any(word in text for word in _VISUAL_GOAL_WORDS)

LOGGER = logging.getLogger("nexus.cli_runner")

# Bitta boshlang'ich urinish + eng ko'pi 2 ta qayta urinish (cheksiz sikl yo'q).
MAX_ARTIFACT_ATTEMPTS = 3

# Vizual dalil talab qilmaydigan agentlar: ular hisobot (report) bilan ishlaydi,
# skrinshot ular uchun checker talabi emas (inspector/sentinel/notion/slack + 5 yangi rol-agent).
REPORT_EVIDENCE_AGENTS = frozenset({
    "inspector", "sentinel", "notion", "slack",
    "code_reviewer", "web_researcher", "data_analyst", "devops_engineer", "qa_engineer",
})
# Vizual dalil talab qiladigan agentlar (evidence_gate.need_visual bilan bir xil).
VISUAL_EVIDENCE_AGENTS = frozenset({"scout", "inst_figma", "designer", "inspector", "inst_web"})
# Vazifa vizual ekanini bildiruvchi so'zlar (bitta manba: agent_contract).
VISUAL_GOAL_WORDS = _VISUAL_GOAL_WORDS


def goal_is_visual(task_goal: str) -> bool:
    """Vazifa vizual artefakt (PNG/render/skrinshot) talab qiladimi.

    Swarm faqat shunday vazifalarda mantiqiy: vizual bo'lmagan API/audit
    vazifasini designer/inspector ga bo'lish dalilni hech qachon yopmaydi.
    """
    return _goal_is_visual(task_goal)


# Har bir agent qaysi faylni va qaysi kind'ni topshirishi (evidence_gate + rubric.json).
# 92.13: kind qiymatlari `agent_rubric.DEFAULT_KINDS` bilan bir xil bo'lishi shart —
# avval scout "screenshot", notion/slack "report" deb yozardi, rubric esa render /
# draft talab qilardi: agent promptga ergashib noto'g'ri kind yozardi (slack
# NEEDS_INSPECTION: "majburiy artefakt turi ko'rsatilmagan: draft").
DELIVERABLE_CONTRACT: Dict[str, Dict[str, str]] = {
    "sentinel": {"file": "security_scan.json", "kind": "report", "note": "JSON obyekt, kamida 50 bayt"},
    "designer": {"file": "<loyiha>.png", "kind": "render", "note": "PNG, kamida 640x360 va 8 KB"},
    "scout": {"file": "<nomi>.png", "kind": "render", "note": "PNG skrinshot, kamida 8 KB"},
    "inspector": {"file": "report.md", "kind": "report", "note": "Markdown, kamida 200 belgi"},
    "code_reviewer": {"file": "review.md", "kind": "report", "note": "Markdown, kamida 200 belgi; har topilma fayl:qator bilan"},
    "web_researcher": {"file": "research.md", "kind": "report", "note": "Markdown, kamida 200 belgi; kamida 3 ta manba URL"},
    "data_analyst": {"file": "analysis.md", "kind": "report", "note": "Markdown, kamida 200 belgi; raqamlar va manba fayl/ustun"},
    "devops_engineer": {"file": "devops_report.md", "kind": "report", "note": "Markdown, kamida 200 belgi; fayl:qator va tavsiya"},
    "qa_engineer": {"file": "qa_report.md", "kind": "report", "note": "Markdown, kamida 200 belgi; buyruq, chiqish kodi, passed/failed"},
    "painter": {"file": "<nomi>.png", "kind": "image", "note": "PNG, kamida 480x360 va 4 KB"},
    "animator": {"file": "<nomi>.gif", "kind": "animation", "note": "GIF/MP4, kamida 24 kadr"},
    "editor": {"file": "<nomi>.mp4", "kind": "video", "note": "MP4, kamida 1 soniya"},
    "voice": {"file": "<nomi>.wav", "kind": "audio", "note": "WAV, 16 kHz mono"},
    "superagent": {"file": "report.md", "kind": "report", "note": "Markdown, kamida 200 belgi"},
    "notion": {"file": "draft.md + blocks.json", "kind": "draft", "note": "ikkala fayl ham kerak"},
    "slack": {"file": "draft.md yoki draft.json", "kind": "draft", "note": "kamida 50 bayt"},
}


def _visual_evidence_mismatch(subagent: str, task_goal: str) -> bool:
    """Vizual agent + vizual bo'lmagan vazifa: dalil hech qachon topilmaydi.

    Bunday holatda qayta urinish foydasiz — darhol BLOCKED qaytariladi
    (600s gacha behuda kutish o'rniga).
    """
    if subagent not in VISUAL_EVIDENCE_AGENTS:
        return False
    goal_lower = (task_goal or "").lower()
    return not any(word in goal_lower for word in VISUAL_GOAL_WORDS)


def build_deliverable_contract(subagent: str) -> str:
    """Agent promptiga aniq fayl nomi va kind talabini qo'shadi."""
    spec = DELIVERABLE_CONTRACT.get(subagent)
    if not spec:
        return ""
    video = VIDEO_CONTRACT if subagent in ("editor", "animator", "inst_video") else ""
    return (
        "## Deliverable contract (qat'iy)\n"
        f"- Topshiriladigan fayl: {spec['file']} ({spec['note']}).\n"
        f"- VERDICT manifestda kind: \"{spec['kind']}\" bo'lishi shart.\n"
        "- Boshqa nom/tur bilan dalil darvozasi PASS bermaydi.\n"
        "- Javobning OXIRGI qatorida aynan shu shaklda yoz:\n"
        f"- PASS: VERDICT: {{\"status\": \"PASS\", \"deliverables\": "
        f"[{{\"path\": \"{spec['file']}\", \"kind\": \"{spec['kind']}\"}}]}}\n"
        "- FAIL: VERDICT: {\"status\": \"FAIL\", \"reason\": \"<sabab>\"}\n"
        "- PASS uchun deliverables bo'sh bo'lmasin; JSON qo'shtirnoqlari to'g'ri bo'lsin.\n\n"
        + video
    )


# 83-bo'lim: video agentlar uchun aniq texnik kontrakt (ffmpeg retsepti bilan).
VIDEO_CONTRACT = (
    "## Video kontrakt (qat'iy)\n"
    "- Kirish fayllari: vazifa papkasida yoki umumiy `workspaces/_inputs/` papkasida; faqat HAQIQIY fayl.\n"
    "- Montaj: `ffmpeg -i a.mp4 -i b.mp4 -filter_complex \"[0:v][1:v]xfade=transition=fade:duration=0.5:offset=<t>\" "
    "-c:v libx264 -pix_fmt yuv420p -r 24 out.mp4`.\n"
    "- Chiqish: `out.mp4`, kamida 2 sekund, 24 fps, H.264 + yuv420p (brauzerda o'ynaydi).\n"
    "- Video fayl bo'lmasa: soxta gradient yasash TAQIQLANADI — VERDICT FAIL va aniq sabab yozing.\n\n"
)

CONFIG_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "config", "engine.json"))
AGENTS_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "agents.json"))
# Workspace'ga faqat yupqa yo'naltiruvchi stub ko'chiriladi (kod duplikatsiyasi bo'lmasin).
TOOLS_PY_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "tools_stub.py"))
PYTHON_EXE = sys.executable

# MCP'siz rejim uchun bo'sh MCP konfiguratsiya fayli (claude --strict-mcp-config).
EMPTY_MCP_CONFIG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "config", "empty_mcp.json"))


# Real, runnable work per creative role. Each script writes a verifiable artefact
# and prints a JSON summary, so the checker can judge actual output instead of a
# decorative preview image.
_ROLE_SCRIPTS: Dict[str, str] = {
    "animator": '''"""Animator: builds a keyframe timeline and bakes sampled frames."""
import json, math, os

TASK = {task!r}
FRAMES = 24
FPS = 24

def ease_in_out(t):
    return t * t * (3.0 - 2.0 * t)

keys = [
    {{"frame": 0, "prop": "opacity", "value": 0.0}},
    {{"frame": FRAMES // 2, "prop": "opacity", "value": 1.0}},
    {{"frame": FRAMES, "prop": "opacity", "value": 0.0}},
    {{"frame": 0, "prop": "scale", "value": 0.8}},
    {{"frame": FRAMES, "prop": "scale", "value": 1.2}},
]

samples = []
for f in range(FRAMES + 1):
    t = f / FRAMES
    samples.append({{"frame": f, "opacity": round(ease_in_out(t), 4),
                    "scale": round(0.8 + 0.4 * ease_in_out(t), 4),
                    "rot": round(360.0 * t, 2)}})

out = {{"task": TASK, "fps": FPS, "duration": round(FRAMES / FPS, 3),
       "keyframes": keys, "samples": samples}}
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "timeline.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)
print(json.dumps({{"artefact": path, "keyframes": len(keys), "frames": len(samples),
                  "duration_s": out["duration"]}}))
''',
    "editor": '''"""Editor: builds an EDL (edit decision list) and validates the cut."""
import json, os

TASK = {task!r}
CLIPS = [
    {{"id": "clip_a", "start": 0.0, "end": 4.5, "track": "V1"}},
    {{"id": "clip_b", "start": 4.5, "end": 9.0, "track": "V1"}},
    {{"id": "clip_c", "start": 9.0, "end": 13.25, "track": "V1"}},
    {{"id": "music", "start": 0.0, "end": 13.25, "track": "A1"}},
]

# Validate: no overlap on the same track, no gaps, monotonic time
def validate(clips):
    errors = []
    by_track = {{}}
    for c in clips:
        if c["end"] <= c["start"]:
            errors.append(f"{{c['id']}}: end<=start")
        by_track.setdefault(c["track"], []).append(c)
    for track, items in by_track.items():
        items.sort(key=lambda x: x["start"])
        for prev, cur in zip(items, items[1:]):
            if cur["start"] < prev["end"] - 1e-6:
                errors.append(f"{{track}}: {{prev['id']}} overlaps {{cur['id']}}")
    return errors

errors = validate(CLIPS)
total = max(c["end"] for c in CLIPS)
out = {{"task": TASK, "clips": CLIPS, "total_duration": total,
       "cut_count": len([c for c in CLIPS if c["track"] == "V1"]) - 1,
       "valid": not errors, "errors": errors}}
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "timeline_edl.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)
print(json.dumps({{"artefact": path, "clips": len(CLIPS),
                  "total_duration": total, "valid": out["valid"]}}))
''',
    "painter": '''"""Painter: generates a real procedural texture map (PNG) with noise + gradient."""
import json, math, os, random, struct, zlib

TASK = {task!r}
SIZE = 128
random.seed(1337)

# Value noise blended with a vertical gradient -> usable base texture
noise = [[random.random() for _ in range(SIZE)] for _ in range(SIZE)]
for _ in range(3):  # smooth the noise
    for y in range(SIZE):
        for x in range(SIZE):
            s = 0.0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    s += noise[(y + dy) % SIZE][(x + dx) % SIZE]
            noise[y][x] = s / 9.0

rows = []
for y in range(SIZE):
    row = bytearray()
    row.append(0)  # filter type
    for x in range(SIZE):
        base = 40 + int(180 * noise[y][x])
        grad = int(255 * (y / (SIZE - 1)))
        r = min(255, int(base * 0.55 + grad * 0.45))
        g = min(255, int(base * 0.35 + 90))
        b = min(255, int(base * 0.75))
        row.extend((r, g, b))
    rows.append(bytes(row))

def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

png = (b"\\x89PNG\\r\\n\\x1a\\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
       + chunk(b"IEND", b""))

here = os.path.dirname(os.path.abspath(__file__))
path = os.path.join(here, "texture_map.png")
with open(path, "wb") as fh:
    fh.write(png)

stats = {{"min": min(min(r) for r in noise), "max": max(max(r) for r in noise)}}
print(json.dumps({{"artefact": path, "size": SIZE, "bytes": len(png),
                  "task": TASK, "contrast": round(stats["max"] - stats["min"], 3)}}))
''',
}


def build_role_script(subagent: str, task_goal: str) -> str:
    """Returns runnable Python source for a creative role."""
    template = _ROLE_SCRIPTS.get(subagent)
    if template is None:
        return f"# No script template for {subagent}\nprint('No-op')\n"
    return template.format(task=task_goal[:180])

# Active subprocess registry for tree killing
active_processes: Dict[str, asyncio.subprocess.Process] = {}

def load_agents_registry() -> dict:
    """agents.json — universal agent ro'yxati. Yangi agent = bitta yozuv, kod o'zgarmaydi."""
    if os.path.exists(AGENTS_FILE):
        try:
            with open(AGENTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            agents = data.get("agents")
            if isinstance(agents, dict) and agents:
                return agents
        except (json.JSONDecodeError, OSError) as exc:
            print(f"[cli_runner] agents.json o'qilmadi ({exc}) — config/engine.json ishlatiladi.", file=sys.stderr)
    return {}


def load_engine_config() -> dict:
    cfg: Dict[str, Any] = {}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception as exc:
            # engine.json bukilgan bo'lsa agents.json ustuvor qoladi, lekin ogohlantiramiz
            print(f"[cli_runner] engine.json o'qilmadi ({type(exc).__name__}: {exc}) — agents.json ishlatiladi", flush=True)
    # Universal ro'yxat: agents.json ustun, engine.json dagi engines esa
    # agents.json da yo'q agentlar uchun zaxira sifatida qoladi.
    registry = load_agents_registry()
    if registry:
        legacy = cfg.get("engines", {})
        merged = {key: dict(value) if isinstance(value, dict) else value for key, value in legacy.items()}
        for key, value in registry.items():
            base = merged.get(key)
            if isinstance(base, dict) and isinstance(value, dict):
                # Per-enginel birlashtirish: agents.json'dagi qisqa yozuv
                # engine.json'dagi `fallback_models`, `timeout_seconds` kabi
                # maydonlarni o'chirib yubormasin (DEBUG.md 49-bo'lim).
                merged[key] = {**base, **value}
            else:
                merged[key] = value
        cfg["engines"] = merged
        return cfg
    return cfg or {
        "active_engine": "claude_code",
        "engines": {
            "claude_code": {
                "name": "Claude Code CLI",
                "binary": "claude",
                "command_template": "claude -p \"{prompt}\" --output-format text --allowedTools \"Bash(python tools.py *),FileRead,FileEdit,Write\"",
                "timeout_seconds": 120,
                "available": bool(shutil.which("claude"))
            },
            "agy": {
                "name": "Antigravity CLI (agy)",
                "binary": "agy",
                "command_template": "agy -p \"{prompt}\" --output-format text",
                "timeout_seconds": 120,
                "available": bool(shutil.which("agy"))
            }
        }
    }

# 93.2: dvigatel holati (ok/auth/quota) — oxirgi natijadan xotirada va faylda.
# `config/engine_state.json` restartdan keyin ham saqlanib qoladi; UI nuqtalari
# `/api/engine/status` dagi `state` maydonini shu yerdan oladi.
ENGINE_STATE_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "config", "engine_state.json")
)
ENGINE_STATES: Dict[str, Dict[str, Any]] = {}
_ENGINE_STATES_LOADED = False


def load_engine_states() -> Dict[str, Dict[str, Any]]:
    """`config/engine_state.json` dan eslab qolingan holatlarni o'qiydi (kesh bilan)."""
    global _ENGINE_STATES_LOADED
    if _ENGINE_STATES_LOADED:
        return ENGINE_STATES
    _ENGINE_STATES_LOADED = True
    try:
        with open(ENGINE_STATE_FILE, encoding="utf-8") as fh:
            raw = json.load(fh)
    except FileNotFoundError:
        return ENGINE_STATES
    except (OSError, ValueError) as exc:
        LOGGER.warning("engine_state.json o'qilmadi: %s: %s", type(exc).__name__, exc)
        return ENGINE_STATES
    if isinstance(raw, dict):
        for key, value in raw.items():
            if isinstance(value, dict) and value.get("state") in ("ok", "auth", "quota", "missing"):
                ENGINE_STATES[str(key)] = {
                    "state": str(value.get("state")),
                    "message": str(value.get("message") or ""),
                    "updated_at": str(value.get("updated_at") or ""),
                }
    return ENGINE_STATES


def reload_engine_states() -> Dict[str, Dict[str, Any]]:
    """Keshni tashlab fayldan qayta o'qish (testlar / tashqi o'zgarish uchun)."""
    global _ENGINE_STATES_LOADED
    ENGINE_STATES.clear()
    _ENGINE_STATES_LOADED = False
    return load_engine_states()


def engine_state_from_error(error_text: str) -> str:
    """Xato matnidan holat ajratadi: 'quota' | 'auth' | '' (noma'lum)."""
    text = (error_text or "").lower()
    if any(m in text for m in ("usage limit", "quota", "free usage", "out of credits",
                               "insufficient credits", "kvota")):
        return "quota"
    if any(m in text for m in ("auth", "login", "401", "not authenticated", "credential",
                               "unauthorized", "api key", "api_key")):
        return "auth"
    return ""


def record_engine_state(engine_key: str, state: str, message: str = "") -> None:
    """Engine holatini xotirada va `config/engine_state.json` da saqlaydi."""
    key = (engine_key or "").strip().lower()
    if not key or state not in ("ok", "auth", "quota", "missing"):
        return
    states = load_engine_states()
    states[key] = {
        "state": state,
        "message": (message or "")[:300],
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    try:
        folder = os.path.dirname(ENGINE_STATE_FILE)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(ENGINE_STATE_FILE, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(states, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    except OSError as exc:
        LOGGER.warning("engine_state.json yozilmadi: %s: %s", type(exc).__name__, exc)


def get_engine_status() -> dict:
    cfg = load_engine_config()
    engines = cfg.get("engines", {})
    remembered = load_engine_states()
    for k, v in engines.items():
        v["available"] = bool(shutil.which(v.get("binary", "")))
        if not v["available"]:
            v["state"] = "missing"
            v["state_message"] = "CLI topilmadi (PATH da yo'q)"
            continue
        # 93.2: oxirgi muvaffaqiyatli/urilgan xatodan eslab qolingan holat.
        row = remembered.get(str(k).strip().lower()) or {}
        state = row.get("state") if row.get("state") in ("ok", "auth", "quota") else "ok"
        v["state"] = state
        v["state_message"] = "" if state == "ok" else str(row.get("message") or "")
    return {
        "is_connected": bool(engines.get(cfg.get("active_engine", "claude_code"), {}).get("available", False)),
        "active_engine": cfg.get("active_engine", "claude_code"),
        "engines": engines
    }

def resolve_native_executable(resolved: str) -> Optional[str]:
    """claude.CMD kabi Windows wrapper skriptlaridan haqiqiy .exe ni chiqaradi.

    nvm/npm global o'rnatmalar .CMD wrapper qoldiradi; create_subprocess_exec
    ularni to'g'ridan-to'g'ri ocholmaydi (WinError 2), cmd /c esa yo'ldagi
    bo'shliqlarda yiqiladi. Shuning uchun wrapper ichidan haqiqiy .exe yo'lini
    o'qib olamiz (%~dp0 / %dp0% wrapper papkasiga almashtiriladi).
    """
    lower = resolved.lower()
    if lower.endswith(".exe"):
        return resolved
    if not lower.endswith((".cmd", ".bat")):
        return resolved
    try:
        with open(resolved, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"[cli_runner] wrapper o'qilmadi ({resolved}): {exc}", file=sys.stderr)
        return None
    base = os.path.dirname(resolved)
    for match in re.finditer(r'"?([^"\r\n]*?\.exe)"?', text, re.IGNORECASE):
        cand = match.group(1)
        cand = cand.replace("%~dp0", base + os.sep).replace("%dp0%", base + os.sep)
        cand = os.path.normpath(cand.strip('"'))
        if os.path.isfile(cand):
            return cand
    return None


def kill_process_tree(pid: int):
    """Jarayonni barcha bola jarayonlari bilan birga majburiy o'ldiradi."""
    try:
        parent = psutil.Process(pid)
        for child in parent.children(recursive=True):
            try:
                child.kill()
            except Exception as exc:
                LOGGER.warning("Bola jarayon o'ldirilmadi (pid %s): %s: %s", getattr(child, 'pid', '?'), type(exc).__name__, exc)
        parent.kill()
    except Exception as exc:
        LOGGER.warning("Jarayon daraxti tozalanmadi (pid %s): %s: %s", pid, type(exc).__name__, exc)

def kill_all_cli_processes():
    for task_id, proc in list(active_processes.items()):
        if proc.returncode is None:
            kill_process_tree(proc.pid)
    active_processes.clear()

class FatalModelError(RuntimeError):
    """Model yoki gateway xatosi: qayta urinishdan foyda yo'q, fallback kerak."""


def _is_step_finish_event(event: Dict[str, Any]) -> bool:
    """opencode `step_finish` hodisasimi (part.tokens + part.cost)."""
    if not isinstance(event, dict):
        return False
    if str(event.get("type") or "") == "step_finish":
        return True
    part = event.get("part")
    return isinstance(part, dict) and str(part.get("type") or "") in ("step-finish", "step_finish")


def _extract_step_finish_usage(event: Dict[str, Any]) -> Dict[str, Any]:
    """opencode: `step_finish.part.tokens` -> prompt/completion/cost.

    opencode har QADAM uchun alohida `step_finish` yuboradi (jami emas):
      tokens = {input, output, reasoning, cache: {read, write}}, cost = USD.
    Prompt tomoni = input + cache.read + cache.write; javob tomoni = output + reasoning.
    """
    part = event.get("part") if isinstance(event.get("part"), dict) else {}
    tokens = part.get("tokens") if isinstance(part.get("tokens"), dict) else {}
    if not tokens:
        return {}

    def num(value: Any) -> int:
        try:
            return int(value) if value else 0
        except (TypeError, ValueError):
            return 0

    cache = tokens.get("cache") if isinstance(tokens.get("cache"), dict) else {}
    prompt_tokens = num(tokens.get("input")) + num(cache.get("read")) + num(cache.get("write"))
    completion_tokens = num(tokens.get("output")) + num(tokens.get("reasoning"))
    if not (prompt_tokens or completion_tokens):
        return {}
    usage: Dict[str, Any] = {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens}
    cost = part.get("cost")
    if isinstance(cost, (int, float)) and cost >= 0:
        usage["cost_usd"] = round(float(cost), 6)
    return usage


def extract_token_usage(event: Dict[str, Any]) -> Dict[str, Any]:
    """Turli CLI'larning NDJSON hodisalaridan haqiqiy token sarfini ajratadi.

    Qo'llab-quvvatlanadi:
    - opencode `step_finish` (part.tokens, part.cost) — QADAM sarfi (qo'shiladi);
    - agy / claude / codex `usage` bloklari (cumulative — oxirgisi olinadi).
    """
    if _is_step_finish_event(event):
        return _extract_step_finish_usage(event)
    candidate: Any = event.get("usage") or {}
    if not isinstance(candidate, dict) or not candidate:
        message = event.get("message")
        if isinstance(message, dict):
            candidate = message.get("usage") or {}
    if not isinstance(candidate, dict) or not candidate:
        result = event.get("result")
        if isinstance(result, dict):
            candidate = result.get("usage") or {}
    if not isinstance(candidate, dict):
        return {}

    def pick(*keys: str) -> int:
        for key in keys:
            value = candidate.get(key)
            if isinstance(value, (int, float)) and value >= 0:
                return int(value)
        return 0

    prompt_tokens = pick("input_tokens", "prompt_tokens", "prompt_token_count", "inputTokens")
    completion_tokens = pick(
        "output_tokens", "completion_tokens", "generated_token_count",
        "outputTokens", "candidates_token_count",
    )
    if not (prompt_tokens or completion_tokens):
        return {}
    return {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens}


def merge_usage_snapshot(snapshot: Dict[str, Any], event: Dict[str, Any]) -> Dict[str, Any]:
    """Hodisa sarfini snapshot'ga qo'shadi.

    - opencode `step_finish` — har qadam alohida: QO'SHAMIZ (token/cost);
    - agy/claude/codex — jami (cumulative) e'lon qiladi: oxirgisi bilan ALMASHTIRAMIZ.
    """
    usage = extract_token_usage(event)
    if not usage:
        return snapshot
    if _is_step_finish_event(event):
        for key, value in usage.items():
            previous = snapshot.get(key, 0) or 0
            if isinstance(value, float) or isinstance(previous, float):
                snapshot[key] = round(float(previous) + float(value), 6)
            else:
                snapshot[key] = int(previous) + int(value)
    else:
        snapshot.update(usage)
    return snapshot


def check_model_error(output_text: str) -> Optional[str]:
    """CLI chiqishida 429, kvota, auth, cooling down yoki tanilmagan model xatosini aniqlaydi."""
    out_lower = output_text.lower()
    # Free-tier kvota tugashi 429 bilan bir xil oqibatga olib keladi: CLI hech
    # narsa bajarmaydi, lekin xato matni boshqacha bo'ladi. Buni aniqlmasak,
    # zaxira model zanjiri ishga tushmay, vazifa sababsiz BLOCKED bo'lardi
    # (2026-12-08 benchmark: editor/notion/slack/sentinel shu sababdan yiqilgan).
    _QUOTA_MARKERS = (
        "free usage limit",
        "usage limit reached",
        "quota exceeded",
        "quota exhausted",
        "out of credits",
        "insufficient credits",
        "subscribe to opencode go",
        "connect a provider",
    )
    if any(marker in out_lower for marker in _QUOTA_MARKERS):
        return "Kvota xatosi: modelning bepul limiti tugagan — zaxira modelga o'tish kerak"
    # 92.11: opencode JSON `error` hodisasi: provayder javobni blokladi (E2E-2 da
    # ish tugagach yakuniy xabar shu bilan qaytdi — CLI exit 1). Buni model
    # xatosi deb bilmasak, zaxira modelga o'tilmay, vazifa artefaktlari bilan
    # birga BLOCKED bo'lib qolardi.
    if "provider blocked the response" in out_lower:
        return "Provayder javobni blokladi (provider blocked) — zaxira modelga o'tish kerak"
    if "429" in output_text or "rate limit" in out_lower or "cooling down" in out_lower or "request rejected" in out_lower:
        return "API Error 429: Model rate limit / credentials cooling down"
    if (
        "no active credentials" in out_lower
        or "failed to authenticate" in out_lower
        or "invalid_api_key" in out_lower
        or "authentication_error" in out_lower
        or "api error: 401" in out_lower
    ):
        return "Auth xatosi: API kalit/credential yaroqsiz yoki yo'q (401) — zaxira modelga o'tish kerak"
    if any(marker in out_lower for marker in _UNKNOWN_MODEL_MARKERS):
        return "Model xatosi: Tanilmagan model (Unrecognized model / invalid model selection)"
    if "econnrefused" in out_lower or "connection refused" in out_lower:
        return "Ulanish xatosi: CLI gateway javob bermayapti (ECONNREFUSED)"
    return None


# Har xil CLI'lar "model yo'q" xatosini turlicha yozadi. Ro'yxatga yangi
# dvigatel qo'shilganda uning matni ham shu yerga qo'shiladi — aks holda
# zaxira modelga o'tish ishga tushmaydi va vazifa sababsiz BLOCKED bo'ladi.
_UNKNOWN_MODEL_MARKERS = (
    "unrecognized_model",
    "unrecognized model",
    "model tanilmadi",
    "invalid model selection",
    "not recognized as a known model",
    "unknown model",
    "model not found",
)


def is_unknown_model_error(error_text: Optional[str]) -> bool:
    """Xato aynan "model tanilmadi" haqidami (429/auth emas)."""
    low = (error_text or "").lower()
    return any(marker in low for marker in _UNKNOWN_MODEL_MARKERS)


def parse_models_output(text: str) -> list[tuple[str, str]]:
    """`<id>\\t<nom>` qatorlarini (id, nom) juftliklariga aylantiradi."""
    models: list[tuple[str, str]] = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or "\t" not in line:
            continue
        model_id, display = line.split("\t", 1)
        model_id, display = model_id.strip(), display.strip()
        if model_id and display:
            models.append((model_id, display))
    return models


def probe_engine_models(
    engine_meta: Dict[str, Any], cwd: Optional[str] = None
) -> list[tuple[str, str]]:
    """`models_command` orqali CLI'ning amaldagi model ro'yxatini oladi.

    Config'dagi model nomi eskirgan bo'lsa (CLI o'z katalogini yangilagan),
    vazifa bloklanmasdan ishlaydigan modelga o'tish uchun ishlatiladi.
    Buyruq ishlamasa yoki format boshqacha bo'lsa — bo'sh ro'yxat.
    """
    cmd = engine_meta.get("models_command")
    if not cmd:
        return []
    argv = shlex.split(cmd) if isinstance(cmd, str) else [str(part) for part in cmd]
    if not argv:
        return []
    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        LOGGER.warning("Model ro'yxati olinmadi (%s): %s: %s", cmd, type(exc).__name__, exc)
        return []
    if proc.returncode != 0:
        LOGGER.warning("Model ro'yxati buyrug'i %s kod bilan tugadi: %s", proc.returncode, (proc.stderr or "")[:200])
    return parse_models_output(proc.stdout or "")


def pick_discovered_model(models: list[tuple[str, str]], preferred: str) -> str:
    """Ro'yxatdan `preferred` ga eng mos modelni tanlaydi (effort nomi bo'yicha).

    Masalan preferred="Gemini 3.8 Flash (Medium)" va mavjudlari
    "Gemini 4 Hydrogen (Medium|Low)" bo'lsa — Medium variantini oladi.
    """
    if not models:
        return ""
    pref = (preferred or "").strip().lower()
    effort = ""
    if "(" in pref and ")" in pref:
        effort = pref[pref.rfind("(") + 1 : pref.rfind(")")].strip()
    if effort:
        for model_id, display in models:
            if effort in display.lower():
                return model_id
    return models[0][0]



def _goal_wants_screenshot(goal_lower: str) -> bool:
    """Vazifa haqiqiy skrinshot faylini so'rayaptimi.

    `inst_web` avval HAR DOIM `interact_web` (konsol/tarmoq tekshiruvi)
    chaqirardi. Vazifa "skrinshot ol" bo'lsa ham fayl yaratilmasdan PASS
    berilardi — bajarilmagan talab bilan soxta PASS. Shuning uchun so'ralgan
    amalni matndan aniqlaymiz.
    """
    return any(
        k in goal_lower
        for k in (
            "skrinshot", "screenshot", "surat", "kadr", "ekran rasmi",
            # "rasm ol"/"rasmga ol" — skrinshot; yakka "rasm" (chizish) emas.
            "rasm ol", "rasmga ol", "rasmni ol",
        )
    )


def looks_like_empty_success(output_text: str, returncode: int) -> Optional[str]:
    """CLI 0 bilan chiqib, lekin hech qanday matn bermasa - bu muvaffaqiyat emas.

    Bo'sh javob odatda gateway o'chgan, model noto'g'ri yoki credentials
    yaroqsiz bo'lganda yuz beradi. Buni jim o'tkazib yubormaslik kerak.
    """
    if returncode != 0:
        return None
    if output_text.strip():
        return None
    return (
        "CLI bo'sh javob qaytardi (exit code 0, lekin chiqish yo'q). "
        "Odatda sabab: model gateway o'chgan yoki model nomi noto'g'ri."
    )

def _evidence_artifacts(evidence: str, screenshot_path: str = "") -> list:
    """Dalil matnidagi haqiqiy artefakt obyektlari (fayl/URL) ni ajratadi.

    Faqat kalit so'z ('render', 'model', 'figma') dalil emas: checker shu
    artefaktlarning mavjudligini talab qiladi.
    """
    artifacts = [screenshot_path] if screenshot_path else []
    artifacts.extend(re.findall(
        r"(?:[A-Za-z]:[\\/]|/|https?://|[\w.-]+[\\/])[\w./\\:%-]+\."
        r"(?:png|jpe?g|gif|webp|mp4|webm|mov|blend|obj|fbx|glb|gltf|fig|md|json|txt|pdf|html?|css|js)\b",
        evidence or "",
        re.IGNORECASE,
    ))
    # Figma dizayn URL'lari kengaytmasiz keladi.
    artifacts.extend(re.findall(r"https?://[^\s,;]+(?:figma\.com|figma)[^\s,;]*", evidence or "", re.IGNORECASE))
    return [a for a in artifacts if isinstance(a, str) and a.strip()]


def _artifact_is_real(path: str) -> bool:
    """Artefakt yo'li haqiqiy, bo'sh bo'lmagan fayl yoki URL ekanini tekshiradi.

    Studiya artefaktlari ko'pincha nisbiy yo'l yoki `/api/screenshots/...`
    shaklida keladi, shuning uchun bir nechta asosiy papka sinovdan o'tkaziladi.
    """
    raw = (path or "").strip()
    if not raw:
        return False
    if raw.startswith(("http://", "https://", "data:")):
        return True
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates = [raw]
    if not os.path.isabs(raw):
        candidates.extend([
            os.path.join(backend_dir, raw),
            os.path.join(backend_dir, "static", "screenshots", os.path.basename(raw)),
            os.path.join(os.getcwd(), raw),
        ])
    if raw.startswith("/api/screenshots/"):
        candidates.append(os.path.join(backend_dir, "static", "screenshots", os.path.basename(raw)))
    for candidate in candidates:
        try:
            if os.path.isfile(candidate) and os.path.getsize(candidate) > 0:
                return True
        except OSError as exc:
            LOGGER.debug("Artefakt tekshiruvida xato %r: %s", candidate, exc)
    return False


# Sayt yaratish vazifasini aniqlash. "Saytni och/tekshir" kabi vazifalar bu
# yerga tushmasligi kerak — ular skrinshot oladi, sayt qurmaydi.
_WEBSITE_NOUNS = (
    "sayt", "veb-sayt", "veb sayt", "website", "web site", "web-sayt",
    "landing", "portfolio", "veb-sahifa",
)
_WEBSITE_BUILD_WORDS = (
    "yarat", "qur", "tuz", "yas", "kerak", "create", "build", "generate",
    "make", "design", "dizayn", "tayyorla", "boshla",
)
_WEBSITE_INSPECT_WORDS = (
    "skrinshot", "screenshot", "tekshir", "tahlil", "analiz", "audit",
    "qanday ishlaydi", "qanday qilingan", "qidir", "search", "top ", "ochib",
)


def is_website_goal(goal: str) -> bool:
    """Vazifa haqiqatan yangi sayt yaratishni so'rayaptimi?"""
    low = (goal or "").lower()
    if not any(noun in low for noun in _WEBSITE_NOUNS):
        return False
    wants_build = any(
        re.search(r"\b" + re.escape(word), low) for word in _WEBSITE_BUILD_WORDS
    )
    if not wants_build:
        return False
    # Faqat tekshirish/tahlil so'ralgan bo'lsa, sayt qurilmaydi.
    only_inspect = any(word in low for word in _WEBSITE_INSPECT_WORDS) and not re.search(
        r"\b(yarat|qur|tuz|yas|create|build|generate)", low
    )
    return not only_inspect


def is_search_goal(goal: str) -> bool:
    """Vazifa internetdan ma'lumot qidirishni so'rayaptimi (aniq URL yo'q)?"""
    low = (goal or "").lower()
    if re.search(r"https?://", low):
        return False
    return any(word in low for word in ("qidir", "search", "topib ber", "izla", "google"))


def validate_evidence_against_goal(goal: str, subagent: str, evidence: str, screenshot_path: str = "") -> Tuple[bool, str]:
    """Checker dalilning vazifa talablariga mosligini qat'iy tekshiradi."""
    g_lower = goal.lower()
    e_lower = evidence.lower()
    artifacts = [a for a in _evidence_artifacts(evidence, screenshot_path) if _artifact_is_real(a)]
    has_artifact = bool(artifacts)

    # 0. Sayt yaratish: haqiqiy HTML artefakt talab qilinadi. Ilgari bunday
    # vazifa Figma qoidasiga tushib, FIGMA_TOKEN yo'qligi sabab FAIL bo'lardi.
    if is_website_goal(goal):
        html_artifacts = [a for a in artifacts if a.lower().endswith((".html", ".htm"))]
        if not has_artifact or not html_artifacts:
            return False, "Dalil rad etildi: sayt vazifasi uchun index.html fayli topilmadi — sayt haqiqatan yaratilmagan."
        return True, "Sayt artefakti tasdiqlandi (HTML fayl va skrinshot mavjud)."

    # 1. Figma / Dizayn / Spec vazifalari
    if any(k in g_lower for k in ["figma", "dizayn", "design", "spec", "maket"]):
        # Faqat umumiy dizayn artefakti belgilari — muayyan fayl kaliti/tokeni
        # hardcoded qilib qo'yilmasligi kerak (noto'g'ri musbat natija beradi).
        has_figma = any(k in e_lower for k in ["figma", "spec", "pc_studio_spec.md", ".fig", "diagram"])
        if not has_figma or ("localhost:3000" in e_lower and "figma" not in e_lower):
            return False, "Yolg'on dalil rad etildi: Vazifa Figma dizayni talab qilgan, lekin lokal veb-skrinshot taqdim etildi. Figma spec yoki dizayn fayli mavjud emas."
        if not has_artifact:
            return False, "Dalil rad etildi: Figma/dizayn vazifasi uchun aniq artefakt (fayl yoki dizayn URL) topilmadi — faqat so'zlar bor."

    # 2. 3D / Blender / Sculptor vazifalari
    if any(k in g_lower for k in ["blender", "3d", "model", "sculpt", "mesh", "render"]) or subagent == "sculptor":
        has_3d = any(k in e_lower for k in ["blender", "3d", "render", "snapshot", "model", "cube", "sphere", "obj", "blend", "scene"])
        if not has_3d:
            return False, "Dalil rad etildi: 3D Blender render yoki model artefakti topilmadi."
        visual_artifacts = [a for a in artifacts if re.search(
            r"\.(?:png|jpe?g|gif|webp|mp4|webm|mov|blend|obj|fbx|glb|gltf)$", a, re.IGNORECASE
        )]
        if not visual_artifacts:
            return False, "Dalil rad etildi: 3D vazifa uchun ko'rinadigan artefakt (png/mp4/blend/obj) topilmadi — faqat kalit so'zlar bor."

    # 3. Google / Veb qidiruv vazifalari
    if any(k in g_lower for k in ["google", "qidir", "search"]):
        has_search = any(k in e_lower for k in ["google", "qidiruv", "search", "natija"]) or ("screenshot" in e_lower and "localhost" not in e_lower)
        if not has_search:
            return False, "Dalil rad etildi: Google qidiruv natijasi yoki veb-skrinshot topilmadi."
        if not has_artifact:
            return False, "Dalil rad etildi: Qidiruv vazifasi uchun skrinshot/artefakt yo'q — faqat matn bor."

    return True, "Dalil vazifaga to'liq mos keladi."


def goal_check_passed(goal_check: Dict[str, Any]) -> bool:
    """Faqat aniq PASS verdicti qabul qilinadi; matn yoki success dalil emas."""
    return goal_check.get("verdict") == "PASS"


def agent_timeout_override(subagent: str) -> int:
    """`subagents/<id>/app.json` dagi `timeout_seconds` (0 = global qiymat).

    Nega kerak: painter/designer kabi agentlar 600s ichida tugamaydi
    (o'lchangan: painter PASS 430s, designer 600s da uzilgan). Global
    engine limitini hamma uchun oshirish o'rniga faqat shu agentga byudjet
    beriladi. Fayl yo'q yoki buzuq bo'lsa, global qiymat ishlatiladi.
    """
    path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "subagents", subagent, "app.json")
    )
    try:
        with open(path, encoding="utf-8") as fh:
            value = int(json.load(fh).get("timeout_seconds") or 0)
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return 0
    return value if value > 0 else 0


def total_timeout_seconds(engine_meta: dict, cfg: dict) -> int:
    """Engine/agent konfiguratsiyasidagi umumiy vaqt limiti (0 = cheksiz).

    `timeout_seconds` config/engine.json va agents.json da bor edi, lekin ilgari
    hech qaerda o'qilmasdi — 600-900s sozlangan vazifa 120s heartbeat'da
    o'chirilardi. Endi bu qiymat haqiqiy byudjet sifatida ishlatiladi.
    """
    try:
        value = int(engine_meta.get("timeout_seconds") or cfg.get("timeout_seconds") or 0)
    except (TypeError, ValueError):
        return 0
    return value if value > 0 else 0


def attempt_budget(engine_meta: dict, cfg: dict, subagent: str = "") -> int:
    """Bitta urinish uchun byudjet: agentning o'z vaqti engine'dan ustun.

    Ildiz sabab (o'lchandi): `opencode` engine uchun `config/engine.json` 600s,
    painter/designer esa `subagents/<id>/app.json` da 900s. Ilgari faqat engine
    qiymati ishlatilgan paytda bu ikki agent **600.4-600.5s da BLOCKED** bo'lgan
    (`conduit.db`, 2026-12-06/07). Agentning aniq byudjeti bo'lsa — u g'olib;
    bo'lmasa engine/global qiymat (0 = cheksiz).
    """
    override = agent_timeout_override(subagent) if subagent else 0
    if override > 0:
        return override
    return total_timeout_seconds(engine_meta, cfg)


def resolve_engine(cfg: dict, engine_key: str = None) -> tuple:
    """(engine_key, meta, binary, izoh) qaytaradi.

    Tanlangan CLI tizimda bo'lmasa, ishlaydigan zaxira engine tanlanadi —
    bitta yo'q CLI butun vazifani bloklab qo'ymasin. Hech biri bo'lmasa,
    izohda aniq xato matni qaytadi va chaqiruvchi BLOCKED qiladi.
    """
    engines = cfg.get("engines") or {}
    requested = engine_key or cfg.get("active_engine", "claude_code")
    meta = engines.get(requested, {})
    binary = meta.get("binary", "claude")
    if shutil.which(binary):
        return requested, meta, binary, ""
    for key, alt_meta in engines.items():
        alt_binary = (alt_meta or {}).get("binary")
        if alt_binary and shutil.which(alt_binary):
            return key, alt_meta, alt_binary, (
                f"'{binary}' topilmadi — zaxira engine '{key}' ishlatiladi."
            )
    return requested, meta, binary, (
        f"CLI dasturi ('{binary}') tizimda topilmadi va ishlaydigan zaxira "
        "engine yo'q. Iltimos, kamida bittasini o'rnating yoki PATH ga qo'shing."
    )


def _loopback_url_dead(url: str) -> bool:
    """`http://127.0.0.1:PORT` kabi manzil tirikligini tez tekshiradi.

    Boshqa PC'dan ko'chirilganda global `~/.claude/settings.json` ichida
    o'lgan OmniRoute gateway (`127.0.0.1:8082`) qolib ketishi mumkin; u holda
    `claude` har chaqiruvda auth xatosi beradi. Bunday env o'zgaruvchini
    bolaga uzatmaslik kerak (58-bo'lim).
    """
    try:
        parsed = urllib.parse.urlparse(url)
        host = (parsed.hostname or "").strip()
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError:
        return False
    if host not in ("127.0.0.1", "localhost", "::1"):
        return False
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.3)
            return sock.connect_ex((host, port)) != 0
    except OSError:
        return True


def build_agent_env(
    subagent: str,
    task_id: str,
    ws_dir: str,
    engine_meta: Dict[str, Any],
    project_root: Optional[str] = None,
) -> Dict[str, str]:
    """Chaqirilgan CLI agent uchun env yig'adi (testlanadigan sof funksiya).

    Qoidalar:
    - `CONDUIT_API` beriladi (agent `conduit` CLI orqali studiyaga ulanadi);
    - PATH boshiga `<root>/bin` va Python papkasi qo'shiladi;
    - `CONDUIT_API_TOKEN` bolaga BERILMAYDI (token fayldan o'qiladi).
    """
    root = project_root or os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..")
    )
    extra_env: Dict[str, Any] = dict(engine_meta.get("env") or {})
    extra_env.update({
        "CONDUIT_AGENT": subagent,
        "CONDUIT_TASK_ID": task_id,
        "CONDUIT_TASK_STARTED_AT": str(time.time()),
        "CONDUIT_PROJECT_ROOT": root,
        "CONDUIT_API": os.environ.get("CONDUIT_API") or "http://127.0.0.1:8000",
        "CONDUIT_VOICE_OUTPUT_DIR": ws_dir,
    })
    if engine_meta.get("isolated_home"):
        extra_env.update(agent_env.isolated_home(True))

    proc_env = os.environ.copy()
    proc_env.update({str(k): str(v) for k, v in extra_env.items()})

    path_parts = [os.path.join(root, "bin")]
    if PYTHON_EXE:
        path_parts.append(os.path.dirname(PYTHON_EXE))
    existing_path = proc_env.get("PATH", "")
    proc_env["PATH"] = os.pathsep.join([p for p in path_parts + [existing_path] if p])

    proc_env.pop("CONDUIT_API_TOKEN", None)

    # O'lgan loopback gateway manzillarini olib tashlaymiz: aks holda CLI
    # (masalan `claude`) ishlamaydi, lekin sabab faqat auth xatosi bo'lib
    # ko'rinadi. Faqat ota-env'dan meros bo'lgan qiymatlar tekshiriladi —
    # engine_meta ichida ataylab berilgan manzil tegilmaydi.
    own_env = {str(k) for k in (engine_meta.get("env") or {})}
    for var in ("ANTHROPIC_BASE_URL", "OPENAI_BASE_URL", "OPENAI_API_BASE"):
        value = proc_env.get(var)
        if not value or var in own_env:
            continue
        if _loopback_url_dead(str(value)):
            proc_env.pop(var, None)
            LOGGER.warning(
                "%s o'chirildi: %s manzili javob bermaydi (o'lgan gateway)", var, value
            )

    return proc_env


async def run_cli_subprocess(
    task_id: str,
    subagent: str,
    prompt: str,
    engine_key: str = None,
    ws_broadcast: Optional[Callable] = None,
    timeout: int = 120,
    stream_json: bool = False
) -> Dict[str, Any]:
    """
    Subagent uchun CLI jarayonini workspaces/<subagent>/ papkasida ishga tushiradi.
    Chiqishni qatorma-qator o'qib, WebSocket orqali efirga uzatadi.
    Model xatosi (429) bo'lsa zaxira modelga o'tadi, u ham ishlamasa BLOCKED qiladi.
    """
    cfg = load_engine_config()
    chosen_engine, engine_meta, binary, engine_note = resolve_engine(cfg, engine_key)
    if engine_note:
        if not shutil.which(binary):
            database.add_log(task_id, subagent, "ERROR", engine_note)
            record_engine_state(chosen_engine, "missing", engine_note)
            return {"success": False, "is_blocked": True, "error": engine_note, "output": ""}
        database.add_log(task_id, subagent, "WARN", engine_note)

    def _note_engine_outcome(res: Dict[str, Any]) -> Dict[str, Any]:
        """93.2: natijaga qarab engine holatini yozadi (ok / quota / auth)."""
        if not isinstance(res, dict):
            return res
        if res.get("success"):
            record_engine_state(chosen_engine, "ok")
            return res
        err_text = str(res.get("model_error") or res.get("error") or res.get("output") or "")
        state = engine_state_from_error(err_text)
        if state:
            record_engine_state(chosen_engine, state, err_text)
        return res

    ws_dir = workspace_manager.get_task_workspace(subagent, task_id)
    allowed_tools = security_guard.get_allowed_tools(subagent)

    # Bo'sh MCP konfiguratsiyasi workspace_manager.get_agent_workspace() da yoziladi.
    # Ensure tools.py is inside workspace
    dest_tools = os.path.join(ws_dir, "tools.py")
    if os.path.exists(TOOLS_PY_PATH):
        shutil.copyfile(TOOLS_PY_PATH, dest_tools)

    template = engine_meta.get("command_template", "claude --model {model} -p \"{prompt}\" --output-format text < nul")
    
    # Model va zaxira model
    primary_model = engine_meta.get("model", "claude-3-5-sonnet-20241022" if chosen_engine == "claude_code" else "gemini-2.5-pro")
    fallback_model = engine_meta.get("fallback_model", "claude-3-5-haiku-20241022" if chosen_engine == "claude_code" else "gemini-2.5-flash")
    
    clean_prompt = prompt.replace('"', '\\"').replace("\n", " ")
    agent_prompt_raw = prompt  # exec rejada hech qanday qochish kerak emas

    stream_final: Dict[str, Any] = {"text": "", "status": ""}
    _delta_buf: Dict[Any, str] = {}
    _noise_count = 0  # NDJSON bo'lmagan CLI shovqin qatorlari hisoblagichi
    # Provider to'g'ridan-to'g'ri e'lon qilgan token sarfi (taxmin o'rniga).
    # MUHIM: agy/claude har bir bosqichda CUMULATIVE usage yuboradi — ularni
    # qo'shib bo'lmaydi. Oxirgi (result) hodisa yakuniy hisob hisoblanadi.
    usage_snapshot: Dict[str, int] = {"prompt_tokens": 0, "completion_tokens": 0}

    def with_usage(res: Dict[str, Any]) -> Dict[str, Any]:
        res["usage"] = dict(usage_snapshot)
        return res

    async def execute_with_model(target_model: str) -> Dict[str, Any]:
        cmd_str = template.format(
            model=target_model,
            prompt=clean_prompt,
            workspace=ws_dir,
            allowed_tools=",".join(sorted(allowed_tools))
        )

        # Shell qatori orqali prompt berish cmd.exe'da qochish belgilarini
        # (\", <, >, &) buzadi va agent cmd xato bilan oladi. Shuning uchun
        # template'ni argv ro'yxatiga aylantirib, promptni YALANG'ACH element
        # sifatida beramiz — hech qanday qochish talab qilinmaydi.
        import shlex
        use_exec = True
        try:
            # {prompt} placeholder'ni saqlab qolamiz, qolganlarni formatlaymiz.
            tpl = template.replace("{prompt}", "__CONDUIT_PROMPT__")
            tpl = tpl.format(model=target_model, workspace=ws_dir, allowed_tools=",".join(sorted(allowed_tools)))
            argv = shlex.split(tpl)
            # Shell redirectlari exec rejada ma'nosiz — olib tashlaymiz.
            while "<" in argv or ">" in argv:
                i = next(i for i, a in enumerate(argv) if a in ("<", ">"))
                del argv[i:i + 2]
            # MCP'siz rejim: agent ro'yxatida mcp_free_args bo'lsa ular qo'shiladi.
            # Bu faqat Conduit chaqiruvi uchun — foydalanuvchining global
            # sozlamalariga tegilmaydi. claude: ~60s -> ~9s.
            mcp_free = engine_meta.get("mcp_free_args") or []
            for extra in mcp_free:
                argv.append(str(extra).replace("{mcp_config}", EMPTY_MCP_CONFIG))
            # Windows: .cmd/.bat fayllar (masalan nvm'dagi claude.CMD) create_subprocess_exec
            # bilan to'g'ridan-to'g'ri ochilmaydi (WinError 2) — cmd /c orqali o'raymiz.
            # Haqiqiy .exe bo'lsa to'liq yo'lgan almashtiramiz (PATH bog'liqligi yo'qoladi).
            if argv and not os.path.isabs(argv[0]):
                resolved = shutil.which(argv[0])
                if resolved:
                    native = resolve_native_executable(resolved)
                    if native:
                        argv[0] = native
                    else:
                        err = (
                            f"CLI wrapper haqiqiy .exe ga aniqlanmadi: {resolved}. "
                            f"agents.json dagi binary'ni to'g'ridan-to'g'ri .exe yo'liga almashtiring."
                        )
                        database.add_log(task_id, subagent, "ERROR", err)
                        return with_usage({"success": False, "is_blocked": True, "error": err, "output": ""})
            argv = [a.replace("__CONDUIT_PROMPT__", agent_prompt_raw) for a in argv]
        except Exception as exc:
            LOGGER.warning("CLI buyrug'i parchalanmadi, shell rejimiga qaytildi: %s: %s", type(exc).__name__, exc)
            use_exec = False
            argv = None

        # Stream rejada agy NDJSON hodisalarni real vaqtda chiqaradi (text
        # rejada esa hammasi oxirigacha buferlanadi — heartbeat noto'g'ri
        # o'lchaydi). Yakuniy matn result hodisasidan olinadi.
        # stream_json=True so'rovi faqat stream-json'ni QO'LLOVCHI dvigatellarga
        # qo'llanadi (codex --json, claude/agy --output-format). Boshqa CLI'lar
        # (opencode, crush) matn rejimida ishlaydi — aks holda ular noma'lum
        # flag bilan yordam matnini chiqarib, 1 kod bilan chiqadi.
        engine_supports_stream = bool(
            engine_meta.get("stream_json_flag") or (argv and "--output-format" in argv)
        )
        if stream_json and use_exec and argv and engine_supports_stream:
            sj_flag = engine_meta.get("stream_json_flag")
            if sj_flag:
                # Ba'zi CLI'lar (codex) bitta flag bilan yoqadi; opencode'da esa
                # "--format json" kabi ikki so'zli bo'lishi mumkin — bo'laklab qo'shamiz.
                for token in str(sj_flag).split():
                    if token not in argv:
                        argv.append(token)
            elif "--output-format" in argv:
                oi = argv.index("--output-format")
                if oi + 1 < len(argv):
                    argv[oi + 1] = "stream-json"
            else:
                argv += ["--output-format", "stream-json"]
            # Ba'zi CLI'lar stream-json uchun qo'shimcha flag talab qiladi
            # (masalan claude: --verbose). agents.json dan o'qiladi.
            for extra in engine_meta.get("stream_json_extra_args") or []:
                if extra not in argv:
                    argv.append(extra)

        database.add_log(task_id, subagent, "INFO", f"CLI Engine ishga tushmoqda [{engine_meta.get('name')} | model: {target_model}]: {cmd_str[:120]}...")
        if ws_broadcast:
            await ws_broadcast({
                "type": "log",
                "task_id": task_id,
                "data": {
                    "agent_name": subagent,
                    "level": "INFO",
                    "message": f"CLI boshlandi: {engine_meta.get('name')} ({target_model})",
                    "timestamp": ""
                }
            })

        try:
            proc_env = build_agent_env(subagent, task_id, ws_dir, engine_meta)
            if use_exec and argv:
                proc = await asyncio.create_subprocess_exec(
                    *argv,
                    cwd=ws_dir,
                    env=proc_env,
                    stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.STDOUT,
                    limit=4 * 1024 * 1024  # stream-json katta NDJSON qatorlari (64KB default yetmaydi)
                )
            else:
                # `shlex.split` + `create_subprocess_exec`: avval bu yerda
                # `create_subprocess_shell` bor edi va agent matnidagi `&`,
                # `|`, `>` buyruq bo'lib bajarilardi (buyruq in'yeksiyasi).
                # Endi matn faqat argumentlarga bo'linadi, shell yo'q.
                fallback_argv = [
                    item[1:-1] if len(item) >= 2 and item[0] == item[-1] == '"' else item
                    for item in shlex.split(cmd_str, posix=False)
                ]
                if not fallback_argv:
                    raise ValueError("CLI buyrug'i bo'sh — ishga tushirib bo'lmaydi")
                proc = await asyncio.create_subprocess_exec(
                    *fallback_argv,
                    cwd=ws_dir,
                    env=proc_env,
                    stdin=asyncio.subprocess.DEVNULL,  # CLI stdin kutib qotmasligi uchun
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.STDOUT,
                    limit=4 * 1024 * 1024
                )
            active_processes[task_id] = proc
            collected_output = []

            # Heartbeat (idle output) timeout qoidasi: N soniya davomida chiqish bo'lmasa to'xtatish.
            # The value lives under engines.<active>, not at the config root —
            # reading the root used to silently fall back to 120s for every engine.
            heartbeat_timeout = (
                engine_meta.get("output_heartbeat_timeout")
                or cfg.get("output_heartbeat_timeout")
                or 120
            )
            # Umumiy vaqt limiti konfiguratsiyada bor (`timeout_seconds`), lekin
            # ilgari hech qaerda o'qilmasdi: 600-900s sozlangan vazifa 120s'da
            # o'chirilardi. Endi urinishning umumiy byudjeti shu yerdan olinadi.
            total_timeout = attempt_budget(engine_meta, cfg, subagent)
            attempt_started = time.monotonic()

            def remaining_budget() -> Optional[float]:
                if total_timeout <= 0:
                    return None
                return total_timeout - (time.monotonic() - attempt_started)

            def budget_message() -> str:
                return f"Umumiy vaqt limiti tugadi: {total_timeout}s (vazifa to'xtatildi)."

            async def read_stream():
                nonlocal _noise_count
                while True:
                    budget = remaining_budget()
                    if budget is not None and budget <= 1:
                        timeout_msg = budget_message()
                        database.add_log(task_id, subagent, "ERROR", timeout_msg)
                        kill_process_tree(proc.pid)
                        raise asyncio.TimeoutError(timeout_msg)
                    wait_seconds = heartbeat_timeout if budget is None else min(heartbeat_timeout, budget)
                    try:
                        line_bytes = await asyncio.wait_for(proc.stdout.readline(), timeout=wait_seconds)
                    except asyncio.TimeoutError:
                        # Budget tugagan bo'lsa — bu umumiy limit, heartbeat emas.
                        if budget is not None and budget <= heartbeat_timeout + 1:
                            timeout_msg = budget_message()
                        else:
                            timeout_msg = f"Heartbeat timeout: {heartbeat_timeout} soniya davomida hech qanday chiqish bo'lmadi."
                        database.add_log(task_id, subagent, "ERROR", timeout_msg)
                        kill_process_tree(proc.pid)
                        raise asyncio.TimeoutError(timeout_msg)

                    if not line_bytes:
                        break
                    line = line_bytes.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue

                    # Stream-json rejada har qator NDJSON hodisa: agent_response
                    # delta'larini real vaqtda log'ga oqizamiz, result hodisadan
                    # yakuniy javobni olamiz.
                    if stream_json and engine_supports_stream and line.startswith("{"):
                        try:
                            ev = json.loads(line)
                        except Exception as exc:
                            LOGGER.debug("NDJSON qatori o'qilmadi: %s: %s", type(exc).__name__, exc)
                            ev = None
                        if ev:
                            # Universal token usage: agy/claude/codex hodisalarida
                            # usage.message.usage yoki result.usage bo'lishi mumkin.
                            # Qo'shish emas: har hodisa jamini qayta e'lon qiladi.
                            merge_usage_snapshot(usage_snapshot, ev)
                            # UNIVERSAL NDJSON parser: agy {"event": ...} formatida,
                            # claude {"type": ...} formatida hodisa yuboradi.
                            etype = ev.get("event") or ev.get("type") or ""
                            if etype == "step_update":
                                su = ev.get("step_update", {}) or {}
                                stype = su.get("step_type") or ""
                                state = su.get("state") or ""
                                delta = (su.get("text_delta") or "")
                                # Delta'lar so'z bo'laklarida keladi — step bo'yicha
                                # buferlaymiz va step tugaganda butun matnni chiqaramiz.
                                if stype == "agent_response":
                                    key = su.get("step_index")
                                    _delta_buf[key] = _delta_buf.get(key, "") + delta
                                    if state == "DONE":
                                        full = _delta_buf.pop(key, "").strip()
                                        if full:
                                            safe_line = security_guard.sanitize_text(full)
                                            collected_output.append(safe_line)
                                            log_entry = database.add_log(task_id, subagent, "INFO", safe_line)
                                            if ws_broadcast:
                                                await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                                elif stype and stype != "agent_response" and state == "ACTIVE":
                                    info = f"[agent] {stype} bajarilmoqda..."
                                    log_entry = database.add_log(task_id, subagent, "INFO", info)
                                    if ws_broadcast:
                                        await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                            elif etype == "assistant":
                                # claude: agent javob matni assistant hodisalarida keladi.
                                msg = ev.get("message", {}) or {}
                                for block in (msg.get("content") or []):
                                    if isinstance(block, dict) and block.get("type") == "text":
                                        txt = (block.get("text") or "").strip()
                                        if txt:
                                            safe_line = security_guard.sanitize_text(txt)
                                            collected_output.append(safe_line)
                                            log_entry = database.add_log(task_id, subagent, "INFO", safe_line)
                                            if ws_broadcast:
                                                await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                            elif etype == "item.completed":
                                # codex: {"type":"item.completed","item":{"type":"agent_message","text":"..."}}
                                item = ev.get("item", {}) or {}
                                itype = item.get("type", "")
                                if itype == "agent_message":
                                    txt = (item.get("text") or "").strip()
                                    if txt:
                                        safe_line = security_guard.sanitize_text(txt)
                                        collected_output.append(safe_line)
                                        log_entry = database.add_log(task_id, subagent, "INFO", safe_line)
                                        if ws_broadcast:
                                            await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                                elif itype == "error":
                                    msg = f"[codex] {item.get('message', '')[:200]}"
                                    log_entry = database.add_log(task_id, subagent, "WARNING", msg)
                                    if ws_broadcast:
                                        await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                            elif etype == "turn.completed":
                                stream_final["status"] = "success"
                            elif etype == "result":
                                # agy: {"event":"result","result":{"response":...}}
                                # claude: {"type":"result","subtype":"success","result":"..."}
                                rr = ev.get("result", {})
                                if isinstance(rr, dict):
                                    stream_final["text"] = (rr.get("response") or rr.get("result") or "")
                                    stream_final["status"] = (rr.get("status") or rr.get("subtype") or "")
                                elif rr:
                                    stream_final["text"] = str(rr)
                                    stream_final["status"] = ev.get("subtype") or ""
                            elif etype == "text":
                                # opencode: {"type":"text","part":{"type":"text","text":"..."}}
                                part = ev.get("part") if isinstance(ev.get("part"), dict) else {}
                                txt = (part.get("text") or ev.get("text") or "").strip()
                                if txt:
                                    safe_line = security_guard.sanitize_text(txt)
                                    collected_output.append(safe_line)
                                    log_entry = database.add_log(task_id, subagent, "INFO", safe_line)
                                    if ws_broadcast:
                                        await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                            elif etype == "step_finish":
                                # opencode: QADAM yakuni — haqiqiy token/cost. Yakuniy hisob
                                # `merge_usage_snapshot` orqali allaqachon yig'ilgan; bu yerda log.
                                step_usage = extract_token_usage(ev)
                                if step_usage:
                                    info = (
                                        f"[opencode] qadam sarfi: kirish {step_usage.get('prompt_tokens', 0)}, "
                                        f"chiqish {step_usage.get('completion_tokens', 0)}, "
                                        f"cost ${float(step_usage.get('cost_usd') or 0):.4f}"
                                    )
                                    log_entry = database.add_log(task_id, subagent, "DEBUG", info)
                                    if ws_broadcast:
                                        await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                            elif etype == "error":
                                # opencode xatolari JSON hodisa bo'lib keladi — matn sifatida
                                # saqlanmasa `check_model_error` ularni ko'rmay qolardi.
                                err = ev.get("error") if ev.get("error") is not None else ev.get("message")
                                if isinstance(err, dict):
                                    data = err.get("data") if isinstance(err.get("data"), dict) else {}
                                    err = err.get("message") or data.get("message") or json.dumps(err, ensure_ascii=False)
                                msg = f"[opencode xato] {str(err)[:300]}"
                                log_entry = database.add_log(task_id, subagent, "WARNING", msg)
                                collected_output.append(msg)
                                if ws_broadcast:
                                    await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                            elif etype == "tool_use":
                                # opencode: {"type":"tool_use","part":{"tool":"bash","state":...}}
                                part = ev.get("part") if isinstance(ev.get("part"), dict) else {}
                                tool_name = part.get("tool") or part.get("name") or "tool"
                                info = f"[opencode] vosita: {tool_name}"
                                log_entry = database.add_log(task_id, subagent, "DEBUG", info)
                                if ws_broadcast:
                                    await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                            continue

                    if stream_json and engine_supports_stream:
                        # NDJSON bo'lmagan qatorlar (claude retry ogohlantirislari,
                        # stderr shovqini) — jimjit yutilmaydi, DEBUG sifatida ko'rinadi.
                        # Har 5-chi qator log'ga yoziladi (shovqin cheklovi).
                        _noise_count += 1
                        if _noise_count % 5 == 1:
                            log_entry = database.add_log(task_id, subagent, "DEBUG", f"[cli] {line[:160]}")
                            if ws_broadcast:
                                await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                        continue

                    # Ruxsat nazorati
                    if "python tools.py" in line:
                        parts = line.split()
                        try:
                            idx = parts.index("tools.py")
                            if idx + 1 < len(parts):
                                # The model writes tool names inside prose/markdown, so a
                                # trailing comma, backtick or quote is common and must not
                                # turn a legal tool into an "unlisted" one.
                                tool_name = parts[idx + 1].strip("`'\",;:()[]{}.")
                                catalog_cmds = {"list_tools", "help", "--help", "-h"}
                                if tool_name and tool_name.lower() not in allowed_tools and tool_name.lower() not in catalog_cmds:
                                    block_msg = f"XAVFSIZLIK TO'SIG'I: '{tool_name}' tooliga subagent role.md da ruxsat berilmagan! Rad etildi."
                                    database.add_log(task_id, subagent, "ERROR", block_msg)
                                    continue
                        except ValueError as exc:
                            LOGGER.debug("tools.py buyruq nomi ajratilmadi: %s: %s", line[:80], exc)

                    safe_line = security_guard.sanitize_text(line)
                    collected_output.append(safe_line)
                    log_entry = database.add_log(task_id, subagent, "INFO", safe_line)
                    if ws_broadcast:
                        await ws_broadcast({"type": "log", "task_id": task_id, "data": log_entry})
                    # Fail fast on a fatal model/gateway error instead of waiting
                    # for the heartbeat to expire; that timeout used to swallow the
                    # error and skip the fallback-model path entirely.
                    fatal = check_model_error("\n".join(collected_output))
                    if fatal:
                        database.add_log(task_id, subagent, "ERROR", fatal)
                        kill_process_tree(proc.pid)
                        raise FatalModelError(fatal)

            try:
                await read_stream()
                # A wedged child can close stdout but never exit; without a bound
                # this await would hang the task in "working" forever.
                try:
                    budget = remaining_budget()
                    wait_seconds = heartbeat_timeout if budget is None else max(1.0, min(heartbeat_timeout, budget))
                    await asyncio.wait_for(proc.wait(), timeout=wait_seconds)
                except asyncio.TimeoutError:
                    kill_process_tree(proc.pid)
                    raise asyncio.TimeoutError(
                        f"Jarayon {heartbeat_timeout}s ichida tugamadi (watchdog)."
                    )
            except FatalModelError as fe:
                kill_process_tree(proc.pid)
                return with_usage({
                    "success": False,
                    "model_error": str(fe),
                    "model": target_model,
                    "returncode": proc.returncode,
                    "output": "\n".join(collected_output),
                })
            except asyncio.TimeoutError as te:
                kill_process_tree(proc.pid)
                timeout_msg = str(te) or f"Heartbeat timeout: {heartbeat_timeout}s davomida hech qanday chiqish bo'lmadi."
                is_heartbeat = timeout_msg.startswith("Heartbeat timeout")
                return with_usage({
                    "success": False,
                    "is_blocked": True,
                    "heartbeat_timeout": is_heartbeat,
                    "total_timeout": not is_heartbeat,
                    "error": timeout_msg,
                    "output": "\n".join(collected_output),
                })

            if stream_final.get("text"):
                collected_output.append(stream_final["text"])
            full_out = "\n".join(collected_output)
            model_err = check_model_error(full_out)
            empty_err = looks_like_empty_success(full_out, proc.returncode)
            if empty_err:
                database.add_log(task_id, subagent, "ERROR", empty_err)
            return with_usage({
                "success": proc.returncode == 0 and not model_err and not empty_err,
                "model_error": model_err or empty_err,
                "model": target_model,
                "returncode": proc.returncode,
                "output": full_out
            })
        except Exception as e:
            err = f"CLI xatosi: {str(e)}"
            database.add_log(task_id, subagent, "ERROR", err)
            return with_usage({"success": False, "is_blocked": True, "error": err, "output": ""})

    try:
        # 1. Asosiy model bilan ishga tushirish
        run_res = await execute_with_model(primary_model)
        if not run_res.get("success") and run_res.get("model_error"):
            primary_err = run_res.get("model_error")
            # 2. Nomzodlar: birinchi navbatda CLI'ning o'z model ro'yxatidan
            #    topilgan amaldagi model (config eskirgan bo'lsa ham ishlaydi),
            #    keyin config'dagi zaxira model.
            candidates: list[str] = []
            if is_unknown_model_error(primary_err):
                discovered = pick_discovered_model(
                    probe_engine_models(engine_meta, ws_dir), primary_model
                )
                if discovered:
                    candidates.append(discovered)
            if fallback_model:
                candidates.append(fallback_model)
            # Ko'p bosqichli zaxira: bitta zaxira model ham kvotaga urilsa,
            # ro'yxatdagi keyingi model sinaladi. Katta loyihalarda kvota
            # tasodifiy tugashi normal holat, shuning uchun zanjir keng.
            for extra in engine_meta.get("fallback_models") or []:
                candidates.append(extra)

            tried: list[str] = [primary_model]
            for candidate in candidates:
                if not candidate or candidate in tried:
                    continue
                tried.append(candidate)
                switch_msg = (
                    f"Asosiy model [{primary_model}] xatosi: {primary_err}. "
                    f"Avtomatik zaxira modelga [{candidate}] o'tilmoqda..."
                )
                database.add_log(task_id, subagent, "WARNING", switch_msg)
                if ws_broadcast:
                    await ws_broadcast({"type": "log", "task_id": task_id, "data": {"agent_name": subagent, "level": "WARN", "message": switch_msg}})

                fallback_res = await execute_with_model(candidate)
                if fallback_res.get("success"):
                    return _note_engine_outcome(with_usage(fallback_res))

            others = ", ".join(tried[1:]) if len(tried) > 1 else "zaxira model yo'q"
            final_err = f"Model xatosi (429/tanilmadi): [{primary_model} -> {others}]: {primary_err}"
            database.add_log(task_id, subagent, "ERROR", final_err)
            return _note_engine_outcome(with_usage({
                "success": False,
                "is_blocked": True,
                "error": final_err,
                "output": run_res.get("output", "")
            }))

        if isinstance(run_res, dict) and stream_final.get("text"):
            run_res["final_text"] = stream_final["text"]
            run_res["stream_status"] = stream_final.get("status", "")
        return _note_engine_outcome(with_usage(run_res))
    finally:
        if task_id in active_processes:
            del active_processes[task_id]

def load_inner_guides(subagent: str) -> str:
    """subagents/<id>/inner.md (yoki eski inner/*.md) ni promptga yig'adi.

    Ilgari bu fayllar hech qayerda o'qilmasdi: `run_real_agent_loop` faqat
    `role.md` ni promptga qo'shardi, holbuki docstring "PLANNER: role.md va
    inner/planner.md dan ko'rsatma yig'ib reja tuzadi" deb yozilgan edi.
    Natijada `painter/inner/doer.md` kabi qisqa fayllar butunlay e'tiborsiz
    qolardi va agent qaysi tool'ni qanday chaqirishini bilmasdi.

    Endi har agentning uchta ko'rsatmasi bitta `inner.md` faylda (17 nusxa
    o'rniga 51 emas). Eski `inner/` papkasi bo'lgan agentlar avvalgidek
    o'qiladi — moslik saqlanadi. Bo'sh yoki topilmagan fayllar jimgina
    o'tkazib yuboriladi (blok umuman qo'shilmaydi).
    """
    base = os.path.join(security_guard.SUBAGENTS_DIR, subagent)
    merged_path = os.path.join(base, "inner.md")
    if os.path.isfile(merged_path):
        try:
            with open(merged_path, encoding="utf-8") as fh:
                merged = fh.read().strip()
        except OSError as exc:
            LOGGER.warning("inner.md o'qilmadi (%s): %s", subagent, exc)
            merged = ""
        if merged:
            return merged + "\n\n"
    inner_dir = os.path.join(base, "inner")
    if not os.path.isdir(inner_dir):
        return ""
    parts: list[str] = []
    for step, title in (
        ("planner", "REJA (planner)"),
        ("doer", "BAJARISH (doer)"),
        ("checker", "TEKSHIRISH (checker)"),
    ):
        path = os.path.join(inner_dir, f"{step}.md")
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                body = fh.read().strip()
        except OSError as exc:
            LOGGER.warning("inner/%s.md o'qilmadi (%s): %s", step, subagent, exc)
            continue
        if not body:
            continue
        # Sarlavha (# ...) qatorini olib tashlaymiz — blok o'z sarlavhasini beradi.
        lines = [ln for ln in body.splitlines() if not ln.lstrip().startswith("# ")]
        body = "\n".join(lines).strip()
        if body:
            parts.append(f"### {title}\n{body}")
    if not parts:
        return ""
    return "## Ichki bosqich ko'rsatmalari (inner/*.md)\n" + "\n\n".join(parts) + "\n\n"


def build_skills_block(subagent: str, task_goal: str, limit: int = 4) -> str:
    """Enabled skills ichidan shu agent va vazifaga moslarini prompt blokiga aylantiradi.

    Muvofiqlik: skill `enabled`, `target_subagents` ichida `*` yoki subagent,
    `trigger_keywords` bo'sh bo'lsa ham mos, aks holda kamida bitta kalit so'z
    vazifa matnida bo'lishi shart. Hech narsa mos kelmasa bo'sh satr.
    """
    try:
        skills = database.get_skills()
    except Exception as exc:  # noqa: BLE001 - skills o'qilmasa vazifa to'xtamasin
        LOGGER.warning("Skills o'qilmadi: %s: %s", type(exc).__name__, exc)
        return ""

    goal = (task_goal or "").lower()
    matched = []
    for skill in skills:
        if not skill.get("enabled"):
            continue
        targets = skill.get("target_subagents") or ["*"]
        if "*" not in targets and subagent not in targets:
            continue
        keywords = [str(k).lower() for k in (skill.get("trigger_keywords") or []) if k]
        if keywords and not any(word in goal for word in keywords):
            continue
        matched.append(skill)
        if len(matched) >= limit:
            break

    if not matched:
        return ""

    lines = ["## O'rganilgan ko'nikmalar (skills)"]
    for skill in matched:
        lines.append(f"### {skill.get('name')}")
        if skill.get("description"):
            lines.append(str(skill["description"]))
        if skill.get("prompt_template"):
            lines.append(str(skill["prompt_template"]))
        lines.append("")
    return "\n".join(lines) + "\n"


def build_agent_prompt(subagent: str, role_text: str, task_goal: str,
                       style_context: str = "", allowed: Optional[list] = None) -> str:
    """Subagent promptini yig'adi (rol + inner qadamlar + skills + umumiy kontrakt).

    Alohida funksiya — chunki testlar prompt tarkibini (kontrakt, ruxsat
    etilgan toollar, VERDICT formati) to'g'ridan-to'g'ri tekshira oladi.
    """
    allowed_list = list(allowed or [])
    # 92.4: manifest talab qiladigan agentlarda 8-qoida ham JSON manifest bo'lishi shart.
    # Ilgari bu yerda doim "VERDICT: PASS <dalil>" yozilardi va u build_agent_contract
    # dagi manifest talabiga zid edi — sculptor ikkalasidan matn shaklini tanlab FAIL bo'ldi.
    try:
        rubric = agent_rubric.load(subagent)
        manifest_required = bool(rubric.get("require_manifest", True))
        manifest_kinds = [str(k) for k in (rubric.get("kinds") or ()) if str(k).strip()]
    except agent_rubric.RubricError:
        manifest_required, manifest_kinds = True, []
    if manifest_required:
        kinds_hint = f" (kind: {', '.join(manifest_kinds)})" if manifest_kinds else ""
        verdict_rule = (
            "8. Oxirgi qator VERDICT JSON manifest bo'lsin: "
            'VERDICT: {"status": "PASS", "deliverables": [{"path": "<absolyut fayl>", "kind": "<tur>"}]} '
            f'{kinds_hint} yoki VERDICT: {{"status": "FAIL", "reason": "<sabab>"}}. '
            "Matn shakli (`VERDICT: PASS ...`) bu agentda qabul qilinmaydi.\n"
        )
    else:
        verdict_rule = (
            "8. Oxirgi qator aynan shu formatda bo'lsin: VERDICT: PASS <qisqa dalil> "
            "yoki VERDICT: FAIL <sabab>\n"
        )
    parts = [
        f"Sen '{subagent}' subagentining haqiqiy ijrochisisan. Vazifani O'ZING bajaring.\n\n",
        f"## Roling (role.md)\n{role_text}\n\n",
        load_inner_guides(subagent),
        build_skills_block(subagent, task_goal),
        build_agent_contract(),
        build_sculptor_quality_contract(subagent),
        build_deliverable_contract(subagent),
        f"## Vazifa\n{task_goal}\n\n",
    ]
    if style_context:
        parts.append(f"## Foydalanuvchi uslubi\n{style_context}\n\n")
    parts.append(
        "## Qoidalar (qat'iy)\n"
        "1. FAQAT yuqoridagi vazifani bajar. So'ralmagan ish, qo'shimcha fayl o'qish, "
        "boshqa papkalarni o'rganish, kod o'zgartirish yoki qo'shimcha buyruq chaqirish TAQIQLANGAN.\n"
        "2. Vazifa noaniq bo'lsa — taxmin qilma, foydalanuvchidan aniq so'ra.\n"
        "3. Ishchi papkada tools.py bor. Toollarni o'zing bajaring: python tools.py <tool> [args]\n"
        f"4. Senga ruxsat etilgan toollar: {', '.join(allowed_list)}. Boshqa tool ishlatish taqiqlanadi.\n"
        "5. Studiya API kerak bo'lsa, faqat `conduit --help`, `conduit list --json`, "
        "`conduit budget --json`, `conduit run`, `conduit wait`, `conduit status --json`, "
        "`conduit result --json` ishlatiladi. Tokenni hech qachon chop etma.\n"
        "6. Yolg'on natija chiqarma — har amal real chiqish bilan tasdiqlansin.\n"
        '7. Yakunda o\'z ishingni tekshir: python tools.py check_goal "<vazifa>" "{}"\n'
        + verdict_rule
    )
    return "".join(parts)


def _write_visual_review(subagent: str, task_id: str, record: Dict[str, Any]) -> str:
    """92.4: vizual tanqid natijasini evidence/<task_id>/visual_review.json ga yozadi.

    `evidence_gate.finalize_task` aynan shu faylni o'qiydi: yozuv bo'lmasa yoki
    ball < CONDUIT_VISUAL_MIN_SCORE bo'lsa PASS berilmaydi.
    """
    dest = os.path.join(workspace_manager.get_agent_workspace(subagent), "evidence", task_id)
    path = os.path.join(dest, "visual_review.json")
    try:
        os.makedirs(dest, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(record, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except OSError as exc:
        LOGGER.warning("Vizual tanqid yozuvi saqlanmadi: %s", exc)
        return ""
    return path


async def run_real_agent_loop(
    task_id: str,
    subagent: str,
    task_goal: str,
    engine_key: str = None,
    ws_broadcast: Optional[Callable] = None,
    start_total_time: float = None,
) -> Dict[str, Any]:
    """REAL agent sikli: agy CLI o'zi reja qiladi, tool'larni O'ZI bajaradi
    (workspace'dagi tools.py orqali) va o'zi tekshiradi.

    Bu shablon simulyatsiya emas: planner/doer/checker qadamlarining hammasi
    bitta haqiqiy agent sessiyasida sodir bo'ladi. Biz faqat oqimni efirga
    uzatamiz va yakuniy VERDICT qatorini o'qiymiz.
    """
    start = start_total_time or time.time()
    step_durations: Dict[str, float] = {}
    # 3D vazifalari oldingi modelga taqlid qilmasligi uchun ish papkasini
    # tozalaymiz: eski skript/render/model fayllari history/ ga ko'chadi.
    if subagent == "sculptor":
        try:
            workspace_manager.archive_generated_artifacts(subagent, task_id)
        except Exception as exc:
            LOGGER.error("Sculptor workspace arxivlanmadi: %s: %s", type(exc).__name__, exc)
    try:
        evidence_gate.mark_task_start(
            task_id, workspace_manager.get_agent_workspace(subagent)
        )
    except (OSError, ValueError) as exc:
        LOGGER.warning("Dalil boshlanish belgisi yozilmadi: %s", exc)
    cfg = load_engine_config()
    chosen_engine = engine_key or cfg.get("active_engine", "claude_code")
    engine_meta = cfg.get("engines", {}).get(chosen_engine, {})
    hb_timeout = engine_meta.get("output_heartbeat_timeout") or cfg.get("output_heartbeat_timeout") or 120

    async def notify(step: str, status: str, out: str = None, screenshot_url: str = None, evidence: str = None, dur: Optional[float] = None):
        if dur is not None:
            step_durations[step] = dur
        curr_total = round(time.time() - start, 2)
        database.update_task_step(
            task_id, step, status,
            output=out, screenshot_url=screenshot_url, evidence=evidence,
            step_durations=step_durations, total_duration=curr_total,
        )
        if ws_broadcast:
            await ws_broadcast({
                "type": "task_update",
                "task_id": task_id,
                "data": {
                    "current_step": step,
                    "status": status,
                    "output": out,
                    "screenshot_url": screenshot_url,
                    "evidence": evidence,
                    "duration": dur,
                    "total_duration": curr_total,
                },
            })

    ws_dir = workspace_manager.get_agent_workspace(subagent)
    allowed = sorted(security_guard.get_allowed_tools(subagent))
    role_path = os.path.join(security_guard.SUBAGENTS_DIR, subagent, "role.md")
    role_text = ""
    if os.path.exists(role_path):
        role_text = open(role_path, encoding="utf-8").read().strip()
    if not role_text:
        role_text = f"Sen '{subagent}' yordamchisisan."

    try:
        style_context = user_memory.build_style_context(task_goal)
    except Exception as exc:
        LOGGER.error("Agent uslubi konteksti olinmadi: %s: %s", type(exc).__name__, exc)
        style_context = ""

    agent_prompt = build_agent_prompt(subagent, role_text, task_goal, style_context, allowed)

    # 92.10: prompt hajmi faqat O'LCHANADI va logga yoziladi (qisqartirish talabi yo'q).
    database.add_log(
        task_id, subagent, "INFO",
        f"Prompt hajmi: {len(agent_prompt)} belgi (~{max(1, len(agent_prompt) // 4)} token) — o'lchov, qisqartirilmaydi.",
    )

    clean_prompt = agent_prompt.replace('"', '\\"').replace("\n", " ")
    # PLANNER qadami: agent sessiyasi bitta bo'lgani uchun reja agent ichida
    # sodir bo'ladi, lekin foydalanuvchiga haqiqiy ma'lumot ko'rsatamiz:
    # rol, vazifa va ruxsat etilgan toollar (placeholder emas).
    plan_summary = (
        f"Rol: {role_text.splitlines()[0][:100] if role_text else '(rol fayli yo\'q)'}\n"
        f"Vazifa: {task_goal[:160]}\n"
        f"Toollar: {', '.join(allowed) or 'yo\'q'}\n"
        f"Dvigatel: {engine_meta.get('name', chosen_engine)} ({engine_meta.get('model', 'default')})"
    )
    await notify("planner", "working", out=plan_summary)

    engine_label = engine_meta.get("name", chosen_engine)
    # 2026-12-23 (17-model benchmark): vizual ball har urinishda o'sdi (3->4, 2->3,
    # 5->6) lekin 2 urinishda 7 ga yetmadi (sport mashina 4, villa 3, velosiped 6).
    # Shuning uchun doer urinishlari soni env orqali sozlanadi, standart 3.
    try:
        max_attempts = max(2, int(os.environ.get("CONDUIT_MAX_DOER_ATTEMPTS", "3")))
    except (TypeError, ValueError):
        max_attempts = 3
    result = None
    doer_started = time.time()
    review_enabled = visual_review.review_required(subagent)
    review_record: Optional[Dict[str, Any]] = None
    review_prompt = agent_prompt
    for attempt in range(1, max_attempts + 1):
        await notify("doer", "working", out=f"{engine_label} agent ishga tushdi (urinish {attempt}/{max_attempts})")
        res = await run_cli_subprocess(task_id, subagent, review_prompt, engine_key, ws_broadcast, stream_json=True)

        if res.get("heartbeat_timeout") and attempt < max_attempts:
            database.add_log(task_id, subagent, "WARN", f"{engine_label} qotdi, yangi jarayon bilan qayta urinilmoqda ({attempt}/{max_attempts})")
            continue
        result = res
        # 92.4: vizual tanqid halqasi — doer natijasi ko'riladi; ball past bo'lsa
        # nuqsonlar ro'yxati bilan bitta qayta urinish (attempt < max_attempts).
        if review_enabled and res.get("success") and not res.get("is_blocked"):
            image_path = visual_review.pick_image(workspace_manager.get_task_workspace(subagent, task_id))
            if image_path:
                await notify("checker", "working", out=f"Vizual tanqid: {os.path.basename(image_path)}")
                review_record = await asyncio.to_thread(visual_review.review, image_path, task_goal)
                _write_visual_review(subagent, task_id, review_record)
                database.add_log(task_id, subagent, "INFO", f"Vizual tanqid: {visual_review.describe(review_record)}")
                score = review_record.get("score")
                if (isinstance(score, (int, float)) and score < visual_review.min_score()
                        and attempt < max_attempts):
                    review_prompt = agent_prompt + visual_review.build_retry_note(review_record)
                    database.add_log(
                        task_id, subagent, "WARN",
                        f"Vizual ball {score} < {visual_review.min_score():g} — nuqsonlar bilan qayta urinish ({attempt + 1}/{max_attempts})",
                    )
                    continue
        break

    if result is None:
        result = {"success": False, "is_blocked": True, "error": "agy qotdi (heartbeat timeout)", "output": ""}

    # stream-json rejada yakuniy matn result hodisasidan keladi (to'liq javob).
    out_text = result.get("final_text") or result.get("output", "") or ""
    # Ilgari bu yerda step_durations.get("doer", 0.0) turardi va u haqiqiy
    # o'lchangan vaqtni 0.0 bilan almashtirardi — UI 3 daqiqalik ishni
    # "0s" deb ko'rsatardi. Endi urinishlar (retry) bilan birga o'lchanadi.
    dur_doer = round(time.time() - doer_started, 2)

    # DOER qadamiga agentning HAQIQIQIY chiqishini yozamiz — oldin bu yerda
    # faqat "agy agent ishga tushdi" placeholderi qolardi va UI juda sodda
    # ko'rinar edi. To'liq matn evidence faylga ham saqlanadi.
    if out_text.strip():
        ev_dir = os.path.join(ws_dir, "evidence")
        os.makedirs(ev_dir, exist_ok=True)
        ev_path = os.path.join(ev_dir, f"{task_id}_agent_output.txt")
        try:
            with open(ev_path, "w", encoding="utf-8") as fh:
                fh.write(out_text)
        except OSError as exc:
            database.add_log(task_id, subagent, "WARN", f"Agent chiqishi faylga yozilmadi: {exc}")
        doer_summary = out_text.strip()
        if len(doer_summary) > 1200:
            doer_summary = doer_summary[:1200] + f"\n... (to'liq matn: workspaces/{subagent}/evidence/{task_id}_agent_output.txt)"
        await notify("doer", "PASS" if result.get("success") else "FAIL", out=doer_summary, dur=dur_doer)

    if result.get("is_blocked") or result.get("returncode", 0) != 0:
        err = result.get("error") or f"CLI xato kodi {result.get('returncode')}"
        database.add_log(task_id, subagent, "ERROR", f"VAZIFA BLOKLANDI: {err}")
        await notify("checker", "BLOCKED", evidence=err, dur=0.0)
        database.update_task_step(task_id, "completed", "BLOCKED", evidence=err, step_durations=step_durations, total_duration=round(time.time() - start, 2))
        if ws_broadcast:
            await ws_broadcast({"type": "task_completed", "task_id": task_id, "status": "BLOCKED", "evidence": err, "step_durations": step_durations, "total_duration": round(time.time() - start, 2)})
        return {"status": "BLOCKED", "evidence": err, "usage": result.get("usage")}

    # VERDICT'ni qat'iy o'qish: artefakt talab qiladigan agentlar JSON
    # manifest yozishi shart (backend/verdict.py), aks holda PASS qabul qilinmaydi.
    try:
        require_manifest = bool(agent_rubric.load(subagent).get("require_manifest", True))
    except agent_rubric.RubricError as exc:
        database.add_log(task_id, subagent, "ERROR", f"rubric.json noto'g'ri: {exc}")
        require_manifest = True
    parsed = verdict.parse(out_text, require_manifest=require_manifest)
    verdict_word = parsed.status
    verdict_detail = parsed.reason or ""

    if verdict_word == "PASS":
        # Agentning "PASS" so'zi hukm emas: dalillar `out_text` ichida
        # baholanadi. `verdict_detail` ni claim sifatida berish darvozani
        # noto'g'ri FAIL qilardi (u "PASS" so'zi bilan boshlanmaydi).
        gate = evidence_gate.finalize_task(
            task_id, "PASS", out_text, task_goal,
            workspace_manager.get_agent_workspace(subagent),
        )
        final_status = gate["status"]
        evidence = gate["evidence"]
        await notify("checker", final_status, out=evidence, evidence=evidence, dur=0.0)
        database.update_task_step(task_id, "completed", final_status, evidence=evidence, step_durations=step_durations, total_duration=round(time.time() - start, 2))
        if ws_broadcast:
            await ws_broadcast({"type": "task_completed", "task_id": task_id, "status": final_status, "evidence": evidence, "step_durations": step_durations, "total_duration": round(time.time() - start, 2)})
        return {"status": final_status, "evidence": evidence, "usage": result.get("usage")}

    # FAIL — agentning o'z sababiga ishonch, lekin bo'sh bo'lsa umumiy sabab.
    fail_status = "NEEDS_INSPECTION" if verdict_word == "NEEDS_INSPECTION" else "FAIL"
    fail_reason = verdict_detail.strip()[:300] or "Agent o'zi FAIL deb qaror qildi."
    if _visual_evidence_mismatch(subagent, task_goal):
        fail_status = "BLOCKED"
        fail_reason = (
            "BLOCKED: bu agent faqat vizual dalil (PNG skrinshot/render) qabul qiladi, "
            "vazifa esa vizual emas. Qayta urinish befoyda."
        )
    database.add_log(task_id, subagent, "WARN", f"Agent {fail_status} qaytardi: {fail_reason}")
    await notify("checker", fail_status, evidence=fail_reason, dur=0.0)
    database.update_task_step(task_id, "completed", fail_status, evidence=fail_reason, step_durations=step_durations, total_duration=round(time.time() - start, 2))
    if ws_broadcast:
        await ws_broadcast({"type": "task_completed", "task_id": task_id, "status": fail_status, "evidence": fail_reason, "step_durations": step_durations, "total_duration": round(time.time() - start, 2)})
    return {"status": fail_status, "evidence": fail_reason, "usage": result.get("usage")}


async def _run_agent_loop_inner(
    task_id: str,
    subagent: str,
    task_goal: str,
    engine_key: str = None,
    ws_broadcast: Optional[Callable] = None
) -> Dict[str, Any]:
    """
    Subagentning 3 bosqichli CLI tsikli:
    1. PLANNER: role.md va inner.md (REJA bo'limi) dan ko'rsatma yig'ib reja tuzadi.
    2. DOER: inner.md (BAJARISH) va ruxsat berilgan toollar (tools.py) orqali amallarni bajaradi.
    3. CHECKER: inner.md (TEKSHIRISH), tools.py check_goal va skrinshot dalilini tekshiradi.
    Eng ko'pi 3 marta qayta urinish.
    """
    start_total_time = time.time()
    step_durations: Dict[str, float] = {}
    try:
        evidence_gate.mark_task_start(
            task_id, workspace_manager.get_agent_workspace(subagent)
        )
    except (OSError, ValueError) as exc:
        LOGGER.warning("Dalil boshlanish belgisi yozilmadi: %s", exc)

    # Rol-agentlar (inst_* emas) endi HAQIQIY agent siklida ishlaydi: agy o'zi
    # reja qiladi, tool'ni o'zi bajaradi, o'zi tekshiradi. Shablon doer/checker
    # faqat inst_* instrument agentlari uchun qoldirildi.
    if not subagent.startswith("inst_"):
        return await run_real_agent_loop(
            task_id, subagent, task_goal, engine_key, ws_broadcast, start_total_time
        )

    async def notify(step: str, status: str, out: str = None, screenshot_url: str = None, evidence: str = None, dur: Optional[float] = None):
        if dur is not None:
            step_durations[step] = dur
        curr_total = round(time.time() - start_total_time, 2)
        database.update_task_step(
            task_id, step, status, 
            output=out, screenshot_url=screenshot_url, evidence=evidence,
            step_durations=step_durations, total_duration=curr_total
        )
        if ws_broadcast:
            await ws_broadcast({
                "type": "task_update",
                "task_id": task_id,
                "data": {
                    "current_step": step,
                    "status": status,
                    "output": out,
                    "screenshot_url": screenshot_url,
                    "evidence": evidence,
                    "step_durations": dict(step_durations),
                    "total_duration": curr_total
                }
            })

    allowed_tools = security_guard.get_allowed_tools(subagent)
    tools_hint = " ".join([f"`python tools.py {t}`" for t in sorted(allowed_tools)])

    previous_failure = ""
    blocked_reason: Optional[str] = None

    for attempt in range(1, MAX_ARTIFACT_ATTEMPTS + 1):
        retry_note = ""
        if previous_failure:
            retry_note = (
                f"\nOldingi urinish FAIL sababi: {previous_failure}\n"
                "Bu sababni bartaraf et; eski dalilni qayta ishlatma.\n"
            )
            database.add_log(
                task_id, subagent, "WARN",
                f"Qayta urinish {attempt}/{MAX_ARTIFACT_ATTEMPTS}: oldingi FAIL sababi: {previous_failure}",
            )
        # 1. PLANNER
        await notify("planner", "working")
        t_planner_start = time.time()
        # Instrument agentlari LLM rejasiz ishlaydi: prompt o'zi to'g'ridan-to'g'ri
        # asbob ko'rsatmasi (masalan, rasm tavsifi yoki URL). Bu ularni agy
        # stall'lariga bog'liq emas qiladi va bir necha baravar tezlashtiradi.
        if subagent.startswith("inst_"):
            plan_res = {
                "success": True,
                "output": f"Instrument agent: LLM rejasiz to'g'ridan-to'g'ri bajarish. Ko'rsatma: {task_goal[:120]}{retry_note}",
                "returncode": 0,
            }
            dur_planner = 0.0
        else:
            # Learned user-style context: language, tone, past similar exchanges.
            try:
                style_context = user_memory.build_style_context(task_goal)
            except Exception as exc:
                LOGGER.error("Planner uslub konteksti olinmadi: %s: %s", type(exc).__name__, exc)
                style_context = ""
            planner_prompt = (
                f"Vazifa: {task_goal}\n"
                + (f"{style_context}\n" if style_context else "")
                + (f"{retry_note}\n" if retry_note else "")
                + f"Sen {subagent} subagentining Planner qismisan.\n"
                f"Ruxsat etilgan toollar: {tools_hint}\n"
                f"Doer uchun qisqa va aniq harakatlar rejasini tuz. Qaysi tools.py buyrug'i ishlatilishini ko'rsat."
            )
            plan_res = await run_cli_subprocess(task_id, subagent, planner_prompt, engine_key, ws_broadcast)
            dur_planner = round(time.time() - t_planner_start, 2)
        
        # Model xatosi (429/tanilmadi) tekshiruvi:
        if plan_res.get("is_blocked"):
            block_reason = plan_res.get("error", "Model xatosi (429/tanilmadi) tufayli bloklandi.")
            database.add_log(task_id, subagent, "ERROR", f"VAZIFA BLOKLANDI: {block_reason}")
            await notify("planner", "BLOCKED", out=plan_res.get("output"), evidence=block_reason, dur=dur_planner)
            database.update_task_step(task_id, "completed", "BLOCKED", evidence=block_reason, step_durations=step_durations, total_duration=round(time.time() - start_total_time, 2))
            if ws_broadcast:
                await ws_broadcast({"type": "task_completed", "task_id": task_id, "status": "BLOCKED", "evidence": block_reason, "step_durations": step_durations, "total_duration": round(time.time() - start_total_time, 2)})
            return {"status": "BLOCKED", "evidence": block_reason}

        plan_text = plan_res.get("output", "").strip() or "1. tools.py screenshot orqali sahifa skrinshotini ol\n2. check_goal orqali tekshir"
        await notify("planner", "PASS", out=plan_text, dur=dur_planner)

        # 2. DOER
        await notify("doer", "working")
        t_doer_start = time.time()
        import tools

        # Every branch below may or may not produce a visual artefact, so these
        # are pre-declared to keep the checker block total.
        shot_res: Dict[str, Any] = {}
        screenshot_path = ""
        preview_url = ""
        target_url = ""
        doer_out_summary = ""
        # `inst_*` tarmog'i to'ldiradi; checker shu orqali doer natijasini
        # ko'radi va instrument FAIL bo'lsa PASS bera olmaydi.
        inst_doer_ok: Optional[bool] = None
        doer_failure = ""

        if is_website_goal(task_goal):
            # Haqiqiy sayt generatori: talab bo'yicha HTML/CSS/JS yoziladi,
            # ilova ichida ko'rish uchun nusxa static/sites/ ga tushadi va
            # birinchi ekran skrinshot qilinadi (Google skrinshoti emas).
            database.add_log(task_id, subagent, "INFO", "Doer sayt generatori bilan haqiqiy sayt yaratmoqda...")
            site_res = await asyncio.to_thread(tools.tool_build_site, task_goal)
            screenshot_path = site_res.get("screenshot_path", "")
            preview_url = site_res.get("web_preview_url", "") or site_res.get("published_url", "")
            target_url = site_res.get("published_url") or site_res.get("index_path") or "site://index.html"
            dur_doer = round(time.time() - t_doer_start, 2)
            if site_res.get("success"):
                files = site_res.get("files") or []
                doer_out_summary = (
                    f"Amal: tools.py site_build\n"
                    f"Brend: {site_res.get('brand')} ({site_res.get('niche')})\n"
                    f"Fayllar: {', '.join(os.path.basename(f) for f in files)}\n"
                    f"index.html: {site_res.get('index_path')}\n"
                    f"Hajm: {site_res.get('bytes')}b\n"
                    f"Ko'rish: {site_res.get('published_url', '')}\nVaqt: {dur_doer}s"
                )
                await notify("doer", "PASS", out=doer_out_summary, screenshot_url=preview_url, dur=dur_doer)
            else:
                doer_out_summary = f"site_build xato: {site_res.get('error')}\nVaqt: {dur_doer}s"
                await notify("doer", "FAIL", out=doer_out_summary, dur=dur_doer)
        elif subagent == "sculptor" or (not subagent.startswith("inst_") and any(k in task_goal.lower() for k in ["blender", "3d", "model", "sculpt", "render", "mesh"])):
            from app_adapter import build_scene_script_from_goal, parse_visual_spec
            visual_spec = parse_visual_spec(task_goal)
            model_title = "nexus_3d_scene"
            bpy_code = build_scene_script_from_goal(task_goal)
            database.add_log(
                task_id, subagent, "INFO",
                f"Doer talab bo'yicha sahnani qurmoqda: shakllar={visual_spec['shapes']}, "
                f"ranglar={visual_spec['colors']}, soni={visual_spec['count']}",
            )
            shot_res = tools.tool_blender_headless(bpy_code, model_name=model_title)
            screenshot_path = shot_res.get("output_render", "")
            preview_url = shot_res.get("web_preview_url", "")
            target_url = f"blender://scene/{model_title}"
            dur_doer = round(time.time() - t_doer_start, 2)
            doer_out_summary = (
                f"Amal: tools.py blender_headless_exec {model_title}\n"
                f"Talab: shakllar={visual_spec['shapes']}, ranglar={visual_spec['colors']}, "
                f"soni={visual_spec['count']}, material={visual_spec['material']}, "
                f"matn={visual_spec['text'] or 'yoq'}\n"
                f"Render fayli: {screenshot_path}\nVaqt: {dur_doer}s"
            )
            await notify("doer", "PASS", out=doer_out_summary, screenshot_url=preview_url, dur=dur_doer)
        elif subagent in ["animator", "editor", "painter"]:
            # Real instrument per role instead of a generic script:
            #   painter  -> gen_image  (PIL procedural PNG)
            #   editor   -> video_render (FFmpeg MP4)
            #   animator -> anim_render (keyframes -> GIF/MP4)
            from app_adapter import render_fallback_3d_scene, STATIC_SCREENSHOTS
            preview_png = os.path.join(STATIC_SCREENSHOTS, f"{subagent}_preview.png")
            preview_url = f"/static/screenshots/{subagent}_preview.png"
            target_url = f"app://{subagent}"
            role_ok = False
            if subagent == "painter":
                # O'lcham vazifa matnidan olinadi — avval 512x512 qattiq
                # kodlangan edi va "800x600" so'rovi e'tiborsiz qolardi.
                from app_adapter import parse_image_size

                w_p, h_p = parse_image_size(task_goal)
                database.add_log(
                    task_id, subagent, "INFO",
                    f"Doer gen_image bilan rasm yaratmoqda ({w_p}x{h_p})...",
                )
                art = tools.tool_gen_image(task_goal, w_p, h_p)
                role_ok = bool(art.get("success"))
                if art.get("success"):
                    shutil.copyfile(art["image_path"], preview_png)
                    doer_out_summary = f"Amal: tools.py gen_image\nRasm: {art['image_path']}\nHajm: {art['bytes']}b"
                else:
                    doer_out_summary = f"gen_image xato: {art.get('error')}"
            elif subagent == "editor":
                database.add_log(task_id, subagent, "INFO", "Doer video_render bilan haqiqiy kliplardan MP4 yaratmoqda...")
                clips = tools.extract_media_paths(task_goal)
                vid = tools.tool_video_render(task_goal, 0.0, inputs=clips)
                role_ok = bool(vid.get("success"))
                if vid.get("success"):
                    preview_from_video = vid.get("web_preview_url")
                    if preview_from_video:
                        src = os.path.join(tools.get_static_screenshots_dir(), "editor_preview.png")
                        if os.path.exists(src):
                            shutil.copyfile(src, preview_png)
                    doer_out_summary = (
                        f"Amal: tools.py video_render (haqiqiy montaj)\n"
                        f"Kirish kliplari: {', '.join(vid['inputs'])}\n"
                        f"Video: {vid['video_path']}\n"
                        f"O'lcham: {vid.get('width')}x{vid.get('height')}, kadrlar: {vid['frames']} @ {vid['fps']}fps\n"
                        f"Davomiylik: {vid.get('validation', {}).get('duration')}s, ovoz: "
                        f"{'bor' if vid.get('validation', {}).get('has_audio') else 'yo‘q'}\n"
                        f"Hajm: {vid['bytes']}b"
                    )
                else:
                    doer_out_summary = f"video_render xato: {vid.get('error')}"
            else:  # animator
                database.add_log(task_id, subagent, "INFO", "Doer anim_render bilan animatsiya yaratmoqda...")
                anim = tools.tool_anim_render("", 2.0)
                role_ok = bool(anim.get("success"))
                if anim.get("success"):
                    doer_out_summary = f"Amal: tools.py anim_render\nAnimatsiya: {anim['animation_path']}\nKadrlar: {anim['frames']}\nHajm: {anim['bytes']}b"
                else:
                    doer_out_summary = f"anim_render xato: {anim.get('error')}"

            # Rolga xos skript ham ishga tushiramiz (ikkinchi dalil sifatida).
            script_title = f"{subagent}_action.py"
            py_code = build_role_script(subagent, task_goal)
            script_res = tools.tool_run_script(subagent, script_title, py_code)
            if not script_res.get("success"):
                database.add_log(
                    task_id, subagent, "ERROR",
                    f"Script bajarilmadi: {(script_res.get('stderr') or script_res.get('error') or '')[:200]}",
                )

            if not os.path.exists(preview_png):
                render_fallback_3d_scene(f"{subagent}_output", preview_png, shape_type="cube")
            latest_dest = os.path.join(STATIC_SCREENSHOTS, "latest.png")
            shutil.copyfile(preview_png, latest_dest)
            screenshot_path = preview_png
            dur_doer = round(time.time() - t_doer_start, 2)
            doer_out_summary = f"{doer_out_summary}\nScript: {script_title} ({'OK' if script_res.get('success') else 'xato'})\nVaqt: {dur_doer}s"
            await notify("doer", "PASS" if role_ok else "FAIL", out=doer_out_summary, screenshot_url=preview_url, dur=dur_doer)
        elif subagent.startswith("inst_"):
            # Instrument yordamchi agentlari: har biri o'z dvigatelini
            # to'g'ridan-to'g'ri ishlatadi (butun ilova emas, faqat zarur qatlam).
            inst = subagent
            inst_ok = False
            if inst == "inst_blender":
                # Shakl vazifa matnidan olinadi. Avval faqat sfera/kub bor edi va
                # sfera uchun `primitive_sphere_add(size=...)` yozilardi — bunday
                # operator Blender'da yo'q (`primitive_uv_sphere_add` kerak),
                # natijada demo "blender_headless_exec xato" bilan FAIL bo'lardi.
                goal_l = task_goal.lower()
                shape_map = (
                    (("sfera", "sphere", "шар"), "sphere", "primitive_uv_sphere_add(radius=1.0)"),
                    (("silindr", "cylinder", "цилиндр"), "cylinder", "primitive_cylinder_add(radius=0.8, depth=2.0)"),
                    (("konus", "cone", "конус"), "cone", "primitive_cone_add(radius1=1.0, depth=2.0)"),
                    (("torus", "halqa", "ring", "бублик"), "torus", "primitive_torus_add(major_radius=1.0, minor_radius=0.25)"),
                    (("tekislik", "plane", "плоскость"), "plane", "primitive_plane_add(size=2.0)"),
                )
                model_type, op_call = "cube", "primitive_cube_add(size=2.0)"
                for keywords, kind, call in shape_map:
                    if any(word in goal_l for word in keywords):
                        model_type, op_call = kind, call
                        break
                model_title = f"{model_type}_3d_model"
                model_glb = os.path.join(tools._agent_out_dir(inst), f"{model_title}.glb")
                bpy_code = (
                    f"import bpy\n"
                    f"bpy.ops.object.select_all(action='SELECT')\n"
                    f"bpy.ops.object.delete(use_global=False)\n"
                    f"bpy.ops.mesh.{op_call}\n"
                    f"bpy.context.object.name = '{model_title}'\n"
                    f"bpy.ops.export_scene.gltf(filepath={model_glb!r}, export_format='GLB')\n"
                )
                database.add_log(task_id, inst, "INFO", f"Doer blender_headless_exec bilan headless render qilmoqda ({model_type})...")
                shot_res = await asyncio.to_thread(
                    tools.tool_blender_headless, bpy_code, model_name=model_title, agent_id=inst
                )
                screenshot_path = shot_res.get("output_render", "") or ""
                preview_url = shot_res.get("web_preview_url", "") or ""
                inst_ok = bool(shot_res.get("success"))
                if inst_ok:
                    doer_out_summary = f"Amal: tools.py blender_headless_exec {model_title}\nRender: {screenshot_path}"
                else:
                    fail_reason = shot_res.get("error") or "sabab noma'lum"
                    doer_out_summary = f"blender_headless_exec xato: {fail_reason}"
            elif inst == "inst_video":
                database.add_log(task_id, inst, "INFO", "Doer video_render bilan haqiqiy kliplardan MP4 yaratmoqda...")
                clips = tools.extract_media_paths(task_goal)
                vid = await asyncio.to_thread(
                    tools.tool_video_render,
                    task_goal, 0.0, output_path=os.path.join(tools._agent_out_dir(inst), "render.mp4"),
                    inputs=clips,
                )
                inst_ok = bool(vid.get("success"))
                if inst_ok:
                    doer_out_summary = (
                        f"Amal: tools.py video_render\nVideo: {vid['video_path']}\n"
                        f"O'lcham: {vid.get('width')}x{vid.get('height')}, kadrlar: {vid['frames']} @ {vid['fps']}fps\n"
                        f"Davomiylik: {vid.get('validation', {}).get('duration')}s, ovoz: "
                        f"{'bor' if vid.get('validation', {}).get('has_audio') else 'yo‘q'}"
                    )
                else:
                    doer_out_summary = f"video_render xato: {vid.get('error')}"
            elif inst == "inst_image":
                # O'lcham vazifa matnidan olinadi ("640x480 png yarat"); avval
                # bu yerda 512x512 qattiq kodlangan edi va so'ralgan o'lcham
                # butunlay yo'qolar, agent esa baribir PASS olardi.
                from app_adapter import parse_image_size

                width_, height_ = parse_image_size(task_goal)
                database.add_log(
                    task_id, inst, "INFO",
                    f"Doer gen_image bilan rasm yaratmoqda ({width_}x{height_})...",
                )
                art = await asyncio.to_thread(tools.tool_gen_image, task_goal, width_, height_, agent_id=inst)
                inst_ok = bool(art.get("success"))
                if inst_ok:
                    doer_out_summary = (
                        f"Amal: tools.py gen_image\nRasm: {art['image_path']}\n"
                        f"O'lcham: {width_}x{height_}\nHajm: {art['bytes']}b"
                    )
                else:
                    doer_out_summary = f"gen_image xato: {art.get('error')}"
            elif inst == "inst_web":
                import re as _re
                url_m = _re.search(r"https?://\S+", task_goal)
                if url_m:
                    target_url = url_m.group(0).rstrip(".,;)")
                    goal_lower = task_goal.lower()
                    # Vazifa "skrinshot ol" degan bo'lsa, holat tekshiruvi
                    # (interact_web) yetarli emas — fayl yaratilishi shart.
                    # Avval har doim interact_web chaqirilib, skrinshot
                    # so'ralgan vazifa ham PASS olardi: talab bajarilmagan.
                    wants_shot = _goal_wants_screenshot(goal_lower)
                    if wants_shot:
                        database.add_log(task_id, inst, "INFO", f"Doer screenshot bilan kadr olmoqda: {target_url}")
                        out_dir = tools._agent_out_dir(inst)
                        os.makedirs(out_dir, exist_ok=True)
                        shot_file = os.path.join(
                            out_dir, f"screenshot_{int(time.time() * 1000)}.png"
                        )
                        shot = await asyncio.to_thread(tools.tool_screenshot, target_url, shot_file)
                        inst_ok = bool(shot.get("success"))
                        if inst_ok:
                            doer_out_summary = (
                                f"Amal: tools.py screenshot\nURL: {target_url}\n"
                                f"Fayl: {shot.get('screenshot_path')}\n"
                                f"Hajm: {shot.get('bytes')}b"
                            )
                            preview_url = shot.get("web_preview_url") or preview_url
                        else:
                            doer_out_summary = (
                                f"Amal: tools.py screenshot xato: {shot.get('error')}"
                            )
                    else:
                        database.add_log(task_id, inst, "INFO", f"Doer interact_web bilan sahifani ochmoqda: {target_url}")
                        # Skrinshot faqat "skrinshot ol" deyilganda emas, har
                        # qanday inst_web tekshiruvida ham dalil bo'lishi shart:
                        # aks holda gate "haqiqiy skrinshot topilmadi" deb
                        # haqli ravishda NEEDS_INSPECTION beradi.
                        out_dir = tools._agent_out_dir(inst)
                        os.makedirs(out_dir, exist_ok=True)
                        shot_file = os.path.join(
                            out_dir, f"screenshot_{int(time.time() * 1000)}.png"
                        )
                        shot = await asyncio.to_thread(tools.tool_screenshot, target_url, shot_file)
                        shot_ok = bool(shot.get("success"))
                        page = await asyncio.to_thread(tools.tool_interact_web, target_url)
                        page_ok = bool(page.get("success"))
                        inst_ok = shot_ok and page_ok
                        doer_out_summary = (
                            f"Amal: tools.py screenshot\nURL: {target_url}\n"
                            f"Fayl: {shot.get('screenshot_path')}\n"
                            f"Hajm: {shot.get('bytes')}b\n"
                            f"Amal: tools.py interact_web\n"
                            f"Konsol xatolari: {len(page.get('console_errors') or [])}\n"
                            f"Tarmoq xatolari: {len(page.get('network_failures') or [])}\n"
                            f"Toza: {page.get('is_clean')}"
                        )
                        if shot.get("web_preview_url"):
                            preview_url = shot["web_preview_url"]
                        errs = page.get("console_errors") or []
                        fails = page.get("network_failures") or []
                        if errs:
                            doer_out_summary += "\n  " + "; ".join(str(e)[:80] for e in errs[:3])
                        if fails:
                            doer_out_summary += "\n  " + "; ".join(str(f)[:80] for f in fails[:3])
                else:
                    database.add_log(task_id, inst, "INFO", f"Doer web_search bilan qidirmoqda: {task_goal[:60]}")
                    sr = await asyncio.to_thread(tools.tool_web_search, task_goal, 5)
                    inst_ok = bool(sr.get("success"))
                    if inst_ok:
                        lines = "\n".join(
                            f"- {r['title'][:70]}: {r['url'][:90]}"
                            + (f"\n  {r.get('snippet', '')[:120]}" if r.get("snippet") else "")
                            for r in sr["results"]
                        )
                        doer_out_summary = (
                            f"Amal: tools.py web_search '{task_goal[:60]}'\n"
                            f"Manba: {sr.get('source', 'veb')}\nNatijalar:\n{lines}"
                        )
                    else:
                        doer_out_summary = f"web_search xato: {sr.get('error')}"
            elif inst == "inst_figma":
                database.add_log(task_id, inst, "INFO", "Doer HTML/CSS dizayn mockupini yaratmoqda...")
                fig = await asyncio.to_thread(
                    tools.tool_figma_sync, requirement=task_goal, mode="local", agent_id="inst_figma"
                )
                inst_ok = bool(fig.get("success")) and bool(fig.get("preview_ok"))
                if inst_ok:
                    try:
                        from app_adapter import STATIC_SCREENSHOTS
                        fig_ws = workspace_manager.get_agent_workspace("inst_figma")
                        preview_png = os.path.join(fig_ws, "inst_figma_preview.png")
                        src_preview = fig.get("preview_path") or ""
                        if not src_preview or not os.path.isfile(src_preview):
                            raise RuntimeError("Preview PNG topilmadi")
                        shutil.copyfile(src_preview, preview_png)
                        os.makedirs(STATIC_SCREENSHOTS, exist_ok=True)
                        shutil.copyfile(preview_png, os.path.join(STATIC_SCREENSHOTS, "inst_figma_preview.png"))
                        screenshot_path = preview_png
                        preview_url = "/static/screenshots/inst_figma_preview.png"
                        target_url = fig.get("html_path") or "about:blank"
                    except Exception as exc:
                        inst_ok = False
                        database.add_log(task_id, inst, "ERROR", f"Figma preview nusxalanmadi: {exc}")
                        fig = {**fig, "error": f"Preview nusxalanmadi: {exc}"}
                fig_status = fig.get("status") or ("ok" if inst_ok else "xato")
                fig_error = str(fig.get("error") or "").strip()
                fig_kind = "HTML/CSS mockup + PNG 1600x1000" if fig.get("mockup_render_ok") else "lokal SVG/JSON dizayn"
                doer_out_summary = (
                    f"Amal: tools.py figma_sync ({fig_kind})\n"
                    f"Holat: {fig_status}\n"
                    f"Ekran: {fig.get('screen') or '-'} | Grid: {fig.get('grid_columns') or '-'} ustun\n"
                    f"Mockup: {fig.get('mockup_path') or '-'}\n"
                    f"PNG: {fig.get('preview_path') or '-'}\n"
                    f"Frames: {fig.get('frames')}, elementlar: {fig.get('elements')}\n"
                    f"SVG: {len(fig.get('svg_paths') or [])} ta\n"
                    f"Spec: {fig.get('spec_path')}\n"
                    f"Synced: false (Figma cloud'ga yuborilmagan)"
                )
                if not inst_ok and fig_error:
                    doer_out_summary = f"Amal: tools.py figma_sync xato: {fig_error}"

            dur_doer = round(time.time() - t_doer_start, 2)
            doer_out_summary = f"{doer_out_summary}\nVaqt: {dur_doer}s"
            await notify("doer", "PASS" if inst_ok else "FAIL", out=doer_out_summary, screenshot_url=preview_url, dur=dur_doer)
            # Checker ham doer natijasini bilishi kerak: aks holda instrument
            # tool FAIL bo'lsa ham (masalan "kirish video fayli kerak") vazifa
            # PASS bo'lib qolardi — bu soxta PASS edi.
            inst_doer_ok = inst_ok
            if not inst_ok:
                doer_failure = doer_out_summary
        elif subagent == "designer":
            database.add_log(task_id, subagent, "INFO", "Doer HTML/CSS dizayn mockupini yaratmoqda...")
            figma_res = tools.tool_figma_sync(requirement=task_goal, mode="local", agent_id="designer")
            from app_adapter import STATIC_SCREENSHOTS
            preview_png = os.path.join(STATIC_SCREENSHOTS, "designer_preview.png")
            design_res: Dict[str, Any] = {}
            if not figma_res.get("success"):
                # FIGMA_TOKEN bo'lmasa dizayn vazifasi baribir bajariladi:
                # talabdan dizayn tizimi va ko'rinadigan maket yaratiladi.
                # Ilgari bu holat har doim FAIL bo'lardi.
                database.add_log(
                    task_id, subagent, "INFO",
                    f"Figma mavjud emas ({figma_res.get('status') or 'xato'}) — sayt generatori bilan dizayn maketi yaratilmoqda...",
                )
                design_res = tools.tool_build_site(task_goal, agent_id=subagent)
            designer_ok = bool(figma_res.get("success")) or bool(design_res.get("success"))
            if designer_ok and not design_res:
                # Haqiqiy API natijasining qisqa vizual xulosasi (soxta Figma skrinshoti emas).
                try:
                    src_preview = figma_res.get("preview_path") or ""
                    if not src_preview or not os.path.isfile(src_preview):
                        raise RuntimeError("Preview PNG topilmadi")
                    os.makedirs(STATIC_SCREENSHOTS, exist_ok=True)
                    shutil.copyfile(src_preview, preview_png)
                    shutil.copyfile(preview_png, os.path.join(STATIC_SCREENSHOTS, "latest.png"))
                    screenshot_path = preview_png
                    preview_url = "/static/screenshots/designer_preview.png"
                    target_url = figma_res.get("html_path") or "about:blank"
                except Exception as exc:
                    designer_ok = False
                    database.add_log(task_id, subagent, "ERROR", f"Figma preview nusxalanmadi: {exc}")
                    figma_res = {**figma_res, "error": f"Preview nusxalanmadi: {exc}"}
            dur_doer = round(time.time() - t_doer_start, 2)
            if designer_ok:
                design_kind = ("HTML/CSS mockup" if figma_res.get("mockup_render_ok")
                               else "lokal SVG dizayn")
                doer_out_summary = (
                    f"Amal: figma_sync ({design_kind}) — {figma_res.get('spec_path')}\n"
                    f"Ekran: {figma_res.get('screen') or '-'} | Grid: {figma_res.get('grid_columns') or '-'} ustun\n"
                    f"Mockup: {figma_res.get('mockup_path') or '-'}\n"
                    f"PNG: {figma_res.get('preview_path') or '-'}\n"
                    f"Frames: {figma_res.get('frames')}, elementlar: {figma_res.get('elements')}\n"
                    f"SVG: {len(figma_res.get('svg_paths') or [])} ta\n"
                    f"Holat: synced: false (Figma cloud'ga yuborilmagan)\n"
                    f"Vaqt: {dur_doer}s"
                )
            elif design_res.get("success"):
                screenshot_path = design_res.get("screenshot_path", "")
                preview_url = design_res.get("web_preview_url", "")
                target_url = design_res.get("published_url") or design_res.get("index_path", "")
                spec_path = next(
                    (f for f in design_res.get("files") or [] if f.endswith("design-spec.md")), ""
                )
                doer_out_summary = (
                    f"Amal: tools.py site_build (dizayn tizimi + maket)\n"
                    f"Brend: {design_res.get('brand')} | Bo'limlar: {', '.join(design_res.get('sections') or [])}\n"
                    f"index.html: {design_res.get('index_path')}\n"
                    f"Dizayn spec: {spec_path}\n"
                    f"Skrinshot: {screenshot_path}\n"
                    f"Manba: {target_url}\nVaqt: {dur_doer}s"
                )
            else:
                doer_out_summary = f"Figma olinmadi: {figma_res.get('error') or figma_res.get('status')} (Vaqt: {dur_doer}s)"
            await notify("doer", "PASS" if designer_ok else "FAIL", out=doer_out_summary,
                         screenshot_url=preview_url if designer_ok else None, dur=dur_doer)
        elif subagent == "inspector":
            # Inspector audits the running system, it must not open a web page.
            database.add_log(task_id, subagent, "INFO", "Doer tizim auditini bajaradi (health probe + log tekshiruvi)...")
            health = tools.tool_interact_web("http://127.0.0.1:8000/api/health")
            proc_res = tools.tool_run_process(
                f'"{PYTHON_EXE}" -m pytest tests -q --no-header -x'
            )
            stdout_tail = (proc_res.get("stdout") or "")[-600:]
            check_res = tools.tool_check_goal(
                task_goal,
                '{"health": "%s", "pytest_tail": "%s", "captured_at": %f}'
                % (
                    "ok" if health.get("success") else "fail",
                    stdout_tail.replace('"', "'").replace("\n", " "),
                    time.time(),
                ),
            )
            dur_doer = round(time.time() - t_doer_start, 2)
            doer_out_summary = (
                f"Amal: health_probe + pytest\nHealth: {health.get('success')}\n"
                f"Pytest: {stdout_tail.strip()[-180:]}\nVaqt: {dur_doer}s"
            )
            # success faqat "checker ishga tushdi" degani; haqiqiy natija verdict.
            passed = goal_check_passed(check_res) and bool(health.get("success"))
            await notify("doer", "PASS" if passed else "FAIL", out=doer_out_summary, dur=dur_doer)
        elif subagent == "sentinel":
            # Sentinel runs security probes against the target only.
            probe_target = None
            for w in task_goal.split():
                if w.startswith("http://") or w.startswith("https://"):
                    probe_target = w.strip(".,;)")
                    break
            if not probe_target:
                probe_target = "http://127.0.0.1:8000/api/health"
            database.add_log(task_id, subagent, "INFO", f"Doer xavfsizlik tekshiruvini bajaradi: {probe_target}")
            fetch_res = tools.tool_interact_web(probe_target)
            secrets_res = tools.tool_run_script(
                "sentinel",
                "secrets_scan.py",
                "import re,glob,os\n"
                "pat=re.compile(r'(AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{24,}|ghp_[A-Za-z0-9]{20,})')\n"
                "hits=[]\n"
                "for f in glob.glob('**/*.py',recursive=True)[:400]:\n"
                "    try: t=open(f,encoding='utf-8',errors='ignore').read()\n"
                "    except Exception: continue\n"
                "    if pat.search(t): hits.append(f)\n"
                "print('LEAKS:', hits or 'NONE')\n",
            )
            dur_doer = round(time.time() - t_doer_start, 2)
            doer_out_summary = (
                f"Amal: security probe {probe_target}\n"
                f"HTTP: {fetch_res.get('success')}\n"
                f"Secrets: {(secrets_res.get('stdout') or 'NONE').strip()[:180]}\nVaqt: {dur_doer}s"
            )
            await notify("doer", "PASS" if fetch_res.get("success") else "FAIL", out=doer_out_summary, dur=dur_doer)
        elif subagent in ["notion", "slack"]:
            # These agents are integration stubs: report the missing credentials
            # instead of silently taking a Google screenshot.
            env_key = "NOTION_TOKEN" if subagent == "notion" else "SLACK_BOT_TOKEN"
            configured = bool(os.environ.get(env_key))
            database.add_log(
                task_id, subagent, "INFO",
                f"Doer integratsiya holatini tekshiradi ({env_key}: {'bor' if configured else 'yo\'q'})",
            )
            dur_doer = round(time.time() - t_doer_start, 2)
            if configured:
                # Real API call when a token exists.
                api_res = (
                    tools.tool_notion_api("search")
                    if subagent == "notion"
                    else tools.tool_slack_api("post", "", f"Conduit vazifa: {task_goal[:80]}")
                )
                doer_out_summary = (
                    f"Amal: tools.py {'notion_api' if subagent == 'notion' else 'slack_api'}\n"
                    f"API natija: {'OK' if api_res.get('success') else 'xato: ' + str(api_res.get('error', ''))[:120]}\n"
                    f"Vazifa: {task_goal[:120]}\nVaqt: {dur_doer}s"
                )
            else:
                doer_out_summary = (
                    f"Amal: integration probe\n{env_key}: not configured\n"
                    f"Vazifa: {task_goal[:120]}\nVaqt: {dur_doer}s"
                )
            await notify("doer", "PASS" if configured else "FAIL", out=doer_out_summary, dur=dur_doer)
        elif is_search_goal(task_goal):
            # Haqiqiy veb qidiruv: Google sahifasini skrinshot qilish o'rniga
            # sarlavha, havola va qisqa matn olinadi, so'ng birinchi natija
            # ochiladi (ko'rinadigan dalil uchun).
            database.add_log(task_id, subagent, "INFO", f"Doer web_search bilan qidirmoqda: {task_goal[:70]}")
            sr = tools.tool_web_search(task_goal, 6)
            dur_doer = round(time.time() - t_doer_start, 2)
            if sr.get("success"):
                results = sr.get("results") or []
                lines = "\n".join(
                    f"- {r.get('title', '')[:80]} | {r.get('url', '')[:110]}"
                    + (f"\n  {r['snippet'][:140]}" if r.get("snippet") else "")
                    for r in results[:5]
                )
                doer_out_summary = (
                    f"Amal: tools.py web_search '{task_goal[:60]}'\n"
                    f"Manba: {sr.get('source', 'veb')} | Natijalar: {len(results)}\n{lines}\nVaqt: {dur_doer}s"
                )
                first_url = results[0].get("url", "") if results else ""
                if first_url:
                    target_url = first_url
                    shot = tools.tool_screenshot(first_url)
                    screenshot_path = shot.get("screenshot_path", "")
                    preview_url = shot.get("web_preview_url", "")
                    if not shot.get("success"):
                        doer_out_summary += f"\nSkrinshot xato: {shot.get('error', '')[:120]}"
                await notify("doer", "PASS", out=doer_out_summary, screenshot_url=preview_url, dur=dur_doer)
            else:
                doer_out_summary = f"web_search xato: {sr.get('error')}\nVaqt: {dur_doer}s"
                await notify("doer", "FAIL", out=doer_out_summary, dur=dur_doer)
        else:
            target_url = None
            for w in task_goal.split():
                if w.startswith("http://") or w.startswith("https://"):
                    target_url = w
                    break

            if not target_url or "localhost:3000" in target_url or "127.0.0.1:3000" in target_url:
                import urllib.parse
                g_lower = task_goal.lower()
                if "google" in g_lower or "qidir" in g_lower or "search" in g_lower:
                    clean_q = task_goal.replace("Google'dan", "").replace("qidir", "").replace("skrinshot ol", "").strip()
                    target_url = f"https://www.google.com/search?q={urllib.parse.quote(clean_q or 'Conduit AI')}"
                elif "figma" in g_lower or "dizayn" in g_lower:
                    target_url = "https://www.figma.com"
                elif "github" in g_lower:
                    target_url = "https://github.com"
                else:
                    target_url = f"https://www.google.com/search?q={urllib.parse.quote(task_goal[:50])}"

            database.add_log(task_id, subagent, "INFO", f"Doer toollarni ishga tushirmoqda: python tools.py screenshot {target_url}")
            shot_res = tools.tool_screenshot(target_url)
            screenshot_path = shot_res.get("screenshot_path", "")
            preview_url = shot_res.get("web_preview_url", "")
            dur_doer = round(time.time() - t_doer_start, 2)
            doer_out_summary = f"Amal: tools.py screenshot {target_url}\nChiqish fayli: {screenshot_path}\nVaqt: {dur_doer}s"
            await notify("doer", "PASS", out=doer_out_summary, screenshot_url=preview_url, dur=dur_doer)

        # 3. CHECKER: Qat'iy mezonlar bilan tekshirish (False PASS oldini olish)
        await notify("checker", "working")
        t_checker_start = time.time()
        database.add_log(task_id, subagent, "INFO", f"Checker dalilni vazifa talablariga mosligini qat'iy tekshirmoqda...")
        
        verdict = "FAIL"
        fail_reason = ""

        # `inst_*` tarmog'i doer natijasini (inst_doer_ok) o'rnatadi. Doer
        # muvaffaqiyatsiz bo'lsa, checker ham PASS bera olmaydi.
        # (Qiymat doer tarmog'ida o'rnatiladi — bu yerda QAYTA None qilinmaydi.)

        # Not every subagent produces a screenshot: inspector/sentinel/notion/slack
        # work on the system itself. Only visual agents need an image artefact.
        needs_screenshot = (
            subagent not in REPORT_EVIDENCE_AGENTS
            and not subagent.startswith("inst_")
        ) or is_website_goal(task_goal)

        # Qoida 1: Engine xatosi yoki 429 tekshiruvi
        if plan_res.get("returncode", 0) != 0 or plan_res.get("is_blocked"):
            fail_reason = plan_res.get("error") or f"CLI dvigatel xato kodi ({plan_res.get('returncode')}) bilan tugadi."
        elif inst_doer_ok is False:
            # Instrument doer muvaffaqiyatsiz yakunlandi — checker PASS bera olmaydi.
            fail_reason = doer_failure.strip()[:400] or "Instrument tool muvaffaqiyatsiz yakunlandi."
        elif check_model_error(plan_res.get("output", "")):
            fail_reason = check_model_error(plan_res.get("output", ""))
        elif needs_screenshot and not (screenshot_path and os.path.exists(screenshot_path)):
            fail_reason = shot_res.get("error") or "Skrinshot fayli yaratilmadi yoki bo'sh."
        elif not needs_screenshot:
            # Non-visual agents are judged by their own check_goal verdict.
            non_visual_evidence = {
                "evidence": (doer_out_summary or "")[:1500],
                "captured_at": time.time(),
            }
            if screenshot_path:
                non_visual_evidence["screenshot"] = screenshot_path
            goal_check = await asyncio.to_thread(
                tools.tool_check_goal,
                task_goal, json.dumps(non_visual_evidence),
            )
            if goal_check_passed(goal_check):
                verdict = "PASS"
            else:
                # ESKI XATO: doer matni bor ekan, verdict FAIL bo'lsa ham PASS edi.
                issues = goal_check.get("issues") or goal_check.get("checks") or []
                fail_reason = " | ".join(str(x) for x in issues[:2]) or (
                    goal_check.get("error") or "check_goal talablari bajarilmadi."
                )
        # Qoida 3: Nishon tekshiruvi (hech qachon Conduit o'zi bo'lmasligi kerak)
        elif "localhost:3000" in (target_url or "") or "127.0.0.1:3000" in (target_url or ""):
            fail_reason = "Yolg'on dalil: Conduit dashboardi (localhost:3000) o'zini skrinshot qilish taqiqlangan."
        else:
            # Qoida 4: Vazifa va dalil mosligi
            is_matched, match_err = validate_evidence_against_goal(
                task_goal, subagent, f"target_url: {target_url}, screenshot: {screenshot_path}", screenshot_path
            )
            if not is_matched:
                fail_reason = match_err
            else:
                # Tools.py check_goal
                ev_summary = json.dumps({
                    "screenshot": screenshot_path,
                    "target_url": target_url,
                    "captured_at": time.time(),
                })
                goal_check = await asyncio.to_thread(tools.tool_check_goal, task_goal, ev_summary)
                if goal_check.get("verdict") == "PASS":
                    verdict = "PASS"
                else:
                    fail_reason = goal_check.get("error") or "check_goal talablari to'liq bajarilmadi."

        dur_checker = round(time.time() - t_checker_start, 2)
        total_time = round(time.time() - start_total_time, 2)

        if verdict == "PASS":
            gate_evidence: Dict[str, Any] = {
                "evidence": (doer_out_summary or "")[:1500],
                "screenshot": screenshot_path,
                "captured_at": time.time(),
            }
            if needs_screenshot:
                gate_evidence["target_url"] = target_url
            if shot_res.get("output_render"):
                gate_evidence["render"] = shot_res["output_render"]
            # 92.3 gate 3D vazifada ≥2 ko'rinish talab qiladi; blender wrapper
            # hero + three_quarter + side ni `views` da qaytaradi — ular gate'ga
            # uzatilmasa inst_blender har doim "valid 1" bilan yiqilardi (92.13).
            _views = [
                str(item.get("path")) for item in (shot_res.get("views") or [])
                if isinstance(item, dict) and item.get("path")
            ]
            if _views:
                gate_evidence["views"] = _views
            for model_key in ("model", "glb", "model_path", "output_model"):
                if shot_res.get(model_key):
                    gate_evidence["model"] = shot_res[model_key]
                    break
            artifacts = shot_res.get("model_artifacts") or []
            if "model" not in gate_evidence and artifacts:
                candidate = artifacts[0].get("path") if isinstance(artifacts[0], dict) else artifacts[0]
                if candidate:
                    gate_evidence["model"] = candidate
            gate = evidence_gate.finalize_task(
                task_id, "PASS", gate_evidence, task_goal,
                workspace_manager.get_agent_workspace(subagent),
            )
            final_status = gate["status"]
            evidence_str = gate["evidence"]
            await notify("checker", final_status, out=evidence_str, screenshot_url=preview_url, evidence=evidence_str, dur=dur_checker)
            database.update_task_step(
                task_id, "completed", final_status,
                screenshot_url=preview_url, evidence=evidence_str,
                step_durations=step_durations, total_duration=total_time
            )
            # Remember the exchange so future answers match the user's style.
            try:
                user_memory.update_response(task_id, evidence_str)
            except Exception as exc:
                # Xotira yangilanmasa vazifa natijasiga ta'sir qilmaydi, lekin jim yutilmaydi
                database.add_log(task_id, subagent, "WARNING", f"Xotira yangilanmadi: {type(exc).__name__}: {exc}")
            if ws_broadcast:
                await ws_broadcast({
                    "type": "task_completed",
                    "task_id": task_id,
                    "status": final_status,
                    "evidence": evidence_str,
                    "step_durations": step_durations,
                    "total_duration": total_time
                })
            return {"status": final_status, "evidence": evidence_str, "screenshot_url": preview_url, "step_durations": step_durations, "total_duration": total_time}
        else:
            evidence_str = f"FAIL (sabab: {fail_reason})"
            previous_failure = fail_reason
            database.add_log(
                task_id, subagent, "WARNING",
                f"Aylanish {attempt}/{MAX_ARTIFACT_ATTEMPTS} {evidence_str}. "
                + ("Qayta urinilmoqda..." if attempt < MAX_ARTIFACT_ATTEMPTS else "Qayta urinish tugadi."),
            )
            if _visual_evidence_mismatch(subagent, task_goal):
                blocked_reason = (
                    "vizual agent faqat PNG skrinshot/render dalilini qabul qiladi, "
                    "vazifada esa vizual natija yo'q — qayta urinish befoyda"
                )
                database.add_log(
                    task_id, subagent, "WARNING",
                    f"Erta to'xtatildi (BLOCKED): {blocked_reason}.",
                )
                break
            if attempt < MAX_ARTIFACT_ATTEMPTS:
                await asyncio.sleep(1)
                continue

    # 3 ta urinishdan keyin ham FAIL bo'lsa
    final_status = "BLOCKED" if blocked_reason else "FAIL"
    final_fail_evidence = (
        f"BLOCKED (sabab: {blocked_reason})" if blocked_reason
        else f"FAIL (sabab: {fail_reason})"
    )
    dur_checker = round(time.time() - t_checker_start, 2)
    total_time = round(time.time() - start_total_time, 2)
    database.add_log(task_id, subagent, "ERROR", f"Barcha urinishlar tugadi: {final_fail_evidence}")
    await notify("checker", final_status, evidence=final_fail_evidence, dur=dur_checker)
    database.update_task_step(
        task_id, "completed", final_status,
        evidence=final_fail_evidence,
        step_durations=step_durations, total_duration=total_time
    )
    try:
        user_memory.update_response(task_id, final_fail_evidence)
    except Exception as exc:
        database.add_log(task_id, subagent, "WARNING", f"Xotira (FAIL) yangilanmadi: {type(exc).__name__}: {exc}")
    if ws_broadcast:
        await ws_broadcast({
            "type": "task_completed", 
            "task_id": task_id, 
            "status": final_status, 
            "evidence": final_fail_evidence,
            "step_durations": step_durations,
            "total_duration": total_time
        })
    return {"status": final_status, "evidence": final_fail_evidence, "step_durations": step_durations, "total_duration": total_time}

run_cli_command = run_cli_subprocess


# --- Engine darajasidagi zaxira (kvota tugaganda boshqa CLI) -----------------
# Nima uchun: model zanjiri (`fallback_models`) bitta provayder ichida ishlaydi.
# OpenCode bepul kvotasi tugasa, zanjirdagi hamma model bir xil limitga uriladi
# va vazifa BLOCKED bo'lib qoladi (o'lchangan: bench 20261208T181548Z).
# Endi kvota/model xatosidan keyin BOSHQA engine (agy) bilan bir marta urinamiz.
_QUOTA_HINTS = (
    "kvota xatosi",
    "model xatosi",
    "free usage limit",
    "usage limit reached",
    "quota exceeded",
    "connect a provider",
)


def _is_engine_block(evidence: str) -> bool:
    text = (evidence or "").lower()
    return any(hint in text for hint in _QUOTA_HINTS)


# 69/B3: FAIL bo'lsa ham ba'zi hollarda sabab agent emas, muhit/engine:
# CLI topilmadi, kvota, 429, umumiy vaqt limiti. Bunday vazifani boshqa
# engine bilan qayta urinish mantiqiy (matn mazmunidagi FAIL qayta urinilmaydi).
_FAIL_RETRY_HINTS = (
    "cli xato kodi",
    "topilmadi",
    "kvota",
    "429",
    "model xatosi",
    "umumiy vaqt limiti",
)


def _should_retry_engine(status: str, evidence: str) -> bool:
    """Vazifani boshqa engine bilan qayta urinish kerakmi (69-bo'lim/B3)."""
    state = (status or "").upper()
    text = (evidence or "").lower()
    if state == "BLOCKED":
        return _is_engine_block(text)
    if state == "FAIL":
        return any(hint in text for hint in _FAIL_RETRY_HINTS)
    return False


# Zaxira engine'lar tartibi: avval mustaqil provayder (agy), keyin claude,
# keyin opencode variantlari. Faqat binary'si PATH'da borlari sinaladi.
_ENGINE_FALLBACK_ORDER = ("agy", "claude_code", "opencode_agent", "opencode")


def _fallback_candidates(cfg: dict, active: str) -> list:
    """Faol engine'dan boshqa, binary'si mavjud engine'lar (tartib bilan)."""
    engines = cfg.get("engines") or {}
    seen = {active}
    out: list = []
    for key in list(_ENGINE_FALLBACK_ORDER) + list(engines.keys()):
        if key in seen:
            continue
        meta = engines.get(key) or {}
        binary = meta.get("binary")
        if binary and shutil.which(binary):
            seen.add(key)
            out.append(key)
    return out


async def run_agent_loop(
    task_id: str,
    subagent: str,
    task_goal: str,
    engine_key: str = None,
    ws_broadcast: Optional[Callable] = None
) -> Dict[str, Any]:
    """`_run_agent_loop_inner` + engine darajasidagi zaxira zanjiri.

    Kvota/model xatosi yoki muhit sababli BLOCKED/FAIL bo'lsa, boshqa
    o'rnatilgan CLI engine'lar ketma-ket sinaladi (`agy` -> `claude_code` ->
    `opencode_agent` -> `opencode`). 69-bo'lim/B3: endi FAIL ham qayta
    uriniladi, agar sabab engine/muhit bo'lsa (CLI xato kodi, topilmadi,
    kvota, 429, vaqt limiti) — agentning mazmuniy FAIL'i qayta urinilmaydi.
    """
    result = await _run_agent_loop_inner(task_id, subagent, task_goal, engine_key, ws_broadcast)
    if not _should_retry_engine(result.get("status"), str(result.get("evidence") or "")):
        return result

    cfg = load_engine_config()
    active = (engine_key or cfg.get("active_engine") or "").strip().lower()
    candidates = _fallback_candidates(cfg, active)
    if not candidates:
        return result

    original_evidence = str(result.get("evidence") or "")
    for key in candidates:
        database.add_log(
            task_id,
            subagent,
            "WARN",
            f"Engine zaxirasi: {active or 'aniqlanmagan'} muhit/engine xatosi, "
            f"`{key}` bilan qayta urinish.",
        )
        retry = await _run_agent_loop_inner(task_id, subagent, task_goal, key, ws_broadcast)
        if not _should_retry_engine(retry.get("status"), str(retry.get("evidence") or "")):
            retry["engine_fallback"] = key
            record_engine_state(key, "ok")
            database.add_log(task_id, subagent, "INFO", f"Zaxira engine `{key}` vazifani yakunladi.")
            return retry
        retry_state = engine_state_from_error(str(retry.get("evidence") or ""))
        if retry_state:
            record_engine_state(key, retry_state, str(retry.get("evidence") or ""))
        database.add_log(
            task_id,
            subagent,
            "WARN",
            f"Zaxira engine `{key}` ham ishlamadi: {str(retry.get('evidence') or '')[:160]}",
        )

    # Hech biri ishlamadi: birinchi natijani saqlaymiz, lekin sinovlar izi qoladi.
    # Natijani nusxalab ishlaymiz: `_run_agent_loop_inner` qaytargan dict
    # chaqiruvchida qayta ishlatilishi mumkin, uni joyida o'zgartirmaymiz.
    result = dict(result)
    result["engine_fallbacks_tried"] = candidates
    result["evidence"] = f"{original_evidence} (zaxira engine'lar sinaldi: {', '.join(candidates)})"
    return result

