# NEXUS (Conduit) — 5 soatlik avtonom ish rejasi

Sana: 2026-12-18 (tun) · Rejim: avtonom, GPU'siz (Operator uxlaydi).
Qoida: har band dalil bilan yopiladi (test soni, fayl yo'li, skrinshot, CI); GPU talab
qiladigan ishlar qilinmaydi (Blender faqat Cycles CPU profili bilan, `NEXUS_BLENDER_QUALITY=final`).

## Bosqich 0 — 0:00–0:15 · Holatni qotirish
- [x] `git status` toza, `main == origin/main`, oxirgi CI 6/6. (HEAD 6eab6e7, `main==origin/main`; CI 50186537357 va 50188655282 — 6/6 success.)
- [x] `conduit doctor` 0 FAIL. (WARN — ixtiyoriy CLI/tokenlar; 0 FAIL.)
- [x] Bajarilganlar: 92.9 (routing + UI auto), 92.10 (token hisobi) — PROGRESS da `[x]`.
- **Dalil:** `gh run view 50188655282` -> `success :: ui=success, voice=success, setup=success, backend-windows=success, backend=success, frontend=success`; `date` boshida 05:05 UTC+5.

## Bosqich 1 — 0:15–1:15 · 92.11: backend va to'liq testlar
- [x] To'liq `pytest backend/tests -q` GPU'siz (4 Blender smoke deselect) — 0 failed. (1145 passed, 2 skipped, 0 failed, 402.49s)
- [x] `pytest` natijasi PROGRESS ga yoziladi.
- **Dalil:** pytest summary (soni, vaqti).

## Bosqich 2 — 1:15–2:15 · 92.11: 3 ta jonli E2E
- [x] E2E-1 «3D stul» → sculptor → 3 ko'rinish (render_*.png) + `visual_review.json` (ball). (task_35ea2fc4 — 3 ko'rinish 1920x1080 + model.glb 1.13 MB; vizual 5.0/7 revise -> NEEDS_INSPECTION; gate to'g'ri ishladi, agent skripti `scale=size/2` xatosi.)

  Cycles CPU: `NEXUS_BLENDER_QUALITY=final NEXUS_BLENDER_SAMPLES=16 NEXUS_BLENDER_MIN_DIMENSION=1280`.
