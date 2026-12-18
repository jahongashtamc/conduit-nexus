# NEXUS (Conduit) — Sifat mezonlari va o'lchov buyruqlari

Bu hujjat «sifat» so'zini o'lchanadigan narsaga aylantiradi: har bir mezon uchun
buyruq, kutilgan natija va joriy holat (oxirgi o'lchov sanasi bilan).

## 1. Mezonlar (quality gates)

| # | Mezon | Chegara | O'lchov |
|---|---|---|---|
| G1 | Backend testlari | 0 failed | `pytest backend/tests -q` |
| G2 | Frontend | lint 0 xato, tsc 0 xato, build OK | `npm run lint`, `npx tsc --noEmit`, `npm run build` |
| G3 | Muhit | `doctor` 0 FAIL | `python conduit.py doctor` |
| G4 | Dalil darvozasi | har agent haqiqiy artefakt topshiradi | `evidence_gate.finalize_task` |
| G5 | Vizual tanqid | `score >= 7` (`CONDUIT_VISUAL_MIN_SCORE`) | `visual_review.review(image, brief)` |
| G6 | Dizayn mockup | `mockup.html` > 50 KB, 12 ustun, placeholder yo'q, PNG 1600x1000 | `design_studio.build_mockup` |
| G7 | Sayt | mahalliy shrift, `fonts.googleapis=0`, `overflow=0`, `halfEmpty=0`, kontrast >= 4.5, foto takrori 0 | `site_quality`, `tools.measure_site_layout` |
| G8 | 3D | 3 ko'rinish (>= 1280 px, bo'sh emas) + `quality` pasporti | `app_adapter.execute_blender_headless`, `test_render_views.py` |
| G9 | Routing | sayt/dizayn -> designer, 3D -> sculptor, primitiv -> inst_blender | `manager_router.route_task` |
| G10 | Token hisobi | opencode `step_finish` haqiqiy token/cost -> `resource_ledger` | `cli_runner.extract_token_usage`, `test_token_usage_accounting.py` |
| G11 | Jim xato yo'q | ishlab chiqarish kodida `except: pass` yo'q | `test_no_silent_except.py` |
| G12 | Gate | `gate.py check` OK, `gate.py verify` OK | deep-plan gate |
| G13 | Referens dizayn | rasm -> ekran/palitra/sarlavha; kontrast tuzatiladi (ink!=bg, surface!=bg, muted>=4.5) | `design_studio.describe_reference`, `build_from_reference`, `_fix_palette_contrast` |
| G14 | Model xatosi -> zaxira | kvota / provider blocked / 429 -> zaxira model zanjiri | `cli_runner.check_model_error` |
| G15 | 3D retsept + assembly | `recipe:stul`/`recipe:stol` deterministik; `assembly.connected == true` (components 1); exploded -> validation issue | `blender_recipes`, `blender_standards.assembly_report`, wrapper `nexus_assembly_check` |

## 2. O'lchov buyruqlari

### G1 — to'liq backend testlari (GPU'siz)

```bash
.venv/Scripts/python.exe -m pytest backend/tests -q --deselect \
  backend/tests/test_blender_standards.py::test_blender_smoke_cube_gets_bevel_subsurf_smooth \
  --deselect backend/tests/test_blender_standards.py::test_blender_smoke_agent_floor_is_replaced_by_studio_floor \
  --deselect backend/tests/test_bpy_studio_recipe.py::test_blender_studio_smoke_cycles_cpu \
  --deselect backend/tests/test_render_views.py::test_execute_blender_headless_smoke_makes_three_views
```

Deselect qilingan 4 test Blender'ni ishga tushiradi (GPU/og'ir) — ular CI'da va
Blender mavjud muhitda yashil. GPU'siz muhitda qolgan hamma test CPU'da yurishi shart.

### G2 — frontend

```bash
cd frontend && npm run lint && npx tsc --noEmit && npm run build
```

### G3 — muhit

```bash
.venv/Scripts/python.exe conduit.py doctor
```

### G4 — dalil darvozasi (designer misoli)

```python
import evidence_gate
evidence_gate.finalize_task(task_id, "PASS", evidence, goal, "workspaces/designer")
# -> {"status": "PASS"|"NEEDS_INSPECTION"|"FAIL", "evidence": "...", "report": {...}}
```

