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

#: Minimal yersalishi (grounding): eng past qismning z koordinatasi 0.0 dan
#: oshmaydigan cheklama (m). 0.5 sm = 0.005 m.
GROUNDING_TOLERANCE_M = 0.005

#: O'lcham chegaralari (m): qism 1 sm dan 2 m gacha bo'lishi kerak.
DIM_MIN_M = 0.005
DIM_MAX_M = 2.0

#: Uchburchak / vertex byudjeti (web-ready .glb uchun hero model).
TRIANGLE_BUDGET_MAX = 200000
VERTEX_BUDGET_MAX = 100000

#: PBR material tekshiruv: default gri (0.5, 0.5, 0.5) ga teng bo'lgan
#: Base Color "flat default" deb hisoblanadi.
PBR_DEFAULT_GREY = (0.5, 0.5, 0.5)
PBR_GREY_TOLERANCE = 0.01


# ---------------------------------------------------------------------------
# YANGI: qat'iy geometriya nazorati (blender_standards v2)
# ---------------------------------------------------------------------------

def grounding_report(boxes: list, tolerance: float = GROUNDING_TOLERANCE_M) -> dict:
    """AABB qutilaridan yersalish (grounding) hisoboti.

    Kamida bitta qismning eng past nuqtasi (min_z) 0.0 m dan `tolerance`
    oralig'ida bo'lishi kerak — model yerdan qilinmasin (floating).
    Qaytaradi: {"parts", "grounded_count", "floating", "is_grounded"}.
    """
    grounded = 0
    floating = []
    for name, lo, hi in boxes:
        min_z = lo[2]
        if abs(min_z - 0.0) <= tolerance:
            grounded += 1
        else:
            floating.append({"name": name, "min_z": round(min_z, 4)})
    return {
        "parts": len(boxes),
        "grounded_count": grounded,
        "floating": floating[:12],
        "is_grounded": grounded >= 1,
    }


def dimension_budget_report(boxes: list,
                            dim_min: float = DIM_MIN_M,
                            dim_max: float = DIM_MAX_M,
                            max_tris: int = TRIANGLE_BUDGET_MAX,
                            max_verts: int = VERTEX_BUDGET_MAX,
                            triangle_count: int = 0,
                            vertex_count: int = 0) -> dict:
    """O'lcham va triangle/vertex byudjet nazorati.

    Qaytaradi: {"parts", "oversized", "undersized", "triangle_count",
                "vertex_count", "within_budget", "all_dims_ok"}.
    """
    oversized = []
    undersized = []
    all_dims_ok = True
    for name, lo, hi in boxes:
        dims = tuple(hi[i] - lo[i] for i in range(3))
        for dim in dims:
            if dim > dim_max:
                oversized.append({"name": name, "dim": round(dim, 4)})
                all_dims_ok = False
            elif dim < dim_min - 1e-9:
                undersized.append({"name": name, "dim": round(dim, 4)})
                all_dims_ok = False
    within_budget = triangle_count <= max_tris and vertex_count <= max_verts
    return {
        "parts": len(boxes),
        "oversized": oversized[:12],
        "undersized": undersized[:12],
        "triangle_count": triangle_count,
        "vertex_count": vertex_count,
        "within_budget": within_budget,
        "all_dims_ok": all_dims_ok,
    }


def normal_uv_report(mesh) -> dict:
    """Bitta bpy mesh obyektiga normal va UV tekshiruvi.

    Qaytaradi: {"has_uv", "uv_layers", "smooth_consistent", "has_normals"}.
    """
    has_uv = len(mesh.uv_layers) > 0
    uv_layers = [uv.name for uv in mesh.uv_layers]
    # Normal consistency: barcha poligonlar smooth bo'lishi kerak (auto-smooth).
    polys = mesh.polygons
    smooth_all = all(p.use_smooth for p in polys) if len(polys) > 0 else False
    return {
        "has_uv": has_uv,
        "uv_layers": uv_layers,
        "smooth_consistent": smooth_all,
        "polygon_count": len(polys),
    }


