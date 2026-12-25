"""Sayt matnini LLM bilan yozish (62-bo'lim, 2-bosqich).

Nega kerak: sayt generatori matnni tayyor shablonlardan (NICHES) oladi, shuning
uchun har xil mijoz saytlari bir xil gaplar bilan chiqadi. Bu modul faol CLI
engine (opencode/agy/claude) orqali talabga mos qisqa, sotuvchi matn yozdiradi.

Muhim: bu qatlam IXTIYORIY. Engine yo'q, kvota tugagan yoki JSON buzilgan
bo'lsa `None` qaytadi va sayt generatori eski shablon matni bilan ishlayveradi
(oflayn/CI barqarorligi buzilmaydi).
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
from typing import Any, Callable, Dict, List, Optional

LOGGER = logging.getLogger("site_copy")

ICONS = {
    "layers", "code", "zap", "shield", "sparkles", "chart", "clock", "users",
    "heart", "leaf", "star", "truck", "check", "arrow", "mail", "phone", "pin",
    "shield-check",
}
MAX_TIMEOUT = 180


def build_prompt(goal: str, brief: Dict[str, Any]) -> str:
    """LLM uchun qat'iy JSON sxemali topshiriq."""
    brand = brief.get("brand", "")
    niche = brief.get("niche", "default")
    label = brief.get("label", "")
    overrides = brief.get("overrides")
    # 92.14: talabda brend nomi yo'q bo'lsa shablon brendi ("Zafar Osh Markazi")
    # berilardi va LLM ham o'sha nomni saqlab qolardi — kofe so'ragan odam
    # "Zafar Osh Markazi" saytini olardi. Endi bunday holatda nomni LLM tanlaydi.
    brand_explicit = bool(overrides.get("brand")) if isinstance(overrides, dict) else True
    brand_line = (
        f"BREND: {brand}"
        if brand_explicit
        else "BREND: talabda brend nomi yo'q — shu biznesga mos qisqa, tabiiy nom o'ylab top "
             "(1-3 so'z; shablon nomlarini takrorlama)"
    )
    return (
        "Sen professional kopirayter va brend strategisan. Quyidagi biznes uchun "
        "bir sahifali sayt matnini yoz.\n\n"
        f"BIZNES TALABI: {goal}\n"
        f"{brand_line}\nSOHA: {niche} ({label})\n\n"
        "Qoidalar:\n"
        "- Matn tili: talab qaysi tilda yozilgan bo'lsa, o'sha tilda (o'zbekcha bo'lsa o'zbekcha).\n"
        "- Aniq, sotuvchi, umumiy gaplarsiz. 'Lorem', 'namuna matn', 'bu yerda' kabi so'zlar taqiqlanadi.\n"
        "- Raqamlar va tafsilotlar talabdan olinadi; o'ylab topilgan faktlar (mukofot, yillar) yozilmaydi.\n"
        "- Har bir maydon qisqa: headline <= 70 belgi, subhead <= 160, feature matni <= 90, "
        "faq javobi <= 180. So'zni o'rtasidan qisqartirma; maydon to'liq so'z bilan tugasin.\n\n"
        "FAQAT JSON qaytar (izohsiz, markdownsiz):\n"
        "{\n"
        '  "brand": "brend nomi",\n'
        '  "label": "soha yorlig\'i",\n'
        '  "headline": "asosiy sarlavha",\n'
        '  "subhead": "bir-ikki gap tavsif",\n'
        '  "primary": "asosiy tugma matni",\n'
        '  "secondary": "ikkinchi tugma matni",\n'
        '  "stats": [["10+", "izoh"], ["24/7", "izoh"], ["100%", "izoh"], ["5", "izoh"]],\n'
        '  "features": [["sparkles", "sarlavha", "matn"], ["shield", "sarlavha", "matn"], '
        '["zap", "sarlavha", "matn"]],\n'
        '  "showcase": [["nom", "tavsif"], ["nom", "tavsif"], ["nom", "tavsif"]],\n'
        '  "quote": {"text": "mijoz fikri", "author": "ism", "role": "lavozim"},\n'
        '  "hero_badge": "sarlavha ustidagi qisqa e\'lon (<= 40 belgi)",\n'
        '  "note": "asosiy tugma ostidagi bir qatorli izoh (<= 80 belgi)",\n'
        '  "features_title": "imkoniyatlar bo\'limi sarlavhasi (<= 60 belgi)",\n'
        '  "features_lede": "imkoniyatlar bo\'limi izohi (<= 120 belgi)",\n'
        '  "cta_title": "yakuniy chaqiriq sarlavhasi (<= 60 belgi)",\n'
        '  "cta_text": "yakuniy chaqiriq matni (<= 160 belgi)",\n'
        '  "faq": [["savol", "javob"], ["savol", "javob"], ["savol", "javob"]]\n'
        "}\n"
        "icon faqat shu ro'yxatdan: " + ", ".join(sorted(ICONS)) + "."
    )


