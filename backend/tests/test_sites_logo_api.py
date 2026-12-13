"""86.4: saytga brend logotipini yuklash (`POST /api/sites/{slug}/logo`).

Xavfsizlik tekshiruvlari ham shu yerda: SVG rad etilishi, magic-bayt mosligi,
hajm chegarasi va noma'lum slug.
"""

from __future__ import annotations

import io
import os
import pathlib

import pytest
import site_store


def _png_bytes() -> bytes:
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGBA", (64, 64), (30, 120, 200, 255)).save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture()
def site(tmp_path, monkeypatch):
    monkeypatch.setenv("CONDUIT_SITE_COPY", "0")
    monkeypatch.setenv("CONDUIT_SITE_IMAGES", "code")
    # `default_root()` conftest tomonidan izolyatsiya qilingan — endpoint ham
    # shu ildizdan o'qiydi, shuning uchun root'ni qo'lda bermaymiz.
    result = site_store.generate_site("Kapitan Coffee uchun sayt: kofe va nonushta")
    return {"root": pathlib.Path(site_store.default_root()), "slug": result["slug"]}


def test_upload_logo_writes_asset_and_renders(site):
    from fastapi.testclient import TestClient
    from main import app

    client = TestClient(app)
    response = client.post(
        f"/api/sites/{site['slug']}/logo",
        files={"file": ("logo.png", _png_bytes(), "image/png")},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["success"] is True
    assert body["logo"] == f"/static/sites/{site['slug']}/assets/brand/logo.png"

    logo_path = site["root"] / site["slug"] / "assets" / "brand" / "logo.png"
    assert logo_path.is_file() and logo_path.stat().st_size > 100
    html = (site["root"] / site["slug"] / "index.html").read_text(encoding="utf-8")
    assert "assets/brand/logo.png" in html


def test_svg_is_rejected(site):
    """SVG ichida `<script>` bo'lishi mumkin — XSS, shuning uchun rad etiladi."""
    from fastapi.testclient import TestClient
    from main import app

    client = TestClient(app)
    payload = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    response = client.post(
        f"/api/sites/{site['slug']}/logo",
        files={"file": ("logo.svg", payload, "image/svg+xml")},
    )
    assert response.status_code == 400
    assert "PNG" in response.json()["detail"]


def test_content_must_match_extension(site):
    from fastapi.testclient import TestClient
    from main import app

    client = TestClient(app)
    response = client.post(
        f"/api/sites/{site['slug']}/logo",
        files={"file": ("logo.png", b"MZ\x90\x00 not a png", "image/png")},
    )
    assert response.status_code == 400
    assert "mos emas" in response.json()["detail"]


def test_oversized_logo_is_rejected(site, monkeypatch):
    import main

    from fastapi.testclient import TestClient

    monkeypatch.setattr(main, "MAX_LOGO_BYTES", 64)
    client = TestClient(main.app)
    response = client.post(
        f"/api/sites/{site['slug']}/logo",
        files={"file": ("logo.png", _png_bytes(), "image/png")},
    )
    assert response.status_code == 400
    assert "katta" in response.json()["detail"]


def test_unknown_slug_returns_404():
    from fastapi.testclient import TestClient
    from main import app

    client = TestClient(app)
    response = client.post(
        "/api/sites/yoq-sayt/logo",
        files={"file": ("logo.png", _png_bytes(), "image/png")},
    )
    assert response.status_code == 404


def test_logo_helper_accepts_webp_only_with_riff_marker():
    import main

    assert main._logo_payload_ok(".webp", b"RIFF\x00\x00\x00\x00WEBPVP8 ") is True
    assert main._logo_payload_ok(".webp", b"RIFF\x00\x00\x00\x00XXXX") is False
    assert main._logo_payload_ok(".png", b"\x89PNG\r\n\x1a\n") is True
    assert main._logo_payload_ok(".png", b"<svg>") is False


def test_sites_view_has_logo_upload_control():
    """UI qo'riqchisi: tugma, endpoint va xato ko'rinishi kodda bor."""
    source = open(
        os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "frontend",
            "src",
            "components",
            "SitesView.tsx",
        ),
        encoding="utf-8",
    ).read()
    assert "/api/sites/${slug}/logo" in source
    assert 'accept="image/png,image/jpeg,image/webp"' in source
    assert "uploadLogo" in source
    assert 'role="alert"' in source
    # SVG ataylab qabul qilinmaydi (XSS) — accept ham, endpoint ham.
    assert "svg" not in source.lower().split("accept=")[1].split("\n")[0]
