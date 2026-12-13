"""Kirish fayllari ombori — `workspaces/_inputs/`.

Nima uchun: `video_render` va boshqa instrumentlar tashqi faylni (klip, audio,
rasm, GLB) vazifa ichidan oladi. UI'dan yuklangan fayl shu papkaga tushadi va
vazifa promptiga yo'l sifatida qo'shiladi (`resolve_input` uni topadi).

Xavfsizlik: nom tozalanadi (path traversal yo'q), kengaytma allowlist bilan
cheklanadi, hajm chegarasi oshsa fayl O'CHIRILADI va aniq xato qaytadi.
"""

from __future__ import annotations

import logging
import os
import re
import time

import workspace_manager

LOGGER = logging.getLogger("conduit.inputs")

# 512 MB — 4K klip uchun yetarli, diskni to'ldirib yubormaydi.
MAX_UPLOAD_BYTES = int(os.environ.get("CONDUIT_MAX_UPLOAD_BYTES", str(512 * 1024 * 1024)))

ALLOWED_EXTENSIONS = frozenset(
    {
        ".mp4",
        ".mov",
        ".mkv",
        ".webm",
        ".avi",
        ".m4v",
        ".mp3",
        ".wav",
        ".m4a",
        ".flac",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".gif",
        ".glb",
        ".gltf",
        ".obj",
        ".fbx",
    }
)

_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
MAX_NAME_LENGTH = 80


class InputError(ValueError):
    """Yuklash qoidasi buzildi — endpoint 400 qaytaradi."""


def safe_filename(raw: str) -> str:
    """Foydalanuvchi bergan nomni xavfsiz, allowlist'dagi nomga aylantiradi."""
    name = (raw or "").replace("\\", "/").split("/")[-1].strip()
    name = _NAME_RE.sub("_", name).lstrip("._")
    if not name:
        raise InputError("Fayl nomi bo'sh")
    stem, extension = os.path.splitext(name)
    extension = extension.lower()
    if extension not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise InputError(f"Ruxsat etilmagan fayl turi: {extension or 'kengaytmasiz'} ({allowed})")
    stem = (stem or "input")[:MAX_NAME_LENGTH]
    return f"{stem}{extension}"


def unique_target(directory: str, name: str) -> str:
    """Bir xil nom bo'lsa `-1`, `-2` qo'shadi (eskisini ustiga yozmaydi)."""
    stem, extension = os.path.splitext(name)
    candidate = os.path.join(directory, name)
    index = 1
    while os.path.exists(candidate):
        candidate = os.path.join(directory, f"{stem}-{index}{extension}")
        index += 1
    return candidate


def save_upload(stream, filename: str, max_bytes: int | None = None) -> dict:
    """Oqimni `_inputs` ga yozadi; hajm oshsa faylni o'chirib xato beradi."""
    limit = MAX_UPLOAD_BYTES if max_bytes is None else max_bytes
    directory = workspace_manager.get_inputs_dir()
    name = safe_filename(filename)
    target = unique_target(directory, name)
    size = 0
    try:
        with open(target, "wb") as handle:
            while True:
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > limit:
                    raise InputError(
                        f"Fayl juda katta: {size} B > {limit} B "
                        f"(CONDUIT_MAX_UPLOAD_BYTES bilan oshirish mumkin)"
                    )
                handle.write(chunk)
        if size == 0:
            raise InputError("Bo'sh fayl yuklanmadi")
    except InputError:
        _remove_quietly(target)
        raise
    except OSError as exc:
        _remove_quietly(target)
        raise InputError(f"Fayl yozilmadi: {exc}") from exc
    return {
        "name": os.path.basename(target),
        "path": target,
        "size": size,
        "kind": os.path.splitext(target)[1].lower(),
    }


def _remove_quietly(path: str) -> None:
    try:
        if os.path.exists(path):
            os.unlink(path)
    except OSError as exc:
        # Yarim yozilgan fayl qolishi mumkin, lekin xato jim yutilmaydi.
        LOGGER.warning("Yarim yozilgan fayl o'chirilmadi (%s): %s", path, exc)


def list_inputs() -> list[dict]:
    """`_inputs` dagi fayllar ro'yxati (yangi birinchi)."""
    directory = workspace_manager.get_inputs_dir()
    items: list[dict] = []
    try:
        entries = list(os.scandir(directory))
    except OSError:
        return items
    for entry in entries:
        if not entry.is_file():
            continue
        try:
            stat = entry.stat()
        except OSError:
            continue
        items.append(
            {
                "name": entry.name,
                "path": entry.path,
                "size": stat.st_size,
                "modified": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(stat.st_mtime)),
            }
        )
    items.sort(key=lambda item: item["modified"], reverse=True)
    return items


def build_prompt_with_input(prompt: str, path: str) -> str:
    """Vazifa promptiga kirish fayli yo'lini qo'shadi (agent uni topadi)."""
    clean = (path or "").strip()
    if not clean:
        return prompt
    return f"{prompt.rstrip()}\n\nKirish fayli: {clean}"