def _command_from_template(template: str, prefix: List[str], prompt: str, model: str = "") -> List[str]:
    """`command_template` dan argv yig'adi; prompt — bitta yalang'ach element.

    100.3: `config/engine.json` dagi `command_template` yagona manba. Faqat
    `{model}` va `{prompt}` almashtiriladi (boshqa qavslar tegilmaydi) — shu
    sababli `str.format` ishlatilmaydi. Prompt alohida argv element bo'lib
    qoladi (qo'shtirnoq/yangi qator bo'lsa ham buzilmaydi).
    """
    import shlex  # noqa: PLC0415

    sentinel = "__CONDUIT_PROMPT__"
    prepared = template.replace("{prompt}", sentinel).replace("{model}", model)
    parts = shlex.split(prepared)
    args: List[str] = []
    for part in parts[1:]:
        if part == sentinel:
            args.append(prompt)
        elif sentinel in part:
            args.append(part.replace(sentinel, prompt))
        else:
            args.append(part)
    return list(prefix) + args


def _engine_command(prompt: str, engine_key: Optional[str] = None) -> Optional[List[str]]:
    """Tanlangan (yoki faol) engine uchun bir martalik buyruq."""
    from engine import cli_runner  # og'ir modul: faqat chaqirilganda

    cfg = cli_runner.load_engine_config()
    key, meta, binary, _note = cli_runner.resolve_engine(cfg, engine_key or cfg.get("active_engine"))
    if not binary:
        return None
    import shutil  # noqa: PLC0415

    resolved = shutil.which(binary) or binary
    # 92.14: Windows .cmd shim orqali `cmd /c` bilan yuborilgan qo'shtirnoqli katta
    # prompt (JSON sxema) cmd.exe tomonidan buzilardi ("Не удалось найти указанный
    # файл") — LLM matn qatlami HAR DOIM yiqilib, sayt shablon brendi bilan
    # chiqardi. Endi wrapper ichidagi haqiqiy .exe ni topib to'g'ridan-to'g'ri
    # ishga tushiramiz (cli_runner.resolve_native_executable kabi).
    native = cli_runner.resolve_native_executable(resolved) if os.name == "nt" else resolved
    if os.name == "nt" and not native and resolved.lower().endswith((".cmd", ".bat")):
        prefix = ["cmd", "/c", resolved]
    else:
        prefix = [native or resolved]
    model = str(meta.get("model") or "").strip()
    if key in ("opencode", "opencode_agent"):
        cmd = prefix + ["run"]
        if model:
            cmd += ["--model", model]
        return cmd + [prompt]
    if key == "agy":
        cmd = prefix
        if model:
            cmd += ["--model", model]
        return cmd + ["--dangerously-skip-permissions", "-p", prompt, "--output-format", "text"]
    if key == "claude_code":
        return prefix + ["--dangerously-skip-permissions", "-p", prompt]
    # 100.3: hermes (va shu kabi `-p` ni bilmaydigan CLI) uchun buyruq
    # `command_template` dan yig'iladi. Ilgari bu yerga tushib, `-p <prompt>`
    # olardi -> hermes CLI "is not a hermes command" (exit 2) -> matn doim
    # agy zaxirasiga tushardi, `site_spec.build_spec` esa zaxirasiz qolardi.
    template = str(meta.get("command_template") or "").strip()
    if template and "{prompt}" in template:
        return _command_from_template(template, prefix, prompt, model)
    # Noma'lum engine: umumiy "-p" interfeysi.
    return prefix + ["-p", prompt]


