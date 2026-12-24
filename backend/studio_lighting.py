"""Studio yorug'lik va render rig'i (92.2 shartnomasi bo'yicha).

Uch preset:
  - studio_clean — softbox key/fill/rim + HDRI + shadow-catcher cyclorama
  - editorial_warm — golden low-angle directional sun + warm bounce + DoF
  - dark_showcase — obsidian backdrop + rim strips + glossy floor

4-view contact sheet rendering: hero_3_4, front, side, closeup.
"""
from __future__ import annotations

import json
import math
import os
import sys
from typing import Any, Dict, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

#: bpy faqat Blender ichida mavjud. Test muhitida None bo'ladi.
try:
    import bpy  # noqa: E402 - Blender ichida ishlaydi
    HAS_BPY = True
except ImportError:
    bpy = None  # type: ignore
    HAS_BPY = False

#: HDRI fayl yo'li
HDRI_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "assets", "hdri", "studio_small_03_1k.hdr",
)

#: Lighting presetlar
LIGHTING_PRESETS: Dict[str, Dict[str, Any]] = {
    "studio_clean": {
        "name": "Studio Clean",
        "hdri": HDRI_PATH,
        "hdri_strength": 1.0,
        "key_light": {
            "type": "AREA",
            "location": (3.0, -2.0, 4.0),
            "rotation": (0.6, 0.2, 0.8),
            "size": 2.0,
            "energy": 800.0,
            "color": (1.0, 0.96, 0.90),
        },
        "fill_light": {
            "type": "AREA",
            "location": (-2.5, 1.0, 2.5),
            "rotation": (0.5, -0.3, -0.6),
            "size": 1.5,
            "energy": 300.0,
            "color": (0.92, 0.96, 1.0),
        },
        "rim_light": {
            "type": "AREA",
            "location": (0.0, 3.0, 3.5),
            "rotation": (0.4, 3.14, 0.0),
            "size": 1.0,
            "energy": 500.0,
            "color": (1.0, 1.0, 1.0),
        },
        "shadow_catcher": True,
        "cyclorama": True,
    },
    "editorial_warm": {
        "name": "Editorial Warm",
        "hdri": HDRI_PATH,
        "hdri_strength": 0.4,
        "key_light": {
            "type": "AREA",
            "location": (4.0, -3.0, 5.0),
            "rotation": (0.8, 0.4, 0.6),
            "size": 3.0,
            "energy": 1200.0,
            "color": (1.0, 0.7, 0.4),
        },
        "fill_light": {
            "type": "AREA",
            "location": (-3.0, 0.0, 3.0),
            "rotation": (0.5, -0.4, -0.8),
            "size": 2.0,
            "energy": 400.0,
            "color": (1.0, 0.85, 0.7),
        },
        "rim_light": None,
        "shadow_catcher": False,
        "cyclorama": False,
    },
    "dark_showcase": {
        "name": "Dark Showcase",
        "hdri": None,
        "hdri_strength": 0.0,
        "key_light": {
            "type": "AREA",
            "location": (2.0, -2.0, 3.0),
            "rotation": (0.5, 0.2, 0.6),
            "size": 1.5,
            "energy": 600.0,
            "color": (1.0, 1.0, 1.0),
        },
        "fill_light": None,
        "rim_light": {
            "type": "AREA",
            "location": (-2.0, 2.0, 4.0),
            "rotation": (0.5, -3.0, -0.8),
            "size": 1.0,
            "energy": 800.0,
            "color": (0.9, 0.95, 1.0),
        },
        "rim_strips": True,
        "shadow_catcher": True,
        "cyclorama": False,
        "floor_reflection": 0.3,
    },
}

#: Render presetlar (4-view contact sheet)
RENDER_PRESETS = {
    "preview": {"resolution_x": 1280, "resolution_y": 960, "samples": 64},
    "hero": {"resolution_x": 1600, "resolution_y": 1200, "samples": 128},
}

