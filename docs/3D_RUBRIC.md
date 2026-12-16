# 3D model yaratish mezoni (rubric, 10 mezon)

Har mezon 1 ball. Ball faqat **o'lchangan dalil** bilan beriladi (buyruq/test natijasi).
Holat: 2026-12-16 (89-bo'lim yakuni).

| # | Mezon | O'lchov (buyruq / test) | Dalil | Holat |
|---|---|---|---|---|
| 1 | Determinstik primitivlar (7 tur) GLB yozadi | `pytest backend/tests/test_model_gen.py -q` | 9 passed | [x] |
| 2 | Rasm -> 3D (AI) GPU'da ishlaydi, triangles > 1000 | `ai3d/generate.py --backend wsl --image ... --out ...` | 84 160 uchburchak, 1 684 192 B, 61.06s (GTX 1080 Ti, WSL2); `test_ai3d_wsl_gpu.py` 1 passed | [x] |
| 3 | Mesh validatsiyasi (triangles/bbox/NaN) va buzuqni rad etish | `pytest backend/tests/test_mesh_qc.py -q` | 9 passed; `test_model_create_qc.py` 2 passed | [x] |
| 4 | LOD: kamida 2 daraja (to'liq + yengil) | `postprocess.py --lod 0.5 --lod 0.2` | 0.5 -> 42 080 uchburchak (842 572 B); 0.2 -> 16 830 (337 568 B); 2.7s | [x] |
| 5 | Material/vertex-color GLB'da saqlanadi | `mesh_qc.inspect()` -> `has_material`, `colored_primitives` | `colored_primitives=1`, `has_material=true`; postprocess `material="vertex"`, `watertight=true` | [x] |
| 6 | Kutubxona integratsiyasi: `/api/models` + yuklab olish | `GET /api/models`, `GET /api/models/file?path=sculptor/chair.glb` | 200 (84 160 tris, 1 684 192 B), fayl 200 `model/gltf-binary`, traversal -> 400 | [x] |
| 7 | Saytga embed: `data-model` va statik 200 | `site_builder.write_site(..., model_path=chair.glb)` + statik server | `assets/models/chair.glb` nusxalandi, `data-model="assets/models/..."` HTML'da, statik 200 (glTF magic) | [x] |
| 8 | Blender (bpy) yo'li ishlaydi: 1 ta render | `execute_blender_headless` smoke | Blender 5.2, `BLENDER_EEVEE`, 1920 px, `validation.valid=true`; `test_blender_headless_execution` passed | [x] |
| 9 | Diagnostika va hujjat: `--status`, `docs/AI_3D_LOKAL.md` | `generate.py --status` | `any_present=true`, `triposr.present=true, via=wsl`, GPU qatori ko'rinadi | [x] |
| 10 | Testlar + CI: to'liq pytest yashil, CI 6/6 | `pytest backend/tests -q`, `gh run view` | TEST.md oxirgi yozuvi (to'liq to'plam + CI) | [x] |

Joriy ball: **10/10**.

Qayta o'lchash (arzon):

```
python backend/ai3d/generate.py --status
AI3D_GPU_TEST=1 AI3D_GPU_IMAGE=<rasm> pytest backend/tests/test_ai3d_wsl_gpu.py -q
pytest backend/tests/test_model_gen.py backend/tests/test_mesh_qc.py backend/tests/test_wsl_bridge.py -q
```

LOD (AI venvda, trimesh bor):

```
wsl -- ~/ai3d-venv/bin/python backend/ai3d/postprocess.py --in m.glb --out clean.glb \
    --lod 0.5 --lod-out m.half.glb --lod 0.2 --lod-out m.low.glb
```
