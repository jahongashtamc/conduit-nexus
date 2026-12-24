"""Procedural PBR material kutubxonasi (92.2 shartnomasi bo'yicha).

Barcha materiallar Blender node editori orqali quriladi — tashqi tekstura
fayllari yo'q, fully procedural. glTF/GLB eksportida universal ishlaydi.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional, Tuple

LOGGER = logging.getLogger("nexus.pbr_materials")

#: bpy faqat Blender ichida mavjud. Test muhitida None bo'ladi.
try:
    import bpy  # noqa: E402 - Blender ichida ishlaydi
    HAS_BPY = True
except ImportError:
    bpy = None  # type: ignore
    HAS_BPY = False

#: PBR material presetlar. Har bir: name, base_color, roughness, metallic,
#: bump/noise parametrlari, va ixtiyoriy emissive.
PBR_MATERIALS: Dict[str, Dict[str, Any]] = {
    # ---- Metalllar ----
    "brushed_aluminum": {
        "name": "Mat_Aluminum_Brushed",
        "base_color": (0.72, 0.74, 0.76),
        "roughness": 0.35,
        "metallic": 0.9,
        "noise": 2.0,
        "bump": 0.04,
    },
    "polished_brass": {
        "name": "Mat_Brass_Polished",
        "base_color": (0.85, 0.68, 0.28),
        "roughness": 0.22,
        "metallic": 1.0,
        "noise": 1.0,
        "bump": 0.02,
    },
    "matte_steel": {
        "name": "Mat_Steel_Matte",
        "base_color": (0.42, 0.44, 0.46),
        "roughness": 0.55,
        "metallic": 0.85,
        "noise": 0.0,
        "bump": 0.0,
    },
    "dark_graphite": {
        "name": "Mat_Graphite_Dark",
        "base_color": (0.12, 0.12, 0.13),
        "roughness": 0.4,
        "metallic": 0.9,
        "noise": 3.0,
        "bump": 0.06,
    },
    # ---- Quruq materiallar ----
    "walnut_wood": {
        "name": "Mat_Walnut_Wood",
        "base_color": (0.36, 0.23, 0.13),
        "roughness": 0.45,
        "metallic": 0.0,
        "noise": 6.0,
        "bump": 0.16,
    },
    "oak_wood": {
        "name": "Mat_Oak_Wood",
        "base_color": (0.55, 0.38, 0.22),
        "roughness": 0.5,
        "metallic": 0.0,
        "noise": 5.0,
        "bump": 0.14,
    },
    "travertine": {
        "name": "Mat_Travertine",
        "base_color": (0.86, 0.82, 0.76),
        "roughness": 0.75,
        "metallic": 0.0,
        "noise": 8.0,
        "bump": 0.12,
    },
    "concrete_board": {
        "name": "Mat_Concrete_Board",
        "base_color": (0.42, 0.41, 0.39),
        "roughness": 0.85,
        "metallic": 0.0,
        "noise": 14.0,
        "bump": 0.22,
    },
    # ---- Shisha va mato ----
    "frosted_glass": {
        "name": "Mat_Glass_Frosted",
        "base_color": (0.85, 0.90, 0.92),
        "roughness": 0.35,
        "metallic": 0.0,
        "noise": 0.0,
        "bump": 0.0,
        "transmission": 0.85,
    },
    "clear_glass": {
        "name": "Mat_Glass_Clear",
        "base_color": (0.92, 0.95, 0.96),
        "roughness": 0.05,
        "metallic": 0.1,
        "noise": 0.0,
        "bump": 0.0,
        "transmission": 0.95,
    },
    "woven_linen": {
        "name": "Mat_Linen_Woven",
        "base_color": (0.78, 0.72, 0.62),
        "roughness": 0.92,
        "metallic": 0.0,
        "noise": 24.0,
        "bump": 0.3,
    },
    "velvet_fabric": {
        "name": "Mat_Velvet",
        "base_color": (0.16, 0.08, 0.12),
        "roughness": 0.95,
        "metallic": 0.0,
        "noise": 28.0,
        "bump": 0.35,
    },
    # ---- Keramika va plastik ----
    "matte_ceramic": {
        "name": "Mat_Ceramic_Matte",
        "base_color": (0.92, 0.90, 0.86),
        "roughness": 0.18,
        "metallic": 0.0,
        "noise": 0.0,
        "bump": 0.0,
    },
    "soft_touch_silicone": {
        "name": "Mat_Silicone_Soft",
        "base_color": (0.22, 0.22, 0.24),
        "roughness": 0.85,
        "metallic": 0.0,
        "noise": 10.0,
        "bump": 0.1,
    },
    # ---- Emissive yorug'lik ----
    "emissive_amber": {
        "name": "Mat_Emissive_Amber",
        "base_color": (1.0, 0.55, 0.12),
        "roughness": 0.2,
        "metallic": 0.0,
        "noise": 0.0,
        "bump": 0.0,
        "emissive": True,
        "emissive_strength": 8.0,
    },
    "emissive_cobalt": {
        "name": "Mat_Emissive_Cobalt",
        "base_color": (0.12, 0.45, 1.0),
        "roughness": 0.2,
        "metallic": 0.0,
        "noise": 0.0,
        "bump": 0.0,
        "emissive": True,
        "emissive_strength": 6.0,
    },
    "emissive_molten": {
        "name": "Mat_Emissive_Molten",
        "base_color": (1.0, 0.28, 0.0),
        "roughness": 0.2,
        "metallic": 0.0,
        "noise": 0.0,
        "bump": 0.0,
        "emissive": True,
        "emissive_strength": 12.0,
    },
    "emissive_emerald": {
        "name": "Mat_Emissive_Emerald",
        "base_color": (0.0, 0.8, 0.4),
        "roughness": 0.2,
        "metallic": 0.0,
        "noise": 0.0,
        "bump": 0.0,
        "emissive": True,
        "emissive_strength": 5.0,
    },
}

#: Default material agar kalit topilmasa.
DEFAULT_MATERIAL_KEY = "matte_steel"


def get_material_spec(key: str) -> Dict[str, Any]:
    """Material specni kalit bo'yicha qaytaradi, noto'g'ri kalitda default."""
    return PBR_MATERIALS.get(key, PBR_MATERIALS[DEFAULT_MATERIAL_KEY])


