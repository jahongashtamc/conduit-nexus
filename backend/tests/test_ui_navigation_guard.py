"""UI navigatsiya qo'riqchisi (statik, Playwrightsiz — CI'da barqaror).

2026-12-08 tarixi: bo'limlar faqat chap ustunda edi; to'liq ekran bo'limga
kirilganda navigatsiya yo'qolar va foydalanuvchi uchun "studiya to'xtadi".
Birinchi tuzatish — yuqori strip; 2026-12-08 (ikkinchi bosqich) — yagona
kirish nuqtasi: topbar'dagi ≡ menyusi (NEXUS logotipi o'rnida), unda barcha
bo'limlar, shu jumladan alohida "Agent tarmog'i" bo'limi bor.

Bu testlar manba matnini tekshiradi: menyu mavjudligi, barcha bo'limlar
ro'yxati, takroriy panellarning (brauzer ostidagi tafsilot, o'ng ustundagi
agent tuguni) Studiyaga qaytib tushmaganini qulflaydi.
"""

import os

FRONTEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
PAGE = os.path.join(FRONTEND, "src", "app", "page.tsx")
TOP_BAR = os.path.join(FRONTEND, "src", "components", "DesktopTitlebar.tsx")
MODAL = os.path.join(FRONTEND, "src", "components", "AgentChoiceModal.tsx")
COMPOSER = os.path.join(FRONTEND, "src", "components", "TaskComposer.tsx")
CHAT_PANEL = os.path.join(FRONTEND, "src", "components", "ChatPanel.tsx")
INPUTS_LIB = os.path.join(FRONTEND, "src", "lib", "inputs.ts")
OPERATOR_VIEW = os.path.join(FRONTEND, "src", "components", "OperatorView.tsx")
SHELL = os.path.join(FRONTEND, "src", "components", "studio", "StudioShell.tsx")


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def test_topbar_has_sections_menu_button():
    source = _read(TOP_BAR)
    assert "onOpenSections" in source, "topbar'da ≡ tugmasi uchun prop yo'q"
    assert "Bo'limlar menyusi" in source, "≡ tugmasining aria-label'i yo'q"
    assert "<Menu" in source, "≡ ikonkasi (lucide Menu) chizilmaydi"


def test_sections_menu_lists_every_view():
    source = _read(SHELL)
    assert "aria-label=\"Bo'limlar menyusi\"" in source, "≡ menyusi render qilinmaydi"
    for key in ("'evolution'", "'workstation'", "'agents'", "'network'", "'brain'", "'memory'", "'gallery'", "'apps'", "'projects'", "'sites'", "'metrics'", "'models'"):
        assert key in source, f"menyuda bo'lim yo'q: {key}"


def test_metrics_section_uses_the_metrics_api():
    """Ko'rsatkichlar bo'limi faqat DB'dan hisoblangan API'ni o'qiydi (73-bo'lim)."""
    view = _read(os.path.join(FRONTEND, "src", "components", "MetricsView.tsx"))
    assert "/api/metrics?days=" in view, "ko'rsatkichlar API'dan olinmaydi"
    assert "days=${" in view or "days=' +" in view, "davr tanlash URL'ga qo'shilmaydi"
    assert "bazadan" in view and "hisoblanadi" in view, "manba oshkor aytilmaydi"
    assert "<table" in view and "target_agent" not in view, "jadval agentlar bo'yicha ko'rsatilmaydi"


def test_sites_section_uses_the_site_api():
    """Saytlar bo'limi real API'ga ulangan bo'lishi shart (56-bo'lim)."""
    view = _read(os.path.join(FRONTEND, "src", "components", "SitesView.tsx"))
    assert "fetch('/api/sites'" in view, "saytlar ro'yxati API'dan olinmaydi"
    assert "'/api/sites'" in view and "method: 'POST'" in view, "sayt yaratish API'ga yuborilmaydi"
    assert "?edit=1" in view, "tahrirlash havolasi yo'q"
    assert "aria-pressed={threeD}" in view, "3D chipida holat e'lon qilinmaydi"


def test_studio_has_no_duplicate_panels():
    source = _read(PAGE)
    # Brauzer ostidagi takroriy subagent kartasi Studiyadan olib tashlangan.
    assert "Window4SubagentDetail" not in source, "brauzer ostidagi takroriy panel qaytgan"
    # Agent tarmog'i endi alohida bo'lim: faqat bitta joyda chiziladi.
    assert source.count("<Window3BrainGraph") == 1, "agent tuguni bir necha joyda chiziladi"
    network = source.index("activeTab === 'network'")
    assert "<Window3BrainGraph" in source[network:network + 2000], "agent tuguni 'network' bo'limida emas"