Designer qoidalari: sayt vazifasi (`sayt`/`landing` so'zi) -> `index.html` (tashqi CSS
mumkin); dizayn vazifasi -> `mockup.html` (inline CSS, 12 ustunli grid, placeholder
matnsiz). Dalil `evidence/<task_id>/` ga nusxalanadi (`report.json`, `artifacts`).

### G5 — vizual tanqid

```bash
# opencode CLI orqali vision model (standart: opencode/nemotron-3.5-super-vl-free)
.venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'backend'); import visual_review; print(visual_review.review('workspaces/designer/mockup.png','login sahifa'))"
```

### G6 — dizayn mockup

```python
import design_studio
res = design_studio.build_mockup("login sahifa dizayni", "out_dir")
# res: screen, brand, palette, tokens, html_path, png_path, render_ok, bytes, placeholders, grid_columns
assert res["render_ok"] and res["placeholders"] == [] and res["grid_columns"] == 12
```

### G7 — sayt sifati

```python
import site_builder, site_store
res = site_store.generate_site("menga kafe uchun sayt yarat, menyu bilan", None, "designer", True)
q = res["quality"]
# q["fonts"]: files/faces/preload/external; q["contrast"]: past kontrastlar;
# q["halfEmpty"]; q["images"]: photos/duplicates/unique; q["warnings"]
```

### G8 — 3D render (Cycles CPU, GPU'siz)

```bash
NEXUS_BLENDER_QUALITY=final NEXUS_BLENDER_SAMPLES=16 NEXUS_BLENDER_MIN_DIMENSION=1280 bash -c \
  '.venv/Scripts/python.exe -m pytest backend/tests/test_render_views.py -q -k "not smoke"'
```

`preview` profili EEVEE (GPU) — GPU'siz muhitda `final` (Cycles CPU) ishlatiladi.

### G9 / G10 — routing va token hisobi

```bash
.venv/Scripts/python.exe -m pytest backend/tests/test_routing_quality.py backend/tests/test_token_usage_accounting.py -q
```

### G12 — gate

```bash
.venv/Scripts/python.exe "$LOCALAPPDATA/hermes/skills/claude-code-imports/deep-plan/scripts/gate.py" check
.venv/Scripts/python.exe "$LOCALAPPDATA/hermes/skills/claude-code-imports/deep-plan/scripts/gate.py" verify
```

### G13 — referens dizayn (rasm -> HTML mockup)

Operator dizayn rasmini tashlasa: rasm vision model bilan o'qiladi (ekran, brend,
sarlavha, ranglar) va shu palitradan HTML/CSS mockup quriladi.

```python
import design_studio
out = design_studio.build_from_reference(
    r"path/to/reference.png", "login sahifa dizayni", out_dir="out", render=True,
)
# out: ok, screen, brand, palette, reference, reference_error, html_path, png_path, render_ok
assert out["ok"] and out["render_ok"] and out["placeholders"] == []
```

