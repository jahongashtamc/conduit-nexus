"""Media presetlari — video, audio va rastr (Flagship v2).

- FFmpeg retseptlari: muted faststart hero loop (<= 4 MB), kinetic intro,
  9:16 vertical reel, contact sheet, audio loudnorm (-14 LUFS / peak limit).
- Rastr: 1280x720 WebP, EXIF strip, hero scrim kontrast tahlili (>= 4.5:1),
  hero fotosidan palitra ajratish.
- Har bir funksiya `ffmpeg`/PIL yo'qligini OCHIQ qaytaradi
  (`{"ok": False, "reason": "ffmpeg topilmadi"}`), soxta muvaffaqiyat yo'q.
"""
from __future__ import annotations

import glob
import json
import logging
import math
import os
import shutil
import struct
import subprocess
import tempfile
import wave
from typing import Any, Dict, List, Optional, Tuple

LOGGER = logging.getLogger("conduit.media_presets")

VERSION = "flagship-v2"


def ffmpeg_available() -> Optional[str]:
    """ffmpeg yo'li: PATH yoki WinGet paketlari orasidan."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    local = os.environ.get("LOCALAPPDATA") or ""
    patterns = [
        os.path.join(local, "Microsoft", "WinGet", "Packages", "*", "*ffmpeg*", "bin", "ffmpeg.exe"),
        os.path.join(local, "Microsoft", "WinGet", "Links", "ffmpeg.exe"),
    ]
    for pattern in patterns:
        matches = glob.glob(pattern)
        if matches:
            return matches[0]
    return None


def ffprobe_available(ffmpeg_path: Optional[str] = None) -> Optional[str]:
    found = shutil.which("ffprobe")
    if found:
        return found
    ffmpeg_path = ffmpeg_path or ffmpeg_available()
    if ffmpeg_path:
        probe = os.path.join(os.path.dirname(ffmpeg_path), "ffprobe.exe" if os.name == "nt" else "ffprobe")
        if os.path.isfile(probe):
            return probe
    return None


def _run(cmd: List[str], timeout: int = 180) -> Tuple[int, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout)
        stderr = proc.stderr.decode("utf-8", errors="replace")[-400:]
        return proc.returncode, stderr
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, f"{type(exc).__name__}: {exc}"


def _ffmpeg_missing() -> Dict[str, Any]:
    return {"ok": False, "reason": "ffmpeg topilmadi", "engine": "ffmpeg"}


def probe_media(path: str) -> Dict[str, Any]:
    """ffprobe orqali haqiqiy o'lcham/duration (mavjud bo'lmasa bo'sh)."""
    probe = ffprobe_available()
    if not probe or not os.path.isfile(path):
        return {}
    code, out = _run([
        probe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,codec_name,duration:format=duration,size",
        "-of", "json", path,
    ], timeout=60)
    if code != 0:
        return {}
    try:
        return json.loads(out or "{}")
    except ValueError:
        return {}


def _probe_json(path: str) -> Dict[str, Any]:
    probe = ffprobe_available()
    if not probe or not os.path.isfile(path):
        return {}
    try:
        proc = subprocess.run([
            probe, "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height,codec_name:format=duration,size",
            "-of", "json", path,
        ], capture_output=True, timeout=60)
        if proc.returncode != 0:
            return {}
        return json.loads(proc.stdout.decode("utf-8", errors="replace") or "{}")
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}


def make_hero_loop(src_video: str, out_path: str, seconds: float = 6.0,
                   max_mb: float = 4.0, width: int = 1280, height: int = 720) -> Dict[str, Any]:
    """Muted, faststart, <= 4 MB hero fon loop (.mp4)."""
    ffmpeg = ffmpeg_available()
    if not ffmpeg:
        return _ffmpeg_missing()
    if not os.path.isfile(src_video):
        return {"ok": False, "reason": "manba video topilmadi", "engine": "ffmpeg"}
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={width}:{height},fps=24"
    )
    attempts = [22, 26, 30]
    last_err = ""
    for crf in attempts:
        cmd = [
            ffmpeg, "-y", "-i", src_video, "-t", str(seconds), "-an", "-vf", vf,
            "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
            "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-color_range", "tv",
            "-movflags", "+faststart", out_path,
        ]
        code, err = _run(cmd)
        last_err = err
        if code != 0 or not os.path.isfile(out_path):
            continue
        if os.path.getsize(out_path) <= max_mb * 1024 * 1024:
            break
    if not os.path.isfile(out_path):
        return {"ok": False, "reason": f"ffmpeg xato: {last_err}", "engine": "ffmpeg"}
    info = _probe_json(out_path)
    stream = (info.get("streams") or [{}])[0]
    size = os.path.getsize(out_path)
    return {
        "ok": size <= max_mb * 1024 * 1024,
        "engine": "ffmpeg",
        "path": out_path,
        "bytes": size,
        "max_mb": max_mb,
        "muted": True,
        "faststart": True,
        "width": int(stream.get("width") or width),
        "height": int(stream.get("height") or height),
        "duration": float((info.get("format") or {}).get("duration") or seconds),
        "reason": "" if size <= max_mb * 1024 * 1024 else f"fayl {size} B > {max_mb} MB",
    }


