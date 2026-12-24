"""Ko'rinmas kursor operatori: studio UI'ni sichqoncha bilan boshqarish (85.4).

Bu modul Playwright sahifasini "qo'l" sifatida ishlatadi: har amal oldidan
skrinshot oladi va `workspaces/operator/<session>/` ga yozadi. Qaror qabul
qiluvchi model keyingi bosqichda (85.5) ulanadi.
"""
from __future__ import annotations

import json
import logging
import os
import time
from typing import Any, Dict, List, Optional

LOGGER = logging.getLogger("conduit.ui_operator")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSIONS_ROOT = os.path.join(ROOT, "workspaces", "operator")
ACTIONS = ("click", "type", "scroll", "wait", "key", "goto")


def _first_if_any(locator):
    """Locator mavjud bo'lsa birinchi elementni, aks holda None qaytaradi."""
    try:
        if locator.count() > 0:
            return locator.first
    except Exception as exc:  # noqa: BLE001 - noto'g'ri CSS selektor bo'lishi mumkin
        LOGGER.debug("locator mos kelmadi: %s", exc)
    return None


def resolve_click_target(page, target: str):
    """target bo'yicha bosiladigan elementni topadi: CSS -> role=button -> aria-label -> matn.

    Model ko'p hollarda tugmaning ko'rinadigan matnini yoki a11y nomini beradi
    (masalan `Bo'limlar menyusi` — ≡ tugmasining aria-label'i), u CSS selektor
    emas. Shu sababli oddiy `locator(target)` dan tashqari accessibility
    qidiruvlari ham sinaladi.
    """
    found = _first_if_any(page.locator(target))
    if found is not None:
        return found
    try:
        found = _first_if_any(page.get_by_role("button", name=target, exact=False))
    except Exception as exc:  # noqa: BLE001 - eski Playwright/fake page
        LOGGER.debug("role=button qidiruvi xato: %s", exc)
    if found is not None:
        return found
    try:
        escaped = target.replace("\\", "\\\\").replace('"', '\\"')
        found = _first_if_any(page.locator(f'[aria-label="{escaped}"]'))
    except Exception as exc:  # noqa: BLE001
        LOGGER.debug("aria-label qidiruvi xato: %s", exc)
    if found is not None:
        return found
    try:
        found = _first_if_any(page.get_by_label(target, exact=False))
    except Exception as exc:  # noqa: BLE001
        LOGGER.debug("get_by_label qidiruvi xato: %s", exc)
    if found is not None:
        return found
    return page.get_by_text(target, exact=False).first


class OperatorError(ValueError):
    """Amal noto'g'ri yoki sahifa yo'q."""


def _safe_session(session: str) -> str:
    value = str(session or "").strip()
    if not value or any(ch in value for ch in "\\/:*?\"<>|") or ".." in value:
        raise OperatorError(f"noto'g'ri sessiya nomi: {session!r}")
    return value


def session_dir(session: str) -> str:
    path = os.path.join(SESSIONS_ROOT, _safe_session(session))
    os.makedirs(path, exist_ok=True)
    return path


def normalize_action(action: Dict[str, Any]) -> Dict[str, Any]:
    """Amalni tekshiradi va standart ko'rinishga keltiradi."""
    if not isinstance(action, dict):
        raise OperatorError("amal dict bo'lishi kerak")
    kind = str(action.get("action") or "").strip().lower()
    if kind not in ACTIONS:
        raise OperatorError(f"noma'lum amal: {kind!r}. Mavjud: {', '.join(ACTIONS)}")
    clean: Dict[str, Any] = {"action": kind}
    if kind in ("click",):
        target = action.get("target")
        if not isinstance(target, str) or not target.strip():
            raise OperatorError("click uchun 'target' (CSS yoki matn) kerak")
        clean["target"] = target.strip()
    elif kind == "type":
        text = action.get("text")
        if not isinstance(text, str) or not text:
            raise OperatorError("type uchun 'text' kerak")
        clean["text"] = text
        if action.get("target"):
            clean["target"] = str(action["target"]).strip()
    elif kind == "key":
        key = str(action.get("key") or "").strip()
        if not key:
            raise OperatorError("key uchun 'key' kerak")
        clean["key"] = key
    elif kind == "scroll":
        try:
            clean["dy"] = int(action.get("dy") or 0)
        except (TypeError, ValueError) as exc:
            raise OperatorError(f"scroll dy butun son bo'lishi kerak: {exc}") from exc
    elif kind == "wait":
        try:
            clean["ms"] = max(0, min(15000, int(action.get("ms") or 500)))
        except (TypeError, ValueError) as exc:
            raise OperatorError(f"wait ms butun son bo'lishi kerak: {exc}") from exc
    elif kind == "goto":
        url = str(action.get("url") or "").strip()
        if not url.startswith(("http://127.0.0.1", "http://localhost")):
            raise OperatorError("faqat lokal manzilga o'tish mumkin")
        clean["url"] = url
    return clean


