"""Agent yakuniy hukmini qat'iy o'qish (strict verdict).

Ilgari `cli_runner` faqat `VERDICT: PASS` so'zini regex bilan olardi: agent
nima yaratganini sanab bermasa ham, gate artefaktni o'zi qidirib topib PASS
berardi. Endi artefakt talab qiladigan agentlar mashinada o'qiladigan manifest
yozishi shart:

    VERDICT: {"status": "PASS", "deliverables": [{"path": "robot.glb", "kind": "model"}]}

Manifest bo'lmasa yoki buzuq bo'lsa — hukm FAIL, taxminiy PASS yo'q.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

VERDICT_RE = re.compile(r"VERDICT\s*:\s*(.+)", re.IGNORECASE)
ALLOWED_STATUSES = ("PASS", "FAIL", "NEEDS_INSPECTION")
MAX_DELIVERABLES = 20
MAX_PATH_LEN = 260


@dataclass(frozen=True)
class Verdict:
    status: str
    reason: str = ""
    manifest: Optional[Dict[str, Any]] = None
    malformed: bool = False

    @property
    def deliverables(self) -> List[Dict[str, str]]:
        if not self.manifest:
            return []
        return list(self.manifest.get("deliverables") or [])


@dataclass(frozen=True)
class ManifestProblem(Exception):
    """Manifest sxemasi buzilgan — sabab bilan FAIL."""

    message: str
    problems: List[str] = field(default_factory=list)

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.message


def _validate_deliverables(raw: Any) -> List[Dict[str, str]]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ManifestProblem("deliverables ro'yxat bo'lishi shart")
    if len(raw) > MAX_DELIVERABLES:
        raise ManifestProblem(f"deliverables {MAX_DELIVERABLES} tadan ko'p bo'lmasin")
    cleaned: List[Dict[str, str]] = []
    problems: List[str] = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            problems.append(f"deliverables[{index}] obyekt emas")
            continue
        path = item.get("path")
        if not isinstance(path, str) or not path.strip():
            problems.append(f"deliverables[{index}].path bo'sh")
            continue
        if len(path) > MAX_PATH_LEN:
            problems.append(f"deliverables[{index}].path juda uzun")
            continue
        kind = item.get("kind")
        if kind is not None and not isinstance(kind, str):
            problems.append(f"deliverables[{index}].kind matn emas")
            continue
        entry = {"path": path.strip()}
        if isinstance(kind, str) and kind.strip():
            entry["kind"] = kind.strip().lower()
        cleaned.append(entry)
    if problems:
        raise ManifestProblem("; ".join(problems[:3]), problems)
    return cleaned


def parse_manifest(payload: str) -> Dict[str, Any]:
    """`VERDICT:` dan keyingi JSON manifestni tekshirib qaytaradi."""
    try:
        raw = json.loads(payload)
    except ValueError as exc:
        raise ManifestProblem(f"JSON o'qilmadi: {exc}") from exc
    if not isinstance(raw, dict):
        raise ManifestProblem("manifest obyekt bo'lishi shart")
    status = str(raw.get("status") or "").strip().upper()
    if status not in ALLOWED_STATUSES:
        raise ManifestProblem(
            f"status {ALLOWED_STATUSES} dan biri bo'lishi shart, olindi: {status!r}"
        )
    deliverables = _validate_deliverables(raw.get("deliverables"))
    reason = raw.get("reason")
    if reason is not None and not isinstance(reason, str):
        raise ManifestProblem("reason matn bo'lishi shart")
    return {
        "status": status,
        "reason": (reason or "").strip()[:300],
        "deliverables": deliverables,
    }


def parse(text: str, require_manifest: bool = False) -> Verdict:
    """Oxirgi `VERDICT:` qatoridan hukmni o'qiydi. Har doim `Verdict` qaytaradi."""
    matches = VERDICT_RE.findall(text or "")
    if not matches:
        return Verdict("FAIL", "Agent VERDICT qatorini qaytarmadi (javob to'liq bo'lmagan).")
    payload = matches[-1].strip()
    if payload.startswith("{"):
        try:
            manifest = parse_manifest(payload)
        except ManifestProblem as exc:
            return Verdict("FAIL", f"VERDICT manifesti buzuq: {exc}", malformed=True)
        status = manifest["status"]
        reason = manifest.get("reason") or ""
        if status == "PASS" and require_manifest and not manifest["deliverables"]:
            return Verdict(
                "FAIL",
                "VERDICT: PASS uchun deliverables bo'sh — qaysi artefakt yaratilgani ko'rsatilmagan.",
                manifest,
            )
        return Verdict(status, reason, manifest)

    token = payload.split()[0].strip(" .,:;()").upper()
    reason = payload[len(payload.split()[0]):].strip(" :-()")[:300]
    if token not in ("PASS", "FAIL"):
        return Verdict("FAIL", f"Noma'lum VERDICT qiymati: {payload[:80]!r}")
    if require_manifest and token == "PASS":
        return Verdict(
            "FAIL",
            "VERDICT JSON manifesti yo'q: artefakt yo'llari va turlari sanalmagan.",
        )
    return Verdict(token, reason)
