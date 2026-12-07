# REJA — yagona dalil darvozasi, dalilni saqlash, test izolyatsiyasi

## DEEPX (tahlil, kod emas)

Faktlar: `task_c444c18b` DB da PASS, evidence "201808 bytes, 60 meshes"; fayl root da yo'q, lekin `history/20261201-204231_task_2462744b/humanoid_robot.glb` da **bor** va o'lchov 201808 B / 60 mesh / 5232 triangle / 4240 vertex / 5 material bilan aynan mos; fayl vaqti 20:12:23 (vazifa 20:11:24 da boshlangan), keyingi vazifa 20:42:31 da uni arxivlagan. `render_snapshot.png` esa testlar tomonidan 10:18 va 23:35 da ustiga yozilgan (1 174 909 B, oddiy kub). PASS ni `cli_runner` dan tashqari `brain`, `kernel`, `scout_executor`, `inspector_executor`, `main` ham yozadi. Farazlar: (1) agent raqamlarni to'qib yozgan — **rad etildi**: GLB bor va sonlar mos. (2) dalil keyingi vazifa arxivi va test yozuvi tufayli yo'qolgan — tasdiqlandi. (3) arxivlash o'chirib yuborgan — qisman: ko'chirgan, o'chirmagan, lekin dalil topilmaydigan joyga tushgan. (4) `check_goal` matnni ma'qullagan — chaqirilmagan, lekin dizayn zaifligi. Tanlangan yechim: barcha PASS yozuvlari o'tadigan bitta server darvozasi va har vazifa uchun o'chirilmaydigan `evidence/<task_id>/` nusxasi. Ishonch: yuqori.

## 1. Yagona `EvidenceGate` va markaziy `finalize_task`