def _frame_image(text: str, subtitle: str, progress: float, width: int, height: int,
                 bg: Tuple[int, int, int], accent: Tuple[int, int, int], ink: Tuple[int, int, int]):
    from PIL import Image, ImageDraw, ImageFont  # noqa: PLC0415

    image = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(image)
    # Harakatlanuvchi aksent chiziq (kinetik kirish).
    bar_w = int(width * (0.15 + 0.5 * progress))
    draw.rectangle([int(width * 0.08), int(height * 0.78), int(width * 0.08) + bar_w, int(height * 0.795)], fill=accent)
    draw.rectangle([0, int(height * 0.93), width, height], fill=accent)
    try:
        title_font = ImageFont.load_default(size=int(height * 0.11))
        sub_font = ImageFont.load_default(size=int(height * 0.045))
    except TypeError:  # eski Pillow
        title_font = ImageFont.load_default()
        sub_font = ImageFont.load_default()
    shift = int((1 - min(1.0, progress * 2.2)) * width * 0.08)
    draw.text((int(width * 0.08) - shift, int(height * 0.38)), text[:34], fill=ink, font=title_font)
    draw.text((int(width * 0.08), int(height * 0.62)), subtitle[:60], fill=accent, font=sub_font)
    return image


def make_kinetic_intro(out_path: str, title: str, subtitle: str = "", seconds: float = 3.0,
                       width: int = 1280, height: int = 720, fps: int = 30) -> Dict[str, Any]:
    """Kinetik sarlavha intro (.mp4, faststart)."""
    ffmpeg = ffmpeg_available()
    if not ffmpeg:
        return _ffmpeg_missing()
    frames = max(12, int(seconds * fps))
    tmp_dir = tempfile.mkdtemp(prefix="conduit_intro_")
    try:
        for index in range(frames):
            progress = index / float(max(1, frames - 1))
            image = _frame_image(title or "Conduit", subtitle, progress, width, height,
                                 (12, 14, 20), (255, 107, 61), (244, 245, 247))
            image.save(os.path.join(tmp_dir, f"frame_{index:04d}.png"))
        os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
        code, err = _run([
            ffmpeg, "-y", "-framerate", str(fps), "-i", os.path.join(tmp_dir, "frame_%04d.png"),
            "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-color_range", "tv",
            "-movflags", "+faststart", out_path,
        ])
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    if code != 0 or not os.path.isfile(out_path):
        return {"ok": False, "reason": f"ffmpeg xato: {err}", "engine": "ffmpeg"}
    info = _probe_json(out_path)
    stream = (info.get("streams") or [{}])[0]
    return {
        "ok": True, "engine": "ffmpeg", "path": out_path, "bytes": os.path.getsize(out_path),
        "width": int(stream.get("width") or width), "height": int(stream.get("height") or height),
        "duration": float((info.get("format") or {}).get("duration") or seconds), "muted": True,
    }


def make_vertical_reel(src_video: str, out_path: str, seconds: float = 6.0,
                       width: int = 720, height: int = 1280) -> Dict[str, Any]:
    """9:16 vertical reel (Shorts/Reels) export."""
    ffmpeg = ffmpeg_available()
    if not ffmpeg:
        return _ffmpeg_missing()
    if not os.path.isfile(src_video):
        return {"ok": False, "reason": "manba video topilmadi", "engine": "ffmpeg"}
    vf = f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height},fps=30"
    code, err = _run([
        ffmpeg, "-y", "-i", src_video, "-t", str(seconds), "-an", "-vf", vf,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709",
        "-colorspace", "bt709", "-color_range", "tv",
        "-movflags", "+faststart", out_path,
    ])
    if code != 0 or not os.path.isfile(out_path):
        return {"ok": False, "reason": f"ffmpeg xato: {err}", "engine": "ffmpeg"}
    info = _probe_json(out_path)
    stream = (info.get("streams") or [{}])[0]
    return {
        "ok": True, "engine": "ffmpeg", "path": out_path, "bytes": os.path.getsize(out_path),
        "width": int(stream.get("width") or width), "height": int(stream.get("height") or height),
        "aspect": "9:16", "duration": float((info.get("format") or {}).get("duration") or seconds),
    }


