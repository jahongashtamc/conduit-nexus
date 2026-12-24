"""Markaziy dalil darvozasi.

Agent o'zining ``VERDICT: PASS`` matniga ishonib yakuniy holat yozilishi
soxta PASS ga olib kelardi (task_c444c18b). Bu modul yakuniy PASS ni faqat
diskdagi, joriy vazifaga tegishli, tekshirilgan artefaktlar bilan tasdiqlaydi.
Barcha yakuniy PASS yozuvlari shu yerning ``finalize_task`` funksiyasidan
o'tishi shart.
"""
from __future__ import annotations

import hashlib
import html
import json
import logging
import os
import re
import shutil
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

import app_adapter
import agent_rubric
import verdict
import visual_review

TASK_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
THREE_D_MARKERS = (
    "3d", "blender", "glb", "gltf", "render", "mesh",
    "sahna", "scene", "model", "modellash", "modellash",
)
FAIL_MARKERS = (
    "xato", "error", "failed", "bajarilmadi", "topilmadi",
    "not found", " blockade", "bloklandi", "no model",
)
MODEL_KEYS = ("model", "glb", "model_path", "glb_path", "output_model")
RENDER_KEYS = ("render", "blender_render", "render_path", "screenshot", "render_snapshot")
VIEW_KEYS = ("views", "renders", "render_views", "view_paths", "view_images")
# 92.8: designer endi SVG o'rniga HTML/CSS mockup topshiradi.
MOCKUP_KEYS = ("mockup", "mockup_path", "mockup_html", "html", "html_path")
MOCKUP_EXTS = (".html", ".htm")
MODEL_EXTS = (".glb", ".gltf", ".fbx", ".obj", ".stl", ".blend")
RENDER_EXTS = (".png", ".jpg", ".jpeg", ".webp")
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
VIDEO_EXTS = (".mp4", ".webm", ".mov", ".mkv")
ANIM_EXTS = (".gif", ".mp4", ".webm")
AUDIO_EXTS = (".wav", ".mp3", ".ogg", ".m4a")
TEXT_EXTS = (".md", ".json", ".txt")

IMAGE_KEYS = ("image", "image_path", "painting", "output", "file", "render", "screenshot")
VIDEO_KEYS = ("video", "video_path", "mp4", "output", "file")
ANIM_KEYS = ("animation", "animation_path", "gif", "output", "file")
AUDIO_KEYS = ("audio", "audio_path", "voice", "wav", "output", "file")
TEXT_KEYS = ("draft", "markdown", "markdown_path", "report", "report_path",
             "json", "blocks", "blocks_json_path", "payload_path", "output", "file",
             "spec", "spec_path")

LOGGER = logging.getLogger("conduit.evidence_gate")


def _workspace(workspace: str) -> str:
    if not workspace or not os.path.isdir(workspace):
        raise ValueError(f"Dalil darvozasi: workspace papkasi topilmadi: {workspace}")
    return os.path.abspath(workspace)


def _evidence_dir(workspace: str, task_id: str) -> str:
    if not TASK_ID_RE.match(task_id or ""):
        raise ValueError(f"Dalil darvozasi: noto'g'ri vazifa ID: {task_id!r}")
    return os.path.join(_workspace(workspace), "evidence", task_id)


def mark_task_start(task_id: str, workspace: str) -> str:
    """Vazifa boshlanishining server tomonidan yozilgan belgisi.

    Soat/fayl vaqti farqiga tayanmaslik uchun ``time.time_ns`` va
    ``st_mtime_ns`` ishlatiladi; DB dagi ISO matn parsed qilinmaydi.
    """
    dest = _evidence_dir(workspace, task_id)
    os.makedirs(dest, exist_ok=True)
    marker = os.path.join(dest, ".start")
    payload = {
        "task_id": task_id,
        "started_ns": time.time_ns(),
        "nonce": uuid.uuid4().hex,
    }
    with open(marker, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)
    return marker


def _start_ns(task_id: str, workspace: str) -> Optional[int]:
    marker = os.path.join(_evidence_dir(workspace, task_id), ".start")
    try:
        with open(marker, "r", encoding="utf-8") as fh:
            value = int(json.load(fh)["started_ns"])
        return value
    except (OSError, ValueError, KeyError, TypeError):
        return None


def task_start_ns(task_id: str, workspace: str) -> Optional[int]:
    """Boshqa modullar uchun ochiq marker o'qish interfeysi."""
    try:
        return _start_ns(task_id, workspace)
    except (ValueError, OSError):
        return None


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _fixture_hashes(workspace: str) -> set:
    """Testlar yaratgan SUN'iy artefaktlar hashlari — PASS bo'la olmaydi."""
    hashes = set()
    raw = os.environ.get("CONDUIT_TEST_FIXTURE_HASHES", "")
    hashes.update(h.strip().lower() for h in raw.split(",") if h.strip())
    fixture_file = os.path.join(_workspace(workspace), "evidence", ".fixture_hashes")
    try:
        with open(fixture_file, "r", encoding="utf-8") as fh:
            for line in fh:
                value = line.strip().lower()
                if value:
                    hashes.add(value)
    except OSError as exc:
        LOGGER.debug("fixture hash fayli o'qilmadi (%s): %s", fixture_file, exc)
    return hashes


def _find_nested_workspace_file(base: str, name: str) -> Optional[str]:
    """Workspace ichidagi ma'lum artefakt papkalaridan faylni topadi.

    Inspector skrinshotlari `.agent-studio/captures/` ichida yotadi; agent
    ko'pincha faqat fayl nomini yozadi. Faqat workspace ichida, `history/`
    va `evidence/`dan tashqarida qidiramiz.
    """
    skip = {".git", "node_modules", "history", "evidence", ".next", "__pycache__"}
    best: Optional[Tuple[float, str]] = None
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d.lower() not in skip]
        if name not in files:
            continue
        candidate = os.path.realpath(os.path.join(root, name))
        try:
            if os.path.commonpath((base, candidate)) != base or not os.path.isfile(candidate):
                continue
            mtime = os.path.getmtime(candidate)
        except OSError:
            continue
        if best is None or mtime > best[0]:
            best = (mtime, candidate)
    return best[1] if best else None