Nima qilinadi va qaysi fayllar: yangi `backend/evidence_gate.py` (bitta manba: `validate_render_image`, `inspect_model_file`, `tool_check_goal` ustiga quriladi, ikkinchi mustaqil hukm yaratmaydi); `backend/database.py` yoki gate ichida `finalize_task(task_id, claim, evidence, goal, workspace)`; `cli_runner.py` (2 PASS yo'li), `engine/brain.py`, `engine/kernel.py`, `scout_executor.py`, `inspector_executor.py`, `main.py` dagi yakuniy PASS yozuvlari shu funksiyadan o'tadi; kichik `backend/scripts/audit_evidence.py` eski soxta PASS larni o'chirmasdan hisobot qiladi.

Tugash sharti: agent "60 mesh, 201808 bayt GLB" deb yozsa-yu, fayl yo'q bo'lsa status FAIL va evidence "dalil yo'q: GLB topilmadi"; haqiqiy yangi PNG va GLB bo'lsa PASS va sonlar diskdan hisoblanadi; tasdiqlangan PNG/GLB **va** ularning strukturaviy hisoboti `workspaces/<agent>/evidence/<task_id>/` ga nusxalanadi, DB dagi evidence shu yo'llarga ishora qiladi; `NEEDS_INSPECTION` PASS hisoblanmaydi; eski `task_c444c18b` hisobotda "dalil keyingi vazifa arxivida, render test ustiga yozilgan" deb ko'rsatiladi.

Eng sodda variant: mavjud `validate_render_image`/`inspect_model_file`/`tool_check_goal` ni bitta funksiyaga bog'lash, tasdiqlangan fayllarni `copy2` bilan task papkasiga joylash va har yakuniy yozuv oldida uni chaqirish.

## 2. Vaqt, hash va xavfsiz yo'l nazorati

Nima qilinadi va qaysi fayllar: `backend/evidence_gate.py` da vazifa boshida yaratilgan marker fayl bilan `st_mtime_ns` solishtirish (ISO vaqt/soat farqiga bog'liq emas), fayl sha256 va test-fixture hash lari ro'yxati; `backend/workspace_manager.py`, `backend/app_adapter.py`, `backend/tools.py` da `agent_id`, `task_id`, `output_filename` va evidence yo'llari uchun `^[A-Za-z0-9_-]{1,64}$` whitelist, `resolve_safe_path`, symlink rad etish; `inspect_model_file` da GLB magic va `json_len <= 1MB`, `validate_render_image` da `Image.MAX_IMAGE_PIXELS` va o'lcham chegarasi.

Tugash sharti: eski kub renderi, klonlangan hash, `..` bilan yo'l, symlink va 1MB dan katta GLB JSON rad etiladi; `history/` ichidagi fayl joriy vazifa dalili sifatida qabul qilinmaydi; haqiqiy artefakt qabul qilinadi; xato xabarida qaysi nazorat ishlamagani yoziladi.

Eng sodda variant: allaqachon bor `validate_render_image` va `inspect_model_file` ga chegaralar qo'shish; yangi kutubxona kerak emas.

## 3. Testlarni ishchi papka va ishchi DB dan ajratish

Nima qilinadi va qaysi fayllar: `backend/tests/conftest.py` ga bitta `isolated_runtime` autouse fixture; unda `app_adapter.WORKSPACES_ROOT`, `workspace_manager.WORKSPACES_ROOT`, `STATIC_SCREENSHOTS`, `CONDUIT_DB_PATH` (`database.DB_PATH`), `user_memory.DB_PATH`, `live_backend` uchun `tmp_path`, `artifacts.py`/`pipeline.py` yo'llari va `CONDUIT_TASK_STARTED_AT` almashtiriladi; `restore_generated_data_files` o'rniga kuzatiladigan fayllarga yozishni taqiqlovchi nazorat qo'yiladi (sessiya boshidagi nusxa bilan jim qaytarish yo'q).

Tugash sharti: to'liq test yugurganidan keyin `workspaces/sculptor/render_snapshot.png`, `generate_model.py`, `evidence/<task_id>/` va `backend/conduit.db` ning mtime/hash i o'zgarmaydi; resurs jadvali test uchun ham ishchi DB ga emas, vaqtinchalik DB ga yoziladi; testlar yashil.

Eng sodda variant: barcha global yo'llarni bitta fixture da almashtirish; ishlab chiqarish kodi faqat zarur joylarda o'zgaradi.

## 4. Arxivlash va universal mavzu qoidasi

Nima qilinadi va qaysi fayllar: `backend/workspace_manager.py::archive_generated_artifacts` da noyob `uuid` nom, `copy2` + hash tasdiqlagandan keyin o'chirish, ko'chirilganlar soni/manzili vazifa logiga va foydalanuvchi xabariga yoziladi; arxivlash `evidence/` papkasiga tegmaydi, darvozani zaiflashtirmaydi va o'chirilmaydi; `subagents/sculptor/role.md` da yangi vazifa faqat hozirgi prompt mavzusidan kelishi, eski skript va `history/` o'qilmasligi qoidasi saqlanadi; `cli_runner.py` da ketma-ket vazifalar izolyatsiyasi.

Tugash sharti: ketma-ket ikki vazifada 2-vazifa 1-vazifa fayllarini ko'rmaydi, lekin ularning `evidence/<task_id>/` nusxasi o'chmaydi; arxivlash xabari "ko'chirildi, o'chirilmadi" deb ko'rinadi; hayvon/uy/transport/robot mavzulari uchun bir xil verifikator yo'li ishlaydi.

Eng sodda variant: arxivlashga noyob nom va hisobot qo'shish; yangi arxitektura kiritilmaydi.

## 5. Tuzatishdan oldin fail qiladigan testlar va to'liq tekshiruv

Nima qilinadi va qaysi fayllar: yangi `backend/tests/test_evidence_gate.py`, `backend/tests/test_test_isolation.py`; `test_agent_universality.py` va `test_faza4_adapters_and_sculptor.py` ga qo'shimchalar; `.deep-plan/DEBUG.md` (5 maydonli xato yozuvlari), `.deep-plan/TEST.md` (7 bo'lim, haqiqiy chiqish), `gate.py scan` va `gate.py verify`; backend to'liq testlari (hozir **52 modul**, o'lchov 329.7s), voice, frontend lint/tsc/build, real 3D E2E.

Tugash sharti: tuzatishsiz kamida 3 yangi test YIQILADI (soxta GLB, eski PNG, PASS yozgan boshqa modullar), tuzatishdan keyin hammasi o'tadi; VERDICT PASS + fayl yo'q -> DB FAIL; eski kub/history fayli yangi vazifaga o'tmaydi; `triangles=0` -> FAIL; `brain`/`kernel`/`scout` yo'li ham darvozadan o'tadi; E2E da PNG va GLB `evidence/<task_id>/` ichida va DB bilan mos; 52 modul + voice 68 + frontend qayta o'tadi; `gate.py verify` OK; tekshirilmaganlar "tekshirilmadi" deb yoziladi.

Eng sodda variant: Blender siz kichik sun'iy PNG/GLB fixture lar bilan unit testlar; sekin E2E oxirida bir marta; hujjatlar haqiqiy chiqish bilan to'ldiriladi.

## 6. Qo'shimcha sifat: frontend lint va audit CLI