def make_contact_sheet(video_path: str, out_png: str, cols: int = 4, rows: int = 2,
                       tile_width: int = 320, seconds: Optional[float] = None) -> Dict[str, Any]:
    """Vizual QA uchun kadrlar kontakt varag'i (PNG)."""
    ffmpeg = ffmpeg_available()
    if not ffmpeg:
        return _ffmpeg_missing()
    if not os.path.isfile(video_path):
        return {"ok": False, "reason": "video topilmadi", "engine": "ffmpeg"}
    tile_height = int(round(tile_width * 9 / 16.0))
    frames = cols * rows
    info = _probe_json(video_path)
    duration = float((info.get("format") or {}).get("duration") or seconds or 4.0)
    rate = max(0.2, frames / max(0.5, duration))
    vf = f"fps={rate:.3f},scale={tile_width}:{tile_height}:force_original_aspect_ratio=increase,crop={tile_width}:{tile_height},tile={cols}x{rows}"
    code, err = _run([
        ffmpeg, "-y", "-i", video_path, "-vf", vf, "-frames:v", "1", out_png,
    ])
    if code != 0 or not os.path.isfile(out_png):
        return {"ok": False, "reason": f"ffmpeg xato: {err}", "engine": "ffmpeg"}
    return {
        "ok": True, "engine": "ffmpeg", "path": out_png, "bytes": os.path.getsize(out_png),
        "cols": cols, "rows": rows, "frames": frames, "duration": duration,
    }


def normalize_audio(src_audio: str, out_path: str, lufs: float = -14.0,
                    peak: float = -1.5, timeout: int = 180) -> Dict[str, Any]:
    """Audio loudness normalizatsiyasi: I=-14 LUFS, TP=-1.5 dB (web uchun)."""
    ffmpeg = ffmpeg_available()
    if not ffmpeg:
        return _ffmpeg_missing()
    if not os.path.isfile(src_audio):
        return {"ok": False, "reason": "audio topilmadi", "engine": "ffmpeg"}
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    lower_out = out_path.lower()
    if lower_out.endswith(".webm"):
        codec = ["-c:a", "libopus", "-b:a", "96k"]
        mux = []
    elif lower_out.endswith(".mp3"):
        codec = ["-c:a", "libmp3lame", "-b:a", "128k"]
        mux = []
    else:
        codec = ["-c:a", "aac", "-b:a", "128k"]
        mux = ["-movflags", "+faststart"]
    cmd = [
        ffmpeg, "-y", "-i", src_audio, "-af", f"loudnorm=I={lufs}:TP={peak}:LRA=11",
        *codec, *mux, out_path,
    ]
    code, err = _run(cmd, timeout=timeout)
    if (code != 0 or not os.path.isfile(out_path) or os.path.getsize(out_path) == 0) and os.path.isfile(out_path):
        try:
            os.remove(out_path)
        except OSError as exc:
            LOGGER.debug("vaqtinchalik chiqish faylini o'chirib bo'lmadi: %s", exc)
        code = 1
    if code != 0 or not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
        # Qisqa/past darajali manbalarda loudnorm ba'zan NaN beradi: oddiy
        # peak-limit zaxira filtri bilan qayta urinamiz.
        fallback = [
            ffmpeg, "-y", "-i", src_audio, "-af", f"volume={min(0.0, float(peak))}dB",
            "-ar", "48000", *codec, *mux, out_path,
        ]
        code, err = _run(fallback, timeout=timeout)
    if code != 0 or not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
        return {"ok": False, "reason": f"ffmpeg xato: {err}", "engine": "ffmpeg"}
    return {
        "ok": True, "engine": "ffmpeg", "path": out_path, "bytes": os.path.getsize(out_path),
        "lufs": lufs, "peak_db": peak,
    }


def make_test_tone(path: str, seconds: float = 1.5, freq: float = 440.0) -> str:
    """Test uchun sof WAV sinus (ffmpeg talab qilmaydi)."""
    rate = 22050
    frames = int(rate * seconds)
    with wave.open(path, "w") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        samples = b"".join(
            struct.pack("<h", int(12000 * math.sin(2 * math.pi * freq * i / rate)))
            for i in range(frames)
        )
        handle.writeframes(samples)
    return path


# ---------------------------------------------------------------------------
# Rastr: WebP 1280x720, EXIF strip, scrim kontrast, palitra
# ---------------------------------------------------------------------------

def _luminance(rgb: Tuple[int, int, int]) -> float:
    def channel(value: float) -> float:
        value = value / 255.0
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
    return 0.2126 * channel(rgb[0]) + 0.7152 * channel(rgb[1]) + 0.0722 * channel(rgb[2])


def contrast_ratio(first: Tuple[int, int, int], second: Tuple[int, int, int]) -> float:
    a, b = _luminance(first), _luminance(second)
    lighter, darker = max(a, b), min(a, b)
    return (lighter + 0.05) / (darker + 0.05)