def list_materials() -> list:
    """Mavjud material kalitlarini ro'yxat qaytaradi."""
    return sorted(PBR_MATERIALS.keys())


def create_material(
    key: str,
    override_color: Optional[Tuple[float, float, float]] = None,
    override_roughness: Optional[float] = None,
    override_metallic: Optional[float] = None,
) -> Any:
    """bpy material obyektini qaytaradi (Procedural PBR, node-bazada).

    `key` — PBR_MATERIALS kaliti. `override_*` bilan qiymatlarni o'zgartirish
    mumkin. `transmission` va `emissive` qo'llab-quvvatlanadi.
    """
    import bpy

    spec = get_material_spec(key)
    mat = bpy.data.materials.new(spec["name"])
    mat.use_nodes = True
    nt = mat.node_tree

    # Eski nodelarni tozalaymiz (Principled BSDF ochiq holatda qoladi)
    nodes = nt.nodes
    links = nt.links

    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")

    # Base Color
    color = override_color or spec["base_color"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)

    # Roughness
    rough = override_roughness if override_roughness is not None else spec["roughness"]
    bsdf.inputs["Roughness"].default_value = rough

    # Metallic
    met = override_metallic if override_metallic is not None else spec["metallic"]
    bsdf.inputs["Metallic"].default_value = met

    # Noise + Bump (procedural tekstura)
    noise = spec.get("noise", 0.0)
    bump = spec.get("bump", 0.0)
    if noise > 0 or bump > 0:
        coord = nodes.new("ShaderNodeTexCoord")
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise
        tex.inputs["Detail"].default_value = 4.0
        links.new(coord.outputs["Object"], tex.inputs["Vector"])

        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = (
            color[0] * 0.72, color[1] * 0.72, color[2] * 0.72, 1.0,
        )
        ramp.color_ramp.elements[1].position = 0.65
        ramp.color_ramp.elements[1].color = (
            min(1.0, color[0] * 1.18),
            min(1.0, color[1] * 1.18),
            min(1.0, color[2] * 1.18),
            1.0,
        )
        links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        if bump > 0:
            bmp = nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = bump
            bmp.inputs["Distance"].default_value = 0.002
            links.new(tex.outputs["Fac"], bmp.inputs["Height"])
            links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    # Transmission (shisha uchun)
    transmission = spec.get("transmission", 0.0)
    if transmission > 0:
        try:
            bsdf.inputs["Transmission"].default_value = transmission
            bsdf.inputs["IOR"].default_value = 1.45
            bsdf.inputs["Alpha"].default_value = 1.0
            mat.blend_method = "BLEND"
            mat.use_backface_culling = True
        except Exception as exc:
            LOGGER.debug("PBR shisha sozlamasi o'tmadi: %s", exc)

    # Emissive (yorug'lik material uchun)
    emissive = spec.get("emissive", False)
    if emissive:
        strength = spec.get("emissive_strength", 5.0)
        try:
            bsdf.inputs["Emission Strength"].default_value = strength
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        except Exception as exc:
            LOGGER.debug("PBR emissive sozlamasi o'tmadi: %s", exc)

    return mat


def apply_material_to_obj(obj: Any, key: str) -> Any:
    """Mesh obyektga materialni biriktiradi (bpy obyekt)."""
    import bpy

    mat = create_material(key)
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    return mat
