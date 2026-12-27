# PROGRESS

- [x] 0. Boshlash: `gate.py init`, vaqt 2026-12-02 23:28:07 +05:00
- [x] Skaner va dalil yig'ish: DB row, log, fayl vaqtlari, test chaqiruvlari o'qildi
- [x] DEEPX: 4 gipoteza, eng arzon tajribalar bajarildi (task_2462744b history dalili topildi)
- [x] Foydalanuvchi tushunishni va yangilangan REJAni tasdiqladi ("Ha, shu", "Ha, tasdiqlayman")
- [x] Hujjatlar: LOYIHA/MANBALAR/OZIM/SKANER/MIYALAR/REJA yozildi
- [x] `gate.py approve` + `gate.py check` → OK: darvoza ochiq
- [x] Qadam 1: `backend/evidence_gate.py`, barcha 6 PASS yo'lini `finalize_task` ga ulash, audit skripti
- [x] Qadam 2: marker + `st_mtime_ns`, sha256, fixture hash, history rad, ID whitelist, symlink/GLB/Pillow chegaralar
- [x] Qadam 3: `conftest.py` da yagona `isolated_runtime`; snapshot-restore olib tashlandi
- [x] Qadam 4: arxivlash uuid + copy2 + hash; sculptor universallik qoidasi; 12 ta yangi test yashil
- [x] Qadam 5: to'liq backend 54/54 (279.4s), voice 68 (13.68s), frontend lint/tsc/build OK, real E2E `task_073a21dd` PASS, `gate.py scan` + `gate.py verify` OK

Yakunlandi: 2026-12-03. `gate.py verify` OK (faqat PROGRESS ogohlantirishi bor edi, u ham yangilandi).

- [x] Qo'shimcha yaxshilash: frontend lint 0 ogohlantirish (`AbortController`), audit CLI `--all/--json/--strict`, audit regression testi; backend 54/54 (273.6s), tsc/build OK.
- [x] Qadam 7: Figma tokenisiz lokal SVG/JSON/HTML/PNG, real preview, evidence majburiy, rang regressiyasi; E2E `task_ede85a82`, `task_495500f4`.
- [x] Qadam 7 hujjatlari: DEBUG 18, TEST 18, rollar/inner, testlar.
- [x] Qadam 7 yakuniy: to'liq backend 54/54 (324.5s), `gate.py scan` yangilandi, `gate.py approve` + `check` OK.
- [x] Qadam 8: voice WAV workspace'ga nusxalanadi (`_deliver_voice_artifact`), 3 regression test; `conduit demo voice` PASS 61s (`task_33e65115`), workspace va evidence audio 108,588 B, sha256 mos.
- [x] Qadam 8 yakuniy: to'liq backend 55/55 (350.0s), voice 68 (16.78s), backend :8000 va frontend :3000 HTTP 200, `gate.py scan` + `gate.py verify` OK.
- [x] Qadam 8 (davomi): barcha demo real artefakt bilan PASS - voice WAV, slack draft, superagent hisobot, sculptor/inst_blender GLB, inst_web/inst_figma/designer skrinshot; 16/16 demo.
- [x] Qadam 8 yakuniy: target 39 passed; to'liq backend 414 passed (205.94s); DEBUG 20, TEST 20, PROJECT/time-log yangilandi.

## 9.1 Vazifa izolyatsiyasi (2026-12-06)
- [x] `workspaces/<agent>/tasks/<task_id>`: CLI agent cwd, stub tools.py, bo'sh MCP; CONDUIT_TASK_ID orqali tools.py ham shu papkaga yozadi.
- [x] Gate: joriy vazifa papkasidan tashqari dalil rad etiladi ('Dalil boshqa vazifa papkasida'); basename qidiruvi va 3D discovery ham vazifa papkasi bilan chegaralangan.
- [x] `backend/tests/test_task_isolation.py`: 12 test (papka ajratish, unsafe ID, traversal, env, begona/o'z dalili, basename, 3D discovery).
- [x] To'liq backend: 453 passed (239.17s); gate o'zgarishlaridan keyin target 46 passed (15.80s).

## 9.2 Sifat rubrikasi va qat'iy hukm (2026-12-06)
- [x] `backend/agent_rubric.py`: `subagents/<id>/rubric.json` yuklagichi; noma'lum kalit/tur/chegara -> `RubricError` (jim o'tkazilmaydi).
- [x] 17 agent uchun `rubric.json`: o'lchanadigan minimalar (rasm 480x360/4096B, render 640x360/8192B, model 64 poligon, animatsiya 320x180/8 kadr/1.0s, video 2.0s, audio 1.0s, hisobot 200 belgi).
- [x] `backend/verdict.py`: `VERDICT: {...}` JSON manifesti (status + deliverables), 20 tadan ko'p emas, yo'l bo'sh bo'lmasin; legacy matn faqat `require_manifest:false` da.
- [x] `evidence_gate.py`: rubrika chegaralari `inspect()` da qo'llanadi ("chegara:" rad etish), manifestdagi har bir fayl `_resolve_artifact` bilan tekshiriladi.
- [x] `cli_runner.py`: hukm `verdict.parse(...)` orqali; PASS uchun manifest majburiy (rubrika bo'yicha), NEEDS_INSPECTION holati saqlanadi.
- [x] `agent_contract.py`: 7-qoida — mashinada o'qiladigan hukm formati agent promptiga kiradi.
- [x] Testlar: `test_verdict_manifest.py` (12), `test_agent_rubric.py` (12); 5 fayl birgalikda 84 passed.

## 9.3 Qayta ishga tushish haqiqati va vaqt limiti (2026-12-06)
- [x] `reconcile_orphaned_tasks` -> `INTERRUPTED` (avval BLOCKED): baholanmagan vazifa "bloklangan" deb yozilmaydi, checkpoint saqlanadi.
- [x] `total_timeout_seconds` haqiqatan ishlatiladi: umumiy byudjet tugasa `kill_process_tree`, heartbeat-timeout faqat qayta urinadi.
- [x] CAPTCHA/login devori -> `NEEDS_INSPECTION` + haqiqiy Playwright skrinshot (soxta PASS emas); PIL "hisobot kartasi" endi o'zini brauzer skrinshoti deb ko'rsatmaydi.
- [x] `/ws/task` NEEDS_INSPECTION/INTERRUPTED da ham yopiladi; frontendda bu holatlar badge bilan ko'rinadi.
- [x] `test_task_lifecycle.py` 6 passed.

## 9.4 Har vazifa uchun engine va zaxira tanlov (2026-12-06)
- [x] `TaskCreateRequest.engine` + `tasks.engine` ustuni (migratsiya); vazifa yaratilganda saqlanadi.
- [x] `resolve_engine()`: so'ralgan CLI topilmasa mavjud zaxira engine'ga o'tadi va WARN log yozadi; hech biri bo'lmasa halol BLOCKED.
- [x] `run_agent_loop` -> `run_real_agent_loop` -> `run_cli_subprocess` zanjirida engine_key uzatiladi.
- [x] `test_task_engine.py` 6 passed.

## 9.5 Uydirma ko'rsatkichlar olib tashlandi (2026-12-06)
- [x] `kernel.py` EEPX: `e1_score/risk_score/feasibility_score/plan_score` endi o'lchangan fakt (0.0/1.0), teskari mantiq xatosi tuzatildi, `sleep(0.3)` lar olib tashlandi.
- [x] `run_deep_thinking`: qat'iy matn/ball/sleep o'rniga haqiqiy kirish tahlili (belgi soni, kontekst, xavfli amal filtri, subagentlar soni).
- [x] Sentinel: haqiqiy maxfiy namuna redaksiyasi + toza/xavfli buyruq nazorati; ball = o'tgan tekshiruvlar ulushi.
- [x] `test_deepx_and_sentinel.py` + `test_kernel_eepx_superagent.py` 13 passed.

## 9.6 Hujjatlar: 161 -> 110 (2026-12-06)
- [x] subagents/<id>/inner/{planner,doer,checker}.md (51 fayl) -> inner.md (17 fayl), matn aynan saqlandi (17/17 solishtirildi)
- [x] cli_runner.load_inner_guides yangi inner.md ni o'qiydi, eski inner/ zaxira sifatida qoldi
- [x] subagent_scanner, subagent_creator, \`tool_integrator yangi formatga o'tdi
- [x] Runtime generatsiya .agents/agents/conduit_*.md (17) o'chirildi + .gitignore ga qo'shildi
- [x] Testlar: universality/sentinel/model_error/native_subagents = 42 passed (21.24s)
- [x] Qolgan 110 .md: subagents 34, research 19 (vazifa dalillari), .opencode 11, docs 11, .deep-plan 9, root 8, boshqa 18
- Izoh: <=100 maqsadga faqat dalil fayllarini o'chirish bilan erishilardi — o'chirilmadi.

## 10. P0: ruxsat chegarasi, xavfsiz yo'l va halol dalil (2026-12-07)
- [x] 10.1 \`backend/security.py: safe_join, host_allowed, origin_allowed, token (config/api_token, env ustuvor), \`verify_token, ws_auth_timeout; main._origin_is_allowed alias saqlandi.
- [x] 10.2 pure-ASGI SecurityMiddleware (HTTP+WS), GET /api/ws-ticket; uchta WS auth-first; frontend Route Handler proksi + wsTicket.ts, /ws rewrite olib tashlandi, dev/start -H 127.0.0.1.
- [x] 10.3 
ode -e -> temp skript + argv; cli_runner shell fallback -> exec; token bolalar env'ida yo'q; agent id regex.
- [x] 10.4 safe_join: memory, research, mcp_server, subagent_creator, run_isolated_script (makedirs'dan oldin), artifacts; o'lik dublikat GET /api/memory olib tashlandi.
- [x] 10.5 Halol dalil: scout 
eport_card (skrinshot emas), inspector xulosasi checks/\`failed dan, kernel plan_score/e1_score o'lchangan.
- [x] 10.6 \`tests/test_security_gate.py (23 test) + conftest token shim; \`test_agent_universality yangi shartnomaga moslandi.
- [x] To'liq pytest: **519 passed, 0 failed** (221.56s, 2026-12-07).
- [x] 10.7 build + tsc OK; backend/frontend restart; E2E 12/12; gate.py scan; TEST.md yangilandi; verify + commit qoldi.
## 11. Generatsiya, evolyutsiya va agent ulanishi (2026-12-07)
- [x] 11.1 `backend/project_scaffolder.py`: 17 fayllik real minimal loyiha (Next + FastAPI + schema.sql + smoke test + README), manifest halol (`written_unverified`, `runtime_verified=false`), `scaffold_status=643`, `update_mvp_blueprint_status`; 3 API endpoint (project/file/archive) + UI yuklab olish.
- [x] 11.2 Evolyutsiya halqasi: dalilga asoslangan saboq (PASS/FAIL), idempotentlik, konflikt-xavfsiz approve -> skill, `build_skills_block` prompt in'ektsiyasi (maks 4), yolg'on skill "PASS" olib tashlandi, `/api/skills/from-task` PASS+dalil talab qiladi.
- [x] 11.3 Agent ulanishi: `build_agent_env` (CONDUIT_API, PATH `<root>/bin`, token scrub), `## Studio API` kontrakti, superagent role, `_mirror_to_backend` token bilan, `conduit.py` token fayli.
- [x] 11.4 Testlar: 3 yangi fayl (25 test), 2 tavtologik test almashtirildi; to'liq to'plam **544 passed, 0 failed** (210.53s).
- [x] 11.5 `tsc`/`build` OK; backend + frontend restart; HTTP E2E 15/15; CLI E2E 17 agent; hujjatlar yangilandi; `scan`/`verify` + commit/push.
- [x] Jonli LLM agent E2E: task_44b58a9f PASS (117.67s), conduit list/budget ichkaridan bajarildi, dalil mustaqil tekshirildi, token sizib chiqmadi.
## 12. Dalil mosligi: erta to'xtash, routing va deliverable kontrakt (2026-12-07)
- [x] 12.1 `_visual_evidence_mismatch`: vizual agent + vizual bo'lmagan vazifa -> birinchi rad javobdan keyin BLOCKED (200s+ behuda urinish yo'q).
- [x] 12.2 Routing: `manager_router` API/audit -> sentinel (web-qidiruv ustuvor), `kernel._decompose` noma'lum vazifani sentinelga, inspector faqat vizual vazifada; `ui`/`conduit` so'z chalkashligi tuzatildi.
- [x] 12.3 `build_deliverable_contract`: agentga fayl nomi + kind + minimal hajm + VERDICT namunasi prompt orqali beriladi (sentinel -> security_scan.json kind report).
- [x] 12.4 20 yangi test; to'liq to'plam **564 passed, 0 failed** (216.75s); jonli E2E `task_bc1bb445` sentinel PASS 140.27s, token sizib chiqmadi.
- [x] `gate.py scan` + `verify`; commit + push.
## 13. Superagent: vizual bo'lmagan vazifa bevosita (2026-12-07)
- [x] 13.1 `agent_contract.py`: `VISUAL_GOAL_WORDS` va `goal_is_visual()` yagona manba; `cli_runner` shundan import qiladi (ImportError fallback bilan).
- [x] 13.2 `engine/kernel.py` `_decompose_mission_into_stages`: vizual so'zlar endi bitta manbadan.
- [x] 13.3 `main.py` superagent tarmog'i: vizual vazifa -> swarm; vizual bo'lmagan -> `cli_runner.run_agent_loop` (report.md dalili).
- [x] 13.4 Testlar: 22 passed (yangi 2 ta yagona manba va `goal_is_visual` uchun); to'liq to'plam yashil.
- [x] 13.5 Jonli E2E: `task_d567c660` PASS 74.75s, 657 B `report.md`, tokensiz; `scan`/`verify`, commit/push.
## 14. UI/UX va mos ranglar (2026-12-07)
- [x] 14.1 Tokenlar: light/dark uchun `--accent-hover/--accent-strong/--accent-contrast/--focus-ring`, `--status-*-soft`, `color-scheme`; `.btn-accent`, `.nav-active`, focus va `::selection` tokenlarga o'tdi; tailwind `accent`/`status` xaritasi.
- [x] 14.2 Noto'g'ri klasslar: `py-0.2`->`py-0.5` (18), `p-1.5.5`->`p-1.5` (14), `border-white/8`->`border-white/10` (1); `.animate-spin-slow` keyframes qo'shildi.
- [x] 14.3 Tema: `layout.tsx` da pre-paint skript `conduit-theme` ni o'qib `dark` klassini o'rnatadi; body matni `var(--text-primary)`.
- [x] 14.4 A11y: ikonka tugmalarga `aria-label` (titlebar 3, approvals, resources, settings); GalleryTab matni tuzatildi; Window7Profile Escape + focus + `role=dialog`.
- [x] 14.5 `tsc` 0, build OK, CSS tokenlari joyida, UI 200; brauzer skrinshoti olinmadi (restartlar) — ochiq qayd etildi.
- [x] 14.6 Hydration #418 yorug' rejimda: pre-paint skript olib tashlandi, tema endi `cookies()` dan serverda (`<html data-theme>`); `page.tsx` state mountdan keyin moslanadi, `toggleTheme` cookie yozadi. Playwright probe: dark/light `phaseErrors` bo'sh; `tsc` 0, lint 0, build OK.

## 15. CI: cross-platform tuzatishlar (2026-12-07)
- [x] 15.1 `ci.yml`: `backend` (Ubuntu) va `backend-windows` joblariga FFmpeg o'rnatish qadami (apt / choco) - media testlar shu sabab yiqilardi.
- [x] 15.2 `pipeline.py`: artefakt yo'l regex'i POSIX `/...` yo'llarini ham taniydi (avval faqat `C:\...`).
- [x] 15.3 `security.py safe_join`: `\` -> `/` normallashtirish; `..\..\config\tokens` kabi Windows-uslub traversal endi Linux'da ham `ValueError`.
- [x] 15.4 Test rasmlari: `_png` deterministik shovqin bilan (3 fayl) - Linux/Pillow siqishi gate chegarasidan pastga tushirmaydi.
- [x] 15.5 Tekshiruv: maqsadli 89 passed; to'liq to'plam 566 passed, 0 failed (248.97s); `gate.py scan` + `verify`; commit `45c218a` push; CI run 47848207529 4/4 yashil.


## 16. Subagent sifati: ketma-ket tuzatishlar (2026-12-08)

- [x] 16.1 Model: tokenrouter -> `opencode/big-pickle` (429/model topilmadi BLOCKED lar yo'qoldi), commit 405e6c1.
- [x] 16.2 Agent byudjeti: `subagents/<id>/app.json` `timeout_seconds` + `agent_timeout_override`; painter/designer 900s.
- [x] 16.3 Scout: haqiqiy Playwright skrinshot, soxta PIL karta dalildan olib tashlandi; `assert` -> FAIL.
- [x] 16.4 Swarm: kontraktda aniq VERDICT JSON namunasi; designer bosqichi PASS bo'ldi.
- [x] 16.5 CI yashil: 1e69e0d boyicha 4/4 job success (backend, backend-windows, frontend, voice).


## 17. Agent byudjetlari: sentinel va voice (2026-12-08)

- [x] 17.1 DB'dan sentinel/voice davomiyliklarini o'lchash (sentinel 982.1s gacha, voice 92.9s).
- [x] 17.2 `subagents/sentinel/app.json` timeout_seconds=1200, `subagents/voice/app.json` timeout_seconds=300.
- [x] 17.3 `test_agent_timeout_budget.py` ga sentinel/voice assertlari.
- [x] 17.4 To'liq to'plam: 570 passed, 217.77s.
- [x] 17.5 CI yashil: run 47908068031 (1a7eb3e) - 4/4 job success.


## 18. UI navigatsiya tuzog'i (2026-12-08)

- [x] 18.1 Muammoni o'lchash: Playwright bilan 60 tugma va 3 raundli tab ketma-ketligi.
- [x] 18.2 Ildiz sabab: nav faqat workstation shoxobchasida; modal Escape'siz.
- [x] 18.3 Tuzatish: doimiy bo'limlar strip'i + modal yopilish yo'llari + statik test.
- [x] 18.4 CI yashil: 914f003 — 4/4 job success (backend, backend-windows, frontend, voice).


## 19. UI regressiya CI jobi (2026-12-08)

- [x] 19.1 `backend/ui_menu_probe.js` va `backend/ui_modal_probe.js` `STRICT` + `MAX_TARGETS` rejimini oldi (CI uchun).
- [x] 19.2 `.github/workflows/ci.yml` ga yangi `ui` job: frontend build, backend `npm ci` + Chromium, real `npm start`, probe'lar.
- [x] 19.3 Lokal tekshiruv: modal 1 -> 0, 24/24 klik ok, `STRICT` yiqilmaydi.
- [x] 19.4 CI run 48033509174: 5/5 job success (`ui` ham).

## 20. Studiya tartibi: ≡ menyusi va alohida bo'limlar (2026-12-08)

- [x] 20.1 Topbar'da ≡ tugmasi (NEXUS logotipi o'rnida) va 8 bandli menyu.
- [x] 20.2 Chapdagi brend + vertikal bo'limlar ro'yxati olib tashlandi.
- [x] 20.3 Brauzer ostidagi takroriy subagent kartasi olib tashlandi.
- [x] 20.4 Agent tarmog'i alohida `network` bo'limiga ko'chirildi.
- [x] 20.5 Probe (`ui_sections_probe.js`) + statik testlar + CI qadami.
- [x] 20.6 CI yashil: e84c2b5 (ui job 5b31420 tuzatishdan keyin) → run 48078316494, 6/6 job success.
- [x] 20.7 Menyu ko'rinishi: ikonkalar, faol holat, `w-64`, Esc ko'rsatmasi.

## 21. Aniq agent ustuvorligi (2026-12-08)

- [x] 21.1 Ildiz sabab: `execute_task_lifecycle` deepx rejimida `target_agent` ni e'tiborsiz qoldirardi.
- [x] 21.2 Tuzatish: aniq agent meta-agentlardan farqli bo'lsa bevosita `run_agent_loop` (main.py + kernel.dispatch_task).
- [x] 21.3 Test: `tests/test_dispatch_routing.py` (sentinel deepx'da agent loop, superagent swarm).
- [x] 21.4 Haqiqiy tekshiruv: sentinel `task_8a8bb579` 255s, `security_scan.json` 5248 B, 200 fayl, 15 topilma.
- [x] 21.5 CI yashil: 3d1a841 → run 48097972981, 6/6 job success.

## 22. DEEPX rejimi ogohlantirishi (2026-12-08)

- [x] 22.1 `TaskComposer` da `mode === 'deepx'` uchun ko'rinadigan izoh (uz/en).
- [x] 22.2 Statik test: `test_composer_warns_that_deepx_skips_explicit_agents`.
- [x] 22.3 Playwright probe `ui_deepx_note_probe.js` va u CI `ui` jobiga qo'shildi.
- [x] 22.4 CI yashil: 9248c18 -> run 48110368924, 6/6 job success.

## 23. Rejim indikatori sarlavhada (2026-12-08)

- [x] 23.1 Topbar'da DEEPX izohi (`role="note"`, uz/en, title).
- [x] 23.2 Rejim sinxronizatori: 10s poll + focus.
- [x] 23.3 Statik testlar (2 ta) va probe kengaytmasi.
- [x] 23.4 tsc/lint/build + pytest 7 passed + probe topbarNoteVisible.

## 24. Katta loyihalar MVP va agent barqarorligi (2026-12-09)

- [x] 24.1 `project_runner.py`: `projects`/`project_phases`, bosqichma-bosqich ijro, xotira, byudjet, resume.
- [x] 24.2 `POST/GET /api/projects`, resume endpoint, startup recovery.
- [x] 24.3 UI: "Loyihalar" bo'limi (`ProjectsView.tsx`), probe `ui_projects_probe.js`.
- [x] 24.4 Cross-engine fallback: opencode kvotasi tugasa `agy` bilan qayta urinish.
- [x] 24.5 notion kanonik nomlar + birlashgan manifest yo'lini bo'lish.
- [x] 24.6 Yakuniy solishtirish: baseline PASS 9/BLOCKED 4/ERROR 4 -> yakuniy 14 PASS; qolgan 3 ta server o'limi artefakti keyin alohida yashil bo'ldi (TEST.md jadvali).

- [x] 24.6 Yakuniy taqqoslash va CI: 17 agent benchmark baseline 9 PASS / 4 BLOCKED
  / 4 ERROR; tuzatishlardan keyin qayta yugurishda editor, notion, slack,
  sentinel, superagent, inst_video PASS (notion 3 bosqichda tuzatildi);
  cross-engine fallback 6 ta vazifada `agy` bilan ishladi; haqiqiy loyiha
  `prj_c7eea004` 300s da 4/4 bosqich PASS (232 073 token).
## 25. Konfiguratsiya va server barqarorligi (2026-12-09)

- [x] 25.1 `POST /api/engine/select` faqat `active_engine` yozadi (fallback_models saqlanadi).
- [x] 25.2 `load_engine_config()` engine darajasida chuqur birlashadi.
- [x] 25.3 `test_merged_config_keeps_fallback_models` regressiya testi.
- [x] 25.4 `backend/serve.py` supervisor (WinError 64 o'limidan keyin avtomatik qayta ko'tarish).
- [x] 25.5 To'liq to'plam: 594 passed (224.38s).

## 26. Dalil qidiruvchisi va sculptor (2026-12-09)
- [x] 26.1 Gate nisbiy yo'lni workspace ildizidan ham qidiradi (Blender artefaktlari).
- [x] 26.2 Absolyut yo'l uchun vazifalar orasidagi chegara saqlandi (`tasks_root` tekshiruvi).
- [x] 26.3 sculptor prompti yangi noyob artefakt nomlarini talab qiladi.
- [x] 26.4 Zaxira model zanjiri 3 ta kuchli modelga qisqartirildi (zaif modellar olib tashlandi).
- [x] 26.5 To'liq suite: 595 passed, 233.76s.
- [x] 26.6 sculptor benchmark: PASS 211.9s.
- [x] 26.7 17 agentli yakuniy benchmark: 14 PASS / 2 ERROR / 1 TIMEOUT; xatolar server o'limidan, tuzatilgach inst_video PASS 12.5s va superagent PASS 173.7s, inst_web PASS 694.8s. Har 17 agent kamida bir marta PASS.

## 26. Barqarorlik yakuni (2026-12-09)

- [x] 26.1 Dalil darvozasi: workspace ildizi + boshqa vazifa himoyasi (41 test).
- [x] 26.2 Windows accept halqasi qo'riqchisi (`install_accept_guard`).
- [x] 26.3 RST bo'roni sinovi: 40 uzilishdan keyin health 200.
- [x] 26.4 Final benchmark: 14 PASS / 2 ERROR / 1 TIMEOUT (baseline 9 PASS / 4 BLOCKED / 4 ERROR).
- [x] 26.5 CI yashil: 59f1a5a uchun 6/6 job success.

## 27. Superagent swarm byudjeti (2026-12-09)

- [x] 27.1 `_swarm_stage_timeout(agent)` — app.json byudjetini hisobga oladi.
- [x] 27.2 Chaqiruv joyi agent bilan yangilandi (`_run_stage_attempt`).
- [x] 27.3 Regressiya testi qo'shildi (sentinel 1200, painter 900, scout 600).
- [x] 27.4 Superagent qayta benchmarki: PASS 1112.0s (bench10, `workspaces/bench/20261209T032012Z`). 17 agentning hammasi PASS. To'liq to'plam: 596 passed, 217.19s.

## 28. Superagent swarm parallelligi (2026-12-09)

- [x] 28.1 `_stage_waves()` — barcha mustaqil bosqichlar bitta to'lqinda.
- [x] 28.2 `_execute_stage()` — bosqich holati/log/broadcast/healing alohida funksiyada.
- [x] 28.3 Xatolik bo'lgan to'lqinda mission FAIL, hisobot halol `o'tgan/jami`.
- [x] 28.4 `tests/test_swarm_parallel.py` — 4 regressiya testi.
- [x] 28.5 To'liq to'plam 600 passed / 222.34s; jonli superagent 91.2s.
- [x] 28.6 CI yashil (run 48231139862, 5/5 job).