def test_agent_choice_modal_can_be_dismissed_with_escape():
    source = _read(MODAL)
    assert "ev.key === 'Escape'" in source, "Esc bilan yopilmaydi"
    assert "onClick={onSkip}" in source, "fon bosilganda yopilmaydi"


def test_agent_choice_modal_does_not_claim_missing_cli_while_loading():
    """Skrinshot regressiyasi: 'Agentlar yuklanmoqda...' + 'CLI topilmadi' birga chiqqan.

    Ildiz sabab: (1) modal `!selectedReady` bilan, ma'lumot hali kelmaganida ham
    ogohlantirardi; (2) page.tsx proksi xato JSON'ini (401/500) muvaffaqiyat deb
    o'qib, ro'yxatni abadiy bo'sh qoldirardi — yuklanish ham, xato ham ko'rinmasdi.
    """
    modal = _read(MODAL)
    page = _read(PAGE)
    assert "const showMissing = Boolean(chosen && selectedInfo && !selectedReady);" in modal, (
        "'CLI topilmadi' ogohlantirishi ma'lumotsiz (yuklanishda) ham chiqadi"
    )
    assert "{showMissing && (" in modal, "modal hali ham !selectedReady bilan ogohlantiradi"
    assert "loadError" in modal and "onRetry" in modal, "yuklanish xatosi / qayta urinish yo'q"
    assert "if (!r.ok) throw new Error" in page, "API xato javobi muvaffaqiyat deb o'qiladi"
    assert "setEnginesLoadError" in page, "xato modalga uzatilmaydi"
    assert "loadError={enginesLoadError}" in page, "modalga loadError berilmaydi"


def test_composer_warns_that_deepx_skips_explicit_agents():
    """DEEPX tanlansa ham aniq agent o'z ishini bajaradi — buni UI aytishi shart."""
    source = _read(COMPOSER)
    assert "{mode === 'deepx' && (" in source, "DEEPX ogohlantirishi render qilinmaydi"
    assert "chetlab o'tib" in source, "ogohlantirish matni yo'q (uz)"
    assert "bypasses the pipeline" in source, "ogohlantirish matni yo'q (en)"


def test_composer_uploads_input_file_and_appends_path():
    """2-band: yuklangan klip `_inputs` ga tushadi va promptga yo'li qo'shiladi."""
    source = _read(COMPOSER)
    lib = _read(INPUTS_LIB)
    assert "Video yuklash" in source, "yuklash tugmasi yo'q"
    assert "fetch('/api/inputs'" in lib, "yuklash API'ga ulanmagan"
    assert "Kirish fayli: " in lib, "vazifa promptiga fayl yo'li qo'shilmaydi"
    assert "video/*,audio/*,image/*" in lib, "fayl turlari cheklanmagan"
    assert "INPUT_ACCEPT" in source, "composer umumiy accept ro'yxatidan foydalanmaydi"
    assert 'role="alert"' in source, "yuklash xatosi ko'rsatilmaydi"
    assert "setAttached(null)" in source, "faylni olib tashlash yo'q"


def test_chat_panel_uploads_input_file_and_appends_path():
    """96: ChatPanel (asosiy kiritish joyi) klipni `_inputs` ga yuklaydi va yo'lni promptga qo'shadi."""
    source = _read(CHAT_PANEL)
    assert "Video yuklash" in source, "ChatPanel'da yuklash tugmasi yo'q"
    assert 'data-testid="chat-upload"' in source, "yuklash tugmasi test-id'si yo'q"
    assert 'data-testid="chat-upload-input"' in source, "yashirin file input yo'q"
    assert 'data-testid="chat-attachment"' in source, "yuklangan fayl chip'i yo'q"
    assert "accept={INPUT_ACCEPT}" in source, "fayl turlari cheklanmagan"
    assert 'role="alert"' in source, "yuklash xatosi ko'rsatilmaydi"
    assert "setAttached(null)" in source, "faylni olib tashlash yo'q"
    assert "uploadInput(" in source, "umumiy yuklash moduli ishlatilmaydi"
    assert "buildPromptWithInput(" in source, "yuborishda fayl yo'li promptga qo'shilmaydi"