def _run_engine(prompt: str, timeout: int = MAX_TIMEOUT, engine_key: Optional[str] = None) -> str:
    """Bitta engine'ni bir marta ishga tushirib, matn chiqishini qaytaradi."""
    cmd = _engine_command(prompt, engine_key=engine_key)
    if not cmd:
        raise RuntimeError("Ishlaydigan CLI engine topilmadi")
    # Windows `cmd /c` shim orqali uzatilganda qator ko'chirishlari buyruqni
    # birinchi qatorda uzib qo'yadi (model matnni ko'rmay qoladi) — bir qatorga
    # yig'amiz (62-bo'lim, 2-bosqich).
    flat = " ".join(prompt.split())
    cmd = [item if item != prompt else flat for item in cmd]
    env = dict(os.environ)
    env.setdefault("NO_COLOR", "1")
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
        stdin=subprocess.DEVNULL,
        cwd=os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
    )
    if proc.returncode != 0 and not proc.stdout.strip():
        raise RuntimeError(f"Engine xato kodi {proc.returncode}: {(proc.stderr or '')[:200]}")
    return proc.stdout


def _run_engine_with_fallback(prompt: str, timeout: int = MAX_TIMEOUT) -> str:
    """Faol engine yiqilsa zaxira engine'lar ketma-ket sinaladi (agy -> claude -> ...).

    `cli_runner._fallback_candidates` tartibi bilan bir xil: kvota tugagan
    opencode'dan keyin agy ishlaydi va sayt matni shablon emas, LLM dan olinadi.
    """
    from engine import cli_runner  # noqa: PLC0415

    cfg = cli_runner.load_engine_config()
    active = cfg.get("active_engine") or "claude_code"
    order = [active] + list(cli_runner._fallback_candidates(cfg, active))
    last_error: Optional[Exception] = None
    for key in order:
        try:
            out = _run_engine(prompt, timeout=timeout, engine_key=key)
            if key != active:
                LOGGER.warning("Sayt matni: zaxira engine '%s' ishlatildi", key)
            return out
        except Exception as exc:  # noqa: BLE001 - keyingi engine sinaladi
            last_error = exc
            LOGGER.warning("Sayt matni: engine '%s' yiqildi: %s", key, exc)
    raise last_error or RuntimeError("Ishlaydigan CLI engine topilmadi")


def extract_json(text: str) -> Optional[Dict[str, Any]]:
    """Matn ichidan birinchi to'liq JSON obyektini ajratib oladi."""
    if not text:
        return None
    start = text.find("{")
    while start != -1:
        depth = 0
        in_str = False
        escape = False
        for index in range(start, len(text)):
            char = text[index]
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
                    chunk = text[start:index + 1]
                    try:
                        value = json.loads(chunk)
                    except json.JSONDecodeError:
                        break
                    return value if isinstance(value, dict) else None
        start = text.find("{", start + 1)
    return None


def smart_trim(text: str, max_chars: int) -> str:
    """Matnni `max_chars` ichida, so'z chegarasida qisqartiradi.

    Natija uzunligi har doim `<= max_chars`; so'z o'rtasidan kesish yo'q
    ("yuklab o" kabi buzuq CTA chiqmaydi). Bitta uzun so'z bo'lsa — oxiriga
    ellipsis qo'yiladi, u ham limitdan oshmaydi.
    """
    if not isinstance(text, str):
        return ""
    cleaned = re.sub(r"\s+", " ", text).strip()
    try:
        limit = int(max_chars)
    except (TypeError, ValueError):
        limit = 0
    if limit <= 0:
        return ""
    if len(cleaned) <= limit:
        return cleaned
    window = cleaned[: limit + 1]
    space = window.rfind(" ")
    if space > 0:
        head = window[:space].rstrip(" ,.;:—-–")
        if head:
            return head
    body = cleaned[: max(1, limit - 1)].rstrip(" ,.;:—-–")
    return (body + "…")[:limit]