def _task_scope_dir(ws: str, task_id: str) -> str:
    """Joriy vazifaning alohida papkasi bo'lsa, uning real yo'lini qaytaradi.

    Papka faqat CLI agent yo'lida (`workspace_manager.get_task_workspace`) yaratiladi.
    Instrument agentlar (`inst_*`) agent papkasida ishlaydi — ularda cheklov yo'q.
    """
    safe = "".join(ch for ch in (task_id or "") if ch.isalnum() or ch in ("_", "-"))[:64]
    if not safe:
        return ""
    candidate = os.path.join(ws, "tasks", safe)
    return os.path.realpath(candidate) if os.path.isdir(candidate) else ""


def _resolve_artifact(path: object, workspace: str, task_id: str) -> str:
    if not isinstance(path, str) or not path.strip():
        raise ValueError("Dalil yo'li ko'rsatilmagan.")
    candidate = path.strip().replace("\\", "/")
    if candidate.startswith(("http://", "https://", "data:")):
        raise ValueError("3D dalil uchun URL emas, diskdagi fayl kerak.")
    ws = _workspace(workspace)
    # Agentlar ko'pincha faqat fayl nomini yozadi — workspace ichidan qidiramiz.
    base = os.path.realpath(ws)
    scope = _task_scope_dir(base, task_id)
    search_base = scope or base
    if os.path.isabs(candidate):
        resolved = os.path.realpath(candidate)
        explicit_abs = True
    else:
        explicit_abs = False
        name = os.path.basename(candidate)
        resolved = os.path.realpath(os.path.join(search_base, name))
        if not os.path.isfile(resolved):
            nested = _find_nested_workspace_file(search_base, name)
            if nested:
                resolved = nested
        if not os.path.isfile(resolved) and scope:
            # Agent ishni workspace ildiziga yozgan bo'lishi mumkin (masalan
            # Blender renderi `workspaces/<agent>/render_snapshot.png`).
            root_candidate = os.path.realpath(os.path.join(base, name))
            if os.path.isfile(root_candidate):
                resolved = root_candidate
    if os.path.commonpath((base, resolved)) != base:
        raise ValueError(f"Dalil workspace tashqarisida: {candidate}")
    tasks_root = os.path.realpath(os.path.join(base, "tasks"))
    if explicit_abs:
        # Absolyut yo'l faqat o'z workspace ichida bo'lishi mumkin. Boshqa
        # vazifaning `tasks/<id>/` papkasidan olingan fayl esa dalil bo'la
        # olmaydi: aks holda agent begona vazifa natijasini o'ziniki deb
        # ko'rsatishi mumkin (antifraud; test_task_isolation shuni qulflaydi).
        try:
            in_tasks_tree = os.path.commonpath((tasks_root, resolved)) == tasks_root
            inside_scope = bool(scope) and os.path.commonpath((scope, resolved)) == scope
        except ValueError:
            in_tasks_tree, inside_scope = False, False
        if in_tasks_tree and not inside_scope:
            raise ValueError(
                "Dalil boshqa vazifa papkasida: "
                f"joriy vazifa chegarasi 'tasks/{os.path.basename(scope) if scope else task_id}'"
            )
    elif scope:
        try:
            inside_scope = os.path.commonpath((scope, resolved)) == scope
        except ValueError:
            inside_scope = False
        if not inside_scope:
            raise ValueError(
                "Dalil boshqa vazifa papkasida: "
                f"joriy vazifa chegarasi 'tasks/{os.path.basename(scope)}'"
            )
    rel = os.path.relpath(resolved, base).replace("\\", "/")
    if rel.startswith("history/") or "/history/" in rel:
        raise ValueError(f"Eski history/ artefakti joriy dalil bo'la olmaydi: {rel}")
    if not os.path.isfile(resolved):
        raise ValueError(f"Dalil fayli topilmadi: {rel}")
    parts = os.path.relpath(resolved, base).split(os.sep)
    cursor = base
    for part in parts:
        cursor = os.path.join(cursor, part)
        if os.path.islink(cursor):
            raise ValueError(f"Symlink dalil rad etildi: {rel}")
    return resolved


def _candidate_paths(evidence: Any, keys: tuple, extensions: tuple) -> List[str]:
    result: List[str] = []

    def keep(value: str) -> bool:
        return os.path.splitext(value.split("?", 1)[0].split("#", 1)[0])[1].lower() in extensions

    if isinstance(evidence, dict):
        for key in keys:
            value = evidence.get(key)
            if isinstance(value, str) and value.strip() and keep(value):
                result.append(value.strip())
            elif isinstance(value, (list, tuple)):
                result.extend(str(v) for v in value if str(v).strip() and keep(str(v)))
        # Agentlar dalilni `evidence`, `summary`, `output` kabi turli kalitlarda
        # yuboradi. Barcha matn qiymatlaridan faqat shu turdagi fayl nomlarini
        # ajratamiz — kengaytma filtri PNG'ni model deb olishning oldini oladi.
        blob = " ".join(str(v) for v in evidence.values() if isinstance(v, str))
        for match in re.findall(r"[A-Za-z0-9_.\-]+\.(?:[A-Za-z0-9]+)", blob):
            if keep(match):
                result.append(match)
    if isinstance(evidence, str):
        # Matndan faqat shu turdagi fayllarni ajratamiz: render matni ichidagi
        # PNG model deb qabul qilinmasligi kerak (aynan shu xato PASS bergan).
        for match in re.findall(r"[A-Za-z0-9_.\-]+\.(?:[A-Za-z0-9]+)", evidence):
            if keep(match):
                result.append(match)
    # Takrorlarni olib tashlaymiz, tartib saqlanadi.
    return list(dict.fromkeys(result))


