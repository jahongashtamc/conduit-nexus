# Conduit Studio — Professional Creative Suite Integration Rejasi

**Versiya:** 1.0  
**Mavzu:** After Effects, DaVinci Resolve, Premiere Pro, Maya, Photoshop vositalarini subagent-instrument sifatida ulash  
**Reja turi:** Kattaroq, bosqich-bosqich, texnik

---

## 1. Maqsad

Ilovalarning o‘zini-butunini o‘rnatmasdan, ularning ish ishlashiga kerakli vositalarini (keyframe/easing, mask, cut, LUT, rig, qatlam, retouch) Conduit Studio ichidagi **subagent-instrumentlar** sifatida qo‘shish. Foydalanuvchi ilovani o‘z-o‘zini o‘rnatsa, uni real app orqali boshqaradi; o‘rnatsa, ochiq fallback (Blender, FFmpeg, PIL) orqali xuddi shu interfeysda natija beradi.

Butunlay ilova o‘rnatilmaydi. Faqat kerakli chizma vositalari instrument sifatida ulanadi.

---

## 2. Tashkiliy usul (Instrument emas, ilova emas)

Har bir creative app uchun quyidagi qavatlar quriladi:

| Qavat | Fayl | Vazifa |
|---|---|---|
| Adapter | `tools/adapters/<nom>_adapter.py` | App bilan aloqa yoki fallback jarayonini boshqaradi |
| Tool funksiya | `backend/tools.py` ichida `tool_<nom>` | Subagent chaqiradi |
| Skill | `skills/<nom>/SKILL.md` | Agent uchun qo‘llanma va sxema |
| Role | `subagents/<subagent>/role.md` | “Ruxsat etilgan toollar” ro‘yxatiga kiritiladi |
| Registry | `tools/registry.json` | `assigned_subagent` ko‘rsatiladi, `inspector_passed: true` |
| Token | Engine tokeni (`config/api_token`) | Subagent oladi, alohida token yaratilmaydi |

---

## 3. Harita (App → Subagent → Tool → Fallback)

| Ilova | Subagent | Tool (canonical nom) | Asosiy vaziyat | Fallback (ilsa yo‘q bo‘lsa) |
|---|---|---|---|---|
| After Effects | Animator | `ae_motion` | Keyframe, easing, mask, kinetic matn, composite | `anim_render` + FFmpeg |
| DaVinci Resolve | Editor | `resolve_timeline` | Cut list, timeline assemble, LUT, color grade, export | `video_render` + FFmpeg |
| Premiere Pro | Editor | `premiere_cut` | Cut, transition, speed ramp, XML interchange | `video_render` + FFmpeg |
| Autodesk Maya | Sculptor / Animator | `maya_rig` / `maya_anim` | Rig, hierarchy, FBX/GLB export, animatsiya retargeting | Blender headless + GLB |
| Photoshop | Painter | `ps_image_edit` | Qatlam, maska, retouch, adjustment, PSD export | PIL/Pillow + PNG |

---

## 4. Bosqichlar

### Bosqich 0. Diagnostika va inventarizatsiya
- `apps.json` holatini tekshir (After Effects, DaVinci, Premiere, Maya — “not installed”, Photoshop — tekshirilishi kerak).
- Mavjud adapterlarni audit qiling (`resolve_timeline_automator_adapter.py` → `editor`).
- `tools/registry.json` sxemasini kengaytir (`creative_suite` kategoriya).
- **Natija:** `.deep-plan/CREATIVE_SUITE_DIAG.md` — qaysi app qayerda o‘rnatilgan, qaysi COM/API yo‘l mavjud.

### Bosqich 1. Asos: Universal Creative Tool Interface (UCTI)
- Barcha creative tool uchun bitta input/output sxemasi: `project`, `clips/inputs`, `output_file`, `resolution`, `fps`, `format`, `evidence`.
- `backend/tools.py` ga `tool_creative_base` skeletoni.
- Adapter shabloni: `detect_app()`, `run_script()`, `fallback_run()`, `emit_evidence()`.
- **Natija:** UCTI shabloni + 2 ta pilot tool (AE, Photoshop).

### Bosqich 2. After Effects → Animator (`ae_motion`)
- JSX/ExtendScript orqali keyframe, easing, mask, kinetic matn animatsiyasi.
- Kompozitsiya export, render queue avtomatiklashtirish.
- Fallback: `anim_render` (FFmpeg/GIF) + `blender_anim_scene`.
- **Natija:** `tools/adapters/ae_motion_adapter.py`, `tool_ae_motion`, `skills/ae_motion/SKILL.md`, `subagents/animator/role.md` yangilanishi, `registry.json` yozuvi.

### Bosqich 3. DaVinci Resolve → Editor (`resolve_timeline`)
- Mavjud `resolve_timeline_automator_adapter.py` ni to‘ldirish: `assemble_timeline`, `export_render`, `apply_lut`.
- `color_grade` tool: LUT, color wheel, node graph avtomatiklash.
- **Natija:** `tool_resolve_timeline`, `tool_color_grade`, `subagents/editor/role.md` yangilanishi.

### Bosqich 4. Premiere Pro → Editor (`premiere_cut`)
- ExtendScript/CEP orqali cut, transition, speed ramp.
- XML/AAF interchange qurilishi.
- **Natija:** `tools/adapters/premiere_cut_adapter.py`, `tool_premiere_cut`.

### Bosqich 5. Maya → Sculptor/Animator (`maya_rig`, `maya_anim`)
- Maya.cmds yoki PyMel orqali rig, hierarchy, blend shapes.
- FBX/GLB export → Conduit 3D pipeline (`site_3d.py`, `model_gen.py`).
- Fallback: Blender headless + GLB.
- **Natija:** `tools/adapters/maya_*_adapter.py`, `tool_maya_rig`, `tool_maya_anim`, `subagents/sculptor/role.md` va `subagents/animator/role.md` yangilanishi.

