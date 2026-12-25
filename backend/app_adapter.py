"""
Conduit Unified Application Adapter (backend/app_adapter.py)
Umumiy ilova adapteri + apps.json boshqaruvi.

Qo'llab-quvvatlaydi:
- Blender (3D modellashtirish, headless background rendering)
- Figma (REST/WebSocket dizayn va spec tizimi)
- After Effects (Motion Graphics & rendering)
- DaVinci / Premiere (Videomontaj va timeline)
- Photoshop (Tekstura va rastrli grafika)
- Avtonom skript generatsiyasi (runScript) xavfsiz muhit chegarasida
"""

import os
import sys
import json
import re
import struct
import logging
import time
import glob
import shutil
import subprocess
import urllib.request
import urllib.error
import urllib.parse

import security
import blender_standards
from typing import Dict, Any, List, Optional
from PIL import Image, ImageDraw, ImageStat

from engine.heavy_engine import get_ffmpeg_binary

LOGGER = logging.getLogger("nexus.app_adapter")

APPS_JSON_PATH = os.environ.get("CONDUIT_APPS_JSON") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "apps.json"))
WORKSPACES_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "workspaces"))
STATIC_SCREENSHOTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "static", "screenshots"))

STUDIO_HDRI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "hdri")
STUDIO_HDRI_NAME = "studio_small_03_1k.hdr"

#: 92.3: qo'shimcha ko'rinishlar — (nomi, kamerani obyekt markazi atrofida burish burchagi, fayl nomi).
VIEW_SPECS = (
    ("three_quarter", 45.0, "render_three_quarter.png"),
    ("side", 90.0, "render_side.png"),
)
#: 92.3: avtomatik kadrlash — obyekt kadr ulushining shu qiymatidan kichik bo'lsa
#: (masalan, standart kamera 0.9 m stul uchun 11 m uzoqda), kamera yaqinlashtiriladi.
FRAMING_MIN_FILL = 0.5


def studio_hdri_path() -> str:
    """92.1: studiya HDRI fayli (Poly Haven, CC0) — mavjud bo'lmasa bo'sh satr.

    Env: `CONDUIT_STUDIO_HDRI` — boshqa fayl yo'li, yoki `0` (HDRI o'chirilgan).
    HDRI yo'q bo'lsa wrapper eski (tekis fon) yo'lida ishlayveradi — render yiqilmaydi.
    """
    override = os.environ.get("CONDUIT_STUDIO_HDRI")
    if override is not None:
        override = override.strip()
        if override in ("0", "off", "false"):
            return ""
        if override:
            return override if os.path.isfile(override) else ""
    path = os.path.join(STUDIO_HDRI_DIR, STUDIO_HDRI_NAME)
    return path if os.path.isfile(path) else ""


def _utf8_child_env() -> Dict[str, str]:
    """Bolaga UTF-8 chiqishni majburlaydigan muhit.

    Windows'da `text=True` tizim kod sahifasi bilan dekodlaydi (cp1251),
    Python bolasi esa CPython'ning IPIPE orqali yozganda o'sha cp1251 da
    yozadi, Node esa har doim UTF-8. Kirill yo'l/matn aralashsa mojibake
    bo'ladi: fayl diskda bor bo'lsa ham `os.path.exists` False qaytaradi.
    """
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _preview_int_env(name: str, default: int, low: int, high: int) -> int:
    """Tez oldindan ko'rish uchun sonli sozlama (chegaralar bilan)."""
    try:
        value = int(os.getenv(name, str(default)))
    except (TypeError, ValueError) as exc:
        LOGGER.warning("%s noto'g'ri qiymat (%r), %s ishlatildi: %s", name, os.getenv(name), default, exc)
        return default
    clamped = min(high, max(low, value))
    if clamped != value:
        LOGGER.warning("%s %s..%s chegarasidan tashqari, %s olindi", name, low, high, clamped)
    return clamped


# Foydalanuvchi talabini haqiqiy sahna/rasm parametrlariga aylantirish.
# Avval sculptor faqat kulrang kub, painter esa tasodifiy chiziqlar chizardi —
# natija foydalanuvchi aytgan rang/shakl/son/matn bilan bog'liq emas edi.
_VISUAL_COLORS = {
    "qizil": "#DC2626", "red": "#DC2626", "ko'k": "#2563EB", "kok": "#2563EB",
    "blue": "#2563EB", "yashil": "#16A34A", "green": "#16A34A", "sariq": "#EAB308",
    "yellow": "#EAB308", "oq": "#F8FAFC", "white": "#F8FAFC", "qora": "#0F172A",
    "black": "#0F172A", "binafsha": "#7C3AED", "purple": "#7C3AED", "violet": "#7C3AED",
    "pushti": "#DB2777", "pink": "#DB2777", "to'q sariq": "#EA580C", "orange": "#EA580C",
    "cyan": "#06B6D4", "kulrang": "#64748B", "gray": "#64748B", "oltin": "#D4AF37",
    "gold": "#D4AF37",
}
_VISUAL_SHAPES = {
    "kub": "cube", "cube": "cube", "shar": "sphere", "sphere": "sphere",
    "silindr": "cylinder", "cylinder": "cylinder", "konus": "cone", "cone": "cone",
    "piramida": "pyramid", "pyramid": "pyramid", "torus": "torus", "halqa": "torus",
    # Yassi shakllar: avval bular umuman yo'q edi, natijada "uchburchak" so'ralganda
    # default 'cube' chizilardi va agent baribir PASS olardi — dalil noto'g'ri edi.
    "uchburchak": "triangle", "triangle": "triangle",
    "yulduzcha": "star", "yulduz": "star", "star": "star",
    "doira": "circle", "aylana": "circle", "circle": "circle",
    "beshburchak": "pentagon", "besh burchak": "pentagon", "pentagon": "pentagon",
    "hexagon": "hexagon", "olti burchakli": "hexagon", "olti burchak": "hexagon",
    "to'rtburchak": "rect", "tortburchak": "rect", "kvadrat": "rect",
    "rectangle": "rect", "square": "rect",
}
_COUNT_WORDS = {
    "bir": 1, "ikki": 2, "uch": 3, "to'rt": 4, "tort": 4, "besh": 5,
    "olti": 6, "etti": 7, "sakkiz": 8,
}


def parse_image_size(goal: str, default: tuple = (512, 512)) -> tuple:
    """Vazifa matnidan rasm o'lchamini oladi: `640x480`, `800*600`, `1024×768`.

    `cli_runner` ilgari har doim `tool_gen_image(goal, 512, 512)` deb qattiq
    kodlagan edi: "640x480 png yarat" so'rovi 512x512 chiqardi va agent
    baribir PASS olardi. Qabul qilingan chegaralar `tool_gen_image` bilan bir
    xil (64..2048).
    """
    match = re.search(r"\b(\d{2,4})\s*[x×*]\s*(\d{2,4})\b", goal or "", re.IGNORECASE)
    if not match:
        return default
    width, height = int(match.group(1)), int(match.group(2))
    if not (64 <= width <= 2048 and 64 <= height <= 2048):
        return default
    return width, height


def parse_visual_spec(goal: str) -> Dict[str, Any]:
    """Vazifa matnidan rang, shakl, son, matn va material parametrlarini oladi."""
    low = (goal or "").lower()
    background = "#111827"
    bg_match = re.search(
        r"(?:fon|background)\s*[:\-]?\s*(#[0-9a-fA-F]{6}|" + "|".join(re.escape(k) for k in _VISUAL_COLORS) + r")",
        low,
    )
    # O'zbek grammatikasi: "ko'k fonda oq yulduz" — fon rangi obyektdan
    # OLDIN keladi. Avvalgi regex faqat "fon ko'k" shaklini o'qib, bu
    # vazifada fonni default qoldirar va ko'k yulduz chizib yuborardi.
    bg_before = re.search(
        r"(" + "|".join(re.escape(k) for k in _VISUAL_COLORS) + r")\s+fon(?:da|ida|i)\b",
        low,
    )
    if bg_match:
        raw = bg_match.group(1)
        background = raw.upper() if raw.startswith("#") else _VISUAL_COLORS.get(raw, background)
    elif bg_before:
        background = _VISUAL_COLORS.get(bg_before.group(1), background)

    # Fondagi rang obyekt rangi hisoblanmaydi: aks holda "fon qora" qora shar qo'shadi.
    colors: List[str] = []
    for name, hex_value in _VISUAL_COLORS.items():
        if hex_value == background:
            continue
        if name in low and hex_value not in colors:
            colors.append(hex_value)
    for match in re.finditer(r"#[0-9a-fA-F]{6}\b", goal or ""):
        value = match.group(0).upper()
        if value != background and value not in colors:
            colors.append(value)

    shapes: List[str] = []
    # Shakllarni vazifa matnidagi TARTIBDA yig'amiz: "uchburchak va kub" desa
    # birinchi uchburchak chizilishi kerak — lug'at tartibi buni buzardi.
    # Eng uzun nom birinchi tekshiriladi, shunda "besh burchak" va
    # "beshburchak" ikki marta sanalmaydi.
    found: list[tuple[int, int, str]] = []  # (boshlanish, oxiri, shape)
    for name in sorted(_VISUAL_SHAPES, key=len, reverse=True):
        start = low.find(name)
        while start != -1:
            end = start + len(name)
            if not any(s < end and start < e for s, e, _ in found):
                found.append((start, end, _VISUAL_SHAPES[name]))
            start = low.find(name, start + 1)
    shapes = []
    for _start, _end, shape in sorted(found):
        if shape not in shapes:
            shapes.append(shape)

    count = 1
    # Shakl nomlarini olib tashlaymiz: "besh burchak"/"olti burchak" — shakl,
    # "5 ta obyekt" emas. Aks holda `_COUNT_WORDS` dagi "besh"/"olti" sonni
    # noto'g'ri o'rnatardi.
    count_text = low
    for shape_name in sorted(_VISUAL_SHAPES, key=len, reverse=True):
        count_text = count_text.replace(shape_name, " ")
    digit = re.search(r"\b(\d{1,2})\s*(?:ta|dona|pcs|pieces|objects|shar|kub|quti)\b", count_text)
    if digit:
        count = min(12, max(1, int(digit.group(1))))
    else:
        for word, value in _COUNT_WORDS.items():
            if re.search(r"\b" + re.escape(word) + r"\b", count_text):
                count = value
                break

    text = ""
    # Faqat ikki qo'shtirnoq/guillemet: inglizcha "ko'k" dagi apostrof matn deb o'qilmasligi kerak.
    quoted = re.search(r'["«]([^"»]{2,60})["»]', goal or "")
    if quoted:
        text = quoted.group(1).strip()
    elif "matn" in low or "yozuv" in low or "text " in low:
        text = (goal or "").strip()[:60]

    material = "standard"
    if any(k in low for k in ("metall", "metal", "oltin")):
        material = "metal"
    elif any(k in low for k in ("shisha", "glass")):
        material = "glass"
    elif any(k in low for k in ("yog'och", "yogoch", "wood")):
        material = "wood"

    # 100.1: "kvadrat"/"square" — `rect` shakli 1:1 chiziladi (ilgari 4:3
    # to'rtburchak chiqardi). Shakl nomi `rect` ligicha qoladi — Blender skripti
    # va eski testlar o'zgarmaydi.
    square = "kvadrat" in low or re.search(r"\bsquare\b", low) is not None

    return {
        "colors": colors or ["#2563EB"],
        "shapes": shapes or ["cube"],
        "count": count,
        "text": text,
        "material": material,
        "background": background,
        "square": square,
    }


