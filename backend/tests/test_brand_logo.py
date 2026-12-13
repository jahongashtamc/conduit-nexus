"""Brend logotipi: write_site(logo_path=...) (85.8)."""
from __future__ import annotations

import os
import struct
import sys
import zlib

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import site_builder


def _png(path, size=24):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + b"\x20\x60\xa0" * size for _ in range(size))
    data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as fh:
        fh.write(data)


@pytest.fixture(scope="module")
def logo(tmp_path_factory):
    path = tmp_path_factory.mktemp("brand") / "logo.png"
    _png(path)
    return str(path)


def test_logo_is_copied_and_rendered(tmp_path, logo):
    result = site_builder.write_site(
        "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar",
        str(tmp_path / "site"),
        llm_copy=False,
        fetch_images=False,
        logo_path=logo,
    )
    html = open(result["index_path"], encoding="utf-8").read()
    assert "assets/brand/logo.png" in html
    assert os.path.isfile(tmp_path / "site" / "assets" / "brand" / "logo.png")
    assert result["quality"]["assets_ok"] is True
    assert not result["quality"]["warnings"]


def test_without_logo_initial_is_used(tmp_path):
    result = site_builder.write_site(
        "Kapitan Coffee uchun sayt: kofe va nonushta, narxlar",
        str(tmp_path / "site2"),
        llm_copy=False,
        fetch_images=False,
    )
    html = open(result["index_path"], encoding="utf-8").read()
    assert "assets/brand/" not in html
    assert result["quality"]["assets_ok"] is True