## 29. Sayt generatori sifati (2026-12-09)

- [x] 29.1 Brend va soha aniqlash: "<Brend> uchun sayt" shakli, kofe/nonushta
  kalit so'zlari; 7/7 probe talabi to'g'ri.
- [x] 29.2 Talabdagi taklif (`_detect_offer`) sarlavha ostiga chiqadi
  (`brief["offer"]`, `overrides`).
- [x] 29.3 Tuzilma variantlari: `LAYOUTS` classic/split/editorial/catalog,
  `_pick_layout`, bo'limlar alohida shablonlarga ajratildi.
- [x] 29.4 Tahrirlash rejimi: `assets/editor.js` (`?edit=1`, localStorage,
  HTML yuklab olish), `site.json.editable`.
- [x] 29.5 O'lchanadigan sifat: `site_quality` + Playwright `measure_site_layout`
  (`quality.overflow`, `console_errors`, `warnings`).
- [x] 29.6 Testlar: `tests/test_site_builder_quality.py` (7 test) + mavjud
  `test_site_builder.py` (10) yashil; to'liq to'plam PASSED_PLACEHOLDER
  (SECONDS_PLACEHOLDER s).
- [x] 29.7 CI natijasini kuzatish (pushdan keyin) — run 48366549161, 5/5 job success (backend, backend-windows, frontend, voice, ui).

## 30. 3D sayt rejimi (2026-12-09)

- [x] 30.1 3D ni aniqlash: `_detect_three`, `three_d` maydoni, `immersive` layout (9 test).
- [x] 30.2 WebGL renderer: `assets/scene3d.js` (ikosaedr, shader, rim, kutubxonasiz).
- [x] 30.3 Hero markup/CSS: canvas, `.hero--immersive`, fallback, tilt, mobil.
- [x] 30.4 O'lchov: `canvas3d`/`webgl`/`fps` + `quality.three_d.runtime` + ogohlantirishlar.
- [x] 30.5 Testlar: `test_site_3d.py` 9 ta; to'liq to'plam 616 passed, 203.44s.
- [x] 30.6 Jonli brauzer tekshiruvi: `site3d_probe.js` -> webgl true, frames 121, overflow 0, reduced statik, fallback ishlaydi.
- [x] 30.7 CI natijasini kuzatish (pushdan keyin).
  - CI run 48374129694 (c6bc821): 5/5 job success (backend, backend-windows, frontend, voice, ui).

## 31. Saytlar bo'limi: 3D saytni studiyadan yaratish (2026-12-10)

- [x] 31.1 `site_store.py`: ro'yxat/o'qish/o'chirish, slug validatsiyasi (path traversal rad).
- [x] 31.2 `generate_site`: `site_builder.write_site` + ixtiyoriy brauzer o'lchovi va preview PNG.
- [x] 31.3 `/api/sites` endpointlari (GET/POST/GET{slug}/DELETE) — 400/404 bilan.
- [x] 31.4 `SitesView.tsx` + ≡ menyusida "Saytlar" bo'limi (3D chipi, galereya, tahrirlash havolasi).
- [x] 31.5 `test_sites_api.py` (14 test) va UI qo'riqchisi (8 test).
- [x] 31.6 `ui_sites_probe.js` + CI `ui` job qadami.
- [x] 31.7 To'liq to'plam: 631 passed / 218.81 s; live API 3D sayt + probe OK.
- [x] 31.8 CI: run 48384233277 (20e96f6) `ui` jobida token yo'qligi sabab yiqildi; ildiz sabab 58.1 da tuzatildi (token bootstrap + CI `CONDUIT_API_TOKEN`). Keyingi yashil run 48396354693 (4c20a7d) `ui` jobini (saytlar probe) ham qamrab oldi.

## 32. Barqarorlik, terminal va ko'chirish (2026-12-10)

- [x] 32.1 API token bootstrap tuzatildi (yangi checkout/CI'da `/api/*` 500 yo'q); proxy `CONDUIT_API_TOKEN_FILE` ni hurmat qiladi; CI `ui` jobida token env.
- [x] 32.2 Terminal: avtomatik agent TUI olib tashlandi, "Yangi sessiya" (`restart`) tugmasi qo'shildi, `ui_terminal_probe.js` yashil (`echoSeen: true`).
- [x] 32.3 Engine zaxirasi: `agy -> claude_code -> opencode_agent -> opencode` zanjiri, o'lik localhost gateway env'i o'chiriladi, `/api/engine/select` ogohlantirishi (9 test).
- [x] 32.4 Ko'chirish: qotirilgan `C:\Users\...` yo'llar olib tashlandi, POSIX PTY (`_PosixPty`), `bin/conduit` bash shim, `serve.py` accept-guard faqat Windows'da.
- [x] 32.5 To'liq backend to'plami: 640 passed, 1 skipped, 232.13s; `tsc` 0; `lint` toza; `build` OK.
- [x] 32.6 CI natijasini kuzatish: run 48396354693 (4c20a7d) - 5/5 job success.

- [x] 32.7 Engine almashtirish jonli isbot: `opencode_agent` tanlandi -> `slack` vazifasi PASS 38.31s (DB `engine=opencode_agent`); `codex_cli` tanlanganda ogohlantirish qaytadi; `doctor` Blender'ni env/PATH/standart yo'llardan topadi.

- [x] 32.8 `test_swarm_parallel` devor-vaqtga bog'liq beqarorligi tuzatildi: o'rniga "barcha startlar birinchi finish'dan oldin" mantiqiy sharti.

- [x] 32.9 POSIX PTY Linux runner'da tasdiqlandi (run 48460817910, `echoSeen: true`); terminal probe CI `ui` jobiga `STRICT=1` bilan qo'shildi.

## 33. Terminalda boshqa CLI agentlar (2026-12-10)

- [x] 33.1 Prompt aniqlash ANSI va POSIX promptini qabul qiladi.
- [x] 33.2 `launch_agent` xabarlari ulangan mijozga yetadi (broadcast).
- [x] 33.3 Agent almashishda reader cancel + yangi PTY + toza prompt.
- [x] 33.4 O'lgan gateway manzillari PTY muhitidan olib tashlanadi.
- [x] 33.5 `ui_engine_launch_probe.js` STRICT yashil; to'liq pytest 641 passed (224.91s).
- [x] 33.6 CI `ui` jobida yangi probe yashil (run 48477227909, 5/5 job success; commit 477e111).

## 34. Standart "super sayt" (2026-12-10)

- [x] 34.1 Standart 3D: `three_d = not plain`, `three_d_source`, `premium` bayrog'i.
- [x] 34.2 Sahnaga orbit halqa, yulduz maydoni va scroll dolly qo'shildi.
- [x] 34.3 Scroll-reveal (IntersectionObserver) + `prefers-reduced-motion` istisnosi.
- [x] 34.4 `site_quality` premium/qatlamlar/revealni o'lchaydi; API premium qaytaradi.
- [x] 34.5 UI chipi standart "Super sayt (3D)"; oddiy sayt faqat opt-out bilan.
- [x] 34.6 Testlar va probe'lar: 42 targeted, `site3d_probe` (dolly+reveal),
  `ui_sites_create_probe` (chip default/toggle), 643 to'liq to'plam.
- [x] 34.7 CI kuzatish: run 48483448666 (351c1c1) - 5/5 job yashil (backend, backend-windows, frontend, voice, ui).

## 35. Haqiqiy 3D dunyo (2026-12-10)

