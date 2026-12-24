"""360° turntable video render (Blender headless + ffmpeg).

Ishlash usuli:
    blender --background --python backend/render_turntable.py -- <model.glb> <output_dir>

Natija:
    <output_dir>/turntable.mp4   (H.264, yuv420p, faststart, <=4MB, 1280x720)
    <output_dir>/turntable.webm  (VP9, 1280x720)
    <output_dir>/frame_sheet.png (4x2 kalit kadrlar)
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

LOGGER = logging.getLogger("nexus.render_turntable")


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


def setup_scene():
    """Studio yorug'lik + kamera + HDRI dunyo."""
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.05, 0.05, 0.06, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    ld = bpy.data.lights.new("Key", "AREA")
    ld.energy = 800.0
    ld.size = 2.0
    ld.color = (1.0, 0.96, 0.90)
    ko = bpy.data.objects.new("Key", ld)
    ko.location = (3.0, -2.0, 4.0)
    ko.rotation_euler = (0.6, 0.2, 0.8)
    bpy.context.collection.objects.link(ko)

    ld2 = bpy.data.lights.new("Fill", "AREA")
    ld2.energy = 300.0
    ld2.size = 1.5
    ld2.color = (0.92, 0.96, 1.0)
    fo = bpy.data.objects.new("Fill", ld2)
    fo.location = (-2.5, 1.0, 2.5)
    fo.rotation_euler = (0.5, -0.3, -0.6)
    bpy.context.collection.objects.link(fo)

    ld3 = bpy.data.lights.new("Rim", "AREA")
    ld3.energy = 500.0
    ld3.size = 1.0
    ld3.color = (1.0, 1.0, 1.0)
    ro = bpy.data.objects.new("Rim", ld3)
    ro.location = (0.0, 3.0, 3.5)
    ro.rotation_euler = (0.4, 3.14159, 0.0)
    bpy.context.collection.objects.link(ro)

    cam = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam)
    cam_obj.location = (3.5, -3.5, 2.2)
    cam_obj.rotation_euler = (0.9, 0.0, 0.785)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"


def import_glb(glb_path):
    bpy.ops.import_scene.gltf(filepath=glb_path)
    imported = [obj for obj in bpy.context.selected_objects if obj.type == "MESH"]
    if not imported:
        return None
    import mathutils
    all_vertices = []
    for obj in imported:
        for v in obj.data.vertices:
            all_vertices.append(obj.matrix_world @ v.co)
    if all_vertices:
        center = sum(all_vertices, mathutils.Vector((0, 0, 0))) / len(all_vertices)
        for obj in imported:
            obj.location -= center
    return imported[0] if imported else None


def render_turntable(model_obj, tmp_dir, frames=60):
    os.makedirs(tmp_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = frames

    render_paths = []
    for f in range(1, frames + 1):
        scene.frame_set(f)
        angle = 2.0 * math.pi * (f - 1) / frames
        radius = 5.0
        height = 2.2
        cam = bpy.context.scene.camera
        cam.location = (radius * math.cos(angle), radius * math.sin(angle), height)
        cam.rotation_euler = (
            math.atan2(1.0, height),
            0.0,
            angle + math.pi / 2,
        )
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
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-crf", "23",
        "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2",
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
    setup_scene()
    model_obj = import_glb(glb_path)

    if model_obj is None:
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