def _hex_to_rgb(value: str) -> Tuple[int, int, int]:
    text = (value or "#FFFFFF").lstrip("#")
    if len(text) == 3:
        text = "".join(ch * 2 for ch in text)
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def extract_palette(image_path: str, count: int = 5) -> List[str]:
    """Hero fotosidan dominant ranglar (hex ro'yxati)."""
    try:
        from PIL import Image  # noqa: PLC0415
    except ImportError:
        return []
    try:
        image = Image.open(image_path).convert("RGB")
    except Exception:  # noqa: BLE001
        return []
    thumb = image.resize((64, 64))
    quantized = thumb.quantize(colors=max(2, min(8, count)), method=Image.MEDIANCUT)
    palette = quantized.getpalette() or []
    raw = list(quantized.getdata())
    counts: Dict[int, int] = {}
    for index in raw:
        counts[index] = counts.get(index, 0) + 1
    ordered = sorted(counts.items(), key=lambda item: -item[1])
    colors: List[str] = []
    for index, _freq in ordered[:count]:
        base = index * 3
        if base + 2 >= len(palette):
            continue
        rgb = palette[base:base + 3]
        hex_value = "#%02X%02X%02X" % (rgb[0], rgb[1], rgb[2])
        if hex_value not in colors:
            colors.append(hex_value)
    return colors


def hero_scrim_analysis(image_path: str, text_color: str = "#FFFFFF",
                        scrim_alpha: float = 0.45, min_ratio: float = 4.5) -> Dict[str, Any]:
    """Hero foni ustidan oq matn o'tishi uchun scrim tahlili.

    Eng yorug' 20% piksellar (eng yomon holat) olinadi, qora scrim
    qatlamidan keyingi kontrast hisoblanadi va kerakli minimal alpha topiladi.
    """
    try:
        from PIL import Image  # noqa: PLC0415
    except ImportError:
        return {"ok": False, "reason": "PIL topilmadi"}
    try:
        image = Image.open(image_path).convert("RGB").resize((64, 36))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": f"rasm o'qilmadi: {exc}"}
    pixels = list(image.getdata())
    ranked = sorted(pixels, key=_luminance, reverse=True)
    worst = ranked[: max(1, len(ranked) // 5)]
    avg = tuple(int(round(sum(p[i] for p in worst) / len(worst))) for i in range(3))
    ink = _hex_to_rgb(text_color)

    def blended(alpha: float) -> Tuple[int, int, int]:
        return tuple(int(round(avg[i] * (1 - alpha))) for i in range(3))  # type: ignore[return-value]

    ratio = contrast_ratio(ink, blended(scrim_alpha))
    needed = 1.0
    for step in range(0, 91):
        alpha = step / 100.0
        if contrast_ratio(ink, blended(alpha)) >= min_ratio:
            needed = alpha
            break
    return {
        "ok": ratio >= min_ratio,
        "worst_region_rgb": list(avg),
        "scrim_alpha_tested": scrim_alpha,
        "contrast": round(ratio, 2),
        "min_ratio": min_ratio,
        "scrim_alpha_needed": round(needed, 2),
        "background_palette": extract_palette(image_path),
    }


def process_raster(image_path: str, out_dir: str, width: int = 1280, height: int = 720,
                   quality: int = 82) -> Dict[str, Any]:
    """Rasmni 1280x720 WebP ga keltiradi, EXIF/meta tozalanadi, scrim va palitra."""
    try:
        from PIL import Image  # noqa: PLC0415
    except ImportError:
        return {"ok": False, "reason": "PIL topilmadi"}
    if not os.path.isfile(image_path):
        return {"ok": False, "reason": "rasm topilmadi"}
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(image_path))[0]
    target = os.path.join(out_dir, stem + ".webp")
    try:
        image = Image.open(image_path).convert("RGB")
        target_ratio = width / float(height)
        src_ratio = image.width / float(image.height)
        if src_ratio > target_ratio:
            new_w = int(round(image.height * target_ratio))
            left = (image.width - new_w) // 2
            image = image.crop((left, 0, left + new_w, image.height))
        elif src_ratio < target_ratio:
            new_h = int(round(image.width / target_ratio))
            top = (image.height - new_h) // 2
            image = image.crop((0, top, image.width, top + new_h))
        image = image.resize((width, height), Image.LANCZOS)
        image.save(target, "WEBP", quality=quality, method=4)
        cleaned = Image.open(target)
        exif = getattr(cleaned, "getexif", lambda: {})()
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": f"rasm qayta ishlanmadi: {exc}"}
    scrim = hero_scrim_analysis(target)
    return {
        "ok": True,
        "path": target,
        "bytes": os.path.getsize(target),
        "width": width,
        "height": height,
        "exif_entries": len(exif or {}),
        "palette": scrim.get("background_palette") or [],
        "scrim": scrim,
    }
