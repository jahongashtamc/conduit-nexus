"""Operator uchun LLM planner: skrinshot -> JSON amal (opencode CLI).

Nega alohida modul: `opencode` chaqiruvi, prompt va JSONL tahlili bitta joyda
turishi shart. `main.py` faqat `make_planner()` ni oladi — ikki xil chaqiruv
yo'li paydo bo'lmaydi.

Xavfsizlik: `--auto` hech qachon qo'shilmaydi (u agentga vosita ishlatish
huquqini beradi, planner esa faqat JSON qaytarishi kerak). Skrinshot faqat
sessiya papkasidan (`workspaces/operator/<session>/`) olinadi.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import time
from typing import Any, Callable, Dict, List, Optional

import ui_operator

LOGGER = logging.getLogger("conduit.operator_planner")

DEFAULT_ENGINE = "opencode"
# Planner MAJBURIY vision model bo'lishi kerak: `opencode/big-pickle` rasmni
# ko'rmaydi (o'lchandi: "this model does not support image input").
VISION_MODEL = "opencode/nemotron-3.5-super-vl-free"
DEFAULT_MODEL = VISION_MODEL
FALLBACK_MODEL = "opencode/deepseek-v4.1-flash-free"
MAX_HISTORY = 6
MAX_TIMEOUT = 300
#: Repo `opencode.json` dagi qat'iy JSON-only custom agent.
PLANNER_AGENT = "conduit_planner"
#: Verifier uchun alohida agent: `{"done": true|false}` sxemasi (planner agenti action JSON talab qiladi).
VERIFIER_AGENT = "conduit_verifier"
AGENTS_FILE = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agents.json")
)

ACTIONS_HELP = (
    'click: {"action":"click","target":"<CSS yoki ko\'rinadigan matn>"}\n'
    'type:  {"action":"type","target":"<CSS>","text":"<matn>"}\n'
    'key:   {"action":"key","key":"Enter|Escape|Tab"}\n'
    'scroll:{"action":"scroll","dy":400}\n'
    'wait:  {"action":"wait","ms":500}\n'
    'goto:  {"action":"goto","url":"http://127.0.0.1:3000/..."}\n'
    'tugatish: {"action":"finish"}\n'
)

_FENCE_RE = re.compile(r"```[a-zA-Z0-9_-]*\s*(.*?)```", re.S)
_DONE_WORDS = {"done", "finish", "finished", "stop", "tugadi", "tayyor"}


class PlannerError(RuntimeError):
    """Planner javobi o'qilmadi yoki amal qoidaga mos emas."""


# --------------------------------------------------------------------------- #
# engine sozlamalari
# --------------------------------------------------------------------------- #
def load_engine_defaults(engine_key: str = DEFAULT_ENGINE, agents_file: Optional[str] = None) -> Dict[str, Any]:
    """`agents.json` dan model/binary/timeout (kodda qotirilmaydi)."""
    path = agents_file or AGENTS_FILE
    entry: Dict[str, Any] = {}
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        entry = ((data or {}).get("agents") or {}).get(engine_key) or {}
    except (OSError, ValueError) as exc:
        LOGGER.warning("agents.json o'qilmadi (%s): %s", path, exc)
    env_timeout = os.environ.get("CONDUIT_OPERATOR_TIMEOUT")
    try:
        timeout = int(env_timeout or entry.get("timeout_seconds") or 120)
    except (TypeError, ValueError):
        timeout = 120
    # Model tanlash: env -> agents.json'dagi operator_model -> vision default.
    chosen = (
        os.environ.get("CONDUIT_OPERATOR_MODEL")
        or str(entry.get("operator_model") or "")
        or DEFAULT_MODEL
    )
    return {
        "engine": engine_key,
        "binary": str(entry.get("binary") or engine_key),
        "model": chosen,
        "fallback_model": str(entry.get("fallback_model") or FALLBACK_MODEL),
        "timeout": max(10, min(timeout, MAX_TIMEOUT)),
    }


# --------------------------------------------------------------------------- #
# prompt va JSON tahlili
# --------------------------------------------------------------------------- #
def describe_action(action: Optional[Dict[str, Any]]) -> str:
    """Amalni odam o'qiydigan matnga aylantiradi (qadam jurnali uchun)."""
    if not action:
        return "tugadi"
    kind = str(action.get("action") or "")
    if kind == "click":
        return f"click: {action.get('target')}"
    if kind == "type":
        text = str(action.get("text") or "")
        short = text if len(text) <= 40 else text[:40] + "…"
        target = action.get("target")
        return f"type: {short!r}" + (f" -> {target}" if target else "")
    if kind == "key":
        return f"key: {action.get('key')}"
    if kind == "scroll":
        return f"scroll: {action.get('dy')}"
    if kind == "wait":
        return f"wait: {action.get('ms')} ms"
    if kind == "goto":
        return f"goto: {action.get('url')}"
    return kind or "noma'lum amal"


