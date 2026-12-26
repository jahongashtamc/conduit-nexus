"""Vizual effektlar nazorati: `site_archetypes.py` da `scene3d` bilan
ko'rsatilgan barcha sahna nomlari `backend/assets/scenes/*.js` registridagi
`window.__CONDUIT_SCENES.<nom>` orqali ro'yxatdan o'tgan bo'lishi shart.

Nega kerak: bo'sh sahna nomi saytda 3D effektni namoyon qilmaydi (eski
`data-variant` fallbackiga o'tadi) — bu vizual regressiya bo'ladi. Shu test
archetypani o'chirgan/nomini o'zgartirganida xato chiqaradi.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import site_archetypes  # noqa: E402
import site_builder  # noqa: E402

SCENES_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "backend",
    "assets",
    "scenes",
)

REGISTERED_RE = re.compile(r"window\.__CONDUIT_SCENES\.([A-Za-z0-9_]+)\s*=")


def _registered_scene_names() -> set[str]:
    names: set[str] = set()
    if not os.path.isdir(SCENES_DIR):
        return names
    for name in sorted(os.listdir(SCENES_DIR)):
        if not name.endswith(".js"):
            continue
        path = os.path.join(SCENES_DIR, name)
        try:
            text = open(path, encoding="utf-8").read()
        except OSError:
            continue
        names.update(REGISTERED_RE.findall(text))
    return names


def _archetype_scene_names() -> list[str]:
    names: list[str] = []
    for key, arch in site_archetypes.ARCHETYPES.items():
        value = arch.get("scene3d") or ""
        if value:
            names.append(value)
    return names


def test_every_archetype_scene3d_is_registered():
    registered = _registered_scene_names()
    referenced = _archetype_scene_names()
    missing = [name for name in referenced if name not in registered]
    assert not missing, f"Ro'yxatdan o'tmagan scene3d sahna(lar): {sorted(missing)}"


def test_registry_is_not_empty():
    assert _registered_scene_names(), "scene registri bo'sh — vizual effektlar yo'q"


def test_built_site_bundles_the_chosen_scene():
    """E2E: tuzilgan saytning scene3d_three.js i tanlangan sahna registrini va
    HTML i `data-scene3d` atributini haqiqatan olib yurishi kerak."""
    brief = site_builder.parse_site_brief("Kapitan Coffee uchun sayt: kofe va nonushta, narxlar")
    assert brief.get("three_d") is True, "3D standart rejimda yoqilgan bo'lishi shart"
    chosen = brief.get("scene3d") or ""
    assert chosen, "arxetip scene3d tanlamadi"
    files = site_builder.build_site_files(brief)
    js = files.get("assets/scene3d_three.js", "")
    assert "__CONDUIT_SCENES." in js, "saytga sahna registri umuman ulanmagan"
    assert f"__CONDUIT_SCENES.{chosen} =" in js, f"{chosen} registri saytga tushmadi"
    assert f'data-scene3d="{chosen}"' in files["index.html"], "canvas data-scene3d yo'q"


def test_built_scene3d_js_has_no_css_leak():
    """Regressiya: CSS `SCENE3D_JS` raw stringiga tushib qolmasin (pageerror:
    SyntaxError: Unexpected token '.' -> butun skript ishlamaydi, 3D o'chadi)."""
    brief = site_builder.parse_site_brief("Kapitan Coffee uchun sayt: kofe va nonushta, narxlar")
    files = site_builder.build_site_files(brief)
    js = files["assets/scene3d.js"]
    assert ".skip-link" not in js, "CSS scene3d.js ga sizib kirgan"
    assert "@media" not in js, "CSS @media scene3d.js ichida"
    assert js.rstrip().endswith("})();"), "scene3d.js IIFE bilan tugashi kerak"


def test_built_scene3d_js_is_valid_javascript(tmp_path):
    """node mavjud bo'lsa: tuzilgan scene3d.js haqiqiy sintaksis tekshiruvidan o'tadi."""
    node = shutil.which("node")
    if not node:
        return  # node yo'q muhitda statik tekshiruv yetarli
    brief = site_builder.parse_site_brief("Kapitan Coffee uchun sayt: kofe va nonushta, narxlar")
    files = site_builder.build_site_files(brief)
    target = tmp_path / "scene3d.js"
    target.write_text(files["assets/scene3d.js"], encoding="utf-8")
    proc = subprocess.run([node, "--check", str(target)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[:500]
