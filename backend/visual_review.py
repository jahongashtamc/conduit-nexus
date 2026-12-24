"""92.4: Vizual tanqid — render yoki skrinshotni ko'rib baho beradi (vision LLM).

`review(image_path, brief, timeout=...)` ochiq `opencode run` CLI ni chaqiradi va
qat'iy JSON qaytaradi:

    {"score": 0-10, "verdict": "accept" | "revise", "defects": [...]}

CLI yo'q bo'lsa, xato bo'lsa yoki javob JSON bo'lmasa — `{"error": ...}`.
Jim PASS yo'q: xato yozuvi dalil darvozasiga boradi va vazifaga PASS berilmaydi.

Env:
    CONDUIT_VISUAL_MODEL      -> vision model (standart: opencode/nemotron-3.5-super-vl-free)
    CONDUIT_VISUAL_MIN_SCORE  -> o'tish balli (standart: 7)
    CONDUIT_VISUAL_AGENT      -> opencode agenti (standart: plan)
    CONDUIT_VISUAL_CLI        -> CLI yo'li/nomi (standart: opencode)
    CONDUIT_VISUAL_TIMEOUT    -> soniya (standart: 120)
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

LOGGER = logging.getLogger("conduit.visual_review")

DEFAULT_MODEL = "opencode/nemotron-3.5-super-vl-free"
DEFAULT_MIN_SCORE = 7.0
DEFAULT_AGENT = "plan"
DEFAULT_TIMEOUT = 120

#: 92.4: vizual tanqid qo'llanadigan asosiy rollar (standart shartnoma).
REVIEW_SUBAGENTS = ("sculptor", "designer")

#: Flagship v2: vizual natija beradigan BARCHA rollar qamrovi. Standart
#: rejimda gate faqat `REVIEW_SUBAGENTS` ni talab qiladi (mavjud testlar),
#: `CONDUIT_VISUAL_REVIEW_EXTENDED=1` bo'lsa quyidagi rollar ham vizual
#: tanqidsiz PASS olmaydi. `painter` ro'yxatda yo'q: u matn-only rasm
#: vazifalarida alohida tekshiriladi (mavjud gate shartnomasi).
EXTENDED_REVIEW_SUBAGENTS = (
    "sculptor", "designer", "animator", "editor",
    "inst_video", "inst_image", "inst_figma", "inst_blender", "inst_web",
)
VISUAL_OUTPUT_ROLES = EXTENDED_REVIEW_SUBAGENTS + ("painter", "site_builder", "project_runner")


def review_required(agent_name: str) -> bool:
    """Shu rol uchun vizual tanqid yozuvi majburiymi?"""
    name = (agent_name or "").strip().lower()
    if name in REVIEW_SUBAGENTS:
        return True
    extended = (os.environ.get("CONDUIT_VISUAL_REVIEW_EXTENDED") or "").strip().lower() in ("1", "true", "yes")
    if not extended:
        return False
    env_extra = tuple(
        item.strip().lower()
        for item in (os.environ.get("CONDUIT_VISUAL_REVIEW_SUBAGENTS") or "").split(",")
        if item.strip()
    )
    return name in EXTENDED_REVIEW_SUBAGENTS or name in env_extra

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")


def min_score() -> float:
    """O'tish balli `CONDUIT_VISUAL_MIN_SCORE` (0..10), noto'g'ri qiymatda 7.0."""
    raw = os.environ.get("CONDUIT_VISUAL_MIN_SCORE")
    if raw is None or not str(raw).strip():
        return DEFAULT_MIN_SCORE
    try:
        value = float(str(raw).strip())
    except (TypeError, ValueError):
        return DEFAULT_MIN_SCORE
    return min(10.0, max(0.0, value))


def model_name() -> str:
    return (os.environ.get("CONDUIT_VISUAL_MODEL") or DEFAULT_MODEL).strip() or DEFAULT_MODEL


def review_timeout(timeout: Optional[float] = None) -> float:
    if timeout is not None:
        try:
            return max(5.0, float(timeout))
        except (TypeError, ValueError):
            LOGGER.warning("Vizual tanqid timeout qiymati noto'g'ri: %r", timeout)
    raw = os.environ.get("CONDUIT_VISUAL_TIMEOUT")
    try:
        return max(5.0, float(raw)) if raw else float(DEFAULT_TIMEOUT)
    except (TypeError, ValueError):
        return float(DEFAULT_TIMEOUT)