def _load_visual_review(dest: str, evidence: Any) -> Optional[Dict[str, Any]]:
    """92.4: vizual tanqid yozuvi — evidence ichidan yoki evidence/<task>/visual_review.json dan."""
    raw: Any = evidence.get("visual_review") if isinstance(evidence, dict) else None
    if isinstance(raw, dict):
        return raw
    candidates: List[str] = []
    if isinstance(raw, str) and raw.strip():
        candidates.append(raw.strip())
    candidates.append(os.path.join(dest, "visual_review.json"))
    for path in candidates:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            return {"error": f"visual_review.json o'qilmadi: {os.path.basename(path)}"}
        return data if isinstance(data, dict) else {"error": "visual_review.json obyekt emas"}
    return None


def _is_3d(goal: str, evidence: Any) -> bool:
    """3D vazifa faqat aniq belgilar bo'lsa (DEBUG.md 48-bo'lim).

    Ilgari `render` so'zining o'zi 3D deb hisoblanardi: "render/report bilan
    yakunla" degan har qanday vazifa GLB talab qilib, NEEDS_INSPECTION bo'lardi.
    Endi `render` yolg'iz 3D belgisi emas — model/blender belgilari kerak.
    """
    text = (goal or "").lower()
    if isinstance(evidence, dict):
        text += " " + " ".join(str(k) for k in evidence)
    if re.search(r"(?<![a-z0-9])3d(?![a-z0-9])", text):
        return True
    markers = ("blender", "glb", "gltf", "mesh", "polygon", "sculpt", "stl", "fbx", "polycount")
    return any(marker in text for marker in markers)


def _claims_failure(claim: str) -> bool:
    text = (claim or "").lower()
    return any(marker in text for marker in FAIL_MARKERS)


def _apply_limits(path: str, validation: Optional[dict], limits: dict) -> List[str]:
    """Rubrika chegaralarini tekshiradi: min_bytes, min_width, min_seconds va h.k."""
    violations: List[str] = []
    for name, limit in (limits or {}).items():
        metric = agent_rubric.LIMIT_METRICS.get(name)
        if not metric:
            continue
        if metric == "size":
            try:
                value: Any = os.path.getsize(path)
            except OSError:
                value = None
        else:
            value = validation.get(metric) if isinstance(validation, dict) else None
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            continue
        if numeric < float(limit):
            violations.append(f"{metric} {numeric:g} < {float(limit):g}")
    return violations


def _validate_image_artifact(path: str) -> dict:
    """Rasm artefakti: o'lcham, ranglar va bo'sh bo'lmagan kadr."""
    result: Dict[str, Any] = {"valid": False, "issues": []}
    try:
        from PIL import Image

        with Image.open(path) as image:
            width, height = image.size
            colors = image.convert("RGB").getcolors(maxcolors=1_000_000) or []
        result.update(width=width, height=height, colors=len(colors))
        if width < 32 or height < 32:
            result["issues"].append(f"juda kichik: {width}x{height}")
        if len(colors) < 8:
            result["issues"].append(f"juda kam rang: {len(colors)}")
    except (OSError, ValueError) as exc:
        result["issues"].append(f"rasm o'qilmadi: {exc}")
    result["valid"] = not result["issues"]
    return result


def _validate_animation(path: str) -> dict:
    result: Dict[str, Any] = {"valid": False, "issues": []}
    if path.lower().endswith(".gif"):
        try:
            from PIL import Image

            with Image.open(path) as image:
                frames = int(getattr(image, "n_frames", 1))
                width, height = image.size
            result.update(width=width, height=height, frames=frames)
            if frames < 8:
                result["issues"].append(f"juda kam kadr: {frames}")
            if width < 200 or height < 120:
                result["issues"].append(f"juda kichik: {width}x{height}")
        except (OSError, ValueError) as exc:
            result["issues"].append(f"GIF o'qilmadi: {exc}")
    else:
        import tools

        meta = tools._probe_video_meta(path)
        frames = tools._probe_video_frames(path)
        result.update(meta)
        result["frames"] = frames
        if not meta:
            result["issues"].append("video o'qilmadi")
        elif float(meta.get("duration") or 0) < 0.5:
            result["issues"].append("davomiylik 0.5s dan kam")
        if frames and frames < 8:
            result["issues"].append(f"juda kam kadr: {frames}")
    result["valid"] = not result["issues"]
    return result