- [x] E2E-2 «kafe uchun sayt» → designer → `index.html` + mahalliy shriftlar + foto/art + skrinshot. (task_10313a8e — PASS 292.6s; render.png 1 180 239 B 1440x4393; vizual 8.0/7 accept.)
- [x] E2E-3 «login sahifa dizayni» → designer → `mockup.html` + `mockup.png` 1600x1000. (**task_98b79b94** — PASS 264.2s; `mockup.html` 107 795 B, `render.png` 92 680 B 1600x1000; vizual **9.0/7 accept**; qo'shimcha: 92.8b 4 ekran `mockup.html` 102-110 KB, vizual 8.4-8.5.)
- **Dalil:** har biri uchun task_id, artefakt yo'llari, JSON/PNG o'lchamlari.

## Bosqich 3 — 2:15–2:45 · Frontend va UI
- [x] `npm run lint` 0 xato (1 eski warning `react-hooks/set-state-in-effect`), `npx tsc --noEmit` 0 xato, `npm run build` OK (First Load JS 275 kB).
- [x] UI smoke (Playwright, `--disable-gpu`): sahifa ochiladi (200, title "Nexus — AI Agentlar Studiyasi", 79 tugma), konsol xatolari 0, pageerror 0, failed request 0, 1600x1000 va 1280x800 da gorizontal overflow 0.
- **Dalil:** lint/tsc/build chiqishi, skrinshot, konsol log.

## Bosqich 4 — 2:45–3:45 · Dizayn-referens: rasm → HTML (Operator so'ragan)
- [x] `backend/design_studio.py::build_from_reference(image_path, goal)` — rasmni vision model bilan
  tahlil qilib (ekran, palitra, sarlavha), shu palitradan HTML/CSS mockup quradi. (`_REFERENCE_PROMPT`,
  `describe_reference`, `normalize_reference`, `palette_from_reference`, `_fix_palette_contrast`.)
- [x] `tools.tool_figma_sync` / designer oqimida ishlatiladi; testlar (stub runner) yashil.
  (`_find_reference_image`, `reference_image`/`reference` natijada; `test_design_reference.py` 14 test.)
- [x] Jonli tekshiruv: tayyor mockup PNG'sini referens sifatida berib qayta qurish.
  (`describe_reference(login/mockup.png)` -> screen=login, brand=Nexus; bg==ink va surface==bg
  holatlari uchun kontrast tuzatishlari qo'shildi; `build_from_reference` -> 1600x1000 PNG.)
- **Dalil:** `pytest backend/tests/test_design_reference.py backend/tests/test_design_studio.py -q` -> 42 passed.

## Bosqich 5 — 3:45–4:20 · Sifat auditi (hammasini ko'rib chiqish)
- [x] TODO/FIXME/stub/«implement later» qidiruvi (ishlab chiqarish kodi) — 1 moslik: `backend/engine/brain.py:32` `BrainDecisionEngine.decide` abstrakt `NotImplementedError` (interfeys, stub emas). Qolgani 0.
- [x] Jim `except: pass` yo'q (test bilan qulflangan; `test_no_silent_except.py` yashil).
- [x] Maxfiy kalitlar skaneri: 0 (2 moslik — `inspector_executor.py` va `test_security.py` dagi sanitizer test matnlari); `config/api_token` git'da yo'q.
- [x] API smoke: `/api/health`, `/api/subagents`, `/api/tasks`, `/api/sites`, `/api/metrics?days=7`, `/api/resources`, `/api/operator/status` -> 200.
- **Dalil:** grep natijalari, test, endpoint javoblari.

## Bosqich 6 — 4:20–4:50 · Hujjat va yozuvlar
- [x] `docs/QUALITY.md` — mezonlar va o'lchov buyruqlari (G1-G14 + oxirgi o'lchov jadvali).
- [x] `.deep-plan/{PROGRESS,TEST,DEBUG}.md` yangilandi, `gate.py verify` OK.
- **Dalil:** hujjat yo'li, gate chiqishi.

## Bosqich 7 — 4:50–5:00 · Yakun va hisobot
- [x] Commit + push, CI 6/6. (feat commit `f7abc53`, docs commit — shu; CI 50201909856 — 6/6 success.)
- [x] Ekspert hisoboti: nima ishlaydi (dalil bilan), nima ishlamaydi (halol), qolgan xavflar (quyida).
- **Dalil:** git log, CI havolasi, hisobot.

## Faktik natijalar

| Bosqich | Natija | Dalil |
|---|---|---|
| 0 Holat | 05:05 UTC+5 boshlandi; HEAD 6eab6e7; oldingi CI 6/6 (50186537357, 50188655282) | `gh run view` |
| 1 Testlar | 1145 passed, 2 skipped, 0 failed, 402.49s | pytest summary |
| 2 E2E | E2E-1 sculptor NEEDS_INSPECTION (vizual 5.0/7, model skripti xatosi); E2E-2 designer PASS 292.6s (vizual 8.0/7); E2E-3 designer PASS 264.2s (vizual 9.0/7, mockup.html 107.8 KB, render 1600x1000) | task_35ea2fc4, task_10313a8e, task_98b79b94 |
| 3 Frontend | lint 0 xato, tsc 0 xato, build OK; UI smoke: 0 konsol xatosi, overflow 0 | `ui_smoke_9211.py` chiqishi |
| 4 Referens dizayn | `build_from_reference` + `describe_reference` + kontrast tuzatishlari; 14 test | `test_design_reference.py` |
| 5 Audit | TODO/FIXME 0 (1 abstrakt interfeys), jim except 0, kalit 0, API 7/7 200 | grep, pytest, curl |
| 6 Hujjat | QUALITY.md G1-G14, PROGRESS 92.11 `[x]`, gate verify OK | gate chiqishi |
| 7 Yakun | feat commit `f7abc53`, CI 50201909856 6/6 success | `gh run view` |

### Nima ishlamadi / ochiq qoldi (halol)
- E2E-1 3D stul: model (opencode/big-pickle) skripti `primitive_cube_add(size=1)` dan keyin
  `obj.scale = size/2` qilib qismlarni yarim o'lchamda qoldirgan -> stul "exploded" ko'rindi,
  vizual tanqid 5.0/7. Platforma to'g'ri ishladi (2 urinish, retry izohi, gate NEEDS_INSPECTION).
- Frontend lint'da 1 eski warning (`react-hooks/set-state-in-effect`, 103-107 satr) — xato emas.
- Openverse anonim kvotasi (10 qidiruv/kun) — 92.6 dan buyon o'zgarmagan; foto rejimi uchun token kerak.
- E2E-2 1-2-urinishlari: gate sayt `index.html` ni mockup deb rad etgan edi (tuzatildi), keyin
  provayder "Provider blocked the response" bilan CLI exit 1 qaytardi (tuzatildi: `check_model_error`).
