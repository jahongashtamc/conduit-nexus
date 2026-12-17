"""Blender geometriya sifati standarti (92.2).

Ikki narsa beradi:

- `FINISHING_SOURCE` — wrapper ichiga qo'shiladigan bpy kodi (`nexus_finish()`):
  har MESH obyektga Bevel + Subdivision Surface + silliq soyalash, masshtabni
  apply qilish. Pol/backdrop obyektlariga tegilmaydi. Idempotent: agent o'zi
  qo'shgan modifierlar qayta qo'shilmaydi.
- `QUALITY_CONTRACT` — agent promptiga qo'shiladigan qisqa shartnoma matni.

Nega kerak: LLM yozgan bpy skriptlari kub/silindr primitivlaridan iborat bo'lib,
qirralari qirqilgan ("burchakli") chiqardi — o'lchandi: stul 158 uchburchak,
`model_gen` 72 uchburchak, render havaskor.
"""
from __future__ import annotations

#: Subdivision darajasi. 2 — primitiv qismlardan 20 000+ uchburchak beradi
#: (stul 156 -> ~25 000) va qirralarni silliqlaydi.
SUBSURF_LEVELS = 2
SUBSURF_RENDER_LEVELS = 2
#: Bundan og'ir obyektga 1 daraja qo'yiladi — geometriya portlab ketmasin.
SUBSURF_HEAVY_TRIS = 6000
BEVEL_SEGMENTS = 2
BEVEL_WIDTH_FACTOR = 0.006
BEVEL_MIN_WIDTH = 0.001
BEVEL_MAX_WIDTH = 0.03
BEVEL_ANGLE_DEG = 30.0
SHARP_ANGLE_DEG = 40.0

FINISHING_SOURCE = r'''
def nexus_finish():
    """92.2: geometriya sifatini yagona standartga keltiradi (idempotent).

    Har MESH obyekt (pol/backdrop/fon bundan mustasno):
      - masshtab apply qilinadi (bevel/subsurf o'lchami to'g'ri bo'lsin);
      - Bevel (2 segment, 30 gradusdan o'tkir qirralarga, width = bbox diagonali * 0.006);
      - Subdivision Surface (levels 2, render 2; 6000+ uchburchakli obyektga 1);
      - silliq soyalash + 40 gradusdan o'tkir qirralar sharp (auto-smooth).
    Qaytaradi: objects, subsurf, bevel, smooth, triangles_base.
    """
    import bpy as _b
    import math as _m
    import mathutils as _mu

    stats = {"objects": 0, "subsurf": 0, "bevel": 0, "smooth": 0, "triangles_base": 0}
    skip_words = ("floor", "plane", "ground", "backdrop", "cyclorama", "nexusstudiofloor")
    for obj in list(_b.context.scene.objects):
        if obj.type != "MESH":
            continue
        if any(w in obj.name.lower() for w in skip_words):
            continue
        me = obj.data
        if me is None or len(me.polygons) == 0:
            continue
        stats["objects"] += 1
        base_tris = sum(max(0, len(p.vertices) - 2) for p in me.polygons)
        stats["triangles_base"] += base_tris
        try:
            if any(abs(s - 1.0) > 1e-6 for s in obj.scale):
                _b.context.view_layer.objects.active = obj
                for o in _b.context.selected_objects:
                    o.select_set(False)
                obj.select_set(True)
                _b.ops.object.transform_apply(location=False, rotation=False, scale=True)
        except Exception:
            pass
        diag = 1.0
        try:
            cs = [obj.matrix_world @ _mu.Vector(c) for c in obj.bound_box]
            diag = max((a - b).length for a in cs for b in cs) or 1.0
        except Exception:
            pass
        existing = [mod.type for mod in obj.modifiers]
        if "BEVEL" not in existing:
            try:
                mod = obj.modifiers.new(name="NexusBevel", type="BEVEL")
                mod.width = min(0.03, max(0.001, diag * 0.006))
                mod.segments = 2
                mod.limit_method = "ANGLE"
                mod.angle_limit = _m.radians(30.0)
                try:
                    mod.harden_normals = True
                except Exception:
                    pass
            except Exception:
                pass
        existing = [mod.type for mod in obj.modifiers]
        if "SUBSURF" not in existing:
            try:
                mod = obj.modifiers.new(name="NexusSubsurf", type="SUBSURF")
                lvl = 2 if base_tris <= 6000 else 1
                mod.levels = lvl
                mod.render_levels = lvl
            except Exception:
                pass
        try:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            try:
                me.set_sharp_from_angle(angle=_m.radians(40.0))
            except Exception:
                pass
            stats["smooth"] += 1
        except Exception:
            pass
        mods = [mod.type for mod in obj.modifiers]
        if "SUBSURF" in mods:
            stats["subsurf"] += 1
        if "BEVEL" in mods:
            stats["bevel"] += 1
    return stats
'''

QUALITY_CONTRACT = (
    "3D sifat shartnomasi (majburiy, 92.2):\n"
    "- Har model kamida 8 nomlangan qismdan (obyekt) iborat bo'lsin; kub/silindr bilan cheklanma.\n"
    "- Kamida 3 xil material: Principled BSDF + procedural tekstura (yog'och uchun Noise/Wave, "
    "mato uchun Noise + Bump, metall uchun Metallic=1, Roughness past).\n"
    "- O'lchamlar real dunyodagidek (metr): stul ~0.45x0.45x0.90, stol ~1.5x0.8x0.75.\n"
    "- Yorug'lik, kamera, fon, HDRI, AgX, render engine va resolution'ni WRAPPER beradi — "
    "ularni skriptda yozma, `scene.render.engine` yoki `bl_rna` bilan engine aniqlamang, "
    "faqat geometriya (obyekt, material) qur.\n"
    "- Eksportdan oldin `nexus_finish()` ni chaqir (Bevel+Subsurf+smooth qo'shadi) va "
    "`bpy.ops.export_scene.gltf(filepath=..., export_format='GLB', export_apply=True)` yoz.\n"
    "- Qismlar bir-biridan ajralib turishi kerak (intersects emas): oyoq ustki taxtaga tegib turadi.\n"
    "- Tool javobidagi `views` (hero + render_three_quarter.png + render_side.png) va `quality` pasportini "
    "tekshir; VERDICT manifestda kamida 2 ta valid ko'rinishni `kind: \"render\"` bilan ko'rsat.\n"
)
