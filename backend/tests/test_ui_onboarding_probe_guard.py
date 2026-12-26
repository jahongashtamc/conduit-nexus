"""ui_onboarding_probe.js qo'riqchisi (statik, Playwrightsiz — CI'da barqaror).

2026-12-26 (101): CI ui job yiqildi — probe modalda faqat mahalliy muhitda
bo'lgan tugma yorlig'ini (Hermes ... TAYYOR) qotirib yozgan edi; CI runnerda
hermes CLI yo'q -> tugma boshqacha, klik 30s timeout. Yana karta React render
bo'lishidan oldin sanalgan (99-run `cardVisibleWhenNoTasks` FAIL). Bu testlar
o'sha naqshlar qaytmasligini va probe holatga bog'liq yorliqni kutmasligini
qulflaydi.
"""

import os

BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROBE = os.path.join(BACKEND, "ui_onboarding_probe.js")
WORKFLOW = os.path.abspath(os.path.join(BACKEND, "..", ".github", "workflows", "ci.yml"))


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def test_probe_does_not_hardcode_engine_status_label():
    source = _read(PROBE)
    for literal in ("TAYYOR", "Hermes Agent CLI", "Qaysi AI agentdan"):
        assert literal not in source, (
            f"probe dvigatel holatiga bog'langan literal qaytdi: {literal!r}"
        )


def test_probe_dismisses_agent_modal_without_selecting_engine():
    source = _read(PROBE)
    assert "Keyinroq" in source, "modalni 'Keyinroq sozlash' bilan yopish yo'q"
    assert "Escape" in source, "skip tugmasi bo'lmasa Escape zaxirasi yo'q"
    assert "/api/engine/select" not in source, (
        "probe dvigatel tanlash API'sini chaqirmasin (CI active_engine holati o'zgaradi)"
    )


def test_probe_waits_for_render_before_card_check():
    source = _read(PROBE)
    assert "waitUntil: 'load'" in source, "sahifa 'load' ni kutmaydi"
    # Karta tekshiruv poll tsikli bo'lishi shart (bir marta tekshirib qaytmaslik).
    assert "cardDeadline" in source, "karta tekshiruvi uchun muddat (deadline) yo'q"
    assert "await new Promise((r) => setTimeout(r, 400))" in source, "poll kichik kutish yo'q"
    assert "(await card.count()) > 0" in source, "karta ko'rinishini sanamaslik"


def test_probe_cleans_up_the_chat_it_created():
    source = _read(PROBE)
    assert "method: 'DELETE'" in source, "probe yaratgan chat o'chirilmaydi"
    assert "/api/chats/${id}" in source, "o'chirish o'z chatiga emas"
    assert "chatId" in source and "return { status" in source, "chatId natijada qaytmaydi"


def test_ci_ui_job_runs_onboarding_probe():
    workflow = _read(WORKFLOW)
    assert "node ui_onboarding_probe.js" in workflow, "CI ui jobida onboarding probi yo'q"