def build_prompt(brief: str) -> str:
    """Tanqidchi uchun qat'iy ko'rsatma: faqat bitta JSON obyekt (misol bilan).

    O'lchandi: uzun "placeholder" li format matni (nemotron-3.5-super-vl-free) ni
    erkin she'rga aylantirardi; qisqa + aniq misol esa har safar toza JSON berdi.
    """
    brief_text = (brief or "").strip()[:600] or "(brif yo'q)"
    return (
        "Sen vizual QA tekshiruvchisan. Rasmni ko'r va baho ber "
        f"(brif: {brief_text}).\n"
        "Mezonlar: kompozitsiya/kadrlash, yorug'lik, material, fon, obyekt yaxlitligi "
        "(qismlar joyida, bo'shliq yo'q), matn o'qilishi (skrinshot bo'lsa).\n"
        "Javob QAT'IY bitta JSON obyekt bo'lsin, boshqa hech qanday matn yo'q: "
        '{"score": 0-10 son, "verdict": "accept" yoki "revise", "defects": ["nuqson", ...]}.\n'
        'score >= 7 -> verdict "accept"; score < 7 -> verdict "revise" va kamida 1 nuqson.\n'
        'Misol: {"score": 4, "verdict": "revise", "defects": ["qismlar havoda", "fon bosh"]}'
    )


def build_retry_note(review_record: Dict[str, Any]) -> str:
    """Doerga qayta urinish uchun nuqsonlar ro'yxati (promptga qo'shiladi)."""
    score = review_record.get("score")
    defects = [str(d).strip() for d in (review_record.get("defects") or []) if str(d).strip()]
    lines = [
        "",
        "## Vizual tanqid natijasi (oldingi urinish)",
        f"Vizual ball: {score}/10 (o'tish balli {min_score():g}).",
        "Quyidagi nuqsonlarni tuzat va qayta render qil:",
    ]
    if defects:
        lines.extend(f"- {item}" for item in defects[:12])
    else:
        lines.append("- Kamchiliklar aniq ko'rsatilmagan: kompozitsiya, yorug'lik va materialni yaxshila.")
    return "\n".join(lines) + "\n"


def _looks_like_image(path: str) -> bool:
    """Rasm haqiqiy va bo'sh emasmi (PIL orqali, GPU'siz)."""
    try:
        if os.path.getsize(path) < 1000:
            return False
        from PIL import Image, ImageStat  # noqa: PLC0415

        with Image.open(path) as img:
            width, height = img.size
            if width < 64 or height < 64:
                return False
            stat = ImageStat.Stat(img.convert("L"))
            return float(stat.stddev[0]) > 1.0
    except Exception:
        return False


def _extract_json(text: str) -> Optional[Dict[str, Any]]:
    """Matndan birinchi JSON obyektni ajratib oladi (code fence ham bo'lishi mumkin)."""
    if not text:
        return None
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.S)
    if fenced:
        cleaned = fenced.group(1)
    try:
        payload = json.loads(cleaned)
    except (ValueError, TypeError):
        payload = None
    if isinstance(payload, dict):
        return payload
    start = cleaned.find("{")
    while start != -1:
        depth = 0
        for index in range(start, len(cleaned)):
            char = cleaned[index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    try:
                        payload = json.loads(cleaned[start:index + 1])
                    except (ValueError, TypeError):
                        break
                    if isinstance(payload, dict) and ("score" in payload or "verdict" in payload):
                        return payload
                    break
        start = cleaned.find("{", start + 1)
    return None


def normalize(payload: Dict[str, Any], threshold: Optional[float] = None) -> Dict[str, Any]:
    """Tanqidchi JSON ini tekshiradi/normalizatsiya qiladi yoki ValueError ko'taradi."""
    if not isinstance(payload, dict):
        raise ValueError("javob JSON obyekt emas")
    raw_score = payload.get("score")
    if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)):
        if isinstance(raw_score, str):
            try:
                raw_score = float(raw_score.replace(",", ".").strip())
            except ValueError as exc:
                raise ValueError(f"score son emas: {raw_score!r}") from exc
        else:
            raise ValueError(f"score son emas: {raw_score!r}")
    score = float(raw_score)
    if not 0.0 <= score <= 10.0:
        raise ValueError(f"score 0..10 dan tashqarida: {score}")
    limit = min_score() if threshold is None else float(threshold)
    verdict = str(payload.get("verdict") or "").strip().lower()
    if verdict not in ("accept", "revise"):
        verdict = "accept" if score >= limit else "revise"
    defects_raw = payload.get("defects") or []
    if isinstance(defects_raw, str):
        defects_raw = [defects_raw]
    if not isinstance(defects_raw, list):
        defects_raw = []
    defects: List[str] = []
    for item in defects_raw:
        text = str(item).strip()
        if text and text not in defects:
            defects.append(text[:300])
    return {
        "score": round(score, 1),
        "verdict": verdict,
        "defects": defects,
        "min_score": round(limit, 1),
    }


