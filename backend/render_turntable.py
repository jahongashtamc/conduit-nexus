"""360° turntable video render (Blender headless + ffmpeg).

Ishlash usuli:
    blender --background --python backend/render_turntable.py -- <model.glb> <output_dir>

Natija:
    <output_dir>/turntable.mp4   (H.264, yuv420p, faststart, 1280x720 / 1920x1080)
    <output_dir>/turntable.webm  (VP9, ixtiyoriy, xatolikda o'tkazilib yuboriladi)
    <output_dir>/frame_sheet.png (4x2 kalit kadrlar)

Sifat muhit o'zgaruvchilari:
    CONDUIT_TURNTABLE_QUALITY — preview (1280x720, 64 namunasi) yoki
                                final (1920x1080, 128 namunasi)
    CONDUIT_TURNTABLE_FRAMES  — kadr soni (8..360, standart 60)
"""
from __future__ import annotations

import bpy
import json
import logging
import math
import os
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Tuple

LOGGER = logging.getLogger("nexus.render_turntable")

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
HDRI_PATH = os.path.join(BACKEND_DIR, "assets", "hdri", "studio_small_03_1k.hdr")

QUALITY_PROFILES: Dict[str, Dict[str, int]] = {
    "preview": {"resolution_x": 1280, "resolution_y": 720, "samples": 64},
    "final": {"resolution_x": 1920, "resolution_y": 1080, "samples": 128},
}
QUALITY_CRF: Dict[str, str] = {"preview": "23", "final": "18"}
DEFAULT_QUALITY = "preview"

SOLID_BG = (0.05, 0.05, 0.06)


def clear_scene():
    for obj in list(bpy.context.scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light)