class Operator:
    """Bitta sessiya: sahifa + skrinshot jurnali."""

    def __init__(self, session: str, url: str = "http://127.0.0.1:3000/") -> None:
        self.session = _safe_session(session)
        self.url = url
        self.dir = session_dir(self.session)
        self.steps: List[Dict[str, Any]] = []
        self._pw = None
        self._browser = None
        self.page = None

    def start(self) -> None:
        from playwright.sync_api import sync_playwright

        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=True)
        self.page = self._browser.new_page(viewport={"width": 1440, "height": 900})
        self.page.goto(self.url, wait_until="domcontentloaded")
        # Sahifa client-side yuklanadi (Next.js + /api fetch): darhol skrinshot
        # "Agentlar yuklanmoqda..." holatini ko'rsatardi va model mavjud
        # bo'lmagan tugmani bosmoqchi bo'lardi. Biroz kutamiz.
        try:
            self.page.wait_for_load_state("networkidle", timeout=4000)
        except Exception as exc:  # noqa: BLE001 - timeout bo'lsa ham davom etamiz
            LOGGER.debug("networkidle kutilmadi: %s", exc)
        self.page.wait_for_timeout(600)

    def screenshot(self, label: str = "step") -> str:
        if self.page is None:
            raise OperatorError("sessiya boshlanmagan")
        path = os.path.join(self.dir, f"{len(self.steps):03d}-{label}.png")
        self.page.screenshot(path=path, full_page=False)
        return path

    def act(self, action: Dict[str, Any]) -> Dict[str, Any]:
        clean = normalize_action(action)
        if self.page is None:
            raise OperatorError("sessiya boshlanmagan")
        started = time.time()
        kind = clean["action"]
        try:
            if kind == "click":
                resolve_click_target(self.page, clean["target"]).click(timeout=5000)
            elif kind == "type":
                if clean.get("target"):
                    self.page.locator(clean["target"]).fill(clean["text"], timeout=5000)
                else:
                    self.page.keyboard.type(clean["text"], delay=15)
            elif kind == "key":
                self.page.keyboard.press(clean["key"])
            elif kind == "scroll":
                self.page.mouse.wheel(0, clean["dy"])
            elif kind == "wait":
                self.page.wait_for_timeout(clean["ms"])
            elif kind == "goto":
                self.page.goto(clean["url"], wait_until="domcontentloaded")
        except OperatorError:
            raise
        except Exception as exc:  # noqa: BLE001 - Playwright xatolari (timeout va h.k.)
            raise OperatorError(f"{kind} bajarilmadi: {str(exc).splitlines()[0][:200]}") from exc
        shot = self.screenshot(kind)
        step = {**clean, "shot": shot, "seconds": round(time.time() - started, 2),
                "url": self.page.url}
        self.steps.append(step)
        with open(os.path.join(self.dir, "steps.jsonl"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(step, ensure_ascii=False) + "\n")
        return step

    def close(self) -> None:
        for item in (self._browser, self._pw):
            try:
                item.stop() if item is self._pw else item.close()
            except Exception as exc:  # noqa: BLE001 - yopishda xato muhim emas
                LOGGER.warning("Operator resursi yopilmadi: %s", exc)
        self.page = None


def run_actions(session: str, actions: List[Dict[str, Any]], url: Optional[str] = None) -> List[Dict[str, Any]]:
    """Amallar ketma-ketligini bajaradi va qadamlar jurnalini qaytaradi."""
    op = Operator(session, url or "http://127.0.0.1:3000/")
    op.start()
    try:
        return [op.act(action) for action in actions]
    finally:
        op.close()