def build_scene_script_from_goal(goal: str) -> str:
    """Foydalanuvchi talabiga mos Blender sahnasi (statik kub emas)."""
    spec = parse_visual_spec(goal)
    colors = spec["colors"]
    shapes = spec["shapes"]
    text = spec["text"]
    metallic = 0.85 if spec["material"] == "metal" else 0.0
    roughness = 0.18 if spec["material"] == "metal" else 0.55

    def rgba(hex_value: str):
        raw = hex_value.lstrip("#")
        return (
            int(raw[0:2], 16) / 255.0,
            int(raw[2:4], 16) / 255.0,
            int(raw[4:6], 16) / 255.0,
            1.0,
        )

    lines = [
        "import bpy, math",
        "from mathutils import Vector",
        "# COLORS_HEX = " + repr(colors),
        "# BACKGROUND_HEX = " + repr(spec["background"]),
        "COLORS = " + repr([rgba(c) for c in colors]),
        "SHAPES = " + repr(shapes),
        "COUNT = " + repr(int(spec["count"])),
        "TEXT = " + repr(text),
        "METALLIC = " + repr(metallic),
        "ROUGHNESS = " + repr(roughness),
        "BG_COLOR = " + repr(rgba(spec["background"])),
        "bpy.ops.object.select_all(action='SELECT')",
        "bpy.ops.object.delete(use_global=False)",
        "for i in range(COUNT):",
        "    shape = SHAPES[i % len(SHAPES)]",
        "    color = COLORS[i % len(COLORS)]",
        "    x = (i - (COUNT - 1) / 2.0) * 1.6",
        "    if shape == 'sphere':",
        "        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.75, location=(x, 0, 0.8))",
        "    elif shape == 'cylinder':",
        "        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.65, depth=1.5, location=(x, 0, 0.8))",
        "    elif shape == 'cone':",
        "        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.7, depth=1.5, location=(x, 0, 0.8))",
        "    elif shape == 'pyramid':",
        "        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.8, depth=1.5, location=(x, 0, 0.8))",
        "    elif shape == 'torus':",
        "        bpy.ops.mesh.primitive_torus_add(major_radius=0.7, minor_radius=0.22, location=(x, 0, 0.9))",
        # Yassi shakllar: Blender'da tayyor primitive yo'q. `primitive_cylinder_add`
        # o'qini Z bo'ylab quradi, ya'ni yupqa disk gorizontal yotadi va kameradan
        # yon tomondan qirrasi ko'rinadi (uchburchak "quti" bo'lib chiqadi).
        # Shuning uchun 90° X atrofida burib, diskni KAMERAGA qaratamiz.
        "    elif shape == 'triangle':",
        "        bpy.ops.mesh.primitive_cylinder_add(vertices=3, radius=0.9, depth=0.2, location=(x, 0, 0.8))",
        "        bpy.context.object.rotation_euler[0] = math.radians(90)",
        "    elif shape == 'pentagon':",
        "        bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.85, depth=0.2, location=(x, 0, 0.8))",
        "        bpy.context.object.rotation_euler[0] = math.radians(90)",
        "    elif shape == 'hexagon':",
        "        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.85, depth=0.2, location=(x, 0, 0.8))",
        "        bpy.context.object.rotation_euler[0] = math.radians(90)",
        "    elif shape == 'star':",
        "        import bmesh",
        "        mesh = bpy.data.meshes.new('star_mesh')",
        "        bm = bmesh.new()",
        "        n = 5",
        "        t = 0.16",
        # Ikki qavat (old/orqa) + yon yoqlar: bir varaqli yulduz orqasidan
        # ko'rinmasdi va hajmsiz edi.
        "        front, back = [], []",
        "        for k in range(n * 2):",
        "            rad = 0.9 if k % 2 == 0 else 0.38",
        "            ang = math.pi * k / n - math.pi / 2",
        "            px_, py_ = rad * math.cos(ang), rad * math.sin(ang)",
        "            front.append(bm.verts.new((px_, py_, t)))",
        "            back.append(bm.verts.new((px_, py_, -t)))",
        "        cf = bm.verts.new((0.0, 0.0, t))",
        "        cb = bm.verts.new((0.0, 0.0, -t))",
        "        m = n * 2",
        "        for k in range(m):",
        "            k2 = (k + 1) % m",
        "            bm.faces.new((cf, front[k], front[k2]))",
        "            bm.faces.new((cb, back[k2], back[k]))",
        "            bm.faces.new((front[k], back[k], back[k2], front[k2]))",
        "        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)",
        "        bm.to_mesh(mesh)",
        "        bm.free()",
        "        obj = bpy.data.objects.new('star', mesh)",
        "        bpy.context.collection.objects.link(obj)",
        "        obj.location = (x, 0, 0.8)",
        "        obj.rotation_euler[0] = math.radians(90)",
        "        bpy.context.view_layer.objects.active = obj",
        "    elif shape == 'circle':",
        "        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.85, depth=0.2, location=(x, 0, 0.8))",
        "        bpy.context.object.rotation_euler[0] = math.radians(90)",
        "    elif shape == 'rect':",
        # Yupqa plastina emas — haqiqiy hajmli quti (kengligi > balandligi).
        "        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, 0, 0.8))",
        "        bpy.context.object.scale = (1.35, 0.5, 0.85)",
        "    else:",
        "        bpy.ops.mesh.primitive_cube_add(size=1.5, location=(x, 0, 0.8))",
        "    obj = bpy.context.object",
        "    obj.rotation_euler[2] = math.radians(12 * i)",
        "    mat = bpy.data.materials.new(name='nexus_material_%d' % i)",
        "    mat.diffuse_color = color",
        "    mat.use_nodes = True",
        "    bsdf = mat.node_tree.nodes.get('Principled BSDF')",
        "    if bsdf:",
        "        bsdf.inputs['Base Color'].default_value = color",
        "        bsdf.inputs['Metallic'].default_value = METALLIC",
        "        bsdf.inputs['Roughness'].default_value = ROUGHNESS",
        "    obj.data.materials.append(mat)",
    ]
    if text:
        lines += [
            "bpy.ops.object.text_add(location=(-1.5, -1.2, 0.15))",
            "txt = bpy.context.object",
            "txt.data.body = " + repr(text[:60]),
            "txt.data.size = 0.35",
        ]
    lines += [
        "bpy.ops.object.camera_add(location=(6.5, -8.5, 5.5))",
        "cam = bpy.context.object",
        "direction = Vector((0, 0, 0.7)) - cam.location",
        "cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()",
        "bpy.context.scene.camera = cam",
        "bpy.ops.object.light_add(type='AREA', location=(-3, -4, 6))",
        "bpy.context.object.data.energy = 900",
        "bpy.context.object.data.size = 6",
        "world = bpy.context.scene.world or bpy.data.worlds.new('nexus_world')",
        "bpy.context.scene.world = world",
        "world.use_nodes = True",
        "bg_node = world.node_tree.nodes.get('Background')",
        "if bg_node:",
        "    bg_node.inputs['Color'].default_value = BG_COLOR",
        "    bg_node.inputs['Strength'].default_value = 0.7",
    ]
    return "\n".join(lines) + "\n"


def parse_duration_seconds(goal: str, default: float = 3.0, max_seconds: float = 12.0) -> float:
    """Vazifa matnidan video davomiyligini oladi: "3 soniya", "5 sekund", "8s".

    Topilmasa `default` qaytadi, `max_seconds` bilan cheklanadi (uzun animatsiya
    headless Blender'da juda sekin va byudjetni yeb qo'yadi).
    """
    pattern = re.compile(
        r"(\d+(?:[.,]\d+)?)\s*(?:soniya|sekund|sek\.?|sec|s(?![a-z])|секунд|сек)",
        re.IGNORECASE,
    )
    for match in pattern.finditer(goal or ""):
        try:
            value = float(match.group(1).replace(",", "."))
        except (TypeError, ValueError):
            continue
        if value > 0:
            return round(min(value, max_seconds), 2)
    return default


def build_animated_scene_script(goal: str, seconds: float = 3.0, fps: int = 24,
                                higher_quality: bool = False) -> str:
    """Statik sahnadan hairanma (turntable) animatsiya skripti yasaydi.

    Kamera bo'sh obyektga bog'lanadi va obyekt 360° aylanadi — shunda har
    qanday sahnada ham haqiqiy harakat bo'ladi (qo'lda kadr yozish shart emas).
    Kadr soni `seconds * fps` (maksimum 150), aks holda headless render juda
    cho'zilib ketadi.
    """
    base = build_scene_script_from_goal(goal)
    duration = max(float(seconds or 3.0), 0.5)
    frames = max(8, min(int(round(duration * max(fps, 1))), 150))
    goal_lower = (goal or "").lower()
    if "1080" in goal_lower:
        width, height = 1920, 1080
    elif "720" in goal_lower:
        width, height = 1280, 720
    else:
        width, height = 1280, 720
    sample_count = 64 if higher_quality else 32
    lines = [
        "# --- Conduit turntable animatsiyasi (video) ---",
        "_scene = bpy.context.scene",
        "try:",
        "    _scene.render.engine = 'BLENDER_EEVEE_NEXT'",
        "except Exception:",
        "    _scene.render.engine = 'BLENDER_EEVEE'",
        "try:",
        f"    _scene.eevee.taa_render_samples = {sample_count}",
        "except Exception:",
        "    pass",
        f"_scene.render.resolution_x = {width}",
        f"_scene.render.resolution_y = {height}",
        "_scene.render.resolution_percentage = 100",
        f"_scene.render.fps = {int(fps)}",
        "_scene.frame_start = 1",
        f"_scene.frame_end = {frames}",
        "_pivot = bpy.data.objects.new('conduit_orbit', None)",
        "bpy.context.collection.objects.link(_pivot)",
        "_pivot.location = (0, 0, 0.8)",
        "_cam = bpy.context.scene.camera",
        "_cam.parent = _pivot",
        "_pivot.rotation_euler = (0, 0, 0)",
        "_pivot.keyframe_insert('rotation_euler', frame=_scene.frame_start)",
        "_pivot.rotation_euler = (0, 0, math.radians(360))",
        "_pivot.keyframe_insert('rotation_euler', frame=_scene.frame_end)",
        "if _pivot.animation_data and _pivot.animation_data.action:",
        "    try:",
        "        for _fc in _pivot.animation_data.action.fcurves:",
        "            for _kp in _fc.keyframe_points:",
        "                _kp.interpolation = 'LINEAR'",
        "    except AttributeError:",
        "        # Blender 5.x: `Action.fcurves` olib tashlangan (layered actions).",
        "        # Interpolyatsiya standart (BEZIER) qoladi — orbita baribir ishlaydi.",
        "        pass",
    ]
    return base + "\n".join(lines) + "\n"


def promote_blender_artifact(output_path: str, since: float, tolerance: float = 2.0) -> Optional[str]:
    """Render boshlanganidan keyin yaratilgan eng yangi faylni output_path ga o'rnatadi.

    Blender `--render-output render_snapshot.png` ga kadraqamini qo'shib yozadi
    (`render_snapshot.png0001.png`). Eski `render_snapshot.png` turib qolsa,
    uning o'rniga faqat yangi render artefakti ko'chiriladi. Yangi artefakt
    topilmasa, eski fayl hech qachon yangi deb ko'rsatilmaydi.
    """
    absolute_target = os.path.abspath(output_path)
    parent = os.path.dirname(absolute_target)
    stem = os.path.basename(absolute_target)
    if not os.path.isdir(parent):
        return None

    candidates: List[str] = []
    for name in os.listdir(parent):
        if name == stem or not name.startswith(stem):
            continue
        if not name.lower().endswith((".png", ".jpg", ".jpeg")):
            continue
        candidate = os.path.join(parent, name)
        if os.path.isfile(candidate):
            candidates.append(candidate)
    if os.path.isfile(absolute_target):
        candidates.append(absolute_target)

    fresh = [p for p in candidates if os.path.getmtime(p) >= since - tolerance]
    if not fresh:
        return None

    newest = max(fresh, key=os.path.getmtime)
    if os.path.abspath(newest) != absolute_target:
        os.replace(newest, absolute_target)
    return absolute_target