def _native_from_cmd(cmd_path: str) -> str:
    """Windows .cmd o'ramidan haqiqiy .exe yo'lini oladi (cmd.exe qatlamisiz ishga tushirish uchun).

    `.cmd` orqali `subprocess.run(timeout=...)` chaqirilsa cmd.exe o'ladi, lekin uning
    node bolasi quvurlarni ochiq qoldiradi va `communicate()` timeoutdan keyin ham osilib
    qolardi. To'g'ridan-to'g'ri .exe ni chaqirsak, timeout jarayonni o'zi to'xtatadi.
    """
    try:
        with open(cmd_path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return ""
    base = os.path.dirname(cmd_path)
    for match in re.finditer(r'"([^"\r\n]+\.exe)"', text, re.I):
        candidate = match.group(1).replace("%dp0%", base).replace("%~dp0%", base)
        candidate = os.path.expandvars(candidate)
        if os.path.isfile(candidate):
            return os.path.abspath(candidate)
    return ""


def _resolve_cli() -> Optional[str]:
    cand = (os.environ.get("CONDUIT_VISUAL_CLI") or "opencode").strip() or "opencode"
    resolved = cand if os.path.isfile(cand) else shutil.which(cand)
    if not resolved:
        return None
    resolved = os.path.abspath(resolved)
    if os.name == "nt" and resolved.lower().endswith((".cmd", ".bat")):
        return _native_from_cmd(resolved) or resolved
    return resolved


def build_command(image_path: str, brief: str, model: Optional[str] = None,
                  cli: Optional[str] = None) -> List[str]:
    """`opencode run --agent plan --model ... --file <rasm> <prompt>` argv ro'yxati.

    `cli` — tayyor CLI yo'li (stub runner uchun: CLI o'rnatilmagan muhitda ham argv shakli kerak).
    """
    resolved = cli if cli is not None else _resolve_cli()
    if not resolved:
        return []
    cli = resolved
    agent = (os.environ.get("CONDUIT_VISUAL_AGENT") or DEFAULT_AGENT).strip() or DEFAULT_AGENT
    argv = [cli, "run", "--agent", agent, "--model", (model or model_name()), "--file", image_path,
            build_prompt(brief)]
    if os.name == "nt" and cli.lower().endswith((".cmd", ".bat")):
        return [os.environ.get("COMSPEC", "cmd.exe"), "/c"] + argv
    return argv


#: 92.13: zaxira tanqidchi. `opencode` bepul modeli kvotasi tugaganda (yoki CLI
#: ishlamaganda) vizual tanqid butunlay yiqilardi: designer/sculptor barcha
#: dalillari to'g'ri bo'lsa ham NEEDS_INSPECTION olardi. `agy` (Gemini) rasmni
#: Read tool orqali ko'radi — `--file` bayrog'i yo'q, shuning uchun yo'l promptda.
DEFAULT_FALLBACK_CLI = "agy"


def _resolve_fallback_cli() -> Optional[str]:
    """Zaxira tanqidchi CLI (standart: `agy`); `CONDUIT_VISUAL_FALLBACK=0` o'chiradi."""
    flag = (os.environ.get("CONDUIT_VISUAL_FALLBACK") or "1").strip().lower()
    if flag in ("0", "false", "off", "no"):
        return None
    cand = (os.environ.get("CONDUIT_VISUAL_FALLBACK_CLI") or DEFAULT_FALLBACK_CLI).strip() \
        or DEFAULT_FALLBACK_CLI
    resolved = cand if os.path.isfile(cand) else shutil.which(cand)
    if not resolved:
        return None
    resolved = os.path.abspath(resolved)
    if os.name == "nt" and resolved.lower().endswith((".cmd", ".bat")):
        return _native_from_cmd(resolved) or resolved
    return resolved


def build_fallback_command(image_path: str, brief: str, cli: Optional[str] = None,
                           model: Optional[str] = None) -> List[str]:
    """`agy [--model M] --dangerously-skip-permissions -p <prompt> --output-format text` argv."""
    resolved = cli if cli is not None else _resolve_fallback_cli()
    if not resolved:
        return []
    prompt = (
        f"Rasm fayli: {image_path}\n"
        "Avval shu rasmni Read tool bilan ochib ko'r, so'ng quyidagi topshiriqni bajar.\n\n"
        + build_prompt(brief)
    )
    argv = [resolved]
    if model:
        argv += ["--model", model]
    argv += ["--dangerously-skip-permissions", "-p", prompt, "--output-format", "text"]
    return argv

#: 2026-12-23: Hermes CLI — uchinchi tanqidchi (`vision` toolset). opencode
#: bepul kvotasi va agy krediti tugaganda ham vizual tanqid ishlashi uchun.
DEFAULT_HERMES_CLI = "hermes"


def _resolve_hermes_cli() -> Optional[str]:
    """Hermes CLI (vision toolset bilan); `CONDUIT_VISUAL_HERMES=0` o'chiradi."""
    # `CONDUIT_VISUAL_FALLBACK=0` — zaxira tanqidchilar butunlay o'chadi (agy + hermes).
    fallback_flag = (os.environ.get("CONDUIT_VISUAL_FALLBACK") or "1").strip().lower()
    if fallback_flag in ("0", "false", "off", "no"):
        return None
    flag = (os.environ.get("CONDUIT_VISUAL_HERMES") or "1").strip().lower()
    if flag in ("0", "false", "off", "no"):
        return None
    cand = (os.environ.get("CONDUIT_VISUAL_HERMES_CLI") or DEFAULT_HERMES_CLI).strip() \
        or DEFAULT_HERMES_CLI
    resolved = cand if os.path.isfile(cand) else shutil.which(cand)
    if not resolved:
        return None
    return os.path.abspath(resolved)


def build_hermes_command(image_path: str, brief: str, cli: Optional[str] = None) -> List[str]:
    """`hermes -z <prompt> -t vision --ignore-rules` — hermes rasmni vision_analyze bilan ko'radi."""
    resolved = cli if cli is not None else _resolve_hermes_cli()
    if not resolved:
        return []
    prompt = (
        f"Rasm fayli: {image_path}\n"
        "Avval shu rasmni vision_analyze tool bilan ochib ko'r, so'ng quyidagi topshiriqni bajar.\n\n"
        + build_prompt(brief)
    )
    return [resolved, "-z", prompt, "-t", "vision", "--ignore-rules"]


def _run_cli(argv: List[str], timeout: float) -> Dict[str, Any]:
    """Ochiq CLI chaqiruvi: muvaffaqiyatda `stdout`, xatoda `error`."""
    try:
        proc = subprocess.run(
            argv,
            stdin=subprocess.DEVNULL,  # aks holda CLI ota-jarayon stdin'ini kutib qotadi
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"returncode": -1, "stdout": "", "stderr": "", "error": f"vizual tanqid timeout ({timeout:g}s)"}
    except OSError as exc:
        return {"returncode": -1, "stdout": "", "stderr": "", "error": f"CLI ishga tushmadi: {exc}"}
    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout or "",
        "stderr": (proc.stderr or "")[-500:],
    }