def build_prompt(
    goal: str,
    shot: str,
    history: Optional[List[Dict[str, Any]]] = None,
    max_history: int = MAX_HISTORY,
) -> str:
    """Planner uchun qat'iy prompt: bitta JSON obyekt.

    MUHIM (o'lchandi 2026-12-15): promptda `DONE` so'zi ATAYLAB yo'q — opencode
    plaginlari shu tokenni ko'rsa sessiyani "tugagan" deb qisqa tutashtiradi va
    javob bo'sh qaytadi (bir xil buyruq, faqat `DONE` qo'shilganda: `salom` ->
    bo'sh). Tugash signali — `{"action":"finish"}`.
    """
    lines = [
        "MUHIM: Sen faqat JSON qaytaradigan API'san. Har qanday holatda ham faqat bitta JSON obyekt qaytarasan.",
        "Hech qanday matn, markdown sarlavha, izoh, savol yoki taklif yozmaysan.",
        "Sen UI avtomatlashtirish plannerisan: skrinshotga qarab keyingi bitta amalni tanlaysan.",
        "Javob formati qat'iy — faqat bitta JSON obyekt; izoh, salomlashuv va matn yozilmaydi.",
        f"Maqsad: {str(goal or '').strip()}",
        f"Skrinshot fayli: {shot}",
        "",
        "Mavjud amallar:",
        ACTIONS_HELP,
        "",
        "Namunalar (aynan shu formatda):",
        '{"action":"click","target":"Saytlar"}',
        '{"action":"click","target":"Bo\'limlar menyusi"}',
        '{"action":"finish"}',
        "",
        "Qoidalar:",
        "- Amal sahifada haqiqatan ko'rinadigan elementga tayansin.",
        "- `target` — elementning ko'rinadigan matni yoki tugma nomi (aria-label).",
        "- `wait` faqat sahifa yuklanayotganini (spinner, 'Yuklanmoqda') ko'rsang ishlatilsin; aks holda `click` qil.",
        "- Tarix bo'sh bo'lsa (hali hech narsa qilinmagan), tugatish amalini yozma.",
        "- Oxirgi qadamlar ketma-ket `wait` bo'lsa, `wait`ni takrorlama — mos elementni `click` qil.",
        "- `finish` faqat skrinshotda maqsad bo'limi haqiqatan ochilgani ko'rinsa yoziladi.",
        "- Maqsad bajarilgan bo'lsa: {\"action\":\"finish\"}.",
        "- Javobing birinchi belgisi `{` bo'lsin.",
        "",
        "Bu ilovadagi odatiy qadamlar tartibi:",
        "1) Agar ekranda 'Bu agent bilan ishlash' tugmasi bo'lsa — uni bos.",
        "2) Keyin yuqori chap burchakdagi ≡ tugmasini bos: target — `Bo'limlar menyusi`.",
        "3) Ochilgan ro'yxatdan maqsadda nomi kelgan bo'limni bos (masalan `Saytlar`).",
        "4) Bo'lim ochilgach — {\"action\":\"finish\"}.",
        "",
        'JAVOB: faqat bitta JSON obyekt (yoki {"action":"finish"}). Matn, izoh va savol yozish taqiqlanadi.',
    ]
    steps = list(history or [])[-max(1, int(max_history)):]
    if steps:
        lines.append("")
        lines.append("Oxirgi qadamlar:")
        for row in steps:
            number = row.get("step", "?")
            action = row.get("action") or row
            lines.append(f"  {number}. {describe_action(action if isinstance(action, dict) else {})}")
    return "\n".join(lines)