Nima qilinadi va qaysi fayllar: `frontend/src/components/Window5Workspace.tsx` dagi klon ro'yxati effekti `AbortController` bilan bekor qilinadigan qilib tuzatiladi; `backend/scripts/audit_evidence.py` standart qisqa xulosa, `--all`, `--json`, `--strict` rejimlarini oladi; `backend/tests/test_evidence_gate.py` ga audit tasnifi testi qo'shiladi; `.deep-plan/TEST.md`, `.deep-plan/PROGRESS.md`, `.agents/time-log.md` yangilanadi.

Tugash sharti: `npm run lint` 0 ogohlantirish, `npx tsc --noEmit` exit 0, `npm run build` 4/4 static; audit standart rejimda 109 PASS / 2 tasdiqlangan / 107 eski deb qisqa hisobot beradi, `--strict` eski yozuvda exit 1 qiladi; backend 54/54 yashil; `gate.py verify` OK.

Eng sodda variant: effekt ichida `fetch` ni bekor qilish; audit uchun `argparse` va mavjud `summarize` funksiyasi; bitta regressiya testi.

## 7. Figma tokenisiz lokal dizayn studiyasi

Nima qilinadi va qaysi fayllar: `backend/tools.py` da `tool_figma_local_spec` real ko'p ekranli SVG/JSON/HTML/PNG dizayn yaratadi (login, dashboard, landing, mobil, do'kon), `_figma_render_preview` Playwright bilan PNG oladi; `backend/engine/cli_runner.py` da `inst_figma` va `designer` token/API urinishisiz `mode="local"` ishlatadi, preview'ni `static/screenshots` ga nusxalaydi, previewsiz PASS bermaydi; `backend/evidence_gate.py` inst_figma/designer uchun haqiqiy yangi screenshot talab qiladi; `subagents/inst_figma/*`, `subagents/designer/*` va `.agents/agents/conduit_*.md` lokal SVG oqimiga moslanadi; testlar va `conduit demo figma` yangilanadi.

Tugash sharti: `FIGMA_TOKEN` yo'q holda login va dashboard uchun kamida 2 frame, 5+ semantik element, 1+ SVG, JSON spec, HTML va >10 KB PNG preview yaratiladi; `synced:false` ochiq yoziladi; preview haqiqiy layout bo'ladi (matn kartasi emas); inst_figma va designer E2E PASS bo'lib, `evidence/<task_id>/render.png` mavjud; rang talabi (masalan yashil aksent) saqlanadi; backend 54/54, lint/tsc/build, `gate.py verify` OK.

Eng sodda variant: mavjud `tool_figma_local_spec` ni SVG renderer + Playwright preview bilan kengaytirish; yangi Figma SDK yoki token talab qilmaydi.

## 8. Barcha subagentlar uchun artefakt darvozasi va sifat

Nima qilinadi va qaysi fayllar: `backend/evidence_gate.py` ga agent turiga qarab artefakt qoidalari qo'shiladi — painter uchun haqiqiy rasm, animator uchun GIF/MP4, editor uchun MP4, notion/slack uchun md+json, sentinel uchun `security_scan` hisoboti, inspector uchun screenshot+hisobot, voice uchun WAV, superagent uchun hisobot; har biri `evidence/<task_id>/` ga hash bilan nusxalanadi va matn-only PASS rad etiladi. `backend/tools.py` da `tool_gen_image` tekstura/pattern so'rovlarida kub o'rniga real protsedurali pattern chizadi, `tool_anim_render` bo'sh keyframe'da tushunarli xato beradi, `tool_notion_draft`/`tool_slack_draft` bo'sh va shablon matnni rad etadi; `subagents/{animator,painter,notion,slack,inspector,sentinel,editor}/role.md` va `inner/doer.md` real artefakt talabiga moslanadi.

Tugash sharti: matn-only PASS hech bir agentda o'tmaydi; painter "tekstura pattern" so'rovida 256+ o'lchamli, 16+ rangli real pattern beradi (kub emas); animator bo'sh keyframe bilan PASS olmaydi; notion/slack bo'sh shablonni qaytarmaydi; sentinel hisoboti, editor MP4 metrikasi va inspector screenshoti evidence papkasida hash bilan turadi; har bir agent uchun kamida bitta E2E yoki unit regressiya testi bor; backend 54/54, voice 68, frontend lint/tsc/build, `gate.py verify` OK.

Eng sodda variant: mavjud `finalize_task` ga agent→artefakt jadvalini qo'shish, mavjud `validate_render_image` va fayl kengaytmalaridan foydalanish; yangi API yoki model talab qilinmaydi.

TASDIQ: HA

## 9. Haqiqiy sifat: vazifa izolyatsiyasi, mashina o'qiy oladigan natija, chidamli ijro

