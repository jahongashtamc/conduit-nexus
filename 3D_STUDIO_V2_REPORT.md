# 3D_STUDIO_V2_REPORT

Conduit 3D Modeling, PBR Assets & Visual Media Pipeline — Hour 6 Final Report
Repository: C:\Users\Kapitan\Documents\Проект по умолчанию\conduit
Branch: feat/3d-model-studio-v2

---

## Yangilangan fayllar (14 ta)

| Fayl | O'zgarish |
|------|-----------|
| backend/blender_standards.py | +204 qator — grounding, dimension budget, normal/UV, PBR material tekshiruvlari, JSON quality report |
| backend/blender_recipes.py | +254 qator — headphones, perfume_bottle retseptlari + 7 bpy geometriya yordamchisi |
| backend/assets/scene3d_three.js | +101 qator — orbit drag, __conduitSwapVariant API, avto-framing |
| .deep-plan/PROGRESS.md | +8 qator |
| .deep-plan/REJA.md | +46 qator |
| .deep-plan/MIYALAR.md | +27 qator |
| .deep-plan/SKANER.md | +22 qator |
| .deep-plan/DEBUG.md | +2 qator |
| .deep-plan/.tasdiq | +2 qator |
| .github/workflows/ci.yml | +1 qator |
| backend/tests/test_ui_navigation_guard.py | +24 qator |
| docs/APP_COMPLETENESS.md | +6 qator |
| frontend/src/components/ChatPanel.tsx | +145 qator |
| frontend/src/components/TaskComposer.tsx | +21 qator |

### Yangi fayllar (8 ta)

| Fayl | Tavg'i |
|------|--------|
| backend/pbr_materials.py | 20 ta procedural PBR material (metall, quruq, shisha, mato, keramika, emissive) |
| backend/studio_lighting.py | 3 studio yorug'lik preset (studio_clean, editorial_warm, dark_showcase) + 4-view contact sheet render |
| backend/render_turntable.py | 360° turntable video (Blender + ffmpeg, .mp4 + .webm + frame_sheet) |
| backend/tests/test_blender_standards_v2.py | 15 ta unit test |
| backend/tests/test_pbr_lighting.py | 9 ta unit test |
| backend/verify_all_recipes.py | Barcha 11 retseptni Blender headless'da tekshirish skripti |
| backend/verify_contact_sheets.py | 5 model uchun 4-view contact sheet tekshiruvi |

---

## Checkpoint Natijalari

### Checkpoint 1: Blender Standards (14 ta test)

Barcha testlar o'tdi: grounding, dimension budget, normal/UV, PBR material, full quality report.

### Checkpoint 2: 11/11 Retsept Sifatida O'tdi

Barcha retseptlar Blender headless'da yig'ilib tekshirildi. Barcha .glb fayllar 1.1 MB dan kam.

### Checkpoint 3: 5 Model, 4-View Contact Sheet

pc_case, perfume_bottle, minimal_villa_mass, sleek_speaker, chair — barcha model uchun hero_3_4, front, side, closeup renderlari + contact_sheet.png.

### Checkpoint 4: Turntable Video

turntable.mp4 (34 KB, H.264), turntable.webm (73 KB, VP9), ikkala ham 1280×720, 3 soniya, 4 MB dan kam.

---

## Yangi API

- `window.__conduitSwapVariant(canvas, variantKey)` — 'silver', 'obsidian', 'champagne', 'default'
- `window.__conduitFit(camera, radius, margin)` — avto-framing
- Orbit drag control (PointerEvent)

---

## Test Natijalari

| Test | O'tdi | Yieldi |
|------|-------|--------|
| test_blender_recipes.py | 11 | 0 |
| test_blender_standards.py | 14 | 0 |
| test_blender_standards_v2.py | 15 | 0 |
| test_pbr_lighting.py | 9 | 0 |
| To'liq backend | 1088 | 10 (oldindan mavjud) |

0 regressiya.

---

## Qolgan Cheklovlar

1. Blender embedded Pythonda PIL yo'q — contact sheet sistemi Python'dan alohida qilindi.
2. Openverse API rate-limit (10/kun) — site_images.py cheklangan.
3. render_turntable.py — Blender yo'l muammosi tufayli to'liq sinab ko'rilmagan.

---

## Hour 6 Integration — blender_turntable tooli (sculptor / inst_blender)

- `backend/tools.py`: yangi `blender_turntable` tool (alias `turntable`) — `render_turntable.py` ni Blender headless'da ishga tushiradi, `frames` env `CONDUIT_TURNTABLE_FRAMES` orqali (8..360, standart 60).
- `subagents/sculptor/role.md` va `subagents/inst_blender/role.md`: allowlist'ga `blender_turntable` qo'shildi.
- Tuzatishlar: WebM uchun `-pix_fmt yuv420p` (libvpx-vp9 `Invalid argument` xatosi yo'qoldi); frame sheet Blender Python'ida PIL bo'lmasa backend PIL bilan yasaladi.
- E2E: `chair.glb` → `evidence/turntable_e2e/` (60 kadr, MP4 97,609 B) va `evidence/turntable_e2e_v2/` (24 kadr, MP4 32,074 B + WebM 2,260 B + frame_sheet.png, 94.3 s).
- Testlar: `backend/tests/test_turntable_tool.py` (4 test) + `test_tool_coverage` — 13 passed.
