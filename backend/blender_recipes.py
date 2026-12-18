"""Deterministik 3D retseptlar (92.11b).

Nega: sculptor yo'li har safar LLM (big-pickle) ga ishonadi — 2 urinish x ~300s,
natija baribir "exploded" chiqdi (E2E-1 task_35ea2fc4, vizual 5.0/7, sabab:
agent `primitive_cube_add(size=1)` dan keyin `obj.scale = size/2` yozgan).
Eng ko'p so'raladigan subyektlar uchun tayyor, yig'ilgan bpy retsepti bor:
LLM'siz, tez, deterministik (bir xil matn -> bir xil geometriya).

Ishlatish (sculptor/CLI):
    python tools.py blender_headless_exec "recipe:stul" stul final
    python tools.py blender_headless_exec "recipe:stol" stol final

Har retsept `RECIPES` da sof ma'lumot sifatida yozilgan; bpy skript shu
ma'lumotdan generatsiya qilinadi (qo'lda yozilgan ikki nusxa yo'q). Yig'ilganlik
`blender_standards.parts_boxes_from_recipe` + `assembly_report` bilan testda
tekshiriladi — barcha qismlar AABB bo'yicha bitta bo'lak bo'lishi shart.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

#: Retseptlar. `parts`: (nom, (w, d, h) TO'LIQ o'lcham m, (cx, cy, cz) markaz m, material kaliti).
RECIPES: Dict[str, Dict[str, Any]] = {
    "chair": {
        "aliases": ("stul", "stulcha", "chair", "kreslo"),
        "materials": {
            "wood": {"name": "Stul_Yogoch", "color": (0.42, 0.27, 0.14), "rough": 0.45,
                     "metallic": 0.0, "noise": 7.0, "bump": 0.18},
            "fabric": {"name": "Stul_Mato", "color": (0.16, 0.22, 0.30), "rough": 0.88,
                       "metallic": 0.0, "noise": 20.0, "bump": 0.35},
            "metal": {"name": "Stul_Metal", "color": (0.35, 0.36, 0.38), "rough": 0.28,
                      "metallic": 1.0, "noise": 0.0, "bump": 0.0},
        },
        # Stul ~0.46 x 0.52 x 0.90 m. O'rindiq usti 0.465, yostiq usti 0.50.
        "parts": [
            ("OldOyoq_L", (0.04, 0.04, 0.42), (-0.19, -0.21, 0.21), "wood"),
            ("OldOyoq_R", (0.04, 0.04, 0.42), (0.19, -0.21, 0.21), "wood"),
            ("OrqaUstun_L", (0.04, 0.04, 0.90), (-0.19, 0.21, 0.45), "wood"),
            ("OrqaUstun_R", (0.04, 0.04, 0.90), (0.19, 0.21, 0.45), "wood"),
            ("Orindiq", (0.46, 0.46, 0.045), (0.0, 0.0, 0.4425), "wood"),
            ("OrindiqYostiq", (0.42, 0.42, 0.035), (0.0, 0.0, 0.4825), "fabric"),
            ("Progon_Old", (0.34, 0.03, 0.055), (0.0, -0.21, 0.3925), "wood"),
            ("Progon_Orqa", (0.34, 0.03, 0.055), (0.0, 0.21, 0.3925), "wood"),
            ("Progon_Yon_L", (0.03, 0.38, 0.055), (-0.19, 0.0, 0.3925), "wood"),
            ("Progon_Yon_R", (0.03, 0.38, 0.055), (0.19, 0.0, 0.3925), "wood"),
            ("SuyanchiqTaxta_1", (0.34, 0.025, 0.07), (0.0, 0.21, 0.62), "wood"),
            ("SuyanchiqTaxta_2", (0.34, 0.025, 0.07), (0.0, 0.21, 0.72), "wood"),
            ("SuyanchiqTaxta_3", (0.34, 0.025, 0.07), (0.0, 0.21, 0.82), "wood"),
            ("SuyanchiqTepa", (0.42, 0.045, 0.035), (0.0, 0.21, 0.8825), "wood"),
            ("Bogich_Yon_L", (0.02, 0.38, 0.02), (-0.19, 0.0, 0.12), "metal"),
            ("Bogich_Yon_R", (0.02, 0.38, 0.02), (0.19, 0.0, 0.12), "metal"),
            ("Bogich_Orqa", (0.34, 0.02, 0.02), (0.0, 0.21, 0.16), "metal"),
        ],
    },
    "table": {
        "aliases": ("stol", "stolcha", "table", "yozuv stoli", "ovqat stoli"),
        "materials": {
            "oak": {"name": "Stol_Yogoch", "color": (0.36, 0.23, 0.13), "rough": 0.4,
                    "metallic": 0.0, "noise": 6.0, "bump": 0.16},
            "metal": {"name": "Stol_Metal", "color": (0.12, 0.12, 0.13), "rough": 0.32,
                      "metallic": 1.0, "noise": 0.0, "bump": 0.0},
            "fabric": {"name": "Stol_Yozuvchi", "color": (0.55, 0.50, 0.42), "rough": 0.9,
                       "metallic": 0.0, "noise": 16.0, "bump": 0.25},
        },
        # Stol 1.60 x 0.80 x 0.75 m + yozuvchi (runner) usti 0.757.
        "parts": [
            ("StolUsti", (1.60, 0.80, 0.05), (0.0, 0.0, 0.725), "oak"),
            ("Oyoq_OldL", (0.07, 0.07, 0.72), (-0.70, -0.32, 0.36), "metal"),
            ("Oyoq_OldR", (0.07, 0.07, 0.72), (0.70, -0.32, 0.36), "metal"),
            ("Oyoq_OrqaL", (0.07, 0.07, 0.72), (-0.70, 0.32, 0.36), "metal"),
            ("Oyoq_OrqaR", (0.07, 0.07, 0.72), (0.70, 0.32, 0.36), "metal"),
            ("Progon_Old", (1.33, 0.03, 0.08), (0.0, -0.32, 0.66), "metal"),
            ("Progon_Orqa", (1.33, 0.03, 0.08), (0.0, 0.32, 0.66), "metal"),
            ("Progon_Yon_L", (0.03, 0.57, 0.08), (-0.70, 0.0, 0.66), "metal"),
            ("Progon_Yon_R", (0.03, 0.57, 0.08), (0.70, 0.0, 0.66), "metal"),
            ("Tokcha", (1.33, 0.57, 0.025), (0.0, 0.0, 0.28), "oak"),
            ("Yozuvchi", (0.42, 0.82, 0.007), (0.0, 0.0, 0.7535), "fabric"),
        ],
    },
}

_HELPERS = '''# Nexus retsepti — deterministik, yig'ilgan geometriya (bpy)
import bpy


def _mat(name, color, rough=0.5, metallic=0.0, noise=0.0, bump=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if noise > 0:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise
        tex.inputs["Detail"].default_value = 4.0
        nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = (color[0] * 0.72, color[1] * 0.72, color[2] * 0.72, 1.0)
        ramp.color_ramp.elements[1].position = 0.65
        ramp.color_ramp.elements[1].color = (
            min(1.0, color[0] * 1.18), min(1.0, color[1] * 1.18), min(1.0, color[2] * 1.18), 1.0,
        )
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        if bump > 0:
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = bump
            bmp.inputs["Distance"].default_value = 0.002
            nt.links.new(tex.outputs["Fac"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _box(name, size, center, mat):
    """size = TO'LIQ o'lcham (w, d, h) metrda.

    `primitive_cube_add(size=1)` kubining qirrasi 1 m -> `obj.scale = size`
    (size/2 EMAS! size/2 qilsa qism yarim bo'lib, hamma narsa ajralib qoladi).
    """
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj


def build():
'''


def build_source(key: str) -> str:
    """Retsept kalitidan to'liq bpy skriptini yasaydi."""
    recipe = RECIPES[key]
    lines: List[str] = [_HELPERS.rstrip("\n")]
    for var, spec in recipe["materials"].items():
        lines.append(
            '    %s = _mat("%s", %r, rough=%r, metallic=%r, noise=%r, bump=%r)'
            % (var, spec["name"], tuple(spec["color"]), spec["rough"], spec["metallic"],
               spec["noise"], spec["bump"])
        )
    lines.append("")
    for name, size, center, mat_key in recipe["parts"]:
        lines.append("    _box(%r, %r, %r, %s)" % (name, tuple(size), tuple(center), mat_key))
    lines.append("")
    lines.append("")
    lines.append("build()")
    return "\n".join(lines) + "\n"


def find_recipe(text: str) -> Optional[str]:
    """Matndan retsept kalitini topadi (masalan '3D stul yarat' -> 'chair')."""
    low = (text or "").lower()
    for key, recipe in RECIPES.items():
        for alias in recipe["aliases"]:
            if alias in low:
                return key
    return None


def is_recipe_code(code: str) -> Optional[str]:
    """`recipe:stul` ko'rinishidagi kodni retsept kalitiga aylantiradi."""
    text = (code or "").strip().lower()
    if not text.startswith("recipe:"):
        return None
    name = text.split(":", 1)[1].strip()
    if name in RECIPES:
        return name
    return find_recipe(name)


def recipe_summary() -> Dict[str, Dict[str, Any]]:
    """Retseptlar ro'yxati (sculptor prompti va UI uchun qisqa ma'lumot)."""
    return {
        key: {
            "parts": len(recipe["parts"]),
            "materials": len(recipe["materials"]),
            "aliases": list(recipe["aliases"]),
        }
        for key, recipe in RECIPES.items()
    }
