"""Barcha retseptlarni Blender headless'da yig'ib, blender_standards tekshiradi."""
import bpy
import bmesh
import json
import math
import mathutils
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import blender_recipes
import blender_standards

RESULTS = {}
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static", "evidence", "3d_studio_v2", "phase_2")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def clear_scene():
    """Blender sahnavasini tozaydi (default kub, kamera, yorug'lik bilan)."""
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


def build_recipe_in_blender(key):
    """Retseptni Blender'da quradi, finishing + assembly tekshiradi."""
    recipe = blender_recipes.RECIPES[key]
    source = blender_recipes.build_source(key)

    # Execut qilamiz (build() funksiya ichida bpy buyruqlar bor)
    namespace = {"bpy": bpy, "math": math, "mathutils": mathutils}
    exec(source, namespace)
    build_fn = namespace.get("build")
    if build_fn:
        build_fn()

    # nexus_finish qo'llash
    finish_src = blender_standards.FINISHING_SOURCE
    ns = {"bpy": bpy, "math": math, "mathutils": mathutils}
    exec(finish_src, ns)
    finish_stats = ns["nexus_finish"]()

    # Assembly check (bpy ichidan)
    assembly_src = blender_standards.FINISHING_SOURCE.split("def nexus_assembly_check")[0]
    assembly_func_src = """
def nexus_assembly_check(gap=0.02):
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
"""
    ns2 = {"bpy": bpy, "math": math, "mathutils": mathutils}
    exec(assembly_func_src, ns2)
    assembly = ns2["nexus_assembly_check"]()

    # Grounding check (min_z within tolerance)
    boxes_data = []
    triangles = 0
    vertices = 0
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        if any(w in obj.name.lower() for w in ("floor", "plane", "ground", "backdrop", "cyclorama")):
            continue
        corners = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
        lo = tuple(min(c[i] for c in corners) for i in range(3))
        hi = tuple(max(c[i] for c in corners) for i in range(3))
        boxes_data.append((obj.name, lo, hi))
        triangles += sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
        vertices += len(obj.data.vertices)

    grounding = blender_standards.grounding_report(boxes_data)
    budget = blender_standards.dimension_budget_report(
        boxes_data, triangle_count=triangles, vertex_count=vertices)

    # Material check
    materials = {}
    for slot in bpy.context.scene.objects[0].material_slots if bpy.context.scene.objects else []:
        pass
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            for slot in obj.material_slots:
                if slot.material and slot.material.name not in materials:
                    materials[slot.material.name] = slot.material

    pbr_results = {}
    pbr_ok_all = True
    for mat_name, mat in materials.items():
        pr = blender_standards.pbr_material_report(mat)
        pbr_results[mat_name] = pr
        if not pr.get("pbr_ok"):
            pbr_ok_all = False

    # UV check
    uv_ok_all = True
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            if len(obj.data.uv_layers) == 0:
                uv_ok_all = False

    overall = (assembly["connected"] and grounding["is_grounded"]
               and budget["within_budget"] and budget["all_dims_ok"]
               and pbr_ok_all and uv_ok_all)

    # Export GLB
    glb_path = os.path.join(OUTPUT_DIR, f"{key}.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path, export_format="GLB", export_apply=True,
        export_yup=True, export_materials="EXPORT"
    )

    glb_size = os.path.getsize(glb_path) if os.path.exists(glb_path) else 0

    RESULTS[key] = {
        "recipe": key,
        "parts": len(recipe["parts"]),
        "materials": len(recipe["materials"]),
        "assembly": assembly,
        "grounding": grounding,
        "budget": budget,
        "pbr_all_ok": pbr_ok_all,
        "uv_ok_all": uv_ok_all,
        "overall_ok": overall,
        "glb_path": glb_path,
        "glb_bytes": glb_size,
        "triangles": triangles,
        "vertices": vertices,
        "finishing": finish_stats,
    }


def main():
    for key in sorted(blender_recipes.RECIPES.keys()):
        print(f"Processing {key}...", end=" ", flush=True)
        try:
            clear_scene()
            build_recipe_in_blender(key)
            r = RESULTS[key]
            status = "PASS" if r["overall_ok"] else "FAIL"
            print(f"{status} (assembly={r['assembly']['connected']}, "
                  f"grounded={r['grounding']['is_grounded']}, "
                  f"budget={r['budget']['within_budget']}, "
                  f"pbr={r['pbr_all_ok']}, uv={r['uv_ok_all']}, "
                  f"tris={r['triangles']}, glb={r['glb_bytes']}B)")
        except Exception as e:
            print(f"ERROR: {e}")
            RESULTS[key] = {"recipe": key, "error": str(e), "overall_ok": False}

    # Save report
    report_path = os.path.join(OUTPUT_DIR, "recipe_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS, f, ensure_ascii=False, indent=2)

    passed = sum(1 for r in RESULTS.values() if r.get("overall_ok"))
    total = len(RESULTS)
    print(f"\n{'=' * 50}")
    print(f"CHECKPOINT 2: {passed}/{total} recipes passed all standards")
    print(f"Report saved to: {report_path}")
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
