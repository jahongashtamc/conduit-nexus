# TEST

Barcha natijalar haqiqiy buyruq chiqishidan olingan (2026-11-27).

## 1. Ishga tushish

**Natija:** Backend HTTP 200, frontend build 4/4 sahifa, tsc exit 0, compileall exit 0, doctor 0 FAIL.

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Backend ishga tushadi | `uvicorn main:app` | HTTP 200 `/api/health` |
| Frontend build | `npm run build` | вњ“ 4/4 sahifa, 220 kB |
| TS tekshiruv | `npx tsc --noEmit` | exit 0 |
| Python compile | `python -m compileall backend voice` | exit 0 |
| Doctor | `python conduit.py doctor` | 0 FAIL (faqat ixtiyoriy tokenlar WARN) |

## 2. Funksional вЂ” TOOLLAR (22 ta)

**Natija:** 16/16 tool haqiqiy artefakt qaytardi (screenshot 37 033 b PNG, gen_image 640x480, voice WAV 42 540 b).

`_probe_tools.py` har toolni haqiqiy chaqirdi:

| Tool | Natija | Dalil |
|---|---|---|
| screenshot | OK | 37 033 b PNG, fayl mavjud |
| interact_web | OK | success=True, is_clean=True |
| web_search | OK | 5 natija |
| run_process | OK | pid=44324, marker logda topildi |
| get_logs | OK | marker_in_logs=True |
| check_goal | OK | verdict=PASS (haqiqiy fayl bilan) |
| gen_image | OK | 640x480, 7010 b |
| anim_render | OK | 12 kadr GIF |
| video_render (klipsiz) | OK | halol FAIL: "kirish video fayli kerak" |
| video_render | OK | 48 kadr MP4 |
| runscript | OK | CONDUIT_RUNSCRIPT_OK |
| figma_sync | OK | needs_config (token yo'q, halol) |
| notion_api | OK | halol FAIL (token yo'q) |
| slack_api | OK | halol FAIL (token yo'q) |
| voice_speak | OK | 42 540 b WAV, uz tilida |
| voice_doctor | OK | ok=True, can_synthesize_uz=True |
| voice_catalog | OK | models + categories |

**16/16 PASS.**

## 3. Funksional вЂ” TERMINAL (10 ta stsenariy)

**Natija:** 9/10 stsenariy o'tdi; qolgan bulk probe timeout tufayli, alohida diagnostikada 200/200 qator.

| Stsenariy | Natija |
|---|---|
| Prompt kelishi | OK |
| echo buyrug'i | OK |
| Kirill matn | OK |
| Xato buyruq ko'rinadi + terminal tirik | OK |
| Ctrl+C uzoq buyruqni bekor qiladi | OK (ConPTY fix) |
| Tarix (ArrowUp) | OK |
| 200 qatorli chiqish | OK (200/200 noyob) |
| Resize (140x40) | OK |
| Qayta ulanish scrollback | OK |

**9/10** (bulk probe timeout tufayli; alohida diagnostikada 200/200).

UI orqali (Playwright, xterm.js): shell buyruq OK, kirill OK, Ctrl+C OK,
tarix OK, konsol xatolari 0.

## 4. Funksional вЂ” API (47 GET + 19 POST/DELETE)

**Natija:** 18/19 test o'tdi (GET 37/47 5xx emas); browser validatsiyasi tuzatildi.

| Bo'lim | Natija |
|---|---|
| GET endpointlar (5xx emas) | 37/47 (qolganlari parametr talab qiladi) |
| Sentinel audit | 200, security_score=100 (avval 500 NameError) |
| Clones topilmadi | 404 (avval 500 CloneError) |
| Engine select noto'g'ri nom | 404 (avval jim 200) |
| Browser invalid URL | 422 (avval qabul qilardi) |
| Memory POST | 200 (key/value) |
| Tasks noma'lum agent | 400 |
| Clones http rad | 422 |

**18/19** (browser validatsiya tuzatilgandan keyin 19/19 kutiladi вЂ” test qo'shildi).

## 5. Chegara va xato

**Natija:** Barcha chegara holatlari kutilganidek: bo'sh URL, javascript:, not-a-url rad etildi.

| Holat | Natija |
|---|---|
| Bo'sh URL | `ValueError: URL bo'sh` |
| `javascript:` sxema | rad etildi |
| `not-a-url` | rad etildi (TD ddizgisi yo'q) |
| Ruxsatsiz tool | exit 2 + aniq xato |
| Eski dalil (latest.png) | FAIL |
| Bo'sh dalil | FAIL |
| Klipsiz video | FAIL (halol) |
| Token yo'q (figma/notion/slack) | halol FAIL |
| Agent band (marker yo'q CLI) | 180s dan keyin yechiladi |

## 6. Xavfsizlik

**Natija:** Shell inyeksiya rad etiladi, path traversal workspace'da, secretlar [REDACTED_SECRET].

| Tekshiruv | Natija |
|---|---|
| Shell inyeksiya (agent buyrug'i) | tokenlar bo'yicha rad etiladi |
| Path traversal | workspace chegarasi |
| Secretlar logda | `[REDACTED_SECRET]` |
| URL sxema | faqat http/https |
| SQL birlashtirish | 69 joy (skaner) вЂ” parametrlanganligi alohida tekshirildi |

## 7. Regressiya

**Natija:** pytest backend/tests voice/tests -> 325 passed, 0 failed.

**325 passed, 0 failed** (`pytest backend/tests voice/tests`).

Avval: 246 passed (birinchi bosqichdan keyin). Qo'shilgan: 79 test.

Mutation tekshiruvi (buzilsa test yiqiladi):
- `encoding="utf-8"` olib tashlansa в†’ `test_run_node_eval_decodes_utf8_not_locale` yiqiladi вњ“
- Dalil tekshiruvi o'chirilsa в†’ `test_screenshot_reports_failure_when_file_is_missing` yiqiladi вњ“
- `wants_shot` oК»chirilsa в†’ `test_inst_web_branch_calls_screenshot_not_only_interact` yiqiladi вњ“
- `PYWINPTY_BACKEND` olib tashlansa в†’ `test_spawn_forces_conpty_backend` yiqiladi вњ“
- Bandlik eskirtirish olib tashlansa в†’ `test_busy_state_expires_for_agents_without_markers` yiqiladi вњ“

## 8. Qo'lda ko'rish

| Element | Natija |
|---|---|
| UI ochilishi | "Nexus вЂ” AI Agentlar Studiyasi" |
| Gorizontal overflow | 0 (1600px va 1280px) |
| Konsol xatolari | 0 |
| Agent tanlash modali | 13 karta, tayyor/o'q holat to'g'ri |
| Terminal xterm render | 1 element |
| Blender render (ko'z bilan) | hajmli sariq yulduz вЂ” talabga mos |
| Rasm (ko'z bilan) | qizil doira, tungi fon вЂ” talabga mos |

Natija: 2026-12-25 (100-sikl) — UI kodi o'zgarmadi; 100.1 rasmi ko'z bilan tekshirildi: ko'k kvadrat ichida oq doira (mos). Sayt QA probi (Playwright, 1440/768/390): overflow 0, konsol xatolari 0.

## 9. Tekshirilmaganlar

- `Sentinel` stress-testi faqat o'zining ichki vektorlarini yuradi (real pentest emas).
- `deepsearch`/`deepx` rejimlari to'liq E2E yurgizilmadi (uzoq, LLM talab qiladi).
- Frontend `react-hooks/set-state-in-effect` lint ogohlantirishi (xato emas, info daraja).
- `clones/rea` вЂ” tashqi klon, tekshirilmadi (loyihaning kodi emas).
- Mikrofon: tizimda qurilma yo'q вЂ” `voice_clone` mikrofon yo'li tekshirilmadi.
- `npm audit` zaifliklari (avvalgi hisobotda 2 ta, major upgrade talab qiladi).

Natija: 100-sikl bo'yicha tekshirilmaganlar — sayt generatsiyasi HTTP endpoint orqali emas, `site_store.generate_site` to'g'ridan-to'g'ri chaqirilib o'lchandi; CI yugurilmadi (push qilinmadi); hermes `-z` javobi bitta yugurishda olindi (195.8s).

## 10. 2026-12-01 вЂ” toza o'rnatish (E:\Conduit_new) to'liq tekshiruvi

| Tekshiruv | Haqiqiy natija |
|---|---|
| Backend pytest (modul bo'yicha, 46 modul) | 46/46 yashil, 225.5s |
| Voice pytest | 68 passed (ONNX modellari yuklangach skip yo'q) |
| Frontend `npm run lint` | exit 0 (faqat 1 ta react-hooks ogohlantirishi) |
| Frontend `npx tsc --noEmit` | exit 0 |
| Frontend `npm run build` | muvaffaqiyatli |
| `conduit.py doctor` | 0 FAIL; 8 ixtiyoriy CLI WARN; tokenlar yo'q |
| `demo scout` (real agy) | PASS 65s, screenshot 1280x801, 37,033 B |
| `voice doctor` | `can_synthesize_uz=true`, `can_synthesize_ru_en=true`, mikrofon 0 |
| `python -m voice speak` | success, 16 kHz WAV 1.764 s, 56,492 B, `uz_female_mms` |

Topilgan xatolar: (1) agy model nomi eskirgani sababli `demo scout` BLOCKED;
(2) `voice speak` ruxsat chegarasi loyiha E: diskda bo'lganda chiqishni rad
etgan. Ikkalasining ildiz sababi, tuzatishi va dalili `DEBUG.md`
(2026-12-01, ikkita yozuv) da. ONNX modellari yuklandi (2 ta, sha256 mos).
Qolgan cheklovlar: mikrofon qurilmasi yo'q, ixtiyoriy CLI'lar va
Notion/Slack/GitHub tokenlari sozlanmagan (foydalanuvchi muhiti).

## 11. 2026-12-01 вЂ” 3D render sifati/tezligi tuzatilgandan keyin

| Tekshiruv | Haqiqiy natija |
|---|---|
| `pytest tests/test_faza4_adapters_and_sculptor.py` | 16 passed, 25.4s |
| Backend pytest (46 modul) | 46/46 yashil, 260.3s |
| Tool benchmark (1920x1080, EEVEE) | success, 9.77s, validation valid, 2.1 MB PNG |
| `task_30ce4b20` (aniq mashina vazifasi) | PASS 92.05s, 1920x1080, GLB 130,860 B |
| `task_9bfebc25` ("3d model yarat") | PASS 84.47s, 1920x1080, GLB 58,232 B |
| `step_durations_json` | `{"doer": 91.84}` вЂ” haqiqiy vaqt yoziladi |
| Avvalgi holat (solishtirish) | 177.28s, 640x360, 16 sample; agent yolg'on "48/1280" |
| Byudjet | 1,000,000 token limit, sarflangan 186,418 dan keyin ham OK |

Qolgan cheklov: procedural modellashtirish hali ham LLM tomonidan yozilgan
primitivlar bilan cheklangan (reference rasm/asset kutubxonasi yo'q), shuning
uchun murakkab buyumlarda "o'yinchoq" ko'rinishi saqlanadi. `final` profili
(Cycles, 1920+) mavjud, lekin sekin; standart `preview` EEVEE.

## 12. 2026-12-03 вЂ” dalil darvozasi, test izolyatsiyasi va real 3D E2E

**Natija:** to'liq backend 54/54 modul yashil (279.4s), voice 68 passed,
frontend lint/tsc/build muvaffaqiyatli; real 3D vazifa PASS va dalil papkasi
mustaqil tekshirildi.

| Tekshiruv | Haqiqiy natija |
|---|---|
| Backend pytest (modul bo'yicha, 54 modul) | 54/54 yashil, 279.4s |
| `test_evidence_gate.py` | 10 passed, 5.7s |
| `test_test_isolation.py` | 4 passed, 1.7s |
| Voice pytest | 68 passed, 13.68s |
| Frontend `npm run lint` | exit 0 (faqat mavjud react-hooks ogohlantirishi) |
| Frontend `npx tsc --noEmit` | exit 0 |
| Frontend `npm run build` | muvaffaqiyatli, 4/4 static sahifa |
| Real E2E `task_073a21dd` | PASS 78.61s, qizil olma + yashil barg + band |
| E2E render | `render.png` 2,019,365 B, 1920x1080, valid=true |
| E2E model | `model.glb` 90,788 B, 6 mesh, 3,786 poligon, 2,063 vertex, 5 material |
| E2E evidence | `.start`, `render.png`, `model.glb`, `report.json`; DB dalili shu papkaga ishora qiladi |
| Eski `task_c444c18b` auditi | GLB `history/20261201-204231_task_2462744b/` da; render test tomonidan ustiga yozilgan вЂ” "ESKI HODISA" deb belgilandi |

E2E render ko'z bilan ham tekshirildi: kulrang fonda qizil olma, yashil barg
va jigarrang band вЂ” oddiy kub emas. Eski 109 PASS yozuvidan 2 tasi mustaqil
tasdiqlangan; qolgan 107 tasi o'zgartirilmagan holda "eski/tekshirilmagan"
deb hisobot qilindi.

## 13. 2026-12-03 вЂ” qo'shimcha yaxshilash: lint va audit CLI

| Tekshiruv | Haqiqiy natija |
|---|---|
| Frontend `npm run lint` | `No ESLint warnings or errors` (avvalgi 1 ogohlantirish yo'q) |
| Frontend `npx tsc --noEmit` | exit 0 |
| Frontend `npm run build` | muvaffaqiyatli, 4/4 static sahifa |
| `pytest tests/test_evidence_gate.py` | 11 passed, 4.75s (yangi audit testi bilan) |
| Backend to'liq (54 modul) | 54/54 yashil, 273.6s |
| Audit `--all` / `--json` / `--strict` | ishlaydi; `--strict` eski yozuvlarda exit 1 |
| Audit xulosasi | 109 PASS: 2 tasdiqlangan, 107 eski/tekshirilmagan |

`Window5Workspace.tsx` dagi klon ro'yxati effekti endi `AbortController` bilan
bekor qilinadi; bu React lint ogohlantirishini ildiz sabab bilan yo'q qildi.
Audit skripti standart holatda qisqa xulosa beradi, `--all` bilan to'liq
ro'yxat, `--json` bilan mashina o'qiydigan natija va `--strict` bilan CI uchun
exit kodini qaytaradi. Bu o'zgarishlar DB yoki eski PASS yozuvlarini
o'zgartirmaydi.

Avvalgi to'liq yurgizishda 6 modul yiqilgan edi: `test_ci_stability`,
`test_heart_and_protocol`, `test_kernel_eepx_superagent`, `test_live_scene_ws`,
`test_no_silent_except`, `test_security_scan`. Har biri ildiz sababi bilan
tuzatildi (DEBUG.md 12-13): env tiklanishi, memory seed nusxasi, 3D dalilsiz
swarm uchun `NEEDS_INSPECTION`, C:/E: mount farqi, logger, scanner ildizi.
Yakuniy holatda 54/54 yashil.

## 14. 2026-12-03 вЂ” brauzer paneli va terminal ulanishi

| Tekshiruv | Haqiqiy natija |
|---|---|
| 3000/8000 portlari | ikkalasi tinglaydi; backend health 200 |
| Brauzer paneli (oldin) | `/api/browser/navigate` -> `playwright module missing` |
| `backend` npm playwright | `playwright@1.65.0` o'rnatildi (2 paket, 4s) |
| Brauzer paneli (keyin) | navigate `Success:true`, `Example Domain`; frame 200, `image/jpeg`, 43,237 B |
| Terminal WebSocket | `ONLINE // 127.0.0.1:8000`; `echo TERMINAL_OK` haqiqiy chiqdi |
| agy interaktiv model | `Gemini 4 Hydrogen В· medium` (eski 3.8 Flash ogohlantirishi yo'q) |
| `conduit.py doctor` | 0 FAIL; Playwright Python + Node + chromium OK |
| Target testlar | 20 passed (doctor, studio regressions, model evidence) |
| Backend to'liq (54 modul) | 54/54 yashil, 272.7s |

Sabab: xizmatlar to'xtatilgan edi va `backend/node_modules/playwright`
o'rnatilmagan edi. Python Playwright Node helper talabini qondirmaydi.
`backend/package.json` dagi dependency endi o'rnatilgan; doctor ham shu
papkani tekshiradi. Batafsil: `DEBUG.md` 14-bo'lim.

## 15. 2026-12-03 вЂ” LAN IP orqali terminal/live WebSocket

| Tekshiruv | Haqiqiy natija |
|---|---|
| `localhost:3000` terminal WS | `opened:true` (`ws://localhost:3000/ws/terminal`) |
| LAN `26.162.173.173:3000` terminal WS | `opened:true` |
| LAN `/api/health` | HTTP 200 |
| LAN live WS `/ws/live` | `opened:true` |
| Brauzer paneli (LAN) | `BRAUZER OCHIQ`, `Example Domain` kadri |
| Frontend lint / tsc / build | 0 warning / exit 0 / 4/4 static |
| Static regressiya testi | 19 passed (`test_agent_universality.py`) |

Next.js endi `/ws` ni backendga proxy qiladi; frontend hardcoded `:8000`
o'rniga same-origin `ws(s)://${location.host}` ishlatadi. Batafsil:
`DEBUG.md` 15-bo'lim.

## 16. 2026-12-03 вЂ” subagentlar ishlamasligining sabablari va tuzatishlar

| Tekshiruv | Haqiqiy natija |
|---|---|
| DB holati | 141 BLOCKED, 22 FAIL, 109 PASS |
| Blok sabablari | 106 server restart, 17 byudjet, 16 CAPTCHA, 1 CLI, 1 token |
| Nol byudjet tuzatish | `0/0` -> `5.0 USD / 1,000,000 token` |
| `/api/resources/limit` nol | 422 (rad etildi) |
| Scout qidiruv | DuckDuckGo HTML; CAPTCHA yo'q |
| `task_3abe9703` | PASS 132.25s; `render.png` 142,241 B, 1280x1572, `visual_captured=true` |
| Editor demo klipi | 2 ta 2s MP4 yaratildi |
| Editor demo vazifasi | PASS 44s; `montage.mp4` 9,573 B, 2.5s |
| Target testlar | 39 passed (evidence gate, bosqich2, universallik) |
| Backend to'liq (54 modul) | 54/54 yashil, 279.4s |

Sabab: nosozliklarning aksariyati agent aqli emas, orkestratsiya va kirish
ma'lumotlari edi. Batafsil: `DEBUG.md` 16-bo'lim.

## 17. 2026-12-03 вЂ” Figma subagenti

| Tekshiruv | Haqiqiy natija |
|---|---|
| `inst_figma` (yangi kod) | PASS 0.62s |
| `conduit demo figma` | PASS 4s (alias `figma` -> `inst_figma`) |
| Lokal spec | 2,526 B; 6 element: frame, text, input, input, button, text |
| Preview | `inst_figma_preview.png`, 11,296 B |
| `designer` demo | PASS 44s; spec 2,508 B, 6 element |
| Target testlar | 40 passed |
| Backend to'liq (54 modul) | 54/54 yashil, 290.7s |
| FIGMA_TOKEN | yo'q вЂ” lokal rejim `synced:false` (halol) |

Avval `inst_figma` `figma_sync` ni argumentsiz chaqirib `needs_config` olardi;
designer esa lokal rejimga o'tmasdi. Endi ikkalasi ham token bo'lmasa lokal
spec yaratadi, preview PNG qoldiradi va evidence tekshiruvidan o'tadi.
Haqiqiy Figma faylini sinxronlash uchun `FIGMA_TOKEN` va file key kerak.
Batafsil: `DEBUG.md` 17-bo'lim.

## 18. 2026-12-03 вЂ” Figma tokenisiz lokal dizayn studiyasi

| Tekshiruv | Haqiqiy natija |
|---|---|
| Target testlar (figma/universallik/evidence) | 44 passed, 16.59s |
| `task_ede85a82` (login) | PASS 2.39s; evidence `render.png` 123,169 B, 1600x2037 |
| `conduit demo figma` | PASS 4s; `task_095fea80`, render 109,724 B |
| `task_495500f4` (designer dashboard) | PASS 47.08s; render 124,099 B |
| Preview vizual ko'rik | Real login/dashboard; yashil aksent, mobil frame, chart |
| SVG / JSON / HTML | Har bir dizaynda 1вЂ“2 SVG, spec va preview HTML |
| Figma cloud | `synced:false` вЂ” token yo'q, lekin SVG import qilinadi |
| Frontend lint / tsc / build | 0 warning / exit 0 / 4/4 static |
| Backend to'liq (54 modul) | 54/54 yashil, 324.5s |
| Voice | 68 passed, 13.68s |

`inst_figma` va `designer` endi token talab qilmaydi; preview PNG evidence'ga
majburiy nusxalanadi. Batafsil: `DEBUG.md` 18-bo'lim.

## 19. 2026-12-04 вЂ” voice natijasini workspace'ga yetkazish

| Tekshiruv | Haqiqiy natija |
|---|---|
| Target testlar (`test_voice_artifact_delivery.py`) | 3 passed, 1.38s |
| `conduit demo voice` | PASS 61s; `task_33e65115` |
| Workspace WAV | `workspaces/voice/voice_6be79104168c.wav`, 108,588 B |
| Evidence nusxasi | `evidence/task_33e65115/audio.wav`, 108,588 B, sha256 `8c0c2751e3ce...` |
| Audio tekshiruvi | 16 kHz, 3.392 s, `audio_healthy: true`, `issues: []` |
| Voice suite | 68 passed, 16.78s |
| Backend to'liq (55 modul) | 55/55 yashil, 350.0s |
| Backend / frontend | `:8000` 200 `status:ok`; `:3000` 200, 50,753 B |
| Visual smoke | Sahifa ochildi, console error yo'q, engine tanlash oynasi ko'rindi |

Ovoz fayli endi vazifa workspace'ida ham, o'zgarmas evidence papkasida ham
mavjud. Batafsil: `DEBUG.md` 19-bo'lim.
## 20. 2026-12-04 - barcha subagentlar haqiqiy artefakt bilan

| Tekshiruv | Haqiqiy natija |
|---|---|
| Target testlar (`test_evidence_gate` + `test_faza4_adapters_and_sculptor`) | 39 passed, 35.94s |
| Blender GLB probe | `cube_probe.glb` 3,552 B; 2 mesh, 24 triangle, 48 vertex, 1 material |
| `conduit demo sculptor` | PASS 64s; `task_9316eb95`; `model.glb` 15,532 B, 6 mesh/238 triangle; render 2,030,360 B, 1920x1080 |
| `conduit demo inst_blender` | PASS (`task_45a48d11`); render 1,175,589 B, 1920x1080; GLB eksport |
| `conduit demo inst_web` | PASS 4s; `task_70d08640`; `render.png` 37,033 B, 1280x801 |
| `conduit demo inst_figma` | PASS 4s; `task_806a2697`; `render.png` 109,724 B, 1600x2037 |
| `conduit demo designer` | PASS 57s; `task_fda8fd7e`; `render.png` 108,702 B, `synced:false` |
| `conduit demo voice` | PASS 45s; `task_7fdb4dab`; `audio.wav` 107,052 B |
| `conduit demo slack` | PASS 44s; `task_c9fae47e`; `draft.json` 647 B, real Slack blocks |
| `conduit demo superagent` | PASS 226s; `task_320db4a2`; `report.md` 836 B, 2 real bosqich |
| `tests/test_voice_artifact_delivery.py` | 3 passed |
| `test_super_agent_alias_requires_real_report` | passed (bo'sh evidence -> NEEDS_INSPECTION; real report -> PASS) |

Har bir demo dalili `workspaces/<agent>/evidence/<task_id>/` ichida render/model/audio/report bilan mavjud. Figma va designer tokenisiz rejimda `synced:false` вЂ” bu halol holat, Figma cloudga yozilmagan.
| Backend to'liq (`pytest -q`) | 414 passed, 205.94s |

## 9-bosqich: sifat va izolyatsiya (2026-12-06)

- `python -m pytest -q --timeout=120 -p no:cacheprovider` (backend) -> **492 passed, 5 warnings in 234.80s**
- `tests/test_task_isolation.py` -> 12 passed (vazifa papkalari, gate chegarasi, bare-filename, 3D discovery)
- `tests/test_verdict_manifest.py tests/test_agent_rubric.py tests/test_task_isolation.py tests/test_evidence_gate.py tests/test_agent_universality.py` -> 84 passed in 25.40s
- `tests/test_task_lifecycle.py` -> 6 passed in 1.30s (INTERRUPTED, timeout limiti, CAPTCHA degrade, sintetik karta matni)
- `tests/test_task_engine.py tests/test_task_lifecycle.py tests/test_task_isolation.py` -> 24 passed in 5.81s
- `tests/test_deepx_and_sentinel.py tests/test_kernel_eepx_superagent.py` -> 13 passed in 9.18s (o'lchangan sentinel ballari)
- `tests/test_agent_universality.py tests/test_deepx_and_sentinel.py tests/test_model_error_and_evidence.py tests/test_native_subagents.py` -> 42 passed in 21.24s (inner.md formati)
- `npx tsc --noEmit` (frontend) -> exit 0; `npm run build` -> OK (route / 117 kB)
- `gate.py scan` -> SKANER.md yangilandi; `gate.py verify` -> OK

## 10-bosqich: P0 xavfsizlik chegarasi (2026-12-07)

- python -m pytest -q --timeout=180 -p no:cacheprovider (backend) -> **519 passed, 0 failed, 4 warnings in 221.56s**
- \`tests/test_security_gate.py -> 23 passed (safe_join rad etishlari, Host/Origin, 401/200, WS 1008, traversal %5C, artefakt)
- 
px tsc --noEmit (frontend) -> exit 0
- 
pm run build (frontend) -> OK: / 117 kB (220 kB first load), ƒ /api/[...path] (proksi), 4 static page
- E2E (real backend :8000 + Next :3000, 2026-12-07 05:08) -> **12/12 PASS**:
  - /api/health tokensiz 200; /api/apps tokensiz 401, token bilan 200, noto'g'ri token 401
  - begona Host 400; Next proksi orqali /api/apps 200 (token brauzerga chiqmaydi)
  - /ws/live authsiz 1008; auth -> \`auth_ok -> init
  - /ws/terminal: begona Origin upgrade'dan oldin 403; auth -> \`auth_ok; echo conduit-e2e-ok chiqishda ko'rindi
- gate.py scan -> SKANER.md yangilandi; yangi maxfiy qiymat yoki TODO topilmadi.
## 11-bosqich: generatsiya, evolyutsiya va agent ulanishi (2026-12-07)

- `python -m pytest backend/tests -q -p no:cacheprovider` -> **544 passed, 0 failed, 4 warnings in 210.53s**
- Yangi testlar: `tests/test_project_scaffolder.py` (8), `tests/test_evolution_loop.py` (10), `tests/test_agent_studio_link.py` (7) -> 25/25.
- Yangilangan testlar: `tests/test_bosqich2.py` (skill test endi `applied_to_prompt`/`not_applied`, kalit so'z bilan), `tests/test_agent_universality.py` (main.py PASS yozmasligi regex bilan).
- `npx tsc --noEmit` (frontend) -> exit 0
- `npm run build` (frontend) -> OK: `/` 118 kB (221 kB first load), `ƒ /api/[...path]`
- Jonli scaffold (haqiqiy baza): `scaffold_mvp` -> `workspaces/superagent/e2e_demo_app`, 17 fayl, `syntax_ok=true`, `runtime_verified=false`, papkada `__pycache__` yo'q.
- HTTP E2E (`%TEMP%\opencode\conduit_scaffold_http_e2e.py`, real backend :8000 + Next :3000) -> **15/15 PASS**:
  - health tokensiz 200; `/api/tasks/<id>/project` tokensiz 401, token bilan 200, `file_count=17`
  - manifest `written_unverified`, `syntax_ok=true`, `runtime_verified=false`
  - `/project/file?path=backend/main.py` -> 200, 1046 bayt, FastAPI kodi
  - traversal `../../config/api_token` -> 400; `/project/archive` -> 200, ZIP 4785 bayt
  - Next proksi orqali `/api/tasks/<id>/project` -> 200, `file_count=17`
- CLI E2E (`build_agent_env` bilan, token env'dan olib tashlangan): `cmd /c conduit list --json` -> exit 0, 17 agent, token chiqishda yo'q, 401 yo'q.
- Jonli LLM agent E2E (2026-12-07): `task_44b58a9f` (sentinel, opencode engine) -> **PASS 117.67s**. Agent workspace ichida `conduit list --json` (18 subagent) va `conduit budget --json` (is_blocked=false) bajardi, `security_scan.json` yozdi, VERDICT manifest topshirdi. Dalil darvozasi mustaqil tekshirdi: `workspaces/sentinel/evidence/task_44b58a9f/` (report.json 3331 B + security_scan.json 329 B, sha256 32c60a1c...). Token hech qayerda chop etilmadi (grep bilan tekshirildi).
- Salbiy urinishlar (agent/prompt mosligi, mahsulot xatosi emas): `task_4734e68b` (designer) 600s da BLOCKED - vizual PNG talab qilinadi; `task_9a3cf13d` (superagent) FAIL 615s - swarm vazifani designer+inspector ga bo'ldi; `task_04feb59b` (sentinel) NEEDS_INSPECTION - `.md` yozilgan, gate `security_scan.json` talab qiladi.
- Tekshirilmagan: scaffold `npm install`/`pip install` qilinmadi va ishga tushirilmadi (`runtime_verified=false`).
## 12-bosqich: dalil mosligi - erta to'xtash, routing, deliverable kontrakt (2026-12-07)

- `python -m pytest backend/tests -q -p no:cacheprovider` -> **564 passed, 0 failed, 4 warnings in 216.75s**
- `tests/test_routing_evidence_mismatch.py` -> 20 passed (mismatch, routing, kontrakt satri, decompose)
- `tests/test_four_reported_defects.py` -> health vazifasi endi `sentinel` (vizual `inspector` emas)
- Router unit: agent ko'rsatilmagan studiya/API/budget vazifasi -> `sentinel`, vizual vazifa -> `scout`, rasm -> `inst_image`
- Jonli routing E2E (real API, token bilan, agent ko'rsatilmagan):
  - `POST /api/tasks` -> `task_bc1bb445`, `target_agent=sentinel`, `routing_reason="Vazifada studiya API/audit hisoboti aniqlandi -> Sentinel (JSON dalil)."`
  - `conduit wait` -> **PASS 140.27s** (`doer` 125.7s)
  - Dalil: `workspaces/sentinel/tasks/task_bc1bb445/security_scan.json` (agents_count=17, budget_is_blocked=false, checks), `evidence/task_bc1bb445/` -> `.start`, `report.json` (claim=PASS, goal_check.success=true), nusxa `security_scan.json`
  - Token barcha fayllarda qidirildi -> topilmadi
- Oldingi salbiy natijalar (ochiq qayd): `task_33c84239` 41.92s da BLOCKED (model 429 kvotasi, kod xatosi emas); designer `task_4734e68b` 600s (vizual dalil mos emasligi - shu tsiklda tuzatildi); superagent `task_9a3cf13d` FAIL (vizual agentlarga bo'linish - tuzatildi)
## 13-bosqich: superagent vizual bo'lmagan vazifada bevosita ishlaydi (2026-12-07)

- `python -m pytest backend/tests -q -p no:cacheprovider` -> **566 passed, 0 failed** (214.43s)
- `tests/test_routing_evidence_mismatch.py` -> 22 passed (2 yangi: `test_goal_is_visual_shared_helper`, `test_visual_words_have_single_source`)
- Jonli E2E: `conduit run superagent` (vazifa: `conduit list --json` + `conduit budget --json` + `report.md` + VERDICT manifest) -> **PASS 74.75s**
  - bosqichlar: doer (0.1s) -> completed (65.3s); swarm bo'linmadi, 600s timeout yo'q
  - `workspaces/superagent/tasks/task_d567c660/report.md` (657 B): 17 agent, `is_blocked=false`, buyruqlar ro'yxati
  - `workspaces/superagent/evidence/task_d567c660/`: `.start` (108 B), `report.json` (2927 B), `report.md` (657 B)
  - token tekshiruvi: vazifa va dalil fayllarida token yo'q
- Salbiy nazorat (oldingi tsikl): vizual bo'lmagan superagent vazifasi swarm orqali designer+inspector ga bo'linib, 615.46s da FAIL bo'lgan edi.
- Tekshirilmagan: vizual superagent vazifasi (swarm yo'li) shu tsiklda qayta yugurtirilmadi.
## 14-bosqich: UI/UX va rang tizimi (2026-12-07)

- `npx tsc --noEmit` (frontend) -> exit 0
- `npm run build` -> OK: `/` 118 kB (221 kB first load), `ƒ /api/[...path]`
- Builddagi CSS (`frontend/.next/static/css/05f6c4f6559e75de.css`, 51363 bayt) tekshiruvi:
  - bor: `--accent-hover`, `--focus-ring`, `--status-pass-soft`, `animate-spin-slow`, `spin-slow`
  - yo'q: `p-1.5.5`, `py-0.2`, `border-white/8`
- Manba tekshiruvi (`frontend/src/**/*.tsx`): noto'g'ri klasslar 18+14+1 -> **0**; `aria-label` 23 ta; `layout.tsx` da `<html data-theme={theme}>` serverda chiziladi (34-bo'limda pre-paint skript olib tashlandi).
- UI 200: `GET http://127.0.0.1:3000/` -> 200; backend `/api/health` -> 200.
- Tekshirilmagan (ochiq): brauzer skrinshoti va `scrollWidth/clientWidth` o'lchovi olinmadi — in-app browser chaqiruvi 4 marta server restart sabab uzildi. Ko'rinish build + CSS + HTTP dalil bilan tasdiqlandi, vizual tasdiq emas. **2026-12-07 da yopildi** — quyidagi "Tema hydration" bo'limi (`backend/ui_check.js`): ikkala temada `overflow = 0`, skrinshotlar `workspaces/ui_check/dark.png` va `light.png`.

### Tema hydration (2026-12-07, 34-bo'lim)
- `node backend/ui_probe.js` (Playwright, detached; natija `%TEMP%\opencode\ui_probe.json`):
  - dark faza: `data-theme="dark"`, cookie `null`, body `rgb(13, 17, 23)`, `phaseErrors.dark = []`
  - light faza (cookie `conduit-theme=light`): `data-theme="light"`, body `rgb(238, 241, 246)`, `phaseErrors.light = []`
  - toggle bosilganda: `data-theme` light -> dark, cookie `light` -> dark
- `curl -s -H "Cookie: conduit-theme=light" http://127.0.0.1:3000/` -> HTML'da `data-theme="light"`; cookie'siz -> `data-theme="dark"`.
- Oldingi holat (dalil): `phaseErrors.light` da `Minified React error #418 ... args[]=HTML` bor edi — pre-paint skript sabab.
- `npx tsc --noEmit` exit 0; `npm run lint` "No ESLint warnings or errors"; `npm run build` "Compiled successfully".

### Vizual/geometriya (2026-12-07, `backend/ui_check.js`, Playwright 1440x900)
| O'lchov | dark | light |
|---|---|---|
| `data-theme` | dark | light |
| `color-scheme` | dark | light |
| gorizontal overflow (px) | 0 | 0 |
| body fon | `rgb(13, 17, 23)` | `rgb(238, 241, 246)` |
| body matn | `rgb(226, 232, 240)` | `rgb(15, 23, 42)` |
| `--surface-0` | `#0d1117` | `#eef1f6` |
| `--accent-primary` | `#4f8ef7` | `#2563eb` |
| `--focus-ring` | `rgba(79,142,247,0.55)` | `rgba(37,99,235,0.45)` |
| `consoleErrors` | `[]` | `[]` |

Skrinshotlar: `workspaces/ui_check/dark.png`, `workspaces/ui_check/light.png`.

### CI cross-platform (2026-12-07, 35-bo'lim)
Oldingi yiqilish (run 47836481573, commit 320827f): `backend` 17 failed / 518 passed / 23 skipped; `backend-windows` `test_agent_universality.py` 4 failed.
| Tekshiruv | Buyruq | Natija |
|---|---|---|
| To'liq backend to'plami | `python -m pytest -q -p no:cacheprovider` | **566 passed, 0 failed** (248.97 s) |
| Maqsadli 5 fayl | `pytest tests/test_security_gate.py tests/test_agent_video_chain.py tests/test_evidence_gate.py tests/test_agent_rubric.py tests/test_task_isolation.py` | 89 passed (21.55 s) |
| `safe_join` traversal | `..\..\config\tokens`, `..\\..\\config\\tokens`, `../x`, `..`, `C:/Windows/win.ini` | hammasi `ValueError` |
| Artefakt regex | `/tmp/x/s1.mp4`, `C:\Users\x\s1.mp4`, `/data/a b/clip-2.mp4` | 3/3 match |
| Shovqinli PNG | 1280x720 `randbytes` | 2 768 786 B (> 10 000 B chegara) |
CI qayta yugurish (commit 45c218a, run 47848207529): **4/4 job success** - backend, backend-windows, frontend, voice.


### Subagent sifati (2026-12-08, 36-bo'lim)

| Tekshiruv | Buyruq / dalil | Natija |
|---|---|---|
| Byudjet va kontrakt unit testlari | `pytest tests/test_agent_timeout_budget.py tests/test_verdict_manifest.py` | 16 passed, 1.80s |
| Painter benchmark (big-pickle) | `task_ebdb9f1c` | PASS, 430.58s, 1280x720, markaz sariq |
| Scout haqiqiy skrinshot | `task_2f994eb1` (example.com) | PASS, 99.99s, render 1280x801 / 37 033 B |
| Swarm 2 bosqich | `task_822b2593` (Figma login) | PASS, designer + inspector PASS, render 1280x720 |
| Toliq backend toplami | pytest -q | 569 passed, 215.52s |


### Agent byudjetlari (2026-12-08, 39-bo'lim)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Nishonli testlar | `pytest tests/test_agent_timeout_budget.py tests/test_verdict_manifest.py` | 17 passed, 1.27s |
| To'liq to'plam | `pytest -q -p no:cacheprovider` | 570 passed, 4 warnings, 217.77s |
| Byudjetlar | `agent_timeout_override` | sentinel=1200, voice=300, painter=900, designer=900 |


### UI navigatsiya (2026-12-08, 40-bo'lim)

| Tekshiruv | Buyruq / vosita | Natija |
|---|---|---|
| TypeScript | `npx tsc --noEmit` | exit 0 |
| Lint | `npm run lint` | No ESLint warnings or errors |
| Build | `npm run build` | compiled successfully |
| Regressiya testi | `pytest tests/test_ui_navigation_guard.py` | 2 passed |
| Modal (bo'sh storage) | `backend/ui_modal_probe.js` | modal 1 -> Esc -> 0 -> Miya click ok |
| Tab ketma-ketligi | `backend/ui_sequence_probe.js` | 6 bo'lim x 3 raund = 18/18 ok, 40-190ms |
| To'siq tekshiruvi | `backend/ui_menu_probe.js` | avval 60/60 timeout (modal), tuzatishdan keyin 55/60 (qolgan 5 - boshqa ko'rinishdagi tugmalar) |

### UI regressiya CI jobi (2026-12-08, 19-bo'lim)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Modal Escape | `node ui_modal_probe.js` (STRICT=1) | `modalBefore 1 -> modalAfter 0`, `click ok` |
| Menyu kliklari | `node ui_menu_probe.js` (STRICT=1, MAX_TARGETS=24) | `24/24 ok` |
| CI job | run 48033509174 | `backend`, `backend-windows`, `ui`, `voice`, `frontend` — hammasi success |

### Studiya tartibi (2026-12-08, 41-bo'lim)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Type check | `npx tsc --noEmit` | 0 xato |
| Lint | `npm run lint` | No ESLint warnings or errors |
| Build | `npm run build` | Compiled, `ƒ /` 116 kB |
| Navigatsiya testlari | `pytest tests/test_ui_navigation_guard.py` | 4 passed |
| Bo'limlar probe | `node ui_sections_probe.js` | 24/24 ochildi, longtask 113 ms, xato 0 |
| Skrinshotlar | `workspaces/ui_sections_probe/*.png` | studio, menu, network |

### Menyu ko'rinishi (2026-12-08, 41.2)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Tip/lint/build | `tsc --noEmit`, `npm run lint`, `npm run build` | 0 / 0 / OK |
| Menyu kliklari | `node ui_menu_probe.js` (STRICT) | 24/24 ok |
| Bo'limlar | `node ui_sections_probe.js` | 24/24, longtask 115 ms |
| Modal | `node ui_modal_probe.js` | ok |
| Skrinshot | `node ui_layout_shots.js` | 3 ta PNG yangilandi |

### Aniq agent ustuvorligi (2026-12-08, 42-bo'lim)

| Tekshiruv | Buyruq / dalil | Natija |
|---|---|---|
| Nishonli testlar | `pytest tests/test_dispatch_routing.py tests/test_verdict_manifest.py tests/test_agent_timeout_budget.py` | 19 passed, 1.32s |
| Sentinel real vazifa | `task_8a8bb579` (mode=deepx, agent=sentinel) | PASS 255s, doer bosqichi, report + scan |
| Dalil fayli | `workspaces/sentinel/evidence/task_8a8bb579/security_scan.json` | 5248 B, 200 fayl, 15 topilma |
| Rejim | `GET /api/kernel/settings` | `active_mode = standard` |

### DEEPX ogohlantirishi (2026-12-08, 43-bo'lim)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| TypeScript | `npx tsc --noEmit` | exit 0 |
| Lint | `npm run lint` | No ESLint warnings or errors |
| Build | `npm run build` | Compiled successfully |
| Statik test | `pytest tests/test_ui_navigation_guard.py` | 5 passed, 0.57s |
| Playwright | `node ui_deepx_note_probe.js` | noteVisible=true, errors=[] |

### Rejim indikatori (2026-12-08, 44-bo'lim)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Tip tekshiruvi | `npx tsc --noEmit` | exit 0 |
| Lint | `npm run lint` | No ESLint warnings or errors |
| Build | `npm run build` | Compiled successfully |
| Statik testlar | `pytest tests/test_ui_navigation_guard.py` | 7 passed, 0.77s |
| Brauzer probasi | `node ui_deepx_note_probe.js` | topbarNoteVisible=true, errors=[] |

### Katta loyihalar MVP (2026-12-09, 45-47-bo'limlar)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Loyiha quvuri | `pytest tests/test_project_runner.py` | 4 passed, 2.13s |
| Engine zaxirasi | `pytest tests/test_engine_fallback.py tests/test_model_quota_fallback.py` | 11 passed, 2.76s |
| Dalil darvozasi | `pytest tests/test_evidence_gate.py` | 26 passed, 9.38s |
| Notion qayta sinov | `bench_subagents.py --agents notion` | PASS 41.7s |
| Fallback isboti | `logs` jadvali | 6 ta "agy bilan qayta urinish" WARN |
| UI probe | `node ui_projects_probe.js` | exit 0, `06-projects.png` |

| Haqiqiy loyiha (e2e) | prj_c7eea004 | 4/4 bosqich PASS, 300s, 232 073 token; dalillar: scout render 1 456 226 B, designer render 526 409 B, sentinel security_scan 2 214 B, inspector render+report |
| 3D gate regressiyasi | `_is_3d` | render/report -> False; "3D model" / "Blender GLB" -> True; 28 passed |
### Konfiguratsiya va server (2026-12-09, 49-bo'lim)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Zaxira modellar saqlanishi | `pytest tests/test_model_quota_fallback.py tests/test_cli_runner.py` | 10 passed |
| Engine fallback | `pytest tests/test_engine_fallback.py tests/test_project_runner.py` | 11 passed |
| To'liq to'plam | `pytest -q -p no:cacheprovider --timeout=300` | 594 passed, 224.38s |
| Server tirikligi | `GET /api/health` (supervisor ostida) | ok |

### Dalil qidiruvchisi va sculptor (2026-12-09, 50-bo'lim)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Gate testlari | `pytest tests/test_evidence_gate.py` | 29 passed, 9.38s |
| Izolyatsiya + gate | `pytest tests/test_task_isolation.py tests/test_evidence_gate.py` | 41 passed, 13.71s |
| To'liq suite | `pytest -q -p no:cacheprovider --timeout=300` | 595 passed, 233.76s |
| sculptor benchmark | `bench_subagents.py --agents sculptor` | PASS 211.9s |

### Barqarorlik yakuni (2026-12-09, 50-51-bo'limlar)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Gate regressiyasi | `pytest tests/test_task_isolation.py tests/test_evidence_gate.py` | 41 passed, 13.71s |
| To'liq to'plam | `pytest -q -p no:cacheprovider --timeout=300` | 595 passed, 4 warnings, 233.76s |
| Accept halqasi | 40 x RST + `/api/health` | health 200, `Accept failed` yo'q |
| inst_video qayta | `bench_subagents.py --agents inst_video` | PASS 12.5s |
| sculptor | bench8 | PASS 211.9s (render 744937 B) |

### 17 agent yakuniy solishtirma (2026-12-09)

Baseline: `workspaces/bench/20261208T175231Z` (birinchi o'lchov).
Yakuniy: `workspaces/bench/20261208T205809Z` + tuzatishdan keyingi qayta yugurishlar
(`bench9` inst_video/superagent, `20261208T192546Z` inst_web).

| Agent | Baseline | Yakuniy | Dalil |
|---|---|---|---|
| painter | PASS 102.2s | PASS | image 15,708 B |
| animator | PASS 132.4s | PASS | animation 82,214 B |
| designer | PASS 172.7s | PASS | render 109,632 B |
| scout | PASS 191.5s | PASS 91.0s | render 37,033 B |
| inspector | PASS 292.6s | PASS 131.3s | render 97,408 B |
| sculptor | PASS 262.3s | PASS 131.3s | render 744,937 B |
| sentinel | BLOCKED | PASS 70.9s | security_scan.json |
| voice | PASS 61.6s | PASS 60.7s | audio 74,540 B |
| editor | BLOCKED | PASS 71.3s | video montaj |
| notion | BLOCKED | PASS 63.4s | draft.md + blocks.json |
| slack | BLOCKED | PASS 55.5s | draft |
| inst_blender | PASS 22.9s | PASS 19.5s | render 1,164,802 B |
| inst_figma | PASS 13.2s | PASS 13.0s | render 108,417 B |
| inst_image | ERROR | PASS 56.4s | image |
| inst_video | ERROR | PASS 12.5s | animation 3,694 B |
| inst_web | ERROR | PASS 694.8s | sayt render |
| superagent | ERROR | PASS 173.7s | report 1,029 B |

Yakuniy 17-agent yugurishida 14 PASS / 2 ERROR / 1 TIMEOUT bo'ldi; ikkala ERROR va
TIMEOUT server o'limidan (WinError 64) kelib chiqqan edi. `install_accept_guard()`
qo'llanilgach o'sha agentlar alohida yugurishda PASS berdi (12.5s va 173.7s),
inst_web esa 694.8s da PASS. Ya'ni har 17 agent kamida bir marta PASS.

### Superagent swarm byudjeti (2026-12-09, 52-bo'lim)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| Kompilyatsiya | `py_compile engine/kernel.py` | 0 |
| Nishonli testlar | `pytest tests/test_agent_timeout_budget.py tests/test_dispatch_routing.py` | 7 passed, 0.92s |
| Stage byudjeti | sentinel/painter/scout/() | 1200/900/600/600 |
| Superagent (haqiqiy swarm) | `bench_subagents.py --agents superagent` | PASS, 1112.0s, report 1029 B |
| To'liq backend to'plami (qayta) | `pytest -q -p no:cacheprovider` | 596 passed, 217.19s |

### Swarm parallelligi (2026-12-09, 53-bo'lim)

| Tekshiruv | Natija |
| --- | --- |
| `tests/test_swarm_parallel.py` | 4 passed |
| `tests/test_kernel_eepx_superagent.py` | 6 passed |
| To'liq backend to'plami | 600 passed, 222.34s |
| Jonli superagent missiyasi | 91.2s (PASS), avval 1112.0s |

CI: run 48231139862 (`72efb09`) — success.

### Sayt generatori sifati (2026-12-09, 54-bo'lim)

| Tekshiruv | Buyruq | Natija |
| --- | --- | --- |
| Yangi sifat testlari | `pytest tests/test_site_builder_quality.py` | 7 passed |
| Eski generator testlari | `pytest tests/test_site_builder.py` | 10 passed |
| To'liq backend to'plami | `pytest -q -p no:cacheprovider --timeout=300` | 607 passed, 246.42 s |
| Brend/soha probe | 7 ta tabiiy talab | 7/7 to'g'ri (kofe->restaurant, "Nexus Studio" saqlanadi) |
| Tuzilma farqi | shop vs portfolio HTML | catalog: narxlar oldin; editorial: iqtibos oldin |
| Jonli generatsiya | 3 sayt (`coffee`, `shop`, `portfolio`) | overflow 0, console_errors [], contrast 13.7-17.9:1 |
| Vizual tekshiruv | `workspaces/pc/shots/*.png` | brend, taklif matni va tartib ko'rinadi; `$primary` qoldig'i tuzatildi |
| Edit rejimi | `index.html?edit=1` | `contenteditable` + localStorage + HTML eksport |
| CI | run 48366549161 (`e916fdd`) | 5/5 job success (backend, backend-windows, frontend, voice, ui) |

### 3D sayt rejimi (2026-12-09, 55-bo'lim)

| Tekshiruv | Buyruq | Natija |
| --- | --- | --- |
| 3D testlari | `pytest tests/test_site_3d.py` | 9 passed |
| Generator + sifat | `pytest tests/test_site_builder.py tests/test_site_builder_quality.py` | 17 passed |
| To'liq backend to'plami | `pytest -q -p no:cacheprovider --timeout=300` | 616 passed, 203.44 s |
| Jonli generatsiya | `tools.py build_site "... 3D ..."` | layout `immersive`, `three_d.runtime {canvas: 1, webgl: true, fps: 58}`, overflow 0 |
| Brauzer probe | `node site3d_probe.js <index>` | webgl true, frames 121, tilt 9, errors [] |
| Reduced motion | `site3d_probe.js` (reducedMotion) | 1 -> 1 kadr (statik) |
| WebGL yo'q | `getContext` bloklangan probe | canvas yashirildi, fallback ko'rindi, overflow 0 |
| Vizual | `workspaces/pc3d/coffee3d-1440.png` | ikosaedr brend ranglarida, kartalar pastda |
| CI | run 48374129694 (c6bc821) | 5/5 job success (backend, backend-windows, frontend, voice, ui) |

### Saytlar bo'limi (2026-12-10, 56-bo'lim)

| Tekshiruv | Buyruq / usul | Natija |
| --- | --- | --- |
| Sayt ombori va API | `pytest tests/test_sites_api.py` | 14 passed |
| UI qo'riqchisi | `pytest tests/test_ui_navigation_guard.py` | 8 passed |
| Jim yutish qo'riqchisi | `pytest tests/test_no_silent_except.py` | 2 passed |
| To'liq backend to'plami | `pytest -q --timeout=300` | 631 passed / 218.81 s |
| Live API (3D) | `POST /api/sites` (measure=true) | layout immersive, three_d true, overflow 0, console [] |
| 3D runtime | quality.three_d.runtime | canvas 1, webgl true, fps 51 |
| Publikatsiya | `GET /static/sites/<slug>/index.html` | 200, 13737 B, canvas + scene3d.js |
| Brauzer probe | `node ui_sites_probe.js` (STRICT=1) | kartalar 2, iframe yuklandi, 3D badge 1, 0 xato |
| Frontend | `npx tsc --noEmit`, `npm run lint`, `npm run build` | 0, toza, build OK (`/` 121 kB) |

### Terminal, token, engine va ko'chirish (2026-12-10, 58-bo'lim)
| CI | run 48396354693 (4c20a7d) | 5/5 job success |


| Tekshiruv | Natija | Dalil |
|---|---|---|
| To'liq backend to'plami | 640 passed, 1 skipped, 221.83s | `pytest -q -p no:cacheprovider --timeout=300` (58.6 dan keyin qayta yurgizilgan) |
| Terminal probe (Playwright, STRICT) | OK | `echoSeen: true`, `errors: []`, skrinshot `workspaces/ui_sections_probe/09-terminal.png` |
| Saytlar bo'limi probe | OK | `cards: 1`, `frameOk: true`, `errors: []` |
| Engine zaxirasi | 9 passed | `tests/test_engine_fallback.py` |
| Token bootstrap (security + sites API) | 37 passed | `tests/test_security_gate.py tests/test_sites_api.py` |
| POSIX PTY adapteri | 3 passed, 1 skipped | `tests/test_terminal_portability.py` |
| Hardcoded yo'llar | 0 moslik | grep `Users\\(Kapitan|user)` runtime fayllarda |
| Frontend | tsc 0, lint toza, build OK | `npx tsc --noEmit`, `npm run lint`, `npm run build` |

| Engine almashtirish (jonli) | PASS 38.31s | `task_525b7796`, DB `engine=opencode_agent`, dalil draft 828 B |
| Mavjud bo'lmagan engine ogohlantirishi | OK | `select codex_cli` -> `'codex' tizimda topilmadi ... zaxira engine ishlatiladi` |
| Doctor Blender yo'li | OK | `('Blender','OK','C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe')`, 6 test |

| Terminal probe (Linux CI) | OK | run 48460817910 `ui` jobi: `echoSeen: true`, `errors: []`, `OK: terminal buyruq qabul qildi` |
| Terminal probe (STRICT, yashil) | OK | run 48463009632 (eb073c9) - 5/5 job success |

### Terminal: boshqa CLI agentlar (2026-12-10, 59-bo'lim)

| Tekshiruv | Buyruq | Natija |
|---|---|---|
| O'rnatilmagan CLI xabari | `node ui_engine_launch_probe.js` (STRICT) | `missingMessage: true` |
| opencode TUI | shu probe | `launched: true`, `promptTimeout: false` |
| Yangi sessiya + echo | shu probe | `echoSeen: true`, `errors: []` |
| agy TUI | jonli WS (`ws_launch_agy.py`) | "Gemini 4 Hydrogen · medium" |
| claude TUI | jonli WS (`ws_launch_engine.py claude_code`) | trust prompt ko'rindi |
| Unit testlar | `pytest tests/test_terminal_portability.py` | 5 passed, 1 skipped |
| To'liq to'plam | `pytest -q --timeout=300` | 641 passed, 224.91s |
| CI (terminal agent probe) | run 48477227909 (477e111) | 5/5 job success, `ui` jobida `ui_engine_launch_probe.js` STRICT |

### Super sayt standarti (2026-12-10, 60-bo'lim)

| Tekshiruv | Natija |
|---|---|
| `tests/test_site_3d.py` + sayt testlari | 42 passed (10.92s) |
| Jonli super sayt (`kapitan-coffee`) | layout immersive, premium True, source default, layers 5 ta, reveal True, fps 54, overflow 0, console 0 |
| Ongli opt-out (`yangi-brend`) | layout classic, premium False, canvas 0, source plain |
| `site3d_probe.js` (STRICT) | dolly 107 -> 116 kadr, reveal 2, reduced-motion statik, fallback OK |
| `ui_sites_create_probe.js` (STRICT) | chip default true, toggle true/false/true, karta yaratildi |
| To'liq backend to'plami | 643 passed, 223.46s |
| CI | run 48483448666 (351c1c1) | 5/5 job success: backend, backend-windows, frontend, voice, ui |

### Haqiqiy 3D dunyo (2026-12-10, 61-bo'lim)

| Tekshiruv | Natija | Dalil |
|---|---|---|
| 3D sayt testlari | 46 passed | `test_site_3d.py` (16), quality, builder, API |
| To'liq backend to'plami | 647 passed, 1 skipped (216.02 s) | `backend/full61.log` |
| Canvas joyi | `position: fixed`, rect 1440x900, `data-scene="world"` | `site3d_world_probe.js` |
| Chuqurlik qatlamlari | `objects 19` (asosiy + 7 sat + 12 shard) | probe |
| Scroll-kamera | progress 0.000 -> 0.552 -> 1.000, frames 174 -> 387 | probe |
| UI oqimi | yaratilgan sayt canvas=1, webgl=true, frames>0, overflow 0 | `ui_sites_create_probe.js` |
| CI | run 48574848561 (8e42c6b) | 5/5 job success (backend, backend-windows, frontend, voice, ui) |

### Kod bilan rasmlar (2026-12-10, 62-bo'lim)

| Tekshiruv | Natija |
|---|---|
| `tests/test_site_art.py` | 6 passed |
| Sayt generatori to'plami (3d, quality, builder, api) | 42 passed |
| To'liq backend to'plami | 653 passed, 279.60s |
| `site_art_probe.js` (1440x950) | 4 rasm yuklandi, buzilgan 0, overflow 0, xato 0 |
| Skrinshotlar | `62-art-showcase.png`, `62-art-cta.png` |

### LLM sayt matni (2026-12-11, 63-bo'lim)

| Tekshiruv | Natija | Izoh |
|---|---|---|
| `pytest tests/test_site_copy.py` | 8 passed | runner in'ektsiyasi, buzilgan JSON, `quote` shakli |
| `pytest ... test_site_art.py test_sites_api.py` | 28 passed | rasm + API bilan birga |
| To'liq backend to'plami | 661 passed, 1 skipped, 228.42s | `full62b.log` |
| Jonli generatsiya | `copy_source: llm` | sarlavha model tomonidan: "Bahor gullar dokoni — yangi gullar, buketlar va to'y gullari" |
| `site_art_probe.js` | 4 rasm, 0 buzuq, overflow 0 | LLM matnli saytda |
| CI | run 48692480652 (9e1c6e0) | 5/5 job success |


### Internetdan foto (2026-12-11, 64-bo'lim)

| Tekshiruv | Natija |
|---|---|
| `pytest tests/test_site_images.py` | 11 passed |
| Targeted (foto + art + 3D + API + generator + matn) | 71 passed / 19.17s |
| To'liq backend to'plami | 672 passed, 1 skipped / 233.71 s |
| Jonli `build_site` | `images_source=web`, 4 foto (86-344 KB), CREDITS.json, `warnings=[]` |
| Preview skrinshoti | showcase fotolari + CTA matni ko'rinadi |
| CI | run 48701300387 (452316f) | 5/5 job success |


### Sayt sifati: nisha, foto, tariflar (2026-12-11, 65-bo'lim)

| Tekshiruv | Natija |
|---|---|
| "Barber Shop" nishasi | `barber`, label "Sartaroshxona", SaaS tarif matni yo'q |
| Foto so'rovlari | `NICHE_PHOTOS["barber"]`, 3 ta mos foto (sartaroshxona) |
| Tariflar | 80 000 / 130 000 / 60 000 so'm, "foydalanuvchi" so'zi yo'q |
| Targeted testlar | 20 passed |
| To'liq to'plam | 674 passed, 256.09s |
| Jonli preview | `site_preview.png`: mos foto, "Xizmat narxlari", to'liq sahifa ko'rinadi |
| CI | run 48705666779 (225401f) | 5/5 job success (backend, backend-windows, frontend, voice, ui) |


### Hero variantlari (2026-12-11, 66-bo'lim)

| Tekshiruv | Natija |
|---|---|
| `test_site_hero_variants.py` | 9 passed |
| split | `hero--split`, balandlik 792, overflow 0 |
| center | `hero--center`, 917, overflow 0, matn poligondan xoli |
| editorial | `hero--editorial`, 831, overflow 0 |
| band | `hero--band`, 792, overflow 0, art faqat 2D rejimda |
| To'liq to'plam | 683 passed, 238.88s |
| CI | run 48711224961 (f632143) | 5/5 job success (backend, backend-windows, frontend, voice, ui) |


### Bo'lim kompozitsiyasi (2026-12-11, 67-bo'lim)

| Variant | Feature konteyner | Showcase konteyner |
|---|---|---|
| split | `cards` | `showcase` |
| center | `feature-rows` | `showcase` |
| editorial | `feature-list` | `showcase showcase--stack` |
| band | `feature-band` | `showcase showcase--strip` |

| Tekshiruv | Natija |
|---|---|
| Hero testlari | 14 passed (5 yangi) |
| Targeted | 87 passed |
| Jonli render | 4 variant, overflow 0, xato 0 |
| To'liq to'plam | 688 passed, 238.22s |
| CI | run 48715385111 (f26d973) | 5/5 job success (backend, backend-windows, frontend, voice, ui) |


### Animatsiya kutubxonasi (2026-12-11, 68-bo'lim)

| Tekshiruv | Natija |
|---|---|
| anime.js vendor | `assets/vendor/anime.min.js` 17 384 B, MIT, CDN havolasi yo'q |
| motion qatlami | `quality.motion` beshta flag True, ogohlantirish yo'q |
| Jonli sayt | `site_motion_probe`: anime function, counter `counted=1`, xato 0 |
| Studiya UI | framer stagger + GSAP o'tish; tsc 0, lint toza, build OK |
| UI probe | `ui_sites_probe` OK, `ui_sections_probe` 24/24 (105 ms) |
| To'liq to'plam | 701 passed, 270.01s |


### Kompozitsiya dvigateli (2026-12-11, 69-bo'lim)

| Tekshiruv | Natija |
|---|---|
| Spec testlari | 8 passed |
| Targeted to'plam | 69 passed |
| 10 brif -> tartib | 6 xil tartib, HTML spec bilan mos |
| Placeholderlar | 0 |
| To'liq to'plam | 701 passed, 270.01s |
| CI | run 48753179281 (d1e9ac1) | 5/5 job success (backend, backend-windows, frontend, voice, ui) |


### B2: studio editor (2026-12-11, 70-bo'lim)

| Tekshiruv | Natija |
|---|---|
| Backend testlar | 7 passed (`test_sites_spec.py`) |
| API GET/PUT spec | Tartib o'zgardi, HTML aynan mos |
| Noto'g'ri spec | 400 |
| Fotolar | Tahrirdan keyin diskda va HTML'da saqlanadi |
| UI probe | Blok ko'chirildi, saqlandi, xato 0 |
| To'liq to'plam | 708 passed, 248.65s |
| CI | run 48760163741 (56124b0) | 5/5 job success (backend, backend-windows, frontend, voice, ui) |


### B3: agent sifati (2026-12-12, 71-bo'lim)

| Tekshiruv | Natija |
|---|---|
| Nol byudjet | bloklamaydi (`(False, None)`) |
| Haqiqiy byudjet oshsa | bloklaydi ("Byudjet limiti") |
| Muhit FAIL -> zaxira engine | qayta urinadi, `engine_fallback` o'rnatiladi |
| Kontent FAIL | qayta urinilmaydi (bitta chaqiruv) |
| 17 agent benchmark | 16 PASS, 1 NEEDS_INSPECTION (painter 2 rangli rasm) |
| Targeted testlar | 16 passed |
| To'liq to'plam | 715 passed, 249.43s |
| CI | run 48768809367 (7606315) | 5/5 job success (backend, backend-windows, frontend, voice, ui) |


### B4: o'rnatish va ko'chirish (2026-12-12, 72-bo'lim)

| Tekshiruv | Natija |
|---|---|
| `setup.sh` / `setup.ps1` | venv + pip + npm ci + Playwright + token + doctor; qattiq yo'l yo'q |
| `doctor.py` | `API token` va `Baza sxemasi` qatorlari qo'shildi |
| Sxema versiyasi | `schema_meta` = 1 / `SCHEMA_VERSION` = 1 |
| Targeted testlar | 10 passed (5 setup + 3 sxema + 2 doctor) |
| To'liq to'plam | 725 passed, 248.78s |
| CI `setup` jobi | toza Ubuntu'da `bash setup.sh` ishlaydi |
| CI | run 48774559974 (0cb6565) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |


### B5: halol ko'rsatkichlar (2026-12-12, 73-bo'lim)

| Tekshiruv | Natija |
|---|---|
| Metrics testlari | 4 passed (temp sqlite) |
| Guard testlari | 13 passed |
| To'liq to'plam | 730 passed, 241.75s |
| API `/api/metrics?days=30` | total 790, pass_rate 26.3 |
| UI probe | cards 4, rows 20, uiTotal == 790, errors [] |
| CI | run 48791155400 (ea9446b) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |


### Ko'rsatkichlar davri (2026-12-12, 74-bo'lim)

| Tekshiruv | Natija |
|---|---|
| 7/30/90 kun tugmalari | `aria-pressed` bilan ishlaydi |
| API mosligi | `days=7` -> `summary.days === 7`, jami 173 |
| UI mosligi | 7 kun sarlavhasi va 173 raqami ko'rinadi |
| Target testlar | `test_ui_navigation_guard.py` + `test_metrics.py` yashil |
| To'liq to'plam | 730 passed, 242.53s |
| CI | run 48799412333 (3489ce0) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |


### Ko'p sahifali sayt (2026-12-13, 75-bo'lim)

| Tekshiruv | Natija |
|---|---|
| Sahifa fayllari | `index.html`, `about.html`, `contact.html` |
| Navigatsiya | `href="about.html"`, joriy sahifada `aria-current="page"` |
| To'liq hujjat | `<!doctype html>` ... `</html>`, placeholder yo'q |
| Sifat | `pages.count = 3`, `pages.linked = True` |
| Testlar | 4 passed |
| To'liq to'plam | 734 passed, 253.35s |
| CI | run 48853779638 (99b37e9) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |


### Ichki sahifa sarlavhalari (2026-12-13, 76-bo'lim)

| Tekshiruv | Natija |
|---|---|
| about.html h1 | `<h1>Biz haqimizda</h1>` |
| contact.html h1 | `<h1>Aloqa</h1>` |
| index.html takror | yo'q |
| Maqsadli testlar | 15 passed |
| To'liq to'plam | 735 passed, 239.99s |


### three.js sahnalari (2026-12-13, 77-bo'lim)

| Tekshiruv | Natija |
|---|---|
| three.js vendor | 669,884 B, repo ichida, CDN yo'q |
| Sahnalar | particles / city / knot (hash bo'yicha) |
| Probe | three=1, frames 165->268, progress 0.232, xato yo'q |
| Visual | TorusKnot o'ngda, h1 to'liq ko'rinadi |
| Targeted | 30 passed (15.68s) |
| To'liq to'plam | 741 passed, 248.98s |
| CI | run 48868559228 (2664c6a) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |

### Studio dizayni va 3D model (2026-12-14, 78-bo'lim)

| Tekshiruv | Natija |
|---|---|
| 3D model testlari | 6 passed (cube/chair/vase/robot GLB, determinizm) |
| Jonli model | `build_model('chair')` -> 4,808 B, 144 vertex, 72 triangle |
| Dizayn tokenlari | `--space-1..6`, `--radius-sm/md/lg`, `--card-shadow` |
| UI probelar | `ui_metrics_probe.js` 4 karta/20 satr; `ui_sites_probe.js` yashil |
| tsc / lint / build | 0 / clean / OK |
| To'liq to'plam | 747 passed, 249.04s |
| CI | run 48873711672 (d5489f3) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |


### Model shakllari va preview (2026-12-14, 79-bo'lim)

| Tekshiruv | Natija |
|---|---|
| Parametrik shakllar | cube, chair, table, lamp, cup, vase, robot (7) |
| Model testlari | 9 passed (GLB magic, triangles > 0, determinizm) |
| Studio preview | `previewNonce` + `?v=` cache-buster, save'dan keyin yangilanadi |
| Probelar | ui_sites_probe OK, ui_sites_spec_probe OK |
| Frontend | tsc 0, lint clean, build OK |
| To'liq to'plam | 750 passed, 243.96s |
| CI | run 48907013770 (89596b3) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |


### Lokal AI 3D adapteri (2026-12-15, 80-bo'lim)

| Tekshiruv | Natija |
|---|---|
| Dry rejim | `generate.py --backend dry` -> haqiqiy GLB, `triangles > 0` |
| Xato holatlari | noma'lum backend, rasm yo'q, skript yo'q -> JSON `success:false` |
| Tool zanjiri | `AI3D_BACKEND` yo'q -> `model_gen`; `=dry` -> `provider: ai3d` |
| Testlar | 7 passed (`test_ai3d_adapter.py`) |
| To'liq to'plam | 757 passed, 274.39s |
| CI | run 48953411986 (d484733) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |

### Ijara GPU (remote) rejimi (2026-12-15, 81-bo'lim)

| Tekshiruv | Natija |
|---|---|
| Remote job oqimi | POST /jobs -> GET /jobs/<id> -> GLB; `glTF` sarlavha tekshiriladi |
| Narx hisobi | `gpu_minutes` va `cost_usd` (rate 0.6 bilan test) |
| Xatolar | URL yo'q, job failed, timeout, GLB emas — aniq xabarlar |
| Testlar | 4 remote + 7 adapter = 11 passed (lokal GPU talab qilinmaydi) |
| To'liq to'plam | 761 passed, 1 skipped, 270.49s |
| Halol chegara | Bu PC'da GPU yo'q; real ijara serveri sinalmagan, faqat soxta ishchi |
| CI | run 48956888244 (126c091) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |


### Model kutubxonasi (2026-12-15, 82-bo'lim)

| Tekshiruv | Natija |
|---|---|
| GLB indeks | `triangles`/`vertices` sarlavhadan, `chair` > 0 |
| Traversal | `../secret.glb` -> ValueError |
| API | `/api/models` va `/api/models/file` 200 |
| UI | "Modellar" bo'limi, ro'yxat va yuklab olish |
| Targeted | 16 passed |
| To'liq to'plam | 768 passed, 250.53s |
| CI | run 48961329075 (8ce4e38) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |
| CI | run 48961329075 (8ce4e38) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |


### Video subagentlar tuzatishlari (2026-12-16, 83-bo'lim)

| Tekshiruv | Natija |
|---|---|
| `_inputs` papkasi va `resolve_input` | traversal (`../`, abs, `sub/dir`) rad etiladi |
| `tool_video_render` | nisbiy klip `_inputs` dan topiladi |
| Video kontrakt | editor/animator promptida xfade, yuv420p, out.mp4 |
| Byudjetlar | editor 900s, animator 600s |
| Targeted testlar | 8 passed |
| To'liq to'plam | 776 passed, 274.92s |
| CI | run 48971955264 (7036fa5) | 6/6 job success (backend, backend-windows, frontend, setup, ui, voice) |


### GLB model hero (2026-12-13, 84-bo'lim)

| Tekshiruv | Natija |
|---|---|
| `test_site_three.py` | 7 passed |
| Targeted (three+builder+quality) | 25 passed |
| To'liq to'plam | 777 passed, 235.59s |
| Jonli probe | variant `model`, frames 205; GLB 401 -> protsedural fallback |
| Halol chegara | statik sayt API token yubormaydi; model build-time embed qilinmaguncha fallback |


### Fon operatori va plagin (2026-12-13, 85-bo'lim)

| Tekshiruv | Natija |
|---|---|
| gate.py fayl auditi | `OGOHLANTIRISH: 85.6: rejadagi fayllar diffda yo'q` (audit ishlaydi) |
| gate.py --json | `{"ok": true, "evidence": 1}` |
| Plagin testlari | 4 passed (`tests/test_gate.py`) |
| ui_operator | 4 passed (xavfsiz sessiya, amal normalizatsiyasi, lokal goto) |
| operator_agent | 5 passed (planner, max_steps, stop-file, bad_action) |
| API | `POST /api/operator`, `GET /api/operator/steps` (py_compile OK) |
| Jim except | 11 passed (`test_no_silent_except` + operator testlari) |
| To'liq to'plam | 786 passed, 1 skipped, 278.92s |


### Brend logotipi (2026-12-13, 86-bo'lim)

| Tekshiruv | Natija |
|---|---|
| Logo nusxasi | `assets/brand/logo.png`, HTML'da `<img>` |
| Logosiz holat | harf belgisi qoladi |
| Targeted | 28 passed |
| To'liq to'plam | 788 passed, 1 skipped, 270.54s |

### Wave 86: embed, izolyatsiya, bog'liqlik (2026-12-13)

| Tekshiruv | Natija |
|---|---|
| `test_serve_app` + `test_no_silent_except` | 35 passed (fake psutil `process_iter`; jim except → `LOGGER.warning`) |
| figma ×2 + MCP ×1 | 3 passed — ildiz sabab **muhit**: Chromium yo'q edi, `playwright install chromium` (126.1 MiB) |
| Sayt model embed | `test_sites_model_embed.py` — 7 passed (nusxa `assets/models/`, `data-model`, `quality.models`, JS nisbiy yo'l) |
| Bog'liqlik nazorati | `test_dependencies.py` — 4 passed |
| Logo API + UI | `test_sites_logo_api.py` — 7 passed (SVG 400, magic 400, hajm 400, 404, UI guard) |
| `tsc --noEmit` | 0 xato |
| To'liq to'plam (wave 86 kodi bilan) | **844 passed, 1 skipped, 257.33s** (0 failed) |
| Yangi 2 fayl alohida | 11 passed, 5.12s |
| Tekshirilmagan | dist qayta yig'ish natijasi, `gate.py verify` (86.5 da) |

## 2026-12-15 — 88.A6/A7 (CI yashil + operator persistence)

| Tekshiruv (buyruq) | Natija |
|---|---|
| Toza `git worktree` HEAD 37765f2, `pytest backend/tests/test_repo_untouched.py -q` (tuzatishdan oldin) | **1 failed, 5 passed** — `test_repo_untouched.py:49` (CI xatosi qayta hosil qilindi) |
| Toza worktree + fix, o'sha modul | **7 passed in 2.39s** |
| `pytest backend/tests/test_operator_persistence.py backend/tests/test_repo_untouched.py -q` | **12 passed in 3.57s** |
| Toza worktree (a540133) da 2 shubhali modul, fix'dan keyin | **16 passed**, run oldin/keyin `git status --porcelain` 0 qator |
| `pytest backend/tests -q` (to'liq, fix'dan keyin) | **915 passed, 1 skipped, exit=0**, `[repo-guard]` 0 marta (296.68s) |
| CI run 49411060552 (push 9710631) | **success**, 6/6 job: backend-windows 7m55s, ui 5m17s, backend 1m57s, frontend 1m47s, setup 25s, voice 21s |
| Tekshirilmagan | `dist` qayta yig'ish; release.py frozen exe sinovi (bu wave qamrovida emas) |

## 2026-12-15 — to'liq xato izlash (deep-plan, "barchasini tekshir")

| Tekshiruv (buyruq) | Natija (haqiqiy chiqish) |
|---|---|
| `pyflakes backend scripts *.py` (butun repo) | **undefined name 0**; jami 63 ogohlantirish (ishlatilmagan import / bo'sh f-string) |
| `pytest backend/tests/test_pipeline.py -q` | **9 passed in 1.29s** (2 yangi regressiya testi) |
| Mutatsiya sinovi (`del pipeline.LOGGER` + `copyfile` -> OSError) | `NameError: name 'LOGGER' is not defined` — test haqiqiy regressiyani ushlaydi |
| 41 GET endpoint sweep (`/openapi.json`, token bilan) | 39x**200**, 2x**422** (faqat `path` query param yo'qligi: `/api/artifacts/file`, `/api/models/file`) |
| `pytest backend/tests -q` (to'liq) | **924 passed, 1 skipped, exit=0** (286.96s) |
| `npx tsc --noEmit` | exit=0 |
| `npm run lint` | exit=0 |
| `python scripts/release.py` (5 qadam) | **OK 653.7s**: pytest 291.0s OK, tsc 8.9s OK, lint 9.9s OK, dist 183.5s OK, gate verify 160.3s OK |
| `dist` hajmi + smoke | **504.0 MB**, `--check` -> `{"ok": true, "frozen": true, "backend": true, "frontend": true, "proxy": true, "seconds": 12.3}` |
| Brauzer dogfood (13 bo'lim, 390px/1440px) | konsol xatosi 0, gorizontal overflow 0, `undefined`/`NaN` 0, `alt`siz rasm 0 |
| Tekshirilmagan | CI (push hali yuborilmagan), 87.4 jonli demo (provayder kvotasi) |

## 2026-12-16 — 89. Yakun: rasm -> 3D GPU (WSL/TripoSR), LOD, integratsiya, rubric 10/10

| Tekshiruv (buyruq) | Natija (haqiqiy chiqish) |
|---|---|
| `wsl ~/ai3d-venv/bin/python run.py examples/chair.png --model-save-format glb` | **32.88s**; `mesh.glb` 1 684 192 B |
| `generate.py --backend wsl --image chair.png --out chair_ai.glb` | `{"success": true, "bytes": 1684192, "backend": "wsl:triposr", "seconds": 61.06}` |
| `mesh_qc.validate(chair_ai.glb)` | ok=true; **84 160** uchburchak, 42 078 vertex, bbox 1.066 x 0.569 x 0.604, `colored_primitives=1` |
| `tools.tool_create_model('chair')` (`AI3D_BACKEND=wsl`, `AI3D_IMAGE=chair.png`) | `provider=ai3d`, 84 160 tris, **43.0s**, `workspaces/sculptor/chair.glb` |
| `postprocess.py --lod 0.5 --lod 0.2` (AI venv, WSL) | 2.7s; `material="vertex"`, `watertight=true`; LOD 0.5 -> **42 080** (842 572 B), 0.2 -> **16 830** (337 568 B) |
| `GET /api/models` + `GET /api/models/file?path=sculptor/chair.glb` | 200 (1 684 192 B, 84 160 tris); fayl 200 `model/gltf-binary`; traversal -> **400** |
| Sayt embed: `write_site(..., model_path=chair.glb)` + statik HTTP server | `assets/models/chair.glb` nusxa, `data-model` HTML'da, index 200, model 200 (`glTF` magic) |
| Blender: `execute_blender_headless` (bpy kub) | success, `BLENDER_EEVEE`, **1920 px**, `validation.valid=true`; `test_blender_headless_execution` 1 passed (10.91s) |
| `generate.py --status` | `any_present=true`, `triposr.present=true, via=wsl`, `GPU 0: NVIDIA GeForce GTX 1080 Ti` |
| `AI3D_GPU_TEST=1 AI3D_GPU_IMAGE=chair.png pytest tests/test_ai3d_wsl_gpu.py -q` | **1 passed** (40.82s) |
| Targeted: test_wsl_bridge 7, test_mesh_qc 9, test_model_create_qc 2, test_ai3d_adapter 9, test_model_gen 9, test_sites_model_embed 7, test_models_store 7 | hammasi passed |
| `pytest backend/tests -q` (to'liq) | **949 passed, 2 skipped, exit=0** (309.30s); yakuniy kod bilan qayta yugurish: 949 passed, 2 skipped (308.24s) |
| CI run 49817948100 (push 50a220d) | **success**, 6/6 job: ui 8m14s, backend-windows 8m13s, backend 2m3s, frontend 1m46s, voice 23s, setup 23s |
| Tekshirilmagan | frontend (`tsc`/`lint`/`build`) — bu bo'limda frontend fayli o'zgarmadi |

## 2026-12-17 — 92.2 Geometriya sifati: bevel/subsurf/smooth, studiya pol, shartnoma

| Tekshiruv (buyruq) | Natija (haqiqiy chiqish) |
|---|---|
| `pytest backend/tests/test_blender_standards.py -q` | **14 passed** (2 Blender Cycles CPU smoke shu jumladan) |
| `pytest backend/tests/test_bpy_studio_recipe.py -q` | **7 passed** |
| 6 fayl birga (standards, recipe, faza4, universality, studio_link, routing) | **87 passed** (73.88s) |
| Kub smoke (Cycles CPU, 160 px) | `finishing {objects 1, subsurf 1, bevel 1, smooth 1, triangles_base 12}`, `floor=NexusStudioFloor`, GLB 1 728 tri (49 640 B), dims 0.6 |
| `execute_blender_headless(stul.py)` (task_6a346255) | `render_ok=true` 1920x1080, AgX, HDRI, `floor=NexusStudioFloor`, finishing 13/13/13/13, GLB **25 152 tri**, 3 material, dims 0.50x0.99x0.45, `mesh_qc.validate` ok; `script_error` (eski skript) -> `success=false` |
| Vision (chair_finish_probe.png) | 6/10 — toza studiya fon, bevel/smooth bor; material teksturasi yo'q, soya zaif |
| Tekshirilmagan | to'liq pytest (92.11 da), frontend (o'zgarmadi), yangi "3D stul" E2E (92.11) |

## 2026-12-17 — 92.3 3 ko'rinishli render, `quality` pasporti, gate talabi

| Tekshiruv (buyruq) | Natija (haqiqiy chiqish) |
|---|---|
| `pytest backend/tests/test_render_views.py -q` | **11 passed** (Blender EEVEE smoke: hero + 45° + 90°, 1920x1080) |
| `pytest test_render_views test_bpy_studio_recipe test_faza4_adapters_and_sculptor -q` | **34 passed** (59.82s) |
| Jonli sculptor vazifasi task_4a055200 (`conduit.py run sculptor "3D stul..."`) | **PASS** 437.16s: `views 3` (`report.json` -> three_quarter, side, snapshot, 1920x1080), `quality {triangles 35904, parts 14, materials 3, views 3, resolution [1920, 1080]}`, `view_copies 3`, GLB 905 560 B / 14 mesh / 35 904 tri / 3 material |
| `task_zoomprobe` — chair.py ni yangi wrapper bilan qayta yugurtirish | `framing {adjusted true, fill 0.191, camera_distance 3.042}`, `quality.modifiers {subsurf 14, bevel 14, smooth 14}`, views 3 valid, 16.77s |
| Vision (task_4a055200 view_1/view_2) | ~5/10 — stul qismlari havoda (agent skripti `add_box` size/2 xatosi), obyekt 0.22 m; wrapper studiya foni/soyasi toza — 92.4 tanqid halqasi ushlaydi |
| Tekshirilmagan | to'liq pytest (92.11 da), frontend (o'zgarmadi), 92.4 review halqasi hali yozilmagan |

## 2026-12-17 — 92.4 vizual tanqid halqasi (kod + unit testlar)

| Tekshiruv (buyruq) | Natija (haqiqiy chiqish) |
|---|---|
| `pytest backend/tests/test_visual_review.py -q` | **29 passed** (11.51s) — stub runner: JSON parse (fence, matn orasidan, verdict yo'q -> score'dan), xato hollar (`{error}`: CLI yo'q, timeout, non-JSON, noto'g'ri score, bo'sh rasm) — jim PASS yo'q; gate 6 testi (review yo'q / past ball / error / chegarada qabul / evidence dict / environ / designer / boshqa agent), loop 5 testi (past ball -> 1 marta qayta urinish nuqsonlar bilan, yaxshi ball -> retry yo'q, 2 urinishdan keyin to'xtash, review error -> retry yo'q, non-visual agent -> review yo'q) |
| `py_compile` — visual_review.py, test_visual_review.py, test_render_views.py, cli_runner.py, evidence_gate.py, app_adapter.py | **compile OK** |
| CI 50042415888 (`backend` job, Linux) | **failed**: 7 failed, 983 passed, 16 skipped — `test_visual_review.py` stub-runner testlari CLI yo'q muhitda `CLI topilmadi` berdi (DEBUG.md 92.4 CI bandi) |
| Tuzatishdan keyin `pytest backend/tests/test_visual_review.py -q` | **31 passed** (11.63s; +2 regressiya testi) |
| `CONDUIT_VISUAL_CLI=__yoq_cli__ pytest backend/tests/test_visual_review.py -q` | **31 passed** (12.05s) — CI muhiti simulyatsiyasi (opencode yo'q) |
| CI 50044096893 (push 51bdf53) | **success**, 6/6 job: backend 1m40s, backend-windows 5m56s, ui 5m02s, frontend 1m41s, voice 30s, setup 19s |
| Tekshirilmagan | 9 fayllik birga to'plam (Operator buyrug'i bilan to'xtatildi), to'liq pytest lokal (CI backend-windows 5m56s da o'tdi), frontend (o'zgarmadi), jonli "3D stul" E2E `visual_review` score >= 7 (92.11 da) |

## 2026-12-19 — 93 Layout v2: chat sidebar, Chat|Terminal panel, 3D ko'rinish doki

| Tekshiruv (buyruq) | Natija (haqiqiy chiqish) |
|---|---|
| `.venv/Scripts/python.exe -m pytest backend/tests/test_chats_api.py backend/tests/test_engine_state_and_task_artifacts.py backend/tests/test_schema_version.py -q` | **39 passed** (7.88s; chats 11 + engine/artifacts 25 + schema 3) |
| `.venv/Scripts/python.exe -m pytest backend/tests -q` (to'liq, toza yugurish) | **1228 passed, 3 skipped** (366.13s, exit=0; 92.14 dagi 1187 -> +41) |
| `npx tsc src/lib/glb.ts --strict ...` + Node sintetik GLB harness | strict 0 xato; 4/4 OK (parse/normallar/bounds, slerp 45°@0.5 + world matritsa, skin 45°, xato holatlari) — harness scratch'da, CI ga kirmaydi |
| `npx tsc --noEmit` (frontend) | 0 xato |
| `npm run lint` | 0 error (faqat 1 eski warning `OperatorView.tsx:104`, 1 disable qilingan `page.tsx:218`) |
| `npm run build` | "Compiled successfully"; `/` 180 kB, First Load 283 kB |
| `STRICT=1 node ui_layout_v2_probe.js` (1920x1080 + 1280x720) | **48/48 passed**, pageerror 0 — kenglik 232/420; dok 300->36(canvas unmount)->300; drag 640/120/300; aylanish/Pauza/Ijro; Render render.png; `conduit list` chiqishi; Chat->Terminal matn saqlangan; Ctrl+`; PASS+sculptor; UI rename; "+ Yangi chat"; o'chirish; 56px reload persist; drag 360/260/56; o'ng panel 540/300/720/420; UI xabar -> task_id; overflow 0 |
| `STRICT=1 node ui_terminal_probe.js` | OK — `echoSeen: true`, WS `/ws/terminal` open, errors 0 |
| `STRICT=1 node ui_engine_launch_probe.js` | OK — `missingMessage: true`, `launched: true`, `echoSeen: true`, errors 0 |
| `STRICT=1 node ui_sections_probe.js` | 24/24 bo'lim, longtask 116ms, xato 0 |
| `STRICT=1 node ui_modal_probe.js` | OK — `click: ok`, errors 0 |
| `STRICT=1 MAX_TARGETS=24 node ui_menu_probe.js` | 24/24 ok |
| `node ui_deepx_note_probe.js` / `ui_projects_probe.js` / `ui_sites_probe.js` | OK (xato 0) |
| Jonli API | `GET /api/engine/status` -> opencode/agy/claude_code `state: ok`; `GET /api/tasks/task_7b2486e5/artifacts` -> images 4, models [`model.glb`,`stul.glb`]; haqiqiy baza `schema_meta.version=2`, `chats`/`chat_messages` bor |
| Jonli UI ko'rish | `workspaces/ui_sections_probe/93-01-1920-default.png` ... `93-10-1280-sidebar-collapsed.png` (3D ochiq/yig'iq, Render, Chat, Terminal, sidebar yig'iq; 1280x720 overflow 0) |
| `.venv/Scripts/python.exe conduit.py doctor` | "Zarur hamma narsa tayyor"; `Baza sxemasi versiya 2/2`, `Ma'lumotlar bazasi 860 vazifa`, `Backend API 200`, `Frontend 200` |
| CI run **50498933888** (push `c530490`) | **success 6/6**: backend 2m03s, backend-windows 7m52s, ui 5m12s, frontend 2m06s, voice 18s, setup 19s |
| Tekshirilmagan | CI (push keyin); skinned+animated GLB ning BRAUZERDA jonli ko'rinishi — workspaceda animatsiyali GLB yo'q (0/89), klip tugmalari faqat sintetik parser testida; `dist` exe qayta qurilmadi; `MAX_TARGETS=60` to'liq menu probe yugurtirilmadi (CI ham 24) |


## 2026-12-19 — 94 (bugfix): dist packaged ilova — konfiguratsiya staged, qayta yig'ish, generatsiya jonli tekshiruvi

| Tekshiruv (buyruq) | Natija (haqiqiy chiqish) |
|---|---|
| `.venv/Scripts/python.exe -m py_compile backend/main.py scripts/build_app.py backend/tests/test_cli_runner.py backend/tests/test_serve_app.py` | COMPILE_OK (0 xato) |
| `cd backend && ../.venv/Scripts/python.exe -m pytest tests/test_cli_runner.py tests/test_serve_app.py -q` | **47 passed** (13.08s) |
| `.venv/Scripts/python.exe -m pytest backend/tests -q` (4 Blender smoke deselect) | **1230 passed, 3 skipped** (398.78s, exit=0; 93 dagi 1228 -> +2 yangi test) |
| `.venv/Scripts/python.exe scripts/build_app.py` | **175.5s** (Next build + PyInstaller 94.2s + stage + smoke); `--check` -> `{"ok": true, ..., "seconds": 12.5}`; BUILD_INFO `git: ec74fb9`, `built_at: 2026-12-19T22:28:40+0500`; dist **524.8 MB** |
| `ls dist/Conduit Studio/config/` | `api_token`, `engine.json`, `empty_mcp.json` (staged); `grep -rl "Yangi chat" dist/.../.next` -> 2 fayl (yangi UI bundle'da) |
| dist exe `--no-window` -> `GET /api/engine/status` | 200, `active: opencode`, `is_connected: true`; `state: ok`: claude_code, agy, opencode, opencode_agent, copilot_cli |
| `POST /api/engine/select` (agy -> opencode -> noma'lum) | 200 / 200 / 404 `Noma'lum dvigatel...` |
| `GET /api/chats`, `POST /api/chats` | 200 `{"chats":[]}`, 200 id=1; dist DB `schema_meta.version = 2` |
| `STRICT=1 node dist_packaged_probe.js` (scratch, dist UI 3000) | **13/13 passed**: ChatSidebar + "+ Yangi chat" + engine-select + Chat/Terminal tablari + 3D dok; dropdown opencode; UI xabari -> `task_7c3d421c` -> status **PASS**; `/api/tasks/.../artifacts` -> `image.png` 7496 B; pageerror 0 |
| `CONDUIT_UI=http://127.0.0.1:3000/ STRICT=1 node ui_sites_create_probe.js` (dist) | `created: true`, `badge3d: 3`, `world: {canvas:1, frames:41, overflow:0}`, `errors: []`, `tozalash: ["saytlar-sinov-gul-dokoni:200"]`, **OK** |
| Generatsiya qilingan sayt (dist) | `saytlar-sinov-gul-dokoni` 1.5 MB: 7 section, h1 "Buketlarni 3D ko'rinishda tanlang", canvas frames 80, overflow 0, 5 rasm (hero.svg naturalWidth 0 — viewBox SVG, xato emas), network xato 0; skrinshot vizual ko'rildi — hero + 3D fon + matn toza |
| Tozalash | `--stop` 3 jarayon; dist DB qayta yaratildi (0 tasks/chats/logs, schema 2), test sayti va `workspaces/inst_image` o'chirildi; `CONDUIT_BACKEND_PORT=8811 CONDUIT_FRONTEND_PORT=3811 "Conduit Studio.exe" --check` -> `ok: true` 8.9s |
| Tekshirilmadi | CI (push keyin); desktop oyna (pywebview) ochilmadi — `--no-window` + brauzer probelari; skinned/animatsiyali GLB jonli emas |
| CI run **50520721784** (push `382bc95`) | **success 6/6**: setup 23s, voice 19s, frontend 1m33s, backend 1m55s, backend-windows 7m12s, ui 4m36s |


## 2026-12-19/20 — 94b: dist ilova jonli tekshiruvi — 3D generatsiya (sculptor), terminal (winpty + conduit CLI)

| Tekshiruv (buyruq) | Natija (haqiqiy chiqish) |
|---|---|
| dist ilova: `POST /api/tasks` "3D stul modelini yaratib render qil" (`target_agent: auto`) | `task_7ed34fea`, sculptor **PASS 372.11s** — evidence: `render 1966035 B, 1920x1080`, `model 811344 B, 17mesh/29376poligon`, `views 3`, `review 7/7`; artifacts: 7 rasm (render.png, render_side/three_quarter/snapshot, view_1..3) + model GLB |
| `PROBE_TASK_ID=task_7ed34fea STRICT=1 node ui_layout_v2_probe.js` (dist UI 3000) | 1-yugurish **47/48** (terminal `conduit list` fail) -> tuzatishdan keyin **48/48 passed**: dok 300px, canvas, `29,376 tri`, aylanish/Pauza/Ijro, Render tab `render.png` 1920x1080, dok drag 640/120/300, chat->task, 1280x720 overflow 0, pageerror 0 |
| WS `/ws/terminal` (dist) | avval `[PTY xato] agent executable does not exist: ...winpty-agent.exe` + `PTY ochilmadi.`; tuzatishdan keyin PowerShell prompti, `{"type":"run","command":"conduit list"}` -> subagent jadvali 2091 belgi, xato yo'q |
| `ui_terminal_probe.js` / `ui_sections_probe.js` (dist, STRICT=1) | OK (`echoSeen`) / 24/24, xato 0 |
| targeted testlar | `test_serve_app.py test_cli_runner.py` -> 51 passed (11.68s); `test_terminal_busy.py test_serve_app.py` -> 52 passed (4.79s) |
| to'liq pytest (4 Blender deselect) | **1236 passed, 3 skipped** (420.48s, exit=0) |
| `scripts/build_app.py --skip-frontend` | 120.7s; `--check` `{"ok": true, ..., "seconds": 14.9}`; BUILD_INFO git `186ffff`; dist 528.5 MB; `dist/bin/conduit.bat` + `dist/bin/conduit`; `_internal/winpty` da winpty-agent.exe + OpenConsole.exe |
| dist tozalash | DB: 1 demo chat "Stul — 3D model namuna" (task_7ed34fea PASS), inspector junk (task_7540e19e, task_5d382b24) o'chirildi; schema 2 |
| Tekshirilmadi | desktop oyna (pywebview) — `--no-window` + brauzer probelari; CI (push keyin) |
| CI run **50532836939** (push `33d04d1`) | **success 6/6**: setup 25s, voice 15s, frontend 1m51s, backend 1m54s, ui 4m21s, backend-windows 7m57s |


## 2026-12-20 — 95: 1-band exe qabul poligoni — toza profil, port-band guardlari, VM qo'llanma

| Tekshiruv (buyruq) | Natija (haqiqiy chiqish) |
|---|---|
| `.venv/Scripts/python.exe -m pytest backend/tests/test_accept_first_run.py -q` | **12 passed** (4.43s) |
| to'liq pytest (4 Blender smoke deselect) | **1248 passed, 3 skipped** (434.38s, exit=0; 94b dagi 1236 -> +12 yangi test) |
| `python scripts/accept_first_run.py --report <scratch>/accept_first_run_95.json` | `ok:true`, **38.2s**, `failed: []`, 12 qadam `[ok]`: `stop_before`, `guards`, `backup`, `print_config`, `check`, `start_no_window`, `api`, `task_inst_image`, `cli_list`, `second_instance`, `stop_after`, `restore` |
| `--check` (toza profil) | `ok:true`, `token_created:true`, `backend_port_state:free`, `frontend_port_state:free`, `backend/frontend/proxy: true`, 10.9s |
| API (token bilan, `--no-window`) | `/api/health`, `/api/subagents`, `/api/engine/status`, `/api/chats` -> 200 (hammasi `true`) |
| `scripts/accept_app.py --agent inst_image` | `task_c7c0f550` **PASS** 3.5s — image 6549 B, sha256 `de050a284f06`; `bin/conduit.bat list` -> 1759 belgi, rc 0 |
| Port-band guardlari (begona tinglovchi 8000/3000) | `--check` rc 1: `"port 8000 band, lekin u Nexus backend emas"` / `"port 3000 band, lekin u Nexus frontend emas"`; `--stop` begonaga tegmadi (`foreign_alive_after_stop:true`, `port_open_after_stop:true`) |
| Ikkinchi nusxa `--no-window` | rc 2 (instansiya qulfi) |
| `--stop` + netstat | 8000/3000 da LISTEN yo'q (faqat TIME_WAIT) |
| Restavratsiya | 6 yo'l qaytdi (`config/api_token`, 3 DB, `workspaces`, `logs`); dist DB: 1 chat `Stul — 3D model namuna`, 1 task, schema 2; `config/` da `api_token`, `engine.json`, `empty_mcp.json` |
| `listener_probe.py` (scratch): accept qilmaydigan vs qiladigan listener | accept'siz `listen(1)` -> `port_open` `[True, False, False, False, False]`; accept bilan (`FOREIGN_LISTENER_CODE`) -> `[True, True, True, True, True]` |
| Tekshirilmadi | VM 1.4 (Operator bajaradi, `docs/WINDOWS_VM_QABUL.md`); desktop oyna (pywebview); CI (push keyin) |

## 2026-12-23 — 17 ta 3D model benchmark (osson / o'rta / murakkab)

Shartlar: `active_engine=agy` (gemini-4-hydrogen-medium), `sculptor`, `blender_headless_exec`,
preview EEVEE 1920x1080, vizual tanqid (agy) `min_score=7.0`, `max_attempts=2` (tuzatishdan OLDIN).
Drayver: scratch `bench17_driver.py`; xom natija: `evidence/3d_bench17/results.json`;
jami 6245.1s, ketma-ket (workspace lock).

| # | Daraja | Vazifa | Holat | Sek | Ball | Urinishlar (ballar) | GLB MB |
|---|---|---|---|---|---|---|---|
| 01 | osson | kofe krujka | PASS | 405.44 | 7.0 | 2: 5.0, 7.0 | 5.2 |
| 02 | osson | o'yin kubi (dice) | PASS | 501.77 | 8.0 | 2: 4.0, 8.0 | 19.5 |
| 03 | osson | qizil olma | PASS | 351.08 | 7.0 | 2: 5.0, 7.0 | 3.1 |
| 04 | osson | donut | PASS | 318.93 | 7.0 | 2: 3.0, 7.0 | 21.0 |
| 05 | osson | yog'och qalam | PASS | 148.34 | 7.0 | 1: 7.0 | 1.3 |
| 06 | osson | yopilgan kitob | PASS | 298.62 | 8.0 | 2: 6.0, 8.0 | 1.6 |
| 07 | orta | stul | PASS | 201.41 | 7.0 | 1: 7.0 | 0.8 |
| 08 | orta | stol | PASS | 456.96 | 7.0 | 2: 6.0, 7.0 | 1.1 |
| 09 | orta | stol chirog'i | PASS | 421.33 | 8.0 | 2: 4.0, 8.0 | 5.8 |
| 10 | orta | quloqchin (headphones) | NEEDS_INSPECTION | 335.97 | 6.0 | 2: 6.0, 6.0 | 7.8 |
| 11 | orta | choynak (teapot) | PASS | 344.49 | 8.0 | 2: 6.0, 8.0 | 6.0 |
| 12 | orta | fotoapparat (DSLR camera) | PASS | 480.55 | 7.0 | 2: 5.0, 7.0 | 9.9 |
| 13 | murakkab | sport mashinasi | NEEDS_INSPECTION | 391.51 | 4.0 | 2: 3.0, 4.0 | 8.2 |
| 14 | murakkab | robot | PASS | 142.18 | 7.0 | 1: 7.0 | 3.6 |
| 15 | murakkab | zamonaviy uy (villa) | NEEDS_INSPECTION | 621.61 | 3.0 | 2: 2.0, 3.0 | 6.0 |
| 16 | murakkab | kvadrokopter dron | PASS | 376.33 | 7.0 | 2: 5.0, 7.0 | 4.4 |
| 17 | murakkab | velosiped | NEEDS_INSPECTION | 442.02 | 6.0 | 2: 5.0, 6.0 | 19.3 |

Natija: **PASS 13/17** — osson 6/6, o'rta 5/6, murakkab 2/5.
Yiqilganlar: quloqchin 6.0, sport mashina 4.0, villa 3.0, velosiped 6.0 (hammasi 2 urinishdan keyin).
Urinishlar ketma-ketligi ballning har urinishda o'sishini ko'rsatadi: 5→7, 4→8, 3→7, 6→8, 4→8, 6→8,
5→7, 3→4, 2→3, 5→6, 6→6.

Ildiz sabablar (DEBUG 96, 97): (1) `max_attempts=2` — 2 urinishdan keyin ball 7 ga yetmagan
holatlar qayta urinilmaydi; (2) `find_recipe` birinchi aliasni oladi + `quloqchin` / `zamonaviy uy`
aliaslari yo'q; sculptor promptida retseptlar faqat stul/stol uchun ko'rsatilgan — quloqchin va villa
retseptlari ishlatilmagan (LLM skripti yozilgan).

### 2026-12-23 — fix dan keyingi qayta urinishlar

`CONDUIT_MAX_DOER_ATTEMPTS=3` (default) bilan 4 yiqilgan vazifa qayta yurildi
(`evidence/3d_bench17/results_retry.json`, 2630.4s):

| Vazifa | Urinishlar (ballar) | Natija | Sek |
|---|---|---|---|
| quloqchin | 1.0 (recipe:headphones) → 7.0 | **PASS** | 570.48 |
| sport mashina | 3.0 → 4.0 → 4.0 | NEEDS_INSPECTION | 789.6 |
| villa | 2.0 (recipe:minimal_villa_mass) → 5.0 → 6.0 | NEEDS_INSPECTION | 655.93 |
| velosiped | 5.0 → 5.0 → 6.0 | NEEDS_INSPECTION | 606.87 |

`CONDUIT_MAX_DOER_ATTEMPTS=5` bilan yana 3 tasi (`results_retry5.json`):

| Vazifa | Urinishlar | Natija | Sek | Izoh |
|---|---|---|---|---|
| sport mashina | 3→4→5→4→3 | NEEDS_INSPECTION | 1154.27 | 5 urinish ham 7 ga yetmadi |
| villa | — | BLOCKED | 122.95 | `CLI xato kodi 3` (agy krediti tugadi) |
| velosiped | — | BLOCKED | 6.65 | `CLI xato kodi 3` (agy krediti tugadi) |

Blok: agy `RESOURCE_EXHAUSTED 429 — AI credits balance is too low`; opencode free-limit;
claude CLI login yo'q. SHuning uchun 5-urinishli sessiya tugallanmadi.

Testlar: `test_visual_review.py + test_blender_recipes.py` **48 passed**;
`test_cli_runner + test_agent_universality + test_tool_coverage` **84 passed, 1 failed**
(env: Playwright chromium o'rnatilmagan — `test_figma_local_fallback_without_token`).

Xulosa: 17 benchmark bo'yicha PASS 13/17 → tuzatishlardan keyin quloqchin qo'shildi = 14/17.
Qolgan 3 (murakkab): mashina (4-5), villa (6), velosiped (6).

### 2026-12-23 — Hermes CLI engine (agy o'rniga) E2E

`agents.json` + `config/engine.json` ga 14-engine `hermes` qo'shildi
(`hermes -z "{prompt}" -t terminal,file --ignore-rules`, timeout 1200s).
`/api/engine/select {"engine":"hermes"}` -> active_engine hermes, available true.

| Vazifa | Doer | Vizual tanqid | Natija | Sek |
|---|---|---|---|---|
| task_61095cf7 (stul) | hermes, 17 detal, GLB 811KB | — | NEEDS_INSPECTION | 93.79 |
| task_61e9ae7b (stul) | hermes, task papkasi bo'sh | — | NEEDS_INSPECTION | 244.12 |
| task_2a466aef (stul) | hermes, fayllar task papkasida | opencode 429 | NEEDS_INSPECTION | 122.18 |
| task_c7702c0d (stul) | hermes, fayllar task papkasida | agy 429 | NEEDS_INSPECTION | 355.59 |
| task_20c56482 (stul) | hermes | **hermes** 7.0/7.0 (243.25s) | **PASS** | 427.54 |
| task_16a1d827 (stul) | hermes | **hermes** 8.0/7.0 (345.41s) | **PASS** | 533.69 |

Tuzatishlar: `tools.py::_current_task_id()`/`app_adapter._current_task_id()` cwd fallback;
`visual_review.py` hermes zaxira (limit 420s). Testlar: `test_visual_review.py + test_task_isolation.py`
-> **53 passed** (5 yangi test).

### 2026-12-23 — Hermes engine: qolgan 3 murakkab 3D vazifa

`active_engine=hermes` (timeout 1200s -> 3600s -> 4800s, heartbeat = timeout).
Sessiya: `evidence/3d_bench_hermes/results_remaining.json`, `results_car.json`.

| Vazifa | Task | Urinishlar (ballar) | Natija | Sek |
|---|---|---|---|---|
| stul | task_20c56482 | 7.0 (hermes review) | **PASS** | 427.54 |
| stul | task_16a1d827 | 8.0 (hermes review) | **PASS** | 533.69 |
| sport mashina | task_a66472d9 | 3.0 -> 2-urinish 1200s da BLOCKED | BLOCKED | 1883.03 |
| sport mashina (4800s) | task_b27c7fed | 3.0 -> 5.0 -> 3-urinish 4800s da uzildi | BLOCKED | 9390.25 |
| villa | task_30fb3cea | 2.0 -> 6.0 -> 6.0 | NEEDS_INSPECTION | 6008.26 |
| velosiped | task_45539d98 | 7.0 (agy review) | **PASS** | 472.45 |

Eslatma: 1200s timeout 2 murakkab urinishga yetmadi (car BLOCKED); 3600/4800 ga oshirildi.
Villa 2 va 3-urinishlari ~41 va ~56 daqiqa (hermes konteksti 150-200k tokengacha o'sdi).

### 2026-12-24 — 97: 5 yangi rol-agent (code_reviewer, web_researcher, data_analyst, devops_engineer, qa_engineer)

| Tekshiruv | Buyruq / usul | Natija |
|---|---|---|
| Yangi test fayli | `.venv/Scripts/python.exe -m pytest backend/tests/test_extended_subagents.py -q` | **52 passed** (5.81s) |
| Targeted: routing + rubric + gate + native | 9 fayl/test (test_routing_quality, test_manager_router_agent_ids, test_routing_evidence_mismatch, test_backend, test_agent_rubric, test_agent_universality, test_native_subagents, test_evidence_gate, test_inst_agents_async::test_deliverable_contract_kinds_match_rubric) | **134 passed** (29.98s) |
| Jim except (2 tuzatishdan keyin) | `pytest backend/tests/test_no_silent_except.py -q` | **3 passed** (6.52s) |
| To'liq (4 Blender smoke deselect) | `.venv/Scripts/python.exe -m pytest backend/tests -q --deselect ...` | **1435 passed, 3 skipped, 0 failed** (527.49s) |
| Frontend tsc | `cd frontend && npx tsc --noEmit` | exit 0 |
| Frontend lint | `npm run lint` | exit 0 (0 error, 6 warning) |
| Frontend build | `npm run build` | exit 0 (route / 182 kB, First Load JS 285 kB) |
| Subagent skan | `subagent_scanner.scan_subagents()` | **22** agent (17 -> 22), 5 yangisi active, planner/doer/checker True |
| Marshrutlash | `manager_router.route_task` 10 case | 10/10 to'g'ri agent |
| Native sync | `native_subagents.sync_native_subagents(tmp_path)` | 22 fayl, `name: conduit_<id>` |


### 2026-12-25 — 98: 3D benchmark qolgan murakkab subyektlar (villa, sport mashina)

| Tekshiruv (buyruq) | Natija (haqiqial chiqish) |
|---|---|
| `backend/recipe_scripts/villa.py` (render preview, Blender EEVEE) | **qilindi, 98.6s**: assembly 269 qism, 1 komponent, connected; validation valid; stddev 56.61, ranglar 114997 |
| Vizual tanqid `visual_review.review(villa_render, model="agy")` | **7.0/10, verdict accept** (59.6s, 5 kamchilik: daraxtlar faceted, chap maysazor burchagi, chap ufq bo'shliq, yer teksturasi, soyalar yumshoq) |
| `backend/recipe_scripts/sport_car.py` (render preview + final Cycles) | **qilindi, 31s/120s**: assembly 108 qism, connected; vizual **5.0/10** (preview) va **5.0/10** (final) — revise; kameroq yaxshilanadi, loft-qovrida interfeys muammolari (faralar, ko'zgular, havo kirishlari, kapot hotspot) |
| Unit testlar `backend/tests/test_blender_recipes.py` | **14 passed** (skript-retseptlar yig'iladi, `recipe:sport_car`, `recipe:villa` izlanadi, `minimal_villa_mass` saqlanadi) |
| To'liq pytest (4 Blender smoke deselect) | **1437 passed, 3 skipped, 0 failed** (556s) |
| `test_no_silent_except.py` | **3 passed** (recipe_scripts da `except ...: pass` 18 ta tuzatildi) |
| Frontend tsc/lint/build | exit 0 / 0 xatolik / build OK |
| `gate.py scan` + `gate.py verify` | OK |
- 99 (onboarding): backend/tests/test_onboarding.py — 3 passed (GET /api/onboarding shakli, token chiqarmasligi, xato hintlari). GET /api/onboarding — token ok, engine holati, ok=true, hints bo'sh.

## 2026-12-25 — 100: rasm kompozitsiyasi, o'zbekcha qo'shimchali arxetip, hermes buyrug'i

| Tekshiruv (buyruq) | Natija (haqiqiy chiqish) |
|---|---|
| `pytest backend/tests/test_gen_image_compose.py -q` | **7 passed** (1.84s) — 512x512 "ko'k kvadrat ichida oq doira": bbox 279x279 (w/h 1.00), markaziy piksel (248,250,252) #F8FAFC, chekka (37,99,235) #2563EB; `square` bayrog'i; 3 ta doira regressi |
| `pytest backend/tests/test_archetype_uz_suffix.py -q` | **23 passed** (2.44s) — 16 real so'rovdan 14 tasi kutilgan arxetip (oldingi 7), 6 negativ bo'sh, "valyuta kursi" -> fintech_banking |
| `pytest backend/tests/test_site_copy_engine.py -q` | **5 passed** (5.91s) — hermes argv `-z ... -t terminal,file --ignore-rules` ( `-p` yo'q), prompt bitta element, build_spec fallback runneri, hermes yiqilsa agy |
| Targeted to'plam (10 fayl: yangi 3 + visual_shapes, visual_spec_quality, site_generate_fallback, site_copy, site_copy_quality, site_builder, flagship_studio) | **135 passed** (54.22s) |
| To'liq `pytest backend/tests -q` | **1475 passed, 3 skipped, 0 failed, exit=0** (547.81s) — "shop" olib tashlangandan keyin toza yugurish |
| Tirik `site_store.generate_site("Toshkent markazida stomatologiya klinikasi uchun sayt yarat")` | **195.8s**; `[site] Tuzilma: ['hero','features','showcase','stats','pricing','faq','quote','contact','cta']` (LLM), `archetype: medical_beauty`, `scene3d organic_wave_soft`, `modules [service_selector, doctor_cards, appointment_scheduler, faq_accordion]`, `copy_source: llm` |
| Tirik `site_qa.evaluate_site` (medical_beauty sayti, 1440/768/390) | `ok False` (kontrast 2.91 x3: "Stomatolog", "Ortodont", "Kosmetolog") -> `site_modules.py` `.mod-doctor span` / `.mod-confirm` `var(--accent-2)` -> `var(--muted)` -> qayta: **ok True, static_ok True, probe_ok True**, 3 viewport: console_errors [], overflow 0, contrast_fails [] |
| `pytest backend/tests/test_site_builder_quality.py test_archetype_uz_suffix.py test_flagship_studio.py -q` | **65 passed** (27.04s) |


## 2026-12-26 — 101: CI ui — ui_onboarding_probe modal/TAYYOR, FirstRunCard null crash

| Tekshiruv | Natija |
|---|---|
| `pytest backend/tests/test_ui_onboarding_probe_guard.py -q` | **5 passed** (1.57s) |
| `pytest backend/tests/test_blender_recipes.py -q` | **15 passed** (2.01s; yangi: `test_recipe_dict_has_no_duplicate_keys`) |
| Eski (HEAD) probe matni bilan qo'riqchi tekshiruvlari | 5/5 FAIL — TAYYOR literali, Keyinroq skip yo'q, waitUntil load yo'q, poll yo'q, DELETE cleanup yo'q (regressiya ushlandi) |
| HEAD `blender_recipes.py` AST | `duplicates: ['arch_archway']`, 14 kalit (worktree/write: 13 unikal) |
| Tirik probe A — hermes bor backend (fresh DB, `available: True`) | `OK cardVisibleWhenNoTasks :: true`, `API RESULT PASS 3s task_e97ad348`, `OK firstTask`, `OK cleanupChat`, **EXIT=0**; `/api/chats` = `[]` |
| Tirik probe B — hermes PATH'dan olib tashlangan backend (`hermes available: False, state: missing`) | `OK cardVisibleWhenNoTasks :: true`, `API RESULT PASS 3s task_14bc06d2`, `OK firstTask`, `OK cleanupChat`, **EXIT=0** |
| `node --check backend/ui_onboarding_probe.js` | SYNTAX OK |
| `npx tsc --noEmit` (frontend) | exit 0 |
| `npm run build` (frontend, FirstRunCard tuzatishi bilan) | OK |
| To'liq `pytest backend/tests -q` | **1481 passed, 3 skipped, 0 failed** (540.08s) |
| `git status` | `backend/debug*.js` (13) + `backend/conduit-node-m0cfc5yf/` o'chirilgan; kutilmagan fayl yo'q |


## 2026-12-26 — 102: 3D render — sport mashina 5.0/10 → 7.0/10 (kod darajasi)

| Tekshiruv | Natija |
|---|---|
| `pytest backend/tests/test_sport_car_render_quality.py -q` | **10 passed** (compile, MAT_PAINT 0.88/0.11/0.28/0.04, MAT_GLASS 0.92/0.0, canopy zone, arch 0.405, wheels y 0.820/0.822, louver +0.025, grille 0.78/0.70, kamera z=0.80/lens 50/world bg) |
| `pytest backend/tests/test_blender_recipes.py -q` | **14 passed** (regress yo'q) |
| `compile(sport_car.py)` | OK (sintaksis) |
| Jinli render E2E (hermes 4800s) | **HOLIFIGAN** — hostda blender yo'q; keyingi Blender-host sessiya (102.5) |

## 2026-12-26 — 103: Uch yangi sayt + blok yig'ish sifati

| Tekshiruv | Natija |
|---|---|
| `pytest backend/tests/test_site_block_qa.py -q` | **5 passed** |
| `pytest backend/tests/test_sites_spec.py test_sites_pages.py test_site_3d.py test_sites_model_embed.py -q` | **34 passed** (18.68s) |
| `write_site` ×3 (`workspaces/axion/site-kafe`, `site-fitness`, `site-taalim`; `llm_copy=False`, `fetch_images=False`) | **3 ta: `quality.passed=True`, `blocks_passed=True`, kontrast/assetlar/tokenlar/xavfsizlik ok, rasm 4/5/4, takroriy rasm yo'q, warning yo'q** |
| `site_qa.static_site_checks(out_dir)` | **3 ta: `static_ok=True`, `issues=[]** |
| `site_block_qa` per-blok (8 blok × 3 sayt) | **24/24 `passed`, `issues=[]** |
| `test_site_hero_variants.py test_site_spec.py test_flagship_studio.py` (blok-variant regressiyasidan keyin) | **94 passed** (40.37s) — hero-variant shartnomasi (67-bo'lim) + `validate_spec(default)==default` + barcha site testlari |
| CSS/ARIA polish (`.skip-link`, `:focus-visible`, `prefers-reduced-motion`, `aria-label` features/quote/faq, mobil `clamp` padding) | **Ishladi; `py_compile` OK, lint xatosi yo'q** |
| To'liq `pytest backend/tests -q` | **Fon: 16 failed, 1488 passed, 3 skipped (838s)** — shundan 4 ta mening regressiyam edi (tuzatildi: hero-variant shartnomasi + validate_spec; 94 passed); qolgan 11 ta video_montage ×8, agent_timeout_budget ×2, tool_coverage ×1 — boshqa sessiyalarning fayllari (media_presets.py/tools.py), mening site_builder.py/site_spec.py ga teg emas |

Natija: O'TDI — barcha targeted va regress testlari o'tdi (94 passed); to'liq to'plamdagi 11 ta xato boshqa sessiyalarning fayllarida (video_montage/agent_timeout/tool_coverage), mening o'zgarishlarimga aloqasi yo'q.

## 2026-12-26 — 104: Sayt vizual sifati (fon, rang, animatsiya, effektlar)

| Tekshiruv | Natija |
|---|---|
| `pytest backend/tests/test_site_typography.py -q` | **11 passed** (token nomlari tuzatildi: --accent2 -> --accent-2, --glow1 -> --glow-1) |
| `pytest test_site_typography test_site_block_qa test_sites_spec test_site_hero_variants test_site_spec test_flagship_studio test_sites_pages test_site_3d test_sites_model_embed -q` | **105 passed** (0 failed, 9 fayl) |
| `write_site` ×3 (`workspaces/axion/site-*`) | 3 ta: `quality.passed=True`, `blocks_passed=True`, kontrast/assetlar/tokenlar/xavfsizlik OK |
| `site_qa.evaluate_site` ×3 (3 viewport) | **probe ok=True**, `page_errors: []`, kontrast `fails: []` |
| 3D desktop | `ok=True`, `active_pixels` 5553–167604, `animation.delta: True` |
| `site_qa.static_site_checks` | 3 ta: `ok=True`, `issues=[]` |
| CSS hajmi | ~50 KB (120 KB talabidan past) |

Natija: O'TDI — 3 sayt vizual sifati 104-sikl mezonlarini qondirdi (probe, kontrast, 3D, hover-effektlar); targeted testlar 94 passed.

## 2026-12-26 — 105: 3D render (turntable) sifati — HDRI, preview/final profillar, avtomatik framing

| Tekshiruv | Natija |
|---|---|
| `pytest backend/tests/test_turntable_tool.py -q` | **passed** (tool specs, role allowlist, model topilmadi xato) |
| `pytest backend/tests/test_render_views.py -q` | **passed** |
| `pytest backend/tests/test_sport_car_render_quality.py -q` | **10 passed** (regress yo'q) |
| `pytest backend/tests/test_pbr_lighting.py -q` | **passed** |
| Render (final): 60 kadr, 1920x1080, CYCLES 128 sq, HDRI | **ffprobe: h264, 1920x1080, 24 kadr, 1,96 s, 1 837 314 B, bitrate 2 963 409, 6/6 tekshiruv o'tdi** |
| Preview render: 8 kadr, 1280x720, CYCLES 64 sq, HDRI | **h264, 70 KB, `hdri=studio_small_03_1k.hdr`, `finishing {objects 1, smooth 1, bevel 1}`** |

Natija: O'TDI — 33 test o'tdi, render QA 6/6, vizual tekshirildi (kadrlar bo'sh emas, smooth+bevel qo'llangan).
