"""B2: sayt spetsifikatsiyasini ko'rish/tahrirlash (oflayn testlar).

Bu testlar LLM, tarmoq va brauzersiz ishlaydi: `write_site(fetch_images=False,
llm_copy=False, llm_spec=False)` + `site_store` spec API.
"""
from __future__ import annotations

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import site_builder  # noqa: E402
import site_store  # noqa: E402


GOAL = "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar, yetkazib berish"


def _build(tmp_path, **kwargs):
    out = tmp_path / "kapitan-coffee"
    result = site_builder.write_site(GOAL, str(out), llm_copy=False, fetch_images=False, **kwargs)
    return out, result


def test_design_spec_override_controls_order(tmp_path):
    out, _ = _build(
        tmp_path,
        design_spec={"blocks": ["hero", "faq", "pricing", "features", "cta"], "theme": {"density": "compact"}},
    )
    html = (out / "index.html").read_text(encoding="utf-8")
    marks = {
        "hero": 'class="hero ',
        "faq": 'id="savollar"',
        "pricing": 'id="narxlar"',
        "features": 'id="imkoniyatlar"',
        "cta": 'class="cta"',
    }
    positions = {name: html.index(mark) for name, mark in marks.items()}
    order = sorted(positions, key=positions.get)
    assert order == ["hero", "faq", "pricing", "features", "cta"], (order, positions)
    saved = json.loads((out / "assets" / "design-spec.json").read_text(encoding="utf-8"))
    assert saved["blocks"] == ["hero", "faq", "pricing", "features", "cta"]
    assert saved["rhythm"] == 40


def test_invalid_design_spec_falls_back_to_default(tmp_path):
    out, _ = _build(
        tmp_path,
        design_spec={"blocks": ["faq", "hero", "cta"]},  # hero birinchi emas va juda qisqa
    )
    saved = json.loads((out / "assets" / "design-spec.json").read_text(encoding="utf-8"))
    assert saved["blocks"][0] == "hero"
    assert len(saved["blocks"]) >= 5


def test_copy_overrides_reach_html(tmp_path):
    out, _ = _build(tmp_path, copy_overrides={"brand": "Yangi Brend", "headline": "Yangi sarlavha matni"})
    html = (out / "index.html").read_text(encoding="utf-8")
    assert "Yangi Brend" in html
    assert "Yangi sarlavha matni" in html


def test_read_spec_reports_blocks_and_copy(tmp_path, monkeypatch):
    out, _ = _build(tmp_path)
    monkeypatch.setattr(site_store, "default_root", lambda: str(tmp_path))
    spec = site_store.read_spec("kapitan-coffee")
    assert spec is not None
    assert spec["blocks"][0] == "hero"
    assert spec["slug"] == "kapitan-coffee"
    assert spec["copy"]["headline"]


def test_save_spec_reorders_and_keeps_photos(tmp_path, monkeypatch):
    out, _ = _build(tmp_path)
    photos = out / "assets" / "photos"
    photos.mkdir(parents=True)
    (photos / "work-1.jpg").write_bytes(b"\xff\xd8 fake jpeg")
    (photos / "cta.jpg").write_bytes(b"\xff\xd8 fake jpeg")
    (photos / "CREDITS.json").write_text(
        json.dumps([{"file": "assets/photos/work-1.jpg", "title": "t", "creator": "c", "license": "cc0"}]),
        encoding="utf-8",
    )
    monkeypatch.setattr(site_store, "default_root", lambda: str(tmp_path))
    result = site_store.save_spec(
        "kapitan-coffee",
        {"blocks": ["hero", "showcase", "stats", "features", "cta"], "density": "airy", "copy": {"headline": "Tahrirlangan sarlavha"}},
    )
    assert result["success"] is True
    assert result["photos_kept"] is True
    assert result["spec"]["blocks"] == ["hero", "showcase", "stats", "features", "cta"]
    html = (out / "index.html").read_text(encoding="utf-8")
    assert "Tahrirlangan sarlavha" in html
    assert "assets/photos/work-1.jpg" in html
    assert (photos / "work-1.jpg").exists()


def test_save_spec_rejects_invalid_blocks(tmp_path, monkeypatch):
    _build(tmp_path)
    monkeypatch.setattr(site_store, "default_root", lambda: str(tmp_path))
    with pytest.raises(ValueError):
        site_store.save_spec("kapitan-coffee", {"blocks": ["faq", "cta"], "density": "regular", "copy": {}})


def test_spec_api_get_and_put(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    import main  # noqa: PLC0415 - test muhitida import

    _build(tmp_path)
    monkeypatch.setattr(site_store, "default_root", lambda: str(tmp_path))
    client = TestClient(main.app)

    got = client.get("/api/sites/kapitan-coffee/spec")
    assert got.status_code == 200, got.text
    body = got.json()
    assert body["blocks"][0] == "hero"

    put = client.put(
        "/api/sites/kapitan-coffee/spec",
        json={"blocks": ["hero", "stats", "features", "showcase", "cta"], "density": "compact", "copy": {"headline": "API sarlavha"}},
    )
    assert put.status_code == 200, put.text
    assert put.json()["spec"]["density"] == "compact"

    bad = client.put("/api/sites/kapitan-coffee/spec", json={"blocks": ["cta"], "density": "regular"})
    assert bad.status_code == 400
