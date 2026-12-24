"""PBR material + studio lighting contact sheet tekshiruvi (Hour 3 Checkpoint 3)."""
import bpy
import json
import math
import mathutils
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import blender_recipes
import blender_standards
import pbr_materials
import studio_lighting

RESULTS = {}
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static", "evidence", "3d_studio_v2", "phase_3")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 5 diverst model: PC case, perfume bottle, villa, speaker, chair
TEST_MODELS = ["pc_case", "perfume_bottle", "minimal_villa_mass", "sleek_speaker", "chair"]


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


def build_and_render_model(key: str):
    """Modelni quradi, PBR material qo'shadi, 4-view contact sheet render qiladi."""
    recipe = blender_recipes.RECIPES[key]
    source = blender_recipes.build_source(key)

    namespace = {"bpy": bpy, "math": math, "mathutils": mathutils}
    exec(source, namespace)
    build_fn = namespace.get("build")
    if build_fn:
        build_fn()

    # nexus_finish
    finish_src = blender_standards.FINISHING_SOURCE
    ns = {"bpy": bpy, "math": math, "mathutils": mathutils}
    exec(finish_src, ns)
    ns["nexus_finish"]()

    # Materiallarni pbr_materials dan qayta biriktiramiz
    # Har bir mesh obyektga uning material kaliti bo'yicha PBR material qo'shamiz
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        # Material nomidan kalitni topishga harakat qilamiz
        # (recipe material nomlarini PBR kalitlariga moslaymiz)
        material_key = None
        for slot in obj.material_slots:
            if slot.material:
                mat_name = slot.material.name.lower()
                # Qaysi PBR kalit mos keladi?
                for pbr_key, pbr_spec in pbr_materials.PBR_MATERIALS.items():
                    if pbr_spec["name"].lower() in mat_name or mat_name in pbr_spec["name"].lower():
                        material_key = pbr_key
                        break
                if material_key:
                    break
        if material_key:
            pbr_materials.apply_material_to_obj(obj, material_key)

    # 4-view render (har bir view alohida)
    model_dir = os.path.join(OUTPUT_DIR, key)
    os.makedirs(model_dir, exist_ok=True)

    views = {}
    for view_key in ("hero_3_4", "front", "side", "closeup"):
        out = os.path.join(model_dir, f"render_{view_key}.png")
        views[view_key] = studio_lighting.render_view(
            view_key, out, "studio_clean", studio_lighting.RENDER_PRESETS["preview"]
        )

    # GLB eksport
    glb_path = os.path.join(model_dir, f"{key}.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path, export_format="GLB", export_apply=True,
        export_yup=True, export_materials="EXPORT"
    )

    RESULTS[key] = {
        "recipe": key,
        "views": views,
        "glb_path": glb_path,
        "glb_bytes": os.path.getsize(glb_path) if os.path.exists(glb_path) else 0,
    }


def main():
    all_ok = True
    for key in TEST_MODELS:
        print(f"Processing {key}...", end=" ", flush=True)
        try:
            clear_scene()
            build_and_render_model(key)
            r = RESULTS[key]
            view_count = sum(1 for v in r["views"].values() if v.get("exists", False))
            print(f"OK ({view_count}/4 views rendered, glb={r['glb_bytes']}B)")
        except Exception as e:
            import traceback
            print(f"ERROR: {e}")
            traceback.print_exc()
            RESULTS[key] = {"error": str(e), "ok": False, "traceback": traceback.format_exc()}
            all_ok = False

    # Contact sheetlarni yaratish (Blenderdan keyin, PIL bilan)
    print("\nCreating contact sheets...")
    try:
        from PIL import Image  # noqa: PLC0415
        for key in TEST_MODELS:
            model_dir = os.path.join(OUTPUT_DIR, key)
            images = []
            for vk in ("hero_3_4", "front", "side", "closeup"):
                p = os.path.join(model_dir, f"render_{vk}.png")
                if os.path.isfile(p):
                    images.append((vk, Image.open(p)))
            if len(images) >= 2:
                w, h = images[0][1].size
                sheet = Image.new("RGB", (w * 2, h * 2), (20, 20, 24))
                positions = [(0, 0), (w, 0), (0, h), (w, h)]
                for (_, img), pos in zip(images, positions):
                    sheet.paste(img, pos)
                sheet_path = os.path.join(model_dir, "contact_sheet.png")
                sheet.save(sheet_path, "PNG", optimize=True)
                if key in RESULTS:
                    RESULTS[key]["contact_sheet"] = {
                        "path": sheet_path,
                        "bytes": os.path.getsize(sheet_path),
                    }
                print(f"  Contact sheet: {sheet_path} ({os.path.getsize(sheet_path)}B)")
    except ImportError:
        print("WARNING: PIL not available for contact sheets")

    report_path = os.path.join(OUTPUT_DIR, "contact_sheet_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS, f, ensure_ascii=False, indent=2)

    passed = sum(1 for r in RESULTS.values()
                 if all(v.get("exists", False) for v in r.get("views", {}).values()))
    total = len(RESULTS)
    print(f"\n{'=' * 50}")
    print(f"CHECKPOINT 3: {passed}/{total} models have contact sheets")
    print(f"Report saved to: {report_path}")
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