def extract_text(raw: str) -> str:
    """`opencode run --format json` oqimidan matn qismlarini yig'adi.

    Format kelajakda o'zgarishi mumkin: har qator alohida `json.loads`, faqat
    `type == "text"` olinadi, buzuq qatorlar jimgina o'tkaziladi. JSON umuman
    bo'lmasa (oddiy matn rejimi) — xom matn qaytadi.
    """
    texts: List[str] = []
    saw_json = False
    for line in (raw or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        saw_json = True
        if not isinstance(event, dict) or event.get("type") != "text":
            continue
        part = event.get("part")
        chunk = part.get("text") if isinstance(part, dict) else None
        if chunk:
            texts.append(str(chunk))
    if texts:
        return "".join(texts).strip()
    return "" if saw_json else (raw or "").strip()


def provider_error(raw: str) -> str:
    """`opencode` JSONL oqimidagi `error` hodisasidan odam o'qiydigan sabab.

    Kvota (`provider.quota`, `provider.free-limit`) yoki kalit xatosi bo'sh
    javob bo'lib ko'rinadi; foydalanuvchi sababni ko'rishi shart.
    """
    for line in (raw or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("type") != "error":
            continue
        info = event.get("error")
        if not isinstance(info, dict):
            continue
        message = str(info.get("message") or "").strip()
        kind = str(info.get("type") or "").strip()
        if kind and message:
            return f"{kind}: {message}"[:200]
        return (message or kind)[:200]
    return ""


VERIFY_PROMPT_HEAD = "Sen tekshiruvchisan: skrinshotga qarab maqsad bajarilganini aniqlaysan."


def build_verify_prompt(goal: str, shot: str) -> str:
    """`finish` dan keyin maqsad haqiqatan bajarilganini tekshirish prompti."""
    return "\n".join([
        VERIFY_PROMPT_HEAD,
        'Faqat bitta JSON obyekt qaytarasan: {"done": true} yoki {"done": false}.',
        f"Maqsad: {str(goal or '').strip()}",
        f"Skrinshot fayli: {shot}",
        "Skrinshotda maqsad bo'limi haqiqatan ochilgani ko'rinsa — true, aks holda false.",
        "JAVOB: faqat bitta JSON obyekt.",
    ])


def parse_verify(text: str) -> Optional[bool]:
    """Verifier javobidan `done` qiymatini ajratadi (buzuq JSON -> None)."""
    obj = _first_json_object(text or "")
    if not obj:
        return None
    try:
        data = json.loads(obj)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    value = data.get("done")
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("true", "yes", "ha", "done")
    return None


def _first_json_object(text: str) -> str:
    """Matndan birinchi muvozanatlashgan `{...}` bo'lagini ajratadi."""
    start = text.find("{")
    if start < 0:
        return ""
    depth = 0
    in_string = False
    escape = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start:index + 1]
    return ""


def parse_action(text: str) -> Optional[Dict[str, Any]]:
    """Javobdan amalni ajratadi. `DONE` bo'lsa `None`.

    Xato bo'lsa `PlannerError` — jim `None` qaytarish "planner tugadi" degan
    yolg'on xulosa beradi.
    """
    value = (text or "").strip()
    if not value:
        raise PlannerError("planner bo'sh javob qaytardi")
    if value.strip(" .!\"'").lower() in _DONE_WORDS:
        return None
    fenced = _FENCE_RE.search(value)
    if fenced:
        value = fenced.group(1).strip()
    candidate = _first_json_object(value)
    if not candidate:
        raise PlannerError(f"javobda JSON topilmadi: {value[:120]!r}")
    try:
        payload = json.loads(candidate)
    except ValueError as exc:
        raise PlannerError(f"JSON o'qilmadi: {exc}") from exc
    if not isinstance(payload, dict):
        raise PlannerError(f"JSON obyekt emas: {type(payload).__name__}")
    kind = str(payload.get("action") or "").strip().lower()
    if kind in _DONE_WORDS:
        return None
    try:
        return ui_operator.normalize_action(payload)
    except ui_operator.OperatorError as exc:
        raise PlannerError(str(exc)) from exc


# --------------------------------------------------------------------------- #
# buyruq va planner
# --------------------------------------------------------------------------- #
def build_command(
    prompt: str,
    model: str,
    shot: Optional[str] = None,
    binary: Optional[str] = None,
    agent: str = PLANNER_AGENT,
) -> List[str]:
    """`opencode run` buyrug'i. `--auto` ATAYLAB qo'shilmaydi (xavfsizlik).

    Windows'da `opencode` — npm shim (`opencode.cmd`): `subprocess` yalang'och
    nomni topa olmaydi (WinError 2), shuning uchun `shutil.which` bilan
    to'liq yo'lga aylantiramiz.
    """
    requested = binary or DEFAULT_ENGINE
    executable = shutil.which(requested) or requested
    # DIQQAT (2026-12-23, opencode v2.4.5): message variadic positional
    # (`[<message...>]`) — prompt birinchi tursa, undan keyingi bayroqlar
    # (`--model`, `--agent plan`, `--file`) matn ichida qolib ketadi va
    # standart build agenti ishlaydi. Shu sababli bayroqlar AVVAL, prompt oxirida.
    command = [executable, "run", "--format", "json", "--model", model]
    # `--agent conduit_planner` — repo opencode.json dagi custom agent:
    # system prompt "faqat bitta JSON obyekt" deb qat'iy belgilaydi (built-in
    # `plan` agenti va global pluginlar prose javobga majbur qilardi).
    command += ["--agent", agent]
    if shot and os.path.isfile(shot):
        command += ["--file", shot]
    command += [prompt]
    return command


def _checked_shot(shot: str) -> str:
    """Skrinshot sessiya papkasi ichida bo'lishi shart."""
    root = os.path.abspath(ui_operator.SESSIONS_ROOT)
    full = os.path.abspath(shot or "")
    if full != root and not full.startswith(root + os.sep):
        raise PlannerError(f"skrinshot sessiya papkasidan tashqarida: {shot}")
    if not os.path.isfile(full):
        raise PlannerError(f"skrinshot topilmadi: {shot}")
    return full


def make_planner(
    goal: str,
    engine_key: str = DEFAULT_ENGINE,
    model: Optional[str] = None,
    timeout: Optional[int] = None,
    binary: Optional[str] = None,
) -> Callable[[str, List[Dict[str, Any]]], Optional[Dict[str, Any]]]:
    """`operator_agent.run(goal, planner)` uchun tayyor planner."""
    defaults = load_engine_defaults(engine_key)
    chosen_model = model or defaults["model"]
    limit = int(timeout or defaults["timeout"])
    executable = binary or defaults.get("binary")

    def planner(shot: str, history: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        full = _checked_shot(shot)
        base_prompt = build_prompt(goal, full, history)
        command_tail = base_prompt
        last_error: Optional[Exception] = None
        for attempt in range(2):
            prompt = command_tail if attempt == 0 else (
                command_tail
                + '\n\nOLDINGI JAVOB QABUL QILINMADI. Faqat bitta JSON obyekt yoki {"action":"finish"} yoz.' 
            )
            command = build_command(prompt, chosen_model, full, executable, agent=VERIFIER_AGENT)
            started = time.time()
            try:
                proc = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=limit,
                )
            except subprocess.TimeoutExpired as exc:
                raise PlannerError(f"planner {limit}s ichida tugamadi") from exc
            except OSError as exc:
                raise PlannerError(f"planner ishga tushmadi ({engine_key}): {exc}") from exc
            text = extract_text(proc.stdout or "")
            if not text:
                reason = provider_error(proc.stdout or "")
                if reason:
                    # Jim "bo'sh javob" o'rniga aniq sabab: kvota, kalit, model.
                    raise PlannerError(f"planner provayder xatosi: {reason}")
            if proc.returncode != 0 and not text:
                tail = (proc.stderr or "").strip()[-200:]
                raise PlannerError(f"planner xato kodi {proc.returncode}: {tail}")
            try:
                action = parse_action(text)
            except PlannerError as exc:
                last_error = exc
                LOGGER.warning("operator planner javobi rad etildi (urinish %s): %s", attempt + 1, exc)
                continue
            if action is None and not history:
                # 0 qadamda tugatish amali — maqsad bajarilishi mumkin emas (soxta muvaffaqiyat).
                last_error = PlannerError(
                    "model 0 qadamda tugatish amalini berdi — amal tanlanishi shart edi"
                )
                LOGGER.warning("operator planner: %s", last_error)
                command_tail += (
                    "\n\nTARIX BO'SH: tugatish amali MUMKIN EMAS. Ekranda maqsadga olib"
                    " boradigan tugmani topib, click amalini JSON qilib yoz."
                )
                continue
            LOGGER.info(
                "operator planner: %.1fs, amal=%s, model=%s",
                time.time() - started,
                describe_action(action),
                chosen_model,
            )
            return action
        raise PlannerError(str(last_error or "planner javob bermadi"))

    return planner


def make_verifier(
    goal: str,
    engine_key: str = DEFAULT_ENGINE,
    model: Optional[str] = None,
    timeout: Optional[int] = None,
    binary: Optional[str] = None,
) -> Callable[[str], Optional[bool]]:
    """`finish` dan keyin skrinshotni tekshiruvchi callable qaytaradi.

    Verifier `True` — maqsad haqiqatan bajarilgan; `False` — model erta
    `finish` bergan; `None` — javob o'qilmadi (xato/timeout). `None` ham
    muvaffaqiyat hisoblanmaydi: soxta `finish` demo natijasini buzmasin.
    """
    defaults = load_engine_defaults(engine_key)
    chosen_model = model or defaults["model"]
    limit = int(timeout or defaults["timeout"])
    executable = binary or defaults.get("binary")

    def verifier(shot: str) -> Optional[bool]:
        full = _checked_shot(shot)
        prompt = build_verify_prompt(goal, full)
        command = build_command(prompt, chosen_model, full, executable)
        started = time.time()
        try:
            proc = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=limit,
            )
        except subprocess.TimeoutExpired:
            LOGGER.warning("operator verifier: %ss ichida javob kelmadi", limit)
            return None
        text = extract_text(proc.stdout or "")
        if not text:
            LOGGER.warning("operator verifier bo'sh javob: %s", provider_error(proc.stdout or "") or "noma'lum")
            return None
        verdict = parse_verify(text)
        LOGGER.info("operator verifier: %.1fs, done=%s, model=%s", time.time() - started, verdict, chosen_model)
        return verdict

    return verifier