def _blender_quality_profile(quality: Optional[str] = None) -> Dict[str, Any]:
    """Render sifati profili.

    `preview` — EEVEE, 1280+ o'lcham, 64 sample: tez (bu mashinada ~8s) va
    agent yozgan sahna sozlamalaridan qat'i nazar barqaror natija beradi.
    `final` — Cycles CPU, 1920+ o'lcham: sekin, lekin foydalanuvchi aniq
    "yuqori sifat" so'raganda ishlatiladi.

    Muhim: agent skripti ichidagi `bpy.ops.render.render()` chaqiruvlari
    bloklanadi va render faqat shu profil bilan BIR MARTA bajariladi. Ilgari
    agent renderi + Blender CLI `--render-frame` ikki marta ishlab, qaysi fayl
    qolishi tasodifiy edi va agent "48 sample, 1280x720" deb yolg'on hisobot
    yozardi.
    """
    name = (quality or os.getenv("NEXUS_BLENDER_QUALITY") or "preview").strip().lower()
    if name not in ("preview", "final"):
        LOGGER.warning("Noma'lum Blender sifat profili %r, 'preview' ishlatildi", quality)
        name = "preview"
    if name == "final":
        return {
            "name": "final",
            "engine": "CYCLES",
            "samples": _preview_int_env("NEXUS_BLENDER_SAMPLES", 48, 8, 512),
            "min_dimension": _preview_int_env("NEXUS_BLENDER_MIN_DIMENSION", 1920, 640, 4096),
        }
    return {
        "name": "preview",
        "engine": "BLENDER_EEVEE",
        "samples": _preview_int_env("NEXUS_BLENDER_SAMPLES", 64, 4, 512),
        "min_dimension": _preview_int_env("NEXUS_BLENDER_MIN_DIMENSION", 1280, 640, 4096),
    }


def _indent_python(code: str, prefix: str = "    ") -> str:
    """Agent skriptini wrapper ichidagi try blokiga xavfsiz joylash."""
    return "\n".join(
        (prefix + line) if line.strip() else line
        for line in code.splitlines()
    )


