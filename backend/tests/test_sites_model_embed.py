"""58.7: sayt ichiga 3D model embed (statik saytda `/api/models` 401 muammosi).

Muammoning ildizi: `scene3d_three.js` modelni `/api/models?limit=1` orqali olardi,
lekin bu endpoint token talab qiladi — nashr etilgan statik saytda 401 va model
ko'rinmaydi. Yechim: model build vaqtida `assets/models/` ga nusxalanadi.
"""

from __future__ import annotations

import json
import os

import model_gen
import site_builder


def _glb(tmp_path, kind: str = "robot") -> str:
    path = str(tmp_path / f"{kind}.glb")
    info = model_gen.build_model(kind, path)
    assert info["triangles"] != 0
    return path


def _minimal_site(out_dir) -> None:
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)
    html = (
        "<!doctype html><html lang=\"uz\"><body>"
        '<canvas class="scene3d scene3d--world" data-scene="world" '
        'data-variant="model" aria-hidden="true"></canvas>'
        "</body></html>"
    )
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as handle:
        handle.write(html)
    with open(os.path.join(out_dir, "site.json"), "w", encoding="utf-8") as handle:
        json.dump({"brand": "Test", "slug": "test"}, handle)


def test_embed_copies_model_and_patches_html(tmp_path):
    out = tmp_path / "site"
    out.mkdir()
    _minimal_site(out)
    glb = _glb(tmp_path)

    info = site_builder._embed_site_model(str(out), {"three_variant": "model"}, glb)

    assert info is not None
    assert info["path"].startswith("assets/models/")
    copied = out / info["path"]
    assert copied.is_file() and copied.stat().st_size == os.path.getsize(glb)

    html = (out / "index.html").read_text(encoding="utf-8")
    assert f'data-model="{info["path"]}"' in html
    meta = json.loads((out / "site.json").read_text(encoding="utf-8"))
    assert meta["model"] == info["path"]


def test_embed_is_skipped_for_non_model_variant(tmp_path):
    out = tmp_path / "site"
    out.mkdir()
    _minimal_site(out)
    glb = _glb(tmp_path)
    assert site_builder._embed_site_model(str(out), {"three_variant": "city"}, glb) is None
    assert not (out / "assets" / "models").exists()


def test_embed_rejects_missing_model(tmp_path):
    out = tmp_path / "site"
    out.mkdir()
    _minimal_site(out)
    assert site_builder._embed_site_model(str(out), {"three_variant": "model"}, None) is None


def test_embed_rejects_oversized_model(tmp_path, monkeypatch):
    out = tmp_path / "site"
    out.mkdir()
    _minimal_site(out)
    glb = _glb(tmp_path)
    monkeypatch.setattr(site_builder, "MAX_SITE_MODEL_BYTES", 16)
    assert site_builder._embed_site_model(str(out), {"three_variant": "model"}, glb) is None


def test_write_site_embeds_model_when_variant_is_model(tmp_path, monkeypatch):
    """To'liq yo'l: write_site modelni nusxalaydi va quality.models ni to'ldiradi."""
    monkeypatch.setattr(site_builder, "_pick_three_variant", lambda brief: "model")
    glb = _glb(tmp_path, "chair")

    result = site_builder.write_site(
        "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar, 3D sahna bilan",
        str(tmp_path / "site"),
        llm_copy=False,
        fetch_images=False,
        model_path=glb,
    )

    assert result["model"] is not None
    embedded = tmp_path / "site" / result["model"]["path"]
    assert embedded.is_file()
    html = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert 'data-model="assets/models/' in html
    meta = json.loads((tmp_path / "site" / "site.json").read_text(encoding="utf-8"))
    assert meta["three_variant"] == "model"
    assert meta["model"] == result["model"]["path"]
    assert result["quality"]["models"]["count"] == 1
    assert result["quality"]["models"]["bytes"] == embedded.stat().st_size


def test_write_site_without_model_reports_zero(tmp_path, monkeypatch):
    monkeypatch.setattr(site_builder, "_pick_three_variant", lambda brief: "model")
    result = site_builder.write_site(
        "Advokatlar byurosi uchun sayt: xizmatlar",
        str(tmp_path / "site"),
        llm_copy=False,
        fetch_images=False,
    )
    assert result["model"] is None
    assert result["quality"]["models"]["count"] == 0


def test_scene_script_prefers_relative_model_path():
    """JS avval `data-model` nisbiy yo'lini yuklashi shart (API zaxira bo'lib qoladi)."""
    js = open(
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "scene3d_three.js"),
        encoding="utf-8",
    ).read()
    # Nisbiy yo'l `loadFirstModel` ichida birinchi tekshiriladi.
    assert "var local = canvas.getAttribute('data-model');" in js
    assert "if (!local || typeof fetch !== 'function') { loadFromApi(group); return; }" in js
    assert "fetch(local)" in js
    # API faqat zaxira sifatida qoladi.
    assert ".catch(function () { loadFromApi(group); });" in js
