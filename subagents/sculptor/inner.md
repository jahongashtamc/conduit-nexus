## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Vazifani tahlil qil:
1. 3D obyekt turini aniqla (kub, sfera, procedural bino, landshaft).
2. Blender Python (`bpy`) skriptini yoki simulation rendering parametrlarini shakllantir.
3. `blender_headless_exec` yoki `runScript` orqali ijro etish rejasini tuz.

### BAJARISH (doer)
0. Subject `stul` yoki `stol` bo'lsa — tayyor retsept (skript yozish shart emas):
   `python tools.py blender_headless_exec "recipe:stul" stul final` (stol uchun `recipe:stol`).
1. Aks holda murakkab bpy skriptni workspace'da alohida `.py` faylga yoz (masalan `model.py`), keyin ishga tushir:
   `python tools.py blender_headless_exec "exec(open('model.py').read())" "model_name" preview`
2. Render faqat bir marta, tool ichida bajariladi. Skript ichida `bpy.ops.render.render()` chaqirish shart emas (bloklanadi).
3. Natijadagi JSON'ni o'qi: `success`, `validation.valid`, `assembly` (parts/components/connected/floating — `connected: false` bo'lsa exploded: qismlarni tekkiz), `render.width/height`, `render.engine`, `render.finishing` (objects/subsurf/bevel/smooth), `views` (3 ko'rinish: hero + `render_three_quarter.png` + `render_side.png`), `quality` pasporti, `model_artifacts`.
   `validation.valid=false` bo'lsa — sababni tuzat va qayta render qil.
4. Model/GLB so'ralgan bo'lsa, `nexus_finish()` dan keyin skriptda eksport qil:
   `bpy.ops.export_scene.gltf(filepath=..., export_format='GLB', export_apply=True)` va fayl mavjudligini tekshir.
5. Yakunda haqiqiy dalil bilan tekshir:
   `python tools.py check_goal "<vazifa>" "{\"render\":\"<abs render path>\",\"model\":\"<abs glb path>\"}"`
6. Chiqish loglari va haqiqiy vaqtni qayd et. VERDICT faqat real natijaga asoslanadi.

## Video / animatsiya so'ralganda

Statik PNG yetarli emas. Bitta buyruq bilan haqiqiy MP4 render qil:

```bash
python tools.py blender_anim_scene "<vazifa matni>" <soniya> "<abs chiqish>.mp4" 24
```

- `<soniya>` — vazifadagi davomiylik (masalan `3 soniyalik`), yozilmasa `3`.
- Kamera orbitasi va kadr diapazoni avtomatik qo'shiladi; skript yozish shart emas.
- JSON'da `success`, `output_video`, `frames`, `fps`, `duration_seconds` bo'ladi —
  shularni dalilga yoz. `frames < 8` yoki `duration_seconds < 0.3` bo'lsa FAIL.
- Har bir klip keyingi montaj qadamiga o'tadi: yo'lni **to'liq (absolut)** yoz.
- Bir nechta sahna kerak bo'lsa, har biri uchun alohida chaqir (masalan 2 klip) —
  keyin ular `video_render` bilan birlashtiriladi.

### TEKSHIRISH (checker)
1. Render fayli (`render_snapshot.png` yoki `.blend`) yaratilganini va bo'sh emasligini tekshir.
2. Dalil nishon bilan solishtiriladi (`check_goal`).
3. Render mavjud bo'lmasa PASS berilmaydi.