def _text(value: Any, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    return smart_trim(value, limit)


def _pairs(value: Any, count: int, limits: tuple, fallback_icon: bool = False) -> List:
    """[[a,b], ...] yoki [{"title","text"}] shaklini normallashtiradi."""
    if not isinstance(value, list):
        return []
    result = []
    for item in value:
        if isinstance(item, dict):
            parts = [item.get("title") or item.get("name") or item.get("question"),
                     item.get("text") or item.get("description") or item.get("answer")]
            if fallback_icon:
                parts.insert(0, item.get("icon"))
        elif isinstance(item, (list, tuple)):
            parts = list(item)
        else:
            continue
        if fallback_icon:
            icon = _text(parts[0], 20).lower() if parts else ""
            if icon not in ICONS:
                icon = "sparkles"
            rest = parts[1:]
            cleaned = [icon] + [_text(part, limit) for part, limit in zip(rest, limits)]
        else:
            cleaned = [_text(part, limit) for part, limit in zip(parts, limits)]
        if all(cleaned):
            result.append(cleaned)
        if len(result) >= count:
            break
    return result


def normalize(payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """LLM javobini xavfsiz, tekshirilgan tuzilmaga aylantiradi."""
    if not isinstance(payload, dict):
        return None
    stats = _pairs(payload.get("stats"), 4, (12, 40))
    features = _pairs(payload.get("features"), 3, (60, 110), fallback_icon=True)
    showcase = _pairs(payload.get("showcase"), 3, (60, 110))
    faq = _pairs(payload.get("faq"), 3, (120, 200))
    quote_raw = payload.get("quote") if isinstance(payload.get("quote"), dict) else {}
    quote = (
        _text(quote_raw.get("text"), 240),
        _text(quote_raw.get("author"), 60),
        _text(quote_raw.get("role"), 60),
    )
    copy = {
        "brand": _text(payload.get("brand"), 60),
        "label": _text(payload.get("label"), 40),
        "headline": _text(payload.get("headline"), 90),
        "subhead": _text(payload.get("subhead"), 200),
        "primary": _text(payload.get("primary"), 30),
        "secondary": _text(payload.get("secondary"), 30),
        "stats": stats,
        "features": features,
        "showcase": showcase,
        "quote": quote,
        "faq": faq,
        # 92.5: bo'lim sarlavhalari va hero e'loni — ixtiyoriy, bo'sh bo'lsa
        # nisha matni (NICHES) qoladi.
        "hero_badge": _text(payload.get("hero_badge"), 60),
        "note": _text(payload.get("note"), 120),
        "features_title": _text(payload.get("features_title"), 80),
        "features_lede": _text(payload.get("features_lede"), 160),
        "cta_title": _text(payload.get("cta_title"), 80),
        "cta_text": _text(payload.get("cta_text"), 200),
    }
    # Majburiy minimal: sarlavha + tavsif + kamida 2 feature.
    if not copy["headline"] or not copy["subhead"] or len(features) < 2:
        return None
    if len(stats) < 3 or len(showcase) < 2 or len(faq) < 2:
        return None
    if not (quote[0] and quote[1]):
        return None
    return copy


def generate_copy(
    goal: str,
    brief: Dict[str, Any],
    runner: Optional[Callable[[str], str]] = None,
) -> Optional[Dict[str, Any]]:
    """Talabga mos matn yozdiradi; ishlamasa `None` (shablon qoladi)."""
    prompt = build_prompt(goal, brief)
    try:
        # 92.14: faol engine (opencode) kvota/xato bilan yiqilsa zaxira engine
        # (agy) sinaladi — aks holda matn doim shablonga qaytardi.
        raw = (runner or _run_engine_with_fallback)(prompt)
    except Exception as exc:  # noqa: BLE001 - har qanday engine xatosi shablonga qaytadi
        LOGGER.warning("Sayt matni yozilmadi (%s): %s", type(exc).__name__, exc)
        return None
    payload = extract_json(raw)
    if payload is None:
        LOGGER.warning("Sayt matni: JSON topilmadi (javob %s belgi)", len(raw or ""))
        return None
    copy = normalize(payload)
    if copy is None:
        LOGGER.warning("Sayt matni: sxema to'liq emas")
        return None
    copy["source"] = "llm"
    return copy


def apply_copy(brief: Dict[str, Any], copy: Dict[str, Any]) -> Dict[str, Any]:
    """LLM matnini brifga qo'llaydi (bo'sh maydonlar tegilmaydi)."""
    result = dict(brief)
    if copy.get("brand"):
        result["brand"] = copy["brand"]
        result["initial"] = (copy["brand"].strip()[:1] or "N").upper()
    for field in (
        "label", "headline", "subhead", "primary", "secondary",
        # 92.5: bo'lim sarlavhalari va hero e'loni (bo'sh bo'lsa tegilmaydi).
        "hero_badge", "note", "features_title", "features_lede", "cta_title", "cta_text",
    ):
        if copy.get(field):
            result[field] = copy[field]
    for field in ("stats", "features", "showcase", "faq"):
        if copy.get(field):
            result[field] = copy[field]
    quote = copy.get("quote")
    if isinstance(quote, dict):
        # 62b-bo'lim: template `brief["quote"][0..2]` deb indekslaydi; LLM/runner
        # dict qaytarsa ham KeyError bermasligi uchun tuple'ga keltiramiz.
        quote = (
            _text(quote.get("text"), 240),
            _text(quote.get("author"), 60),
            _text(quote.get("role"), 60),
        )
    if quote and quote[0]:
        result["quote"] = tuple(quote)
    result["copy_source"] = "llm"
    return result