#: 4-view camera pozitsiyalari (target at origin)
CAMERA_VIEWS = {
    "hero_3_4": {"location": (3.5, -3.5, 2.2), "rotation": (0.9, 0.0, 0.785)},
    "front": {"location": (0.0, -4.0, 1.8), "rotation": (1.1, 0.0, 0.0)},
    "side": {"location": (4.0, 0.0, 1.8), "rotation": (1.1, 0.0, 1.571)},
    "closeup": {"location": (1.5, -1.5, 1.2), "rotation": (1.0, 0.0, 0.785)},
}


def clear_scene() -> None:
    """Blender sahnadasini tozaydi."""
    for obj in list(bpy.context.scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for tex in list(bpy.data.textures):
        bpy.data.textures.remove(tex)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)


def setup_world(preset_key: str) -> None:
    """Dunyo (world) va HDRI ni sozlaydi."""
    preset = LIGHTING_PRESETS[preset_key]
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nodes = nt.nodes
    links = nt.links

    # Background node
    bg = nodes.get("Background")
    if bg is None:
        bg = nodes.new("ShaderNodeBackground")

    hdri_path = preset.get("hdri")
    hdri_strength = preset.get("hdri_strength", 1.0)

    if hdri_path and os.path.isfile(hdri_path):
        tex_node = nodes.new("ShaderNodeTexEnvironment")
        tex_node.image = bpy.data.images.load(hdri_path)
        links.new(tex_node.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = hdri_strength
    else:
        # Fallback: gradient dunyo
        bg.inputs["Color"].default_value = (0.1, 0.1, 0.12, 1.0)
        bg.inputs["Strength"].default_value = 1.0


def setup_lights(preset_key: str) -> None:
    """Yorug'lichalarni sozlaydi (key, fill, rim)."""
    preset = LIGHTING_PRESETS[preset_key]

    for light_name in ("key_light", "fill_light", "rim_light"):
        cfg = preset.get(light_name)
        if cfg is None:
            continue
        light_data = bpy.data.lights.new(name=light_name, type=cfg["type"])
        light_data.energy = cfg["energy"]
        light_data.color = cfg["color"]
        if cfg["type"] == "AREA":
            light_data.size = cfg["size"]
        obj = bpy.data.objects.new(light_name, light_data)
        obj.location = cfg["location"]
        obj.rotation_euler = cfg["rotation"]
        bpy.context.collection.objects.link(obj)

    # Rim strips (dark_showcase uchun)
    if preset.get("rim_strips"):
        for i in range(4):
            strip = bpy.data.lights.new(name=f"RimStrip_{i}", type="AREA")
            strip.energy = 400.0
            strip.size = 0.3
            strip.color = (0.95, 0.95, 1.0)
            obj = bpy.data.objects.new(f"RimStripObj_{i}", strip)
            angle = i * 1.571  # 90 deg increments
            obj.location = (
                2.5 * math.cos(angle),
                2.5 * math.sin(angle),
                3.0,
            )
            obj.rotation_euler = (0.8, 0.0, angle)
            bpy.context.collection.objects.link(obj)

    # Floor reflection (glossy floor)
    if preset.get("floor_reflection"):
        bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
        floor = bpy.context.active_object
        floor.name = "GlossyFloor"
        mat = bpy.data.materials.new("FloorGloss")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.05, 0.05, 0.06, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.15
        bsdf.inputs["Metallic"].default_value = 0.3
        floor.data.materials.append(mat)


def setup_shadow_catcher(enable: bool = True) -> None:
    """Shadow-catcher cyclorama polini qo'shadi."""
    if not enable:
        return
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
    catcher = bpy.context.active_object
    catcher.name = "ShadowCatcher"
    catcher.is_shadow_catcher = True
    mat = bpy.data.materials.new("ShadowCatcherMat")
    mat.use_nodes = True
    catcher.data.materials.append(mat)


def setup_camera(view_key: str) -> Any:
    """Kamerani tanlangan view pozitsiyaga o'tkazadi."""
    cfg = CAMERA_VIEWS[view_key]
    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    cam.location = cfg["location"]
    cam.rotation_euler = cfg["rotation"]
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def focus_camera_on_origin(cam: Any, distance: Optional[float] = None) -> None:
    """Kamerani manba (0,0,0) yo'nalishiga qaratadi."""
    if distance is None:
        # Bounding sphere dan masofani hisoblash (max 4m)
        distance = 4.0
    direction = (0.0 - cam.location[0], 0.0 - cam.location[1], 0.0 - cam.location[2])
    length = math.sqrt(sum(d * d for d in direction))
    if length > 0:
        direction = tuple(d / length for d in direction)
    cam.rotation_euler = (
        math.atan2(math.sqrt(direction[0] ** 2 + direction[1] ** 2), direction[2]),
        0.0,
        math.atan2(direction[1], direction[0]),
    )


def render_view(
    view_key: str,
    output_path: str,
    preset_key: str = "studio_clean",
    resolution: Dict[str, int] = None,
) -> Dict[str, Any]:
    """Bitta view ni render qilib faylga saqlaydi."""
    res = resolution or RENDER_PRESETS["preview"]
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = res["resolution_x"]
    scene.render.resolution_y = res["resolution_y"]
    scene.render.resolution_percentage = 100
    scene.render.filepath = output_path
    scene.render.image_settings.file_format = "PNG"

    setup_world(preset_key)
    setup_lights(preset_key)
    setup_camera(view_key)
    focus_camera_on_origin(bpy.context.scene.camera)

    if preset_key == "studio_clean":
        setup_shadow_catcher(True)

    # Render
    bpy.ops.render.render(write_still=True)

    return {
        "view": view_key,
        "path": output_path,
        "resolution": res,
        "preset": preset_key,
        "exists": os.path.isfile(output_path),
        "bytes": os.path.getsize(output_path) if os.path.isfile(output_path) else 0,
    }


def render_contact_sheet(
    output_dir: str,
    preset_key: str = "studio_clean",
    resolution_key: str = "preview",
) -> Dict[str, Any]:
    """4-view contact sheetni render qiladi (hero_3_4, front, side, closeup).

    Qaytaradi: har bir view uchun natija + contact sheet yo'li.
    """
    os.makedirs(output_dir, exist_ok=True)
    res = RENDER_PRESETS[resolution_key]

    views = {}
    for view_key in ("hero_3_4", "front", "side", "closeup"):
        out = os.path.join(output_dir, f"render_{view_key}.png")
        views[view_key] = render_view(view_key, out, preset_key, res)

    # Contact sheetni quramiz (PIL orqali 2x2 grid)
    try:
        from PIL import Image  # noqa: PLC0415

        images = []
        for vk in ("hero_3_4", "front", "side", "closeup"):
            p = views[vk]["path"]
            if os.path.isfile(p):
                images.append(Image.open(p))

        if len(images) >= 2:
            w, h = images[0].size
            sheet = Image.new("RGB", (w * 2, h * 2), (20, 20, 24))
            positions = [(0, 0), (w, 0), (0, h), (w, h)]
            for img, pos in zip(images, positions):
                sheet.paste(img, pos)
            sheet_path = os.path.join(output_dir, "contact_sheet.png")
            sheet.save(sheet_path, "PNG", optimize=True)
            views["contact_sheet"] = {
                "path": sheet_path,
                "bytes": os.path.getsize(sheet_path),
                "views": list(views.keys()),
            }
        else:
            print(f"WARNING: Only {len(images)} images available for contact sheet")
    except ImportError:
        print("WARNING: PIL not available, skipping contact sheet")
    except Exception as exc:  # noqa: BLE001
        print(f"WARNING: Contact sheet creation failed: {exc}")

    return {
        "preset": preset_key,
        "resolution": res,
        "views": views,
        "output_dir": output_dir,
    }


def render_hero(
    output_path: str,
    preset_key: str = "studio_clean",
    resolution_key: str = "hero",
) -> Dict[str, Any]:
    """Hero render (yagona 3/4 view, yuqori resolution)."""
    return render_view("hero_3_4", output_path, preset_key, RENDER_PRESETS[resolution_key])
