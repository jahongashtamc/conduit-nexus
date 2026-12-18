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


def nexus_assembly_check(gap=0.02):
    """92.11b: qismlar yig'ilganini tekshiradi — exploded (ajralgan) qismlarni topadi.

    Har MESH qism (pol/backdrop mustasno) dunyo AABB si olinadi; ikki qism
    orasidagi bo'shliq `gap` (2 sm) dan kichik bo'lsa bog'langan sanaladi.
    components > 1 bo'lsa model yig'ilmagan — qismlar havoda/osilib turadi.
    Jonli sabab (E2E-1 task_35ea2fc4): agent `primitive_cube_add(size=1)` dan
    keyin `obj.scale = size/2` yozgan -> qismlar yarim o'lchamda qolgan.
    """
    import bpy as _b
    import mathutils as _mu

    skip_words = ("floor", "plane", "ground", "backdrop", "cyclorama", "nexusstudiofloor")
    boxes = []
    for obj in _b.context.scene.objects:
        if obj.type != "MESH" or obj.data is None or len(obj.data.polygons) == 0:
            continue
        if any(w in obj.name.lower() for w in skip_words):
            continue
        try:
            corners = [obj.matrix_world @ _mu.Vector(c) for c in obj.bound_box]
        except Exception:
            continue
        lo = tuple(min(c[i] for c in corners) for i in range(3))
        hi = tuple(max(c[i] for c in corners) for i in range(3))
        boxes.append((obj.name, lo, hi))
    n = len(boxes)
    if n <= 1:
        return {"parts": n, "components": n, "connected": True, "floating": []}
    parent = list(range(n))

    def _find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        lo_i, hi_i = boxes[i][1], boxes[i][2]
        for j in range(i + 1, n):
            lo_j, hi_j = boxes[j][1], boxes[j][2]
            if all(lo_i[k] - gap <= hi_j[k] and lo_j[k] - gap <= hi_i[k] for k in range(3)):
                ri, rj = _find(i), _find(j)
                if ri != rj:
                    parent[rj] = ri
    groups = {}
    for i in range(n):
        groups.setdefault(_find(i), []).append(i)
    biggest = max(groups.values(), key=len)
    floating = [boxes[i][0] for members in groups.values() if members is not biggest for i in members]
    return {"parts": n, "components": len(groups), "connected": len(groups) == 1, "floating": floating[:12]}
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
    "- Qismlar YAXLIT YIG'ILGAN (assembled) bo'lsin: har bir qism qo'shnisiga tegib turadi "
    "(oyoq o'rindiqqa, suyanchiq ustunlarga), ortiqcha bo'shliq yo'q — exploded (qismlar havoda) TAQIQLANADI.\n"
    "- O'lchamni to'g'ri ber: `primitive_cube_add(size=1)` qirrasi 1 m; `obj.scale = (w, d, h)` "
    "bilan TO'LIQ o'lcham beriladi (`size/2` EMAS — aks holda qism yarim bo'lib, hamma narsa ajralib "
    "qoladi). Tekshir: `obj.dimensions` taxminan (w, d, h) bo'lsin.\n"
    "- Tool javobidagi `views` (hero + render_three_quarter.png + render_side.png) va `quality` pasportini "
    "tekshir; VERDICT manifestda kamida 2 ta valid ko'rinishni `kind: \"render\"` bilan ko'rsat.\n"
)

#: Qismlar orasidagi ruxsat etilgan eng katta bo'shliq (m). Undan katta bo'lsa —
#: qism boshqasiga tegmaydi (floating).
ASSEMBLY_GAP_M = 0.02


def assembly_report(boxes: list, gap: float = ASSEMBLY_GAP_M) -> dict:
    """(nom, lo, hi) AABB qutilaridan yig'ilganlik hisoboti (sof Python, bpy'siz).

    `nexus_assembly_check` (wrapper ichida) bilan bir xil mantiq: bo'shliq
    `gap` dan kichik bo'lsa qismlar bog'langan sanaladi (union-find).
    Qaytaradi: {"parts", "components", "connected", "floating"}.
    """
    n = len(boxes)
    if n <= 1:
        return {"parts": n, "components": n, "connected": True, "floating": []}
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        lo_i, hi_i = boxes[i][1], boxes[i][2]
        for j in range(i + 1, n):
            lo_j, hi_j = boxes[j][1], boxes[j][2]
            if all(lo_i[k] - gap <= hi_j[k] and lo_j[k] - gap <= hi_i[k] for k in range(3)):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[rj] = ri
    groups: dict = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    biggest = max(groups.values(), key=len)
    floating = [boxes[i][0] for members in groups.values() if members is not biggest for i in members]
    return {"parts": n, "components": len(groups), "connected": len(groups) == 1, "floating": floating[:12]}


def parts_boxes_from_recipe(parts: list) -> list:
    """Retsept qismlaridan ((nom, (w, d, h), (cx, cy, cz))) AABB qutilarini yasaydi."""
    boxes = []
    for name, size, center in parts:
        lo = tuple(center[i] - size[i] / 2.0 for i in range(3))
        hi = tuple(center[i] + size[i] / 2.0 for i in range(3))
        boxes.append((name, lo, hi))
    return boxes