def test_topbar_labels_active_deepx_mode():
    """Sarlavhadagi rejim indikatori DEEPX tanlanganda sababni ko'rsatadi."""
    source = _read(TOP_BAR)
    assert "kernelMode === 'deepx' && (" in source, "topbar'da DEEPX ogohlantirishi yo'q"
    assert "Aniq agent chetlab o'tadi" in source, "topbar ogohlantirish matni yo'q"
    assert 'role="note"' in source, "ogohlantirish semantik roli yo'q"


def test_kernel_mode_indicator_stays_in_sync():
    """Rejim API orqali o'zgarsa, indikator 10s ichida yangilanadi."""
    source = _read(PAGE)
    assert "syncKernelMode" in source, "rejim sinxronizatori yo'q"
    assert "window.setInterval(syncKernelMode, 10000)" in source, "davriy yangilanish yo'q"
    assert "addEventListener('focus', syncKernelMode)" in source, "oynaga qaytganda yangilanmaydi"




def test_models_section_uses_the_models_api():
    """Modellar bo'limi GLB indeksini API'dan oladi (82-bo'lim)."""
    view = _read(os.path.join(FRONTEND, "src", "components", "ModelsView.tsx"))
    assert "/api/models?limit=" in view, "model ro'yxati API'dan olinmaydi"
    assert "/api/models/file?path=" in view, "yuklab olish havolasi yo'q"
    assert "<article" in view and "triangles" in view


def test_operator_section_is_reachable_and_wired():
    """87.3: Operator bo'limi menyuda va API'ga ulangan."""
    page = _read(PAGE)
    shell = _read(SHELL)
    assert "OperatorView" in page, "OperatorView import/render yo'q"
    assert "'operator'" in shell, "menyuda 'operator' bandi yo'q"
    assert "activeTab === 'operator'" in page, "bo'lim render qilinmaydi"

    view = _read(OPERATOR_VIEW)
    assert "/api/operator/goal" in view, "boshlash API'si ulanmagan"
    assert "/api/operator/${SESSION}/stop" in view, "to'xtatish API'si ulanmagan"
    assert "/api/operator/status" in view, "holat pollingi yo'q"
    assert 'role="alert"' in view, "xato ko'rsatilmaydi"
    assert "setInterval(() => void refresh(), 2000)" in view, "2s poll yo'q"


def test_icon_only_modal_buttons_have_accessible_name():
    """Ikonkali (matnsiz) modal tugmalarida nom bo'lishi shart: aria-label yoki title.

    O'lchandi (2026-12-15, dogfood): Evolyusiya oynasidagi yopish tugmasida
    nom yo'q edi — ekran o'quvchi faqat "button" deb o'qidi (WCAG 4.1.2).
    """
    import re

    components = os.path.join(FRONTEND, "src", "components")
    # Matnsiz tugma: ichida faqat bitta ikonka komponenti bor.
    pattern = re.compile(
        r"<button\b[^>]*hover:bg-slate-800[^>]*>\s*<([A-Z]\w+)\s[^>]*?/>\s*</button>", re.S
    )
    checked = 0
    for name in sorted(os.listdir(components)):
        if not name.endswith(".tsx"):
            continue
        source = _read(os.path.join(components, name))
        for match in pattern.finditer(source):
            tag = match.group(0)
            checked += 1
            assert "aria-label" in tag or "title=" in tag, (
                f"{name}: ikonkali tugmada nom yo'q ({match.group(1)})"
            )
    assert checked >= 4, f"ikonkali modal tugmalari topilmadi (checked={checked})"


def test_sites_structure_editor_is_accessible_and_closes_with_escape():
    """Tuzilma muharriri: dialog semantikasi + Escape bilan yopilish.

    O'lchandi (2026-12-15, dogfood): Escape bosilganda modal ochiq qolardi.
    """
    view = _read(os.path.join(FRONTEND, "src", "components", "SitesView.tsx"))
    assert 'role="dialog"' in view, "muharrir dialog rolini e'lon qilmaydi"
    assert 'aria-modal="true"' in view, "modal semantikasi yo'q"
    assert "if (event.key === 'Escape') setSpecDraft(null);" in view, "Escape bilan yopilmaydi"
    assert "window.addEventListener('keydown', onKey)" in view, "klaviatura tinglovchisi yo'q"
    assert "removeEventListener('keydown', onKey)" in view, "tinglovchi tozalanmaydi (xotira oqishi)"
