"""Saytlar bo'limi: ombor (site_store) va `/api/sites` endpointlari.

Testlar tarmoqsiz: brauzer o'lchovi (`measure`) o'chirilgan, generatsiya
vaqtinchalik papkaga yoziladi. API testlari `default_root` ni monkeypatch
qiladi, shuning uchun haqiqiy `static/sites` tegilinmaydi.
"""
from __future__ import annotations

import json
import os

import pytest

import site_store


GOAL_3D = (
    "Bahor gullar do'koni uchun 3D sayt: yangi gullar va buketlar, "
    "uch o'lchamli sahna bilan, narxlar kerak."
)


def test_empty_root_lists_nothing(tmp_path):
    assert site_store.list_sites(str(tmp_path)) == []


def test_generate_writes_site_and_metadata(tmp_path):
    result = site_store.generate_site("Kapitan Coffee uchun sayt: kofe va nonushta", root=str(tmp_path))
    assert result["success"] is True
    assert result["slug"] == "kapitan-coffee"
    assert result["brand"] == "Kapitan Coffee"
    assert (tmp_path / result["slug"] / "index.html").exists()
    assert (tmp_path / result["slug"] / "site.json").exists()
    assert result["measure"] == {"skipped": True}

    meta = json.loads((tmp_path / result["slug"] / "site.json").read_text(encoding="utf-8"))
    assert meta["brand"] == "Kapitan Coffee"
    assert meta["niche"] == "restaurant"

    listed = site_store.list_sites(str(tmp_path))
    assert [item["slug"] for item in listed] == ["kapitan-coffee"]
    assert listed[0]["url"] == "/static/sites/kapitan-coffee/index.html"
    assert "index.html" in listed[0]["files"]


def test_3d_request_produces_scene_script(tmp_path):
    result = site_store.generate_site(GOAL_3D, root=str(tmp_path))
    assert result["three_d"] is True
    assert result["layout"] == "immersive"
    assert (tmp_path / result["slug"] / "assets" / "scene3d.js").exists()
    html = (tmp_path / result["slug"] / "index.html").read_text(encoding="utf-8")
    assert "scene3d.js" in html and "<canvas" in html


def test_plain_opt_out_has_no_scene_script(tmp_path):
    # 60-bo'lim: standart super sayt; 3D faqat aniq opt-out so'zida o'chadi.
    result = site_store.generate_site(
        "Oddiy sayt: Advokatlar byurosi uchun xizmatlar", root=str(tmp_path)
    )
    assert result["three_d"] is False
    assert result["premium"] is False
    assert not (tmp_path / result["slug"] / "assets" / "scene3d.js").exists()


def test_empty_goal_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        site_store.generate_site("   ", root=str(tmp_path))


@pytest.mark.parametrize("slug", ["../etc", "a/b", "", "A B", "x" * 80, "..", "conduit.db"])
def test_unsafe_slug_is_rejected(tmp_path, slug):
    with pytest.raises(ValueError):
        site_store.get_site(slug, root=str(tmp_path))
    with pytest.raises(ValueError):
        site_store.delete_site(slug, root=str(tmp_path))


def test_get_and_delete_site(tmp_path):
    site_store.generate_site("Nexus Studio uchun AI agentlar studiyasi sayti", root=str(tmp_path))
    site = site_store.get_site("nexus-studio", root=str(tmp_path))
    assert site is not None and site["brand"] == "Nexus Studio"
    assert site_store.get_site("yoq-sayt", root=str(tmp_path)) is None
    assert site_store.delete_site("nexus-studio", root=str(tmp_path)) is True
    assert site_store.get_site("nexus-studio", root=str(tmp_path)) is None
    assert site_store.delete_site("nexus-studio", root=str(tmp_path)) is False


def test_api_lists_and_creates_sites(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from main import app

    monkeypatch.setattr(site_store, "default_root", lambda: str(tmp_path))
    client = TestClient(app)

    assert client.get("/api/sites").json() == {"sites": []}

    response = client.post("/api/sites", json={"goal": "Kapitan Coffee uchun sayt: kofe", "measure": False})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["slug"] == "kapitan-coffee"
    assert body["success"] is True

    listed = client.get("/api/sites").json()["sites"]
    assert [item["slug"] for item in listed] == ["kapitan-coffee"]

    detail = client.get("/api/sites/kapitan-coffee")
    assert detail.status_code == 200 and detail.json()["brand"] == "Kapitan Coffee"
    assert client.get("/api/sites/yoq-sayt").status_code == 404
    assert client.delete("/api/sites/kapitan-coffee").json() == {"slug": "kapitan-coffee", "deleted": True}
    assert client.delete("/api/sites/kapitan-coffee").status_code == 404

    bad = client.post("/api/sites", json={"goal": "  ", "measure": False})
    assert bad.status_code == 400