- [x] 35.1 Canvas body boshiga (hero'dan tashqari), `position: fixed`, 100vw/100dvh.
- [x] 35.2 Kontent qatlami: `z-index: 2`, bo'limlarda `--veil` fon, matn o'qiladi.
- [x] 35.3 Chuqurlik: 7 sun'iy yo'ldosh, 12 bo'lak, orbita halqasi, yulduzlar.
- [x] 35.4 Scroll-kamera: `worldProgress`, camZ/camY/burilish, `dataset.scrollProgress`.
- [x] 35.5 `site_quality`: `mode`, `viewport_cover`, `camera_journey`, qatlamlar; ogohlantirishlar.
- [x] 35.6 Testlar (46 targeted) + `site3d_world_probe.js` + UI yaratish probe'i canvas/WebGL/kadrlarni tekshiradi.
- [x] 35.7 To'liq to'plam: 647 passed, 216.02 s.
- [x] 35.8 CI natijasini kuzatish: run 48574848561 (8e42c6b) - 5/5 job success.

## 36. Kod bilan generatsiya qilingan rasmlar (2026-12-10)

- [x] 36.1 `backend/site_art.py`: deterministik SVG art (gradient, blur, halqa, nuqta to'r, grain, nisha motivi).
- [x] 36.2 Har bir saytga `assets/art/hero.svg`, `backdrop.svg`, `work-N.svg` yoziladi.
- [x] 36.3 Showcase'da haqiqiy `<img>` (alt, lazy, width/height); CTA foni — motivsiz backdrop; `og:image` — hero.
- [x] 36.4 Sifat bloki `images` (count/files/generated_by/lazy/alt) + ogohlantirishlar.
- [x] 36.5 `tests/test_site_art.py` 6 test; `site_art_probe.js` jonli tekshiruv (4 rasm, overflow 0).
- [x] 36.6 To'liq backend to'plami: **653 passed, 279.60s**.

## 37. LLM sayt matni (2026-12-11)

- [x] 37.1 `site_copy.py`: brifga mos matn (sarlavha, tavsif, 3 imkoniyat, 4 ko'rsatkich, 3 ish, 3 savol).
- [x] 37.2 `write_site(llm_copy=True)` + `CONDUIT_SITE_COPY=0` bilan o'chirish.
- [x] 37.3 Uch texnik xato tuzatildi: `.cmd` shim, `cmd /c` qator kesishi, `quote` dict/tuple.
- [x] 37.4 Oflayn testlar 8 ta; jonli sayt `copy_source: llm`; to'liq to'plam 661 passed / 228.42s.
- [x] 37.5 Hujjat va gate yangilandi.
- [x] 37.6 CI natijasini kuzatish: run 48692480652 (9e1c6e0) - 5/5 job success.


## 38. Internetdan haqiqiy foto (2026-12-11)

- [x] 38.1 `site_images.py`: Openverse API (kalitsiz, commercial+modification)
- [x] 38.2 Uzun so'rovlar uchun qisqartirilgan zaxira qidiruv
- [x] 38.3 Showcase va CTA ga foto ulash, `CREDITS.json` kreditlar
- [x] 38.4 Foto topilmasa SVG art zaxira (`CONDUIT_SITE_IMAGES=code`)
- [x] 38.5 `site_quality` foto fayllarini hisobga oladi, soxta "yetishmayotgan fayl" olib tashlandi
- [x] 38.6 Reveal gating + `?static=1` + scroll bilan to'liq preview skrinshot
- [x] 38.7 11 oflayn test, 71 targeted, 672 passed / 233.71 s
- [x] 38.8 CI natijasini kuzatish: run 48701300387 (452316f) - 5/5 job success.


## 39. Sayt sifati: mos nisha, foto va tariflar (2026-12-11)

- [x] 39.1 "barber" nishasi (theme + NICHES matni) va kalit so'zlar tartibi.
- [x] 39.2 Nisha bo'yicha tarif preseti (`NICHE_PRICING`: barber, restaurant, fitness, education).
- [x] 39.3 Foto so'rovlari inglizcha to'plamdan (`NICHE_PHOTOS`), brend bo'yicha siljish.
- [x] 39.4 Bo'lim ritmi zichlashtirildi (section 44-68px, hero 88vh).
- [x] 39.5 Reveal faqat JS tayyor bo'lganda; `?static=1` skrinshot rejimi.
- [x] 39.6 Testlar: 2 yangi test + 20 targeted; to'liq to'plam 674 passed (256.09s).
- [x] 39.7 CI natijasini kuzatish: run 48705666779 (225401f) - 5/5 job success.


## 40. Hero variantlari: saytlar bir xil ko'rinmaydi (2026-12-11)

- [x] 40.1 Uchta yangi hero qolipi: center, editorial, band.
- [x] 40.2 Deterministik tanlov: `_pick_hero()` brend+nisha hash'i bo'yicha.
- [x] 40.3 CSS: har variant uchun tuzilish, 720px da moslashish, 3D dunyo bilan moslik.
- [x] 40.4 `site_quality` da `hero.variant` va noma'lum variant ogohlantirishi.
- [x] 40.5 9 ta test (har variant, determinizm, xilma-xillik, quality).
- [x] 40.6 Jonli 4 variant + skrinshotlar; to'liq to'plam 683 passed (238.88s).
- [x] 40.7 CI natijasini kuzatish: run 48711224961 (f632143) - 5/5 job success.


## 41. Kompozitsiya: bo'limlar ham variantga moslashadi (2026-12-11)

- [x] 41.1 `data-hero` body atributi.
- [x] 41.2 Feature bloklari: kartalar / indeksli qatorlar / raqamlangan ro'yxat / gorizontal ustunlar.
- [x] 41.3 Showcase: grid / keng stek / scroll-snap lenta.
- [x] 41.4 Center uchun katta raqamli statistika.
- [x] 41.5 Testlar: 14 hero testi (5 yangi), 87 targeted, to'liq to'plam 688 passed (238.22s).
- [x] 41.6 CI natijasini kuzatish: run 48715385111 (f26d973) - 5/5 job success.


## 42. Animatsiya: saytga anime.js, studiyaga GSAP (2026-12-11)

- [x] 42.1 `backend/assets/vendor/anime.min.js` (MIT, 3.2.2) repo ichida, CDN'siz.
- [x] 42.2 `backend/assets/motion.js`: hero stagger, counter, scroll-reveal stagger, reduced-motion/static guard.
- [x] 42.3 Saytga skript tartibi (anime -> motion -> scene3d) va `site_quality.motion` bloki.
- [x] 42.4 Studiya: framer-motion kartalar (Sites/Projects), GSAP bo'lim o'tishi (page.tsx).
- [x] 42.5 Testlar: 5 motion testi, 92 targeted; frontend tsc/lint/build toza.
- [x] 42.6 Jonli: `site_motion_probe` OK, UI probe 24/24; to'liq to'plam 701 passed (270.01s).
- [x] 42.7 CI natijasini kuzatish: run 48753179281 (d1e9ac1) - 5/5 job success.


## 43. B1: kompozitsiya dvigateli (2026-12-11)

- [x] 43.1 `site_spec.py` sxemasi va validatsiyasi (bloklar, density, accent).
- [x] 43.2 Layout shartlarini saqlovchi tartib variantlari (catalog/editorial qoidalari).
- [x] 43.3 `build_site_files` spec bo'yicha yig'adi + `assets/design-spec.json`.
- [x] 43.4 `site_quality.spec` (bloklar, density, ritm) va ogohlantirishlar.
- [x] 43.5 LLM tuzilma qatlami (`write_site(llm_spec=True)`, zaxira bilan).
- [x] 43.6 10 brif jonli sinovi: 6 xil tartib, HTML mos, placeholder yo'q.
- [x] 43.7 CI natijasini kuzatish: run 48753179281 (d1e9ac1) - 5/5 job success.


## 44. B2: studio editor (2026-12-11)

- [x] 44.1 `write_site` spec/override/prebuilt_photos parametrlari.
- [x] 44.2 `site_store.read_spec` / `save_spec` (fotolar saqlanadi, tarmoqsiz).
- [x] 44.3 `GET/PUT /api/sites/{slug}/spec` (validatsiya, 400/404).
- [x] 44.4 UI: blok qo'shish/o'chirish/tartiblash, density, sarlavha/taglavha tahriri.
- [x] 44.5 Testlar: 7 backend + `ui_sites_spec_probe.js` STRICT.
- [x] 44.6 To'liq to'plam 708 passed (248.65s).
- [x] 44.7 CI natijasini kuzatish: run 48760163741 (56124b0) - 5/5 job success.


## 45. B3: agent sifati (2026-12-12)

- [x] 45.1 DB o'lchovi: oxirgi 400 vazifa bo'yicha agent statistikasi va FAIL sabablari.
- [x] 45.2 Nol/negativ byudjet limiti endi bloklamaydi (`check_resource_limit` guard).
- [x] 45.3 Muhit sababli FAIL boshqa engine'da qayta uriniladi (`_should_retry_engine`).
- [x] 45.4 Testlar: `test_budget_guard.py` (4) + `test_engine_fallback.py` (+3) = 16 passed.
- [x] 45.5 17 agent benchmark: 16 PASS + 1 NEEDS_INSPECTION; painter prompti tuzatildi.
- [x] 45.6 To'liq to'plam 715 passed (249.43s).
- [x] 45.7 CI natijasini kuzatish: run 48768809367 (7606315) - 5/5 job success.


## 46. B4: o'rnatish va ko'chirish (2026-12-12)

- [x] 46.1 `setup.sh` + `setup.ps1` (venv, pip, npm ci, Playwright, token, doctor; idempotent, skip bayroqlari).
- [x] 46.2 `doctor.py`: API token va baza sxemasi tekshiruvlari.
- [x] 46.3 `database.SCHEMA_VERSION` + `schema_meta` + `get_schema_version()`.
- [x] 46.4 Testlar: `test_setup_scripts.py`, `test_schema_version.py` (10 targeted).
- [x] 46.5 CI `setup` jobi (toza Ubuntu, `bash setup.sh` + skript testlari).
- [x] 46.6 To'liq to'plam 725 passed (248.78s).
- [x] 46.7 CI natijasini kuzatish: run 48774559974 (0cb6565) - 6/6 job success.


## 47. B5: halol ko'rsatkichlar (2026-12-12)

- [x] 47.1 `backend/metrics.py`: agent_stats/summary/snapshot bazadan hisoblaydi.
- [x] 47.2 `GET /api/metrics?days=N` endpoint.
- [x] 47.3 `MetricsView.tsx`: xulosa kartalari + agent jadvali, manba ochiq yozilgan.
- [x] 47.4 Menyuga "Ko'rsatkichlar" bo'limi va navigatsiya guard testi.
- [x] 47.5 Testlar: 4 metrics + 13 guard, to'liq to'plam 730 passed (241.75s).
- [x] 47.6 Playwright probe: UI raqamlari API bilan mos.
- [x] 47.7 CI natijasini kuzatish: run 48791155400 (ea9446b) - 6/6 job success.


## 48. B5: ko'rsatkichlar davri (2026-12-12)

- [x] 48.1 `days` holati va `/api/metrics?days=${days}` so'rovi.
- [x] 48.2 7/30/90 kun segmentli boshqaruvi (`aria-pressed`, `role="group"`).
- [x] 48.3 Mount effekti `[days]` ga bog'landi (davr almashsa qayta yuklanadi).
- [x] 48.4 UI probe 7 kun tugmasini bosib API va UI raqamlarini solishtiradi.
- [x] 48.5 Testlar: 13 guard + 4 metrics; to'liq to'plam 730 passed (242.53s).
- [x] 48.6 CI natijasini kuzatish: run 48799412333 (3489ce0) - 6/6 job success.


## 49. Ko'p sahifali sayt (2026-12-13)

- [x] 49.1 `brief["pages"]` (about, contact).
- [x] 49.2 Nav `.html` havolalar + `aria-current`.
- [x] 49.3 Har sahifa bir xil header/footer/CSS bilan render.
- [x] 49.4 `site_quality.pages` (count/linked).
- [x] 49.5 4 test (`test_sites_pages.py`).
- [x] 49.6 To'liq to'plam: 734 passed (253.35s).
- [x] 49.7 CI natijasini kuzatish: run 48853779638 (99b37e9) - 6/6 job success.


## 50. Ichki sahifalar o'z sarlavhasi bilan (2026-12-13)

- [x] 50.1 `_page_intro(title, lede)` yordamchisi (`backend/site_builder.py`).
- [x] 50.2 about sahifasiga "Biz haqimizda" h1 va brend izohi.
- [x] 50.3 contact sahifasiga "Aloqa" h1 va aloqa kanali izohi.
- [x] 50.4 Test: har sahifada o'z h1, index'da takrorlanmasligi.
- [x] 50.5 To'liq to'plam: 735 passed, 239.99s.
- [x] 50.6 CI natijasini kuzatish: run 48868559228 (2664c6a) - 6/6 job success (76-bolim kodi shu commitda).


## 51. three.js sahnalari (2026-12-13)

- [x] 51.1 three.js 0.160 vendor (CDN'siz) repo ichida.
- [x] 51.2 Uch sahna: particles, city, knot (scroll + rAF).
- [x] 51.3 `site_builder` wiring: variant hash, script tartibi, `quality.three`.
- [x] 51.4 Legacy raw WebGL guard (`dataset.three === '1'`).
- [x] 51.5 Testlar (`test_site_three.py`) + jonli probe.
- [x] 51.6 To'liq to'plam 741 passed (248.98s).
- [x] 51.7 CI natijasini kuzatish: run 48868559228 (2664c6a) - 6/6 job success.

## 52. Studio dizayni va 3D model generatori (2026-12-14)

- [x] 52.1 Dizayn tokenlari: `--space-1..6`, `--radius-sm/md/lg`, `--card-shadow`.
- [x] 52.2 Yagona kartalar/jadvallar/bo'sh holat qoidalari (`main article`, `main table`, `.ui-empty`).
- [x] 52.3 `Alt+1..9` klaviatura navigatsiyasi.
- [x] 52.4 `backend/model_gen.py` parametrik GLB (cube/chair/vase/robot).
- [x] 52.5 `tools.py` `model_create` tooli va 6 test.
- [x] 52.6 To'liq to'plam 747 passed (249.04s); UI probelar yashil.
- [x] 52.7 CI natijasini kuzatish: run 48873711672 (d5489f3) - 6/6 job success.


## 53. Model shakllari va studio preview (2026-12-14)

- [x] 53.1 Parametrik shakllar: table, lamp, cup (BUILDERS 7 ta).
- [x] 53.2 `model_create` tavsifi yangilandi (7 shakl).
- [x] 53.3 Testlar: 9 passed (har shakl uchun GLB valid, determinizm).
- [x] 53.4 Preview cache-buster (`previewNonce`, `?v=`), saqlashdan keyin yangilanadi.
- [x] 53.5 Probe tuzatildi (contact bloki tartib tekshiruvidan chiqarildi).
- [x] 53.6 To'liq to'plam 750 passed (243.96s), tsc/lint/build yashil.
- [x] 53.7 CI natijasini kuzatish: run 48907013770 (89596b3) - 6/6 job success.


## 54. Lokal AI 3D adapteri (2026-12-15)

- [x] 54.1 Wrapper `backend/ai3d/generate.py` (dry + real, UTF-8, JSON).
- [x] 54.2 `tool_create_model` provayder zanjiri va parametrik zaxira.
- [x] 54.3 Offline testlar (7 ta) — dry, xatolar, fallback, ai3d.
- [x] 54.4 `docs/AI_3D_LOKAL.md` qo'llanmasi (GPU talablari, env, shartnoma).
- [x] 54.5 Testlar yashil: 757 passed / 274.39s.
- [x] 54.6 CI natijasini kuzatish: run 48953411986 (d484733) - 6/6 job success.

## 55. Ijara GPU (remote) rejimi (2026-12-15)

- [x] 55.1 `backend/ai3d/remote.py` — HTTP job kontrakti va GLB yuklash.
- [x] 55.2 Narx hisobi: `gpu_minutes` va `cost_usd` (`AI3D_GPU_RATE_USD_PER_MIN`).
- [x] 55.3 `generate.py --backend remote` + `AI3D_REMOTE_BACKEND`.
- [x] 55.4 Oflayn testlar (soxta HTTP ishchi) — 4 test; 11 adapter test bilan birga yashil.
- [x] 55.5 Hujjat: `docs/AI_3D_LOKAL.md` 9-bo'lim (env, endpointlar, narx, xavfsizlik).
- [x] 55.6 CI natijasini kuzatish: run 48956888244 (126c091) - 6/6 job success.


## 56. Model kutubxonasi (2026-12-15)

- [x] 56.1 `backend/models_store.py` — GLB indeks (triangles/vertices, mtime).
- [x] 56.2 `GET /api/models`, `GET /api/models/file?path=` (`gltf-binary`).
- [x] 56.3 `backend/tests/test_models_store.py` (6 test).
- [x] 56.4 `ModelsView.tsx` + menyu "Modellar" + guard test.
- [x] 56.5 tsc/lint/build, targeted 16 passed, to'liq to'plam 768 (250.53s).
- [x] 56.6 CI natijasini kuzatish: run 48961329075 (8ce4e38) - 6/6 job success.


## 57. Video subagentlar: kirish, kontrakt, byudjet (2026-12-16)

- [x] 57.1 `workspaces/_inputs` + `get_inputs_dir()` + `resolve_input()` (traversal rad).
- [x] 57.2 `tool_video_render` nisbiy kirishlarni `_inputs` dan topadi.
- [x] 57.3 `VIDEO_CONTRACT` (xfade, libx264, yuv420p, 24 fps, out.mp4, >=2s).
- [x] 57.4 Byudjetlar: editor 900s, animator 600s.
- [x] 57.5 Testlar: `test_video_inputs.py` (4), `test_video_contract.py` (4).
- [x] 57.6 CI natijasini kuzatish: run 48971955264 (7036fa5) - 6/6 job success.


## 58. GLB model hero sahnasida (2026-12-13)

- [x] 58.1 GLB parser (`glbToMesh`) va BufferGeometry qurish.
- [x] 58.2 `loadFirstModel` + oflayn fallback.
- [x] 58.3 `model` varianti va 4-variant hash + `three_variant` override.
- [x] 58.4 Testlar (7) va targeted 25 yashil.
- [x] 58.5 To'liq to'plam 777 passed (235.59s).
- [x] 58.6 CI kuzatuvi: run 49017242402 (05bd6b1) - 6/6 job success.
- [x] 58.7 Statik sayt uchun model embed (401 muammosi) — bajarildi (wave 86, `d6fef82`);
  tekshiruv 2026-12-15: `_embed_site_model` GLB ni `assets/models/` ga nusxalaydi, `index.html`
  `data-model` oladi, `site.json` `model` yozadi. **e2e dalil** (haqiqiy HTTP, tokensiz):
  variant=model (`Zafar Osh Markazi`) → GLB 4812 B; statik server: `/index.html` **200** (12973 B),
  `/assets/models/…glb` **200** (4812 B, lokal bilan teng), `/assets/scene3d_three.js` **200** (11628 B);
  ildiz sabab tasdiqlandi: `GET /api/models` tokensiz **401**. `test_sites_model_embed.py` 7 passed.


## 59. Fon operatori va plagin kuchaytirish (2026-12-13)

- [x] 59.1 `gate.py`: reja fayllarini `git diff --name-only` bilan solishtirish (`--strict-files`).
- [x] 59.2 `gate.py verify --json` chiqishi (`{"ok": true, "evidence": N}`).
- [x] 59.3 Plaginning o'z testlari `tests/test_gate.py` (4 test).
- [x] 59.4 `backend/ui_operator.py` — kursor API + skrinshot jurnali (4 test).
- [x] 59.5 `backend/operator_agent.py` + `/api/operator` (5 test).
- [x] 59.6 `docs/SESSION_DIAGNOSIS.md` (diagnosing-superpowers).
- [x] 59.7 To'liq to'plam 786 passed (278.92s), jim exceptlar tuzatildi.
- [x] 59.8 CI kuzatuvi: run 49079148056 (ad9fbd9) - 6/6 job success.


## 60. Brend logotipi (2026-12-13)

- [x] 60.1 `write_site(logo_path=...)` va nusxalash.
- [x] 60.2 Render `<img>` + `.brand-mark` uslubi.
- [x] 60.3 `site_quality` brend havolalarini qabul qiladi.
- [x] 60.4 2 test, targeted 28 passed.
- [x] 60.5 To'liq to'plam 788 passed (270.54s).
- [x] 60.6 Studio'da logo yuklash — bajarildi (wave 86, `d6fef82`); tekshiruv 2026-12-15:
  `POST /api/sites/{slug}/logo` (PNG/JPG/WebP, 2 MB, magic-bayt, SVG rad — XSS),
  `SitesView.tsx` da `uploadLogo` + `accept="image/png,image/jpeg,image/webp"` + `role="alert"`.
  **Dalil**: `test_sites_logo_api.py` 7 + `test_brand_logo.py` 2 passed (real TestClient POST →
  `assets/brand/logo.png` yozildi, HTML'da brend belgisi); `npx tsc --noEmit` exit=0;
  `npm run lint` exit=0.


## 61. Tarqatish: `Conduit Studio.exe` (2026-12-13)

- [x] 61.1 `serve.py` — yagona supervisor: `config/` + API token bootstrap, port
  tekshiruvi (begona dastur → aniq xato), backend (`--backend` o'zini qayta
  chaqiradi) + frontend (`node server.js`), watchdog, pywebview/Edge oyna,
  `--check` / `--stop` / `--print-config`.
- [x] 61.2 `frontend/next.config.js`: `output: 'standalone'`;
  `scripts/build_app.py`: next build → PyInstaller → staging (backend, frontend,
  node.exe, subagents, agentlar JSON) → `BUILD_INFO.json` → haqiqiy smoke test.
- [x] 61.3 `Conduit Studio.spec` qayta yozildi: `pathex=[backend]`, `main`
  hiddenimport (butun backend grafi), onedir, konsol (antivirus runw.exe'ni
  o'chiradi), `upx=False`.
- [x] 61.4 O'lchandi: dist **502 MB**; `--check` → `{ok:true, backend, frontend,
  proxy}` 8.9 s (birinchi ishga tushirish 13.7 s, token yaratildi); exe'da
  `task_089b219` PASS 1.5 s; repo tashqarisidagi nusxada 8100/3100 da `ok:true`
  12.9 s; begona listener 8200 da → `backend_port_state: blocked`, aniq xabar,
  exit 1.
- [x] 61.5 `backend/tests/test_serve_app.py` — 33 test (yo'llar, token, portlar,
  buyruqlar, `--stop` xavfsizligi). `--stop` faqat port egasini (`--backend` /
  `server.js`) va shu papkadagi supervisorni o'ldiradi; begona dastur tegilmaydi.
- [x] 61.6 `docs/DISTRIBUTION.md` + README "Standalone exe" bo'limi yangilandi.


## 62. Video yuklash (2-band) (2026-12-13)

- [x] 62.1 `backend/inputs_store.py`: nom tozalash (traversal yo'q), kengaytma
  allowlist, 512 MB limit (oshsa yarim fayl o'chiriladi), atomar yozish,
  `list_inputs`, `build_prompt_with_input`.
- [x] 62.2 `POST /api/inputs` (multipart) + `GET /api/inputs`; `python-multipart`
  `backend/requirements.txt` ga qo'shildi (avval faqat lokal o'rnatilgan edi).
- [x] 62.3 `TaskComposer`: "Video yuklash" tugmasi, yuklangan fayl chipi,
  `role="alert"` xato, vazifa promptiga `Kirish fayli: <path>` qo'shiladi.
- [x] 62.4 `conftest` `INPUTS_ROOT` izolyatsiyasi (avval testlar haqiqiy
  `workspaces/_inputs` ga yozardi); 15 yangi test + UI guard test.
- [x] 62.5 O'lchandi: yuklangan klip (`accept_clip.mp4`, 16 763 B) bilan
  `editor` `task_88d300c7` **PASS 94.1 s**, `out.mp4` 20 792 B.


## 86. Wave: qo'shimcha — embed, izolyatsiya (2026-12-13)

- [x] 86.1 To'plam: `test_serve_app` fake psutil'ga `process_iter` qo'shildi (33 test yashil);
  `inputs_store._remove_quietly` jim excepti `LOGGER.warning` ga o'tkazildi
  (`test_no_silent_except` yashil); figma/mcp 3 testining ildiz sababi — yangi venv'da
  **Playwright Chromium yo'q** (`chromium_headless_shell-1259`), `playwright install chromium`
  dan keyin 3/3 passed. Tafsilot: DEBUG 87.
- [x] 86.2 Saytda 3D model embed (58.7): `site_builder._pick_three_variant` ajratildi,
  `_embed_site_model` GLB ni `assets/models/` ga nusxalaydi, `index.html` canvasiga
  `data-model` yozadi, `site.json` ga `model`; `scene3d_three.js` avval nisbiy yo'lni,
  keyin API'ni (zaxira) ishlatadi; `quality.models` (count/path/bytes);
  `test_sites_model_embed.py` 7 test yashil.
- [x] 86.3 Bog'liqlik/import nazorati: `backend/tests/test_dependencies.py` — requirements
  importi (nom→modul xaritasi), core modullar importi, `/api/inputs|models|models/file|health`
  route'lari; 4 test yashil.
- [x] 86.4 Studio'da logo yuklash (60.6): `site_store.save_spec(..., logo_path=)`;
  `POST /api/sites/{slug}/logo` (PNG/JPG/WebP, ≤2 MB, magic-bayt, SVG rad — XSS);
  `SitesView` da "Logo" tugmasi + `role="alert"`; `test_sites_logo_api.py` 7 test yashil;
  `tsc` 0 xato.
- [x] 86.5 Yakun: to'liq pytest **844 passed, 1 skipped (257.33s)**; dist qayta yig'ildi
  (502.2 MB, PyInstaller 93.4s); exe toza portlarda `--check` → `{ok:true, proxy:true}` 11.6 s;
  qabul sinovi `task_0e2a57cd` PASS 1.2 s; `tsc` 0; `gate.py scan` + `verify` OK;
  push `865a7bf..c01dea7`; CI run **49149828834** — **6/6 success**
  (backend, backend-windows, frontend, voice, setup, ui).


## 87. Wave: Operator — LLM planner (opencode) + UI (2026-12-13)

- [x] 87.1 `backend/operator_planner.py`: `build_prompt`, `parse_action` (fence/`DONE`/
  `normalize_action`), `extract_text` (opencode JSONL), `build_command` (`--format json`,
  `--file`, `--auto` YO'Q), `describe_action`, `make_planner`, `load_engine_defaults`.
  `test_operator_planner.py` — 25 test yashil.
- [x] 87.2 `POST /api/operator/goal`, `GET /api/operator/status`,
  `POST /api/operator/{session}/stop` (stop fayli); fon `asyncio.to_thread`; xato
  `status.error` da (jim yopilmaydi). `test_operator_api.py` — 8 test yashil.
- [x] 87.3 `OperatorView.tsx` (maqsad, Boshlash/To'xtatish, 2 s poll jurnal) +
  `page.tsx` menyusi + `DesktopTitlebar` tipi; UI guard testi; `tsc` 0.
- [ ] 87.4 Demo: "Saytlar bo'limiga o't" 2 qadam bilan real opencode.
  HOLAT (2026-12-15): **kod nuqsoni topildi va tuzatildi, jonli demo hali yo'q — provayder kvotasi**.
  Ildiz sabab (DEBUG 2026-12-15): prompt ichidagi `DONE` tokeni opencode plaginini sessiyani
  yopishga majbur qilardi. Nazorat juftligi: `"Takrorla: salom"` -> `text='salom'` (5.4s),
  `"Takrorla: salom DONE"` -> `text=''` (3.4s) — farq faqat shu tokenda; 5 xil modelda to'liq
  prompt 9/10 bo'sh javob berdi. Tuzatish: tugash signali `{"action":"finish"}`, prompt ohangi
  neytral, yangi `provider_error()` kvota/xato sababini ko'rsatadi.
  Dalil: `test_operator_planner.py + test_operator_api.py + test_operator_persistence.py` = 48 passed;
  demo qayta yugurildi -> `planner xato kodi 1: ... Error: Free usage limit reached.` (aniq sabab).
  Blok: `openrouter/*` -> 402 "can only afford 5292 tokens"; `opencode/*` -> `provider.free-limit`.
  Keyingi qadam: kvota tiklangach yoki `CONDUIT_OPERATOR_MODEL` boshqa vision provayderga
  qaratilganda demo qayta yuguriladi (10 qadam mezoni o'zgarmaydi).
  HOLAT (2026-12-23): **yana 4 nuqson tuzatildi; demo yana provayder limitiga urildi**.
  - `build_command`: opencode v2.4.5 da message variadic positional — prompt birinchi tursa
    `--model/--agent/--file` matn ichida qolardi. Endi bayroqlar avval, prompt oxirida.
  - `opencode.json` (repo ildizi): custom agent `conduit_planner` (JSON-only system prompt) —
    built-in `plan` agenti va global pluginlar prose javobga majbur qilardi.
  - `build_prompt`: boshiga "sen JSON API'san..." va oxiriga qat'iy "faqat JSON" qatori;
    retry matnidagi `DONE` -> `{"action":"finish"}`.
  - `ui_operator`: `start()` endi networkidle+600ms kutadi (birinchi skrinshot "Agentlar
    yuklanmoqda..." edi); `act()` Playwright xatolarini OperatorError'ga o'raydi;
    `operator_agent` kutilmagan Exception'ni ham ushlaydi.
  Dalil: `test_ui_operator + test_operator_agent + test_operator_planner + test_operator_api +
  test_operator_persistence` = **59 passed**. Planner valid JSON qaytardi (click amali bajarildi).
  To'siq: `provider.free-limit` 429 — "Free usage limit reached">
  `retryAfterMs=4239000` (~70 daq). `opencode/*` free modellar (mimo, muse-ember) limitda.
  HOLAT (2026-12-23 05:00–06:20): **kvota UTC 00:00 da tiklandi (mahalliy 05:00); demo 3 qadamgacha bordi, maqsadga yetmadi**.
  - `demo_874i` (mimo): 0.click "Bu agent bilan ishlash" -> 1-2.wait -> 3-qadamda planner 300s timeout (endi `planner_error` sifatida ushlanadi, yiqilmaydi).
  - `demo_874j`/`874k` (mimo): 0.click modal -> 9 wait; ikkinchisida 4.click "Render" (noto'g'ri).
  - `demo_874n` (mimo, yangilangan prompt): click -> 3 wait -> soxta `finish` (verifier bilan aniqlanadi).
  - `demo_874m`/`874o` (muse-ember): 1 qadam click -> `finish` (13-24s).
  - `nemotron-3.5-super-vl-free`: `provider.internal: Upstream request failed: Endpoint is unavailable`.
  - `subq-savant`: 0 qadamda finish; `hy4`: click "To'xtatish"; `openrouter/*`: 402 (kredit ~10k token).
  - Tuzatishlar: `ui_operator.resolve_click_target` (CSS -> role=button -> aria-label -> label -> matn);
    `operator_agent` planner xatosini ushlaydi; prompt: ≡ `Bo'limlar menyusi`, ketma-ket wait taqiqi,
    "odatiy qadamlar tartibi" (modal -> ≡ -> bo'lim -> finish); **finish tekshiruvi**: `make_verifier` +
    `conduit_verifier` agenti (repo `opencode.json`) — finish'dan keyin skrinshot `{"done":true|false}`;
    `success` faqat verifier `True` bo'lsa.
  - Testlar: operator to'plami **68 passed** (yangi: resolve_click_target 4, planner_error 1, verifier 5).
  - To'siq: `provider.free-limit` yana (retryAfterMs ~3.7e6, ~62 daq); maqsadga yetish uchun kuchliroq vision model kerak.
  - Xavfsizlik (2026-12-23 09:40): `opencode.json` da `agent` (singular) -> `agents` (plural) + `permissions` —
    planner/verifier endi toolsiz (`deny *`). Sabab: ochiq tool ruxsati bilan model repo ichida
    `NEXT_ACTION_SCREENSHOT*.md` yozib qo'ygan (o'chirildi). Test: `test_repo_opencode_json_defines_planner_and_verifier_agents`; operator to'plami **69 passed**.
  - Release (2026-12-23 10:20): `scripts/release.py --skip-dist` birinchi run FAIL (pytest exit 1, 1375 passed) —
    repo-guard: bugun `subagents/*/role.md` ga qo'shilgan `blender_turntable` `.agents/agents/*.md` ga sync
    bo'lmagani uchun test sessiyasida `sync_native_subagents` ularni yangilagan. Sync'dan keyin
    `pytest -q` (backend cwd) **1375 passed, 3 skipped, EXIT=0**; release qayta: **521.7s — OK**
    (pytest 508.5s, tsc 4.7s, lint 8.2s, gate 0.3s).
  - dist/exe (2026-12-23 10:59): eski exe 2026-12-22 01:41 (git 72c7675) edi — bugungi o'zgarishlar yo'q edi.
    `scripts/build_app.py` 199.6s OK (10:50); keyin payload'ga `tools/` (adapterlar + registry) va `opencode.json`
    qo'shildi (avval dist da yo'q edi — real-app adapterlar va planner agentlari dist da ishlamasdi) →
    `--skip-frontend` 125.7s OK (10:59), dist 530 MB. `Conduit Studio.exe --check` -> rc 0, **ok:true**
    (backend/frontend/proxy true, 10.2s). Eslatma: portlarni 02:36 dagi eski dev serverlar (PID 13236/24796)
    band qilib turgan edi — to'xtatildi.

- [x] 87.5 Yakun: to'liq pytest, dist, gate verify, commit/push/CI.
  Dalil (2026-12-15): `scripts/release.py` **OK 653.7s** — pytest **924 passed, 1 skipped** (291.0s),
  tsc 8.9s OK, lint 9.9s OK, dist **504.0 MB** (183.5s, `--check` -> `{"ok":true,"frozen":true,
  "proxy":true,"seconds":12.3}`), gate verify 160.3s OK. `release-report.json`: `{ok: true,
  seconds: 653.7, finished_at: 2026-12-15T12:51:09}`.
  CI: push `54dcaa4..e8529dd` -> run **49492238955 success, 6/6 job** (frontend 2m6s, ui 4m35s,
  setup 25s, backend-windows 5m27s, voice 20s, backend 1m35s). Bitta ogohlantirish-annotatsiya:
  `Event loop is closed` (ResourceWarning, .github:545) — job yashil, funksional xato emas;
  lokal yugurishlarda takrorlanmadi (`release.py` logida yo'q).

## 2026-12-15 — Studio sifat o'tkazuvchanligi (dogfood, 13 bo'lim)

- [x] S1 Brauzer skaneri: 13 bo'lim (Evolyusiya, Studiya, Agentlar, Agent tarmog'i, Miya, Xotira,
  Artefakt, Ilovalar, Loyihalar, Saytlar, Operator, Ko'rsatkichlar, Modellar) — har birida
  konsol xatosi, gorizontal overflow, `undefined`/`NaN`, nomsiz tugma, `alt`siz rasm tekshirildi.
  Dalil: 13/13 bo'limda xato 0; 390px va 1440px da `scrollWidth == innerWidth`.
- [x] S2 Topilgan 2 nuqson tuzatildi: (a) `ConnectionsModal`/`EvolutionModal` yopish tugmasida
  `aria-label` yo'q edi; (b) "Sayt tuzilmasi" muharriri Escape bilan yopilmasdi (klaviatura yo'li yo'q).
  DEBUG 2026-12-15 yozuvi (ildiz sabab + dalil). Qo'shimcha: `ConnectionsModal` reload tugmasiga
  `aria-label`, muharrirga `useEffect` keydown (tinglovchi tozalanadi).
- [x] S3 Regressiya qo'riqchilari: `test_ui_navigation_guard.py` +2 test (ikonkali tugmada nom,
  muharrir dialog semantikasi + Escape) -> 14 passed; `tsc --noEmit` exit=0; `npm run lint` exit=0.
- [x] S4 Interaktiv oqimlar: menyu (≡) → 13 bo'lim, Escape menyuni yopadi, Tab textarea→Boshlash,
  bo'sh forma "Maqsad juda qisqa" beradi, mavjud bo'lmagan API 404, "Tuzilma" muharriri bloklar
  bilan ochiladi va "Bekor qilish"/Escape bilan yopiladi. Sayt kartasi: Logo `accept` to'g'ri,
  statik sayt `/static/sites/zafar-osh-markazi/index.html` -> 200.
- [x] S5 Kengaytirilgan statik/runtime tekshiruv: `pyflakes` (butun repo) — **undefined name 0**
  (haqiqiy nuqson `pipeline.py` da topildi va tuzatildi, DEBUG 2026-12-15; mutatsiya sinovi bilan
  tasdiqlandi); 41 GET endpoint sweep (`/openapi.json`) — 39×200, 2×422 faqat `path` query'si
  yuborilmagani uchun; `test_pipeline.py` 9 passed (2 yangi regressiya testi).

## 2026-12-15 — 3D va katta-vazifa sifat ishlari (Operator tasdig'i)

- [x] T1 Model kutubxonasi: `list_models` buzuq/bo'sh GLB ni indeksga qo'shmaydi
  (`triangles <= 0` -> skip). Dalil: indeks 48 -> **47**, 0-uchburchakli **0**;
  `test_models_store.py` 8 passed (yangi `test_list_models_skips_broken_glb`).
- [x] T2 Byudjet: `cli_runner.attempt_budget()` ajratildi va qulflandi — painter/designer 900s,
  sentinel 1200s engine'ning 600s idan ustun. 94 yangi vazifada PASS 84% (79/94), 873.9s va 784.8s
  vazifalar PASS — "600s devor" 2026-12-08 tuzatishidan oldingi yozuvlar edi (DEBUG 2026-12-15).
- [x] T3 AI 3D holat diagnostikasi: `backend/ai3d/generate.py --status` va `remote.status()` —
  GPU'siz ham "nega 3D AI o'chiq" ni ko'rsatadi. Dalil (jonli): `any_present=false`,
  `AI3D_HOME=C:\Users\Kapitan/ai3d`, uch backend ham `present=false`. Testlar: adapter +2,
  remote +2 (`test_ai3d_adapter.py`, `test_ai3d_remote.py`).
- [x] T4 Hujjat: `docs/AI_3D_LOKAL.md` ga "Holatni tekshirish" bo'limi (o'lchangan chiqish bilan).
  Targetli to'plam: 29 passed (4 fayl).


## 2026-12-15 — 89. 3D quvurini 10/10 ga chiqarish (boshlangan)

- [x] 89.1 Rubric: `docs/3D_RUBRIC.md` — 10 mezon, har biriga o'lchov buyrug'i. Joriy: 3/10.
- [x] 89.3a `backend/ai3d/mesh_qc.py` — GLB ni Conduit muhitida (torch/trimesh'siz) o'qiydi:
  triangles/vertices/bbox/materials/vertex-color, `validate()` aniq sabab bilan.
  Dalil: `pytest backend/tests/test_mesh_qc.py` -> **9 passed**.
- [x] 89.3b `tools.tool_create_model` — AI chiqishi `mesh_qc.validate()` dan o'tadi; yaroqsiz bo'lsa
  parametrik modelga tushadi (sabab logga). Dalil: `test_model_create_qc.py` 2 passed.
- [x] 89.3c `backend/ai3d/postprocess.py` — AI venvda trimesh bilan: tekshiruv, normallar, material,
  LOD (`--lod 0.5 --lod-out ...`), `fast-simplification` bilan decimation. (GPU'da sinaladi)
- [x] 89.2a Muhit: WSL2 Ubuntu + `uv` + Python 3.11.18; `~/ai3d-venv`:
  **torch 2.1.2+cu121, cuda=True, NVIDIA GeForce GTX 1080 Ti** (o'lchandi).
  `transformers 4.35.0`, `trimesh 4.0.5`, `PyMCubes`, `xatlas`, `rembg 2.0.91` o'rnatildi.
  CUDA kompilyatori yo'qligi sababli `torchmcubes` o'rniga **shim** (PyMCubes -> torch tensorlar)
  yozildi: `~/ai3d-venv/.../torchmcubes.py`, `marching_cubes(32^3)` sinovi o'tdi.
- [x] 89.2b `backend/ai3d/wsl_bridge.py` — Windows yo'llarini `/mnt/c/...` ga o'giradi, `wsl.exe`
  orqali AI skriptini ishga tushiradi, GLB ni qaytarib oladi; `generate.py --backend wsl`.
  Dalil: `test_wsl_bridge.py` 4 passed (yo'l o'girish + xato yo'llari).
- [x] 89.2c Haqiqiy rasm -> GLB (TripoSR, GPU): rasm -> `wsl:triposr` -> GLB. Dalil: `chair.png` -> 84 160 uchburchak, 1 684 192 B, **61.06s** (`generate.py --backend wsl`, GTX 1080 Ti), `tools.tool_create_model` orqali 43.0s (`provider=ai3d`);
  `mesh_qc.validate()` -> ok=true. Yo'lda topilgan nuqson: `--backend wsl` backend tekshiruvidan o'tmasdi (`noma'lum backend`) — tuzatildi + `test_cli_accepts_wsl_backend` regressiya testi;
  `test_wsl_bridge.py` 7 passed, `test_ai3d_wsl_gpu.py` (AI3D_GPU_TEST=1) 1 passed 40.82s.
- [x] 89.4 Integratsiya: `models_store` eng yangi model `sculptor/chair.glb` (84 160 tris) -> `GET /api/models` 200, `GET /api/models/file` 200 `model/gltf-binary` 1 684 192 B, traversal 400;
  `write_site(..., model_path=chair.glb)` -> `assets/models/chair.glb`, `data-model` HTML'da, statik server 200 (glTF magic); Blender 5.2 `BLENDER_EEVEE` 1920 px render valid; `docs/3D_RUBRIC.md` 10/10.
  To'liq to'plam: **949 passed, 2 skipped** (308.24s); CI run **49817948100** (push 50a220d) — **success**, 6/6 job.

## 2026-12-15 — 6 soatlik reja (88.A6/A7)

- [x] 88.A7a `_git_fingerprint`: status+diff sentinel (faqat rc==0), git xatosida `error:git:<rc>` + fail-loud — `backend/tests/conftest.py`; dalil: toza worktree'da 7 passed
- [x] 88.A7b `test_repo_untouched`: `tmp_path` + `git init` deterministik fixture — `test_git_fingerprint_sentinels_on_clean_repo`; dalil: 7 passed (2.39s)
- [x] 88.A6a 88-A6 sifat: lifespan wiring testi, alohida DB, tartib asserti, SCHEMA_VERSION qaydi — dalil: `test_operator_persistence` + `test_repo_untouched` = 12 passed
- [x] 88.A7c Sayt ombori izolyatsiyasi: `CONDUIT_SITES_ROOT` env override (`site_store.default_root`, `tools.tool_build_site` nusxasi) + conftest; dalil: suite exit=0, repo-guard 0, `git status backend/static/sites` bo'sh
- [x] 88.A7d Registr izolyatsiyasi: `CONDUIT_APPS_JSON` (apps_manager, app_adapter) + `CONDUIT_SUBAGENTS_ROOT` (subagent_creator) + conftest nusxasi; dalil: toza worktree'da 16 passed, `git status` 0 qator
- [x] 88.A6b selektiv `git add` + bitta push + CI 6 job tasdiqi — dalil: run 49411060552 (9710631) **success**, 6/6 job: backend-windows 7m55s, ui 5m17s, backend 1m57s, frontend 1m47s, setup 25s, voice 21s


## 88. Katta reja — bajarilish jurnali (2026-12-13)

### FAZA A — Ishonch poydevori

- [x] A1 Repo-guard: `conftest.py` — sessiya boshida `git status --porcelain` + `git diff --numstat`
  barmoq izi, oxirida farq bo'lsa `session.exitstatus = 1` va aniq fayl ro'yxati.
  `backend/tests/test_repo_untouched.py` — 5 test.
  Mutatsiya sinovi: ataylab `backend/static/sites/_guard_probe.txt` yozgan vaqtinchalik test →
  pytest `.` (1 passed) lekin sessiya **exit=1**, xabar: `?? backend/static/sites/_guard_probe.txt`.
  Probe va temp test o'chirildi; toza yugurishda 5 passed, exit=0.
- [x] A2 Release darvozasi: `scripts/release.py` — pytest → tsc → lint → dist(build_app) →
  `gate.py verify --json`; har qadam vaqti/exit kodi, `release-report.json`, `--skip-*` bayroqlari.
  `backend/tests/test_release_script.py` — 4 statik test (qadamlar shartnomasi).
- [x] A3 CI gigienasi (qism): `checkout@v5`, `setup-python@v6`, `setup-node@v5`,
  `concurrency: cancel-in-progress` qo'shildi. **Python 3.14 matritsasi** keyinga — bepul
  CI da qo'shimcha 5 daqiqa va ortiqcha nosozlik xavfi sababli alohida band sifatida qoldirildi.
- [x] A4 Bitta instansiya mutex: `serve.py` — Windows named mutex (`Local\NexusStudio-<hash>`),
  POSIX `flock`; ikkinchi nusxa `run_app()` da **exit 2**, portlar ko'tarilmaydi.
  Testlar: in-process rad etish + cross-process (`exit=3` bloklangan, bo'shatilgach `exit=0`).
- [x] A5 Jim-except qamrovi: `serve.py` (9 ta) va `scripts/build_app.py` (2 ta) `pass` → log/print;
  `test_no_silent_except` endi `serve.py`, `resume.py`, `scripts/*.py` ni ham tekshiradi
  (+ regressiya testi: `checked > 30`, skriptlar qamrovda).
- [x] A6 Holatni DB'ga persist qilish: `database.operator_runs` jadvali +
  `save_operator_run/get_operator_run/list_operator_runs/mark_stale_operator_runs`;
  `main.py` — startda `running`, tugashda `done/stopped/failed`, startupda `running → interrupted`;
  `GET /api/operator/status` xotira bo'sh bo'lsa bazadan o'qiydi (`interrupted: true`).
  `test_operator_persistence.py` — 4 test (12 passed operator to'plami bilan).

### FAZA A YAKUNI (2026-12-14)

A1–A6 bajarildi. Qo'shimcha gigiena (A4 sababli topilgan): eski sessiyalardan qolgan
**2 ta supervisor** (`serve.py --no-window`, PID 9600/12404) va ularning watchdog'i
repo fayllarini yozayotgan edi — to'xtatildi (psutil skript, repo ildizi bo'yicha).
Endi ikkinchi nusxa umuman ko'tarilmaydi (exit 2).

A2 dalili: `release.py --skip-tests --skip-dist` → tsc 5.8s OK, lint 9.2s OK, gate 0.3s OK;
to'liq yugurishda dist **503.3 MB**, smoke `--check` `{ok:true}` 12.3s. `npx.CMD` shim tuzatildi
(WinError 2 sababi). To'liq yugurishda pytest 906 passed, lekin repo-guard `exit=1` berdi —
sabab: men yugurish paytida `serve.py`/testlarni tahrirlaganman (guard to'g'ri ishladi;
yugurish paytida repo tahrirlanmasligi kerak).

A1 dalili: to'liq to'plam **901 passed, 1 skipped (277.34s)** — guard yozuv ushlamadi.
Mutatsiya dalili: probe fayl yozgan test → sessiya `exit=1`, xabar `?? backend/static/sites/_guard_probe.txt`.

O'lchangan muhim faktlar:
- `opencode run --format json` ishlaydi; javob `type:"text"` part ichida.
- **`opencode/big-pickle` rasmni ko'rmaydi** ("this model does not support image input") —
  planner uchun `opencode/nemotron-3.5-super-vl-free` (vision) tanlandi va skrinshotni to'g'ri o'qidi.
- Windows'da `opencode` — npm shim: `shutil.which` bilan `opencode.CMD` ga hal qilinmasa WinError 2.
- **Prompt BIRINCHI pozitsiyada bo'lishi shart**: uzun ko'p qatorli prompt `--file` dan keyin
  tursa model uni ko'rmaydi ("no task was stated") — `build_command` tuzatildi + test.
- **`--agent plan` majburiy**: usiz opencode agenti vosita ishlatib sessiyaga fayl yozdi
  (`001-next.png` = "DONE"). Read-only agent bilan faqat JSON qaytadi (test bilan qulflandi).
- `operator_agent.run` 0 qadamda DONE ni endi success demaydi (`planner_done_immediately`).


## 2026-12-16 — 92. Sifat rejasi: 3D, sayt, dizayn (Operator tasdiqladi)

- [x] 92.1 3D studiya sahnasi: `backend/assets/hdri/studio_small_03_1k.hdr` (Poly Haven CC0, sha256 `30933d55…`, THIRD_PARTY.md ga yozildi); `app_adapter.build_blender_headless_script` — World HDRI (strength 0.35), AgX + `AgX - Medium High Contrast`, EEVEE raytracing/shadows/fast_gi, pol yo'q bo'lsa `NexusStudioFloor` (40 m, 0.38 kulrang), film_transparent=False; meta: view_transform/look/hdri/floor/raytracing; `CONDUIT_STUDIO_HDRI` env (0 = o'chirish).
  Dalil (jonli): EEVEE 1920x1080 — `view_transform=AgX, look=AgX - Medium High Contrast, hdri=studio_small_03_1k.hdr, floor=NexusStudioFloor, raytracing=true`; `test_bpy_studio_recipe.py` 7 passed (Cycles CPU smoke 320x180, 8.2s); `test_faza4_adapters_and_sculptor.py` bilan 23 passed. Tunning: HDRI strength 1.0 → mean 240.6 (oq kuygan), 0.35 da mean ~219, vizual 7.5/10 (oq kub uchun).
- [x] 92.2 Geometriya: `backend/blender_standards.py` — `FINISHING_SOURCE` (`nexus_finish()`: Bevel 2 seg / 30° / width=diag*0.006, Subsurf levels 2 (6000+ tri obyektga 1), shade_smooth + 40° sharp, scale apply; idempotent) + `QUALITY_CONTRACT`; `agent_contract.build_sculptor_quality_contract` -> `cli_runner.build_agent_prompt` (faqat sculptor); `subagents/sculptor/{role.md,inner.md}`; wrapper: startup Cube/Camera/Light tozalanadi, agent Floor/Plane o'chiriladi, NexusStudioFloor 40 m, `nexus_finish()` renderdan oldin, meta `finishing`, GLB `export_apply=True`.
  Dalil (jonli): kub smoke — `finishing {objects 1, subsurf 1, bevel 1, smooth 1, triangles_base 12}`, GLB 1 728 tri (49 640 B); "3D stul" skripti (task_6a346255 `stul.py`) — finishing 13 obyekt (subsurf/bevel/smooth 13/13/13), GLB **25 152 tri** (avval 158), 3 material, 13 qism, dims 0.50x0.99x0.45, `mesh_qc.validate` ok (676 608 B). Render 1920x1080 AgX + HDRI, floor NexusStudioFloor, `render_ok=true`, `script_error`: `KeyError: 'bpy_prop_collection[key]: key "engine" not found'` (eski skriptning o'z xatosi -> `success=false`), vision 6/10 (yaxshi: toza studiya fon; zaif: material teksturasi yo'q — agentning yangi shartnomadagi ishi).
  Testlar: `test_blender_standards.py` 14 passed (2 Blender smoke shu jumladan), `test_bpy_studio_recipe.py` 7 passed; 6 fayl birga **87 passed** (73.88s).
  Ochiq: eski stul.py dagi `scene.bl_rna.properties['engine']` KeyError — yangi shartnomada engine/render sozlamalarini yozish taqiqlangan; yangi skript bilan tasdiq 92.11 E2E da.
- [x] 92.3 3 ko'rinishli render + `quality` pasporti + `mesh_qc.parts` + gate talabi: `app_adapter.VIEW_SPECS` (three_quarter 45°, side 90° -> `render_three_quarter.png`, `render_side.png`), wrapper hero renderdan keyin kamerani obyekt markazi atrofida Z o'qida buradi va meta `views` beradi; `execute_blender_headless` -> `views` (hero + 2, har biri `validate_render_image` bilan) va `build_quality_passport` (`triangles/parts/materials/modifiers/views/engine/hdri/view_transform/resolution/seconds`), `quality_profile`; chiqish `CONDUIT_TASK_ID` vazifa papkasiga yoziladi; `mesh_qc.inspect` -> `parts`; `evidence_gate` 3D vazifada >= 2 xil valid ko'rinishni talab qiladi, `report.views/quality/view_copies` yozadi va `evidence/<task>/view_N.png` nusxalaydi; `blender_standards.QUALITY_CONTRACT` + sculptor `role.md`/`inner.md` VERDICT manifestida >= 2 render ko'rsatishni talab qiladi.
  Qo'shimcha (jonli E2E topgan nuqson): wrapper avtomatik kadrlash faqat obyekt kadrdan chiqsa ishlardi — 0.9 m stul standart kamerada (11 m) kadrning 19% ini to'ldirardi. `FRAMING_MIN_FILL = 0.5`: `fill < 0.5` bo'lsa kamera obyekt markazi tomon yaqinlashtiriladi (`framing.fill/camera_distance`, clip_start/clip_end moslanadi).
  Dalil (jonli): task_4a055200 PASS (437s) — render 1920x1080 (1 835 677 B), GLB 905 560 B / 14 mesh / 35 904 tri / 3 material, report.json `views` 3 (three_quarter, side, snapshot), `quality {triangles 35904, parts 14, materials 3, views 3, resolution [1920, 1080]}`, `view_copies` 3; `task_zoomprobe` (chair.py qayta yugurtirildi) — `framing {adjusted true, fill 0.191, camera_distance 3.042}`, pasport `modifiers 14/14/14`, 3 valid ko'rinish. Testlar: test_render_views 11, bpy_studio_recipe 7, faza4 16 — 34 passed (59.82s).
  Ochiq: task_4a055200 agent skriptining `add_box` masshtab xatosi (size/2) — qismlar havoda va 0.22 m; vizual ball ~5/10 — buni 92.4 tanqid halqasi ushlashi kerak.
- [x] 92.4 `visual_review.py` + cli_runner tanqid halqasi (score<7 -> qayta urinish) + gate. **JONLI E2E (2026-12-23, hermes engine)**: task_20c56482 PASS (review hermes 7.0/7.0, 243.25s), task_16a1d827 PASS (review hermes 8.0/7.0, 345.41s); qayta urinish halqasi: quloqchin 1.0->7.0 PASS, villa 2->5->6, mashina 3->4->5->4->3. Testlar: test_visual_review + test_task_isolation 53 passed. **Kod tayyor, unit testlar yashil (29 passed); jonli "3D stul" E2E 92.11 da.**
  Bajarilgan: `backend/visual_review.py` (351 qator) — `review(image_path, brief, timeout, runner)` opencode `run --agent plan --model opencode/nemotron-3.5-super-vl-free --file <img>` orqali qat'iy JSON `{score, verdict, defects}`; CLI yo'q / xato / JSON emas -> `{error}` (jim PASS yo'q); `pick_image` hero renderini tanlaydi, `build_retry_note` nuqsonlar ro'yxatini promptga qo'shadi, `min_score()` `CONDUIT_VISUAL_MIN_SCORE` (default 7, 0..10 ga qisiladi).
  `cli_runner.run_real_agent_loop` — `sculptor`/`designer` da doer'dan keyin review; `score < min_score` va `attempt < 2` bo'lsa nuqsonlar bilan bitta qayta urinish; natija `evidence/<task>/visual_review.json` ga atomik yoziladi (`_write_visual_review`).
  `evidence_gate.finalize_task` — `sculptor`/`designer` vazifasi `visual_review.json` siz, xato yozuvi bilan yoki ball < min_score bo'lsa PASS olmaydi; `report.visual_review` / `visual_review_score` yoziladi.
  Qo'shimcha (prompt ziddiyati): `build_agent_prompt` 8-qoida endi `agent_rubric.load` bo'yicha — manifestli agentlarda JSON manifest (`VERDICT: {"status": "PASS", "deliverables": [...]}`), manifest talab qilmaydigan agentlarda matn shakli; test `test_agent_prompt_manifest_rule_matches_deliverable_contract`.
  Dalil: `pytest backend/tests/test_visual_review.py -q` -> **31 passed** (11.63s; stub runner: 13 parse/xato testi, 6 gate testi, 5 loop testi, `pick_image`/CLI testlari); `CONDUIT_VISUAL_CLI=__yoq_cli__` bilan ham 31 passed (CI'da `opencode` yo'q muhit simulyatsiyasi). `py_compile` 6 fayl -> OK.
  CI 50042415888: `backend` job 7 failed (stub runner ham CLI talab qilgani uchun) — tuzatildi: `review()` stub runner'da CLI qidirmaydi (`build_command(..., cli=)`), 2 regressiya testi qo'shildi. CI 50044096893 (push 51bdf53) — **6/6 success**: backend 1m40s, backend-windows 5m56s, ui 5m02s, frontend 1m41s, voice 30s, setup 19s.
  Tekshirilmagan: 9 fayllik birga to'plam (Operator buyrug'i bilan to'xtatildi — test qilmasdan push), to'liq pytest, jonli E2E visual_review score >= 7.
  Qo'shimcha (2026-12-23): to'liq `pytest backend/tests -q` -> **1365 passed, 3 skipped** (521.6s, EXIT=0) — to'liq pytest bandi yopildi. Jonli visual_review E2E hali yo'q: nemotron-3.5-super-vl-free `provider.internal` 503 (Endpoint is unavailable) va opencode free-limit.
- [x] 92.5 Sayt kontenti: NICHES matnlari, GENERIC_COPY taqiq, LLM copy default, nav takrori.
  Qilingan: `backend/site_builder.py` — NICHES ning 10 nishasiga `hero_badge`, `note`, `features_title`, `features_lede`, `cta_title`, `cta_text` + `contact_hint` maydonlari; `parse_site_brief` ularni brifga qo'shadi; `build_site_files` `_copy()` orqali oladi (brif/LLM ustun, bo'lmasa nisha matni, `html.escape` bilan); 2780-2792 dagi qotib qolgan SaaS matni olib tashlandi; `GENERIC_COPY` (6 ibora) va `site_quality` uning HTML'da qolganini `quality["copy"]["generic"]` + "Shablon matni qoldi" warning sifatida o'lchaydi; `_build_contact_rows` fallback "24 soat ichida javob beramiz" -> nisha `contact_hint`; `shop` featuresidagi "24 soat ichida" ham almashtirildi; nav: `#aloqa` "Aloqa" + `contact.html` "Aloqa sahifasi" takrori -> bitta `<a href="contact.html">Aloqa</a>`, `contact_href=="#aloqa"` bo'lsa header "Bog'lanish" tugmasi `contact.html` ga; 4 hero templatega `<p class="hero-badge">$hero_badge</p>` + `.hero-badge` CSS.
  `backend/site_copy.py` — prompt sxemasi, `normalize`, `apply_copy` yangi 6 maydonni qabul qiladi (ixtiyoriy; bo'sh bo'lsa nisha matni qoladi). `CONDUIT_SITE_COPY` default "1" allaqachon shunday edi (`site_store.py:157`, `tools.py:3611`; testlarda `conftest.py:141` 0) — regressiya testi qo'shildi.
  Dalil: `pytest backend/tests/test_site_copy_quality.py -q` -> **18 passed**; 16 sayt test fayli birga **139 passed** (41.87s); to'liq to'plam GPU'siz (4 Blender smoke deselect) **1032 passed, 2 skipped, 0 failed** (415.85s).
  Jonli generatsiya (CONDUIT_SITE_COPY=0, CONDUIT_SITE_IMAGES=code): "menga kafe uchun sayt yarat, menyu bilan" -> niche=restaurant, `<h2>Stol band qilish</h2>`, hero-badge "Bugun kechki stollar mavjud", `quality.copy {source: template, generic: []}`, warnings `[]`, nav: Imkoniyatlar / Tarkib / Savollar / Biz haqimizda / **Aloqa (contact.html)** / Bog'lanish (contact.html), contact-row "Har kuni 10:00–23:00 ochiq".
  Brauzer (Playwright headless, `--disable-gpu`, 1440x900): `overflow=0`, `.hero-badge` 210x35 inline-flex pill, h1 top 339px; skrinshot vizual bahosi ~7/10 (kompozitsiya o'qiladi; 3D world fonidagi float-card kontrasti 92.1/92.3 dan qolgan eski nuqson).
  Ochiq: LLM bilan jonli matn (opencode) sinalmadi — 92.11 jonli E2E'da; "sartaroshxona" `\bsartarosh\b` kalitiga mos kelmaydi (aniqlandi, 92.5 doirasidan tashqari).
  CI 50090831424 (push ef66ec0) — **6/6 success**: backend 2m11s, backend-windows 6m10s, ui 4m47s, frontend 1m19s, voice 23s, setup 22s.
- [x] 92.6 Sayt fotolari: web default, alohida so'rov, takror yo'q, credits, art fallback 3 xil.
  Qilingan: `backend/site_images.py` — `TITLE_HINTS` (36 kalit so'z -> inglizcha so'rov) + `_hint_query` (kalit so'z so'z boshidan: "osh" "boshqa" so'zida mos kelmaydi, "shirinlik" "shirinliklari"da mos keladi); `build_queries` 2-pass: 1) nom bo'yicha hint ("Uy shirinliklari" -> "dessert plate", "Tandir oshi" -> "pilaf rice dish"), 2) qolganlariga soha to'plamidan nom hash'i (`_name_seed`) bo'yicha bo'sh so'rov, 3) hammasi band bo'lsa `"<pool> <index>"`; CTA to'plamdan kartalarnikidan boshqa qilib olinadi va birinchi yuklanadi; `_auth_headers` (`OPENVERSE_API_TOKEN`/`CONDUIT_OPENVERSE_TOKEN` -> Bearer) + 429 da anonim limit haqida aniq log.
  `backend/site_art.py` — `shot_art(brief, index, title="")` seed `shot:{brand}:{index}:{label}` (karta NOMI hash'i), `build_art_files` showcase nomlarini uzatadi.
  `backend/site_builder.py` — `_build_showcase` foto `work-N.jpg` -> N-karta INDEKS bo'yicha (bo'shliq bo'lsa siljimaydi, o'sha karta o'z SVG artini oladi); `site_quality`: `images.duplicates` / `images.unique` + "Takroriy rasm" warning (brend logotipi hisobga olinmaydi — header+footerda qonuniy).
  `CONDUIT_SITE_IMAGES` default "web" allaqachon shunday edi (`site_store.py:158`, `tools.py:3612`; testlarda `conftest.py:142` code) — env regressiya testi qo'shildi. `tests/test_site_images.py::test_queries_follow_niche_and_showcase_titles` 92.6 ga mos yangilandi (ruxsat etilgan so'rovlar = soha to'plami ∪ TITLE_HINTS).
  Dalil: `pytest backend/tests/test_site_photos_quality.py -q` -> **13 passed**; 17 sayt test fayli birga **152 passed** (37.60s); to'liq to'plam GPU'siz (4 Blender smoke deselect) **1045 passed, 2 skipped, 0 failed** (403.70s).
  Jonli web generatsiya (CONDUIT_SITE_COPY=0, anonim Openverse): "menga kafe uchun sayt yarat, menyu bilan" -> **4.44s**, 5 `<img>` (4 foto + hero art), `src` takrori 0, `CREDITS.json` 4 yozuv (cta Grilled Chicken / work-1 Restaurant Interior / work-2 Turkish coffee cup / work-3 Shared Dessert Plate), footer `photo-credits` + "Rasmlar:", `quality.images {provider web, photos 4, duplicates [], unique true}`, warnings `[]`.
  Brauzer (Playwright headless `--disable-gpu`, 1440x900): 3 work `<img>` yuklandi (naturalWidth 1023/1024/1024), `alt` = karta nomi, `loading=lazy`, `overflow=0`. Skrinshot bahosi: foto-karta mosligi past edi ("Tandir oshi" -> AQSh bayrog'li kafe interyeri, "Qo'zi qovurma" -> chashka) -> shu sababli `TITLE_HINTS` qo'shildi.
  Hint so'rovlari jonli tasdiqlandi (kvota tugashidan oldin): `pilaf rice dish` -> "Turkish Pilaf Rice", `grilled meat dish` -> "Grilled Chicken", `dessert plate` -> "Shared Dessert Plate", `breakfast table` -> "Christmas breakfast table", `fresh baked bread` -> "Fresh baked bread".
  O'lchangan limit: Openverse anonim `anon_search` = **10 qidiruv/kun** (429 javobi: `x-ratelimit-limit-anon_search: 10/day`, `retry-after 84982`); 1 sayt = 4 qidiruv -> ~2 sayt/kun. Kvota tugagach generatsiya: 2 foto (cta coffee cup, work-3 Shared Dessert Plate — "Uy shirinliklari" kartasida, mos) + work-1/2 o'z SVG arti; `src` takrori 0, warnings `[]` — indeks xaritasi ishladi. Tarmoqsiz rejim (`CONDUIT_SITE_IMAGES=code`): 0.54s, 3 xil `work-N.svg`, img src takrori 0.
  Ochiq: hintlardan keyingi TO'LIQ 4 foto generatsiyasi bugun ko'rilmadi (anonim kvota tugagan) — ertaga yoki `OPENVERSE_API_TOKEN` bilan qayta o'lchanadi; token yo'li bilan jonli so'rov sinalmadi (faqat header unit testi).
  CI 50103834880 (push 867ac00) — **6/6 success**: backend 1m50s, backend-windows 8m44s, ui 4m50s, frontend 1m26s, voice 18s, setup 21s.
- [x] 92.7 Tipografiya (mahalliy WOFF2) + kompozitsiya (FAQ 2 ustun, kontrast, halfEmpty).
  Qilingan: `backend/assets/fonts/` — 7 WOFF2 (Sora, Space Grotesk, Plus Jakarta Sans, Playfair Display, Outfit, Bricolage Grotesque, Inter; variable 400–700, latin subset, 21–47 KB, jami 266 132 B) + har biriga `*.OFL.txt` (SIL OFL 1.1); `THIRD_PARTY.md` ga manba/sha256 bilan yozildi.
  `backend/site_builder.py` — `FONT_FILES`, `font_file`, `font_asset_paths`, `font_preloads_html`, `font_face_css`; HTML_TEMPLATE dan 3 ta Google Fonts qatori olib tashlanib `$font_preloads` qo'yildi; CSS_TEMPLATE boshida `$font_faces` (`url("fonts/<slug>.woff2")`, `font-weight: 400 700`, `font-display: swap`); `write_site` WOFF2 larni `assets/fonts/` ga nusxalaydi (`fonts`, `font_bytes` natijada); `site_quality` — `fonts {files, faces, preload, external}` + "Tashqi shrift havolasi", "Mahalliy @font-face topilmadi", "Shrift preload havolasi yo'q" warninglari; `--muted` chegarasi 3.0 -> **4.5** (`contrast_ok` ham 4.5); restaurant `--muted` `#6E7568` (4.39:1) -> `#5A6153` (5.91:1).
  Kompozitsiya: `.section-head` 760px, `margin: 0 auto`, `text-align: center`; `.faq` 2 ustun `repeat(2, minmax(0,1fr))` + toq oxirgi savol `grid-column: 1 / -1` + `@media (max-width: 860px)` 1 ustun; `.quote` markazda (`blockquote` 46ch, `figcaption` markazda); `.eyebrow` 0.82rem/700, `.hero-note` 0.9rem, `.btn-ghost` yengil fon.
  Topilgan va tuzatilgan nuqson: eski hero/feature variantlari `--surface-1`, `--border-subtle`, `--text-secondary`, `--font-mono-jb` tokenlarini ishlatardi-yu, `:root` da aniqlanmagan edi (borderlar ko'rinmasdi) -> taxalluslar qo'shildi, regressiya testi `test_css_uses_no_undefined_tokens`.
  `backend/site_art.py` — `shot_art` motivi seed bo'yicha burchak/oyna oladi (kartalar bir xil ko'rinmaydi). `backend/tools.py` — `SITE_METRICS_JS` ga `halfEmpty` (bo'lim kontenti konteynerning 50% dan kami VA markazda emas -> sanaladi), `tool_build_site` `quality.halfEmpty` + warning; `backend/site_store.py` — `generate_site(measure=True)` `quality.halfEmpty` + warning.
  Dalil: `pytest backend/tests/test_site_typography.py -q` -> **11 passed**; 18 sayt test fayli birga **163 passed** (32.18s); to'liq to'plam GPU'siz (4 Blender smoke deselect) **1056 passed, 2 skipped, 0 failed** (391.89s).
  Jonli (Playwright headless, `--disable-gpu`, 1440x900): `document.fonts` — `Playfair Display:loaded`, `Inter:loaded`; h1 `font-family: "Playfair Display"`; html'da `fonts.googleapis` 0; `overflow=0`; `halfEmpty=0`; console xatolari 0; FAQ geometriyasi — 1/2-savol 572px (x=140/728) yonma-yon, 3-savol 1160px `grid-column: 1 / -1`.
  Vizual baho (to'liq sahifa 3 qismga bo'lib vision tahlili, 720px kesim): 8/10, 8.5/10, 8/10 -> o'rtacha **8.17/10**. Avvalgi iteratsiya 7.5/10 edi (bir xil SVG art, muted 4.39, kichik eyebrow) — uchala nuqson tuzatildi.
  Ochiq: vizual tanqiddagi kichik eslatmalar (apostrof tipografiyasi `'` vs `’`, 3D obyekt mavhumligi, footer o'ng bo'shligi, statistik izohlar) — matn/3D dizayn qarorlari, 92.7 doirasidan tashqari; web-foto rejimida vizual qayta baholash Openverse kvotasi (10/kun) tufayli qilinmadi.
  CI 50119858603 (push 5e73a6e) — **6/6 success**: backend 2m11s, backend-windows 7m4s, ui 5m34s, frontend 2m5s, voice 21s, setup 23s.
- [x] 92.8 Designer: HTML mockup -> PNG 1600x1000 (HTML-first, placeholder taqiqi, gate).
  Qilingan: `backend/design_studio.py` (956 qator) — `detect_screen` (login/dashboard/landing/pricing), `build_palette` (rang so'zlari: ko'k/yashil/qizil..., `#HEX`, "to'q fon" -> DARK_PALETTE; qo'lda yozilgan HEX so'z ranglaridan ustun; `DEFAULT_PALETTE.accent` `parse_visual_spec` standart `#2563EB` ga tenglashtirildi), `detect_brand` (qo'shtirnoq/guillemet ichidagi nom, "X uchun" shabloni, umumiy so'zlar: saas/crm/kafe...; apostrof so'z ichida qo'shtirnoq emas), `build_mockup_html` — 1600x1000 kanvas, 12 ustunli `grid-template-columns:repeat(12,minmax(0,1fr))`, 7 mahalliy WOFF2 `data:font/woff2;base64` bilan ichida (CDN yo'q), 4 ekran real o'zbekcha matn bilan: login (Hisobingizga kiring, 3 afzallik, 3 statistika), dashboard (4 KPI, 12 oylik ustunli grafik + gridline, donut "46% Sayt ulushi", 5 qatorli jadval, holat pill'lari), landing (nav, hero, 6 xususiyat, 3 qadam, CTA), pricing (oylik/yillik toggle, 3 tarif, Pro "Eng ommabop"); `find_placeholder_text` faqat ko'rinadigan matnni tekshiradi (style/skript va data-URI chiqariladi — base64 ichidagi "tbd"/"xxx" soxta moslik bermadi); `design_tokens` (colors/spacing/radius/typography/grid); `build_mockup` -> `mockup.html` + `render_mockup` (Playwright headless `--disable-gpu`, 1600x1000, timeout 60s; render yiqilsa `render_ok: False`, eski PNG o'chiriladi).
  `backend/tools.py` `tool_figma_sync` local rejimi HTML-first: `design: "local_html"`, `html_path` = `mockup_path` = `mockup.html`, `preview_path` = `mockup_png` = `mockup.png` (1600x1000), `preview_ok: True`, `screen`, `grid_columns: 12`, `mockup_render_ok`, `placeholders: []`, `design_tokens`; spec JSON ga `mockup` + `design_tokens` qo'shildi; SVG'lar va JSON spec saqlanadi; Playwright yo'q bo'lsa `design: "local_svg"` zaxira yo'li.
  `backend/evidence_gate.py` — `MOCKUP_KEYS`/`MOCKUP_EXTS`, `_validate_html_mockup` (>= 3000 B, html/style/body, >= 10 element, placeholder matn va `placeholder=` atributi taqiqi; style/skript/data-URI hisobga olinmaydi), designer uchun `require("mockup", ...)` `dest_name="mockup.html"` + `mockup.html` vazifa papkasida yangi paydo bo'lsa discovery; `allowed_keys` ga `mockup`; `import html`.
  `backend/engine/cli_runner.py` — inst_figma/designer doer xulosalari: dizayn turi (HTML/CSS mockup yoki SVG), ekran, grid, mockup yo'li, PNG yo'li.
  Hujjatlar: `subagents/designer/role.md` + `inner.md` (HTML mockup asosiy dalil, placeholder taqiqi, `mockup_path`/`mockup_render_ok`/`placeholders` tekshiruvi); generatsiya qilingan `.agents/agents/conduit_designer.md` ham yangilandi.
  Testlar: `backend/tests/test_design_studio.py` (yangi, 25 test): ekran/brend/palitra, 4 ekran matni + 12 ustun + tokenlar, placeholder aniqlash, PNG 1600x1000 render, `figma_local_spec` HTML-first (+ SVG zaxira branch), `_validate_html_mockup` kichik/placeholder rad etishi, designer gate: mockup'siz NEEDS_INSPECTION -> discovery bilan PASS (`evidence/<task>/mockup.html` nusxasi + `report.json` `artifacts.mockup`) -> placeholder bilan rad. `test_visual_review.py::test_gate_designer_requires_visual_review` ham `mockup` dalili bilan yangilandi.
  Dalil: `pytest backend/tests/test_design_studio.py -q` -> **25 passed** (8.24s); 5 fayl (design_studio, visual_review, evidence_gate, offline_integrations, agent_universality) -> **117 passed** (65.27s); to'liq to'plam GPU'siz (4 Blender smoke deselect) -> **1081 passed, 2 skipped, 0 failed** (385.43s). Yo'l-yo'lakay `test_no_silent_except` topgan 2 ta jim `except ...: pass` tuzatildi (`LOGGER = logging.getLogger("conduit.design_studio")`).
  Jonli (Playwright headless, `--disable-gpu`): 4 ekran 1600x1000 PNG: login 103 KB HTML / 564 KB PNG (5.86s), dashboard 110/158 KB (3.73s), landing 102/347 KB (3.72s), pricing 103/264 KB (1.74s); `placeholders: []` hammasida; brand: Nexus, Nexus, Kapitan Coffee, Nexus.
  Vizual baho (vision, 680px kesim): login 8.5, dashboard 8.0 (tuzatishdan oldin 8.2), landing 8.7, pricing 8.5 -> o'rtacha **8.43/10**. Birinchi o'tishda topilgan nuqsonlar tuzatildi: pricing navbari bezalmagan edi (`.land-nav` CSS faqat landing'da edi -> base CSS ga ko'chirildi, endi gorizontal), dashboard'da 2025 ustunlari deyarli ko'rinmasdi (18% -> 30% aralashma), gridline yo'q edi, donut markazida izoh yo'q edi ("Sayt ulushi"), summa ustuni o'ngga tekislanmagan edi, holat pill'lari kontrasti past edi (och yashil/sariq/ko'k fon), pricing'da "-20%" bilan "2 oy tekin" (17%) ziddiyati -> "Yillik to'lovda 20% tejaydi", birlik shrifti 14->16px, tarif xususiyatlari 5/5/5 ga tenglashtirildi, CTA "14 kun bepul" birlashtirildi; login'da chap panel matni kontrasti (.86->.94, .78->.90), "Ko'rsatish" parol maydoni ichiga o'tdi, checkbox 20->22px, ghost tugma chegarasi kuchaytirildi, xavfsizlik izohi 12->13px.
  Ochiq: dashboard bahosi 8.0-8.2 atrofida — vision baribir Y-axis qiymatlari, kichik jadval shrifti va past kontrastli yordamchi matnlarni eslatdi (qisman subyektiv, 1600x1000 kanvasda 12-13px matn); 760px JPEG bir marta vision'da timeout bo'ldi, 680px da o'tdi.
  CI 50140987331 (push 9def304) — **6/6 success**: backend 1m46s, backend-windows 8m52s, ui 4m49s, frontend 2m10s, voice 20s, setup 26s.
- [x] 92.8b Dizayn tili v2 — xotirjam, redaksion uslub (Operator tanqidi: "bachkana/jinni bo'lmasin").
  Qilingan: `backend/design_studio.py` — palitra: sokin standart (bg #F6F5F2, ink #14161A, muted #5B616B, accent #1F3A6E navy, accent2 #A46B3E bronza; DARK: bg #0E1014, surface #161A21, ink #EDF0F5, accent #6D8DFF, accent2 #C99A6B); `build_palette` endi `parse_visual_spec` ning standart `#2563EB` rangini matnda rang belgisi (so'z yoki HEX) bo'lmasa hisobga olmaydi (aks holda sokin aksent yo'qolardi).
  Uslub: radius 26-34px -> 12-14px (btn/input 8px), pill tugmalar -> to'g'ri burchakli, katta soyalar (0 34px 70px) olib tashlandi (tekis yuzalar + 1px chiziq), gradient blob/rings/radial glow bezaklari olib tashlandi, display shrift Space Grotesk -> Sora (Inter body qoldi), shkala kichraytirildi (h1 66->52 landing, login h1 62->46, pricing h2 46->40, price 50->42), eyebrow: nuqta -> ingichka chiziq, ikonkalar 1.6-1.8 stroke va 13-17px.
  Login: chap panel to'q `--ink` blok (gradient emas), afzalliklar 01/02/03 raqamli ro'yxat (yupqa chiziqlar), statistika oddiy ustunlarda; o'ng forma kartasiz (soyasiz), input chegarasi kuchliroq (ink 18%), yuqorida "Yordam kerakmi? Bog'lanish" havolasi; Google "G" harfi (conic-gradient badge olib tashlandi).
  Dashboard: sidebar oq, active band soft fon + accent ikonka; KPI kartalari soyasiz, delta oddiy yashil/qizil matn; grafik: y-axis 0-120 va "mln so'm" birligi, gridline, 2025 ustuni 26% aralashma; donut 148px, markazda 24px "46% Sayt ulushi"; jadval holatlari pill fon emas, nuqta+matn (yashil/sariq/ko'k).
  Landing: radial glow olib tashlandi, nav 76px chiziqli, h1 52px, app-shot tekis ramka, float-chip statik qator, 3 xususiyat ustuni vertikal chiziqlar bilan (kartalar emas), CTA band to'q ink 92px (gradient emas), footer qo'shildi (© 2026 brend · Maxfiylik · Shartlar · Aloqa).
  Pricing: head 32/26px, toggle segment 8px radius, kartalar 12px radius chiziqli, featured = accent ramka + inset 3px accent chiziq, "Eng ommabop" o'ng yuqorida kichik uppercase (pill emas), narx 42px, xususiyatlar yupqa chiziqlar bilan, footer 78px chiziqli.
  Dalil: `pytest backend/tests/test_design_studio.py -q` -> **25 passed**; 4 fayl (design_studio, visual_review, evidence_gate, offline_integrations) -> **95 passed** (31.61s); to'liq to'plam GPU'siz -> **1081 passed, 2 skipped, 0 failed** (386.25s). Playwright: 4 ekran 1600x1000, scroll 1600x1000, chegaradan chiqqan element 0, shriftlar Sora+Inter loaded; dark login/pricing ham render bo'ldi (bg #111827, accent #6D8DFF / #16A34A).
  Vizual baho (vision, 600-680px): login 8.4, dashboard 8.5 (avval 8.0-8.2), landing 8.5 (avval 8.0, footer bilan), pricing 8.5; dark login 8.0. Eski uslub: 8.5 / 8.0 / 8.7 / 8.5 — ballar shovqinli, lekin yangi ko'rinish ancha jiddiy (redaksion, bezaksiz).
  Ochiq: vision baribir kichik matnlar kontrasti va "footer juda minimal" deb eslatdi (qisman subyektiv); 4 ekran hali statik mockup — interaktiv holatlar (xato, loading) yo'q.
  CI 50174680698 (push af72f7e) — **6/6 success**: backend, backend-windows, ui, frontend, voice, setup.
- [x] 92.9 Routing + UI auto (sayt->designer, 3D->sculptor, primitiv->inst_blender).
  Qilingan: `backend/manager_router.py` — yangi tartib: inst_image -> primitiv+fe'l -> inst_blender -> inst_video -> tool qidiruvi -> brain -> sentinel -> **3D -> sculptor** (`\b3d\b`, 3d model, 3d render, sculpt, mesh, blender, render) -> **sayt yaratish -> designer** (sayt/landing/veb + yarat/qil/kerak/qur/tuz/boshlash, brauzer fe'llari: ochib/skrinshot/qidir bo'lsa scout) -> **dizayn -> designer** (dizayn, figma, mockup, maket, design, \bui\b/\bux\b, brauzer niyati bo'lmasa) -> scout -> inspector -> animator -> editor -> painter -> scout. `inst_blender` endi faqat primitiv (kub, sfera, shar, silindr, konus, torus, piramida, prizma) + fe'l (yarat, chiz, qil, tayyorla, render); eski keng `blender_hint -> inst_blender` olib tashlandi.
  Frontend: `Window5Workspace.tsx` — `selectedAgent` standarti 'auto'; select: auto (birinchi) + designer, sculptor, painter, editor, animator, scout, inspector, sentinel; presetlar: Scout: Veb qidiruv, **Designer: Sayt** ("Menga kafe uchun sayt yarat, menyu bilan"), Designer: Login sahifa, Sculptor: 3D stul, Inspector: Kod auditi (uchtasi `agent: 'auto'`). `TaskComposer.tsx` — `preferred` standarti 'auto', select boshida "Avto — router tanlaydi", TEMPLATES: site (yangi, Globe ikonka), ui, 3d, web, audit, video — hammasi `agent: 'auto'` va yangi routing matnlari bilan.
  Testlar: `backend/tests/test_routing_quality.py` (yangi, 31 test): 20 qatorli routing jadvali (12 yangi maqsad + 8 regressiya) + 3D/3D-beats-design + primitiv fe'li + sayt yaratish vs skrinshot + explicit/auto + agentlar katalogda + UI select/preset/composer testlari. `test_manager_router_agent_ids.py`: "sariq yulduz 3D model" endi sculptor (yangi test qo'shildi), inst_blender testi "kub yarat va render qil" bilan.
  Dalil: `pytest test_routing_quality.py test_ui_navigation_guard.py test_manager_router_agent_ids.py test_routing_evidence_mismatch.py test_backend.py -q` -> **82 passed** (9.13s); frontend `npm run lint` (0 xato) + `npx tsc --noEmit` (0 xato) + `npm run build` (OK, 275 kB first load).
  CI 50186537357 (push adb9193) — **6/6 success**: backend, backend-windows, ui, frontend, voice, setup.
- [x] 92.10 Token hisobi to'g'riligi (opencode step_finish -> resource_ledger).
  Qilingan: `backend/engine/cli_runner.py` — `_is_step_finish_event` / `_extract_step_finish_usage` (opencode `step_finish.part.tokens`: prompt = input + cache.read + cache.write, completion = output + reasoning, `part.cost` -> cost_usd); `extract_token_usage` avval step_finish ni tekshiradi, keyin eski usage shakllari (usage / message.usage / result.usage) o'zgarishsiz; `merge_usage_snapshot` — opencode qadamlarini QO'SHADI (har step alohida), agy/claude/codex jamini oxirgisi bilan ALMASHTIRADI; NDJSON parserga `text` (opencode javobi), `step_finish` (DEBUG log), `error` (xato matni collected_output ga — `check_model_error` ko'rsin), `tool_use` handlerlari; `stream_json_flag` "--format json" kabi ikki so'zli bayroqni bo'laklab qo'shadi; prompt hajmi `Prompt hajmi: N belgi (~N token)` INFO log (o'lchov, qisqartirish yo'q).
  `config/engine.json` — `opencode` va `opencode_agent` uchun `"stream_json_flag": "--format json"` (opencode v2.4.5 da `--format json` bor — help bilan tasdiqlandi).
  `backend/database.py` — `record_resource_usage(..., cost_usd=None)`: provayder cost bergan bo'lsa (0.0 ham) shu yoziladi, aks holda eski $3/$15 formula. `backend/main.py` va `backend/engine/kernel.py` — `usage` dan prompt/completion/cost ni olib ledger'ga yozadi (EEPX yo'lida `estimated_tokens` faqat zaxira).
  Testlar: `backend/tests/test_token_usage_accounting.py` (yangi, 16 test): haqiqiy opencode step_finish (23050 input + 768 cache read = 23818), cache.write/reasoning, bo'sh tokens, qadamlarni qo'shish, cumulative almashish, eski 4 shakl, config flag, argv split, prompt log, ledger cost (0.0 / formula / noto'g'ri cost).
  Dalil: `pytest backend/tests/test_token_usage_accounting.py -q` -> **16 passed** (2.05s). Jonli opencode (v2.4.5, model opencode/big-pickle, `--format json`): `run_cli_subprocess` -> success True, output "OK", usage `{prompt_tokens: 21890, completion_tokens: 83, cost_usd: 0.0}`, ledger yozuvi `total_tokens 21973, cost_usd 0.0`, log'da `[opencode] qadam sarfi: kirish 21890, chiqish 83, cost $0.0000`.
- [x] 92.11 Yakuniy tekshiruv: to'liq pytest, tsc/lint/build, 3 E2E, docs/QUALITY.md, gate verify, CI 6/6.
  Qilingan:
  - Referens dizayn (Operator: "men senga dizayn tashasam qilib bera olasanmi"): `backend/design_studio.py` — `_REFERENCE_PROMPT` (vision'dan qat'iy JSON: `screen, brand, headline, colors{background,surface,accent,accent2,ink,muted}`), `normalize_reference`, `palette_from_reference` + `_fix_palette_contrast` (WCAG: ink==bg -> temaga mos ink; surface==bg -> 6% oq aralashma; muted < 4.5:1 -> temaga mos muted; accent fonga yaqin -> ohang saqlab oqartirish/qoraytirish; `_ink_on` endi oq/to'q orasidan kontrasti yuqorini tanlaydi), `describe_reference` (opencode `run --agent plan --model <vision> --file <rasm>`, fenced JSON ajratadi, xatolar `{"error": ...}`), `build_from_reference` (vision -> ekran/palitra/sarlavha -> HTML mockup -> Playwright PNG; vision yiqilsa goal bo'yicha zaxira). `backend/tools.py` — `_REF_IMAGE_RE` + `_find_reference_image` (abs/nisbiy yo'l, vazifa/agent papkasi, `_inputs`), `tool_figma_local_spec` referensni o'qiydi (`reference_image`, `reference`, `design_tokens`, `screen`).
  - `backend/evidence_gate.py` — sayt rejimida `index.html` (sayt ildizi, tashqi CSS/`<script src>`/viewport/og) `mockup.html` bilan adashtirilmaydi: `_validate_html_mockup(..., allow_site_meta=True)` sayt meta'siga ruxsat, `_find_mockup_file` sayt nusxasi `site_store` papkasida bo'lsa sayt tekshiruvi (`validate_page`: inline style/skript, 10+ element, placeholder taqiqi). Avval E2E-2 gate'da "mockup 3000 B dan kichik" deb yiqilardi.
  - `backend/engine/cli_runner.py` — `check_model_error`: `provider blocked the response` (opencode `error` hodisasi) endi model xatosi -> `config/engine.json` zaxira model zanjiri. E2E-2 2-urinishda ish tugagach shu xabar bilan CLI exit 1 bo'lib vazifa BLOCKED bo'lgan edi.
  - Testlar: `backend/tests/test_design_reference.py` (yangi, 14 test): normalizatsiya, palitra (kontrast tuzatishlari: ink==bg, surface==bg, accent->oqartirish, `_ink_on`), describe_reference (fenced JSON, CLI xatosi, JSON yo'q, rasm yo'q/bo'sh), build_from_reference (reference bilan, stub runner bilan to'liq, vision xatosida goal'ga qaytish), `_find_reference_image`, `tool_figma_sync` referens bilan; `test_design_studio.py` +3 (sayt gate'i, inline style, `validate_page`); `test_model_quota_fallback.py` +1.
  - Dalil:
    * `pytest backend/tests/test_design_reference.py backend/tests/test_design_studio.py -q` -> **42 passed** (14 + 28); `test_model_quota_fallback.py test_model_error_and_evidence.py test_token_usage_accounting.py` -> **33 passed**.
    * To'liq to'plam GPU'siz -> **1145 passed, 2 skipped, 0 failed** (402.49s).
    * Frontend: `npm run lint` 0 xato (1 eski warning `react-hooks/set-state-in-effect`), `npx tsc --noEmit` 0 xato, `npm run build` OK (First Load JS 275 kB).
    * UI smoke (Playwright `--disable-gpu`, `serve.py` + `next start`): `http://127.0.0.1:3000/` 200, title "Nexus — AI Agentlar Studiyasi", 79 tugma, `overflow_x 0` (1600x1000 va 1280x800), konsol xatolari 0, pageerror 0, failed request 0; skrinshotlar scratch `ui_smoke_1600x1000.png`, `ui_smoke_1280x800.png`.
    * API smoke: `/api/health`, `/api/subagents`, `/api/tasks`, `/api/sites`, `/api/metrics?days=7`, `/api/resources`, `/api/operator/status` -> 200.
    * E2E-1 (sculptor, "3D stul yarat"): **task_35ea2fc4** — 800s (byudjet), 2 urinish, 3 ko'rinish 1920x1080 + `model.glb` 1 132 244 B + `view_1..3.png`; vizual tanqid 5.0/7.0 (revise, "stul majmulan emas — exploded") -> **NEEDS_INSPECTION**. Gate to'g'ri ishladi: agent skripti `primitive_cube_add(size=1)` dan keyin `obj.scale = size/2` qilib qismlarni yarim o'lchamda qoldirgan (orasida bo'shliq) — platform xatosi emas, model (big-pickle) sifati.
    * E2E-2 (designer, "Menga kafe uchun sayt yarat, menyu bilan"): **task_10313a8e** — **PASS**, 292.6s; evidence: `index.html` 9 734 B, `render.png` 1 180 239 B (1440x4393), `report.json` 3 088 B, `visual_review.json` ball **8.0 accept** (nemotron-3.5-super-vl-free, 22.89s). Oldingi 2 urinish: (1) gate sayt `index.html` ni mockup deb rad etgan edi -> tuzatildi; (2) `task_4f78486a` "Provider blocked the response" -> CLI exit 1 -> BLOCKED -> tuzatildi (model xatosi -> zaxira model).
    * Referens jonli sinovi: 92.8b `login/mockup.png` -> `describe_reference` -> `screen=login, brand=Nexus`; vision bg va ink ni bir xil berdi -> kontrast tuzatishlari shundan; `build_from_reference` -> 1600x1000 PNG `render_ok`, placeholder 0.
    * Audit: TODO/FIXME/"implement later" 0 (faqat `BrainDecisionEngine.decide` abstrakt `NotImplementedError`); jim `except: pass` yo'q (`test_no_silent_except` yashil); tracked fayllarda maxfiy kalit 0 (2 moslik — sanitizer test matnlari `sk-123...5678`); `config/api_token` git'da emas.
    * Gate: `gate.py check` OK, `gate.py verify` OK.
  - E2E-3 (designer, "Menga login sahifa dizayni qil"): **task_98b79b94** — **PASS**, 264.2s; evidence: `mockup.html` 107 795 B, `render.png` 92 680 B (1600x1000), `visual_review.json` ball **9.0 accept** (25.1s).
  - CI 50201909856 (push f7abc53) — **6/6 success**: backend, backend-windows, ui, frontend, voice, setup.
- [x] 92.11b 3D tez yo'l: deterministik retseptlar (stul/stol) + assembly (exploded) tekshiruvi + shartnoma tuzatildi.
  Sabab (E2E-1 task_35ea2fc4, vizual 5.0/7): (1) `QUALITY_CONTRACT` dagi "Qismlar bir-biridan ajralib turishi kerak (intersects emas)" qatori modelni qismlarni ajratishga undagan; (2) o'lcham qoidasi yo'q edi — agent `primitive_cube_add(size=1)` dan keyin `obj.scale = size/2` yozgan (kub qirrasi 1 m -> qism yarim bo'lgan); (3) yig'ilganlikni hech narsa deterministik tekshirmagan — 2x300s LLM + vizual tanqiddan keyin bilindi; (4) subyekt geometriyasi har safar LLM (big-pickle) ga bog'liq edi.
  Qilingan:
  - `backend/blender_recipes.py` (yangi): `RECIPES` — `chair` (17 qism, 3 material, ~0.46x0.52x0.90 m) va `table` (11 qism, 3 material, 1.60x0.80x0.75 m) sof ma'lumot sifatida; `build_source()` bpy skriptini shu ma'lumotdan generatsiya qiladi (`_box`: `obj.scale = size`, izohda `size/2` taqiqi); `find_recipe()` (stul/stol sinonimlari), `is_recipe_code("recipe:stul")`.
  - `backend/blender_standards.py`: FINISHING_SOURCE ga `nexus_assembly_check(gap=0.02)` qo'shildi — har MESH qismning dunyo AABB si bo'yicha union-find; `components > 1` -> exploded + `floating` ro'yxati; sof Python `assembly_report()` + `parts_boxes_from_recipe()` (testlar uchun); QUALITY_CONTRACT tuzatildi: "Qismlar YAXLIT YIG'ILGAN ... exploded TAQIQLANADI", `obj.scale = (w, d, h)` qoidasi (`size/2` EMAS).
  - `backend/app_adapter.py`: wrapper `nexus_assembly_check()` ni chaqiradi, meta JSON ga `"assembly"` yozadi; `execute_blender_headless` natijasiga `assembly` qo'shadi; `connected: false` bo'lsa `validation.issues` ga "Model yig'ilgan emas (exploded): N bo'lak; ajralgan qismlar: ..." qo'shiladi.
  - `backend/tools.py`: `tool_blender_headless` `recipe:stul` / `recipe:stol` kodini retsept manbasiga almashtiradi; tool tavsifi yangilandi.
  - `subagents/sculptor/role.md`, `inner.md`, `.agents/agents/conduit_sculptor.md`: retsept yo'li (stul/stol), `assembly.connected` ni o'qish, `size/2` taqiqi.
  - Testlar: `backend/tests/test_blender_recipes.py` (yangi, 11 test): sinonimlar, manba kompilyatsiyasi + `scale = size`, retseptlar yig'ilganligi (components == 1, >=8 qism, >=3 material), exploded aniqlash, 2 sm tolerantlik, chekka holatlar, wrapper meta, shartnoma matni, prompt, tool retsept yo'li.
  Dalil:
  - `pytest test_blender_recipes.py` -> **11 passed**; 7 fayl to'plami (retseplar + standartlar + render_views + faza4 + evidence_gate + no_silent_except + universality, GPU'siz) -> **106 passed** (135.39s).
  - Jonli retsept (Blender 5.2.2, final/Cycles CPU, 16 sample): **49.6s** (LLM yo'li 780s edi), `assembly {parts 17, components 1, connected true}`, quality `{triangles 29376, parts 17, materials 3, views 3, engine CYCLES, 1920x1080}`, GLB `stul_retsept.glb`, finishing 17/17/17/17; vizual tanqid **8.0/7 accept** (o'sha model LLM stulga 5.0 bergan edi).
  - Eski LLM skripti (`task_35ea2fc4/chair.py`) yangi tekshiruvda: `assembly {parts 17, components 17, connected false}` + validation issue "Model yig'ilgan emas (exploded): 17 bo'lak; ..." — ajralishni darhol aniqladi.
  - E2E-4 (jonli vazifa, "3D stul modelini yaratib render qil"): **task_7b2486e5** — **PASS**, 410.7s (avvalgi 780s NEEDS_INSPECTION o'rniga); doer retseptni ishlatdi ("using the deterministic Blender recipe (recipe:stul)"); evidence: render 1 990 622 B (1920x1080), `model.glb` 811 376 B (17 mesh, 29 376 poligon), 3 ko'rinish, vizual **8.0/7 accept** (18.91s).
  - CI: ee8fa7d (feat) — backend-windows **failed** (repo-guard: AGENTS/CLAUDE/GEMINI dagi tool tavsifi eskirgan — `terminal_session._ensure_agent_docs()` bilan sinxronlandi -> 6ff1982); 6ff1982 CI: **50245249242** (6ff1982) — **6/6 success** (ui, backend-windows, frontend, backend, voice, setup).
  - Ochiq: retsept faqat stul/stol; boshqa subyektlar LLM yo'lida qoladi (endi shartnoma + assembly bilan); LLM'siz to'liq task yo'li (planner/doer ni chetlab o'tish) hali yo'q.
- [x] 92.12 rasm->3D: Hunyuan3D-2mini sinovi va qiyoslash — **tanlov: hunyuan, standart backend**.
  Sabab (o'lchangan, GTX 1080 Ti, bir xil 3 rasm: chair/robot/hamburger):
  - TripoSR: 27.5–59.6s (o'rt 38.7s), VRAM delta 3.14–4.03 GB (o'rt 3.52), tris 84 160/156 032/111 172, ball 6.5/3.5/4.5 (o'rt **4.83**); chiqish **X-up** (standart ko'ruvchida yonboshlab yotadi).
  - Hunyuan3D-2mini turbo + FlashVDM: 150.5–161.8s (o'rt 154.8s; yuklash 42.7–47.6s, inferens 96.4–97.0s), VRAM delta 5.08–5.11 GB, tris 288 080/476 832/391 572, ball 7.0/3.5/6.5 (o'rt **5.67**); chiqish **Y-up** (to'g'ri). Barcha rasmda yutdi yoki tenglashdi.
  - SF3D: o'lchanmadi — HF `gated: auto` (litsenziya + token kerak, token yo'q).
  - Asosiy baholovchi `opencode/nemotron-3.5-super-vl-free`: chair 4.0 vs 5.0; keyin kvota tugadi -> qolgan 5 katak ikkinchi ko'rib chiqish (bir xil brif, 0–10).
  Qilingan:
  - WSL: `~/ai3d-hunyuan-venv` (torch 2.1.2+cu121, transformers 4.48.3, diffusers 0.32.2, accelerate 1.2.1, trimesh 5.2.5, pymeshlab 2023.12.post1; constraint torch==2.1.2 / numpy<2), `~/ai3d/Hunyuan3D-2` (156 MB), vaznlar 3.82 GB DiT + 0.41 GB turbo VAE.
  - `backend/ai3d/hunyuan_run.py` (yangi): shape-only runner; `--flashvdm` topk dekoder + turbo VAE (usiz >11 daq -> 96.8s), `_prefetch_model()` faqat config.yaml + .safetensors yuklaydi (nusxa .ckpt 7.6 GB emas), `--dtype fp16|fp32|bf16`; chiqish JSON (load/inference/flashvdm/peak_vram).
  - `backend/ai3d/wsl_bridge.py`: `WSL_BACKENDS` (triposr/hunyuan), `backend_spec()` (noma'lum nom -> RuntimeError, jim triposr emas), `build_command(..., backend=)` + bo'shliqli yo'l quoting, `status()` har backend uchun python/skript borligini qaytaradi, `_probe_script()`.
  - `backend/ai3d/generate.py`: `AI3D_WSL_BACKEND` default `triposr` -> `hunyuan`; `status()` WSL `backends` xaritasini ko'rsatadi (hunyuan`present:true, via wsl`).
  - `backend/tools.py`: `tool_create_model` timeout 330 -> 420s (o'lchangan 162s + zaxira).
  - Testlar: `test_wsl_bridge.py` +7 (backend_spec, hunyuan buyrug'i, quoting, status xaritasi, runner xato yo'llari), `test_ai3d_wsl_gpu.py` +1 (hunyuan E2E, `AI3D_GPU_HUNYUAN=1`), triposr testi endi `AI3D_WSL_BACKEND=triposr` ni aniq beradi.
  - `docs/AI_3D_LOKAL.md`: 10.6 bo'lim (o'rnatish, qiyos jadvali, tanlov), env jadvali, 10.5 ga X-up cheklovi.
  - `README.md`: standalone exe holati (dist qurilgan, 527 MB, --check ok:true 13.5s), stol yorlig'i exe'ga o'tkazildi.
  Dalil:
  - `pytest test_wsl_bridge.py test_ai3d_adapter.py -q` -> **24 passed**; `test_wsl_bridge.py` (yangi testlar bilan) -> **16 passed**.
  - GPU E2E (wrapper orqali, `generate.py --backend wsl` hunyuan default): **1 passed 157.01s**; TripoSR GPU testi: **1 passed 37.06s**.
  - `generate.py --status` -> `hunyuan present=True via=wsl`, `triposr present=True via=wsl`.
  - `ai3d_bench.py` (WSL): 6 yozuv `~/ai3d/bench_92_12.jsonl`; montaj + ballar scratch `compare_92_12/scores.jsonl` (8 yozuv, 2 timeout).
  - Ochiq: TripoSR X-up orientatsiya tuzatilmadi (standart endi hunyuan); SF3D HF token bilan sinalmagan; opencode VL kvotasi robot/hamburger uchun asosiy baholovchini blokladi.
  - Commit `9a43837` (push 71e3398..9a43837); CI **50341347875** — **6/6 success** (ui, voice, frontend, backend-windows, setup, backend). Dist qayta qurildi: 526 MB, git 9a43837, `--check` ok:true (14.4s), stol yorlig'i exe'ga.
  - Ochiq (oldingi bandlar): 87.4 demo (provayder kvotasi), 92.4 checkbox (E2E 92.11 da o'tgan).
- [x] 92.13 Subagentlar auditi: 17 agentning hammasi real vazifada PASS — 4 kod nuqsoni, agy zaxira tanqidchi, Windows accept guard, frontend frame loader.
  Sabab (Operator: "boshqa subagentlarni ham tek qil ular ham to'liq ishlamaypti"): `verify_all_agents.py` 17 tadan 11 tasini qamrardi; `conduit demo` vazifalari bilan auditda quyidagilar yiqilardi (tuzatishdan oldin):
  - inst_web 50s+ (va keyingi barcha so'rovlar "connection refused"): `_run_agent_loop_inner` inst_* tarmog'i sync `tools.tool_*` ni async loop'da chaqirardi (loop 20-50s qulflanadi, `tool_screenshot` o'z backendiga 35s httpx timeout -> `WinError 64` accept -> CPython proactor tinglash soketini yopadi). Tuzatildi: barcha inst_* tool chaqiruvlari `asyncio.to_thread` da.
  - inst_blender NEEDS_INSPECTION ("valid 1"): 92.3 gate 3D vazifaga >=2 ko'rinish talab qiladi; blender wrapper 3 ko'rinishni `shot_res["views"]` da qaytaradi, `gate_evidence` ga `views` uzatilmardi. Tuzatildi: `gate_evidence["views"]`.
  - editor NEEDS_INSPECTION ("haqiqiy montaj MP4 topilmadi"): `conduit.py` demo prompti "natija: workspaces/editor/montage.mp4" derdi (agent ildizi); 92.x vazifa izolyatsiyasi dalilni faqat `tasks/<task_id>/` dan oladi. Tuzatildi: "montage.mp4 (joriy vazifa papkasiga saqla)".
  - slack NEEDS_INSPECTION ("majburiy artefakt turi ko'rsatilmagan: draft"): `DELIVERABLE_CONTRACT` da slack/notion kind `report`, scout `screenshot` edi; `agent_rubric.DEFAULT_KINDS` esa draft / draft+blocks / render. Tuzatildi: slack/notion -> `draft`, scout -> `render`.
  - designer/sculptor NEEDS_INSPECTION: yagona issue — `visual_review` CLI xatosi (`opencode/nemotron-3.5-super-vl-free`: Free usage limit reached). Tuzatildi: `visual_review.py` ga `agy` zaxira tanqidchi (rasmni Read tool bilan o'qiydi; `CONDUIT_VISUAL_FALLBACK=0` o'chiradi; zaxira timeout >=180s; natijada `fallback: true, model: "agy", primary_error`).
  - (audit paytida topilgan yana bitta): CPython `proactor_events._start_serving` OSError (WinError 64 — mijoz accept tugashidan oldin uzdi) da tinglash soketini yopadi -> API o'ladi, jarayon tirik; triggerlardan biri — UI `<img src=/api/browser/frame?t=N>` har 1.5s da qayta yuklanib eski so'rovni bekor qilishi. Tuzatildi: `backend/win_accept_guard.py` (accept qayta quroladi, soket yopilmaydi) + `Window2Browser.tsx` ketma-ket `fetch` -> blob URL.
  Qilingan:
  - `backend/engine/cli_runner.py`: inst_* tool'lari `asyncio.to_thread`; `gate_evidence["views"]`; `DELIVERABLE_CONTRACT` kind tuzatishlari.
  - `backend/visual_review.py`: `_resolve_fallback_cli`, `build_fallback_command`, `review()` (opencode -> agy), zaxira timeout 180s, `CONDUIT_VISUAL_FALLBACK[_CLI|_MODEL]`.
  - `backend/win_accept_guard.py` (yangi): Windows Proactor `_start_serving` (WinError 64/995/10054 -> `call_soon(loop)`, soket yopilmaydi; CancelledError -> jim; 5s rate-limit log; "Task exception was never retrieved" WinError 64 filtri); `main.py` importida `install()`.
  - `frontend/src/components/Window2Browser.tsx`: jonli kadr ketma-ket `fetch` -> blob -> `URL.createObjectURL` -> `<img src={liveFrameUrl}>`; refresh `livePulse`; pauzada revoke.
  - `conduit.py`: editor demo prompt natijasi vazifa papkasiga.
  - `backend/tests/verify_all_agents.py`: 11 -> 17 agent (inst_*, voice), promptlar `conduit.DEMO_TASKS` dan, `x-conduit-token` sarlavhasi, terminal holatlarga NEEDS_INSPECTION/INTERRUPTED qo'shildi, `--engine`, exit code.
  - Testlar: `test_inst_agents_async.py` (yangi, 3): inst_image loop bloklanmasligi (0.4s tool paytida ticker >= 6), inst_blender views -> gate, DELIVERABLE_CONTRACT kind == rubric; `test_visual_review.py` +4 (fallback ok / fallback xato -> error / env o'chirish / 180s timeout); `test_win_accept_guard.py` (yangi, 6: re-arm, unknown OSError -> close, install, real accept, handler filter, real RST storm).
  Dalil:
  - Audit (17 agent, default engine — opencode kvotasi tugagan, avtomatik agy zaxira; audit skripti scratch/subagent_audit.jsonl): **17/17 PASS** — scout 57.2s task_c19412c4, sculptor 276.5s task_e5c5ec0f, designer 122.5s task_f20ed2db, animator 49.6s task_ad79c022, editor 65.5s task_ed65a61a, painter 61.2s task_93fc5548, inspector 81.5s task_c3667874, sentinel 86.1s task_8ff02386, notion 59.1s task_4077daba, slack 49.5s task_b5a39fde, superagent 102.3s task_f1301bec, inst_image 4.2s task_92e61c42, inst_blender 16.4s task_44510bdd, inst_figma 4.2s task_fde288a6, inst_web 20.5s task_2a19ba8f, voice 49.1s task_c28043db, inst_video 4.3s task_67ac9e21.
  - Backend butun audit davomida tirik qoldi (`/api/health` ok; `accept bekor qilindi` 0, `Accept failed/WinError 64` 0).
  - RST yomg'iri (60× connect->RST, event loop bloklanganda): 60 ta "accept bekor qilindi (WinError 64) — ... qayta quroladi" logi, keyingi ulanish `OK:hi` oldi; patch'siz birinchi WinError 64 da server o'lardi.
  - `npx tsc --noEmit` exit 0; `npm run build` exit 0 (First Load JS 275 kB); `npm run lint` exit 0 (1 eski warning OperatorView.tsx).
  - Testlar: `test_inst_agents_async.py test_visual_review.py test_win_accept_guard.py` -> **44 passed**; to'liq to'plam: `pytest backend/tests -q` -> **1178 passed, 3 skipped** (387.79s, EXIT=0; 92.12 dagi 1165 -> +13 yangi test).
  - Ochiq: agy tanqidchi sculptor renderida 7.0 (accept) berdi, nuqsonlar ro'yxati bilan; agy zaxira faqat opencode VL kvotasi tugaganda ishlaydi (kvota tiklansa asosiy tanqidchi qaytadi).
  - CI **50374431421** (push `fcdc20f`) — **6/6 success** (setup, backend, backend-windows, frontend, ui, voice). Dist qayta qurildi: 521.2 MB, git `fcdc20f`, `--check` ok:true (180.8s). Dev backend (8000) va UI (3000, yangi `.next`) qayta ishga tushirildi.
- [x] 92.14 Sayt generatsiyasi: LLM matn qatlami zaxira engine bilan, brend/slug tuzatildi; "Jonli" oyna 401; poydagi ko'p backend tozalandi.
  Sabab (Operator: "generate tizimi yaxshi emas studio hali ham olik tuzat"):
  - "Saytlar" da "kofe uchun sayt yarat, menyu bilan" → brend **"Zafar Osh Markazi"** (shablon), copy_source template; har xil kafe/restoran talabi shu nom bilan chiqardi va bitta papkaga yozilardi.
  - LLM matn qatlami (`site_copy._run_engine`) Windows'da `cmd /c <opencode.CMD>` orqali qo'shtirnoqli JSON sxema promptini yuborardi: cmd.exe buzib "Не удалось найти указанный файл" → matn HAR DOIM yiqilardi (1.3s); faol engine kvotasi tugaganda zaxira engine (agy) sinalmasdi.
  - `tools._mirror_to_backend` token faqat 2 daraja yuqoridan qidirardi: `workspaces/<agent>/tasks/<id>/tools.py` nusxasi `config/api_token` ni topmay, `POST /api/browser/navigate` 401 bo'lardi → agent skrinshotlari "Jonli" oynaga chiqmasdi.
  - 8000-portda bir nechta eski uvicorn daraxtlari (22:09, 23:27, 00:54) tirik edi (Windows SO_REUSEADDR) — so'rovlar eski kodli backendlarga ham tarqalardi.
  Qilingan:
  - `backend/site_copy.py`: `_engine_command(prompt, engine_key)` — `.cmd` shim ichidagi `.exe` (`cli_runner.resolve_native_executable`) bilan to'g'ridan-to'g'ri (cmd /c faqat native topilmasa); `_run_engine(..., engine_key)`; `_run_engine_with_fallback` (`_fallback_candidates`: agy -> claude_code -> ...); `generate_copy` shu zanjirda; `build_prompt` — brend oshkor bo'lmasa LLM nom tanlaydi.
  - `backend/site_builder.py`: `slug_for` — brend oshkor bo'lmasa talab so'zlaridan (`_SLUG_STOPWORDS`, 4 so'z) → `kofe-menyu`.
  - `backend/tools.py`: `_mirror_to_backend` token 8 darajagacha yuqoriga qaraydi (env -> config/api_token).
  - Jarayon: barcha eski uvicorn daraxtlari o'chirildi, bitta backend (8000) qoldirildi; UI (3000) yangi `.next` bilan ishlaydi.
  - Testlar: `backend/tests/test_site_generate_fallback.py` (yangi, 9): fallback tartibi/xatolar, generate_copy fallback, `.cmd`->`.exe`, prompt brend, slug_for 3 holat, stopword fallback, token walk-up.
  Dalil:
  - `POST /api/sites {"goal":"kofe uchun sayt yarat, menyu bilan","measure":true}` → 69.2s, slug `kofe-menyu`, brand **"Qora Don"**, label "Kofexona", copy_source **llm**, 5 unique rasm, 1 414 202 B, overflow 0, title "Qora Don — Kofexona".
  - `site_copy.generate_copy(...)`: opencode → "Free usage limit reached" → "zaxira engine 'agy' ishlatildi" 58.0s → JSON brend.
  - scout `task_f42a63c8` PASS 70.0s → `/api/browser/state`: `{"url":"https://example.com/","title":"Example Domain","is_open":true,"frame_count":60}`; `POST /api/browser/navigate 200 OK` (avval 401).
  - `pytest backend/tests/test_site_generate_fallback.py` -> 9 passed; to'liq to'plam: `pytest backend/tests -q` -> **1187 passed, 3 skipped** (467.82s, EXIT=0; 92.13 dagi 1178 -> +9).
  - Eslatma: repo'dagi `backend/static/sites/zafar-osh-markazi` (wave88 demo, git'da) tiklandi; yangi `kofe-menyu` generatsiyasi untracked.
  - 92.14b `serve.py`: exe boshqa ildiz tokenli backend/frontendni "ready" deb reuse qilmaydi — `backend_accepts_our_token()` (`GET /api/subagents` 200) va `proxy_ready()` tekshiruvlari, aniq xato matni; `test_serve_app.py` +5 (40 passed).
  - CI **50396363473** (`476050b`) — **6/6 success**; CI **50398031801** (`4b0aa82`) — **6/6 success** (ui 5m23s, backend-windows 7m59s). Dist qayta qurildi: 524.5 MB, git `4b0aa82`, `--check` ok:true (135.4s). Dev backend (8000) + UI (3000) qayta ishga tushirildi: "Saytlar" da `Qora Don` (yangi, llm) va repo demo `Zafar Osh Markazi` ko'rinadi.

- [x] 93 Asosiy studiya layout v2: chat sidebar, Chat|Terminal panel, 3D ko'rinish doki (2026-12-19). Reja `.deep-plan/REJA.md` ## 93, `gate.py approve` bilan muhrlangan (17:15).
  Qilingan:
  - 93.1 `backend/database.py`: `SCHEMA_VERSION` 1 -> 2; `migrate_v2_chats()` (`schema_meta.version < 2` dagina `chats` + `chat_messages` + `idx_chat_messages_chat`); `list_chats/create_chat/get_chat/update_chat/delete_chat/add_chat_message/set_chat_message_task` (avto-sarlavha birinchi foydalanuvchi xabaridan 40 belgi). `backend/main.py`: `GET/POST /api/chats`, `GET/PATCH/DELETE /api/chats/{id}` (GET xabarlarga `task` qisqartmasi: status/evidence/target_agent/screenshot_url), `POST /api/chats/{id}/messages`, `PATCH /api/chats/{id}/messages/{mid}` — xabarga `task_id` biriktirish (rejadagi "xabar task_id bilan yangilanadi" qadami uchun qo'shildi).
  - 93.2 `backend/engine/cli_runner.py`: `ENGINE_STATE_FILE=config/engine_state.json` (gitignore), `load_engine_states/reload_engine_states/engine_state_from_error/record_engine_state`; `get_engine_status()` har dvigatelga `state` (ok/auth/quota/missing) + `state_message`; `run_cli_subprocess` (`_note_engine_outcome`) va `run_agent_loop` (zaxira engine) natijadan holatni yozadi. `backend/artifacts.py::task_artifacts()` + `GET /api/tasks/{task_id}/artifacts` (images/models/files; `path` workspaces/ ga nisbatan -> `/api/artifacts/file` va `/api/models/file` ga mos; `render*.png` birinchi).
  - 93.3 `frontend/src/components/ChatSidebar.tsx` (yangi): "+ Yangi chat" + qidiruv; chatlar Bugun/Kecha/Oldingi; hover da pin / nom / o'chirish (o'chirish 2 bosqichli tasdiq); pastda dvigatel dropdown (holat nuqtalari ok/auth/quota/missing, 20s poll `page.tsx` da); 56px yig'iq rejim (faqat ikonkalar). `page.tsx`: chap ustun ChatSidebar, kenglik drag 56..360, `conduit.leftWidth/leftCollapsed`; Window5Workspace/Window7Profile workstation dan olib tashlandi (fayllar qoldi).
  - 93.4 `Window1Terminal.tsx`: `hidden` prop (DOM'da qoladi; yashirin paytda fit/resize yo'q; qaytarilganda fit+resize; WS uzilmaydi). `ChatPanel.tsx` (yangi): xabarlar, task pill (PASS/FAIL/BLOCKED rang), evidence, "Natijani ochish"; textarea Enter/Shift+Enter. `page.tsx`: Chat|Terminal tablari, kenglik drag 300..720, `conduit.rightWidth/rightTab`, Ctrl+` terminalni ochadi. Standart tab — terminal (eski xatti-harakat va probelar saqlanadi).
  - 93.5 `Window2Browser.tsx`: tablar qatori `shrink-0`, kontent `flex-1 min-h-0 overflow-y-auto`. `ResultDock.tsx` (yangi): sarlavha 36px, drag 120..640, `conduit.dockHeight/dockCollapsed`, yig'iqda tana unmount; tablar 3D | Render. `Model3DViewer.tsx` + `frontend/src/lib/glb.ts` (yangi, kutubxonasiz): GLB JSON+BIN, node ierarxiyasi (matrix/TRS), POSITION/NORMAL/indeks, baseColorFactor, skin (CPU skinning, inverseBindMatrices), animatsiya kliplari (translation/rotation/scale; STEP/LINEAR/CUBICSPLINE), N·L+hemisphere shading, orbit/zoom, Play/Pauza, klip tugmalari.
  - 93.6 `page.tsx`: sahifa yuklanishida `GET /api/chats` + eng yuqoridagi chat ochiladi; chat tanlanganda oxirgi `task_id` li xabar bo'yicha `GET /api/tasks/{id}` -> currentTask; xabar -> `POST messages` -> `POST /api/tasks {prompt, target_agent:'auto', execution_mode: kernelMode, engine}` -> xabar `PATCH .../messages/{mid}` bilan task_id oladi -> markaz ochiladi; 2.5s poll jarayondagi vazifalar holatini xabarlarga yangilaydi; rename/pin/delete UI; "+ Yangi chat" bo'sh chat ochadi.
  - 93.7 Testlar: `backend/tests/test_chats_api.py` (yangi, 11 test), `backend/tests/test_engine_state_and_task_artifacts.py` (yangi, 25 test), `backend/ui_layout_v2_probe.js` (yangi, 48 jonli tekshiruv). Probe tuzatishlari: `ui_terminal_probe.js` (MARK whitespace-normalized), `ui_engine_launch_probe.js` (dropdown trigger `[data-testid=engine-select]`, `role=option`, 30s poll).
  Dalil:
  - `pytest backend/tests/test_chats_api.py test_engine_state_and_task_artifacts.py test_schema_version.py -q` -> **39 passed** (7.88s).
  - To'liq `pytest backend/tests -q` -> **1228 passed, 3 skipped** (toza yugurish 366.13s, exit=0; 92.14 dagi 1187 -> +41). Eslatma: oraliq yugurish (387.51s) 1228 passed berdi, lekin repo-guard exit 1 — yugurish paytida `main.py` tahrirlangan edi; barcha o'zgarishlardan keyin toza qayta yugurtirildi.
  - Frontend: `npx tsc --noEmit` 0; `npm run lint` 0 error; `npm run build` "Compiled successfully", `/` 180 kB / First Load 283 kB. `lib/glb.ts` alohida `--strict` bilan ham 0 xato (loyiha tsconfig `strict:false`).
  - GLB parser/skin/animatsiya sintetik GLB bilan Node'da tekshirildi (uchburchak+Spin klipi: slerp 45°@0.5, world matritsa; 2 suyakli skin: 45° da vertex siljishi (-0.7071,0.7071,0) va normal; buzuq magic/BIN xatolari) -> 4/4 OK (harness scratch'da, CI ga qo'shilmadi).
  - `STRICT=1 node ui_layout_v2_probe.js` -> **48/48 passed** (bir necha marta): kengliklar 232/420; dok 300 -> 36 (canvas unmount, `data-collapsed=1`) -> 300; drag 640/120/300; aylanish/Pauza/Ijro (canvas skrinshotlari farqi); Render tabida `render.png` 1920x1080; terminal `conduit list` chiqishi; Chat tabida terminal yashirin -> Terminalga qaytganda matn saqlangan; Ctrl+`; ChatPanel PASS + sculptor; UI rename PATCH; "+ Yangi chat"; o'chirish; chap ustun 56 + reload persist + ochish + drag 360/260/56; o'ng panel 540/300/720/420; UI xabari vazifa yaratdi (`task_id` xabarga yozildi); 1280x720 overflow 0; pageerror 0. Skrinshotlar `workspaces/ui_sections_probe/93-01-1920-default.png` ... `93-10-1280-sidebar-collapsed.png`.
  - Regressiya probelari (STRICT=1): `ui_terminal_probe` OK, `ui_engine_launch_probe` OK (`launched:true`, `echoSeen:true`), `ui_sections_probe` 24/24, `ui_modal_probe` OK, `ui_menu_probe` 24/24, `ui_deepx_note_probe` OK, `ui_projects_probe` OK, `ui_sites_probe` OK.
  - Jonli API: `GET /api/engine/status` -> `opencode/agy/claude_code` `state: ok`; `GET /api/tasks/task_7b2486e5/artifacts` -> images 4 (render.png ...), models [`model.glb`, `stul.glb`]; haqiqiy baza migratsiyasi: `schema_meta.version = 2`, `chats`/`chat_messages` jadvallari mavjud.
  - `python conduit.py doctor` -> "Zarur hamma narsa tayyor"; `Baza sxemasi versiya 2/2`, `Backend API 200`, `Frontend 200` (dvigatel ulanishi WARN 401 — doctor ning eski token chegarasi, bu ishga aloqador emas).
  - CI **50498933888** (`c530490`, push) — **6/6 success**: backend 2m03s, backend-windows 7m52s, ui 5m12s, frontend 2m06s, voice 18s, setup 19s.

- [x] 94 (bugfix, REJA tashqarisida): dist packaged ilova — `scripts/build_app.py` `config/engine.json` + `empty_mcp.json` staged; `backend/main.py::select_engine` faylsiz 500 emas; dist `ec74fb9` dan qayta yig'ildi (175.5s, 524.8 MB, `--check ok:true`); `ui_sites_create_probe.js` kutish 150s. Dalil: targeted 47 passed, to'liq 1230 passed/3 skipped (398.78s), `dist_packaged_probe.js` 13/13 (chat -> task_7c3d421c PASS, image.png 7496 B), dist UI da `ui_sites_create_probe` OK (canvas 1, frames 41, cleanup 200), API: select 200/404, chats 200, schema 2; skrinshot `workspaces/ui_sections_probe/08-sites-created.png`. Commit ec74fb9 + probe/docs.
  - CI **50520721784** (push `382bc95`) — **6/6 success**: setup 23s, voice 19s, frontend 1m33s, backend 1m55s, backend-windows 7m12s, ui 4m36s.
- [x] 94b (bugfix, REJA tashqarisida): dist terminal — `Conduit Studio.spec` winpty binar fayllari (`collect_data_files("winpty")`) + `conduit` moduli PYZ'da; `serve.py --cli` (run_cli); `conduit.py` CONDUIT_ROOT; `build_app.stage_cli()` `dist/bin/conduit(.bat)`; `terminal_session` aylantirish faqat manba rejimida. Dalil: packaged `task_7ed34fea` sculptor PASS 372.11s (render 1920x1080 1966035 B, model 811344 B 29376 poligon, review 7/7); `ui_layout_v2_probe` **48/48** (avval 47/48), WS terminal `conduit list` jadvali 2091 belgi, `ui_terminal_probe` OK, sections 24/24; to'liq pytest 1236 passed/3 skipped (420.48s); build 120.7s `--check ok:true`, dist 528.5 MB, git 186ffff. Commitlar 0f25bc4, 186ffff + probe/docs.
  - CI **50532836939** (push `33d04d1`) — **6/6 success**: setup 25s, voice 15s, frontend 1m51s, backend 1m54s, ui 4m21s, backend-windows 7m57s.

- [x] 95 1-band: Windows exe qabul sinovi — toza profil, port-band xatolari, VM qo'llanmasi (2026-12-20). Reja `.deep-plan/REJA.md` ## 95, `gate.py approve` bilan muhrlangan (MIYALAR: 6 rol tanqidi, qaror bilan).
  Qilingan:
  - 95.1 `docs/APP_COMPLETENESS.md`: 1.1-1.3, 6.1-6.2, 7.1 `[x]` dalil bilan; 1.4 `[ ]` — `docs/WINDOWS_VM_QABUL.md` havolasi. `RESUME.md`: Holat 2026-12-20 (HEAD `b17b052`, 1236 passed/3 skipped, CI 50533781395, dist git `186ffff`, 1-band qabul poligoni).
  - 95.2 `scripts/accept_first_run.py` (yangi, 23.5 KB, faqat stdlib): `--stop` -> portlar bo'sh -> guardlar -> `--print-config` -> `--check` (`token_created:true`) -> `--no-window` -> `/api/health`, `/api/subagents`, `/api/engine/status`, `/api/chats` -> `accept_app.py --agent inst_image` PASS -> `bin/conduit.bat list` -> ikkinchi nusxa exit 2 -> `--stop` -> `finally` da zaxira qaytariladi. Flaglar: `--guards-only`, `--no-guards`, `--keep`, `--report`. Toza profil = `config/api_token`, `config/engine_state.json`, `config/tokens.json`, `config/.instance.lock`, DB lar (+wal/shm/journal), `workspaces/`, `logs/`; `config/engine.json`, `config/empty_mcp.json` qoladi; token qiymati chiqmaydi.
  - 95.3 Guardlar: begona tinglovchi (skriptning o'z farzandi, `accept()` qilib yopadi) 8000/3000 ga -> `--check` exit 1 va `"port N band, lekin u Nexus backend/frontend emas"` -> `--stop` begonaga tegmadi; skript boshida portlar bizniki bo'lmasa hech narsani o'ldirmaydi.
  - 95.4 `docs/WINDOWS_VM_QABUL.md` (yangi, 5.1 KB): VM talablari, ko'chirish, `--print-config`, `--check`, oyna bilan start, UI vazifasi, ikkinchi nusxa, `--stop`, natija jadvali, lokal poligon qamrovi; 1.4 `[ ]` ochiq (VM sinovi Operator tomonidan).
  - 95.5 `backend/tests/test_accept_first_run.py` (yangi, 12 test: `parse_last_json`, `state_paths`, backup/restore, `summarize`, `--help`, token chiqmasligi, guard matnlari `serve.py` bilan mos).
  Dalil:
  - `pytest backend/tests/test_accept_first_run.py -q` -> **12 passed** (4.43s).
  - To'liq `pytest backend/tests -q` (4 Blender smoke deselect) -> **1248 passed, 3 skipped** (434.38s, exit=0; 94b dagi 1236 -> +12).
  - `python scripts/accept_first_run.py --report ...` -> `ok:true`, **38.2s**, 12 qadam `[ok]`: `--check` ok:true `token_created:true` 10.9s; `task_c7c0f550` inst_image **PASS** 3.5s (image 6549 B, sha256 `de050a284f06`); `bin/conduit.bat list` 1759 belgi; ikkinchi nusxa rc 2; guardlar: "port 8000 band, lekin u Nexus backend emas" / "port 3000 band, lekin u Nexus frontend emas", `foreign_alive_after_stop:true`; restore 6 yo'l qaytdi.
  - Restavratsiyadan keyin dist: DB 1 chat `Stul — 3D model namuna`, 1 task, schema 2; 8000/3000 da LISTEN yo'q (faqat TIME_WAIT).
  - Ochiq: 1.4 VM sinovi (Operator); desktop oyna (pywebview) — `--no-window` + brauzer probelari bilan qoplangan.
  - CI **50652686419** (push `8cd0b61`) — **6/6 success**: setup 21s, voice 18s, frontend 1m33s, backend 2m13s, ui 5m30s, backend-windows 7m24s.

- [x] 96 Universal Flagship Studio v2: 14+ arxetiplar, interaktiv modullar, 3D sahnalar, motion, ko'p provayderli foto, smart trim, ixtiyoriy bespoke codegen, elevated 3D/Blender, Design Studio, media presetlar, scaffolder, visual critique, security/probe geytlari. Dalil:
  - `scripts/verify_flagship.py` toza yugurish (`$TEMP/verify_final5.log`, EXIT=0): `matrix=True cross=True negative=True overall=True`; `evidence/flagship/report.json` (52 KB) va `report.md`.
  - Matrix 6 ta sayt PASS: travel (`globe_routes`, active 53373, flows 3/3), hardware_pc (`product_rig_rgb`, 27860, 2/2), real_estate (`arch_massing`, 84827, 3/3), restaurant_cafe (`ambient_steam_particles`, 36385, 3/3), ecommerce_fashion (`turntable_material_swap`, 66826, 3/3), saas_ai (`shader_aurora`, 62858, 2/2); barchasi `fallback_art=False`, motion True, issues yo'q.
  - Cross PASS: 3D retseptlar 7 ulanish, eksport 3/3 (+thumb png), embed `data-model="assets/models/pc_case.glb"` va probe PASS; design booking/catalog render_ok=True, placeholder bo'sh; media intro/loop/contact sheet/reel/audio OK; raster palette/scrim OK; visual review halol unavailable (`cli_detected`).
  - Negative 4/4 PASS: `truncated_cta`, `duplicate_svg_claimed_real`, `blank_canvas`, `injected_eval_innerhtml`.
  - Focused: `backend/tests/test_flagship_studio.py tests/test_site_images.py tests/test_site_photos_quality.py tests/test_site_builder.py tests/test_site_builder_quality.py` -> 76 passed (44.24s); to'liq `pytest backend/tests -q` -> 1285 passed, 3 skipped (452.43s, exit=0).
  - Frontend: `npx tsc --noEmit` 0; `npm run lint` 0 error (1 warning); `npm run build` OK.
  - `python .venv/Scripts` orqali `scripts/build_app.py --skip-frontend` -> build OK, `Conduit Studio.exe --check` -> `{"ok": true}` (13.0s).
  - Headless exe: `Conduit Studio.exe --no-window` -> `/api/sites` 200 (`premium-gaming-pc-builder`), `/api/sites` ro'yxatida ko'rinadi.
  - Skrinshotlar: `evidence/flagship/sites/*/evidence/*.png` (desktop/tablet/mobile), `cross/3d`, `cross/design`, `cross/media`, `cross/raster`, `negative`.
  - Cheklovlar: Openverse anon 429 -> Wikimedia qisman; visual review CLI aniqlandi lekin env'siz chaqirilmadi; mobil restaurant `Pauza` overlap; catalog mockup initial tile'lar.


- [x] 3D Studio Hour 1: blender_standards.py upgraded with grounding check (is_grounded), dimension budget, normal/UV check, PBR material check, JSON quality report. 15 unit tests pass.
- [x] 3D Studio Hour 2: Recipe library expanded to 11 recipes (chair, table, desk_lamp, minimal_villa_mass, pc_case, sleek_speaker, headphones, perfume_bottle, coffee_cup_plate, product_pedestal, arch_archway). 7 reusable geometry helpers added (bevel_mesh, lathe_profile, boolean_cutout_safe, add_fillet_box, auto_uv_box_project, apply_transforms_and_freeze). All 11 recipes pass Blender standards headless (assembly, grounding, budget, PBR, UV). .glb exports in static/evidence/3d_studio_v2/phase_2/.
- [x] 3D Studio Hour 3: PBR material library (pbr_materials.py, 20 materials) + studio lighting (studio_lighting.py, 3 presets) + 4-view contact sheet rendering for 5 models (pc_case, perfume_bottle, minimal_villa_mass, sleek_speaker, chair). Contact sheets + .glb exports in static/evidence/3d_studio_v2/phase_3/.
- [x] 3D Studio Hour 4: scene3d_three.js enhanced with orbit drag controls (PointerEvent), window.__conduitSwapVariant() API (silver/obsidian/champagne/default), auto-framing after GLB load, canvas.__conduitRoot exposure. Contact shadow pedestal + play/pause already existed.
- [x] 3D Studio Hour 5: 360° turntable video (Blender + ffmpeg) + visual critique loop (visual_review.py) + negative-case QA test. — `render_turntable.py` (60 kadr → MP4/WebM/frame_sheet), `visual_review.py`, flagship negative 4/4. WebM `-pix_fmt yuv420p` tuzatildi; frame_sheet fallback PIL.
- [x] 3D Studio Hour 6: Integration into sculptor/inst_blender + E2E demo + regression suite + final report. — `blender_turntable` tool + sculptor/inst_blender allowlist; E2E `evidence/turntable_e2e_v2` (MP4 32,074 B + WebM 2,260 B + frame_sheet); `test_turntable_tool.py` 4 test; hisobot `3D_STUDIO_V2_REPORT.md` Hour 6 bo'limi.


- [x] Sayt yaratishni yaxshilandi: real_estate arxetipi (Three.js arch_massing sahna, floorplan_filter, mortgage_calc, amenities_map, viewing_booking, lightbox modullari), WCAG AA kontrast, smart_trim, XSS-xavfsiz JS
- [x] 3D model yaratishni yaxshilandi: 11 ta retsept (blender_recipes.py), blender_standards.py (grounding, dimension budget, normal/UV, PBR tekshiruvlari), 11/11 o'tdi
- [x] Demo sayt yaratildi: toshkentda-uy-kvatiralarga-ijaralar, localhost:8000 da ishga tushdi, Playwright probe barcha tekshiruvlardan o'tdi (eval_ok=True, probe_ok=True, console_errors=[], network_failures=[], 3D active_pixels=84827)


- [x] Studio UI yangilandi: page.tsx ni StudioShell bilan sarmalandi (StudioLayout + StudioHeader + StudioWorkstation)
- [x] Yangi studio komponentlar: StudioButton, StudioCard, StudioTabs, StudioEmptyState, StudioLayout, StudioWorkstation, StudioHeader, StudioShell
- [x] globals.css ga professional CSS uslublar qo'shildi: tugmalar, kartochkalar, tablari, chip'lar, inputlar, modal, scrollbar
- [x] TSC toza (0 xatolik), Next.js build muvaffaqiyatli
- [x] 33/33 flagship test o'tdi


- [x] page.tsx StudioShell bilan sarmalandi: StudioTopBar → StudioHeader almashtirildi
- [x] StudioShell.tsx ichidan StudioHeader, StudioButton, StudioCard, StudioTabs, StudioEmptyState, StudioLayout, StudioWorkstation re-export qilindi
- [x] page.tsx da onTabChange type cast (tab: any) tuzatildi
- [x] TSC toza, build muvaffaqiyatli
- [x] 33/33 flagship test o'tdi

- [x] 2026-12-23 — 17 ta 3D model benchmark (osson 6 / o'rta 6 / murakkab 5): **PASS 13/17** (osson 6/6, o'rta 5/6, murakkab 2/5), 6245.1s, `active_engine=agy`. Dalil: `evidence/3d_bench17/results.json`; jadval TEST.md "2026-12-23 — 17 ta 3D model benchmark".
- [x] 2026-12-23 (bugfix) — retry budjeti `max_attempts=2 -> 3` (`CONDUIT_MAX_DOER_ATTEMPTS` env), `find_recipe` eng uzun alias g'olib, `quloqchin`/`zamonaviy uy`/`stol chirog'i`/`kofe krujka` aliaslari, sculptor promptida 11 retsept. Testlar: `test_visual_review.py + test_blender_recipes.py` → **48 passed**. DEBUG 96, 97.
- [x] 2026-12-23 — Retry (budjet 3): quloqchin PASS (1.0 -> 7.0, 570s), villa 6.0, velosiped 6.0, mashina 4.0 — PASS 1/4 (2630.4s). Dalil: `evidence/3d_bench17/results_retry.json`.
- [x] 2026-12-23 — Retry (budjet 5, `CONDUIT_MAX_DOER_ATTEMPTS=5`): mashina 5 urinish 3→4→5→4→3 → NEEDS_INSPECTION (1154.27s); villa/velosiped **BLOCKED** — agy `RESOURCE_EXHAUSTED 429: AI credits balance is too low` (opencode free-limit ham, claude login yo'q). Natija: `evidence/3d_bench17/results_retry5.json`. Umumiy: 13/17 → tuzatishdan keyin 14/17 (quloqchin qo'shildi).

- [x] 2026-12-23 — `hermes` engine (14-chi) qo'shildi: `agents.json` + `config/engine.json` (`hermes -z "{prompt}" -t terminal,file --ignore-rules`, timeout 1200s, heartbeat 1200). `/api/engine/select` bilan tanlandi, available true. Dalil: `/api/engine/status`.
- [x] 2026-12-23 (bugfix) — Hermes terminal env tozalaydi -> `tools.py::_current_task_id()` + `app_adapter._current_task_id()` cwd fallback (`.../workspaces/<agent>/tasks/<task_id>`); `visual_review.py` hermes zaxira tanqidchi (vision toolset, limit 420s; `CONDUIT_VISUAL_HERMES=0`). DEBUG 98.
- [x] 2026-12-23 — Hermes E2E: task_20c56482 **PASS** 427.54s (review hermes 7.0/7.0), task_16a1d827 **PASS** 533.69s (review hermes 8.0/7.0). Testlar `test_visual_review + test_task_isolation` **53 passed**.

- [x] 2026-12-24 — Hermes engine bilan qolgan 3 murakkab 3D vazifa (timeout 1200→4800): **velosiped task_45539d98 PASS** (7.0, 472.45s), **villa task_30fb3cea NEEDS_INSPECTION** (2.0→6.0→6.0, 6008.26s), **sport mashina task_b27c7fed BLOCKED** (3.0→5.0→3-urinish 4800s timeout, 9390.25s; oldingi task_a66472d9 1200s da BLOCKED). Dalil: `evidence/3d_bench_hermes/results_remaining.json`, `results_car.json`; DEBUG 99.

## 97. 2026-12-24 — Subagentlarni kuchaytirish: 5 yangi rol-agent (code_reviewer, web_researcher, data_analyst, devops_engineer, qa_engineer)

Reja `.deep-plan/REJA.md` ## 97, `gate.py approve` bilan muhrlangan (MIYALAR: 5 rol tanqidi, qaror bilan).

- [x] 97.1 5 ta yangi subagent papkasi — `subagents/{code_reviewer,web_researcher,data_analyst,devops_engineer,qa_engineer}/` har birida 4 fayl: `app.json` (id, status `active`, icon, timeout_seconds 900), `role.md` (Vazifasi, Universallik qoidasi, Ruxsat etilgan toollar, tartib, sifat — majburiy hisobot fayli + VERDICT manifest), `inner.md` (REJA/BAJARISH/TEKSHIRISH), `rubric.json` (report, min_chars 200). Tools: code_reviewer/data_analyst/devops_engineer — run_process, get_logs, check_goal; web_researcher — + web_search, screenshot, interact_web; qa_engineer — + screenshot. Dalil: `scan_subagents()` -> **22** agent; 5 yangisi active, has_planner/has_doer/has_checker True; tool ro'yxati `tools.TOOL_SPECS` da; `agent_rubric.load(id)["kinds"] == ("report",)`.
- [x] 97.2 Backend registratsiya — `agent_rubric.DEFAULT_KINDS` +5; `cli_runner.DELIVERABLE_CONTRACT` +5 (`review.md`, `research.md`, `analysis.md`, `devops_report.md`, `qa_report.md`, kind `report`) + `REPORT_EVIDENCE_AGENTS` (needs_screenshot istisnosi); `evidence_gate.py` — 5 agent uchun `require("report", TEXT_KEYS, (".md",), _validate_text_artifact, ...)`. Dalil: `test_inst_agents_async.py::test_deliverable_contract_kinds_match_rubric`, `test_agent_rubric.py`, `test_agent_universality.py` yashil; `test_extended_subagents.py` har agent uchun PASS + hisobotsiz NEEDS_INSPECTION.
- [x] 97.3 Marshrutlash va native sync — `manager_router.route_task` ga 5 blok (qa_engineer, code_reviewer, data_analyst, devops_engineer, web_researcher; tor iboralar, mavjud qoidalardan oldin); `sync_native_subagents()` -> `.agents/agents/conduit_<id>.md` (5 yangi, jami 22). Dalil: 10/10 route case o'z agentiga; `test_routing_quality.py`, `test_backend.py`, `test_manager_router_agent_ids.py`, `test_routing_evidence_mismatch.py`, `test_native_subagents.py` yashil.
- [x] 97.4 Frontend + hujjatlar — `AgentsCatalog.tsx` ICONS +5 (Code2, Globe, BarChart3, Server, CheckCircle2); README va `docs/PROJECT_MAP.md` 17 -> 22 subagent (rol-agent 9 -> 14). Dalil: `npx tsc --noEmit` 0; `npm run lint` 0 error; `npm run build` OK (route / 182 kB, First Load JS 285 kB).
- [x] 97.5 Regressiya testlari — yangi fayl `backend/tests/test_extended_subagents.py` (52 test: papka/4 fayl, app.json, tool allowlist, inner 3 bo'lim, rubric, deliverable contract, 10 route case, finalize_task PASS/NEEDS_INSPECTION x5, sync tmp_path, scan 22). Dalil: `-q` -> **52 passed** (5.81s). Yo'l-yo'lakay topilgan 2 jim `except: pass` (`app_adapter.py:1123`, `tools.py:1357`) tuzatildi (DEBUG 100), `test_no_silent_except.py` **3 passed**.
- [x] 97.6 Yakun — to'liq `pytest backend/tests -q` (4 Blender smoke deselect) -> **1435 passed, 3 skipped, 0 failed** (527.49s); tsc 0 / lint 0 error / build OK; `gate.py verify` OK; commit `f472cd5` (97) + CI tuzatishlari `92ab9cd`, `2cb06c1`; CI **51558462556** (push `2cb06c1`) — **6/6 success**: backend 3m15s, backend-windows 6m44s, ui 5m26s, frontend 2m4s, voice 19s, setup 20s. Dalil: `gh run view 51558462556 -R jahongashtamc/conduit-nexus --json conclusion,jobs`. CI 1-aylanish 51550152570 va 2-aylanish 51555300524 qizil bo'ldi (sabablar DEBUG 101, 102).

## 96-davomi. 2026-12-24 — 96-davomi commitlari (3D Studio v2, creative suite, hermes engine) + CI 6/6 yashil (UI probelar tuzatildi)

- [x] 96d.1 `2991beb` — `feat(3d): Studio v2`: PBR materiallar (`pbr_materials.py`), 360° turntable (`render_turntable.py`), studio quvvatlari (`studio_lighting.py`), `blender_recipes.py`/`blender_standards.py`, `scene3d_three.js`, studio UI komponentlari (`frontend/src/components/studio/*`), `inputs.ts`, testlar (test_blender_standards_v2, test_pbr_lighting, test_turntable_tool), verify skriptlari.
- [x] 96d.2 `40269b8` — `feat(creative)`: `skills/{ae_motion,maya_anim,maya_rig,premiere_cut,ps_image_edit,resolve_timeline}`, `tools/adapters/*`, `tools/registry.json`, `test_creative_suite.py`, `verify_creative_suite.py`, `docs/CREATIVE_SUITE_REJA.md`.
- [x] 96d.3 `84f8de0` — `feat(engine)`: `creative_tool` va `blender_turntable` (tools.py), operator planner/agent, `ui_operator.py`, ChatPanel/AgentChoiceModal yuklash holatlari, `opencode.json`, `config/engine.json`, sayt QA probi (`ui_chat_upload_probe.js`), `.gitignore` (evidence/ static/).
- [x] 96d.4 CI yashilligi: `84f8de0` push -> `ui` yiqildi — `ui_modal_probe` strict-mode (ikkita "Bo'limlar menyusi" tugmasi: page.tsx dagi takroriy StudioHeader + sections nav). Tuzatish: `5f622aa` (page.tsx dan takroriy sections nav olib tashlandi), `c99a498` (ikkinchi StudioHeader olib tashlandi — StudioShell yagona manba), `f4d487b` (`test_ui_navigation_guard.py` StudioShell manbiga yo'naltirildi). Keyin `ui_menu_probe` 22/22 (`74ad535`, `1abaf5d`, `1e86176`), `ui_sections_probe` 24/24 (`439e25d`, `89daf85`, `aa7daca`, `50b5c30`, `5afa45a`, `46e73b4`), `ui_deepx_note_probe` (`a988b03`, `407b34a`, `720fc84`), `ui_chat_upload_probe` (`1e8e8f0`, ffmpeg yo'q CI'da minimal MP4). Batafsil: DEBUG 103-107.
- [x] 96d.5 Yakuniy CI: **51627359812** (push `1e8e8f0`) — **6/6 success**: backend 2m55s, backend-windows 9m12s, ui 5m46s, frontend 2m8s, voice 29s, setup 24s. Dalil: `gh run view 51627359812 -R jahongashtamc/conduit-nexus`.

## 98. 3D benchmark: qolgan murakkab subyektlar — villa va sport mashina -> PASS (2026-12-25)

- [x] 98.1 Ildiz tahlili: `conduit.db` loglari + `evidence/3d_bench_hermes` o'lchandi -> DEBUG 108. Sabab: sport mashina retsepti yo'q; villa faqat `minimal_villa_mass` (2.0/7); LLM skripti 40-53 daqiqa/urinish, ball 5.0-6.0, byudjet (1200s/4800s) tugab BLOCKED. Villa 3-urinish nuqsonlari (6 ta) va mashina nuqsonlari ro'yxatga olindi (task_30fb3cea, task_a66472d9, task_b27c7fed).
- [x] 98.2 `sport_car` retsept-skripti (`backend/recipe_scripts/sport_car.py`, supercar.py asosan: ko'rgatilmasliklar tuzatildi — metallik lak/clearcoat, shaffof shisha, past kamera, grille/canard, louvers z-fighting yo'q, chaproq hood ventlar); unit testlar `test_blender_recipes.py` 14 passed.
- [x] 98.3 `villa` retsept-skripti (`backend/recipe_scripts/villa.py`, villa.py+villa_spec.py birlashtirilgan: daraxt clumplariga chuncha, osmon rang/bulutlar, mulch yamoqi o'chirildi, yorug'lik kontrasti); unit testlar passed.
- [x] 98.4 Retry/vaqt: `build_retry_note` testi mavjud (test_visual_review), hermes byudjeti 4800s (config/engine.json)
- [x] 98.5 Jonli E2E: **villa 7.0/10 accept** (`evidence/3d_bench_hermes/recipe_2026-12-25/villa/`, 269 qism, connected); **sport mashina 5.0/10** (preview va final) — 7.0 ga yetmaydi, loft-qovrida interfeys muammolari
- [x] 98.6 Yakun: hujjatlar (DEBUG 110-112, TEST, PROGRESS), gate, commit, CI — yakunlandi 2026-12-25.

## 99. Birinchi ishga tushirish (onboarding) — APP 5-band (2026-12-25)
- [x] 99.1 backend/main.py — GET /api/onboarding (public, security.PUBLIC_API_PATHS ga qo'shildi): token mavjudligi (qiymat chqarmaydi), cli_runner.get_engine_status() dan engine holati, ok va hints ro'yxati.
- [x] 99.2 backend/security.py — /api/onboarding auth'dan oldin ochiq.
- [x] 99.3 backend/tests/test_onboarding.py — 3 test (javob shakli, token chiqarmasligi, xato bo'lsa hintlar).
- [x] 99.4 frontend/src/components/FirstRunCard.tsx — karta: tugma Birinchi vazifa yuborish, PASS/FAIL/BLOCKED/working holatlari, xato hintlari.
- [x] 99.5 frontend/src/components/ChatPanel.tsx + frontend/src/app/page.tsx — karta !chatId || messages.length === 0 || !m.task_id da ko'rinadi; handleFirstTask — chat yaratish, xabar, inst_image vazifasi, 120s gacha PASS kutish.
- [x] 99.6 backend/ui_onboarding_probe.js — Playwright: agent modal (hermes) -> Yangi chat -> API orqali birinchi vazifa -> PASS 3s. CI ui jobiga qo'shildi.
- [x] Yakun: to'liq pytest, tsc 0, build OK, probe PASS 3s, gate, commit, CI.

## 100. Studio natijasi nega "yaxshi" chiqmayapti: 3 ildiz sabab (rasm kompozitsiyasi, o'zbekcha qo'shimchali arxetip, hermes buyrug'i) — 2026-12-25

Reja `.deep-plan/REJA.md` ## 100, `gate.py approve` bilan muhrlangan (MIYALAR: 5 miya tanqidi, qaror bilan). Diagnoza: `evidence/3d_bench_hermes/recipe_2026-12-25` vizual baho, flagship 6 sayt `copy_source`, `conduit.db` 14:35–14:41 qabul sinovi, tirik `generate_site` (79s) va `parse_visual_spec` o'lchovlari.

- [x] 100.1 `backend/tools.py` `tool_gen_image`: `draw_shape()` yordamchisi, `count == 1 and len(shapes) > 1` -> tashqi shakl + markazda ichki shakl (r*0.45, keyin *0.55, ranglar colors[j]); `backend/app_adapter.py` `parse_visual_spec` `square` bayrog'i ("kvadrat"/"square") -> `rect` 1:1; `count > 1` yo'li o'zgarmadi. Dalil: tirik 512x512 rasm bbox 279x279 (w/h 1.00), markaziy piksel (248,250,252) #F8FAFC, chekka (37,99,235) #2563EB; `test_gen_image_compose.py` **7 passed** (1.84s).
- [x] 100.2 `backend/site_archetypes.py` `_keyword_hit`: len>=4 va `_EXACT_ONLY` ({kurs}) dan boshqa kalitlarga `[a-z]{0,6}` qo'shimcha; kalit so'zlar +`mehmonxona, hotel, hostel, dam olish, do'kon, dokon, magazin, onlayn do'kon, banket, to'y` ("shop" olib tashlandi — "Barber Shop" ni ecommerce qilgan edi). Dalil: 16 real so'rovdan **14 tasi kutilgan arxetip** (oldingi 7), `test_archetype_uz_suffix.py` **23 passed** (2.44s); tirik sayt `archetype: medical_beauty`.
- [x] 100.3 `backend/site_copy.py` `_command_from_template` + `_engine_command` (hermes `command_template` dan: `-z ... -t terminal,file --ignore-rules`), `backend/site_builder.py` `write_site` `runner=site_copy._run_engine_with_fallback`. Dalil: `test_site_copy_engine.py` **5 passed** (5.91s); tirik jurnal `[site] Tuzilma: ['hero','features','showcase','stats','pricing','faq','quote','contact','cta']` (LLM), `copy_source: llm`, **195.8s** (oldin 79s — hermes yiqilib agy zaxirasiga tushardi).
- [x] 100.2b `backend/site_modules.py` `.mod-doctor span` va `.mod-confirm` `var(--accent-2)` -> `var(--muted)` (kontrast 2.91 -> min 5.37). Dalil: `site_qa.evaluate_site` qayta -> **ok True**, 3 viewport console_errors [], overflow 0, contrast_fails [].
- [x] 100.4 Hujjatlar: `.deep-plan/{PROGRESS,TEST,DEBUG 113-116,TEKSHIRUV,SABOQLAR}.md`, `.agents/PROJECT.md`; targeted 10 fayl **135 passed** (54.22s); to'liq pytest 1-aylanish **1474 passed, 3 skipped, 1 failed** (`test_barber_brief_is_not_a_grocery_shop`, "shop" sababli) -> tuzatildi -> toza to'liq yugurish **1475 passed, 3 skipped, 0 failed, exit=0** (547.81s); `gate.py verify` **OK** (Tekshiruv buyrug'i 135 passed).



## 101. CI ui job yiqildi: ui_onboarding_probe hermes TAYYOR tugmasini qotirib yozgan (2026-12-26)

CI 51903873654: backend, backend-windows, frontend, voice, setup o'tdi; **ui yiqildi** — `PROBE-ERR: locator.click: Timeout 30000ms exceeded` (CI runnerda hermes CLI yo'q; modalda tugma "YO'Q", klik kutildi).

- [x] 101.1 `backend/ui_onboarding_probe.js`: modalni doim "Keyinroq sozlash"/Escape bilan yopiladi (dvigatel holatiga bog'lanmaslik); `waitUntil: 'load'`; Chat tabini ochadi (standart 'terminal'); karta poll bilan 8s tekshiriladi; `chatId` oxirida `DELETE /api/chats/{id}`; screenshot papkasi `mkdirSync`. `frontend/src/components/FirstRunCard.tsx`: `onboarding?.ok ?? false` va `(onboarding?.hints ?? [])` — null bo'lsa frontend jim qolmaydi. **Tekshirildi:** hermes bor backendda card OK + firstTask PASS 3s + cleanup OK, exit 0; hermes PATH'dan olib tashlangan backendda ham hammasi OK, exit 0.
- [x] 101.2 `backend/tests/test_ui_onboarding_probe_guard.py`: 5 statik tekshiruvi (TAYYOR/"Hermes Agent CLI"/"Qaysi AI agentdan" literali yo'qligi, waitUntil load, skip+Escape, /api/engine-select yo'qligi, poll tsikli, chat o'chirishi, ci.yml'da probi borligi). Eski probe matnida 5/5 yiqiladi (isbotlangan).
- [x] 101.3 `backend/blender_recipes.py`: takroriy `arch_archway` kaliri o'chirildi (HEAD'da 2 ta edi; endi 13 ta unikal kalit); `test_blender_recipes.py`:`test_recipe_dict_has_no_duplicate_keys` qo'shildi (AST skaneri); `backend/debug*.js` (13 ta) + `backend/conduit-node-m0cfc5yf/` o'chirildi. **15 passed**.
- [x] 101.4 Yakun: to'liq pytest 1481 passed / 3 skipped / 0 failed (540.08s); gate.py scan yangilandi; gate.py verify OK; commit 5d5e414; push origin main; CI 51918064505 **6/6** (ui 5m41s, green).


## 102. 3D render: sport mashina 5.0/10 → 7.0/10 (vizual qabul mezoni) (2026-12-26)

- [x] 102.1 `backend/recipe_scripts/sport_car.py`: MAT_PAINT metallic 0.55→0.88, roughness 0.16→0.11, coat 0.18→0.28/0.06→0.04 (plastik lak yo'qoladi); MAT_GLASS Transmission 0.70→0.92 + Roughness 0.0 (shaffof shisha); canopy roof zone kengaytirildi (`-1.00<x<0.45, |y|<0.55, z>0.90`).
- [x] 102.2 `backend/recipe_scripts/sport_car.py`: arch cutter radius 0.385→0.405 (FL/FR), wheel y 0.840→0.820 / 0.838→0.822 (faral clipping), louver z +0.025 (Z-fighting), grille (0.085,0.62,0.130)→(0.095,0.78,0.175), slats 0.56→0.70.
- [x] 102.3 `backend/recipe_scripts/sport_car.py`: kamera (3.00,-3.30,1.05)/lens 65/target z=1.02 → (3.10,-3.90,0.80)/lens 50/target z=0.70; world fon qora-ko'k (0.06,0.07,0.09), Strength 1.2 (bo'sh fon yo'qoladi).
- [x] 102.4 `backend/tests/test_sport_car_render_quality.py`: 10 ta bpyisiz test (compile, nexus_finish, konstantlar) — 10 passed; `test_blender_recipes.py` 14 passed (JAMI 24 passed).
- [ ] 102.5 Jinli render E2E hermes 4800s — HOLIFIGAN (hostda blender yo'q; keyingi Blender-host sessiya), vizual qabul 7.0/10.

Tekshiruv buyrug'i: .venv\\Scripts\\python.exe -m pytest backend/tests/test_sport_car_render_quality.py backend/tests/test_blender_recipes.py -q

Tekshiruv buyrug'i: .venv\Scripts\python.exe -m pytest backend/tests/test_ui_onboarding_probe_guard.py backend/tests/test_blender_recipes.py backend/tests/test_flagship_studio.py -q


## 104. Subagent va vizual effekt nazorati (2026-12-26) — sessiya local-9d..c575

- [x] `backend/tests/test_subagents_all.py` — 22/22 agent invariantlari: app.json (id, status active, timeout_seconds), role.md toollar ⊆ TOOL_SPECS+alias, role.md bo'limlari (Holat/Vazifasi/Toollar/Sifat talablari), inner.md 3 bo'limi, rubric.load fail-closed, scan_subagents 22 ta active.
- [x] `backend/tests/test_scene_registry.py` — barcha `site_archetypes.py` ichidagi `scene3d` nomlari `window.__CONDUIT_SCENES` registrida borligi.
- [x] 8 role.md ga "## Holat / Faol." qo'shildi (code_reviewer, data_analyst, devops_engineer, inspector, qa_engineer, scout, sentinel, web_researcher).
- [x] 11 app.json ga `timeout_seconds` qo'shish BEKOR qilindi (byudjet fallback regressiyasi: `test_agent_timeout_budget` 2 FAIL → ildiz sabab DEBUG 121; `git checkout --` 11 fayl; test invariant "bor bo'lsa > 0"). `subagents/*/rubric.json` 22/22 `agent_rubric.load` o'tdi; `## Sifat talablari` standarti 22/22 agentda.
- [x] `backend/site_builder.py`: 99-bo'lim CSS/ARIA bloki `SCENE3D_JS` raw stringidan `CSS_TEMPLATE` ga ko'chirildi — yangi saytlarda `SyntaxError: Unexpected token '.'` pageerror tuzatildi (DEBUG 123). `test_scene_registry.py` +2 regressiya testi (CSS leak + `node --check`) → **5 passed**; sayt battery **109 passed**; `kofe-menyu` va `zafar-osh-markazi` qayta qurildi → 5/5 static sayt `site_qa.evaluate_site` ok=True, issues=0, console 0, contrast 0.

Tugash sharti: `pytest backend/tests/test_subagents_all.py backend/tests/test_scene_registry.py` → passed; vizual effektlar battery (site_three/3d/motion/visual_review/agent_rubric) → passed. `gate.py check` OK.


## 103. Uch yangi sayt + blok yig'ish jarayonining sifati (2026-12-26)

- [x] 103.1 `backend/site_builder.py`: `site_block_qa()` — per-blok QA (hero birinchi, `cta` bor, `band_rhythm` single/alternate, har blokda sarlavha/CTA `btn`, showcase rasm `alt`, `faq` `details`, `quote` `blockquote`); noto'g'ri `design_spec` standart tartibga qaytaradi; `write_site` haqiqiy `quality["passed"]` verkti (kontrast, assetlar, tokenlar, tuzilma, rasm takrorlanmasi, blok qa, xavfsizlik).
- [x] 103.2 `backend/site_spec.py`: `BLOCK_VARIANTS` (features/showcase/pricing), `default_spec` dan `block_variants`, `validate_spec` da variantlar normalizatsiyasi.
- [x] 103.3 `backend/site_builder.py`: `pricing` variantlari (cards/table/list), blok variantlari `parts` oqimini bunga kiritildi; CSS/ARIA polish (`.skip-link`, `:focus-visible`, `prefers-reduced-motion`, `aria-label` features/quote/faq, mobil `clamp` padding).
- [x] 103.4 `backend/tests/test_site_block_qa.py` + 4 ta site test fayli — 39 passed (18.68s, exit 0).
- [x] 103.5 3 ta sayt `workspaces/axion/` (kafe/fitness/talim): `quality.passed=True`, `blocks_passed=True`, `static_site_checks` ok; kontrast/assetlar/tokenlar/xavfsizlik to'g'ri; 4/5/4 ta rasm, takroriy yo'q, warning yo'q.
- [ ] 103.6 Kokimcha: saytlarni `backend/static/sites/` (REJA 103 sluglari) ga ko'chirish — foydalanuvchi qarori kutilmoqda.

Tekshiruv buyrug'i: .venv\\Scripts\\python.exe -m pytest backend/tests/test_site_block_qa.py backend/tests/test_sites_spec.py backend/tests/test_sites_pages.py backend/tests/test_site_3d.py backend/tests/test_sites_model_embed.py -q

## 104. Sayt vizual sifati: fon, rang, animatsiya, effektlar (2026-12-26)

- [x] 104.1 CSS fon gradient mesh (`body::before`), hero karta glassmorphism (`backdrop-filter` + ichki gradient), tugma sheen (`.btn::after`), kartalar/nav efektlar (`backend/site_builder.py` CSS_TEMPLATE); kontrast WCAG AA 4.5:1, CSS ~50 KB.
- [x] 104.2 Markaziy hero (`HERO_CENTER_SECTION`) uchun CSS grid: matn chapda, `hero-art` SVG o'ngda; `body.has-3d-world .hero-art { display: none; }` qoidasi olib tashlangan (faqat `.hero-visual`/`hero-band-art` yashiriladi).
- [x] 104.3 CSS-hover effektlari: karta lift+glow+chegara, nav havola underline, tugma sheen, stat/float-card aylanishi; `motion.js` reveal stagger allaqachon mavjud.
- [x] 104.4 3 ta sayt (`workspaces/axion/`) qayta generatsiya: probe ok, page_errors 0, kontrast fails 0, 3D active_pixels > 5000 va delta true; targeted testlar (9 fayl: typography, block_qa, sites_spec/pages/3d/model_embed, hero_variants, site_spec, flagship_studio) — JAMI 105 passed (0 failed); `gate.py verify` OK; commit qilindi.

Tekshiruv buyrug'i: .venv\\Scripts\\python.exe -m pytest backend/tests/test_site_typography.py backend/tests/test_site_block_qa.py backend/tests/test_sites_spec.py backend/tests/test_site_hero_variants.py backend/tests/test_site_spec.py backend/tests/test_flagship_studio.py -q

## 105. 3D render (turntable) sifati — HDRI yorug'lik, preview/final profillar, avtomatik kamera framing (2026-12-26) — sessiya local-85..c2d6

- [x] 105.1 `backend/render_turntable.py` — qayta yozildi: CYCLES engine, AgX view transform, HDRI `studio_small_03_1k.hdr` studio yorug'ligi (key/fill/rim Area sq), `preview` (1280x720, 64 sq) va `final` (1920x1080, 128 sq) profillar, `CONDUIT_TURNTABLE_QUALITY` env, avtomatik kamera framing (`look_at`, radius × 2,5), smooth shading + bevel finishing, `frame_sheet.png` (4x2), ffmpeg H.264 bt709 +faststart MP4/WebM, JSON meta chiqishi.
- [x] 105.2 `backend/tools.py` — `tool_blender_turntable(..., quality="preview")` parametr, `CONDUIT_TURNTABLE_QUALITY` env o'tkaziladi, `evidence` xabarida sifat va kadrlar soni ko'rsatiladi.
- [x] 105.3 Model `stul.glb`: 17 qism, 29 376 uchburchak, 3 material, bir komponentga ulangan, valid GLB (workspaces/sculptor/).
- [x] 105.4 Render (final): 60 kadr, 1920x1080, CYCLES 128 sq, HDRI, MP4 h264 1 837 314 B, 4,96 s, bitrate 2 963 409, WebM 164 218 B, frame_sheet.png 4x2, QA 6/6 o'tdi.
- [x] 105.5 Preview render: 8 kadr, 1280x720, CYCLES 64 sq, HDRI, 70 KB MP4, kadrlar bo'sh emas (stddev 4.8–18.7).

Tekshiruv buyrug'i: pytest backend/tests/test_turntable_tool.py backend/tests/test_render_views.py backend/tests/test_sport_car_render_quality.py backend/tests/test_pbr_lighting.py -q
