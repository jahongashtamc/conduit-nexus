"""92.9: Routing sifati — sayt/dizayn -> designer, 3D -> sculptor, primitiv -> inst_blender.

Operator shikoyati: "menga kafe uchun sayt yarat" scout'ga, "3D model" inst_blender'ga
ketardi. Bu testlar 12 ta tipik maqsadni va eski regressiyalarni qulflaydi.
"""
from __future__ import annotations

import os
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import manager_router  # noqa: E402

FRONTEND = os.path.abspath(os.path.join(BACKEND, "..", "frontend"))
WORKSPACE = os.path.join(FRONTEND, "src", "components", "Window5Workspace.tsx")
COMPOSER = os.path.join(FRONTEND, "src", "components", "TaskComposer.tsx")


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


ROUTING_TABLE = [
    # --- sayt / dizayn -> designer ---
    ("menga kafe uchun sayt yarat, menyu bilan", "designer"),
    ("sayt yarat", "designer"),
    ("veb sayt kerak", "designer"),
    ("landing page qil", "designer"),
    ("dizayn qil login", "designer"),
    ("UI mockup chiz", "designer"),
    ("figma dizayn", "designer"),
    ("login sahifa dizayni", "designer"),
    # --- 3D -> sculptor; primitiv -> inst_blender ---
    ("3D model yarat", "sculptor"),
    ("3d stul dizayni render qil", "sculptor"),
    ("kub yarat", "inst_blender"),
    ("blenderda sfera yarat", "inst_blender"),
    # --- boshqa yo'nalishlar o'zgarmadi ---
    ("Google qidiruvidan Conduit haqida ma'lumot top", "scout"),
    ("saytni ochib skrinshot ol", "scout"),
    ("Tizim testlarini ishga tushir va audit qil", "inspector"),
    ("qizil doira 640x480 rasm yarat", "inst_image"),
    ("png yarat: quyoshli tog' manzarasi", "inst_image"),
    ("klip.mp4 dan video montaj qil", "inst_video"),
    ("After Effects da kinetik matn animatsiyasini tayyorla", "animator"),
    ("conduit list --json va budget --json ni bajarib hisobot yoz", "sentinel"),
]


@pytest.mark.parametrize("prompt,expected", ROUTING_TABLE)
def test_routing_table(prompt, expected):
    agent, reason = manager_router.route_task(prompt)
    assert agent == expected, f"{prompt!r} -> {agent}, kutilgan {expected} ({reason})"
    assert reason.strip(), "routing sababi bo'sh"


def test_generic_3d_model_is_not_fast_instrument():
    """Umumiy 3D model so'rovi inst_blender'ga ketmasin — u primitiv chizadi."""
    for prompt in ("3D model yarat", "chiroyli 3d mashina modeli kerak", "3d render qilib ber"):
        agent, reason = manager_router.route_task(prompt)
        assert agent in {"sculptor", "designer"}, f"{prompt!r} -> {agent}: {reason}"


def test_site_creation_beats_browser_rule_but_visit_stays_scout():
    assert manager_router.route_task("sayt yarat")[0] == "designer"
    assert manager_router.route_task("saytni ochib skrinshot ol")[0] == "scout"


def test_3d_beats_design_word():
    """'3d stul dizayni' — dizayn so'zi bor, lekin 3D ustun."""
    agent, reason = manager_router.route_task("3d stul dizayni render qil")
    assert agent == "sculptor", reason


def test_primitive_needs_creation_verb():
    assert manager_router.route_task("kub yarat")[0] == "inst_blender"
    assert manager_router.route_task("sfera chiz")[0] == "inst_blender"
    # Fe'l yo'q — primitiv so'zi yetarli emas.
    assert manager_router.route_task("kub nima deb ataladi")[0] != "inst_blender"


def test_explicit_agent_and_auto():
    assert manager_router.route_task("sayt yarat", requested_agent="scout")[0] == "scout"
    auto_agent, _ = manager_router.route_task("sayt yarat", requested_agent="auto")
    assert auto_agent == "designer"
    none_agent, _ = manager_router.route_task("sayt yarat", requested_agent=None)
    assert none_agent == "designer"


def test_routed_agents_are_known():
    known = manager_router.known_agent_ids()
    for prompt, _expected in ROUTING_TABLE:
        agent, _ = manager_router.route_task(prompt)
        assert agent in known, f"{agent} katalogda yo'q"


def test_workspace_agent_select_defaults_to_auto_with_full_list():
    source = _read(WORKSPACE)
    assert "useState('auto')" in source or 'useState("auto")' in source, \
        "selectedAgent standarti 'auto' emas"
    assert '<option value="auto">' in source, "select'da auto varianti yo'q"
    for agent in ("designer", "sculptor", "painter", "editor", "animator", "scout", "inspector", "sentinel"):
        assert f'<option value="{agent}">' in source, f"select'da {agent} varianti yo'q"
    # auto birinchi bo'lsin (router tanlaydi).
    select_start = source.index('<option value="auto">')
    for agent in ("designer", "sculptor", "scout"):
        assert select_start < source.index(f'<option value="{agent}">')


def test_workspace_presets_match_new_routing():
    source = _read(WORKSPACE)
    assert "Designer: Sayt" in source, "sayt preseti yo'q"
    assert "sayt yarat" in source, "sayt preseti matni noto'g'ri"
    assert "Figma dizayn tokenlari tekshiruvi" not in source, "eski Figma preseti qolib ketgan"


def test_composer_templates_include_site_and_auto_option():
    source = _read(COMPOSER)
    assert '<option value="auto">' in source, "composer select'ida auto varianti yo'q"
    assert "Menga kafe uchun sayt yarat" in source, "sayt shabloni yo'q"
    assert "key: 'site'" in source, "sayt shabloni kaliti yo'q"
    # Shablon standart holatda 'auto' agentni tanlasin: foydalanuvchi qo'lda agent tanlamasa router tanlaydi.
    assert "const preferred" in source and ": 'auto';" in source, \
        "composer'da agent standarti 'auto' emas"
    assert "agent: 'auto'" in source, "shablonlar 'auto' emas"