def _validate_audio_artifact(path: str) -> dict:
    result: Dict[str, Any] = {"valid": False, "issues": []}
    try:
        import wave

        with wave.open(path, "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
        duration = frames / float(rate or 1)
        result.update(frames=frames, sample_rate=rate, duration=round(duration, 3))
        if duration < 0.3:
            result["issues"].append("audio 0.3s dan qisqa")
    except (OSError, EOFError, ValueError) as exc:
        result["issues"].append(f"audio o'qilmadi: {exc}")
    result["valid"] = not result["issues"]
    return result


def _validate_text_artifact(path: str) -> dict:
    result: Dict[str, Any] = {"valid": False, "issues": []}
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError as exc:
        result["issues"].append(f"matn o'qilmadi: {exc}")
        return result
    result["chars"] = len(text.strip())
    if len(text.strip()) < 80:
        result["issues"].append(f"matn juda qisqa: {len(text.strip())} belgi")
    placeholders = ("bu qoralama matni", "## bo'lim", "- bir\n- ikki", "lorem ipsum")
    if any(marker in text.lower() for marker in placeholders):
        result["issues"].append("shablon/bo'sh qoralama matni")
    result["valid"] = not result["issues"]
    return result


_SITE_GOAL_WORDS = ("sayt", "landing", "veb-sayt", "veb sayt", "web sayt")


def _is_site_build_goal(goal: str) -> bool:
    """Vazifa sayt qurishmi (designer `site_build` natijasi: index.html)."""
    low = (goal or "").lower()
    return any(word in low for word in _SITE_GOAL_WORDS)


def _find_site_index(scope: str, started: int, fixture_hashes: set) -> Optional[str]:
    """Vazifa papkasidan yangi `index.html` ni topadi (scope, scope/*, scope/sites/*)."""
    candidates: List[str] = []
    direct = os.path.join(scope, "index.html")
    if os.path.isfile(direct):
        candidates.append(direct)
    for sub in ("", "sites"):
        base = os.path.join(scope, sub) if sub else scope
        if not os.path.isdir(base):
            continue
        try:
            entries = sorted(os.listdir(base))
        except OSError:
            continue
        for entry in entries:
            cand = os.path.join(base, entry, "index.html")
            if os.path.isfile(cand):
                candidates.append(cand)
    for cand in candidates:
        try:
            if os.stat(cand).st_mtime_ns < started - 2_000_000_000:
                continue
            if _sha256(cand) in fixture_hashes:
                continue
            return os.path.realpath(cand)
        except OSError:
            continue
    return None


def _validate_html_page(path: str) -> dict:
    """Sayt sahifasi tekshiruvi (`index.html`): tashqi CSS ham qabul qilinadi.

    92.11 (E2E topdi): sayt vazifasida designer `site_build` bilan to'liq sayt
    qaytaradi — CSS `assets/styles.css` da (inline `<style>` yo'q). Mockup
    validatori buni rad etib, haqiqiy saytni NEEDS_INSPECTION qilib qo'yardi.
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        return {"valid": False, "issues": [f"o'qilmadi: {exc}"]}
    issues: List[str] = []
    size = len(text.encode("utf-8"))
    lowered = text.lower()
    if size < 1500:
        issues.append(f"juda kichik sahifa ({size} B < 1500 B)")
    if "<html" not in lowered or "<body" not in lowered:
        issues.append("HTML sahifa tuzilmasi to'liq emas (html/body kerak)")
    if not ("<style" in lowered or "stylesheet" in lowered or ".css" in lowered):
        issues.append("CSS topilmadi (style yoki stylesheet havolasi kerak)")
    markup = re.sub(r"<(style|script)\b[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
    element_count = len(re.findall(r"<[a-z][a-z0-9]*[\s>]", markup))
    plain = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup))).lower()
    for marker in ("lorem ipsum", "lorem", "namuna matn", "todo", "fixme", "tbd"):
        if re.search(r"(?<![a-z])" + re.escape(marker) + r"(?![a-z])", plain):
            issues.append(f"placeholder matn aniqlandi: {marker}")
    # Flagship v2: statik xavfsizlik va kesilgan CTA tekshiruvi (jim PASS yo'q).
    try:
        import security_guard  # noqa: PLC0415
        for item in security_guard.truncated_text_issues(text):
            issues.append(f"kesilgan CTA/sarlavha matni: {item['text'][:60]}")
        audit = security_guard.audit_web_files({"index.html": text})
        for item in audit.get("issues") or []:
            rule = str(item.get("rule") or "")
            if rule in ("truncated_cta", "eval", "new_function", "innerHTML",
                        "inline_handler", "javascript_url", "secret_leak", "target_blank_rel"):
                detail = str(item.get("detail") or "")[:80]
                issues.append(f"xavfsizlik/sifat auditi ({rule}): {detail}")
    except Exception as exc:  # noqa: BLE001 - audit moduli yiqilsa asosiy validator ishlaydi
        LOGGER.debug("xavfsizlik auditi o'tkazib yuborildi: %s", exc)
    if element_count < 10:
        issues.append(f"juda kam element ({element_count} < 10)")
    return {"valid": not issues, "issues": issues, "bytes": size, "elements": element_count,
            "visible_chars": len(plain)}


def _validate_html_mockup(path: str) -> dict:
    """92.8: designer HTML mockup tekshiruvi — tuzilma bor, placeholder yo'q.

    Style/skript va base64 data-URI ichidagi belgilar hisobga olinmaydi:
    faqat foydalanuvchi ko'radigan matn tekshiriladi.
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        return {"valid": False, "issues": [f"o'qilmadi: {exc}"]}
    issues: List[str] = []
    size = len(text.encode("utf-8"))
    lowered = text.lower()
    if size < 3000:
        issues.append(f"juda kichik HTML ({size} B < 3000 B)")
    if "<html" not in lowered or "<style" not in lowered or "<body" not in lowered:
        issues.append("HTML/CSS tuzilmasi to'liq emas (html/style/body kerak)")
    markup = re.sub(r"<(style|script)\b[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
    markup = re.sub(r"data:[^\"'\s)]+", " ", markup)
    element_count = len(re.findall(r"<[a-z][a-z0-9]*[\s>]", markup))
    visible = re.sub(r"<[^>]+>", " ", markup)
    plain = re.sub(r"\s+", " ", html.unescape(visible)).lower()
    for marker in ("lorem ipsum", "lorem", "namuna matn", "todo", "fixme", "tbd"):
        if re.search(r"(?<![a-z])" + re.escape(marker) + r"(?![a-z])", plain):
            issues.append(f"placeholder matn aniqlandi: {marker}")
    if re.search(r"\bplaceholder\s*=", lowered):
        issues.append("placeholder atributi aniqlandi (real matn kerak)")
    if element_count < 10:
        issues.append(f"juda kam element ({element_count} < 10)")
    return {"valid": not issues, "issues": issues, "bytes": size, "elements": element_count,
            "visible_chars": len(plain)}


def _validate_json_report(path: str) -> dict:
    result: Dict[str, Any] = {"valid": False, "issues": []}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        result["issues"].append(f"JSON o'qilmadi: {exc}")
        return result
    result["keys"] = sorted(data)[:20] if isinstance(data, dict) else []
    if not isinstance(data, dict):
        result["issues"].append("JSON obyekt emas")
    elif "files_scanned" in data and int(data.get("files_scanned") or 0) <= 0:
        result["issues"].append("fayl skanerlanmagan")
    result["valid"] = not result["issues"]
    return result


def _check_goal(goal: str, evidence: dict, started_ns: Optional[int]) -> dict:
    """Mavjud tools.check_goal evaluatorini marker vaqti bilan chaqiradi."""
    import tools

    env_key = "CONDUIT_TASK_STARTED_AT"
    previous = os.environ.get(env_key)
    if started_ns is not None:
        os.environ[env_key] = str(started_ns / 1_000_000_000)
    try:
        return tools.tool_check_goal(goal, json.dumps(evidence))
    finally:
        if previous is None:
            os.environ.pop(env_key, None)
        else:
            os.environ[env_key] = previous


def finalize_task(task_id: str, claim: str, evidence: Any, goal: str, workspace: str) -> Dict[str, Any]:
    """Yakuniy PASS/FAIL/NEEDS_INSPECTION hukmini qaytaradi.

    Hech qachon artefakt yaratmaydi: faqat mavjud fayllarni o'qiydi, tekshiradi
    va tasdiqlangan nusxalarini ``evidence/<task_id>/`` ga nusxalaydi.
    """
    normalized = (claim or "FAIL").strip().upper()
    if normalized.startswith("NEEDS_INSPECTION"):
        return {
            "status": "NEEDS_INSPECTION",
            "evidence": "NEEDS_INSPECTION: agent qo'shimcha tekshiruv talab qildi.",
            "report": {"task_id": task_id, "claim": claim, "verdict": "NEEDS_INSPECTION"},
        }
    is_pass = normalized == "PASS" or normalized.startswith(("PASS:", "PASS "))
    if not is_pass or _claims_failure(claim):
        return {
            "status": "FAIL",
            "evidence": f"FAIL: {str(evidence or claim)[:300]}",
            "report": {"task_id": task_id, "claim": claim, "verdict": "FAIL"},
        }

    ws = _workspace(workspace)
    dest = _evidence_dir(ws, task_id)
    started = _start_ns(task_id, ws)
    fixture_hashes = _fixture_hashes(ws)
    issues: List[str] = []
    checks: List[str] = []
    report: Dict[str, Any] = {
        "task_id": task_id,
        "claim": claim,
        "goal": goal,
        "checked_at_ns": time.time_ns(),
        "started_ns": started,
        "marker_found": started is not None,
        "workspace": os.path.relpath(ws, os.path.dirname(ws)).replace("\\", "/"),
        "checks": checks,
        "issues": issues,
    }
    need_3d = _is_3d(goal or "", evidence) or os.path.basename(os.path.normpath(workspace)) == "inst_blender"
    os.makedirs(dest, exist_ok=True)
    copied: Dict[str, Dict[str, Any]] = {}

    def inspect(kind: str, keys: tuple, extensions: tuple,
                validator=None, prefer=None) -> Optional[str]:
        chosen: Optional[str] = None
        rejected: List[str] = []
        for raw in _candidate_paths(evidence, keys, extensions):
            try:
                path = _resolve_artifact(raw, ws, task_id)
            except ValueError as exc:
                rejected.append(f"{kind}: {exc}")
                continue
            if os.path.splitext(path)[1].lower() not in extensions:
                rejected.append(f"{kind}: noto'g'ri fayl turi: {os.path.basename(path)}")
                continue
            if prefer is not None and not prefer(path):
                rejected.append(f"{kind}: kirish/eskirgan fayl rad etildi: {os.path.basename(path)}")
                continue
            digest = _sha256(path)
            if digest in fixture_hashes:
                rejected.append(f"{kind}: test fixturasi hash'i rad etildi ({digest[:12]}).")
                continue
            if started is not None and os.stat(path).st_mtime_ns < started - 2_000_000_000:
                rejected.append(f"{kind}: fayl vazifa boshlanishidan oldin yaratilgan.")
                continue
            validation = validator(path) if validator is not None else None
            if validation is not None:
                report[f"{kind}_validation"] = validation
                if not validation.get("valid"):
                    rejected.extend(f"{kind}: {item}" for item in validation.get("issues", []))
                    continue
            limits = (rubric.get("limits") or {}).get(kind) or {}
            if limits:
                violations = _apply_limits(path, validation, limits)
                if violations:
                    rejected.extend(f"{kind}: chegara: {item}" for item in violations)
                    continue
            chosen = path
            copied[kind] = {
                "source": os.path.relpath(path, ws).replace("\\", "/"),
                "size": os.path.getsize(path),
                "sha256": digest,
                "mtime_ns": os.stat(path).st_mtime_ns,
            }
            checks.append(f"{kind}: fayl mavjud, yangi, workspace ichida, hash hisoblandi.")
            break
        if chosen is None and rejected:
            # Faqat mos nomzod topilmasa sabablarni ko'rsatamiz. Aks holda
            # eski nomzodning xatosi yangi, to'g'ri artefaktni bloklab qo'yardi.
            issues.extend(rejected)
        return chosen

    agent_name = os.path.basename(os.path.normpath(ws))
    # Kernel `super_agent`, agent katalogi esa `superagent` nomini ishlatadi.
    # Alias bo'lmasa superagent uchun artefakt talabi umuman qo'llanmasdan
    # bo'sh PASS o'tib ketardi.
    agent_name = {"super_agent": "superagent"}.get(agent_name, agent_name)
    # Scout har doim ko'rinadigan natija (skrinshot) qoldirishi shart. Aks
    # holda matn-only "PASS" haqiqiy brauzer ishini isbotlamaydi. Skill testi
    # esa brauzer ochmaydi, shuning uchun bu talabdan ozod.
    is_skill_test = (task_id or "").startswith("skilltest_")
    need_visual = need_3d or (
        agent_name in {"scout", "inst_figma", "designer", "inspector", "inst_web"}
        and not is_skill_test
    )

    try:
        rubric = agent_rubric.load(agent_name)
    except agent_rubric.RubricError as exc:
        rubric = {"limits": {}, "require_manifest": False, "kinds": (), "source": "broken"}
        issues.append(f"rubric.json noto'g'ri: {exc}")
    report["rubric"] = {
        "source": rubric.get("source"),
        "require_manifest": bool(rubric.get("require_manifest")),
    }

    # 3D bo'lmagan boshqa agentlarda `screenshot` ko'pincha URL bo'ladi; uni
    # disk artefakti deb tekshirish noto'g'ri NEEDS_INSPECTION beradi.
    render = inspect("render", RENDER_KEYS, RENDER_EXTS) if need_visual else None
    model = inspect("model", MODEL_KEYS, MODEL_EXTS) if need_3d else None
    if need_3d and not model and started is not None:
        # Agent matnida GLB nomini yozmasa ham, shu vazifa davomida workspace
        # ildizida yaratilgan haqiqiy GLB/GLTF eksportini topamiz. Aks holda
        # Blender muvaffaqiyatli render qilib, model faylini qoldirsa ham
        # "model dalili yo'q" degan noto'g'ri NEEDS_INSPECTION chiqardi.
        discovered: List[Tuple[int, str]] = []
        discovery_dir = _task_scope_dir(ws, task_id) or ws
        for name in os.listdir(discovery_dir):
            if not name.lower().endswith((".glb", ".gltf")):
                continue
            candidate = os.path.join(discovery_dir, name)
            try:
                if not os.path.isfile(candidate):
                    continue
                mtime_ns = os.stat(candidate).st_mtime_ns
                if mtime_ns < started - 2_000_000_000:
                    continue
                if _sha256(candidate) in fixture_hashes:
                    continue
            except OSError:
                continue
            discovered.append((mtime_ns, candidate))
        if discovered:
            model = max(discovered)[1]
            checks.append(f"model: vazifa papkasidan topildi: {os.path.basename(model)}")
    if need_visual:
        if started is None:
            issues.append(f"{agent_name} dalili uchun vazifa boshlanish belgisi (.start) topilmadi.")
        if not render:
            if need_3d:
                issues.append("3D vazifa uchun haqiqiy render (PNG) dalili topilmadi.")
            else:
                issues.append(f"{agent_name} vazifasi uchun haqiqiy skrinshot (PNG/JPG) topilmadi.")
        if render:
            render_check = app_adapter.validate_render_image(render)
            report["render_validation"] = render_check
            if not render_check.get("valid"):
                issues.extend(f"render: {x}" for x in render_check.get("issues", []))
    if need_3d:
        if not model:
            issues.append("3D vazifa uchun haqiqiy model (GLB) dalili topilmadi.")
        if model:
            model_check = app_adapter.inspect_model_file(model)
            report["model_validation"] = model_check
            if model.lower().endswith((".glb", ".gltf")):
                if int(model_check.get("triangles") or 0) <= 0:
                    issues.append(f"model: poligon yo'q: {model_check.get('error') or model_check}")
            else:
                issues.append("model: GLB/GLTF eksporti talab qilinadi.")
            if model_check.get("error"):
                issues.append(f"model: o'qilmadi: {model_check['error']}")

    # 92.3: 3D vazifada kamida 2 xil VALID ko'rinish (view) bo'lsin: bitta kadr
    # model sifatini isbotlamaydi. Ko'rinishlar evidence ichidan (render/views
    # kalitlari yoki matndagi *.png nomlari) yig'iladi va har biri mustaqil
    # tekshiriladi (o'lcham, bo'sh emas, yangi, workspace ichida).
    valid_views: List[Tuple[str, Dict[str, Any]]] = []
    if need_3d:
        seen_views = set()
        for raw_view in _candidate_paths(evidence, RENDER_KEYS + VIEW_KEYS, RENDER_EXTS):
            try:
                view_path = _resolve_artifact(raw_view, ws, task_id)
            except ValueError:
                continue
            real_view = os.path.realpath(view_path)
            if real_view in seen_views or not os.path.isfile(view_path):
                continue
            if started is not None and os.stat(view_path).st_mtime_ns < started - 2_000_000_000:
                continue
            if _sha256(view_path) in fixture_hashes:
                continue
            view_check = app_adapter.validate_render_image(view_path)
            if not view_check.get("valid"):
                continue
            seen_views.add(real_view)
            valid_views.append((view_path, view_check))
        report["views"] = [
            {
                "source": os.path.relpath(vp, ws).replace("\\", "/"),
                "width": vc.get("width"),
                "height": vc.get("height"),
                "sha256": _sha256(vp),
            }
            for vp, vc in valid_views
        ]
        if len(valid_views) < 2:
            issues.append(
                f"3D vazifa uchun kamida 2 ta haqiqiy ko'rinish (view) kerak: valid {len(valid_views)}."
            )
        model_info = report.get("model_validation") or {}
        report["quality"] = {
            "triangles": int(model_info.get("triangles") or 0),
            "parts": int(model_info.get("meshes") or 0),
            "materials": int(model_info.get("materials") or 0),
            "views": len(valid_views),
            "resolution": [valid_views[0][1].get("width"), valid_views[0][1].get("height")] if valid_views else [],
        }
        if isinstance(evidence, dict) and isinstance(evidence.get("quality"), dict):
            report["quality_passport"] = evidence["quality"]

    # 92.4: vizual tanqid — sculptor/designer vazifasi review yozuvisiz yoki
    # o'tish ballidan past ball bilan PASS olmaydi (jim PASS yo'q).
    if visual_review.review_required(agent_name):
        review = _load_visual_review(dest, evidence)
        report["visual_review"] = review
        if review is None:
            issues.append(f"{agent_name}: vizual tanqid yozuvi (visual_review.json) topilmadi.")
        elif review.get("error"):
            issues.append(f"visual_review: {str(review['error'])[:160]}")
        else:
            threshold = visual_review.min_score()
            try:
                score_value = float(review.get("score"))
            except (TypeError, ValueError):
                score_value = None
            if score_value is None:
                issues.append("visual_review: ball (score) yozilmagan.")
            elif score_value < threshold:
                issues.append(
                    f"visual_review: ball {score_value:g} < {threshold:g} — vizual sifat yetarli emas."
                )
            else:
                checks.append(f"visual_review: ball {score_value:g} >= {threshold:g}.")
                report["visual_review_score"] = score_value

    def require(kind: str, keys: tuple, extensions: tuple, validator,
                message: str, prefer=None, dest_name: Optional[str] = None) -> Optional[str]:
        path = inspect(kind, keys, extensions, validator=validator, prefer=prefer)
        if not path:
            issues.append(message)
            return None
        ext = os.path.splitext(path)[1].lower() or ".bin"
        destination = os.path.join(dest, dest_name or f"{kind}{ext}")
        try:
            shutil.copy2(path, destination)
            copied[kind]["copy"] = os.path.relpath(destination, ws).replace("\\", "/")
        except OSError as exc:
            issues.append(f"{kind}: nusxa ko'chirilmadi: {exc}")
        return path

    def _not_input_video(path: str) -> bool:
        lowered = path.lower()
        return not any(part in lowered for part in ("demo_clips", "clip_red", "clip_blue", "/input"))

    # Har bir agent o'z ishining HAQIQIY mahsulotini qoldirishi shart. Matn-only
    # PASS endi hech qayerda o'tmaydi: painter rasm, animator animatsiya,
    # editor video, notion/slack qoralama, sentinel hisobot, voice audio.
    # 92.8: designer #1 mahsuloti — HTML/CSS mockup (SVG emas). Dalilda yoki
    # vazifa papkasida `mockup.html` bo'lishi va placeholder matnsiz bo'lishi shart.
    if agent_name == "designer":
        # 92.11: sayt vazifasi (site_build -> index.html) va dizayn vazifasi
        # (figma_sync -> mockup.html) ajratiladi. Ilgari sayt ham mockup.html
        # talab qilib, haqiqiy sayt NEEDS_INSPECTION bo'lib qolardi.
        site_task = _is_site_build_goal(goal)
        html_kind = "site" if site_task else "mockup"
        html_name = "index.html" if site_task else "mockup.html"
        html_keys = MOCKUP_KEYS
        html_validator = _validate_html_page if site_task else _validate_html_mockup
        if started is not None:
            candidates = _candidate_paths(evidence, html_keys, MOCKUP_EXTS)
            need_discovery = not candidates
            if site_task and candidates:
                need_discovery = "index.html" not in [os.path.basename(c).lower() for c in candidates]
            if need_discovery:
                discovery_dir = _task_scope_dir(ws, task_id) or ws
                discovered = ""
                if site_task:
                    discovered = _find_site_index(discovery_dir, started, fixture_hashes) or ""
                else:
                    for name in ("mockup.html",):
                        candidate = os.path.join(discovery_dir, name)
                        try:
                            fresh = (
                                os.path.isfile(candidate)
                                and os.stat(candidate).st_mtime_ns >= started - 2_000_000_000
                                and _sha256(candidate) not in fixture_hashes
                            )
                        except OSError:
                            fresh = False
                        if fresh:
                            discovered = candidate
                            break
                if discovered:
                    checks.append(f"{html_kind}: vazifa papkasidan topildi: {os.path.basename(discovered)}")
                    if isinstance(evidence, dict):
                        evidence = dict(evidence)
                        evidence[html_kind] = discovered
                    elif isinstance(evidence, str) and site_task:
                        # Matn dalilga faqat fayl nomi qo'shiladi — _resolve_artifact
                        # uni vazifa papkasi ichidan (nested) topadi.
                        evidence = evidence + " index.html"
                    elif isinstance(evidence, str):
                        evidence = evidence + f" {os.path.basename(discovered)}"
        require(html_kind, html_keys, MOCKUP_EXTS, html_validator,
                ("designer uchun HTML sayt sahifasi (index.html) topilmadi." if site_task
                 else "designer uchun HTML mockup (mockup.html) topilmadi."),
                dest_name=html_name,
                prefer=((lambda p: os.path.basename(p).lower() == "index.html") if site_task else None))
    if agent_name == "painter":
        require("image", IMAGE_KEYS, IMAGE_EXTS, _validate_image_artifact,
                "painter uchun haqiqiy rasm (PNG/JPG) topilmadi.")
    if agent_name in {"animator", "inst_video"}:
        require("animation", VIDEO_KEYS + ANIM_KEYS, ANIM_EXTS, _validate_animation,
                f"{agent_name} uchun haqiqiy GIF/MP4 topilmadi.")
    if agent_name == "editor":
        require("video", VIDEO_KEYS, VIDEO_EXTS, _validate_animation,
                "editor uchun haqiqiy montaj MP4 topilmadi.",
                prefer=_not_input_video)
    if agent_name == "notion":
        require("draft", TEXT_KEYS, (".md",), _validate_text_artifact,
                "notion uchun mazmunli Markdown qoralama topilmadi.")
        require("blocks", TEXT_KEYS, (".json",), _validate_json_report,
                "notion uchun bloklar JSON topilmadi.")
    if agent_name == "slack":
        require("draft", TEXT_KEYS, (".md", ".json"), _validate_text_artifact,
                "slack uchun mazmunli qoralama topilmadi.")
    if agent_name == "sentinel":
        require("report", TEXT_KEYS, (".json",), _validate_json_report,
                "sentinel uchun security_scan hisoboti topilmadi.",
                dest_name="security_scan.json")
    if agent_name == "inspector":
        require("report", TEXT_KEYS, (".md",), _validate_text_artifact,
                "inspector uchun mazmunli tekshiruv hisoboti (.md) topilmadi.")
    if agent_name in (
        "code_reviewer", "web_researcher", "data_analyst",
        "devops_engineer", "qa_engineer",
    ):
        require("report", TEXT_KEYS, (".md",), _validate_text_artifact,
                f"{agent_name} uchun mazmunli hisobot (.md) topilmadi.")
    if agent_name == "voice":
        require("audio", AUDIO_KEYS, AUDIO_EXTS, _validate_audio_artifact,
                "voice uchun haqiqiy WAV audio topilmadi.")
    if agent_name == "superagent":
        require("report", TEXT_KEYS, (".md",), _validate_text_artifact,
                "superagent uchun mazmunli yakuniy hisobot topilmadi.")
    if agent_name == "inst_image":
        require("image", IMAGE_KEYS, IMAGE_EXTS, _validate_image_artifact,
                "inst_image uchun haqiqiy rasm topilmadi.")
    for kind, path in (("render", render), ("model", model)):
        if path:
            ext = os.path.splitext(path)[1].lower() or ".png"
            shutil.copy2(path, os.path.join(dest, f"{kind}{ext}"))

    if valid_views:
        view_copies: List[str] = []
        for view_index, (vp, _vc) in enumerate(valid_views, start=1):
            view_name = f"view_{view_index}{os.path.splitext(vp)[1].lower() or '.png'}"
            try:
                shutil.copy2(vp, os.path.join(dest, view_name))
                view_copies.append(view_name)
            except OSError as exc:
                issues.append(f"view: nusxa ko'chirilmadi: {exc}")
        report["view_copies"] = view_copies

    goal_check_evidence = dict(evidence) if isinstance(evidence, dict) else {"evidence": str(evidence)}
    goal_check_evidence["captured_at"] = time.time()
    for kind, path in (("render", render), ("model", model)):
        if path:
            goal_check_evidence[kind] = os.path.join(dest, f"{kind}{os.path.splitext(path)[1]}")
            if kind == "render":
                goal_check_evidence["screenshot"] = goal_check_evidence[kind]
    # `require()` bilan tasdiqlangan har qanday artefakt (image, animation,
    # video, draft, report, audio) check_goal uchun ham ko'rinishi shart.
    # Aks holda `{"screenshot": ""}` kabi bo'sh qiymat "Dalil fayli topilmadi:"
    # beradi va haqiqiy natija NEEDS_INSPECTION bo'lib qoladi.
    for kind, data in copied.items():
        copy_rel = data.get("copy")
        if not copy_rel:
            continue
        copy_path = os.path.join(ws, copy_rel.replace("/", os.sep))
        goal_check_evidence[kind] = copy_path
        if kind in {"render", "image", "animation", "video"}:
            if not str(goal_check_evidence.get("screenshot") or "").strip():
                goal_check_evidence["screenshot"] = copy_path
    # Tasdiqlangan artefakt bo'lsa, hukm faqat artefaktga tayanadi. Agent
    # matni (masalan sentinel skaneri) legitima ravishda "critical"/"error"
    # so'zlarini o'z ichiga oladi; uni xato belgisi deb o'qish haqiqiy
    # hisobotni soxta NEEDS_INSPECTION qilardi.
    if copied or render or model:
        allowed_keys = {
            "render", "model", "screenshot", "image", "animation",
            "video", "audio", "draft", "blocks", "report", "mockup", "site", "captured_at",
        }
        goal_check_evidence = {
            key: value for key, value in goal_check_evidence.items()
            if key in allowed_keys
        }
        # Sentinel hisoboti JSON; uning mavjudligi check_goal uchun "visual"
        # dalil sifatida ko'rsatiladi (agent ham shu shaklda tekshirgan).
        if agent_name == "sentinel" and "report" in goal_check_evidence:
            goal_check_evidence.setdefault("screenshot", goal_check_evidence["report"])
    goal_check = _check_goal(goal or "", goal_check_evidence, started)
    report["goal_check"] = goal_check
    if goal_check.get("verdict") == "FAIL":
        issues.append("check_goal: " + " | ".join(str(x) for x in (goal_check.get("issues") or [])[:2]))
    elif goal_check.get("verdict") != "PASS":
        issues.append(f"check_goal: {goal_check.get('verdict')} (dalil yetarli emas).")

    report["artifacts"] = copied

    # Agent mashinada o'qiladigan manifest yozgan bo'lsa, undagi har bir
    # da'vo haqiqiy, joriy vazifa papkasidagi faylga ishora qilishi shart.
    # Manifest yo'qligini `cli_runner` tekshiradi (agent chiqishi o'sha yerda
    # paydo bo'ladi); gate faqat berilgan da'volarni tekshiradi.
    if isinstance(evidence, str):
        parsed = verdict.parse(evidence, require_manifest=False)
        if parsed.manifest is not None:
            report["manifest"] = parsed.manifest
            if parsed.status != "PASS":
                issues.append("manifest: " + (parsed.reason or "status PASS emas"))
            else:
                missing = agent_rubric.missing_manifest_kinds(
                    parsed.manifest, rubric.get("kinds") or ()
                )
                if missing and rubric.get("require_manifest"):
                    issues.append(
                        "manifest: majburiy artefakt turi ko'rsatilmagan: " + ", ".join(missing)
                    )
                for item in parsed.deliverables:
                    # Agent ba'zan bir nechta faylni bitta satrda yozadi:
                    # "draft.md + blocks.json". Har bir qism alohida tekshiriladi
                    # (bench: notion -- 2026-12-08), aks holda haqiqiy fayllar
                    # "topilmadi" deb hisoblanardi.
                    parts = [p.strip() for p in re.split(r"[+,]", str(item["path"])) if p.strip()]
                    for part in parts or [str(item["path"])]:
                        try:
                            _resolve_artifact(part, ws, task_id)
                        except ValueError as exc:
                            issues.append(f"manifest: {part}: {exc}")
    report["verdict"] = "PASS" if not issues else "NEEDS_INSPECTION"
    with open(os.path.join(dest, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2, default=str)

    if issues:
        return {
            "status": "NEEDS_INSPECTION",
            "evidence": f"NEEDS_INSPECTION: dalil tasdiqlanmadi: {'; '.join(issues[:3])[:400]}",
            "report": report,
        }

    parts = [f"PASS: dalil mustaqil tekshirildi (workspaces/{os.path.basename(ws)}/evidence/{task_id}/)."]
    for kind, data in copied.items():
        if kind == "render":
            validation = report.get("render_validation") or {}
            parts.append(
                f"render {data['size']} B, {validation.get('width')}x{validation.get('height')}, "
                f"sha256 {data['sha256'][:12]}"
            )
        elif kind == "model":
            validation = report.get("model_validation") or {}
            parts.append(
                f"model {data['size']} B, {validation.get('meshes')}mesh/{validation.get('triangles')}poligon, "
                f"sha256 {data['sha256'][:12]}"
            )
        else:
            parts.append(f"{kind} {data['size']} B, sha256 {data['sha256'][:12]}")
    if valid_views:
        parts.append(f"views {len(valid_views)}")
    if "visual_review_score" in report:
        parts.append(f"review {float(report['visual_review_score']):g}/{visual_review.min_score():g}")
    return {"status": "PASS", "evidence": " ".join(parts), "report": report}