DEEPX (o'lchangan faktlar, 2026-12-06): DB da 646 vazifa — 531 BLOCKED, 101 PASS, 10 FAIL, 4 NEEDS_INSPECTION. BLOCKED larning hammasida `checker_output` NULL, ya'ni ular checkerga yetib bormagan; bittasining sababi "Server qayta ishga tushdi, jarayon uzildi." (`database.reconcile_orphaned_tasks`, `backend/database.py:1424`, chaqiruv `backend/main.py:117`). Checker alohida LLM emas: yakuniy hukm `evidence_gate.finalize_task` + `tools.check_goal` dan chiqadi (`backend/engine/cli_runner.py:1286-1295`), "PASS: dalil mustaqil tekshirildi" — gate ning o'z xulosasi, ichida fayl/hajm/hash bor (`backend/evidence_gate.py:623-638`). Haqiqiy bo'shliq: (1) dalil vazifaga bog'lanmagan — `workspaces/<agent>/` bitta, parallel ikki vazifa bir xil fayl nomiga yozadi, gate faqat `st_mtime_ns` ni solishtiradi (`backend/workspace_manager.py:35-66`, `backend/evidence_gate.py:413`); (2) promptda tool sintaksisi va chiqish shartnomasi yo'q, hukm faqat `VERDICT:` regex (`backend/engine/cli_runner.py:1104-1133,1275`); (3) `timeout_seconds` hech qayerda o'qilmaydi — heartbeat 120-180s (`cli_runner.py:815-819`), config 600-900s (`config/engine.json`), 425-468s lik sculptor/inspector shu sabab uziladi; (4) engine tanlovi global — `TaskCreateRequest` da engine yo'q (`backend/main.py:188-191`), shu sabab "agy topilmadi" bloklari; (5) CAPTCHA butun vazifani BLOCKED qiladi (`backend/scout_executor.py:253-268`). Avvalgi reja (1-8) dalil darvozasini qurdi, lekin bu besh bo'shliq ochiq qoldi.

### 9.1 Vazifa darajasidagi izolyatsiya (S) — birinchi
Nima qilinadi va qaysi fayllar: `backend/workspace_manager.py` da `get_task_workspace(agent_id, task_id)` (`workspaces/<agent>/<task_id>/`) qo'shiladi; agent rejimida yozish/o'qish shu papkadan; `resolve_safe_path` va `write_agent_file` task_id ni qabul qiladi; `backend/engine/cli_runner.py` task_id ni uzatadi; `backend/evidence_gate.py` dalilni faqat joriy `<agent>/<task_id>/` ichidan qabul qiladi (`history/` va boshqa vazifa papkasi rad); eski vazifalar uchun faqat o'qish uchun legacy yo'l qoldiriladi.
Tugash sharti: bir agentning ikki parallel vazifasi bir xil `render.png` yozsa, ikkinchisi birinchisining faylini dalil qilib PASS olmaydi; `..` va symlink rad etiladi; mavjud 432 test yashil.
Tegishli test: yangi `backend/tests/test_task_isolation.py` — ikki task papkasi, cross-task artefakt → NEEDS_INSPECTION; `resolve_safe_path` traversal → SecurityViolation.
Eng sodda variant: mavjud `get_agent_workspace` ga task_id qo'shish va `finalize_task` da `startswith(task_dir)` tekshiruvi.

### 9.2 Tool kontrakti va mashina o'qiy oladigan hukm (M)
Nima qilinadi va qaysi fayllar: prompt yig'uvchi `backend/engine/cli_runner.py:1062-1133` tool ro'yxatini `backend/tools.py` registridan generatsiya qiladi (nom + aniq chaqiruv sintaksisi + chiqish misoli), har agentga faqat o'z toollari; yakuniy javob qat'iy JSON: `{"verdict":"PASS|FAIL","criteria":[{"name","ok","evidence"}],"artifacts":[{"path","sha256"}]}`; JSON parse bo'lmasa yoki mezon yo'q bo'lsa — `NEEDS_INSPECTION`, PASS emas; `subagents/<id>/rubric.json` (mashina o'qiydigan mezonlar, .md emas) qo'shiladi va `evidence_gate` shu mezonlarni artefakt bilan solishtiradi. `inst_*` (LLM'siz) yo'l o'zgarmaydi — ularda mezon tool chiqishidan olinadi.
Tugash sharti: mezon yo'q/parse xato → NEEDS_INSPECTION; barcha mezon `ok` + artefakt hash mos → PASS; mavjud `report.json` formati saqlanadi.
Tegishli test: `backend/tests/test_checker_rubric.py` (rubrikasiz → NEEDS_INSPECTION; bitta mezon FAIL → NEEDS_INSPECTION; to'liq → PASS), `test_agent_universality.py` yangilanadi.
Eng sodda variant: mavjud `validate_evidence_against_goal` ustiga JSON sxema qo'shish; yangi model/LLM yo'q.

### 9.3 Chidamli ijro: checkpoint, haqiqiy timeout, degradatsiya (M/L)
Nima qilinadi va qaysi fayllar: `backend/database.py` ga `task_checkpoints` jadvali (task_id, stage, payload, created_at) va startupda `reconcile_orphaned_tasks` BLOCKED o'rniga `INTERRUPTED` yozadi; `backend/engine/cli_runner.py` har bosqichdan keyin checkpoint yozadi va davom etishda tugagan bosqichni qayta bajarmaydi; `timeout_seconds` `config/engine.json` dan o'qilib subprocess'ga uzatiladi; byudjet 0/yo'q bo'lsa vazifa bloklanmaydi, ogohlantirish bilan davom etadi; CAPTCHA/login → qisman matn + NEEDS_INSPECTION; `INTERRUPTED` `frontend/src/components/Window5Workspace.tsx:72`, `AgentsCatalog.tsx:149`, `conduit.py:221`, `main.py:1657`, `database.py:1491` da qo'llanadi.
Tugash sharti: server vazifa o'rtasida o'chib yonsa, qayta ishga tushganda vazifa `INTERRUPTED` bo'lib ko'rinadi va tugagan bosqichdan davom etadi (stub bilan o'lchanadi); 468s lik ish 900s limitda tugaydi; CAPTCHA vazifasi matn bilan NEEDS_INSPECTION beradi.
Tegishli test: `backend/tests/test_task_durability.py` (DB + stub, real uvicorn/sleep yo'q).
Eng sodda variant: mavjud `heart.CHECKPOINTS` ni DB'ga yozish; resume faqat checkpoint bosqichidan.

### 9.4 Vazifa uchun engine tanlovi (S)
Nima qilinadi va qaysi fayllar: `TaskCreateRequest` ga `engine: Optional[str]` (`backend/main.py:188-191`), `run_agent_loop(engine_key=...)` ga uzatish (`main.py:1193`); agent `app.json` dagi standart engine zaxira.
Tugash sharti: bitta agent ikki xil engine bilan ishga tushadi; "agy topilmadi" bloki qaytmasligi testda stub bilan isbotlanadi.
Tegishli test: `backend/tests/test_engine_selection.py`.
Eng sodda variant: mavjud engine registry'dan kalitni so'rovga qo'shish.

### 9.5 Soxta metrikalarni olib tashlash (S, integrity)
Nima qilinadi va qaysi fayllar: `backend/engine/kernel.py:123,152-154,193,236,902` dagi qattiq yozilgan ballar o'lchangan qiymat yoki `None`/`UNMEASURED` bilan almashtiriladi; UI (`frontend/src/components/Window2Browser.tsx:976-978`) "o'lchanmagan" ni ko'rsatadi; `backend/tests/test_deepx_and_sentinel.py:104-105` yangilanadi.
Tugash sharti: bir check FAIL qilinganda `security_score` < 100; metrika o'lchanmasa `UNMEASURED`; hech qayerda `100 if` yo'q.
Tegishli test: `backend/tests/test_no_fake_metrics.py`.
Eng sodda variant: mavjud audit natijasidan foiz hisoblash.

### 9.6 Hujjatlar: takror va eskirganini qisqartirish (S, oxirida)
Nima qilinadi va qaysi fayllar: loyihaning o'z `.md` soni (hozir 158; `node_modules`/`clones`/`workspaces` hisobga olinmaydi) mexanik tekshiruv bilan 100 dan oshmaydi; `research/` 19 fayli `docs/research/` ga ko'chiriladi (o'chirilmaydi); `.agents/agents/conduit_*.md` generator (`backend/native_subagents.py`) chiqishi ekani hujjatlashtiriladi va qo'lda nusxalar olib tashlanadi; README/ROADMAP/DECISIONS haqiqiy raqamlarga (17 agent, Python 3.14, Next 15.5.29, 432 test) sinxronlanadi; `.deep-plan/` va `.tasdiq` tegilmaydi.
Tugash sharti: `python backend/scripts/check_docs.py` o'z md sonini 100 dan kam ko'rsatadi va exit 0; ichki nisbiy havolalar uzilmagan; hech qanday dalil/tasdiq fayli o'chirilmagan.
Eng sodda variant: ko'chirish + generator hujjati; mazmunni qayta yozmaslik.