### Bosqich 6. Photoshop → Painter (`ps_image_edit`)
- Qatlam, maska, retouch, adjustment layers, PSD export.
- Fallback: PIL/Pillow + PNG/JPEG.
- **Natija:** `tools/adapters/ps_image_edit_adapter.py`, `tool_ps_image_edit`, `subagents/painter/role.md` yangilanishi.

### Bosqich 7. Token va auth model
- Subagent `CONDUIT_API_TOKEN` ni `config/api_token` dan oladi.
- Har bir creative tool chaqiruvi engine tokenidan foydalanadi.
- Alohida Adobe/Autodesk ID token talanmaydi (foydalanuvchi o‘z ilovasiga login qiladi).
- **Natija:** `config/engine_state.json` da `creative_token_borrowed: true` belgisi.

### Bosqich 8. Dalil tekshiruvi va Inspector audit
- Har bir tool natijasida real fayl/URL/log (`check_goal` bilan).
- `inspector` subagent har bir creative toolni audit qiladi (`verdict: PASS/FAIL`).
- Soxta “bajarildi” rad etiladi.
- **Natija:** `tests/test_creative_suite.py`, `evidence/creative_suite/` papkasi.

### Bosqich 9. Hujjatlar va rollout
- `docs/CREATIVE_SUITE_REJA.md` — shu reja.
- `CONDUIT_TOLIQ_TUSHUNTIRISH.md` — bo‘lim 4.7 qo‘shiladi.
- `APP_COMPLETENESS.md` — creative suite qabul mezonlari.
- `README.md` — barcha 17 subagent + creative tools ro‘yxati.

---

## 5. Texnik shablon (har bir tool uchun)

```
tools/adapters/<nom>_adapter.py:
  - detect_app() -> bool
  - run(payload) -> dict {status, output_path, evidence, app_used: "real"|"fallback"}
  - self_test() -> bool

backend/tools.py:
  - tool_<nom>(**kwargs) -> dict

skills/<nom>/SKILL.md:
  - Description, input schema, example, evidence standard

subagents/<subagent>/role.md:
  - "Ruxsat etilgan toollar" ga `tool_<nom>` qo‘shiladi

tools/registry.json:
  - assigned_subagent, inspector_passed, status: "active"

tests/test_<nom>.py:
  - real executable yoki fallback ishlashini tekshiradi
```

---

## 6. Qabul mezonlari (Definition of Done)

1. Har bir creative tool uchun real adapter mavjud.
2. `tools/registry.json` ga yozilgan, `inspector_passed: true`.
3. Subagent `role.md` da ruxsat etilgan toollar ro‘yxatida.
4. Kamida 1 ta real test (fallback yoki real app) o‘tgan.
5. `check_goal` orqali evidenceni tekshiradi, `verdict: PASS`.
6. `docs/CREATIVE_SUITE_REJA.md` yangilangan.

---

## 7. Risklar

| Risk | Minimallashtirish |
|---|---|
| Ilova o‘rnatilmagan | Fallback (Blender/FFmpeg/PIL) ishlashi shart |
| Adobe COM API yo‘q | ExtendScript fayl yuborish, subprocess orqali |
| Litsenziya | Faqat foydalanuvchi o‘z ilovasi, Conduit litsenziya sot olmaydi |
| Token kopbaligi | Engine tokenidan foydalanish, alohida token yo‘q |

---

## 8. Keyingi qadam

Agar **Bosqich 0 (diagnostika)**dan boshlaymizmi? Unda `apps.json`, `tools/registry.json`, `backend/manager_router.py` ni chuqur tekshirib, `.deep-plan/CREATIVE_SUITE_DIAG.md` tuzaman.

---

## 9. Bajarilish holati (2026-12-22)

| Bosqich | Holat | Natija |
|---|---|---|
| 0. Diagnostika | ✅ | `apps.json`, `tools/registry.json`, `manager_router.py` tekshirildi; `.deep-plan/CREATIVE_SUITE_DIAG.md` |
| 1. UCTI asos | ✅ | `tool_creative_base`, `check_app_status`, `run_creative_tool` |
| 2. After Effects → `ae_motion` | ✅ | adapter + skill + registry + animator role.md |
| 3. DaVinci → `resolve_timeline` | ✅ | adapter + skill + registry + editor role.md |
| 4. Premiere → `premiere_cut` | ✅ | adapter + skill + registry + editor role.md |
| 5. Maya → `maya_rig` / `maya_anim` | ✅ | adapterlar + skilllar + registry + sculptor/animator role.md |
| 6. Photoshop → `ps_image_edit` | ✅ | adapter + skill + registry + painter role.md |
| 7. Token/auth model | ✅ | `creative_token_borrowed` markeri, `creative_token_source()` |
| 8. Inspector audit | ✅ | `evidence/creative_suite/report.json` + `report.md`, GLOBAL VERDICT: PASS |
| 9. Hujjatlar | ✅ | shu hujjat + `CONDUIT_TOLIQ_TUSHUNTIRISH.md` 4.7 + `APP_COMPLETENESS.md` 8 |

**Testlar:** `backend/tests/test_creative_suite.py` — 51 passed.
**Audit:** `python backend/verify_creative_suite.py` → GLOBAL VERDICT: PASS (6/6 tool + token model).
**Real ilova aniqlanishi:** DaVinci Resolve o'rnatilgan (real adapter ishlaydi); AE/Premiere/Maya/Photoshop — fallback (Blender/FFmpeg/PIL).