def pbr_material_report(material) -> dict:
    """Bitta bpy material obyektiga PBR tekshiruvi.

    Agar material None bo'lsa yoki Principled BSDF yo'q bo'lsa yoki Base Color
    default gri (0.5, 0.5, 0.5) bo'lsa — PBR yo'q.
    Qaytaradi: {"has_principled_bsdf", "base_color", "is_default_grey",
                "roughness", "metallic", "pbr_ok"}.
    """
    if material is None:
        return {"has_principled_bsdf": False, "pbr_ok": False,
                "reason": "no_material"}
    if not material.use_nodes:
        return {"has_principled_bsdf": False, "pbr_ok": False,
                "reason": "no_nodes"}
    nt = material.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        return {"has_principled_bsdf": False, "pbr_ok": False,
                "reason": "no_principled_bsdf"}
    try:
        base_color = tuple(bsdf.inputs["Base Color"].default_value[:3])
        roughness = float(bsdf.inputs["Roughness"].default_value)
        metallic = float(bsdf.inputs["Metallic"].default_value)
    except Exception:
        base_color = (0.0, 0.0, 0.0)
        roughness = 0.0
        metallic = 0.0
    is_default_grey = all(abs(base_color[i] - PBR_DEFAULT_GREY[i])
                          <= PBR_GREY_TOLERANCE for i in range(3))
    pbr_ok = (not is_default_grey and roughness > 0.0)
    return {
        "has_principled_bsdf": True,
        "base_color": base_color,
        "is_default_grey": is_default_grey,
        "roughness": roughness,
        "metallic": metallic,
        "pbr_ok": pbr_ok,
    }


def full_quality_report(parts_data: dict) -> dict:
    """Butun model uchun to'liq sifat hisoboti.

    `parts_data` kalitlari:
      - boxes: ((name, (w,d,h), (cx,cy,cz))) ro'yxati (AABB)
      - assembly: nexus_assembly_check natijasi
      - triangles: int
      - vertices: int
      - materials: {name: material_obj} lug'ati
      - meshes: {name: mesh_obj} lug'ati

    Qaytaradi: butun hisobot JSON-ga saqlanishi uchun dict.
    """
    boxes = parts_data.get("boxes", [])
    assembly = parts_data.get("assembly", {})
    triangles = parts_data.get("triangles", 0)
    vertices = parts_data.get("vertices", 0)
    materials = parts_data.get("materials", {})
    meshes = parts_data.get("meshes", {})

    grounding = grounding_report(boxes)
    budget = dimension_budget_report(
        boxes, triangle_count=triangles, vertex_count=vertices)

    pbr_results = {}
    pbr_ok_all = True
    for mat_name, mat in materials.items():
        pbr_results[mat_name] = pbr_material_report(mat)
        if not pbr_results[mat_name].get("pbr_ok"):
            pbr_ok_all = False

    uv_results = {}
    uv_ok_all = True
    for mesh_name, mesh in meshes.items():
        uv_results[mesh_name] = normal_uv_report(mesh)
        if not uv_results[mesh_name].get("has_uv"):
            uv_ok_all = False

    overall_ok = (assembly.get("connected", False)
                  and grounding.get("is_grounded", False)
                  and budget.get("within_budget", False)
                  and budget.get("all_dims_ok", False)
                  and pbr_ok_all
                  and uv_ok_all)

    return {
        "assembly": assembly,
        "grounding": grounding,
        "budget": budget,
        "pbr": pbr_results,
        "pbr_all_ok": pbr_ok_all,
        "uv": uv_results,
        "uv_all_ok": uv_ok_all,
        "overall_ok": overall_ok,
        "checks_passed": sum([
            1 if assembly.get("connected") else 0,
            1 if grounding.get("is_grounded") else 0,
            1 if budget.get("within_budget") else 0,
            1 if budget.get("all_dims_ok") else 0,
            1 if pbr_ok_all else 0,
            1 if uv_ok_all else 0,
        ]),
        "checks_total": 6,
    }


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
