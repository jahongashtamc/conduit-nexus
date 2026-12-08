"""UI navigatsiya tuzog'i qaytmasligi uchun statik qo'riqchi.

2026-12-08 da o'lchandi: "Agentlar" bo'limiga kirilganda chap navigatsiya
panel butunlay yo'qolar, boshqa bo'limga (Miya, Xotira...) o'tish imkoni
qolmasdi — foydalanuvchi uchun "studiya to'xtadi". Tuzatish: Studiyadan
tashqari barcha ko'rinishlarda ham yuqori bo'lim strip'i chiziladi.

Bu test manba matnini tekshiradi (Playwrightsiz, CI'da barqaror): strip
mavjudligi va u aynan `activeTab !== 'workstation'` sharti ostida
ekanini qulflaydi.
"""

import os

FRONTEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
PAGE = os.path.join(FRONTEND, "src", "app", "page.tsx")
MODAL = os.path.join(FRONTEND, "src", "components", "AgentChoiceModal.tsx")


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def test_full_tab_views_keep_section_navigation():
    source = _read(PAGE)
    assert "Bo'limlar navigatsiyasi" in source, "bo'limlar strip'i yo'q"
    guard = "{activeTab !== 'workstation' && ("
    assert guard in source, "strip faqat stansiya uchun bo'lib qolgan"
    start = source.index(guard)
    block = source[start:start + 2500]
    assert "aria-label=\"Bo'limlar navigatsiyasi\"" in block, "strip shart ichida emas"


def test_agent_choice_modal_can_be_dismissed_with_escape():
    source = _read(MODAL)
    assert "ev.key === 'Escape'" in source, "Esc bilan yopilmaydi"
    assert "onClick={onSkip}" in source, "fon bosilganda yopilmaydi"