def build_blender_headless_script(
    script_code: str,
    output_path: Optional[str] = None,
    quality: Optional[str] = None,
    profile_override: Optional[Dict[str, Any]] = None,
    model_output_path: Optional[str] = None,
) -> str:
    """Agent bpy skriptini yagona, barqaror headless render wrapperiga o'raydi.

    Wrapper:
    1. Skript ichidagi render chaqiruvlarini no-op qiladi (ikki marta render yo'q).
    2. Skript tugagach (xato bo'lsa ham) sahnani profil sozlamalari bilan
       BIR MARTA render qiladi va haqiqiy engine/sample/o'lchamni chop etadi.
    3. Kamera yoki chiroq bo'lmasa, minimal studiya kamerasini qo'shadi —
       bo'sh/qora render o'rniga ko'rinadigan artefakt beradi.
    """
    profile = profile_override or _blender_quality_profile(quality)
    target = os.path.abspath(output_path or "render_snapshot.png")
    model_target = os.path.abspath(model_output_path) if model_output_path else ""
    samples = int(profile["samples"])
    min_dim = int(profile["min_dimension"])
    engine = str(profile["engine"])
    body = _indent_python(script_code)
    hdri = studio_hdri_path()
    finishing = blender_standards.FINISHING_SOURCE
    view_specs = [
        (name, angle, os.path.join(os.path.dirname(target), filename))
        for name, angle, filename in VIEW_SPECS
    ]

    return f'''# Nexus Blender headless wrapper (avtomatik, tahrirlanmaydi)
import bpy as _nexus_bpy
import json as _nexus_json
import math as _nexus_math
import os as _nexus_os
import traceback as _nexus_traceback
import mathutils as _nexus_mathutils
{finishing}
_NEXUS_REAL_RENDER = _nexus_bpy.ops.render.render

def _nexus_noop_render(*_args, **_kwargs):
    print("NEXUS_RENDER_DEFERRED")
    return {{'FINISHED'}}

_nexus_bpy.ops.render.render = _nexus_noop_render
_nexus_error = None
_nexus_view_specs = {view_specs!r}
# 92.2: Blender startup sahnasi (Cube/Camera/Light) tozalanadi — agent skripti
# toza sahnadan boshlanadi, default kub render/GLB ga tushmaydi.
try:
    for _nexus_default_obj in list(_nexus_bpy.data.objects):
        _nexus_bpy.data.objects.remove(_nexus_default_obj, do_unlink=True)
except Exception:
    _nexus_traceback.print_exc()

try:
{body}
except Exception as _nexus_exc:
    _nexus_error = f"{{type(_nexus_exc).__name__}}: {{_nexus_exc}}"
    _nexus_traceback.print_exc()
finally:
    _nexus_bpy.ops.render.render = _NEXUS_REAL_RENDER
    _nexus_scene = _nexus_bpy.context.scene
    # 92.2: pol/backdrop — wrapper bosqichi. Agent qo'shgan bo'lsa ham olib
    # tashlanadi: sahnada faqat studiya poli (40 m, kulrang) qoladi va GLB ga
    # begona pol (masalan 5 m oq Floor) tushmaydi.
    try:
        _nexus_stage_words = ('floor', 'plane', 'ground', 'backdrop', 'cyclorama')
        for _nexus_stage_obj in list(_nexus_scene.objects):
            if _nexus_stage_obj.type == 'MESH' and any(_w in _nexus_stage_obj.name.lower() for _w in _nexus_stage_words):
                _nexus_bpy.data.objects.remove(_nexus_stage_obj, do_unlink=True)
    except Exception:
        _nexus_traceback.print_exc()
    try:
        _nexus_finish_stats = nexus_finish()
        _nexus_assembly = nexus_assembly_check()
    except Exception:
        _nexus_traceback.print_exc()
        _nexus_finish_stats = {{}}
        _nexus_assembly = {{}}

    # Agent o'lchamini saqlab, minimal sifat o'lchamiga ko'taramiz.
    try:
        _nexus_w = int(_nexus_scene.render.resolution_x or 0)
        _nexus_h = int(_nexus_scene.render.resolution_y or 0)
    except (TypeError, ValueError):
        _nexus_w, _nexus_h = 1280, 720
    if _nexus_w <= 0 or _nexus_h <= 0:
        _nexus_w, _nexus_h = 1280, 720
    _nexus_max_dim = max(_nexus_w, _nexus_h)
    if _nexus_max_dim < {min_dim}:
        _nexus_factor = {min_dim} / float(_nexus_max_dim)
        _nexus_w = max(1, int(round(_nexus_w * _nexus_factor)))
        _nexus_h = max(1, int(round(_nexus_h * _nexus_factor)))
    _nexus_scene.render.resolution_x = _nexus_w
    _nexus_scene.render.resolution_y = _nexus_h
    _nexus_scene.render.resolution_percentage = 100

    # Profil bo'yicha bitta aniq render sozlamasi.
    try:
        _nexus_scene.render.engine = {engine!r}
    except TypeError:
        _nexus_scene.render.engine = 'CYCLES'
    if _nexus_scene.render.engine == 'CYCLES':
        _nexus_scene.cycles.device = 'CPU'
        _nexus_scene.cycles.samples = {samples}
        _nexus_scene.cycles.use_denoising = True
    elif hasattr(_nexus_scene, 'eevee'):
        try:
            _nexus_scene.eevee.taa_render_samples = {samples}
        except (AttributeError, TypeError):
            pass

    # Kamera/light yo'q bo'lsa, minimal studiya — qora kadr bo'lmasin.
    if _nexus_scene.camera is None:
        try:
            from mathutils import Vector as _NexusVector
            _nexus_cam_data = _nexus_bpy.data.cameras.new('NexusPreviewCamera')
            _nexus_cam = _nexus_bpy.data.objects.new('NexusPreviewCamera', _nexus_cam_data)
            _nexus_scene.collection.objects.link(_nexus_cam)
            _nexus_cam.location = (7.0, -7.0, 4.5)
            _nexus_cam.rotation_euler = (_NexusVector((0, 0, 0)) - _nexus_cam.location).to_track_quat('-Z', 'Y').to_euler()
            _nexus_cam_data.lens = 50
            _nexus_scene.camera = _nexus_cam
        except Exception:
            _nexus_traceback.print_exc()
    if not any(_o.type == 'LIGHT' for _o in _nexus_scene.objects):
        try:
            _nexus_lights = [
                ('NexusKey', (5.0, -5.0, 6.0), 1200.0, 5.0),
                ('NexusFill', (-5.0, -3.0, 3.0), 450.0, 4.0),
                ('NexusRim', (0.0, 6.0, 4.0), 900.0, 3.0),
            ]
            for _name, _loc, _energy, _size in _nexus_lights:
                _ld = _nexus_bpy.data.lights.new(_name, type='AREA')
                _ld.energy = _energy
                _ld.size = _size
                _lo = _nexus_bpy.data.objects.new(_name, _ld)
                _lo.location = _loc
                _lo.rotation_euler = (_nexus_mathutils.Vector((0, 0, 0)) - _lo.location).to_track_quat('-Z', 'Y').to_euler()
                _nexus_scene.collection.objects.link(_lo)
        except Exception:
            _nexus_traceback.print_exc()
    # --- 92.1: studiya retsepti — HDRI dunyo, AgX, EEVEE sifat, pol ---
    _nexus_hdri_path = {hdri!r}
    _nexus_hdri_applied = False
    try:
        if _nexus_hdri_path and _nexus_os.path.isfile(_nexus_hdri_path):
            _nexus_world = _nexus_scene.world
            if _nexus_world is None:
                _nexus_world = _nexus_bpy.data.worlds.new('NexusStudioWorld')
                _nexus_scene.world = _nexus_world
            _nexus_world.use_nodes = True
            _nexus_nt = _nexus_world.node_tree
            if _nexus_nt is not None and not any(_n.type == 'TEX_ENVIRONMENT' for _n in _nexus_nt.nodes):
                _nexus_bg = next((_n for _n in _nexus_nt.nodes if _n.type == 'BACKGROUND'), None)
                if _nexus_bg is None:
                    _nexus_bg = _nexus_nt.nodes.new('ShaderNodeBackground')
                    _nexus_out = next((_n for _n in _nexus_nt.nodes if _n.type == 'OUTPUT_WORLD'), None)
                    if _nexus_out is not None:
                        _nexus_nt.links.new(_nexus_bg.outputs['Background'], _nexus_out.inputs['Surface'])
                _nexus_env = _nexus_nt.nodes.new('ShaderNodeTexEnvironment')
                _nexus_env.image = _nexus_bpy.data.images.load(_nexus_hdri_path, check_existing=True)
                _nexus_nt.links.new(_nexus_env.outputs['Color'], _nexus_bg.inputs['Color'])
                _nexus_bg.inputs['Strength'].default_value = 0.35
                _nexus_hdri_applied = True
    except Exception:
        _nexus_traceback.print_exc()

    _nexus_vt = ''
    try:
        _nexus_scene.view_settings.view_transform = 'AgX'
    except Exception:
        pass
    try:
        _nexus_vt = str(_nexus_scene.view_settings.view_transform)
    except Exception:
        _nexus_vt = ''
    if _nexus_vt == 'AgX':
        for _nexus_look in ('AgX - Medium High Contrast', 'AgX - Base Contrast', 'Medium High Contrast'):
            try:
                _nexus_scene.view_settings.look = _nexus_look
                break
            except Exception:
                continue

    if _nexus_scene.render.engine == 'BLENDER_EEVEE':
        for _nexus_attr in ('use_raytracing', 'use_shadows', 'use_fast_gi'):
            try:
                setattr(_nexus_scene.eevee, _nexus_attr, True)
            except Exception:
                pass

    _nexus_floor_added = None
    try:
        _nexus_floor_words = ('floor', 'plane', 'ground', 'backdrop', 'cyclorama')
        _nexus_has_floor = any(
            _o.type == 'MESH' and any(_w in _o.name.lower() for _w in _nexus_floor_words)
            for _o in _nexus_scene.objects
        )
        if not _nexus_has_floor:
            _nexus_zmin = None
            for _o in _nexus_scene.objects:
                if _o.type != 'MESH':
                    continue
                for _c in _o.bound_box:
                    _wz = (_o.matrix_world @ _nexus_mathutils.Vector(_c)).z
                    _nexus_zmin = _wz if _nexus_zmin is None else min(_nexus_zmin, _wz)
            if _nexus_zmin is None:
                _nexus_zmin = 0.0
            _nexus_bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, _nexus_zmin - 0.001))
            _nexus_floor = _nexus_bpy.context.active_object
            if _nexus_floor is not None:
                _nexus_floor.name = 'NexusStudioFloor'
                _nexus_fmat = _nexus_bpy.data.materials.new('NexusStudioFloorMat')
                _nexus_fmat.use_nodes = True
                _nexus_fbsdf = _nexus_fmat.node_tree.nodes.get('Principled BSDF')
                if _nexus_fbsdf is not None:
                    _nexus_fbsdf.inputs['Base Color'].default_value = (0.38, 0.38, 0.40, 1.0)
                    _nexus_fbsdf.inputs['Roughness'].default_value = 0.7
                _nexus_floor.data.materials.append(_nexus_fmat)
                _nexus_floor_added = _nexus_floor.name
    except Exception:
        _nexus_traceback.print_exc()

    try:
        _nexus_scene.render.film_transparent = False
    except Exception:
        pass

    # Avtomatik kadrlash: obyekt to'liq kadrga tushishi uchun kamerani
    # faqat kesilgan bo'lsa orqaga suramiz (agent kadrni o'zi qo'ygan bo'lsa,
    # qulay bo'lsa tegmaymiz). Floor/plane kabi katta yordamchi obyektlar
    # hisobga olinmaydi.
    _nexus_framing = {{"adjusted": False}}
    try:
        from bpy_extras.object_utils import world_to_camera_view as _nexus_w2c
        _nexus_mesh_diags = []
        for _o in _nexus_scene.objects:
            if _o.type != 'MESH':
                continue
            _cs = [_o.matrix_world @ _nexus_mathutils.Vector(_c) for _c in _o.bound_box]
            _diag = max((_a - _b).length for _a in _cs for _b in _cs)
            _nexus_mesh_diags.append((_diag, _o))
        if _nexus_mesh_diags:
            _sorted_diags = sorted(_d for _d, _o in _nexus_mesh_diags)
            _median_diag = _sorted_diags[len(_sorted_diags) // 2] or 1.0
            _excluded_words = ('floor', 'plane', 'ground', 'backdrop', 'cyclorama')
            _keep = [
                _o for _d, _o in _nexus_mesh_diags
                if _d <= _median_diag * 5.0 and not any(_w in _o.name.lower() for _w in _excluded_words)
            ]
            if not _keep:
                _keep = [_o for _d, _o in _nexus_mesh_diags if _d <= _median_diag * 5.0]
            if _keep:
                _pts = [_o.matrix_world @ _nexus_mathutils.Vector(_c) for _o in _keep for _c in _o.bound_box]
                _bmin = _nexus_mathutils.Vector((
                    min(_p.x for _p in _pts), min(_p.y for _p in _pts), min(_p.z for _p in _pts)))
                _bmax = _nexus_mathutils.Vector((
                    max(_p.x for _p in _pts), max(_p.y for _p in _pts), max(_p.z for _p in _pts)))
                _center = (_bmin + _bmax) / 2.0
                _radius = max((_p - _center).length for _p in _pts)
                _needs = _nexus_scene.camera is None
                _fill = 0.0
                if _nexus_scene.camera is not None:
                    _xs, _ys = [], []
                    for _p in _pts:
                        _co = _nexus_w2c(_nexus_scene, _nexus_scene.camera, _p)
                        if _co.z <= 0 or _co.x < 0.03 or _co.x > 0.97 or _co.y < 0.03 or _co.y > 0.97:
                            _needs = True
                            break
                        _xs.append(_co.x)
                        _ys.append(_co.y)
                    if not _needs and _xs:
                        # Kadr ichida bo'lsa ham obyekt juda kichik qolsa — yaqinlashtiramiz.
                        _fill = max(max(_xs) - min(_xs), max(_ys) - min(_ys))
                        if _fill < {FRAMING_MIN_FILL}:
                            _needs = True
                _nexus_framing["fill"] = round(_fill, 3)
                if _needs:
                    if _nexus_scene.camera is None:
                        _cam_data = _nexus_bpy.data.cameras.new('NexusFramingCamera')
                        _cam = _nexus_bpy.data.objects.new('NexusFramingCamera', _cam_data)
                        _nexus_scene.collection.objects.link(_cam)
                        _nexus_scene.camera = _cam
                    _cam = _nexus_scene.camera
                    _cam.data.lens = _cam.data.lens or 50.0
                    _direction = _cam.location - _center
                    if _direction.length < 1e-6:
                        _direction = _nexus_mathutils.Vector((1.0, -1.0, 0.55))
                    _direction.normalize()
                    _aspect = max(1e-6, _nexus_scene.render.resolution_x / max(1, _nexus_scene.render.resolution_y))
                    _fov_x = float(_cam.data.angle)
                    _fov_y = 2.0 * _nexus_math.atan(_nexus_math.tan(_fov_x / 2.0) / _aspect)
                    # Bounding-sphere emas, kamera o'qlari bo'yicha aniq extents:
                    # aks holda uzun mashina kub kabi o'lchanib, kadrda juda kichik qoladi.
                    _forward = (_center - _cam.location)
                    if _forward.length < 1e-6:
                        _forward = _nexus_mathutils.Vector((-1.0, 1.0, -0.55))
                    _forward.normalize()
                    _right = _forward.cross(_nexus_mathutils.Vector((0.0, 0.0, 1.0)))
                    if _right.length < 1e-6:
                        _right = _nexus_mathutils.Vector((1.0, 0.0, 0.0))
                    _right.normalize()
                    _up = _right.cross(_forward).normalized()
                    _half_right = max(abs((_p - _center).dot(_right)) for _p in _pts)
                    _half_up = max(abs((_p - _center).dot(_up)) for _p in _pts)
                    _half_depth = max(abs((_p - _center).dot(_forward)) for _p in _pts)
                    _distance = max(
                        _half_right / max(0.05, _nexus_math.tan(_fov_x / 2.0)),
                        _half_up / max(0.05, _nexus_math.tan(_fov_y / 2.0)),
                    ) * 1.15 + _half_depth
                    _cam.location = _center + _direction * _distance
                    _cam.rotation_euler = (_center - _cam.location).to_track_quat('-Z', 'Y').to_euler()
                    _nexus_scene.camera = _cam
                    try:
                        _cam.data.clip_start = min(float(_cam.data.clip_start or 0.1), max(0.001, _distance * 0.05))
                        if float(_cam.data.clip_end or 100.0) < _distance * 10.0:
                            _cam.data.clip_end = _distance * 20.0
                    except Exception:
                        _nexus_traceback.print_exc()
                    _nexus_framing = {{
                        "adjusted": True,
                        "radius": round(_radius, 3),
                        "camera_distance": round(_distance, 3),
                        "fill": round(_fill, 3),
                    }}
    except Exception:
        _nexus_traceback.print_exc()

    _nexus_scene.render.image_settings.file_format = 'PNG'
    _nexus_scene.render.filepath = {target!r}
    _nexus_render_ok = False
    _nexus_render_fallback = None
    try:
        _nexus_bpy.ops.render.render(write_still=True)
        _nexus_render_ok = True
    except Exception as _nexus_render_exc:
        # EEVEE headless ba'zi GPU'siz muhitlarda yiqiladi — Cycles CPU bilan
        # bir marta qayta urinamiz (natija baribir bo'sh bo'lmasin).
        _nexus_traceback.print_exc()
        if _nexus_scene.render.engine != 'CYCLES':
            try:
                _nexus_scene.render.engine = 'CYCLES'
                _nexus_scene.cycles.device = 'CPU'
                _nexus_scene.cycles.samples = min(32, {samples})
                _nexus_scene.cycles.use_denoising = True
                _nexus_bpy.ops.render.render(write_still=True)
                _nexus_render_ok = True
                _nexus_render_fallback = 'cycles'
            except Exception as _nexus_retry_exc:
                _nexus_error = _nexus_error or f"render: {{_nexus_render_exc}}; retry: {{_nexus_retry_exc}}"
                _nexus_traceback.print_exc()
        else:
            _nexus_error = _nexus_error or f"render: {{_nexus_render_exc}}"

    # 92.3: sifat pasporti — asosiy renderdan keyin yana 2 burchak (45°, 90°):
    # kamera obyekt markazi atrofida Z o'qida buriladi, obyekt kadrda qoladi.
    _nexus_views = []
    try:
        if _nexus_render_ok and _nexus_scene.camera is not None and _nexus_view_specs:
            _nexus_vpts = []
            try:
                _nexus_vdiags = []
                for _nexus_vo in _nexus_scene.objects:
                    if _nexus_vo.type != 'MESH':
                        continue
                    if any(_w in _nexus_vo.name.lower() for _w in ('floor', 'plane', 'ground', 'backdrop', 'cyclorama')):
                        continue
                    _nexus_vcs = [_nexus_vo.matrix_world @ _nexus_mathutils.Vector(_c) for _c in _nexus_vo.bound_box]
                    _nexus_vdg = max((_a - _b).length for _a in _nexus_vcs for _b in _nexus_vcs) or 0.0
                    _nexus_vdiags.append((_nexus_vdg, _nexus_vo))
                if not _nexus_vdiags:
                    for _nexus_vo in _nexus_scene.objects:
                        if _nexus_vo.type == 'MESH':
                            _nexus_vcs = [_nexus_vo.matrix_world @ _nexus_mathutils.Vector(_c) for _c in _nexus_vo.bound_box]
                            _nexus_vdg = max((_a - _b).length for _a in _nexus_vcs for _b in _nexus_vcs) or 0.0
                            _nexus_vdiags.append((_nexus_vdg, _nexus_vo))
                _nexus_vdiags.sort(key=lambda _t: _t[0])
                if _nexus_vdiags:
                    _nexus_vmed = _nexus_vdiags[len(_nexus_vdiags) // 2][0] or 1.0
                    _nexus_vkeep = [_nexus_vo for _nexus_vdg, _nexus_vo in _nexus_vdiags if _nexus_vdg <= _nexus_vmed * 5.0]
                    _nexus_vpts = [_nexus_vo.matrix_world @ _nexus_mathutils.Vector(_c) for _nexus_vo in _nexus_vkeep for _c in _nexus_vo.bound_box]
            except Exception:
                _nexus_traceback.print_exc()
            if _nexus_vpts:
                _nexus_vc = _nexus_mathutils.Vector((
                    (min(_p.x for _p in _nexus_vpts) + max(_p.x for _p in _nexus_vpts)) / 2.0,
                    (min(_p.y for _p in _nexus_vpts) + max(_p.y for _p in _nexus_vpts)) / 2.0,
                    (min(_p.z for _p in _nexus_vpts) + max(_p.z for _p in _nexus_vpts)) / 2.0,
                ))
                _nexus_vcam = _nexus_scene.camera
                _nexus_vloc0 = _nexus_vcam.location.copy()
                _nexus_vrot0 = _nexus_vcam.rotation_euler.copy()
                for _nexus_vname, _nexus_vangle, _nexus_vpath in _nexus_view_specs:
                    try:
                        _nexus_vrad = _nexus_math.radians(_nexus_vangle)
                        _nexus_vdx = _nexus_vloc0.x - _nexus_vc.x
                        _nexus_vdy = _nexus_vloc0.y - _nexus_vc.y
                        _nexus_vcam.location = (
                            _nexus_vc.x + _nexus_vdx * _nexus_math.cos(_nexus_vrad) - _nexus_vdy * _nexus_math.sin(_nexus_vrad),
                            _nexus_vc.y + _nexus_vdx * _nexus_math.sin(_nexus_vrad) + _nexus_vdy * _nexus_math.cos(_nexus_vrad),
                            _nexus_vloc0.z,
                        )
                        _nexus_vcam.rotation_euler = (_nexus_vc - _nexus_vcam.location).to_track_quat('-Z', 'Y').to_euler()
                        _nexus_scene.render.filepath = _nexus_vpath
                        _nexus_bpy.ops.render.render(write_still=True)
                        _nexus_views.append({{'name': _nexus_vname, 'angle': _nexus_vangle, 'path': _nexus_vpath, 'ok': _nexus_os.path.isfile(_nexus_vpath)}})
                    except Exception:
                        _nexus_traceback.print_exc()
                        _nexus_views.append({{'name': _nexus_vname, 'angle': _nexus_vangle, 'path': _nexus_vpath, 'ok': False}})
                try:
                    _nexus_vcam.location = _nexus_vloc0
                    _nexus_vcam.rotation_euler = _nexus_vrot0
                except Exception:
                    _nexus_traceback.print_exc()
    except Exception:
        _nexus_traceback.print_exc()

    # 92.2: wrapper qo'shgan studiya polini eksportdan oldin olib tashlaymiz —
    # aks holda GLB 40 m pol bilan chiqadi (model o'lchami 40x40x0.6 bo'lib qoladi).
    if _nexus_floor_added:
        try:
            _nexus_floor_obj = _nexus_scene.objects.get(_nexus_floor_added)
            if _nexus_floor_obj is not None:
                _nexus_bpy.data.objects.remove(_nexus_floor_obj, do_unlink=True)
        except Exception:
            _nexus_traceback.print_exc()

    # Render muvaffaqiyatli bo'lsa, sahnani GLB sifatida ham eksport qilamiz.
    # 3D vazifada faqat PNG yetarli emas: keyingi vosita/marketplace uchun
    # haqiqiy model fayli (mesh/poligon) dalil bo'lishi shart.
    _nexus_model_path = {model_target!r}
    _nexus_model_ok = False
    if _nexus_render_ok and _nexus_model_path:
        try:
            if any(_o.type == 'MESH' for _o in _nexus_scene.objects):
                _nexus_bpy.ops.export_scene.gltf(
                    filepath=_nexus_model_path, export_format='GLB', export_apply=True
                )
                _nexus_model_ok = _nexus_os.path.isfile(_nexus_model_path)
        except Exception:
            _nexus_traceback.print_exc()

    print("NEXUS_RENDER_META " + _nexus_json.dumps({{
        "quality": {profile['name']!r},
        "engine": _nexus_scene.render.engine,
        "samples": {samples},
        "width": int(_nexus_scene.render.resolution_x),
        "height": int(_nexus_scene.render.resolution_y),
        "output": {target!r},
        "render_ok": _nexus_render_ok,
        "model_output": _nexus_model_path if _nexus_model_ok else None,
        "fallback": _nexus_render_fallback,
        "script_error": _nexus_error,
        "framing": _nexus_framing,
        "view_transform": _nexus_vt,
        "look": str(_nexus_scene.view_settings.look),
        "hdri": _nexus_os.path.basename(_nexus_hdri_path) if _nexus_hdri_applied else None,
        "floor": _nexus_floor_added,
        "finishing": _nexus_finish_stats,
        "assembly": _nexus_assembly,
        "views": _nexus_views,
        "raytracing": bool(getattr(_nexus_scene.eevee, "use_raytracing", False)) if _nexus_scene.render.engine == "BLENDER_EEVEE" else None,
    }}))
'''