def setup_scene(profile_key: str) -> Dict[str, Any]:
    """Studio yorug'lik (HDRI + key/fill/rim), CYCLES engine, rang boshqaruvi."""
    profile = QUALITY_PROFILES.get(profile_key, QUALITY_PROFILES[DEFAULT_QUALITY])
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = profile["resolution_x"]
    scene.render.resolution_y = profile["resolution_y"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.cycles.samples = profile["samples"]
    scene.cycles.use_denoising = True
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:  # noqa: BLE001
        scene.view_settings.view_transform = "Filmic"

    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nodes = nt.nodes
    links = nt.links
    bg = nodes.get("Background") or nodes.new("ShaderNodeBackground")

    hdri_applied = False
    if os.path.isfile(HDRI_PATH):
        try:
            tex = nodes.new("ShaderNodeTexEnvironment")
            tex.image = bpy.data.images.load(HDRI_PATH)
            links.new(tex.outputs["Color"], bg.inputs["Color"])
            bg.inputs["Strength"].default_value = 1.0
            hdri_applied = True
        except Exception as exc:  # noqa: BLE001
            LOGGER.warning("HDRI yuklanmadi: %s", exc)
    if not hdri_applied:
        bg.inputs["Color"].default_value = (*SOLID_BG, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    def area_light(name: str, location, rotation, size: float, energy: float, color) -> None:
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        ob = bpy.data.objects.new(name, ld)
        ob.location = location
        ob.rotation_euler = rotation
        bpy.context.collection.objects.link(ob)

    area_light("Key", (3.0, -2.0, 4.0), (0.6, 0.2, 0.8), 2.0, 800.0, (1.0, 0.96, 0.90))
    area_light("Fill", (-2.5, 1.0, 2.5), (0.5, -0.3, -0.6), 1.5, 300.0, (0.92, 0.96, 1.0))
    area_light("Rim", (0.0, 3.0, 3.5), (0.4, 3.14159, 0.0), 1.0, 500.0, (1.0, 1.0, 1.0))

    return {
        "quality": profile_key,
        "engine": "CYCLES",
        "samples": profile["samples"],
        "width": profile["resolution_x"],
        "height": profile["resolution_y"],
        "hdri": os.path.basename(HDRI_PATH) if hdri_applied else None,
        "view_transform": scene.view_settings.view_transform,
    }


def import_glb(glb_path: str) -> Tuple[List[Any], Tuple[float, float, float], float]:
    """GLB ni import qiladi, markazni (0,0,0) ga tekishtiraydi.

    Qaytaradi: (mesh obyektlari, markaz, radius metrlarda).
    """
    bpy.ops.import_scene.gltf(filepath=glb_path)
    imported = [ob for ob in bpy.context.selected_objects if ob.type == "MESH"]
    if not imported:
        return [], (0.0, 0.0, 0.0), 0.0
    import mathutils

    all_v: List[mathutils.Vector] = []
    for ob in imported:
        for v in ob.data.vertices:
            all_v.append(ob.matrix_world @ v.co)
    center = sum(all_v, mathutils.Vector((0, 0, 0))) / len(all_v)
    radius = 0.0
    for ob in imported:
        for v in ob.data.vertices:
            radius = max(radius, (ob.matrix_world @ v.co - center).length)
    for ob in imported:
        ob.location -= center
    return imported, tuple(center), max(radius, 0.02)


def apply_finishing(objs: List[Any], radius: float) -> Dict[str, int]:
    """Smooth shading + bevel modifikator (render ko'rinishi uchun, mesh bo'linmasdan)."""
    stats = {"objects": len(objs), "smooth": 0, "bevel": 0}
    width = max(radius * 0.006, 0.001)
    for ob in objs:
        me = ob.data
        if len(me.polygons):
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            stats["smooth"] += 1
        try:
            mod = ob.modifiers.new("RenderBevel", "BEVEL")
            mod.limit_method = "ANGLE"
            mod.angle_limit = math.radians(30.0)
            mod.width = width
            mod.segments = 3
            mod.profile_factor = 0.5
            stats["bevel"] += 1
        except Exception as exc:  # noqa: BLE001
            LOGGER.warning("Bevel qo'shilmadi %s: %s", ob.name, exc)
    return stats


def look_at(cam_obj: Any, target) -> None:
    dx = target[0] - cam_obj.location[0]
    dy = target[1] - cam_obj.location[1]
    dz = target[2] - cam_obj.location[2]
    flat = math.sqrt(dx * dx + dy * dy)
    cam_obj.rotation_euler = (
        math.atan2(flat, -dz) if flat > 0 else 0.0,
        0.0,
        math.atan2(-dx, dy) if flat > 0 else 0.0,
    )


def setup_camera(center, radius: float) -> Tuple[Any, float, float]:
    """Kamerani model oralig'iga joylashtiradi va markazga qaratadi."""
    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    distance = max(radius * 2.5, 3.0)
    height = max(radius * 0.8, 1.4)
    cam.location = (center[0] + distance, center[1], center[2] + height)
    look_at(cam, center)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam, distance, height


#: setup_camera'dan keyrifti to'ldiriladi (render tsikli uchun oddlik)
center_global = (0.0, 0.0, 0.0)
radius_global = 1.0
cam_z_global = 2.2


def render_turntable(model_objs, tmp_dir: str, frames: int = 60):
    os.makedirs(tmp_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = frames

    render_paths: List[str] = []
    for f in range(1, frames + 1):
        scene.frame_set(f)
        angle = 2.0 * math.pi * (f - 1) / frames
        cam = bpy.context.scene.camera
        cam.location = (radius_global * math.cos(angle), radius_global * math.sin(angle), cam_z_global)
        look_at(cam, (center_global[0], center_global[1], center_global[2]))
        render_path = os.path.join(tmp_dir, f"frame_{f:03d}.png")
        scene.render.filepath = render_path
        bpy.ops.render.render(write_still=True)
        render_paths.append(render_path)

    return render_paths


def encode_video(frame_paths, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    list_path = os.path.join(output_dir, "frames.txt")
    abs_dir = os.path.abspath(output_dir)
    with open(list_path, "w") as f:
        for p in frame_paths:
            abs_p = os.path.abspath(p)
            # Forward slashes for ffmpeg concat on Windows
            abs_p = abs_p.replace("\\", "/")
            f.write(f"file '{abs_p}'\n")
            f.write("duration 0.0833\n")

    mp4_path = os.path.join(output_dir, "turntable.mp4")
    webm_path = os.path.join(output_dir, "turntable.webm")

    # FFmpeg ni to'liq yo'li bilan topish (Blender embedded Python'da PATH bo'lishi mumkin emas)
    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin is None:
        # Windows uchun oddiy joylar
        for cand in [
            r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
            r"C:\ffmpeg\bin\ffmpeg.exe",
            r"C:\Users\Kapitan\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe",
        ]:
            if os.path.isfile(cand):
                ffmpeg_bin = cand
                break
    if ffmpeg_bin is None:
        raise RuntimeError("ffmpeg topilmadi")

    cmd_mp4 = [
        ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", list_path,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709",
        "-colorspace", "bt709", "-color_range", "tv",
        "-movflags", "+faststart",
        "-vf", "scale=1280:720:force_original_aspect_ratio=increase:flags=lanczos,crop=1280:720",
        mp4_path,
    ]
    result = subprocess.run(cmd_mp4, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg mp4 xatosi: {result.stderr[-500:]}")

    cmd_webm = [
        ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", list_path,
        "-c:v", "libvpx-vp9",
        "-pix_fmt", "yuv420p",
        "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2",
        webm_path,
    ]
    result = subprocess.run(cmd_webm, capture_output=True, text=True)
    if result.returncode != 0:
        # WebM xatosi — MP4 allaqachon tayyor, shuning uchun xato beramaymiz
        print(f"WebM encoding xatosi (qozonmas): {result.stderr[-200:]}")
        webm_path = None

    return mp4_path, webm_path


def make_frame_sheet(frame_paths, output_dir):
    """PIL bilan kalit kadrlar sheetini yaratadi. PIL yo'q bo'lsa None qaytaradi."""
    try:
        from PIL import Image  # noqa: PLC0415
    except ImportError:
        return None
    os.makedirs(output_dir, exist_ok=True)
    key_indices = [0, len(frame_paths) // 4, len(frame_paths) // 2,
                   3 * len(frame_paths) // 4, len(frame_paths) - 2, len(frame_paths) - 1]
    key_indices = sorted(set(i for i in key_indices if 0 <= i < len(frame_paths)))

    images = [Image.open(frame_paths[i]) for i in key_indices]
    if not images:
        return None

    w, h = images[0].size
    sheet = Image.new("RGB", (w * 3, h * 2), (20, 20, 24))
    positions = [(0, 0), (w, 0), (2 * w, 0),
                 (0, h), (w, h), (2 * w, h)]
    for img, pos in zip(images, positions):
        sheet.paste(img, pos)

    sheet_path = os.path.join(output_dir, "frame_sheet.png")
    sheet.save(sheet_path, "PNG", optimize=True)
    return sheet_path


def main():
    if len(sys.argv) < 3:
        print("Usage: blender --background --python render_turntable.py <model.glb> <output_dir>")
        sys.exit(1)

    glb_path = sys.argv[-2]
    output_dir = sys.argv[-1]

    if not os.path.isfile(glb_path):
        print(f"Model not found: {glb_path}")
        sys.exit(1)

    clear_scene()
    render_meta = setup_scene(quality)
    model_objs, center, radius = import_glb(glb_path)

    if not model_objs:
        print("No mesh found in GLB")
        sys.exit(1)

    # Kadrlarni ASCII vaqtinchalik papkaga render qilamiz (non-ASCII yo'l muammosiga qarshi)
    try:
        frames = int(os.environ.get("CONDUIT_TURNTABLE_FRAMES", "60"))
    except (TypeError, ValueError):
        frames = 60
    frames = min(max(frames, 8), 360)

    tmp_dir = tempfile.mkdtemp(prefix="conduit_turntable_")
    try:
        frame_paths = render_turntable(model_obj, tmp_dir, frames=frames)
        # Kadrlarni output_dir'ga nusxalash (WebM va contact sheet uchun)
        for p in frame_paths:
            fname = os.path.basename(p)
            shutil.copy2(p, os.path.join(output_dir, fname))
        # output_dir'dagi kadrlar bo'yicha video va sheet yaratamiz
        output_frame_paths = [os.path.join(output_dir, os.path.basename(p)) for p in frame_paths]
        mp4_path, webm_path = encode_video(output_frame_paths, output_dir)
        sheet_path = make_frame_sheet(output_frame_paths, output_dir)

        print(json.dumps({
            "success": True,
            "glb": glb_path,
            "frames": len(frame_paths),
            "mp4": mp4_path,
            "mp4_bytes": os.path.getsize(mp4_path),
            "webm": webm_path,
            "webm_bytes": os.path.getsize(webm_path) if webm_path else 0,
            "frame_sheet": sheet_path,
            "output_dir": output_dir,
        }))
    finally:
        try:
            shutil.rmtree(tmp_dir)
        except Exception as exc:
            LOGGER.debug("tmp_dir o'chirilmadi: %s", exc)


if __name__ == "__main__":
    main()
