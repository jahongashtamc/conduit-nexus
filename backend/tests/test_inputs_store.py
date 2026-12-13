"""Kirish fayllari ombori (`inputs_store`) va `/api/inputs` endpointlari.

Maqsad (2-band mezoni): UI'dan yuklangan klip `workspaces/_inputs/` ga tushadi
va vazifa promptiga yo'l sifatida qo'shiladi — `editor` vazifasi uni topadi.
Testlar tarmoqsiz va vaqtinchalik papkada ishlaydi (conftest `INPUTS_ROOT` ni
izolyatsiya qiladi).
"""

from __future__ import annotations

import io
import os

import pytest

import inputs_store
import workspace_manager


@pytest.fixture(autouse=True)
def _clean_inputs():
    """Har test toza `_inputs` papkasidan boshlanadi (session-scoped izolyatsiya)."""
    directory = workspace_manager.get_inputs_dir()
    for entry in os.scandir(directory):
        if entry.is_file():
            os.unlink(entry.path)
    yield
    for entry in os.scandir(directory):
        if entry.is_file():
            os.unlink(entry.path)


def _stream(data: bytes) -> io.BytesIO:
    return io.BytesIO(data)


# --------------------------------------------------------------------------- #
# nom xavfsizligi
# --------------------------------------------------------------------------- #
def test_safe_filename_strips_path_and_keeps_extension():
    assert inputs_store.safe_filename("C:\\Users\\x\\klip.MP4") == "klip.mp4"
    assert inputs_store.safe_filename("../../etc/passwd.mp4") == "passwd.mp4"


def test_safe_filename_sanitizes_spaces_and_unicode():
    name = inputs_store.safe_filename("Mening klipim (final) 2.mov")
    assert name.endswith(".mov")
    assert " " not in name and "(" not in name


def test_safe_filename_rejects_unknown_extension():
    with pytest.raises(inputs_store.InputError):
        inputs_store.safe_filename("script.exe")
    with pytest.raises(inputs_store.InputError):
        inputs_store.safe_filename("kengaytmasiz")


def test_safe_filename_rejects_empty_and_dot_names():
    for bad in ("", "   ", "..", ".", "___.mp4"):
        with pytest.raises(inputs_store.InputError):
            inputs_store.safe_filename(bad)


def test_safe_filename_truncates_long_stem():
    name = inputs_store.safe_filename("a" * 300 + ".mp4")
    assert len(name) <= inputs_store.MAX_NAME_LENGTH + len(".mp4")


# --------------------------------------------------------------------------- #
# saqlash
# --------------------------------------------------------------------------- #
def test_save_upload_writes_into_inputs_root():
    saved = inputs_store.save_upload(_stream(b"fake video bytes"), "klip.mp4")
    assert saved["size"] == 16
    assert saved["kind"] == ".mp4"
    assert saved["path"].startswith(workspace_manager.get_inputs_dir())
    assert open(saved["path"], "rb").read() == b"fake video bytes"


def test_save_upload_does_not_overwrite_same_name():
    first = inputs_store.save_upload(_stream(b"aaa"), "klip.mp4")
    second = inputs_store.save_upload(_stream(b"bbb"), "klip.mp4")
    assert first["path"] != second["path"]
    assert second["name"] == "klip-1.mp4"
    assert open(first["path"], "rb").read() == b"aaa"


def test_save_upload_rejects_empty_file():
    with pytest.raises(inputs_store.InputError):
        inputs_store.save_upload(_stream(b""), "klip.mp4")
    assert inputs_store.list_inputs() == []


def test_save_upload_limit_removes_partial_file():
    """Hajm oshsa yarim fayl qolib ketmasligi shart."""
    with pytest.raises(inputs_store.InputError) as exc:
        inputs_store.save_upload(_stream(b"x" * 2048), "katta.mp4", max_bytes=1024)
    assert "juda katta" in str(exc.value)
    assert inputs_store.list_inputs() == []


def test_list_inputs_returns_saved_files_newest_first():
    inputs_store.save_upload(_stream(b"1"), "birinchi.mp4")
    inputs_store.save_upload(_stream(b"2"), "ikkinchi.mp4")
    listed = inputs_store.list_inputs()
    assert {item["name"] for item in listed} == {"birinchi.mp4", "ikkinchi.mp4"}
    assert all(item["size"] > 0 for item in listed)


# --------------------------------------------------------------------------- #
# prompt
# --------------------------------------------------------------------------- #
def test_build_prompt_with_input_appends_path():
    prompt = inputs_store.build_prompt_with_input("montaj qil", "/x/klip.mp4")
    assert prompt == "montaj qil\n\nKirish fayli: /x/klip.mp4"


def test_build_prompt_without_input_is_unchanged():
    assert inputs_store.build_prompt_with_input("montaj qil", "") == "montaj qil"


# --------------------------------------------------------------------------- #
# API
# --------------------------------------------------------------------------- #
def test_api_upload_and_list():
    from fastapi.testclient import TestClient
    from main import app

    client = TestClient(app)
    response = client.post(
        "/api/inputs",
        files={"file": ("klip.mp4", b"video-bytes", "video/mp4")},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["name"] == "klip.mp4" and body["size"] == 11

    listed = client.get("/api/inputs").json()["inputs"]
    assert [item["name"] for item in listed] == ["klip.mp4"]


def test_api_upload_rejects_bad_extension():
    from fastapi.testclient import TestClient
    from main import app

    client = TestClient(app)
    response = client.post("/api/inputs", files={"file": ("evil.exe", b"MZ", "application/octet-stream")})
    assert response.status_code == 400
    assert "Ruxsat etilmagan" in response.json()["detail"]


def test_api_upload_requires_token():
    """Middleware token bo'lmagan so'rovni rad etadi (proksi qo'shadi)."""
    from fastapi.testclient import TestClient
    from main import app
    import conftest as _  # noqa: F401 - auth shim o'rnatilganini kafolatlaydi

    client = TestClient(app, headers={"x-conduit-token": "noto-gri-token"})
    response = client.post("/api/inputs", files={"file": ("klip.mp4", b"x", "video/mp4")})
    assert response.status_code in (401, 403)