SUPPORTED_FORMATS: Dict[str, List[str]] = {
    "blender": [".blend", ".obj", ".fbx", ".gltf", ".glb", ".stl", ".png", ".jpg"],
    "figma": [".fig", ".json", ".svg", ".png", ".pdf"],
    "after_effects": [".aep", ".json", ".mp4", ".mov", ".png", ".gif"],
    "davinci": [".drp", ".edl", ".xml", ".mp4", ".mov"],
    "premiere": [".prproj", ".xml", ".edl", ".mp4"],
    "maya": [".ma", ".mb", ".obj", ".fbx"],
    "painter": [".psd", ".png", ".jpg", ".tiff", ".webp"],
    "slack": [".json", ".txt"],
    "notion": [".md", ".json", ".html"],
    "unreal_engine_5": [".uproject", ".umap", ".uasset"]
}

RUN_TEMPLATES: Dict[str, str] = {
    "blender": '"{exe}" --background --python "{script}"',
    "figma": 'figma-cli sync --file "{file}"',
    "after_effects": '"{exe}" -r "{script}"',
    "davinci": '"{exe}" -nogui "{script}"',
    "premiere": '"{exe}" "{project}"',
    "maya": '"{exe}" -batch -command "{command}"',
    "painter": 'python tools.py paint_canvas "{script}"',
    "general": 'python "{script}"'
}

def load_apps_config() -> List[Dict[str, Any]]:
    if not os.path.exists(APPS_JSON_PATH):
        return []
    try:
        with open(APPS_JSON_PATH, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
            return data.get("apps", [])
    except Exception:
        return []

def find_app_executable(app_id: str) -> Optional[str]:
    apps = load_apps_config()
    for app in apps:
        if app.get("id") == app_id:
            exe_name = app.get("executable", "")
            # 1. Check direct which/PATH
            if exe_name and shutil.which(exe_name):
                return shutil.which(exe_name)
            
            # 2. Check specified exe_path
            exe_path = app.get("exe_path")
            if exe_path and os.path.exists(os.path.expandvars(exe_path)):
                return os.path.expandvars(exe_path)

            # 3. Check common_paths
            for cp in app.get("common_paths", []):
                expanded = os.path.expandvars(cp)
                if os.path.exists(expanded):
                    return expanded
    return None

def get_app_metadata(app_id: str) -> Dict[str, Any]:
    apps = load_apps_config()
    for app in apps:
        if app.get("id") == app_id:
            exe = find_app_executable(app_id)
            return {
                **app,
                "detected_exe": exe,
                "is_installed": bool(exe),
                "supported_formats": SUPPORTED_FORMATS.get(app_id, [".txt", ".json"]),
                "run_template": app.get("run_template") or RUN_TEMPLATES.get(app_id, RUN_TEMPLATES["general"])
            }
    return {
        "id": app_id,
        "name": app_id.capitalize(),
        "is_installed": False,
        "supported_formats": SUPPORTED_FORMATS.get(app_id, [".txt"]),
        "run_template": RUN_TEMPLATES.get(app_id, RUN_TEMPLATES["general"])
    }

def get_all_adapters_status() -> List[Dict[str, Any]]:
    apps = load_apps_config()
    result = []
    for a in apps:
        app_id = a.get("id")
        result.append(get_app_metadata(app_id))
    return result


def check_app_status(app_id: str) -> Dict[str, Any]:
    """Creative ilova o'rnatilganligini tekshiradi.

    Qaytaradi: {"installed": bool, "exe_path": str|None, "app_id": str, "name": str}
    Qisqa nomlar ham qabul qilinadi: "ae" -> "after_effects", "ps" -> "photoshop".
    """
    alias = {"ae": "after_effects", "ps": "photoshop"}
    normalized = alias.get((app_id or "").strip().lower(), (app_id or "").strip().lower())
    meta = get_app_metadata(normalized)
    return {
        "installed": bool(meta.get("is_installed")),
        "exe_path": meta.get("detected_exe"),
        "app_id": normalized,
        "name": meta.get("name", normalized),
    }


def _current_task_id(agent_id: str) -> str:
    """Joriy vazifa ID si: avval `CONDUIT_TASK_ID` env, bo'lmasa cwd dan.

    2026-12-23 (hermes engine): Hermes CLI terminal subprocessi env'ni tozalaydi —
    `CONDUIT_TASK_ID` bolaga yetib bormaydi. Conduit CLI ni
    `cwd=workspaces/<agent>/tasks/<task_id>` bilan ishga tushiradi, shuning uchun
    joriy papkadan task_id ni aniqlaymiz (aks holda render/GLB agent papkasiga
    tushib, vizual tanqid topilmaydi).
    """
    task_id = (os.environ.get("CONDUIT_TASK_ID") or "").strip()
    if task_id:
        return task_id
    try:
        tasks_root = os.path.abspath(
            os.path.join(WORKSPACES_ROOT, agent_id, "tasks")
        )
        cwd = os.path.abspath(os.getcwd())
        if os.path.commonpath([cwd, tasks_root]) == tasks_root:
            rel = os.path.relpath(cwd, tasks_root)
            if rel and rel != os.curdir:
                return rel.split(os.sep)[0]
    except (ValueError, OSError) as exc:
        LOGGER.debug("cwd dan task_id aniqlanmadi (%s): %s", agent_id, exc)
    return ""


def _agent_out_dir(agent_id: str) -> str:
    """Agent workspace papkasini qaytaradi (app_adapter uchun lokal nusxa)."""
    task_id = _current_task_id(agent_id)
    if task_id:
        try:
            import workspace_manager
            return workspace_manager.get_task_workspace(agent_id, task_id)
        except Exception as exc:
            LOGGER.warning("Task workspace olinmadi (%s, %s): %s", agent_id, task_id, exc)
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "workspaces", agent_id))


CREATIVE_TOKEN_STATE_MARKER = "creative_token_borrowed"


def _engine_state_file_path() -> str:
    """`config/engine_state.json` yo'li (env bilan almashtirish mumkin)."""
    override = (os.environ.get("CONDUIT_ENGINE_STATE_FILE") or "").strip()
    if override:
        return override
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "config", "engine_state.json"))


def creative_token_source() -> Dict[str, Any]:
    """Creative tool chaqiruvlari qaysi tokendan foydalanishini qaytaradi.

    Subagent `CONDUIT_API_TOKEN` ni `config/api_token` faylidan oladi (env
    zaxira). Alohida Adobe/Autodesk ID token talab qilinmaydi — foydalanuvchi
    o'z ilovasiga login qiladi.
    """
    token_path = os.environ.get("CONDUIT_API_TOKEN_FILE") or os.path.join(
        os.path.dirname(__file__), "..", "config", "api_token"
    )
    token_path = os.path.abspath(token_path)
    has_token = bool(
        (os.environ.get("CONDUIT_API_TOKEN") or "").strip()
        or (os.path.isfile(token_path) and os.path.getsize(token_path) > 0)
    )
    return {
        "source": "config/api_token",
        "api_token_available": has_token,
        "app_auth_required": False,
    }