- `describe_reference(image, goal)` — `opencode run --file <rasm> --agent plan --model <vision>`
  (standart `opencode/nemotron-3.5-super-vl-free`), JSON sxema: `screen, brand, headline,
  colors{background,surface,accent,accent2,ink,muted}`. Xato bo'lsa `{"error": ...}` qaytadi
  (istisno ko'tarmaydi).
- `palette_from_reference` + `_fix_palette_contrast` — vision ranglari ziddiyatli bo'lsa
  (jonli sinovda bg va ink ikkalasi `#111111` chiqdi) WCAG kontrast bo'yicha tuzatadi:
  ink bg dan >= 0.30 lum farq, `muted` >= 4.5:1, `accent` fonga yaqin bo'lsa ohang saqlanib
  oqartiriladi/qoraytiriladi, `surface` == bg bo'lsa 6% oq aralashma; `_ink_on` — kontrasti
  yuqori (oq/to'q) matn rangini tanlaydi.
- `tools.tool_figma_sync` matndagi rasm yo'lini (`_find_reference_image`: abs/nisbiy yo'l,
  vazifa papkasi, agent papkasi, `_inputs`) topadi va `reference_image`/`reference` ni qaytaradi.
- Testlar: `backend/tests/test_design_reference.py` (14 test, stub runner bilan; CLI chaqirilmaydi).

### G15 — 3D retsept va yig'ilganlik (assembly)

```bash
# LLM'siz tayyor retsept: stul (17 qism, 3 material) yoki stol (11 qism)
python tools.py blender_headless_exec "recipe:stul" stul final
```

```python
import blender_recipes, blender_standards
src = blender_recipes.build_source("chair")          # bpy skript (deterministik)
boxes = blender_standards.parts_boxes_from_recipe([(n, s, c) for n, s, c, _m in blender_recipes.RECIPES["chair"]["parts"]])
assert blender_standards.assembly_report(boxes)["connected"] is True
```

- Wrapper har renderdan keyin `nexus_assembly_check()` ni yuritadi: har MESH qismning
  dunyo AABB si bo'yicha union-find, 2 sm tolerantlik. `components > 1` -> exploded:
  `assembly.floating` da ajralgan qismlar nomi, `validation.issues` da xabar.
- `QUALITY_CONTRACT`: qismlar yaxlit yig'ilgan bo'lishi shart; `obj.scale = (w, d, h)`
  (`primitive_cube_add(size=1)` qirrasi 1 m; `size/2` EMAS).
- Jonli o'lchov (2026-12-18): retsept stul 49.6s (Cycles CPU 16 sample, 3 ko'rinish
  1920x1080), 29 376 uchburchak, 17 qism, 3 material, assembly components 1,
  vizual tanqid 8.0/7 accept. Eski LLM skripti: components 17 -> exploded.
- Testlar: `backend/tests/test_blender_recipes.py` (11 test).

### G14 — model xatosi -> zaxira model

```python
from engine import cli_runner
assert cli_runner.check_model_error("[opencode xato] Provider blocked the response")
assert cli_runner.check_model_error("Error: Free usage limit reached")
```

`provider blocked the response` (opencode JSON `error` hodisasi) tanilmasa E2E-2 vazifasi
artefaktlari bilan BLOCKED bo'lib qolardi (`CLI xato kodi 1`). Endi model xatosi ->
`config/engine.json` dagi zaxira model zanjiri.

## 3. Oxirgi o'lchov (2026-12-18)

| Mezon | Natija |
|---|---|
| G1 | 1145 passed, 2 skipped, 0 failed (GPU'siz; 402.49s) |
| G2 | lint 0 xato, tsc 0 xato, build OK (route `/`, 275 kB first load) |
| G3 | doctor 0 FAIL (WARN — ixtiyoriy CLI/tokenlar) |
| G4 | designer sayt (index.html) va mockup (mockup.html) — PASS; placeholder rad |
| G5 | E2E-2 designer 8.0/7, E2E-3 designer 9.0/7 (accept); E2E-1 sculptor 5.0/7 (revise -> NEEDS_INSPECTION, model skripti xatosi) |
| G6 | E2E-3 task_98b79b94: mockup.html 107.8 KB, render 1600x1000, vizual 9.0/7; 4 ekran 1600x1000, placeholder 0, vizual 8.4–8.5 |
| G7 | E2E-2 kafe sayti: PASS, render.png 1 180 239 B (1440x4393), index.html 9 734 B, vizual 8.0/7 |
| G8 | E2E-1 sculptor: 3 ko'rinish 1920x1080 + model.glb 1.13 MB; vizual 5.0/7 (revise) -> NEEDS_INSPECTION |
| G9 | `test_routing_quality.py` 31 test yashil |
| G10 | opencode `step_finish` -> `resource_ledger` (16 test) |
| G11 | `test_no_silent_except.py` yashil |
| G12 | check OK, verify OK |
| G13 | `test_design_reference.py` 14 passed; jonli: `describe_reference` 4 ekran; `build_from_reference` 1600x1000 PNG `render_ok` |
| G14 | `test_model_quota_fallback.py` 5 passed; E2E-2 3-urinish `provider blocked` dan keyin PASS |
| G15 | retsept stul: 49.6s, 17 qism, 3 material, 29 376 tri, assembly 1 bo'lak, vizual 8.0/7; eski LLM skripti: 17 bo'lak (exploded) aniqlandi |