def review(
    image_path: str,
    brief: str = "",
    timeout: Optional[float] = None,
    runner: Optional[Callable[[List[str], float], Dict[str, Any]]] = None,
    model: Optional[str] = None,
    fallback_runner: Optional[Callable[[List[str], float], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Rasmni ko'rib `{score, verdict, defects}` yoki `{error}` qaytaradi.

    `runner` — testlar uchun stub: `runner(argv, timeout) -> {"returncode", "stdout", ...}`.
    `fallback_runner` — zaxira tanqidchi (agy) uchun stub; faqat testlarda kerak.
    Xato hech qachon PASS ga aylanmaydi: `score` yo'q bo'lsa `error` kaliti bo'ladi.
    """
    started = time.time()
    base: Dict[str, Any] = {
        "image": os.path.abspath(image_path) if image_path else "",
        "model": (model or model_name()),
        "min_score": round(min_score(), 1),
    }

    def _fail(message: str) -> Dict[str, Any]:
        return {**base, "error": message[:400], "seconds": round(time.time() - started, 2)}

    if not image_path or not os.path.isfile(image_path):
        return _fail(f"rasm topilmadi: {image_path!r}")
    if not _looks_like_image(image_path):
        return _fail(f"rasm bo'sh yoki o'qilmaydi: {os.path.basename(image_path)}")

    limit = review_timeout(timeout)

    def _attempt(argv: List[str], run: Callable[[List[str], float], Dict[str, Any]], attempt_timeout: float):
        """Bitta tanqidchi chaqiruvi: muvaffaqiyatda (normalized, ''), xatoda (None, sabab)."""
        try:
            result = run(argv, attempt_timeout)
        except Exception as exc:  # noqa: BLE001 - stub/CLI istalgan xato bersin, jim PASS yo'q
            return None, f"CLI xatosi: {type(exc).__name__}: {exc}"
        if not isinstance(result, dict):
            return None, "CLI natijasi dict emas (runner shartnomasi buzildi)"
        if result.get("error"):
            return None, str(result["error"])
        if int(result.get("returncode") or 0) != 0:
            stderr = str(result.get("stderr") or "").strip()[-200:]
            return None, f"CLI xato kodi {result.get('returncode')}: {stderr}"
        payload = _extract_json(str(result.get("stdout") or ""))
        if payload is None:
            return None, "tanqidchi JSON qaytarmadi"
        try:
            return normalize(payload), ""
        except ValueError as exc:
            return None, f"tanqidchi JSON noto'g'ri: {exc}"

    # Stub runner berilgan bo'lsa CLI o'rnatilgani shart emas (CI kabi muhitlarda
    # `opencode` yo'q): argv "opencode" nomi bilan quriladi, chaqiruvni runner bajaradi.
    cli = _resolve_cli()
    if not cli and runner is None:
        primary_argv: List[str] = []
        error = "vizual tanqid CLI topilmadi (opencode o'rnatilmagan yoki CONDUIT_VISUAL_CLI noto'g'ri)"
    else:
        primary_argv = build_command(os.path.abspath(image_path), brief, model=model,
                                     cli=cli or "opencode")
        normalized, error = _attempt(primary_argv, runner or _run_cli, limit)
        if normalized is not None:
            return {**base, **normalized, "seconds": round(time.time() - started, 2)}

    # 92.13: asosiy tanqidchi (opencode) kvota/xato bilan yiqildi — zaxira (agy) bilan urinamiz.
    fb_cli = _resolve_fallback_cli() if (runner is None or fallback_runner is not None) else None
    if fb_cli:
        fb_model = (os.environ.get("CONDUIT_VISUAL_FALLBACK_MODEL") or "").strip() or None
        fb_argv = build_fallback_command(os.path.abspath(image_path), brief, cli=fb_cli, model=fb_model)
        # agy rasmni Read tool bilan o'qiydi — sekinroq (katta PNG da 60-90s):
        # 120s limit ba'zan yetmay qolardi (sculptor 2026-12-18: timeout 120s).
        fb_limit = max(limit, 180.0)
        fb_normalized, fb_error = _attempt(fb_argv, fallback_runner or _run_cli, fb_limit)
        if fb_normalized is not None:
            return {
                **base, **fb_normalized,
                "model": f"agy/{fb_model}" if fb_model else "agy",
                "fallback": True,
                "primary_error": error[:200],
                "seconds": round(time.time() - started, 2),
            }
        error = f"{error}; zaxira tanqidchi (agy) ham xato: {fb_error}"

    # 2026-12-23: agy ham yiqilsa (kredit tugagan) — Hermes CLI (vision toolset).
    hm_cli = _resolve_hermes_cli() if (runner is None or fallback_runner is not None) else None
    if hm_cli:
        hm_argv = build_hermes_command(os.path.abspath(image_path), brief, cli=hm_cli)
        # O'lchandi: hermes -z + vision_analyze katta PNG da ~240s (240s limitga urilgan edi).
        hm_limit = max(limit, 420.0)
        hm_normalized, hm_error = _attempt(hm_argv, fallback_runner or _run_cli, hm_limit)
        if hm_normalized is not None:
            return {
                **base, **hm_normalized,
                "model": "hermes",
                "fallback": True,
                "primary_error": error[:200],
                "seconds": round(time.time() - started, 2),
            }
        error = f"{error}; hermes tanqidchi ham xato: {hm_error}"

    return _fail(error)


def describe(record: Dict[str, Any]) -> str:
    """Log uchun qisqa tavsif."""
    if record.get("error"):
        return f"xato: {str(record['error'])[:160]}"
    defects = record.get("defects") or []
    tail = f"; nuqsonlar: {', '.join(str(d)[:60] for d in defects[:3])}" if defects else ""
    return f"ball {record.get('score')}/{record.get('min_score')} ({record.get('verdict')}){tail}"


def pick_image(workspace_dir: str) -> str:
    """Vazifa papkasidagi eng mazmunli rasm: hero render birinchi, keyin yangi PNG/JPG."""
    if not workspace_dir or not os.path.isdir(workspace_dir):
        return ""
    preferred = ("render_snapshot.png", "render.png", "screenshot.png", "preview.png")
    for name in preferred:
        candidate = os.path.join(workspace_dir, name)
        if os.path.isfile(candidate) and _looks_like_image(candidate):
            return candidate
    candidates: List[tuple] = []
    for entry in os.listdir(workspace_dir):
        if not entry.lower().endswith(IMAGE_EXTS):
            continue
        candidate = os.path.join(workspace_dir, entry)
        if not os.path.isfile(candidate):
            continue
        try:
            candidates.append((os.stat(candidate).st_mtime_ns, candidate))
        except OSError:
            continue
    for _mtime, candidate in sorted(candidates, reverse=True):
        if _looks_like_image(candidate):
            return candidate
    return ""


# ---------------------------------------------------------------------------
# Flagship v2: cheklangan tanqid -> tuzatish -> qayta probe halqasi (1-2 iter)
# ---------------------------------------------------------------------------

def critique_and_patch(
    images: List[str],
    brief: str,
    apply_patch: Callable[[List[str], int], Optional[List[str]]],
    reprobe: Optional[Callable[[], List[str]]] = None,
    max_iterations: int = 2,
    runner: Optional[Callable[[List[str], float], Dict[str, Any]]] = None,
    min_accept: Optional[float] = None,
) -> Dict[str, Any]:
    """Vizual tanqid halqasi: 1-2 marta tanqid -> patch -> qayta probe.

    `images` — tekshiriladigan skrinshotlar; `apply_patch(defects, iteration)`
    nuqsonlar bo'yicha tuzatish qo'llaydi va yangi rasmlar ro'yxatini qaytaradi;
    `reprobe()` (ixtiyoriy) yangi skrinshotlar ro'yxatini qaytaradi.
    Vision CLI mavjud bo'lmasa halol `cli_unavailable` qaytadi — soxta PASS yo'q.
    """
    threshold = min_accept if min_accept is not None else min_score()
    record: Dict[str, Any] = {
        "ok": False,
        "iterations": 0,
        "max_iterations": max(1, min(2, int(max_iterations or 1))),
        "score": None,
        "history": [],
        "cli_unavailable": False,
        "error": "",
    }
    current = [path for path in (images or []) if path and os.path.isfile(path)]
    if not current:
        record["error"] = "tekshiriladigan skrinshot yo'q"
        return record
    for iteration in range(1, record["max_iterations"] + 1):
        record["iterations"] = iteration
        result = review(current[0], brief, runner=runner)
        entry = {
            "iteration": iteration,
            "image": current[0],
            "score": result.get("score"),
            "verdict": result.get("verdict"),
            "defects": list(result.get("defects") or []),
            "error": result.get("error") or "",
        }
        record["history"].append(entry)
        if result.get("error"):
            record["error"] = str(result["error"])
            if "CLI topilmadi" in record["error"] or "topilmadi" in record["error"]:
                record["cli_unavailable"] = True
            return record
        record["score"] = result.get("score")
        if result.get("verdict") == "accept" and float(result.get("score") or 0) >= threshold:
            record["ok"] = True
            return record
        if iteration >= record["max_iterations"]:
            break
        defects = list(result.get("defects") or [])
        try:
            patched = apply_patch(defects, iteration)
        except Exception as exc:  # noqa: BLE001 - patch xatosi halqa natijasida ko'rinadi
            record["error"] = f"patch xatosi: {type(exc).__name__}: {exc}"
            return record
        if reprobe is not None:
            try:
                current = [path for path in (reprobe() or []) if path and os.path.isfile(path)]
            except Exception as exc:  # noqa: BLE001
                record["error"] = f"reprobe xatosi: {type(exc).__name__}: {exc}"
                return record
        elif patched:
            current = list(patched)
    record["error"] = "vizual sifat chegarasidan past (maksimal urinishlardan keyin)"
    return record