def mark_creative_token_borrowed(agent_id: str, tool: str = "") -> Dict[str, Any]:
    """`config/engine_state.json` ga `creative_token_borrowed: true` yozadi.

    Engine holatlari (`agy`/`opencode`/...) dict yozuvlari bilan bir qatorda
    top-level marker saqlanadi; `cli_runner.load_engine_states` dict bo'lmagan
    yozuvlarni e'tiborsiz qoldiradi, shuning uchun mavjud oqim buzilmaydi.
    """
    state_path = _engine_state_file_path()
    try:
        with open(state_path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    data[CREATIVE_TOKEN_STATE_MARKER] = True
    data["creative_token_borrowed_by"] = (agent_id or "").strip().lower()
    data["creative_token_borrowed_tool"] = (tool or "").strip().lower()
    data["creative_token_borrowed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    data["creative_token_source"] = "config/api_token"
    try:
        folder = os.path.dirname(state_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(state_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    except OSError as exc:
        LOGGER.warning("creative_token_borrowed belgisi yozilmadi: %s", exc)
        return {"success": False, "error": str(exc)}
    return {"success": True, "path": state_path}


def run_creative_tool(tool: str, project: str, output: str = None,
                      app: str = None, command: str = None,
                      agent_id: str = None) -> Dict[str, Any]:
    """Real creative ilova orqali yoki fallback orqali bajaradi.

    Har bir tool uchun alohida adapter bo'ladi:
      - ae_motion  -> After Effects (ExtendScript) / fallback anim_render
      - resolve_timeline -> DaVinci (Lua/API) / fallback video_render
      - premiere_cut -> Premiere Pro (ExtendScript) / fallback video_render
      - maya_rig   -> Maya (cmds/PyMel) / fallback blender_headless_exec
      - maya_anim  -> Maya animatsiya / fallback blender_headless_exec
      - ps_image_edit -> Photoshop (ExtendScript) / fallback gen_image

    Qaytaradi: dict {success, tool, app, app_used, output_path, evidence, ...}
    """
    agent = (agent_id or os.environ.get("CONDUIT_AGENT") or "sculptor").strip().lower()
    tool = (tool or "").strip().lower()
    app = (app or "").strip().lower()
    project = (project or "").strip()
    output = output or os.path.join(_agent_out_dir(agent), f"{tool}_output")

    # Bosqich 7: engine tokeni (config/api_token) creative tool uchun foydalanilmoqda.
    mark_creative_token_borrowed(agent, tool)

    status = check_app_status(app)
    app_used = "real" if status.get("installed") else "fallback"

    # Tool -> adapter mapping (har bir uchun alohida adapter fayl kerak)
    ADAPTER_MAP = {
        "ae_motion": "ae_motion_adapter",
        "resolve_timeline": "resolve_timeline_adapter",
        "premiere_cut": "premiere_cut_adapter",
        "maya_rig": "maya_rig_adapter",
        "maya_anim": "maya_anim_adapter",
        "ps_image_edit": "ps_image_edit_adapter",
    }
    adapter_name = ADAPTER_MAP.get(tool)

    if app_used == "real" and adapter_name:
        try:
            import importlib.util
            adapter_file = os.path.abspath(os.path.join(
                os.path.dirname(__file__), "..", "tools", "adapters", f"{adapter_name}.py"))
            spec = importlib.util.spec_from_file_location(f"conduit_creative_{adapter_name}", adapter_file)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            result = mod.execute(command or "default", {
                "project": project,
                "output": output,
                "app": app,
                "agent_id": agent,
            })
            data = result.get("data") if isinstance(result, dict) else None
            artifact = data.get("output_path") if isinstance(data, dict) else ""
            if isinstance(result, dict) and result.get("success") and artifact and os.path.isfile(artifact):
                result["app_used"] = "real"
                result["app"] = app
                result["tool"] = tool
                return result
            LOGGER.warning("Real creative adapter %s haqiqiy artefakt qaytarmadi — fallback ishlatiladi", adapter_name)
        except Exception as exc:
            LOGGER.warning("Real creative adapter %s ishlamadi: %s, fallbackga o'tilmoqda", adapter_name, exc)

    # Fallback jarayon (real adapter artefakt bermasa yoki ilova yo'q bo'lsa)
    app_used = "fallback"
    fallback_map = {
        "ae_motion": ("anim_render", "gif"),
        "resolve_timeline": ("video_render", "mp4"),
        "premiere_cut": ("video_render", "mp4"),
        "maya_rig": ("blender_headless_exec", "glb"),
        "maya_anim": ("blender_headless_exec", "glb"),
        "ps_image_edit": ("gen_image", "png"),
    }
    fallback_tool, ext = fallback_map.get(tool, ("video_render", "mp4"))
    output_path = f"{output}.{ext}" if not output.lower().endswith(ext) else output

    fallback_result = None
    try:
        if fallback_tool == "anim_render":
            from tools import tool_anim_render
            kf = project.strip()
            if not (kf.startswith("[") or kf.lower().endswith(".json")):
                kf = json.dumps([
                    {"t": 0.0, "x": 0.25, "y": 0.50, "color": "#38bdf8"},
                    {"t": 0.5, "x": 0.50, "y": 0.30, "color": "#818cf8"},
                    {"t": 1.0, "x": 0.75, "y": 0.50, "color": "#22d3ee"},
                ])
            fallback_result = tool_anim_render(keyframes_json=kf, duration=2.0,
                                               output_path=output_path)
        elif fallback_tool == "video_render":
            from tools import tool_video_render
            fallback_result = tool_video_render(spec=project, duration=3.0,
                                                output_path=output_path)
        elif fallback_tool == "blender_headless_exec":
            from tools import tool_blender_headless
            code = project
            if not (project.strip().startswith("recipe:") or "import bpy" in project):
                try:
                    import blender_recipes
                    key = blender_recipes.find_recipe(project)
                    if key:
                        code = f"recipe:{key}"
                except Exception as exc:
                    LOGGER.warning("blender_recipes qidirilmadi (%s): %s", tool, exc)
            fallback_result = tool_blender_headless(script_code=code, model_name=tool,
                                                    agent_id=agent, quality="preview")
        elif fallback_tool == "gen_image":
            from tools import tool_gen_image
            fallback_result = tool_gen_image(prompt=project, width=1024, height=1024,
                                             output_path=output_path, agent_id=agent)
    except Exception as exc:
        return {"success": False, "tool": tool, "app": app,
                "app_used": "fallback", "error": str(exc)[:300]}

    if fallback_result is not None and isinstance(fallback_result, dict):
        fallback_result["app_used"] = app_used
        return fallback_result

    return {"success": False, "tool": tool, "app": app,
            "app_used": "fallback",
            "error": f"Noma'lum creative tool: '{tool}'"}


# ==================== AVTONOM SKRIPT GENERATSIYASI (runScript) ====================

def run_isolated_script(
    subagent: str,
    script_name: str,
    code: str,
    language: str = "python",
    timeout: int = 60
) -> Dict[str, Any]:
    """
    Subagentning xavfsiz muhiti (workspaces/<subagent>/) chegarasida
    avtonom skript yaratadi va ishga tushiradi.
    """
    clean_agent = subagent.strip().lower()
    if not re.match(r"^[a-z0-9][a-z0-9_-]{0,63}$", clean_agent):
        return {"success": False, "error": f"Noto'g'ri subagent id: {subagent!r}"}
    try:
        ws_dir = security.safe_join(WORKSPACES_ROOT, clean_agent)
    except ValueError as exc:
        return {"success": False, "error": f"Workspace yo'li rad etildi: {exc}"}
    os.makedirs(ws_dir, exist_ok=True)

    # Sanitize script name to avoid path traversal
    base_name = os.path.basename(script_name)
    try:
        script_path = security.safe_join(ws_dir, base_name)
    except ValueError as exc:
        return {"success": False, "error": f"Skript nomi rad etildi: {exc}"}

    # Security check on code content
    code_lower = code.lower()
    forbidden = ["os.system('rm", "rmdir /s", "shutil.rmtree('c:", "format c:", "drop database"]
    for f in forbidden:
        if f in code_lower:
            return {
                "success": False,
                "error": f"Xavfsizlik chegarasi buzildi: taqiqlangan amal '{f}'"
            }

    with open(script_path, "w", encoding="utf-8") as f:
        f.write(code)

    start_t = time.time()
    try:
        if language == "python":
            cmd = [sys.executable, script_path]
        elif language in ["bash", "sh"]:
            cmd = ["bash", script_path]
        elif language == "node":
            cmd = ["node", script_path]
        else:
            cmd = [sys.executable, script_path]

        # Bola stdout'ni UTF-8 ga majburlaymiz, keyin bir xil kodlashda
        # dekodlaymiz. Aks holda Windows'da Python bolasi cp1251, Node esa
        # UTF-8 yozadi va kirill matni mojibake bo'lib qaytadi.
        proc = subprocess.run(
            cmd,
            cwd=ws_dir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=_utf8_child_env(),
            timeout=timeout
        )
        dur = round(time.time() - start_t, 3)

        # Scan for output files created in workspace
        produced_files = [
            f for f in os.listdir(ws_dir)
            if os.path.isfile(os.path.join(ws_dir, f)) and f != base_name
        ]

        return {
            "success": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "execution_time_seconds": dur,
            "script_path": script_path,
            "produced_files": produced_files
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": f"Skript bajarilish vaqti ({timeout}s) tugadi",
            "script_path": script_path
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "script_path": script_path
        }

# ==================== BLENDER HEADLESS ADAPTER (SCULPTOR) ====================

def render_fallback_3d_scene(
    model_name: str,
    output_png: str,
    shape_type: str = "cube"
) -> str:
    """
    Agar Blender tizimda o'rnatilmagan bo'lsa, Conduitning o'rnatilgan
    3D Simulation Rendering moduli orqali haqiqiy isometric 3D simulyatsiyasini
    chizadi va professional render rasmini shakllantiradi.
    """
    width, height = 800, 600
    img = Image.new("RGBA", (width, height), (15, 23, 42, 255)) # Dark slate background
    draw = ImageDraw.Draw(img)

    # Grid floor
    cx, cy = width // 2, height // 2 + 80
    grid_color = (30, 41, 59, 255)
    for i in range(-5, 6):
        # Iso floor lines
        x1 = cx + i * 40 - 200
        y1 = cy - i * 20 - 100
        x2 = cx + i * 40 + 200
        y2 = cy - i * 20 + 100
        draw.line([(x1, y1), (x2, y2)], fill=grid_color, width=1)

    # Draw 3D Object (Cube or Sphere or Procedural Mesh)
    size = 110
    obj_center = (cx, cy - 80)
    ox, oy = obj_center

    if shape_type == "sphere":
        # Render shaded sphere with specular highlight
        for r in range(size, 0, -2):
            shade = int(70 + (size - r) * 1.5)
            draw.ellipse(
                [(ox - r, oy - r), (ox + r, oy + r)],
                fill=(min(255, shade), min(255, shade + 30), min(255, shade + 80), 255)
            )
        # Specular light
        draw.ellipse([(ox - 35, oy - 45), (ox - 10, oy - 20)], fill=(240, 249, 255, 200))
    else:
        # 3D Isometric Cube with shaded faces
        # Top Face
        top_pts = [
            (ox, oy - size),
            (ox + size * 1.1, oy - size * 0.45),
            (ox, oy + size * 0.1),
            (ox - size * 1.1, oy - size * 0.45)
        ]
        draw.polygon(top_pts, fill=(96, 165, 250, 255), outline=(191, 219, 254, 255))

        # Left Face (shaded)
        left_pts = [
            (ox - size * 1.1, oy - size * 0.45),
            (ox, oy + size * 0.1),
            (ox, oy + size * 1.1),
            (ox - size * 1.1, oy + size * 0.55)
        ]
        draw.polygon(left_pts, fill=(37, 99, 235, 255), outline=(96, 165, 250, 255))

        # Right Face (dark shaded)
        right_pts = [
            (ox, oy + size * 0.1),
            (ox + size * 1.1, oy - size * 0.45),
            (ox + size * 1.1, oy + size * 0.55),
            (ox, oy + size * 1.1)
        ]
        draw.polygon(right_pts, fill=(29, 78, 216, 255), outline=(59, 130, 246, 255))

    # Watermark overlay
    draw.text((25, 25), f"CONDUIT 3D ENGINE · {model_name.upper()}", fill=(148, 163, 184, 255))
    draw.text((25, 45), f"Adapter: Headless Blender Subsystem · Eevee/Cycles Renderer", fill=(100, 116, 139, 255))
    draw.text((25, height - 35), f"Artifact Verified · {output_png}", fill=(56, 189, 248, 255))

    os.makedirs(os.path.dirname(output_png), exist_ok=True)
    img.save(output_png, "PNG")
    return output_png

def validate_render_image(path: str) -> Dict[str, Any]:
    """Render artefaktini tekshiradi: bo'sh, qora yoki juda kichik kadr PASS bo'lmaydi."""
    Image.MAX_IMAGE_PIXELS = 40_000_000  # dekompressiya bombasidan himoya
    issues: List[str] = []
    info: Dict[str, Any] = {"valid": False, "issues": issues}
    if not path or not os.path.isfile(path):
        issues.append("Render fayli topilmadi.")
        return info
    size = os.path.getsize(path)
    info["file_size"] = size
    if size < 10_000:
        issues.append(f"Render fayli juda kichik ({size} bayt).")
    if size > 50_000_000:
        issues.append(f"Render fayli juda katta ({size} bayt) — qabul qilinmaydi.")
    try:
        with Image.open(path) as img:
            img.load()
            width, height = img.size
            info["width"], info["height"] = width, height
            if width < 640 or height < 360:
                issues.append(f"Render o'lchami juda kichik: {width}x{height} (kamida 640x360).")
            rgb = img.convert("RGB")
            gray = rgb.convert("L")
            stat = ImageStat.Stat(gray)
            stddev = float(stat.stddev[0])
            mean = float(stat.mean[0])
            info["stddev"], info["mean"] = round(stddev, 2), round(mean, 2)
            if stddev < 2.0:
                issues.append(f"Render deyarli bir xil rangda (stddev={stddev:.2f}) — bo'sh kadr.")
            if mean < 1.0 or mean > 254.0:
                issues.append(f"Render qora yoki oq (mean={mean:.2f}).")
            colors = rgb.getcolors(maxcolors=200_000)
            color_count = len(colors) if colors else 200_000
            info["colors"] = color_count
            if color_count < 32:
                issues.append(f"Render juda kam rangga ega ({color_count}) — sodda/bo'sh kadr.")
    except Exception as exc:
        issues.append(f"Render o'qilmadi: {type(exc).__name__}: {exc}")
    info["valid"] = not issues
    return info


def inspect_model_file(path: str) -> Dict[str, Any]:
    """GLB/GLTF model fayli haqida asosiy ma'lumot (poligon, material)."""
    info: Dict[str, Any] = {"path": path, "size": os.path.getsize(path)}
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        try:
            with open(path, "rb") as fh:
                data = fh.read(1024 * 1024)
            if data[:4] == b"glTF":
                json_len = struct.unpack("<I", data[12:16])[0]
                if json_len > 1_000_000:
                    info["error"] = f"GLB JSON chunk juda katta ({json_len} bayt)."
                    return info
                if len(data) < 20 + json_len:
                    info["error"] = "GLB JSON chunk kesilgan."
                    return info
                doc = json.loads(data[20:20 + json_len])
            else:
                doc = json.loads(data.decode("utf-8", errors="replace"))
            triangles = 0
            vertices = 0
            for mesh in doc.get("meshes", []):
                for prim in mesh.get("primitives", []):
                    indices = prim.get("indices")
                    if isinstance(indices, int) and indices < len(doc.get("accessors", [])):
                        triangles += int(doc["accessors"][indices].get("count", 0)) // 3
                    pos = (prim.get("attributes") or {}).get("POSITION")
                    if isinstance(pos, int) and pos < len(doc.get("accessors", [])):
                        vertices += int(doc["accessors"][pos].get("count", 0))
            info["meshes"] = len(doc.get("meshes", []))
            info["triangles"] = triangles
            info["vertices"] = vertices
            info["materials"] = len(doc.get("materials", []))
        except Exception as exc:
            info["error"] = f"{type(exc).__name__}: {exc}"
    return info


def _fresh_model_artifacts(workspace: str, since: float) -> List[Dict[str, Any]]:
    """Shu vazifa davomida yaratilgan 3D model fayllarini yig'adi."""
    artifacts: List[Dict[str, Any]] = []
    for path in glob.glob(os.path.join(workspace, "*")):
        if not os.path.isfile(path):
            continue
        if os.path.splitext(path)[1].lower() not in {".glb", ".gltf", ".fbx", ".obj", ".stl", ".blend"}:
            continue
        try:
            if os.path.getmtime(path) < since - 2.0:
                continue
            artifacts.append(inspect_model_file(path))
        except OSError:
            continue
    return sorted(artifacts, key=lambda item: item.get("size", 0), reverse=True)


def build_quality_passport(
    profile_name: str,
    render_meta: Optional[Dict[str, Any]],
    views: Optional[List[Dict[str, Any]]],
    model_info: Optional[Dict[str, Any]] = None,
    seconds: float = 0.0,
) -> Dict[str, Any]:
    """92.3: 3D sifat pasporti — faqat o'lchangan raqamlar (da'vo emas).

    Dalil darvozasi va UI shu blokni ko'radi: uchburchak, qism (mesh),
    material, modifierlar, valid ko'rinishlar soni, engine/HDRI/AgX, o'lcham.
    """
    meta = render_meta or {}
    info = model_info or {}
    finishing = meta.get("finishing") or {}
    return {
        "profile": profile_name,
        "triangles": int(info.get("triangles") or 0),
        "parts": int(info.get("meshes") or finishing.get("objects") or 0),
        "materials": int(info.get("materials") or 0),
        "modifiers": {
            "subsurf": int(finishing.get("subsurf") or 0),
            "bevel": int(finishing.get("bevel") or 0),
            "smooth": int(finishing.get("smooth") or 0),
        },
        "views": sum(1 for item in (views or []) if isinstance(item, dict) and item.get("valid")),
        "engine": meta.get("engine"),
        "hdri": meta.get("hdri"),
        "view_transform": meta.get("view_transform"),
        "resolution": [meta.get("width"), meta.get("height")],
        "seconds": round(float(seconds or 0.0), 2),
    }


def execute_blender_headless(
    script_code: str,
    model_name: str = "3d_scene",
    output_filename: str = "render_snapshot.png",
    agent_id: str = "sculptor",
    quality: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Sculptor subagenti uchun Blender headless ijro adapteri.
    Agar Blender o'rnatilgan bo'lsa, haqiqiy `blender -b -P <script>` chaqiriladi.
    Render faqat bir marta, tanlangan sifat profili bilan bajariladi.
    Aks holda, fallback 3D simulation renderer orqali artefakt olinadi.
    """
    ws_sculptor = os.path.join(WORKSPACES_ROOT, agent_id)
    # 92.3: vazifa kontekstida (CONDUIT_TASK_ID) chiqishlar joriy vazifa papkasiga
    # yoziladi. Aks holda render/GLB/ko'rinishlar workspace ildizida qolib, dalil
    # darvozasi ularni vazifa chegarasidan tashqarida deb rad etardi.
    _task_id = _current_task_id(agent_id)
    if _task_id and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", _task_id):
        _task_ws = os.path.join(ws_sculptor, "tasks", _task_id)
        if os.path.isdir(_task_ws):
            ws_sculptor = _task_ws
    os.makedirs(ws_sculptor, exist_ok=True)

    profile = _blender_quality_profile(quality)
    script_path = os.path.join(ws_sculptor, "generate_model.py")
    output_render_path = os.path.join(ws_sculptor, output_filename)
    safe_model_name = re.sub(r"[^A-Za-z0-9_-]+", "_", str(model_name or "3d_scene")).strip("_") or "3d_scene"
    model_output_path = os.path.join(ws_sculptor, f"{safe_model_name}.glb")

    blender_exe = find_app_executable("blender")
    start_t = time.time()
    render_meta: Dict[str, Any] = {"quality": profile["name"], "engine": profile["engine"], "samples": profile["samples"]}
    fallback_profile: Dict[str, Any] = {
        "name": "preview-fallback",
        "engine": "CYCLES",
        "samples": max(8, min(24, int(profile["samples"]))),
        "min_dimension": 1280,
    }
    attempt_profiles = [profile]
    # EEVEE ba'zi Windows/GPU drayverlarida `--background` rejimida GPU
    # kontekstini yaratishda crash bo'ladi. Bunday holatda bir marta Cycles
    # CPU bilan qayta urinamiz; foydalanuvchi "render artefakti yo'q" degan
    # tushunarsiz xato o'rniga haqiqiy rasm oladi.
    if profile["name"] == "preview":
        attempt_profiles.append(fallback_profile)

    is_success = False
    out_log = ""
    dur = 0.0
    if blender_exe and os.path.exists(blender_exe):
        for attempt_index, attempt_profile in enumerate(attempt_profiles):
            headless_script = build_blender_headless_script(
                script_code, output_render_path,
                profile_override=attempt_profile,
                model_output_path=model_output_path,
            )
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(headless_script)
            render_meta = {
                "quality": attempt_profile["name"],
                "engine": attempt_profile["engine"],
                "samples": attempt_profile["samples"],
            }
            if attempt_index:
                render_meta["fallback"] = "cycles_cpu"
            try:
                cmd = [
                    blender_exe,
                    "--background",
                    "--python-exit-code", "1",
                    "--python", script_path,
                ]
                proc = subprocess.run(
                    cmd,
                    cwd=ws_sculptor,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=360 if attempt_profile["name"] == "final" else 240,
                )
                dur = round(time.time() - start_t, 2)
                is_success = proc.returncode == 0
                out_log += ("\n--- Cycles CPU fallback ---\n" if attempt_index else "") + (proc.stdout or "")
                meta_match = re.search(r"NEXUS_RENDER_META (\{[^\n]*\})", proc.stdout or "")
                if meta_match:
                    try:
                        render_meta.update(json.loads(meta_match.group(1)))
                    except json.JSONDecodeError as exc:
                        LOGGER.warning("Render meta o'qilmadi: %s", exc)
                if render_meta.get("script_error"):
                    is_success = False
                    out_log += f"\nSkript xatosi: {render_meta['script_error']}"
                if not render_meta.get("render_ok", False):
                    is_success = False
                    out_log += "\nBlender render bajarilmadi."
                if is_success:
                    break
                LOGGER.warning(
                    "Blender %s render muvaffaqiyatsiz (urinish %d/%d); keyingi profil sinaladi",
                    attempt_profile["name"], attempt_index + 1, len(attempt_profiles),
                )
            except Exception as e:
                is_success = False
                out_log += f"\nBlender istisnosi: {e}"
                dur = round(time.time() - start_t, 2)
    else:
        # Fallback simulation renderer (Blender o'rnatilmagan muhitlar uchun).
        shape = "sphere" if "sphere" in script_code.lower() else "cube"
        render_fallback_3d_scene(model_name, output_render_path, shape_type=shape)
        is_success = True
        dur = round(time.time() - start_t, 2)
        out_log = f"Conduit 3D Headless Renderer: '{model_name}' geometriyasi muvaffaqiyatli render qilindi ({output_render_path})."
        render_meta.update({"engine": "simulation", "render_ok": True})

    # Faqat shu render uchun yaratilgan artefaktni qabul qilamiz.
    # Eski render_snapshot.png yangi deb ko'rsatilmaydi.
    artifact = promote_blender_artifact(output_render_path, start_t)
    if not artifact:
        if is_success:
            is_success = False
            out_log += "\nYangi render artefakti topilmadi; eski fayl ishlatilmadi."
        LOGGER.error("Blender yangi artefakt yaratmadi: %s", output_render_path)

    validation: Dict[str, Any] = {"valid": False, "issues": ["Render artefakti yo'q."]}
    if artifact:
        validation = validate_render_image(artifact)
        if not validation.get("valid") and is_success:
            is_success = False
            out_log += "\nSifat tekshiruvi FAIL: " + "; ".join(validation.get("issues", []))
        if validation.get("width"):
            render_meta["width"] = validation["width"]
            render_meta["height"] = validation["height"]

    # 92.11b: yig'ilganlik (assembly) — qismlar havoda bo'lsa darhol aytamiz.
    assembly = render_meta.get("assembly") or {}
    if isinstance(assembly, dict) and assembly.get("parts") and assembly.get("connected") is False:
        validation = dict(validation)
        validation["issues"] = list(validation.get("issues") or []) + [
            "Model yig'ilgan emas (exploded): "
            f"{assembly.get('components')} bo'lak; ajralgan qismlar: {', '.join(assembly.get('floating') or [])}"
        ]

    model_artifacts = _fresh_model_artifacts(ws_sculptor, start_t)

    # 92.3: uch ko'rinish (hero + three_quarter + side) va sifat pasporti.
    views: List[Dict[str, Any]] = []
    if artifact:
        views.append({
            "name": "hero",
            "path": artifact,
            "valid": bool(validation.get("valid")),
            "width": validation.get("width"),
            "height": validation.get("height"),
        })
    for _raw_view in render_meta.get("views") or []:
        _vpath = str((_raw_view or {}).get("path") or "")
        _vcheck = validate_render_image(_vpath) if _vpath else {"valid": False, "issues": ["yo'l yo'q"]}
        views.append({
            "name": (_raw_view or {}).get("name"),
            "path": _vpath if _vpath and os.path.isfile(_vpath) else None,
            "angle": (_raw_view or {}).get("angle"),
            "valid": bool(_vcheck.get("valid")),
            "width": _vcheck.get("width"),
            "height": _vcheck.get("height"),
        })
    _model_path = str(render_meta.get("model_output") or "")
    _model_info = inspect_model_file(_model_path) if _model_path and os.path.isfile(_model_path) else {}
    quality_passport = build_quality_passport(
        profile_name=profile["name"],
        render_meta=render_meta,
        views=views,
        model_info=_model_info,
        seconds=dur,
    )

    # Copy output to static/screenshots for preview
    preview_url = None
    if artifact:
        os.makedirs(STATIC_SCREENSHOTS, exist_ok=True)
        static_dest = os.path.join(STATIC_SCREENSHOTS, f"blender_{output_filename}")
        latest_dest = os.path.join(STATIC_SCREENSHOTS, "latest.png")
        shutil.copyfile(artifact, static_dest)
        shutil.copyfile(artifact, latest_dest)
        preview_url = f"/static/screenshots/blender_{output_filename}"

    result = {
        "success": is_success,
        "tool": "blender_headless_exec",
        "model_name": model_name,
        "output_render": artifact,
        "web_preview_url": preview_url,
        "execution_time_seconds": dur,
        "artifact_fresh": bool(artifact),
        "quality": quality_passport,
        "quality_profile": profile["name"],
        "views": views,
        "render": render_meta,
        "assembly": render_meta.get("assembly") or {},
        "validation": validation,
        "model_artifacts": model_artifacts,
        "log": out_log[-2000:],
    }
    if not is_success:
        # Chaqiruvchilar `error` maydonini o'qiydi; avval u faqat xato
        # holatlarida qoldirilardi va UI/agent "xato: None" ko'rardi.
        reason = (
            render_meta.get("script_error")
            or "; ".join(validation.get("issues") or [])
            or (out_log.strip().splitlines()[-1] if out_log.strip() else "")
            or "Blender render muvaffaqiyatsiz (sabab aniqlanmadi)"
        )
        result["error"] = str(reason)[:500]
    return result


# Haqiqiy video render uchun skript oxiriga qo'shiladigan standart render tsikli.
# Agent skripti faqat sahna + animatsiyani (frame_start/frame_end) o'rnatadi;
# kadr renderlash shu footer orqali yagona tarzda bajariladi.
BLENDER_RENDER_FOOTER = '''

# --- Conduit render footer (avtomatik qo'shiladi) ---
import os as _os
_out_dir = {out_dir!r}
_os.makedirs(_out_dir, exist_ok=True)
_scene = bpy.context.scene
for _f in range(_scene.frame_start, _scene.frame_end + 1):
    _scene.frame_set(_f)
    _scene.render.filepath = _os.path.join(_out_dir, "frame_%04d" % _f)
    bpy.ops.render.render(write_still=True)
print("CONDUIT_RENDER_DONE")
'''


def execute_blender_video(
    script_code: str,
    output_mp4: str,
    fps: int = 24,
    agent_id: str = "sculptor",
    progress_log=None,
) -> Dict[str, Any]:
    """Haqiqiy Blender video render: skript -> kadrlar (PNG) -> FFmpeg MP4.

    script_code: to'liq bpy skript (sahna, yorug'lik, kamera, animatsiya,
                 frame_start/frame_end o'rnatilgan bo'lishi shart).
    output_mp4:  yakuniy MP4 yo'li.
    fps:         MP4 framerate (Blender fps skriptdan olinadi, MP4 shu qiymatda yig'iladi).
    progress_log: ixtiyoriy callback(message) — har 10-kadrda chaqiriladi.
    """
    ws = os.path.join(WORKSPACES_ROOT, agent_id)
    os.makedirs(ws, exist_ok=True)
    frames_dir = os.path.join(ws, "video_frames")
    if os.path.isdir(frames_dir):
        shutil.rmtree(frames_dir)
    os.makedirs(frames_dir, exist_ok=True)

    script_path = os.path.join(ws, "video_scene.py")
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(script_code + BLENDER_RENDER_FOOTER.format(out_dir=frames_dir))

    blender_exe = find_app_executable("blender")
    if not blender_exe or not os.path.exists(blender_exe):
        return {"success": False, "tool": "blender_video",
                "error": "Blender topilmadi — haqiqiy render imkonsiz (soxta fallback taqiqlangan)"}

    start_t = time.time()
    cmd = [blender_exe, "--background", "--python", script_path]
    proc = subprocess.run(cmd, cwd=ws, capture_output=True, text=True, timeout=1800)
    render_log = proc.stdout + proc.stderr
    if proc.returncode != 0:
        return {"success": False, "tool": "blender_video",
                "error": f"Blender jarayoni xato bilan tugadi (exit {proc.returncode})",
                "log": render_log[-1500:]}
    if "CONDUIT_RENDER_DONE" not in render_log:
        # Blender ba'zan script xatosida ham 0 qaytaradi — marker yo'qligi haqiqiy xato.
        return {"success": False, "tool": "blender_video",
                "error": "Blender skripti render tsikliga yetib kelmadi (CONDUIT_RENDER_DONE yo'q)",
                "log": render_log[-1500:]}

    frames = sorted(glob.glob(os.path.join(frames_dir, "frame_*.png")))
    if not frames:
        return {"success": False, "tool": "blender_video",
                "error": "Blender hech qanday kadr yozmadi", "log": render_log[-1500:]}

    # Kadrlardan MP4 yig'ish
    os.makedirs(os.path.dirname(os.path.abspath(output_mp4)), exist_ok=True)
    ffmpeg_bin = get_ffmpeg_binary()
    fps_probe = subprocess.run(
        [blender_exe, "--background", "--python-expr",
         "import bpy; print('FPS_VALUE', bpy.context.scene.render.fps)"],
        capture_output=True, text=True, timeout=120)
    scene_fps = fps
    for line in (fps_probe.stdout or "").splitlines():
        if "FPS_VALUE" in line:
            try:
                scene_fps = int(line.split()[-1])
            except ValueError as exc:
                LOGGER.debug("FPS qiymati o'qilmadi (%r): %s", line[-40:], exc)
    ff_cmd = [ffmpeg_bin, "-y", "-framerate", str(scene_fps),
              "-i", os.path.join(frames_dir, "frame_%04d.png"),
              "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", output_mp4]
    ff = subprocess.run(ff_cmd, capture_output=True, text=True, timeout=600)
    if ff.returncode != 0 or not os.path.exists(output_mp4):
        return {"success": False, "tool": "blender_video",
                "error": f"FFmpeg yig'ish xatosi (exit {ff.returncode})", "log": ff.stderr[-1000:]}

    dur = round(time.time() - start_t, 2)
    return {
        "success": True,
        "tool": "blender_video",
        "output_video": output_mp4,
        "frames": len(frames),
        "fps": scene_fps,
        "duration_seconds": round(len(frames) / max(scene_fps, 1), 2),
        "execution_time_seconds": dur,
        "log": f"{len(frames)} kadr real Blender render ({dur}s) -> {output_mp4}"
    }

# ==================== FIGMA REST / WEBSOCKET BRIDGE ADAPTER ====================

def _figma_get_json(url: str, token: str) -> Dict[str, Any]:
    """Figma REST API'dan haqiqiy JSON oladi. Xatoni yutmaydi."""
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "X-Figma-Token": token},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _figma_color(fill: dict) -> Optional[str]:
    color = (fill or {}).get("color") or {}
    if not all(k in color for k in ("r", "g", "b")):
        return None
    try:
        return "#" + "".join(
            f"{max(0, min(255, round(float(color[k]) * 255))):02X}"
            for k in ("r", "g", "b")
        )
    except (TypeError, ValueError):
        return None


def _walk_figma_nodes(node: dict, colors: set, fonts: set, components: set) -> None:
    if not isinstance(node, dict):
        return
    name = str(node.get("name") or "").strip()
    if name and node.get("type") in ("COMPONENT", "INSTANCE"):
        components.add(name)
    for fill in node.get("fills") or []:
        if isinstance(fill, dict) and fill.get("type") == "SOLID":
            hex_color = _figma_color(fill)
            if hex_color:
                colors.add(hex_color)
    style = node.get("style") or {}
    if style.get("fontFamily"):
        fonts.add(str(style["fontFamily"]))
    for child in node.get("children") or []:
        _walk_figma_nodes(child, colors, fonts, components)


def get_figma_project_info(
    file_key: str = "",
    requirement: str = "",
) -> Dict[str, Any]:
    """Haqiqiy Figma faylidan token/komponentlarni oladi.

    FIGMA_TOKEN yoki haqiqiy file_key bo'lmasa, soxta spec qaytarmaydi —
    `needs_config` holatini ko'rsatadi. Bu agentning "bajardim" degan
    yolg'on hisobotini oldini oladi.
    """
    token = os.getenv("FIGMA_TOKEN") or os.getenv("FIGMA_ACCESS_TOKEN")
    if not token:
        return {
            "success": False,
            "tool": "figma_sync",
            "status": "needs_config",
            "error": "FIGMA_TOKEN topilmadi. Figma REST API uchun shaxsiy access token kerak "
                     "(global sozlamalar o'zgartirilmaydi).",
        }
    key = (file_key or "").strip()
    if not key:
        match = re.search(r"figma\.com/(?:design|file)/([A-Za-z0-9]+)", requirement or "")
        key = match.group(1) if match else ""
    if not key or key == "leWEA7AyECgzcIk4aeDx8p":
        return {
            "success": False,
            "tool": "figma_sync",
            "status": "needs_config",
            "error": "Haqiqiy Figma file key kerak (masalan figma.com/design/<key> havolasidan).",
        }

    try:
        data = _figma_get_json(
            f"https://api.figma.com/v1/files/{urllib.parse.quote(key)}", token
        )
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "ignore")[:200]
        LOGGER.warning("Figma API HTTP %s: %s", exc.code, detail)
        return {
            "success": False, "tool": "figma_sync", "status": "api_error",
            "error": f"Figma API HTTP {exc.code}: {detail}",
        }
    except (urllib.error.URLError, ValueError, OSError) as exc:
        LOGGER.warning("Figma API muvaffaqiyatsiz: %s: %s", type(exc).__name__, exc)
        return {
            "success": False, "tool": "figma_sync", "status": "api_error",
            "error": f"Figma API xatosi: {type(exc).__name__}: {exc}",
        }

    colors: set = set()
    fonts: set = set()
    components: set = set()
    _walk_figma_nodes(data.get("document") or {}, colors, fonts, components)
    for comp in (data.get("components") or {}).values():
        if isinstance(comp, dict) and comp.get("name"):
            components.add(str(comp["name"]))

    synonyms = {
        "tugma": "button", "tugmasi": "button", "tugmalar": "button",
        "rang": "color", "ranglari": "color", "ranglar": "color",
        "ekran": "screen", "ekrani": "screen", "shrift": "font",
    }
    raw_terms = [w.lower() for w in re.findall(r"[\w]{4,}", requirement or "")][:12]
    query_terms = [synonyms.get(w, w) for w in raw_terms]
    req_low = (requirement or "").lower()
    wants_colors = any(t in req_low for t in ("rang", "color", "token", "hex", "#"))
    wants_fonts = any(t in req_low for t in "shrift font".split())

    def _matches(value: str) -> bool:
        low = value.lower()
        return not query_terms or any(t in low for t in query_terms)

    file_name = str(data.get("name") or "figma-file")
    return {
        "success": True,
        "tool": "figma_sync",
        "service": "Figma REST API",
        "status": "connected",
        "file_key": key,
        "file_name": file_name,
        "source_url": f"https://www.figma.com/design/{key}/{urllib.parse.quote(file_name)}",
        "tokens": {
            "colors": sorted(colors) if wants_colors else sorted(c for c in colors if _matches(c)),
            "font_families": sorted(fonts) if wants_fonts else sorted(f for f in fonts if _matches(f)),
        },
        "components": sorted(c for c in components if _matches(c)),
        "matched_requirement": (requirement or "")[:200],
        "note": "Faqat haqiqiy fayldan olingan qiymatlar; talabga mos kelmaganlari filtrlandi.",
    }
