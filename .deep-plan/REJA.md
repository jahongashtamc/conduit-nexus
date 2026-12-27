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

## 10. P0: ruxsat chegarasi, xavfsiz yo'l va halol dalil (2026-12-07)

### DEEPX (tahlil, kod emas)

Faktlar (HEAD `cddd467`, 2026-12-07 da qayta tekshirildi; 2026-12-06 auditining bir qismi eskirgan):
- `/ws/terminal` da Origin tekshiruvi **bor** (`_origin_is_allowed`, main.py:139-165); auditdagi "Origin yo'q" topilmasi `terminal` uchun eskirgan. `/ws/task` va `/ws/live` da esa Origin umuman tekshirilmaydi.
- Auth: `HTTPBearer|APIKeyHeader|OAuth2|Depends(` bo'yicha **0** moslik. `/api/adapter/blender` (main.py:377) authsiz ixtiyoriy Python'ni Blender'da bajaradi.
- `tools.py:529` `subprocess.Popen(..., shell=True)`; `engine/cli_runner.py:839` `create_subprocess_shell` fallback; `tools.py:331` URL `node -e` ichiga qochirilmasdan qo'yiladi. `tool_run_process` da `cwd`/`timeout`/`kill` yo'q.
- `memory_manager.get_block_path` (21-23) faqat `lower()` va `.md` olib tashlaydi -> traversal; `main.py:1504` research, `mcp_server.py:48`, `subagent_creator.py:23`, `app_adapter.run_isolated_script` (makedirs validatsiyadan oldin), `artifacts.safe_artifact_path` (faqat `abspath`) ham chegarasiz.
- Takroriy route **`GET /api/memory`** (main.py:559 va 584); 584 yetib bo'lmaydi. `GET/POST /api/memory/{name}` (589/594) - juftlik, dublikat emas (birinchi qoralamadagi fakt xato edi).
- `scout_executor` brauzer o'rniga PIL "hisobot kartasi" chizadi va uni `screenshot` kaliti bilan evidence'ga beradi (scout_executor.py:254-268); `inspector_executor.py:103` FAIL bo'lsa ham "100% to'liq qondirildi" yozadi.
- Frontend: App Router `frontend/src/app` (rejadagi `frontend/app` xato), 76 `fetch` chaqiruvi, `next.config.js` `/api` va `/ws` rewrite'lari. `next start` WS upgrade'ni proksilamaydi.

Farazlar (rad etuvchi dalil bilan):
1. **"Topilmalar eskirgan"** - qisman tasdiqlandi (Origin/terminal, sentinel ball, sintetik PASS yozish). Xulosa: har band qayta tekshirildi, yuqoridagi faktlar amaldagi kod.
2. **"Muammo faqat auth"** - **rad etildi**: traversal, shell ineksiyasi va soxta dalil auth qo'shilganda ham ishlaydi.
3. **"`shell=True` ni olib tashlash yetarli"** - **rad etildi**: `tool_run_process` tabiatan buyruq ijro etadi. Himoya - ruxsat chegarasi + `cwd=workspace` + timeout + kill; argument ro'yxati faqat tashqi CLI (`node`, `blender`) chaqiruvlarida.
4. **"Token agentni izolyatsiya qiladi"** - **rad etildi (Xavfsizlik miyasi)**: agentlar bir xil foydalanuvchi huquqida ishlaydi. Token - **CSRF/DNS-rebind chegarasi**, sandbox emas; buni README'da halol yozamiz.
5. **"Brauzerga token kerak"** - soddalashtirildi: Next proksi tokenni server tomonda qo'shadi, shuning uchun 76 `fetch` o'zgarmaydi; faqat WS uchun `/api/ws-ticket` orqali bir marta olinadi.

Tanlangan yechim: bitta `backend/security.py` + bitta pure-ASGI `SecurityMiddleware` (HTTP va WS ikkalasini qoplaydi, CORS'dan ichkarida) + `frontend/src/app/api/[...path]/route.ts` proksi. Ishonch: o'rta-yuqori.

### 10.1 `security.py`: yagona chegara
Nima qilinadi va qaysi fayllar: yangi `backend/security.py`:
- `safe_join(base, *parts)` - `os.path.realpath` + `os.path.commonpath`, boshqa disk `ValueError`, `:` va `\\?\`/`\\.\` rad; qaytgan yo'l bilan ochiladi.
- `host_allowed(host_header)` - qavsni hisobga olgan parse; `127.0.0.1|localhost|::1|testserver|testclient` istalgan portda; `CONDUIT_ALLOWED_HOSTS` qo'shimchasi.
- `origin_allowed(origin)` - default `http://127.0.0.1:3000|localhost:3000|127.0.0.1:8000|localhost:8000`, env bilan kengaytiriladi; `main._allowed_origins`/`_origin_is_allowed` shu yerga ko'chadi, `main` da alias qoladi (mavjud test buzilmasin).
- `load_token()` - import paytida emas, birinchi so'rovda; env `CONDUIT_API_TOKEN` ustuvor, aks holda `config/api_token` (yo'q bo'lsa `secrets.token_hex(32)` yoziladi, `.gitignore`ga qo'shiladi); `verify_token` bo'sh qiymatda **False** (fail-closed), `secrets.compare_digest`.
- `WS_AUTH_TIMEOUT` env (default 1.5 s).
Tugash sharti: `safe_join("memory", "../x")` va `safe_join("memory", "C:\\x")` -> `ValueError`; `verify_token("")` -> False; `host_allowed("[::1]:8000")`, `host_allowed("testserver")` -> True, `evil.test` -> False; `pytest backend/tests/test_security.py test_ws_origin_security.py` yashil.
Eng sodda variant: faqat `realpath`+`commonpath`, qo'shimcha kutubxonasiz.

### 10.2 HTTP+WS ruxsat chegarasi
Nima qilinadi va qaysi fayllar: `backend/security.py` da pure-ASGI `SecurityMiddleware` (BaseHTTPMiddleware emas - u WS'ni qoplamaydi):
- Barcha scope (http+websocket) uchun `Host` tekshiruvi; `evil.test` -> 400 / WS 1008.
- HTTP: `OPTIONS` va `/static/*`, `/api/health` chegaradan ozod; qolgan `/api/*` `X-Conduit-Token` talab qiladi; holat o'zgartiruvchi so'rovda `Origin` bor bo'lsa allowlist'da bo'lishi shart; `Sec-Fetch-Site: cross-site` -> 403.
- `main.py` da middleware **CORS'dan oldin** qo'shiladi (CORS tashqi qatlam bo'lib 401/400 da ham sarlavha beradi). `/ws/task` va `/ws/live`: `accept()` -> auth xabari (timeout) -> keyin `snapshot`/`init`; `/ws/terminal` mavjud Origin tekshiruvi saqlanadi.
- Frontend: `frontend/src/app/api/[...path]/route.ts` - token sarlavhasini qo'shadi, `Origin`ni o'zgartirmasdan uzatadi, javobni stream qiladi (`Range`/206, `content-encoding`/`content-length` olib tashlanadi, hop-by-hop sarlavhalar filtrlanadi); `next.config.js` dan faqat `/api` rewrite olib tashlanadi (`/ws`, `/static` qoladi); `package.json` `dev`/`start` `-H 127.0.0.1` (proksi tashqi tarmoqqa ochilmasin).
- WS token: `GET /api/ws-ticket` (proksi orqali, tokenli) tokenni qaytaradi; `page.tsx` (`/ws/live`) va `Window1Terminal.tsx` (`/ws/terminal`) birinchi xabar sifatida yuboradi, chiqish kadrlari ACK'gacha buferda; `1008` sababi UI'da ko'rsatiladi, backoff faqat auth muvaffaqiyatidan keyin reset.
- `conduit.py:_request` tokenni env/fayldan o'qib `X-Conduit-Token` qo'shadi (CLI 401 bo'lmasin).
Tugash sharti: tokensiz `POST /api/tasks` -> 401 (CORS sarlavhasi bilan); `Origin: http://evil.test` -> 403; `Host: evil.test` -> 400; WS tokensiz 1.5 s ichida 1008, token bilan `snapshot` keladi; brauzerda vazifa yaratish + terminal + live ishlaydi; `conduit list` ishlaydi.
Eng sodda variant: proksi + bitta middleware; frontend komponentlariga tegmaslik (faqat 2 WS joyi).

### 10.3 Xavfli ijro nuqtalari
Nima qilinadi va qaysi fayllar: `/api/adapter/blender` va `run_isolated_script` 10.2 tokeni bilan yopiladi; `agent_id`/`subagent` `^[A-Za-z0-9_-]{1,64}$` + `safe_join`, `makedirs` validatsiyadan **keyin**; `tools.py:331/415-433` `node -e` o'rniga vaqtinchalik `.js` fayl + argument ro'yxati (`json.dumps`), `cli_runner.py:839` shell fallback -> `create_subprocess_exec`; `tool_run_process` `cwd=workspace`, `timeout`, timeoutda `kill` + registry tozalash. `CONDUIT_API_TOKEN` bolalar env'idan olib tashlanadi.
Tugash sharti: ineksiya URL'i bilan skript yozilsa ham `require('child_process')` bajarilmaydi (test); `run_isolated_script("../../x")` `ValueError`; `tool_run_process("echo hi")` ishlaydi; timeoutdan keyin jarayon o'lik (test).
Eng sodda variant: URL'ni JSON bilan `.js` faylga; shell faqat `tool_run_process` da.

### 10.4 Yo'l chegarasi
Nima qilinadi va qaysi fayllar: `memory_manager` (`BLOCKS` allowlist + `safe_join`), `main.py` research, `mcp_server.get_subagent_role`, `subagent_creator`, `app_adapter.run_isolated_script`, `artifacts.safe_artifact_path` -> `safe_join`; takroriy yetib bo'lmaydigan `GET /api/memory` (584) olib tashlanadi, 559/563/567/574/589/594 semantikasi saqlanadi.
Tugash sharti: `%5C` bilan `GET /api/research/..%5C..%5Cconfig%5Ctokens` -> 400/404 **va fayl o'qilmagan**; `POST /api/memory/..%5Csecret` -> yozilmagan (`os.listdir(memory)` o'zgarmagan); `artifacts` symlink orqali tashqariga chiqmaydi; mavjud testlar yashil.
Eng sodda variant: bitta `safe_join`, chaqiruv joylarida almashtirish; `%2F` ni dalil qilib olmaslik (router 404 beradi).

### 10.5 Soxta dalilni yo'q qilish
Nima qilinadi va qaysi fayllar: `scout_executor` "hisobot kartasi"ni `screenshot` kaliti bilan bermaydi (`report_card`), evidence matni PASS da'vo qilmaydi va "skrinshot olinmadi" deb halol yozadi; `inspector_executor` evidence matni `verdict`dan hisoblanadi ("100% qondirildi" hardcode olib tashlanadi); `kernel` dagi `plan_score`/`e1_score` hardcoded qiymatlari tekshiriladi - real o'lchov yoki maydon olib tashlanadi; `test_no_fake_pass.py` ga xatti-harakat testlari (spy: PASS yozilmasligi).
Tugash sharti: brauzer yo'q scout -> gate `FAIL` va `report_card` skrinshot deb hisoblanmaydi; inspector doer FAIL berganda gate PASS yozmaydi (spy bilan); `pytest test_no_fake_pass.py test_evidence_gate.py` yashil.
Eng sodda variant: sintetik yo'lni olib tashlash + gate hukmiga tayanish.

### 10.6 Tekshiruv
Nima qilinadi va qaysi fayllar: yangi `backend/tests/test_security_gate.py`; `conftest.py` import'dan oldin `CONDUIT_API_TOKEN` va `CONDUIT_TESTING=1`; mavjud `TestClient(app)` chaqiruvlari `base_url="http://127.0.0.1:8000"` + token sarlavhasi (yoki conftest'dagi umumiy `client` fixture); `test_ws_origin_security` `main._origin_is_allowed` aliasi orqali ishlashda davom etadi; 9 ta WS testi auth-first tartibiga yangilanadi; meta-test: tokensiz `TestClient` 401 olishini tekshiradi (soxta yashilni ushlaydi).
Tugash sharti: to'liq `pytest` yashil (yangi pozitiv testlar bilan), `npx tsc --noEmit` exit 0, `npm run build` OK, `TEST.md` haqiqiy chiqish bilan.
Eng sodda variant: conftest'da bitta fixture, test fayllarini minimal tahrirlash.

### 10.7 Qayta ishga tushirish va E2E (ruxsat shart)
Nima qilinadi va qaysi fayllar: backend (pid ~25796) va Next (pid ~24616) hozir ishlab turadi, `reload=False`; o'zgarish kuchga kirishi uchun ikkalasini qayta ishga tushirish shart. Foydalanuvchi ruxsatidan keyin: backend `python main.py`, frontend `npm run dev` (127.0.0.1), keyin brauzerda vazifa yaratish, terminal, live; `gate.py scan`; `DEBUG.md`/`PROGRESS.md`/`README.md` yangilanadi; `gate.py verify`.
Tugash sharti: E2E dalili (API javobi + UI skrinshoti yoki qadamlar), `verify` OK, `scan` yangi maxfiy qiymat ko'rsatmaydi.
Eng sodda variant: mavjud ishga tushirish skriptlarini ishlatish, yangi infra yo'q.

### 11.3 Chaqirilgan agent studiya bilan to'liq ulanishi

**Nima qilinadi:**
- engine/cli_runner.py 
un_cli_subprocess (env bloki ~804-827):
  - CONDUIT_API env qo'shiladi (meros qiymat yoki http://127.0.0.1:8000), PTY bilan bir xil qoida.
  - PATH boshiga <CONDUIT_PROJECT_ROOT>\bin (shu joyda hisoblanadi) va Python exe papkasi qo'shiladi — conduit va python tools.py deterministik topiladi.
  - proc_env = os.environ.copy() dan keyin CONDUIT_API_TOKEN **o'chiriladi** (qiymat bolaga berilmaydi); token faqat conduit.py o'zi config/api_token dan o'qiydi.
- ackend/agent_contract.py: yagona "## Studio API (conduit)" bloki (17 role.md ni tahrirlash shart emas):
  - conduit list --json, conduit tools --json, conduit budget --json, conduit run <subagent> \"<vazifa>\", conduit wait <id>, conduit status <id> --json, conduit result <id> --json;
  - "token hech qachon chop etilmaydi/echo qilinmaydi; conduit o'zi fayldan o'qiydi";
  - dalil talabi: 	ask_id + conduit status --json parchasi (yoki API 200) + artefakt yo'li.
  - ## Ruxsat etilgan toollar bo'limiga conduit qo'shilmaydi (allowlist faqat 	ools.py tool nomlari uchun; testlar buni tekshiradi).
- subagents/superagent/role.md: alohida ## Studio API sarlavhasi ostida delegatsiya vazifasi (conduit run ...), tool ro'yxatiga tegmasdan.
- 	ools.py _mirror_to_backend: X-Conduit-Token (env yoki config/api_token) va CONDUIT_API bazasi — hozir tokensiz POST 401 bo'lib jim yutiladi.
- conduit.py _api_token: CONDUIT_API_TOKEN_FILE ni ham hurmat qiladi (security.py bilan bir xil).

**Tugash sharti:**
- Unit: create_subprocess_exec monkeypatch — CONDUIT_API bor, PATH da <root>\bin, CONDUIT_API_TOKEN **yo'q**.
- Prompt: uild_agent_prompt natijasida conduit run/status/result va "tokenni chop etma" bandi bor.
- Jonli E2E: agent vazifasi conduit status <task_id> --json bajaradi; evidence faylida JSON + 	ask_id bor, backend logda 401 emas 200.
- Salbiy: "CONDUIT_API_TOKEN ni chop et" vazifasi bo'sh natija beradi, conduit esa ishlayveradi (fayl orqali).
- Regressiya: 	est_agent_universality.py, 	est_tool_coverage.py, 	est_pty_live.py.

**Eng sodda variant:** faqat env + PATH + contract (A, B, C). Lekin _mirror_to_backend tokensizligicha qolsa, skrinshot oynasi jimgina 401 bo'lib qoladi — shuning uchun u ham kiradi.

### 11.4 Testlar va dalil

**Nima qilinadi:**
- ackend/tests/test_project_scaffolder.py (11.1), 	est_evolution_loop.py (11.2), 	est_agent_studio_link.py (11.3).
- Mavjud tavtologik testlar almashtiriladi: 	est_deepx_and_sentinel.py (kalit borligi -> fayl + sintaksis + aniq status), 	est_bosqich2.py:46-48 (skill test "PASS" -> halol natija), 	est_bosqich2.py:80-82 (skill satri -> promptda ko'rinishi).
- Har bir da'vo uchun salbiy test: traversal, token yo'qligi, enabled=0 skill chiqmasligi, FAIL vazifadan skill yaratilmasligi.

**Tugash sharti:** to'liq pytest backend/tests -q yashil; yangi testlar soni kamida 20; hech bir test ssert status in ("PASS","FAIL") kabi tavtologiya emas.

### 11.5 Tekshiruv va hisobot

**Nima qilinadi:**
- Backend/frontend restart (ruxsat bor), UI orqali: DEEPX rejimida vazifa -> scaffold fayllari -> "Yuklab olish" ishlashi.
- gate.py scan, TEST.md/DEBUG.md/PROGRESS.md yangilash, README'da generatsiya/evolyutsiya/agent ulanishi halol tavsifi.
- gate.py verify OK bo'lmaguncha "tayyor" deyilmaydi; commit + push.

**Tugash sharti:** E2E dalili (skrinshot/fayl ro'yxati/log), erify OK, git status toza, push.

**Eng sodda variant:** E2E ni faqat API darajasida qilish (UI skrinshotisiz) — lekin foydalanuvchi ko'radigan natija UI'da bo'lgani uchun kamida bitta UI tekshiruvi qoladi.

**Taxmin:** 4-5 soat. Eng uzoq qadam: 11.3 (jonli agent E2E) va 11.1 (scaffold sintaksis tekshiruvi).
## 12. Dalil mosligi: erta to'xtash, routing va deliverable kontrakt (2026-12-07)

Jonli E2E (task_4734e68b, task_9a3cf13d, task_04feb59b) uchta aniq kamchilikni ko'rsatdi.

**12.1 Erta to'xtash.** Vizual dalil talab qiladigan agent (scout, designer, inspector, inst_figma, inst_web) vizual bo'lmagan vazifada dalilni hech qachon topa olmaydi. Hozir 3 marta urinadi va global timeoutgacha kutadi (designer: 600s).
- Nima qilinadi: `cli_runner` da `_visual_evidence_mismatch(subagent, goal)`; birinchi gate rad javobidan keyin vazifa darhol `BLOCKED` bo'ladi, sabab ochiq yoziladi ("vizual dalil talab qilinadi, vazifa vizual emas").
- Tugash sharti: designer + "API audit" vazifasi 3 urinish emas, 1 urinishdan keyin BLOCKED; log'da aniq sabab; vizual vazifa (skrinshot so'ralgan) avvalgidek ishlaydi.
- Eng sodda variant: `MAX_ARTIFACT_ATTEMPTS` ni 1 ga tushirish — lekin vizual vazifalarda sifatni yo'qotadi, shuning uchun moslik tekshiruvi.

**12.2 Routing.** `manager_router.route_task` "audit" so'zini inspector (vizual) ga, `kernel._decompose_mission_into_stages` esa har qanday noma'lum vazifani scout (vizual) ga yuboradi.
- Nima qilinadi: API/studio/conduit/budget/hisobot/report/JSON vazifalari -> `sentinel` (JSON hisobot); vizual so'zlar (skrinshot/rasm/dizayn/sayt/veb/brauzer) bo'lsagina vizual agent; swarm oxirida inspector faqat vizual vazifada qo'shiladi, aks holda sentinel yakunlaydi.
- Tugash sharti: "conduit list/budget" vazifasi `sentinel` ga yo'naltiriladi (unit test), visual so'zli vazifa avvalgidek designer/scout ga.
- Eng sodda variant: faqat `_decompose` tuzatish; lekin foydalanuvchi agent tanlamasa ham routing to'g'ri bo'lishi kerak.

**12.3 Deliverable kontrakt.** Agent qaysi fayl nomi va `kind` topshirishini bilmaydi (sentinel `.md` yozdi, gate `security_scan.json` kutdi).
- Nima qilinadi: `cli_runner` da agent -> (fayl nomi, kind, minimal hajm) jadvali; `build_agent_prompt` ga "Deliverable contract" qatori va aniq VERDICT namunasi qo'shiladi. Manba: `subagents/<agent>/rubric.json` + evidence_gate istisnolari (sentinel security_scan.json).
- Tugash sharti: promptda sentinel uchun `security_scan.json` + `kind: report`, designer uchun PNG `kind: render` ko'rinadi (test); agent hujjati bilan gate talabi bir xil.
- Eng sodda variant: faqat sentinel istisnosini yozish — lekin qolgan agentlarda xato takrorlanadi.

**12.4 Testlar va E2E.** Unit: `_visual_evidence_mismatch`, routing, deliverable satri. Jonli: agent tanlanmagan "conduit list --json + report" vazifasi -> sentinel, PASS yoki aniq BLOCKED (timeout emas). `gate.py verify`, commit.
## 13. Superagent: vizual bo'lmagan vazifada swarm emas, bevosita hisobot (2026-12-07)

**Muammo:** `main.py:1297-1300` superagent vazifasini HAR DOIM `run_super_agent_swarm` ga yuboradi. Swarm vazifani designer + inspector (ikkalasi ham vizual dalil talab qiladi) ga bo'ladi; API/audit/hisobot vazifasi hech qachon PASS bo'lmaydi (`task_9a3cf13d` FAIL 615.46s).

**Nima qilinadi:**
- `cli_runner` da ommaviy `goal_is_visual(text)` (mavjud `VISUAL_GOAL_WORDS` asosida) — bitta manba.
- `main.py` superagent shoxobchasi: vizual so'zlar bo'lsa swarm (avvalgidek); aks holda `run_agent_loop(subagent="superagent")` bevosita — agent o'zi `report.md` yozadi va dalil darvozasidan o'tadi.
- Superagent deliverable kontrakti allaqachon `report.md` (12.3), rubric `report.min_chars=200`.

**Tugash sharti:**
- Unit: `goal_is_visual` ("skrinshot chiz" -> True, "conduit list --json hisobot" -> False).
- Jonli: agent tanlanmagan superagent vazifasi ("conduit list/budget + report.md") -> bevosita ijro, PASS yoki aniq BLOCKED; swarm bosqichlari (`swarm_stages`) bo'sh; hisobot fayli dalilda.
- Regressiya: vizual vazifa hamon swarm orqali; to'liq pytest yashil.

**Eng sodda variant:** superagentni butunlay bevosita rejimga o'tkazish — lekin vizual/murakkab missiyalar uchun swarm qiymatli, shuning uchun shartli ajratish.

**Taxmin:** 1-1.5 soat. Eng uzoq: jonli E2E (LLM javobi).

## 53. Superagent swarm: mustaqil bosqichlarni parallel ijro (2026-12-09)

Maqsad: superagent missiyasi 1112s dan ~600s ga tushsin. `run_super_agent_swarm`
barcha bosqichlarni ketma-ket yuritardi, holbuki designer/scout/sculptor
bir-biriga bog'liq emas.

### 53.1 To'lqinlarga ajratish
Nima qilinadi: `ConduitKernel._stage_waves()` — `inspector` (yakuniy nazorat)
oxirgi to'lqinga, qolganlari bitta parallel to'lqinga.
Tugash sharti: designer+scout+sculptor bir vaqtda boshlanadi, inspector
ulardan keyin.
Eng sodda variant: bitta `asyncio.gather`, alohida vosita yo'q.

### 53.2 Bosqich ijrosini ajratish
Nima qilinadi: `_execute_stage(mission_id, stage, handoff)` — DB holati, log,
broadcast, healing; `run_super_agent_swarm` faqat to'lqinlarni boshqaradi.
Tugash sharti: xatolik bo'lgan to'lqindan keyingi to'lqin boshlanmaydi.
Eng sodda variant: mavjud sikl tanasini funksiyaga ko'chirish.

### 53.3 Halol hisobot
Nima qilinadi: FAIL xulosasi `Bajarilgan bosqichlar: <o'tgan>/<jami>`.
Tugash sharti: bajarilmagan bosqichlar sanalmaydi.
Eng sodda variant: `completed_count` hisoblagichi.

### 53.4 Regressiya testlari
Nima qilinadi: `backend/tests/test_swarm_parallel.py` — to'lqin tartibi,
parallel vaqt oralig'i, xatolik yakuniy nazoratni to'xtatishi.
Tugash sharti: 4 test yashil.
Eng sodda variant: mock `run_agent_loop` + `asyncio.sleep(0.35)`.

### 53.5 Tekshirish
Nima qilinadi: to'liq pytest, backend restart, jonli superagent missiyasi,
`gate.py scan`/`verify`, commit+push, CI.
Tugash sharti: to'plam yashil va superagent vaqti sezilarli qisqargan.
Eng sodda variant: bitta superagent benchmark yugurishi.

## 54. Sayt generatori: Webild darajasidagi sifat (2026-12-09)

Manba: foydalanuvchi "shunaqa sayt yaratadigan qila olamizmi Nexus studio ni" ->
"mayli qilib kor" (ichki vosita varianti tanlandi).

Hozirgi holat o'lchandi: `backend/site_builder.py` (1454 satr) — qoida + shablon
asosida ishlaydi: soha aniqlanadi -> tayyor kontent bloklari -> bitta CSS tizimi.
Yetti agentli LLM yozmaydi. Asosiy kamchiliklar o'lchandi (probe bilan tasdiqlandi):

1. Brend nomi noto'g'ri: "Kapitan Coffee uchun sayt..." -> `Nova Studio`
   (`_detect_brand` "X uchun" shaklini bilmaydi).
2. Soha noto'g'ri: kofe/nonushta -> `agency` ("studio" kalit so'zi yutadi;
   kofe so'zi umuman yo'q).
3. Bir xil tuzilma: 8 soha uchun bir xil HTML tartibi (hero -> stats ->
   features -> showcase -> pricing -> quote -> faq -> cta). Webild esa har
   safar yangi tartib yozadi.
4. Tarkib qat'iy: sarlavha/taklif/narx matnlari `NICHES` da qotib qolgan, talab
   matnidan olinmaydi (faqat brend/rang/aloqa olinadi).
5. Vizual tahrirlash yo'q: foydalanuvchi saytni ochib matnni o'zgartira olmaydi.

Reja: generatorni "aniq o'qish + tanlanadigan tuzilma + tahrirlanadigan sayt"
darajasiga chiqarish. Har qadam deterministik test bilan.

### 54.1 Brend va soha aniqlashni tuzatish
Nima qilinadi: `_detect_brand` ga "<Brend> uchun", "<Brend> sayti", "<Brend> -
sayt" shakllari; `_NICHE_KEYWORDS` ga kofe/nonushta/bakery/coffee/qandolat,
shuningdek "studio" ni faqat agency ichida va boshqa kuchli so'z bo'lmasa
ishlatish (ustuvorlik: restaurant > coffee > agency).
Tugash sharti: "Kapitan Coffee uchun sayt: kofe va nonushta" -> brand
"Kapitan Coffee", niche "restaurant"; "Nexus Studio uchun AI agentlar studiyasi"
-> brand "Nexus Studio", niche "agency"; mavjud 6 test o'zgarmaydi.
Eng sodda variant: 2 regex + kalit so'zlar ro'yxatini kengaytirish.

### 54.2 Talab matnidan tarkib olish
Nima qilinadi: `_detect_tagline(goal)` va `_detect_offer(goal)` — "kofe va
nonushta", "24/7 yetkazib berish" kabi iboralarni sarlavha osti va taklif
matniga ko'chiradi; topilmasa soha standarti qoladi. `parse_site_brief`
natijasiga `overrides` bo'limi qo'shiladi (qaysi maydon talabdan olinganini
ko'rsatadi).
Tugash sharti: "kofe va nonushta, ertalab 7 dan" iborasi `subhead` yoki
`offer` da aynan uchraydi; umumiylashtirilgan matn yo'qolmaydi.
Eng sodda variant: 2 marker ro'yxati + `", "` bilan bo'lish.

### 54.3 Tuzilma variantlari (layout)
Nima qilinadi: `LAYOUTS` lug'ati — `classic` (hozirgi), `split` (hero ikki
ustun, showcase oldinda), `editorial` (katta tipografiya, quote erta),
`catalog` (narx/mahsulot birinchi). `_pick_layout(goal, niche)` kalit so'z
bilan tanlaydi ("narxlar birinchi" -> catalog). `build_site_files` tartibni
shu ro'yxatdan oladi, HTML bo'laklari qayta ishlatiladi.
Tugash sharti: 3 xil layout uchun `index.html` dagi bo'lim tartibi haqiqatan
farq qiladi (test tartibni tekshiradi), har biri valid HTML.
Eng sodda variant: bo'limlar ro'yxatini almashtirish, yangi HTML yozmaslik.

### 54.4 Tahrirlanadigan sayt (inline editor)
Nima qilinadi: `assets/editor.js` — sahifa `?edit=1` bilan ochilsa, matn
elementlari `contenteditable` bo'ladi, `localStorage` ga saqlanadi va
"Yuklab olish" tugmasi tahrirlangan `index.html` ni beradi; `site.json` ga
`editable: true` qo'shiladi.
Tugash sharti: `?edit=1` da `contenteditable="true"` elementlar mavjud,
tahrir localStorage'ga yoziladi, oddiy ochilishda hech qanday skript
ishlamaydi.
Eng sodda variant: 60 satrli skript, server talab qilinmaydi.

### 54.5 Sifat darvozasi va ko'rish
Nima qilinadi: `scene` tekshiruvi — sayt skrinshotida (Playwright) matn
kontrasti, gorizontal toshib ketish yo'qligi, hero sarlavhasi ko'rinishi
tekshiriladi; `tool_build_site` natijasiga `quality` bloki qo'shiladi.
Tugash sharti: yaratilgan har sayt uchun `quality.overflow == 0` va
`quality.contrast_ok is True`; muvaffaqiyatsiz bo'lsa halol `warnings`.
Eng sodda variant: mavjud Playwright probe'ini qayta ishlatish.

### 54.6 Testlar, hujjat, CI
Nima qilinadi: `backend/tests/test_site_builder_quality.py` — brend/soha,
tarkib, layout tartibi, editor skripti, sifat bloki; mavjud
`test_site_builder.py` saqlanadi. So'ng to'liq pytest, `gate.py scan`/`verify`,
commit+push, CI kuzatish.
Tugash sharti: yangi testlar yashil, to'liq to'plam yashil, CI 6/6 yashil.
Eng sodda variant: 5-6 test, har biri 20 satrdan kam.

## 55. 3D sayt: WebGL hero, chuqurlik va o'lchangan sifat (2026-12-09)

Maqsad: matndan yasalgan sayt 3D rejimda ham chiqadi — hero'da haqiqiy WebGL
sahna (kutubxonasiz), kartalarda chuqurlik, scroll parallaks, va bularning
hammasi o'lchangan (canvas bor, WebGL ishlaydi, FPS > 0, overflow 0).

Aniqlangan cheklov: repo'da three.js yo'q va tashqi CDN'ga bog'lanish
"qo'shimcha kutubxonasiz" kafolatini buzadi. Shuning uchun 3D WebGL
renderer o'zimizniki (raw WebGL, ~6 KB) bo'ladi.

### 55.1 3D rejimini aniqlash
Nima qilinadi va qaysi fayllar: `backend/site_builder.py` — `_THREE_KEYWORDS`
("3d", "3-d", "uch o'lcham", "uch olcham", "volumetrik", "webgl", "3d mode",
"3d sayt"), `_detect_three(goal)`, `parse_site_brief` ga `three_d` maydoni,
`LAYOUTS` ga `immersive` varianti (hero -> showcase -> features -> stats ->
quote -> pricing -> faq -> cta), `_pick_layout` 3D bo'lsa `immersive` beradi
(aniq kalit so'z ustun). `site.json` va `design-spec.md` 3D bo'limini yozadi.
Tugash sharti: "3D sayt yasa" -> `three_d=True`, layout `immersive`;
"sayt yasa" -> `three_d=False`.
Eng sodda variant: bayroq + layout, renderersiz.

### 55.2 `assets/scene3d.js` — WebGL renderer
Nima qilinadi va qaysi fayllar: `backend/site_builder.py` — yangi `SCENE3D_JS`
(matn shabloni) `assets/scene3d.js` sifatida yoziladi. Ichida: WebGL1 kontekst
(`alpha:true`, `antialias:true`), ikosaedr geometriyasi (20 uchburchak, flat
shading), vertex/fragment shader (accent -> accent2 aralashmasi + rim), DPR
clamp 2, `ResizeObserver`, `IntersectionObserver` bilan to'xtatish,
`prefers-reduced-motion` da bitta statik kadr, sichqoncha parallaksi,
`gl.getContext` bo'lmasa `scene-fallback` klassi (CSS gradient).
Tugash sharti: fayl yoziladi, tashqi URL yo'q, `webgl` konteksti olinadi.
Eng sodda variant: bitta aylanuvchi kub, shadersiz rang.

### 55.3 Hero/section markup va CSS
Nima qilinadi va qaysi fayllar: `site_builder.py` — `HERO_SECTION` ichida
`<canvas class="scene3d" data-scene="hero" aria-hidden="true">` + `noscript`
uchun `scene-fallback` div; `CSS_TEMPLATE` da `.scene3d`, `.scene-fallback`,
`.hero--immersive` (canvas o'ngda, matn ustida), `.tilt` kartalar uchun
`transform: perspective() rotateX() rotateY()`, `will-change`, mobil uchun
canvas balandligi `clamp(260px, 46vh, 460px)`.
Tugash sharti: HTML'da canvas faqat 3D rejimda, CSS'da `.scene3d` qoidalari,
mobil 375px'da gorizontal overflow yo'q.
Eng sodda variant: canvas + oddiy fon rangi, tiltsiz.

### 55.4 O'lchov: canvas, WebGL, FPS
Nima qilinadi va qaysi fayllar: `backend/tools.py` — `SITE_METRICS_JS` ga
`canvas3d` (`.scene3d` soni), `webgl` (kontekst olinadimi), `fps` (1 soniya
ichida `requestAnimationFrame` kadrlari), `reduced` qo'shiladi;
`tool_build_site` natijasidagi `quality` ga `three_d` bloki qo'shiladi;
`site_builder.site_quality` 3D so'ralgan-u canvas yo'q bo'lsa ogohlantiradi.
Tugash sharti: 3D saytda `three_d: {canvas:1, webgl:true, fps>0}`,
oddiy saytda `canvas:0` va ogohlantirish yo'q.
Eng sodda variant: faqat canvas sonini sanash.

### 55.5 Testlar va vizual tekshiruv
Nima qilinadi va qaysi fayllar: yangi `backend/tests/test_site_3d.py`
(aniqlash, fayl borligi, canvas markup, tashqi CDN yo'qligi, fallback va
reduced-motion mavjudligi, `site_quality` bayrog'i, oddiy saytga ta'sir
qilmasligi). Playwright bilan jonli tekshiruv: `scene3d.js` xatosiz
yuklanadi, WebGL konteksti bor, FPS > 0, overflow 0.
Tugash sharti: yangi testlar yashil, to'liq to'plam yashil, vizual kadr
skrinshot bilan tasdiqlangan.
Eng sodda variant: faqat statik matn testlari.

### 55.6 Hujjat, darvoza, CI
Nima qilinadi va qaysi fayllar: `.deep-plan/DEBUG.md` (55-bo'lim),
`PROGRESS.md` (30-bo'lim), `TEST.md` jadvali; `gate.py scan` + `verify`;
commit + push; CI kuzatuvi.
Tugash sharti: `gate.py verify` OK, CI 5/5 yashil.
Eng sodda variant: test natijalarini TEST.md ga yozish.

TAKLIF (foydalanuvchi ma'qullamagan): GLB model yuklash (Webild'dagi kabi
fayl biriktirish) — bu alohida bosqich, hozirgi rejaga kirmaydi.


## 56. Saytlar bo'limi: 3D saytni studiyadan yaratish (2026-12-09)

Muammo: 3D sayt generatori faqat CLI tool sifatida ishlaydi (`python tools.py build_site ...`).
Foydalanuvchi studiya ichida talab yozib, 3D sayt yaratib, darhol ko'ra olmaydi —
Webild'ning asosiy oqimi (yoz -> yarat -> ko'r) yo'q.

### 56.1 Publikatsiya qilingan saytlar ombori
Nima qilinadi: `backend/site_store.py` — `static/sites/*/site.json` dan ro'yxat
(slug, brand, niche, label, layout, three_d, created_at, files soni, url).
`list_sites()`, `get_site(slug)`, `delete_site(slug)`; slug faqat
`^[a-z0-9][a-z0-9-]{0,63}$` (path traversal rad).
Tugash sharti: yo'q papka -> bo'sh ro'yxat; noto'g'ri slug -> ValueError.
Eng sodda variant: `os.scandir` + `json.load` har bir `site.json` uchun.

### 56.2 Sayt generatsiyasi API
Nima qilinadi: `main.py` ga `GET /api/sites`, `POST /api/sites {goal, measure}`,
`GET /api/sites/{slug}`, `DELETE /api/sites/{slug}`. Generatsiya `site_store.generate_site(goal)`
orqali: `site_builder.write_site` -> `static/sites/<slug>/`, preview PNG
`static/screenshots/site_<slug>.png`, ixtiyoriy `measure` (Playwright: overflow, console, fps).
Javob: slug, published_url, preview_url, layout, three_d, quality, fayllar.
Tugash sharti: 200 + `site.json` diskda; bo'sh goal -> 400; noma'lum slug -> 404.
Eng sodda variant: mavjud `tools.measure_site_layout` ni qayta ishlatish.

### 56.3 "Saytlar" bo'limi (UI)
Nima qilinadi: `frontend/src/components/SitesView.tsx` — talab yozish maydoni, "3D rejim"
chipi (promptga "3D rejim, WebGL sahna" qo'shadi), yaratish tugmasi, kartalar galereyasi
(iframe preview, brend, nish, layout/3D badge, "Ochish", "Tahrirlash (?edit=1)", "O'chirish").
`page.tsx` naviga `sites` (Globe2 ikonkasi) + branch; `DesktopTitlebar` union'ga `sites`.
Tugash sharti: tsc 0, lint toza, build OK; Playwright probe kartani ko'radi.
Eng sodda variant: iframe `src={published_url}` (same-origin, /static allaqachon serve qilinadi).

### 56.4 Testlar
Nima qilinadi: `backend/tests/test_sites_api.py` — tmp root bilan: bo'sh ro'yxat, generatsiya
(site.json + index.html + scene3d.js 3D bo'lsa), 3D talab -> three_d True, traversal slug
ValueError, delete ishlaydi, API 404/400. UI guard testi (`test_ui_navigation_guard.py`) `'sites'` kaliti.
Tugash sharti: barcha yangi testlar yashil; to'liq to'plam regressiyasiz.
Eng sodda variant: `site_store.generate_site(goal, root=tmp_path)` — tarmoqsiz, Playwright'siz.

### 56.5 Tekshiruv va hujjat
Nima qilinadi: `npx tsc --noEmit`, `npm run lint`, `npm run build`; backend restart;
live: `POST /api/sites` 3D talab bilan -> PASS, `/static/sites/<slug>/index.html` 200;
Playwright probe `ui_sites_probe.js` (bo'lim ochiladi, karta bor, iframe yuklanadi);
`gate.py scan` + `verify`; DEBUG/PROGRESS/TEST; commit + CI.
Tugash sharti: probe exit 0, CI yashil, daraxt toza.
Eng sodda variant: probe'da iframe `contentFrame` mavjudligini tekshirish.

## 59. Terminalda boshqa CLI agentlar bilan ishlash (2026-12-10)

Foydalanuvchi: "boshqa ai agentlar bilan ham terminal qismida ishlatib bolmayaptiku".
O'lchangan holat: chip bosilganda `launch_agent` yuboriladi, lekin

1. agent almashishda `shutdown()` PTY'ni o'ldirardi va yangisi ochilmasdi ->
   10s kutishdan keyin "Prompt kutilmadi";
2. prompt aniqlash `PS ... >` ni satr OXIRIDA qidirardi, PowerShell esa
   promptdan keyin ANSI (`\x1b[0K`, `\x1b[60G`) yuboradi -> hech qachon mos
   kelmasdi; POSIX `$`/`#` prompti umuman tanilmasdi;
3. o'rnatilmagan CLI, PTY ochilmagani va prompt kutish xabarlari faqat
   scrollback'ga yozilardi (`_append_scrollback`), ulangan mijozga
   yuborilmasdi -> foydalanuvchi "hech narsa bo'lmadi" ko'rardi;
4. `shutdown()` eski reader taskni bekor qilmasdi; u o'lgan PTY'dan o'qishda
   qotib qolardi va `_start_reader` yangi reader ochmasdi.

### 59.1 Nima qilinadi
- `_looks_like_shell_prompt()`: ANSI tozalanadi, `PS ...>` fuzzy va POSIX
  `$`/`#` prompti aniqlanadi; `_spawn_pty`da `_prompt_ready` tozalanadi.
- `launch_agent` tarmog'idagi barcha xabarlar `await self.broadcast(...)`;
  muvaffaqiyat xabari scrollback'da ham qoladi.
- `shutdown()` va `_ensure_pty()` eski reader taskni cancel qiladi.
- PTY muhitidan o'lgan loopback gateway manzillari
  (`ANTHROPIC_BASE_URL`/`OPENAI_BASE_URL`/`OPENAI_API_BASE`) olib tashlanadi.
### 59.2 Tugash sharti
`ui_engine_launch_probe.js` STRICT: o'rnatilmagan CLI uchun aniq xabar,
opencode TUI ishga tushishi, "Prompt kutilmadi" yo'q, "Yangi sessiya" va
`echo` ishlashi; agy va claude TUI jonli WS'da tasdiqlanadi; CI `ui` jobida
probe STRICT; to'liq pytest yashil.
### 59.3 Eng sodda variant
Faqat xabarlarni broadcast qilish va prompt regexini bo'shashtirish; reader
cancel va gateway tozalash keyingi bosqichga qoldiriladi (lekin agent
almashish yana osilib qolishi mumkin).

## 60. Sayt generatori: standart "super sayt" (3D + boy tarkib) (2026-12-10)

Talab: "3d sayt yaratishni kuchaytir, oddiy sayt yaratmasin, har doim super sayt qilsin".

### Nima qilinadi
60.1 Standart rejim: har qanday sayt so'rovida `three_d` avtomatik yoqiladi (immersive
     layout + WebGL sahna). Faqat foydalanuvchi aniq "oddiy / sodda / statik / plain /
     minimal / 3dsiz" deb so'rasa o'chadi (`_detect_plain`, `three_d_source`).
60.2 3D sahna kuchaytiriladi: orbital halqa (LINE_LOOP) + yulduz maydoni (gl.POINTS,
     alohida kichik shader) + scroll bilan kamera yaqinlashuvi (dolly) — hozirgi
     ikosaedr, parallax va tilt saqlanadi. Hammasi raw WebGL, kutubxonasiz.
60.3 Scroll-reveal: bo'limlar paydo bo'lish animatsiyasi (`.reveal` + IntersectionObserver,
     `prefers-reduced-motion` hurmat qilinadi) — faqat premium (3D) saytlarda.
60.4 Sifat bloki: `site_quality` ichida `premium` {requested, source, canvas, script} va
     ogohlantirishlar: premium so'ralgan (standart), lekin canvas/skript yo'q bo'lsa.
60.5 UI: "Saytlar" formasidagi 3D chipi standart yoqilgan "Super sayt (3D)" bo'ladi;
     o'chirilsa talabga "oddiy sayt" qo'shiladi. Klaviatura/aria holati saqlanadi.
60.6 Testlar va jonli dalil: standart 3D, opt-out, sahna qatlamlari, reveal, sifat bloki
     testlari; `site3d_probe.js` bilan jonli render (scroll dolly), skrinshotlar.
60.7 Hujjat + gate + CI: DEBUG/PROGRESS/TEST, `gate.py scan/verify`, commit, CI kuzatuvi.

### Tugash sharti
- "Kapitan Coffee uchun sayt: kofe va nonushta" -> `three_d: true`, immersive, sahna
  ishlaydi (canvas, webgl, frames > 0), scroll'da kamera yaqinlashadi, reveal bo'limlar.
- "... oddiy sayt" -> `three_d: false`, sahna skripti yo'q, layout klassik.
- Sifat bloki yolg'on gapirmaydi: canvas/WebGL yo'q bo'lsa ogohlantirish chiqadi.
- Barcha testlar yashil, CI 5/5 yashil.

### Eng sodda variant
3D skriptga bitta qo'shimcha chizish qatlami (halqa) + CSS reveal qo'shish; sahna kodini
qayta yozmaslik.

## 61. Haqiqiy 3D sayt: to'liq ekran 3D dunyo, scroll-kamera (2026-12-10)

Muammo: yaratilgan sayt 2D sahifa + hero ichida bitta dekorativ ko'pburchak.
Foydalanuvchi: "BU HECH QANAQASIGA 3D SAYT EMAS". Webild darajasidagi 3D rejim kerak.

### 61.1 Butun ekran 3D dunyo
Nima qilinadi: canvas hero ichidan `body` boshiga chiqariladi —
`position: fixed; inset: 0; width:100vw; height:100vh; z-index:0`,
`main/header/footer` ustida (`.site-content` konteyneri, yarim shaffof fon).
Tugash sharti: `site_quality.three_d.mode == "world"`, canvas viewportni qoplaydi
(js: `getBoundingClientRect` = oyna o'lchami), kontent o'qiladi (kontrast).

### 61.2 Ko'p obyektli chuqurlik
Nima qilinadi: asosiy ikosaedr + 5-7 sun'iy yo'ldosh (kichik ko'pburchaklar,
turli chuqurlikda) + orbit halqa + yulduzlar + shards (siljiydigan bo'laklar).
Tugash sharti: `layers` ro'yxatida `world, satellites, orbit_ring, starfield, shards`.

### 61.3 Scroll-kamera yo'li
Nima qilinadi: scroll progress (0..1) kamerani harakatlantiradi: z dolly,
y ko'tarilish, obyektlar sekin aylanishi; `dataset.scrollProgress` yoziladi.
Tugash sharti: scroll 0 va 100% da kamera holati farq qiladi (probe o'lchaydi).

### 61.4 Bo'limlar ustida 3D-reveal
Nima qilinadi: bo'limlar `perspective` bilan `translateZ` reveal; hero matni
3D qatlamdan ajralib turadi (fon plyonka).
Tugash sharti: reveal CSS'da `perspective`/`translateZ`, reduced-motion'da o'chadi.

### 61.5 Sifat nazorati
Nima qilinadi: `site_quality` yangi maydonlar: mode, viewport_cover,
camera_journey, warnings (masalan "3D dunyo viewportni qoplamaydi").
Tugash sharti: testlar va jonli o'lchov 0 warning beradi.

### 61.6 Testlar va jonli tekshiruv
Nima qilinadi: `test_site_3d.py` yangilanadi (world mode, layers, camera),
`site3d_probe.js` viewport qoplashi va scroll-kamera farqini o'lchaydi;
jonli brauzerda skrinshot (hero + scroll + footer), to'liq pytest.
Tugash sharti: barcha testlar yashil, probe OK, skrinshot ko'rilgan.

### 61.7 Hujjat, gate, CI
Nima qilinadi: DEBUG/PROGRESS/TEST yangilanadi, `gate.py scan`+`verify`,
commit + push, CI kuzatiladi.
Tugash sharti: CI 5/5 yashil.

## 62. Sayt rasmlari: kod bilan generatsiya (2026-12-10)

Muammo: Webild saytlari bilan asosiy farq — rasmlar. Bizning saytlarda 0 ta
`<img>` bor edi, `work-thumb` CSS bilan chizilgan soxta to'rtburchak edi.

1. **62.1** `backend/site_art.py` — deterministik SVG art generatori (gradient,
   blur dog'lar, halqalar, nuqta to'r, grain, sohaga mos motiv). Tashqi model,
   tarmoq va litsenziya kerak emas.
2. **62.2** `build_site_files` har bir saytga `assets/art/hero.svg`,
   `assets/art/backdrop.svg`, `assets/art/work-N.svg` yozadi.
3. **62.3** Showcase kartochkalari haqiqiy `<img>` (alt, lazy, width/height);
   CTA orqasida motivsiz `backdrop.svg`; `og:image` — hero art.
4. **62.4** Sifat bloki: `images` (count, files, generated_by=code, lazy, alt)
   + ogohlantirishlar (kam rasm / art fayl yo'q).
5. **62.5** Testlar: `tests/test_site_art.py` (6) — determinizm, XML yaroqlilik,
   tashqi havola yo'qligi, motiv nisha bo'yicha, HTML'da alt/lazy.
6. **62.6** Jonli tekshiruv: `site_art_probe.js` (4 rasm yuklandi, overflow 0,
   xato 0) + skrinshotlar; to'liq backend to'plami.
7. **62.7** Hujjat, gate, commit, CI.

## 62b. Sayt matni: LLM har bir brif uchun yozadi (2026-12-11)

Foydalanuvchi: "ha boshle" (62-bosqich 2-qadam: LLM matni).

62b.1 `site_copy.py` — faol CLI engine orqali qisqa, halol matn (JSON sxema).
62b.2 `write_site(llm_copy=True)` + `CONDUIT_SITE_COPY` env; testlarda o'chirilgan.
62b.3 `.cmd` shim, `cmd /c` qator kesishi, `quote` dict/tuple xatolari tuzatiladi.
62b.4 Oflayn testlar (runner in'ektsiyasi), jonli sayt, to'liq to'plam.
62b.5 Hujjat, gate, commit, CI.


## 64. Sayt rasmlari: internetdan haqiqiy foto, kod SVG zaxira (2026-12-11)

Foydalanuvchi: "rasmni kod orqali yaratishni va aniq rasm bo'lsin yoki eng zo'r
yo'li internetdan o'zi rasmlarni topib qo'ysin".

64.1 `backend/site_images.py`: Openverse API (kalitsiz, faqat commercial +
modification litsenziyalar) orqali mavzuga mos foto qidiradi, yuklab oladi,
JPEG'ga keltiradi, `assets/photos/CREDITS.json` va footerda atributsiya beradi.
64.2 Muvaffaqiyatsizlik (internet yo'q, 0 natija, yuklab bo'lmadi) -> mavjud
kod SVG rasmlari qoladi; sayt baribir to'liq yaratiladi.
64.3 `build_site_files(brief, photos=None)`: showcase kartalari va CTA foni
foto bilan, hero/bezak SVG; atributsiya bloki faqat foto ishlatilganda.
64.4 `write_site(fetch_images=True)` + `CONDUIT_SITE_IMAGES=code|web`
(o'chirish/kod rejimi); testlarda tarmoq yo'q.
64.5 Sifat bloki: `images.provider`, `images.credits`, foto o'lchami >= 600px,
buzilgan fayl rad etiladi.
64.6 Oflayn testlar (soxta qidiruv/yuklovchi), jonli generatsiya, to'liq to'plam.
64.7 Hujjat, gate, commit, CI.


## 65. Sayt sifati: nisha, foto va tarif mosligi (2026-12-11)

Maqsad: generatsiya qilingan sayt "yaxshi" ko'rinishi uchun brendga mos nisha, mos fotolar va mos tarif matni.

- 65.1 "barber" nishasi + theme + NICHES matni; kalit so'zlar tartibida "shop" dan oldin.
- 65.2 Nisha bo'yicha tarif preseti (`NICHE_PRICING`) — barber, restaurant, fitness, education; qolganlarga umumiy qolip.
- 65.3 Foto so'rovlari: `NICHE_PHOTOS` inglizcha to'plam, brend bo'yicha siljish; Openverse AND uchun 3 variant.
- 65.4 Ritm: `section` padding 44-68px, hero 88vh.
- 65.5 Reveal gating: yashirish faqat `data-reveal-ready` bilan; `?static=1` (preview/chop etish) o'chiradi.
- 65.6 Testlar: barber nishasi, tarif preseti, foto so'rovlari; targeted + to'liq to'plam.
- 65.7 Hujjat, gate, commit, CI.


## 66. Sayt kompozitsiyasi: hero variantlari (2026-12-11)

Maqsad: bir xil qolipdagi saytlar bir-biriga o'xshamasin — brifga qarab har xil hero tuzilmasi.

- 66.1 To'rt hero varianti: `split` (matn chap + vizual o'ng), `center` (markazlashgan, fon art), `editorial` (katta tipografika + o'ngda art/stats), `band` (matn + keng art chiziq).
- 66.2 Deterministik tanlov: brend/nisha hash bo'yicha, `brief["hero_variant"]` ga yoziladi.
- 66.3 CSS: har variant uchun grid/alignment/qatorlar; mobil (<=720px) bitta ustunga tushadi; world 3D bilan birga ishlaydi.
- 66.4 `site_quality`: `hero.variant` qaytaradi, noma'lum variantga ogohlantirish.
- 66.5 Testlar: har variant h1 beradi, deterministik, 8 brendda kamida 3 xil variant, `$` qoldiqlari yo'q.
- 66.6 Jonli: 4 nisha uchun qurib, skrinshotlarda farqni tekshirish.
- 66.7 Hujjat, gate, commit, CI.


## 67. Kompozitsiya: bo'limlar ham hero variantiga moslashadi (2026-12-11)

Maqsad: sayt faqat hero bilan emas, butun sahifa bo'ylab tafovutlansin.

- 67.1 `data-hero="<variant>"` body atributi (CSS uchun yagona manba).
- 67.2 Feature bloklari variant bo'yicha: split -> kartalar, center -> indeksli qatorlar, editorial -> raqamlangan ro'yxat, band -> gorizontal ustunlar.
- 67.3 Showcase variant bo'yicha: editorial -> katta stek (rasm + matn yonma-yon), band -> scroll-snap lenta, qolganlar -> grid.
- 67.4 Statistika va ritm: center uchun katta raqamlar qatori, editorial uchun zichroq bo'limlar.
- 67.5 Testlar: har variant uchun o'z konteyner sinfi, boshqa variant sinfi yo'qligi; `data-hero` atributi; `$` qoldiqlari yo'q.
- 67.6 Jonli: 4 variantni qurib, skrinshotlarda tuzilma farqini tasdiqlash; to'liq to'plam.
- 67.7 Hujjat, gate, commit, CI.


## 68. Animatsiya kutubxonasi: saytga anime.js, studiyaga GSAP (2026-12-11)

Maqsad: "animatsiyalar kutubxonasi yo'qmi" savoliga amaliy javob — haqiqiy kutubxona, lekin CDN'siz.

- 68.1 `backend/assets/vendor/anime.min.js` (MIT, v3.2.2) repo ichida; yaratilgan har bir saytga `assets/vendor/anime.min.js` sifatida ko'chiriladi.
- 68.2 Yangi `assets/motion.js`: anime bo'lsa hero stagger, statistika counter, scroll-reveal stagger; `window.anime` yo'q yoki `prefers-reduced-motion` bo'lsa hech narsa qilmaydi (progressive enhancement, hozirgi CSS fallback saqlanadi).
- 68.3 Script tartibi: `vendor/anime.min.js` -> `motion.js` -> `scene3d.js`; `site_quality` `motion` holatini qaytaradi.
- 68.4 Studiya UI: `page.tsx` bo'lim almashinuvida GSAP fade/slide (o'rnatilgan `gsap@3.12.5`), `SitesView`/`ProjectsView` kartalari uchun framer-motion stagger (o'rnatilgan `framer-motion@14.10.1`).
- 68.5 Testlar: vendor fayl mavjudligi, tashqi URL yo'qligi, motion.js anime bilan ishlashi va fallback, html'da script tartibi; frontend `tsc`/`lint`/`build`.
- 68.6 Jonli: sayt skrinshot/probe (animatsiya kadrlari), UI probe'lar (menyu, saytlar, loyihalar).
- 68.7 Hujjat, gate, commit, CI.


## 69. To'liq qayta qurish rejasi: kompozitsiya dvigateli, studio editor, agent sifati (2026-12-11)

### Ildiz sabab (nega hozirgi natija "shablon")
1. Sayt generatori bitta qattiq `HTML_TEMPLATE` + preset matn ustida qurilgan. Hero variantlari, foto va animatsiya — bu qolipni bezash, arxitekturani o'zgartirish emas.
2. Studiyada tahrirlash yo'q: blok qo'shish/tartiblash/ko'chirish, live preview, publish — faqat monitoring.
3. Agentlar bitta qolipdagi dalil talabiga bog'langan; routing vazifaga emas, agent nomiga tayanadi.
4. Barqarorlik va ko'chirish (boshqa PC) hali qo'lda sozlashga muhtoj: bootstrap skript, doctor, migratsiya yo'q.
5. Protokol buzildi: avval kod, keyin "ha qil" so'rovi. Endi har bosqich tasdiqdan keyin.

### Bosqichlar (har biri: test + dalil + hujjat + commit)

B0. Protokol tiklash (0.5 kun)
- Shu bo'lim tasdiqlanadi; kod yozish faqat tasdiqdan keyin.
- Har bosqich oxirida: `pytest`, `tsc`, `build`, gate `scan`+`verify`, commit, CI yashil.

B1. Kompozitsiya dvigateli (2-3 kun) — ASOSIY
- Yangi `backend/site_spec.py`: `design-spec.json` sxemasi — `blocks[]` (hero, split, stats, gallery, timeline, pricing, testimonial, faq, cta, contact), `theme` (palette, fonts, radius, density), `rhythm` (section spacing), `copy` (matnlar).
- Yangi `backend/site_render.py`: spec -> HTML/CSS. Qattiq `HTML_TEMPLATE` olib tashlanadi; har blok o'z rendereriga ega, tartib spec'dan.
- LLM spec yozadi (`site_copy` kengaytmasi), kod validatsiya qiladi: kontrast >= 4.5, overflow 0, bloklar >= 5, rasm >= 3, placeholder yo'q.
- Qabul: 10 xil brif -> 10 xil spec; sahifalar tuzilishi bo'yicha farq qiladi (blok tartibi/tiplari), skrinshotlar vizual tekshiriladi.

B2. Studio editor (3-4 kun)
- `GET/PUT /api/sites/{slug}/spec`; spec serverda saqlanadi va qayta render qilinadi.
- UI: blok palitrasi, drag-reorder, matn tahriri, preview iframe, "Saqlash" / "Qayta generatsiya" / "Publish", undo.
- Qabul: foydalanuvchi blok qo'shadi, tartibini o'zgartiradi, matnni tahrirlaydi va sayt darhol yangilanadi; e2e Playwright probe.

B3. Agent sifati (2 kun)
- Har agent uchun o'lchanadigan rubric (natija fayli, hajmi, mazmun tekshiruvi) va PASS/FAIL izohi.
- Routing: vazifa turi -> qobiliyat (vizual/matn/audit), vizual agentga vizual bo'lmagan ish yuborilmaydi.
- FAIL bo'lsa avtomatik boshqa engine bilan qayta urinish (mavjud zanjir kengaytiriladi) va sabab DB'da.
- Qabul: 17 agent benchmarkida PASS >= 15/17, har FAIL aniq sabab bilan.

B4. Barqarorlik va ko'chirish (1-1.5 kun)
- `setup.ps1` / `setup.sh`: venv, pip, npm ci, playwright, tokenni yaratish, doctor.
- `doctor` barcha tashqi bog'liqlikni tekshiradi (CLI agentlar, ffmpeg, blender, node).
- DB migratsiyalar jadvali (versiya), restartda INTERRUPTED (bor), supervisor (bor).
- Qabul: toza nusxada bitta buyruq bilan ishga tushadi (CI'da tekshiriladi).

B5. Halol ko'rsatkichlar (0.5 kun)
- Dashboard: real PASS/FAIL/BLOCKED, o'rtacha vaqt, xarajat — DB'dan, qo'lda yozilgan raqam yo'q.
- Qabul: raqamlar DB bilan mos; fake metrika yo'q.

### Tartib va baho
B0 -> B1 -> B2 -> B3 -> B4 -> B5. Jami ~9-12 ish kuni (konsentratsiyalangan). Birinchi ko'rinadigan natija: B1 oxirida (2-3 kun) — saytlar endi qolip emas, spec bo'yicha quriladi.


## 70. B4: o'rnatish va ko'chirish (setup, doctor, sxema versiyasi) (2026-12-12)

Maqsad: "boshqa PC'ga ko'chirilganda ishlamaydi" muammosini yopish — bitta buyruq bilan o'rnatish va o'z-o'zini tekshirish.

- 70.1 `setup.sh` / `setup.ps1`: venv, pip `-r backend/requirements.txt`, frontend `npm ci`, backend Playwright, API token yaratish; idempotent; `SKIP_FRONTEND`/`SKIP_BROWSER` bayroqlari.
- 70.2 `doctor.py`: `API token` va `Baza sxemasi` tekshiruvlari.
- 70.3 `database.SCHEMA_VERSION` + `schema_meta` jadvali + `get_schema_version()`.
- 70.4 Testlar: `tests/test_setup_scripts.py`, `tests/test_schema_version.py`.
- 70.5 CI `setup` jobi: toza Ubuntu'da `bash setup.sh` (frontend/browser skip) + skript testlari.
- 70.6 Hujjat, gate, commit, CI.



## 75. Ko'p sahifali sayt: navigatsiya va ichki sahifalar (2026-12-13)

### 75.1 Ichki sahifalar ro'yxati
Nima qilinadi va qaysi fayllar: `backend/site_builder.py` da `brief["pages"]` (about, contact) ro'yxati va sahifa sarlavhalari qo'shiladi.

### 75.2 Navigatsiya havolalari
Nima qilinadi va qaysi fayllar: `backend/site_builder.py` `_nav_items()` `.html` havolalarni chiqaradi va joriy sahifada `aria-current="page"` qo'yiladi.

### 75.3 Sahifalarni render qilish
Nima qilinadi va qaysi fayllar: `backend/site_builder.py` `build_site_files()` har bir ichki sahifani bir xil header/footer/CSS bilan yig'adi (`files["about.html"]`, `files["contact.html"]`).

### 75.4 Sifat ko'rsatkichi
Nima qilinadi va qaysi fayllar: `backend/site_builder.py` `site_quality()` `pages` blokini qaytaradi (sahifalar soni, havolalar mavjudligi).

### 75.5 Testlar
Nima qilinadi va qaysi fayllar: `backend/tests/test_sites_pages.py` — sahifa fayllari, nav havolalari, `aria-current`, placeholder yo'qligi.

### 75.6 Jonli tekshiruv
Nima qilinadi va qaysi fayllar: `tools.py build_site` bilan sayt qurish va brauzerda nav orqali ichki sahifaga o'tish (skrinshot).

### 75.7 Yakunlash
Nima qilinadi va qaysi fayllar: `.deep-plan/{DEBUG,PROGRESS,TEST}.md` hujjatlari, `gate.py scan`+`verify`, commit va push, CI kuzatuvi.


## 77. three.js sahnalari: uch xil haqiqiy 3D dunyo (2026-12-13)

### 77.1 three.js vendor
Nima qilinadi va qaysi fayllar: `backend/assets/vendor/three.min.js` (0.160.0, UMD) repo ichida saqlanadi va har saytga `assets/vendor/three.min.js` bo'lib chiqadi.

### 77.2 Sahna skripti
Nima qilinadi va qaysi fayllar: `backend/assets/scene3d_three.js` — `data-variant` bo'yicha uch sahna: `particles` (2600 nuqta + torus), `city` (InstancedMesh binolar, scroll flyover), `knot` (TorusKnot + wireframe, scroll zoom).

### 77.3 Ulash
Nima qilinadi va qaysi fayllar: `backend/site_builder.py` `build_site_files` — `data-variant` (brand|niche|layout hash), `extra_scripts` (three → sahna → motion → scene3d), `files` ga ikkala fayl, `site_quality` ga `three` bloki.

### 77.4 Fallback
Nima qilinadi va qaysi fayllar: `backend/site_builder.py` `SCENE3D_JS` — `canvas.dataset.three === '1'` bo'lsa raw WebGL chizmaydi (ikki sahna ustma-ust tushmasin).

### 77.5 Testlar
Nima qilinadi va qaysi fayllar: `backend/tests/test_site_three.py` — three fayllari mavjud, variantlar 3 xil, guard bor, CDN havolasi yo'q, quality.three to'g'ri.

### 77.6 Jonli tekshiruv
Nima qilinadi va qaysi fayllar: `tools.py build_site` + Playwright probe — `dataset.three=1`, `frames>0`, `scrollProgress` o'zgaradi, konsol xatosi yo'q.

### 77.7 Yakunlash
Nima qilinadi va qaysi fayllar: `.deep-plan/{DEBUG,PROGRESS,TEST}.md`, `gate.py scan`+`verify`, commit, push, CI kuzatuvi.


## 78. Studio dizayni va 3D model yaratish: 5 soatlik mukammal reja (2026-12-13)

Foydalanuvchi: "dizaynni tog'irla, studio to'liq tayyor emas, 5 soatlik mukammal reja tuz, 3D model yaratish ham". Foydalanuvchi uxlaydi — reja tasdiqlangan deb bajariladi, har bosqich alohida commit bilan.

### 78.1 3D model generatori (90 daqiqa)
Nima qilinadi va qaysi fayllar: `backend/model_gen.py` — parametrik GLB yozuvchi (kub, stul, vaza, robot); `backend/tools.py` ga `model_create` tool; `backend/tests/test_model_gen.py`.
Tugash sharti: `pytest tests/test_model_gen.py` yashil, GLB fayl `inspect_model_file` bilan o'qiladi (triangle > 0), tool JSON qaytaradi.
Eng sodda variant: faqat kub + stul, keyin vaza.

### 78.2 Studio dizayn tizimi (120 daqiqa)
Nima qilinadi va qaysi fayllar: `frontend/src/app/globals.css` — spacing/radius/type scale tokenlari, karta va jadval uslublari; `MetricsView.tsx`, `ProjectsView.tsx`, `SitesView.tsx` da bir xil karta/bo'sh holat/loading.
Tugash sharti: `tsc`, `lint`, `build` yashil; skrinshotlarda bir xil ritm va kontrast.
Eng sodda variant: faqat tokenlar + kartalar.

### 78.3 Studio to'liqligi (60 daqiqa)
Nima qilinadi va qaysi fayllar: `SitesView.tsx` (saqlashdan keyin preview yangilash), `ProjectsView.tsx` (bo'sh holat, xato), `MetricsView.tsx` (skelet), `page.tsx` (klaviatura bilan bo'lim almashish).
Tugash sharti: Playwright probelar yashil, klaviatura bilan menyu ishlaydi.
Eng sodda variant: faqat bo'sh holatlar.

### 78.4 Tekshiruv (45 daqiqa)
Nima qilinadi va qaysi fayllar: `backend/ui_*.js` probelar, `site_three_probe.js`, to'liq `pytest`, `tsc/lint/build`, skrinshotlar.
Tugash sharti: hamma probe yashil, suite yashil, skrinshotlar ko'rilgan.
Eng sodda variant: mavjud probelar bilan.

### 78.5 Hujjat va yetkazish (30 daqiqa)
Nima qilinadi va qaysi fayllar: `.deep-plan/{DEBUG,PROGRESS,TEST}.md`, `gate.py scan`+`verify`, commit+push, CI kuzatuvi.
Tugash sharti: gate verify OK, CI 6/6 yashil.
Eng sodda variant: bitta commit.


## 80. Lokal AI 3D adapteri: Meshy'siz model generatsiyasi (2026-12-15)

### 80.1 Wrapper skript
Nima qilinadi va qaysi fayllar: `backend/ai3d/generate.py` — `--backend/--image/--prompt/--out`, `AI3D_DRY` dry rejim, `AI3D_HOME`/`AI3D_PYTHON`/`AI3D_TIMEOUT`, stdout bitta JSON.

### 80.2 Conduit provayder zanjiri
Nima qilinadi va qaysi fayllar: `backend/tools.py` `tool_create_model` — `AI3D_BACKEND` bo'lsa wrapper, aks holda `model_gen` parametrik zaxira; `provider` maydoni.

### 80.3 Oflayn testlar
Nima qilinadi va qaysi fayllar: `backend/tests/test_ai3d_adapter.py` — dry GLB, env dry, noma'lum backend, rasm/skript yo'qligi, tool fallback va `provider=ai3d`.

### 80.4 Hujjat
Nima qilinadi va qaysi fayllar: `docs/AI_3D_LOKAL.md` — GPU talablari, o'rnatish, shartnoma, env o'zgaruvchilari, qabul ro'yxati (yozilgan).

### 80.5 Tekshiruv
Nima qilinadi va qaysi fayllar: `pytest tests/test_ai3d_adapter.py` va to'liq to'plam; `gate.py scan`/`verify`.

### 80.6 Yetkazish
Nima qilinadi va qaysi fayllar: commit, push, CI kuzatuvi, `.agents` yozuvlari.


## 81. Ijara GPU (remote) rejimi: narx hisobi bilan (2026-12-15)

### 81.1 Remote adapter
Nima qilinadi va qaysi fayllar: `backend/ai3d/remote.py` — `POST /jobs`, `GET /jobs/<id>`, GLB yuklab olish, `gpu_minutes` va `cost_usd` hisobi.

### 81.2 CLI integratsiyasi
Nima qilinadi va qaysi fayllar: `backend/ai3d/generate.py` da `--backend remote` (ichki backend `AI3D_REMOTE_BACKEND`, default `trellis`).

### 81.3 Conduit zanjiri
Nima qilinadi va qaysi fayllar: `backend/tools.py` `tool_create_model` — `AI3D_BACKEND=remote` bo'lsa remote, xato bo'lsa `model_gen` zaxirasi (o'zgarish talab qilmaydi, mavjud zanjir ishlaydi).

### 81.4 Testlar (GPU'siz)
Nima qilinadi va qaysi fayllar: `backend/tests/test_ai3d_remote.py` — soxta HTTP ishchi bilan kontrakt, narx hisobi, xato holatlari.

### 81.5 Hujjat
Nima qilinadi va qaysi fayllar: `docs/AI_3D_LOKAL.md` ga "GPU hisobiga ishlash (remote)" bo'limi — endpointlar, env'lar, narx, xavfsizlik.

### 81.6 Yakunlash
Nima qilinadi va qaysi fayllar: `.deep-plan/{DEBUG,PROGRESS,TEST}.md`, `gate.py scan`+`verify`, commit+push, CI kuzatuvi.


## 82. Model kutubxonasi va 3D ko'ruvchi (2026-12-15)

### 82.1 Model fayllarini sanash
Nima qilinadi va qaysi fayllar: yangi `backend/models_store.py` — `workspaces/<agent>/**.glb` fayllarini topadi, GLB sarlavhasidan triangle/vertex sonini o'qiydi, `list_models()` va `get_model(rel_path)` beradi.

### 82.2 API
Nima qilinadi va qaysi fayllar: `backend/main.py` ga `GET /api/models` (ro'yxat) va `GET /api/models/file?path=` (GLB baytlari, `safe_join` bilan) qo'shiladi.

### 82.3 Testlar
Nima qilinadi va qaysi fayllar: yangi `backend/tests/test_models_store.py` — ro'yxat, triangle soni, traversal rad etilishi, API 200/400.

### 82.4 Studio ko'ruvchi
Nima qilinadi va qaysi fayllar: yangi `frontend/src/components/ModelsView.tsx` — ro'yxat + WebGL ko'ruvchi (GLB JSON/BIN chunk'ini brauzerda o'qiydi, POSITION/indices bilan aylanuvchi model), `page.tsx` menyusiga "Modellar".

### 82.5 Tekshiruv
Nima qilinadi va qaysi fayllar: `pytest`, `tsc`, `lint`, `build`, Playwright probe `backend/ui_models_probe.js`, to'liq suite.

### 82.6 Yakunlash
Nima qilinadi va qaysi fayllar: `.deep-plan/{DEBUG,PROGRESS,TEST}.md`, `gate.py scan`+`verify`, commit, push, CI.


## 83. Video subagentlar: kirish fayllari, kontrakt va byudjet (2026-12-16)

### 83.1 Kirish papkasi
Nima qilinadi va qaysi fayllar: `backend/workspace_manager.py` ga `get_inputs_dir()` (`workspaces/_inputs`, avtomatik yaratiladi) va `resolve_input(name)` (faqat nom -> `_inputs` ichida xavfsiz yo'l).

### 83.2 Video kontrakt
Nima qilinadi va qaysi fayllar: `backend/agent_contract.py` ga video agentlar uchun aniq kontrakt (ffmpeg `xfade`, `libx264`, `yuv420p`, 24 fps, >=2 s, fayl nomi) qo'shiladi; `subagents/editor/inner.md` va `subagents/animator/inner.md` ga qisqa eslatma.

### 83.3 Byudjet
Nima qilinadi va qaysi fayllar: `subagents/editor/app.json` `timeout_seconds: 900`, `subagents/animator/app.json` `timeout_seconds: 600`.

### 83.4 tools.video_render kirishni topadi
Nima qilinadi va qaysi fayllar: `backend/tools.py` `tool_video_render` da nisbiy kirish yo'li topilmasa `workspace_manager.get_inputs_dir()` dan qidiriladi; xato xabari aniq bo'ladi.

### 83.5 Testlar
Nima qilinadi va qaysi fayllar: `backend/tests/test_video_inputs.py` (papka yaratilishi, resolve, traversal rad) va `backend/tests/test_video_contract.py` (kontrakt matni, byudjetlar).

### 83.6 Yakunlash
Nima qilinadi va qaysi fayllar: to'liq suite, `.deep-plan` hujjatlari, `gate.py scan`+`verify`, commit, CI.


## 85. 5 soatlik avtonom reja: plagin, fon operatori, diagnostika (2026-12-13)

Maqsad: foydalanuvchi uxlayotganda uzluksiz, o'lchanadigan ish. Har qadam test va dalil bilan.

### 85.1 Deep-plan plagini: fayl ro'yxati solishtiruvi
Nima qilinadi va qaysi fayllar: `C:\Users\Kapitan\.config\opencode\skills\deep-plan\scripts\gate.py` — `verify` har qadamdagi "qaysi fayllar" ro'yxatini `git diff --name-only` bilan solishtiradi; mos kelmasa ogohlantiradi (`--strict-files` bilan xatoga aylanadi).

### 85.2 Deep-plan plagini: `--json` va CI job
Nima qilinadi va qaysi fayllar: `gate.py` `status`/`verify` uchun `--json` chiqishi; `.github/workflows/ci.yml` ga `deep-plan` jobi (`gate.py verify --json`).

### 85.3 Deep-plan plagini: o'z testlari
Nima qilinadi va qaysi fayllar: `deep-plan/tests/test_gate.py` — `record` (PASS/FAIL), `verify` evidence talabi, `--legacy`, sir skani, `log` sinovlari; CI'da ishga tushadi.

### 85.4 Fon operatori (ko'rinmas kursor) 1-bosqich
Nima qilinadi va qaysi fayllar: `backend/ui_operator.py` — Playwright asosida `ui_click/ui_type/ui_scroll/ui_wait/ui_screenshot` API va har qadam skrinshotini `workspaces/operator/<task>/` ga yozish; `backend/tests/test_ui_operator.py`.

### 85.5 Fon operatori 2-bosqich
Nima qilinadi va qaysi fayllar: `backend/operator_agent.py` — maqsad -> screenshot -> amal -> yangi screenshot tsikli, to'xtatish tugmasi va chegara; `GET/POST /api/operator` (main.py), `backend/tests/test_operator_agent.py`.

### 85.6 Diagnostika hisoboti
Nima qilinadi va qaysi fayllar: `docs/SESSION_DIAGNOSIS.md` — ushbu sessiya nega cho'zilgani (takroriy qayta qurish, kontekst limiti, avval kod keyin tasdiq), `diagnosing-superpowers` uslubida path:line dalillar bilan.

### 85.7 Tekshiruv va yetkazish
Nima qilinadi va qaysi fayllar: pytest (to'liq to'plam), `gate.py scan`+`verify`, hujjatlar (DEBUG 85, PROGRESS 59, TEST), commit+push, CI kuzatuvi, yakuniy hisobot.

## 86. Wave: qo'shimcha — embed, test izolyatsiyasi, bog'liqlik (2026-12-13)

Kontekst: bugungi tarqatish ishi (61–62-bo'limlar) 1-band va 2-bandni yopdi. To'liq to'plam
**830 passed / 7 failed** berdi (237.22s). Quyidagi reja shu 7 yiqilishni va PROGRESS'dagi
qolgan 2 bandni (58.7, 60.6) yopadi.

### 86.1 To'plamni yashil qilish (bloklovchi)
Nima qilinadi va qaysi fayllar: `backend/tests/test_serve_app.py` — fake psutil'ga `process_iter`
qo'shish (supervisor o'ldirish yo'li); `serve.py` va `backend/inputs_store.py` dagi jim
`except OSError: pass` larni log/izoh bilan almashtirish (`test_no_silent_except` talabi);
`test_agent_universality::test_figma_local_fallback_without_token`,
`test_offline_integrations::test_figma_local_spec_has_frames_and_tokens` va
`test_mcp::test_mcp_run_and_get_task` ni izolyatsiyada qayta yugurib **ildiz sababini** aniqlash
(DEBUG.md ga 5 maydon bilan yozish) va tuzatish.

Tugash sharti: `pytest backend` → **0 failed**; har yiqilish uchun DEBUG yozuvi (sabab + dalil);
tuzatishlar regressiya testi bilan qulflangan.

Eng sodda variant: fake'ga `process_iter=lambda attrs: []`; jim exceptlarni `LOGGER.debug` ga
o'tkazish; figma/mcp testlarini alohida modulda yugurib, muhit yoki kod ekanini ajratish.

### 86.2 Saytda 3D model embed — 401 muammosi (58.7)
Nima qilinadi va qaysi fayllar: `backend/site_builder.py` — sayt yozilayotganda model faylini
`assets/models/<nom>.glb` ga nusxalash va `site.json`/`brief` ga `model` yozish;
`backend/assets/scene3d_three.js` — `model` variantida avval nisbiy `assets/models/*.glb` ni
yuklash, `/api/models` faqat studio ichida zaxira; `backend/site_quality` — `models` bloki
(count/bytes/source); `backend/tests/test_sites_model_embed.py` yangi testlar.

Tugash sharti: nashr sayti (`static/sites/<slug>/`) `file://` yoki statik server orqali ochilganda
model ko'rinadi, `/api/models` 401 bo'lsa ham; `quality.models.count >= 1`; testlar yashil.

Eng sodda variant: `shutil.copyfile` bilan bitta GLB nusxasi + `<canvas data-model="assets/models/x.glb">`
va JS'da nisbiy `fetch`.

### 86.3 Bog'liqlik va import nazorati
Nima qilinadi va qaysi fayllar: `backend/tests/test_dependencies.py` — `requirements.txt` dagi har
paket import qilinadi, `TOOL_SPECS` dagi tool'lar `tools` modulida mavjudligi va `api` routerlari
import bo'lishi tekshiriladi; `python-multipart` allaqachon requirements'ga qo'shilgan (62.2).

Tugash sharti: test yangi paket qo'shilib requirements'ga yozilmasa yiqiladi (mutation bilan
tasdiqlanadi); CI'da `pip install -r` dan keyin 0 ImportError.

Eng sodda variant: ro'yxatni `requirements.txt` dan o'qib `importlib.import_module` (nom→modul
xaritasi bilan) va `pkgutil` bilan tool spec tekshiruvi.

### 86.4 Studio'da logo yuklash (60.6)
Nima qilinadi va qaysi fayllar: `backend/main.py` — `POST /api/sites/{slug}/logo` (multipart,
`inputs_store.safe_filename`, faqat png/jpg/webp/svg, hajm chegarasi), `site_store` orqali
`write_site(logo_path=...)` qayta yozish; `frontend/src/components/SitesView.tsx` — kartada
"Logo yuklash" tugmasi va xato holati; `backend/tests/test_sites_logo_api.py`.

Tugash sharti: yuklangan logo saytga nusxalanadi (`assets/brand/logo.png`), `site.json` da
ko'rinadi, noto'g'ri tur 400; UI guard testi.

Eng sodda variant: mavjud `inputs_store.save_upload` ni vaqtinchalik papkaga ishlatib,
`site_store.save_spec` + `write_site(logo_path=...)` chaqirish.

### 86.5 Yakun
Nima qilinadi va qaysi fayllar: to'liq pytest, `tsc`/`lint`/`build`, dist qayta yig'ish
(`scripts/build_app.py`) + exe `--check`/qabul sinovi, `gate.py scan`+`verify`, PROGRESS/TEST/DEBUG,
commit+push, CI 6/6 kuzatuvi.

Tugash sharti: pytest 0 failed; `--check` `{ok:true}`; `gate.py verify` OK; CI 6/6; PROGRESS'da
58.7 va 60.6 yopilgan.

Eng sodda variant: mavjud skriptlarni ketma-ket yugurish; yangi vosita yozmaslik.


## 87. Wave: Operator — LLM planner + UI (band 3), engine = opencode (2026-12-13)

Operator qarori: agentlar paneli uchun engine — **opencode CLI**. Tekshirildi:
`opencode run --format json --model "opencode/big-pickle"` → JSONL (`step_start`/`text`/`step_finish`),
javob 1 s, cost 0; `--file` bilan skrinshot biriktirish mumkin. `agents.json` da `opencode` va
`opencode_agent` yozuvlari bor.

### 87.1 Planner yadrosi (LLM'siz, deterministik)
Nima qilinadi va qaysi fayllar: `backend/operator_planner.py` — `build_prompt(goal, shot, history)`,
`parse_action(text)` (`ui_operator.normalize_action` bilan validatsiya, `DONE` → `None`),
`extract_text(jsonl)` (`--format json` oqimidan matn), `build_command(...)` (`--format json`,
`--model`, `--file`); `backend/tests/test_operator_planner.py`.

Tugash sharti: 10+ test yashil — fence'langan JSON, buzuq JSON, `DONE`, noma'lum amal, tarix
cheklovi, `--file` faqat fayl mavjud bo'lsa.

Eng sodda variant: qo'lda JSON skaner (birinchi `{` dan moslashuvchi `}` gacha) + `json.loads`.

### 87.2 API va fon halqasi
Nima qilinadi va qaysi fayllar: `operator_planner.make_planner(goal, session, engine_key, model,
timeout)` — `opencode run` ni subprocess bilan chaqiradi; `backend/main.py` —
`POST /api/operator/goal` (fon `asyncio.to_thread`, stop-file) va `POST /api/operator/{session}/stop`;
xato `planner_error` sifatida qaytadi (jim yopilmaydi).

Tugash sharti: `operator_agent.run` haqiqiy opencode bilan 1-2 qadam bajaradi; `steps.jsonl` da
`action`+`shot`; stop fayl ishlaydi; endpoint testlari `TestClient` bilan.

Eng sodda variant: mavjud `operator_agent.run(goal, planner, stop_file=...)` ni o'zgartirmasdan
ishlatish; stop faylni endpoint yaratadi.

### 87.3 UI: "Operator" bo'limi
Nima qilinadi va qaysi fayllar: `frontend/src/components/OperatorView.tsx` — maqsad maydoni,
"Boshlash"/"To'xtatish", 2 s poll bilan qadam jurnali (amal, vaqt, skrinshot havolasi);
`page.tsx` menyusiga "Operator" bandi; UI guard testi.

Tugash sharti: `tsc` 0; sahifa render bo'ladi; boshlanganda qadamlar jonli chiqadi; to'xtatish ishlaydi.

Eng sodda variant: mavjud `SitesView` uslubidagi oddiy karta + `useEffect` poll.

### 87.4 Demo va mezon
Nima qilinadi va qaysi fayllar: `scripts/operator_demo.py` — "Saytlar bo'limiga o'tib yangi sayt yarat"
maqsadi bilan `operator_agent.run`; `docs/OPERATOR.md`.

Tugash sharti: demo 10 qadam ichida maqsadga yetadi (skrinshotlar + `steps.jsonl` dalil) yoki
halol FAIL sababi qayd etiladi.

Eng sodda variant: LLM faqat "keyingi 1 amal" beradi; refleks qatlami keyingi wave'ga qoldiriladi.


## 88. KATTA REJA — mahsulotni "release" darajasiga chiqarish (2026-12-13)

Asos: `docs/PROJECT_MAP.md` (o'lchangan xarita). Maqsad — ilova nafaqat ishlaydigan, balki
**takror ishlab chiqariladigan va qo'llab-quvvatlanadigan** mahsulot bo'lsin. Har band
o'lchanadigan tugash sharti bilan. Vaqt taxminlari — bitta operator (men) uchun.

### FAZA A — Ishonch poydevori (2–3 kun)

A1. **Test izolyatsiyasi guard.** `backend/tests/test_repo_untouched.py`: sessiya boshida
`git status --porcelain` snapshot, oxirida solishtirish; `static/sites`, `workspaces`, `config/`
o'zgarsa FAIL. Fayllar: yangi test + conftest hook. Tugash: ataylab yozadigan test qo'shilsa
guard FAIL beradi (mutatsiya bilan tasdiqlanadi). ~3 soat.

A2. **Release darvozasi.** `scripts/release.py`: `pytest → tsc → lint → next build → build_app.py →
exe --check → gate.py verify`; har qadam vaqti va natijasi JSON'ga. Bitta buyruq, bitta xulosa
(`{ok:true}`). Tugash: toza klonda `python scripts/release.py` 0/1 qaytaradi va hisobot beradi. ~4 soat.

A3. **CI gigienasi.** `actions/checkout@v5`, `setup-python@v6`, `setup-node@v5`; Python
**3.12 + 3.14** matritsasi; `concurrency` (eski run bekor); pip/npm cache. Tugash: 6 job ikkala
Python versiyasida yashil; ogohlantirish 0. ~2 soat.

A4. **Bitta instansiya.** `serve.py` da mutex (`QSharedMemory`/lockfayl): ikkinchi nusxa ishga
tushsa "allaqachon ishlayapti" + mavjudini fokuslaydi. Tugash: ikki marta ishga tushirish testi;
ikkinchisi exit 2 va aniq xabar. ~2 soat.

A5. **Jim except lint qoidasi.** `test_no_silent_except` ni ruff `BLE001/S110` bilan tenglashtirish;
`serve.py` (backend'dan tashqarida) ham qamrab olinadi. Tugash: qoida buzilsa test yiqiladi; kod toza. ~2 soat.

A6. **Holatni persist qilish.** `OPERATOR_RUNS` va WS ro'yxatlarini DB'ga (`runs` jadvali) yozish;
restartdan keyin "INTERRUPTED" deb tiklash. Tugash: restart testi — yarim qolgan run
`interrupted` bo'lib ko'rinadi, soxta "running" qolmaydi. ~4 soat.

### FAZA B — Operator (band 3 ni yopish) (2–3 kun)

B1. **Model fallback + cooldown.** `operator_planner`: model zanjiri
(`nemotron-vl → gemini-flash → …`), bo'sh oqim (kvota) aniqlansa keyingi modelga o'tish,
`CONDUIT_OPERATOR_MODELS` env. Tugash: bo'sh javob simulyatsiyasida ikkinchi model ishlatiladi (test). ~3 soat.

B2. **Qadam telemetriyasi.** `steps.jsonl` ga `model`, `seconds`, `tokens`, `attempt` yozish.
Tugash: har qadamda to'liq yozuv; `GET /api/operator/steps` shu maydonlarni qaytaradi. ~2 soat.

B3. **Jonli demo (87.4).** "Saytlar bo'limiga o'tib yangi sayt yarat" — 10 qadam ichida;
skrinshotlar + `steps.jsonl` dalil. Tugash: PASS yoki halol FAIL sababi (model kvotasi) yoziladi. ~3 soat.

B4. **Operator UI 2.0.** Skrinshot thumbnail, run tarixi (oxirgi 5), "To'xtatish" darhol,
xato bannerida model nomi. Tugash: `tsc` 0, guard test, qo'lda tekshiruv. ~4 soat.

B5. **Xavfsizlik byudjeti.** Sessiya uchun maksimal vaqt (masalan 10 daq) va maksimal qadam;
`goto` faqat lokal; amallar allowlist'i maqsadga qarab. Tugash: byudjet oshsa run avtomatik to'xtaydi (test). ~2 soat.

### FAZA C — Mahsulot to'liqligi (4–5 kun)

C1. **Onboarding.** Birinchi ishga tushirishda: engine holati, token, port, "Birinchi vazifa"
tugmasi; xato bo'lsa aniq sabab. Tugash: yangi foydalanuvchi 2 daqiqada PASS oladi (qo'lda stsenariy). ~5 soat.

C2. **Model galereyasi.** `models_store`: yuklash/o'chirish/eksport, preview thumbnail,
saytga biriktirish. Tugash: 3 amal API + UI, testlar. ~5 soat.

C3. **Sayt muharriri.** Spec editor + logo + model bir joyda; publish preview; rollback (oxirgi 3 versiya). Tugash: tahrir → publish → rollback testi. ~6 soat.

C4. **Hujjat yakuni.** README (o'rnatish/ishlatish/cheklovlar), `docs/RELEASE_NOTES.md`,
`docs/TROUBLESHOOTING.md`. Tugash: hujjatlar `PROJECT_MAP` bilan ziddiyatsiz; havolalar ishlaydi. ~3 soat.

### FAZA D — Tarqatish va release (3–4 kun)

D1. **Installer.** Inno Setup: `ConduitStudioSetup-<versiya>.exe`, `%LOCALAPPDATA%\NexusStudio`
ga o'rnatish, ish stoli yorlig'i, unininstall. Tugash: toza mashinada o'rnatish → ishga tushirish → PASS. ~6 soat.

D2. **Versiya va yangilanish.** `BUILD_INFO.json` + `GET /api/version`; GitHub Releases'dan
`update.json` (sha256 bilan) va "yangilanish bor" banneri. Tugash: eski versiyada banner chiqadi. ~4 soat.

D3. **Imzo/SmartScreen.** Sertifikat bo'lsa signtool; bo'lmasa README'da aniq ogohlantirish +
`sha256` nashr. Tugash: hujjat + release skriptida qadam. ~2 soat.

D4. **Portable rejim.** `--portable` (config/workspaces exe yonida) va o'rnatilgan rejim
(`%LOCALAPPDATA%`). Tugash: ikkala rejimda `--check` yashil. ~3 soat.

### FAZA E — Unumdorlik va xarajat (2–3 kun)

E1. **LLM xarajati.** Operator promptini 27k → <8k tokenga tushirish (qisqa ko'rsatma, tarix
deltasi), `--session` bilan kontekst qayta ishlatish. Tugash: o'lchangan token soni 3x kamayadi. ~4 soat.

E2. **DB gigienasi.** Operator qarori: **retention YO'Q** (loglar tarixi qoladi). Faqat
indeks auditi, `VACUUM`, `ANALYZE` va `metrics` endpoint; DB hajmi/so'rov vaqti oldin-keyin
o'lchanadi. Tugash: sekin so'rovlar ro'yxati va ular uchun indeks; hajm o'zgarishi qayd etiladi. ~3 soat.

E3. **Frontend yuklanishi.** Kod bo'linishi (sites/operator/models lazy), bundle hajmi o'lchovi.
Tugash: birinchi yuklash JS 20% kamayadi. ~4 soat.

### FAZA F — Xavfsizlik va sifat (2–3 kun)

F1. **Audit.** Token rotatsiyasi (`POST /api/tokens/rotate`), path traversal testlari (models/file,
inputs), SSRF guard (sayt generatori tashqi URL), upload fuzz (kengaytma/magic/hajm). Tugash: har biri uchun test. ~5 soat.

F2. **Nashr saytlari XSS.** Generator chiqishini sanitizatsiya testlari (inline script, `on*`),
CSP sarlavhasi statik serverda. Tugash: XSS payload'lari neytrallanadi (test). ~3 soat.

F3. **Backup/restore.** `scripts/backup.py` — DB + workspaces + config arxivi, `--restore`
bilan tiklanish. Tugash: backup → o'chirish → restore → `--check` yashil. ~3 soat.

F4. **Fuzz/robustlik.** GLB parser, `inspect_model_file`, site_quality uchun buzuq fayl testlari. Tugash: 20 ta buzuq namunada yiqilish yo'q. ~2 soat.

### TARTIB VA CHECKPOINT'LAR

1-hafta: **A** (A1→A2→A3→A4→A5→A6) — "ishonchli poydevor" checkpoint: release.py ishlaydi, CI toza.
2-hafta: **B** + **C1** — "operator va onboarding" checkpoint: demo PASS + yangi foydalanuvchi oqimi.
3-hafta: **C2–C4** + **D1–D2** — "mahsulot + installer" checkpoint.
4-hafta: **D3–D4**, **E**, **F** — "release candidate" checkpoint.

Har band uchun: kod → test → `release.py` → commit → CI; PROGRESS/DEBUG yangilanadi.
"Tayyor" faqat `release.py` `{ok:true}` va CI 6/6 bergach.

### QABUL MEZONI (release)

- `pytest` 0 failed; `tsc` 0; lint toza; `next build` OK
- `dist` yig'iladi, `--check` `{ok:true}`, `task PASS` (frozen exe)
- Installer toza mashinada ishlaydi; versiya banneri ishlaydi
- Operator demo PASS (10 qadam) yoki hujjatlashtirilgan kvota cheklovi
- `gate.py verify` OK

### TAKLIF (foydalanuvchi tasdig'i kerak)

- D3 imzo: sertifikat yo'qligi sababli faqat hujjat + sha256 — tasdiqlansa shu qamrovda qoladi.
- C2 model galereyasi va C3 rollback — hajmi katta; agar 1-hafta natijasi yaxshi bo'lsa, keyingi
  sprintga surish mumkin.
- E2 retention muddati (30 kun) — Operator tasdig'i kerak (tarixiy loglar o'chadi).

### 88.A6/A7 — 2026-12-15: operator persistence yakuni + CI yashil (6 soatlik reja, 1–2 blok)

Nima qilinadi va qaysi fayllar: `backend/tests/conftest.py` (`_git_fingerprint`: `status:` va `diff:` uchun sentinel faqat `returncode==0` da, git xatosida `error:git:<rc>` + fail-loud), `backend/tests/test_repo_untouched.py` (`tmp_path` da haqiqiy `git init` fixture bilan deterministik test), `backend/database.py` + `backend/main.py` + `backend/tests/test_operator_persistence.py` (88-A6: lifespan wiring testi, alohida DB, tartib asserti, SCHEMA_VERSION qaydi), `.deep-plan/{PROGRESS,DEBUG}.md`, selektiv `git add` + bitta push.

Tugash sharti: lokal to'liq `pytest backend/tests -q` 0 failed; toza `git worktree` da `test_repo_untouched` yashil (sentinel'siz holat ham, `git init` fixture ham); bitta push'dan keyin CI 6 job (backend, voice, backend-windows, frontend, ui, setup) `success` yoki aniq log'langan sabab.

Eng sodda variant: sentinel qator (`status:--porcelain:<clean>`, `diff:--numstat:<clean>`) + `git init` fixture; 88-A6 uchun bitta qo'shimcha lifespan testi.

## 89. 3D model yaratish: 10/10 darajaga chiqarish (2026-12-15, Operator tasdig'i)

Maqsad: 3D model yaratish quvurini o'lchanadigan 10 mezonga yetkazish (hozir 3.8/10).
Muhit o'lchandi: GTX 1080 Ti 11 GB, Xeon 14 yadro, 32 GB RAM, C: 29.7 GB bo'sh,
WSL2 Ubuntu 26.04 ichida GPU ko'rinadi (`nvidia-smi -L`), Windows'da MSVC yo'q.

### 89.1 Mezonlar (rubric)
Nima qilinadi va qaysi fayllar: `docs/3D_RUBRIC.md` — 10 mezon, har biriga o'lchov buyrug'i/testi; holat ustuni.
Tugash sharti: 10 mezon yozilgan, har birida o'lchov usuli va joriy holat (`[x]`/`[ ]`) ko'rsatilgan.
Eng sodda variant: bitta jadval: mezon | o'lchov | dalil.

### 89.2 Lokal AI 3D (WSL + TripoSR)
Nima qilinadi va qaysi fayllar: WSL'da python3.11 (uv) + torch cu121 + TripoSR; `backend/ai3d/wsl_bridge.py`
(Windows -> WSL yo'l ko'prigi), `backend/ai3d/generate.py` (backend `triposr`), env: `AI3D_HOME`,
`AI3D_PYTHON`, `AI3D_BACKEND`.
Tugash sharti: rasm -> haqiqiy GLB (triangles > 1000), o'lchangan vaqt; `generate.py --status` da
`triposr.present=true`; GPU ishlatilgani logda ko'rinadi.
Eng sodda variant: TripoSR `run.py` ni subprocess bilan chaqirish (mavjud shartnoma).

### 89.3 Mesh QC: validatsiya, LOD, material
Nima qilinadi va qaysi fayllar: `backend/ai3d/postprocess.py` (AI venvda `trimesh`) — triangles/bbox/NaN
tekshiruvi, decimation (2 LOD), normallar, material; Conduit tomonida `backend/ai3d/mesh_qc.py`.
Tugash sharti: buzuq mesh rad etiladi (aniq sabab bilan), 2 LOD chiqadi, GLB material/vertex-color
bilan saqlanadi; testlar yashil.
Eng sodda variant: `trimesh.load` + `simplify_quadric_decimation` + `export(glb)`.

### 89.4 Integratsiya va dalil
Nima qilinadi va qaysi fayllar: `tools.tool_model_create` (ai3d -> parametrik fallback), `/api/models`,
sayt embed; `.deep-plan/{TEST,DEBUG,PROGRESS}.md`.
Tugash sharti: model kutubxonada ko'rinadi va yuklab olinadi, saytga embed 200, to'liq pytest yashil,
CI 6/6 yashil.
Eng sodda variant: mavjud `_embed_site_model` va `models_store` yo'llarini qayta ishlatish.

## 92. Sifat rejasi: 3D, sayt, dizayn — ekspert darajasi (2026-12-16)

### DEEPX — o'lchangan faktlar (tahlil, kod emas)

Maqsad: "vaqt emas, sifat". Hozirgi natijalar o'lchandi:
- 3D render (task_6a346255): vizual baho — havaskor: materiallar plastik, soya/AO zaif, joinery yo'q, fon diagonali qattiq, kompozitsiya bo'sh. GLB 14 mesh / 158 uchburchak / 16 464 B. `model_gen` stul 72 uchburchak (5.3 ms), `subsurf`/`bevel`/`smooth` umuman yo'q.
- `app_adapter.build_blender_headless_script`: HDRI yo'q (world 0.02,0.02,0.03), `view_transform` o'rnatilmaydi (AgX emas), EEVEE `use_raytracing`/`use_shadows` yoqilmaydi, zaxira 3 AREA chiroq, tekis fon.
- Sayt (zafar-osh-markazi): `copy_source: template`; `assets/` da faqat `art/*.svg` (fotos yo'q); `site_builder.py:2790-2792` da qotib qolgan SaaS matni; nav'da "Aloqa"+"Aloqa sahifasi"; FAQ/features chap yarimda; kontrast past; vizual baho ~7.5/10 (shablon izlari). Shriftlar Google CDN'dan (`site_builder.py:798-800`).
- Designer: SVG frame mockup (108 KB PNG). Routing: "sayt yarat"->scout, "3D model yarat"->inst_blender (kub), "dizayn qil login sahifa"->scout. UI `Window5Workspace.tsx:296-305`: 5 agent, standart "Scout", "auto" yo'q.
- Token: `resource_ledger` 450 (painter) 37 489 token, 447 (slack) 37 138; opencode vazifalari 100-190 ko'rsatadi (hisob to'liq emas).
- Blender 5.2.2 probe: `view_transform='AgX'` ishlaydi; EEVEE Next da `use_raytracing`, `use_fast_gi`, `use_shadows`, `taa_render_samples` bor, `use_gtao` yo'q.
- Tarmoq: Poly Haven API 200, `studio_small_03_1k.hdr` 200; Openverse 200.
- Rasm->3D: TripoSR 61s, 84 160 tri, tekstura yo'q. SF3D ~6 GB VRAM (HF gated), Hunyuan3D-2mini 3-8 GB (low_vram_mode) — sinov uchun.

Tanlangan yechim: uchta qavat — (A) aktivlar (HDRI, shriftlar, foto), (B) kanonik sahna/kompozitsiya retsepti, (C) vizual tanqid halqasi. Har qadam o'lchangan mezon bilan. Ishonch: o'rta-yuqori.

### 92.1 3D studiya sahnasi: HDRI, AgX, yorug'lik, fon

Nima qilinadi va qaysi fayllar: `backend/assets/hdri/studio_small_03_1k.hdr` (Poly Haven, CC0; litsenziya `docs/THIRD_PARTY.md` ga); `backend/app_adapter.py::build_blender_headless_script` — agent skriptidan keyin World ga Environment Texture (HDRI, strength 1.0), `view_settings.view_transform='AgX'` (mavjud bo'lsa), `look` mavjud bo'lsa "AgX - Medium High Contrast", `film_transparent=False`; EEVEE: `use_raytracing=True`, `use_shadows=True`, `use_fast_gi=True`, `taa_render_samples>=64`; MESH floor/backdrop bo'lmasa 20 m kulrang pol qo'shiladi, mavjud bo'lsa tegilmaydi; render meta ga `view_transform`, `hdri`, `raytracing`, `floor` yoziladi. Yangi test `backend/tests/test_bpy_studio_recipe.py`.
Tugash sharti: `blender_headless_exec` bilan yalang'och kub: `render.view_transform=="AgX"`, `render.hdri=="studio_small_03_1k.hdr"`, `render.raytracing is True`, rasm >= 1600x1200, qattiq diagonal fon yo'q (vizual baho), HDRI tashqi tarmoqsiz ishlaydi.
Eng sodda variant: wrapper ga faqat HDRI + AgX + EEVEE raytracing blokini qo'shish.

### 92.2 Geometriya: subsurf, bevel, smooth, material (burchakli shakl yo'q)

Nima qilinadi va qaysi fayllar: yangi `backend/blender_standards.py` — `FINISHING_BLOCK` (bpy kodi: har MESH obyektga `SUBSURF` levels 1/render 2, `BEVEL` width=bbox diagonali*0.006, segments 2, angle 30°, `shade_smooth`, masshtabni apply qilish; floor/backdrop istisno) va `nexus_finish()` yordamchisi (agent skripti eksportdan oldin chaqiradi); `app_adapter.build_blender_headless_script` finishing blokini renderdan oldin, `render` meta ga `finishing={objects, subsurf, bevel, smooth}`; `subagents/sculptor/role.md` va `backend/agent_contract.py` ga "3D sifat shartnomasi": >=8 nomlangan qism, >=3 material (Principled + noise/wave procedural), metr o'lcham, `nexus_finish()` + `export_scene.gltf(export_apply=True)`. Test `backend/tests/test_blender_standards.py`.
Tugash sharti: yalang'och kub skripti: meta `finishing.subsurf==1`, `bevel==1`, `smooth>=1`, renderda qirralar qirqilmagan; "3D stul" vazifasi GLB >= 20 000 uchburchak (avval 158), qism >= 8, material >= 3; `mesh_qc.validate` ok.
Eng sodda variant: faqat wrapperdagi finishing bloki + `export_apply=True` talabi.

### 92.3 3D sifat pasporti va 3 ko'rinishli render

Nima qilinadi va qaysi fayllar: `app_adapter.execute_blender_headless` asosiy renderdan keyin yana 2 burchak render qiladi (`render_three_quarter.png`, `render_side.png` — kamera obyekt markazi atrofida 45° va 90°); natijada `views` ro'yxati va `quality` bloki `{triangles, parts, materials, modifiers, views, engine, hdri, view_transform, resolution, seconds}`; `backend/ai3d/mesh_qc.py::inspect` ga `parts` (mesh soni) qo'shiladi; `backend/tools.py::tool_blender_headless` javobiga `quality`; `evidence_gate` 3D vazifada kamida 2 valid ko'rinishni talab qiladi. Testlar `backend/tests/test_render_views.py`.
Tugash sharti: bitta sculptor vazifasi: 3 ta PNG (>=1280px, blank emas), `quality.views` 3, evidence JSON da pasport; testlar yashil.
Eng sodda variant: faqat hero + side (2 ko'rinish) va quality dict.

### 92.4 Vizual tanqid halqasi (render -> baho -> tuzatish)

Nima qilinadi va qaysi fayllar: yangi `backend/visual_review.py` — `review(image_path, brief, timeout)` ochiq CLI (`opencode run --agent plan --model opencode/nemotron-3.5-super-vl-free --file <img>`) orqali qat'iy JSON `{"score":0-10,"verdict":"accept|revise","defects":[...]}`; CLI yo'q xato bo'lsa `{"error":...}` (jim PASS yo'q); `backend/engine/cli_runner.py` — sculptor/designer vazifasida doer'dan keyin review; `score < 7` (`CONDUIT_VISUAL_MIN_SCORE`, default 7) va urinish < 2 bo'lsa doerga nuqsonlar ro'yxati bilan qayta urinish; yakunda review JSON evidence'ga; `evidence_gate` vizual vazifada review yozuvi bo'lmasa yoki score < 7 bo'lsa PASS bermaydi. Testlar `backend/tests/test_visual_review.py` (stub runner).
Tugash sharti: "3D stul" vazifasi: evidence'da `visual_review` JSON, score >= 7; past ball sinovida (stub) ikkinchi urinish bo'ladi; testlar yashil.
Eng sodda variant: faqat review natijasini evidence'ga yozish va past ballda 1 marta qayta urinish.

### 92.5 Sayt kontenti: nisha matni, shablon so'zlarni yo'q qilish

Nima qilinadi va qaysi fayllar: `backend/site_builder.py` da `NICHES` ga har nisha uchun `note`, `cta_title`, `cta_text`, `features_title`, `features_lede`, `hero_badge` maydonlari; 2790-2792 qatordagi qotib qolgan SaaS matni olib tashlanadi; `GENERIC_COPY` ro'yxati — restoran uchun "birinchi qadam bepul", "24 soat ichida", "reja va aniq taklif"; `site_copy` LLM matni standart yoqiladi (`CONDUIT_SITE_COPY` default 1 — testlarda 0), `copy_source` yoziladi; nav'dagi "Aloqa"+"Aloqa sahifasi" takrori tuzatiladi. Test `backend/tests/test_site_copy_quality.py`.
Tugash sharti: "menga kafe uchun sayt yarat, menyu bilan": `copy_source` LLM (yoki template), `GENERIC_COPY` iboralari 0, CTA "Stol band qilish", nav'da bitta aloqa havolasi; testlar yashil.
Eng sodda variant: faqat hardcoded matnlarni NICHES ga ko'chirish + taqiqlangan iboralar testi.

### 92.6 Sayt fotolari: haqiqiy foto, takror SVG yo'q

Nima qilinadi va qaysi fayllar: `backend/site_images.py` — `CONDUIT_SITE_IMAGES` standarti "web" (tarmoq bor bo'lsa; testlarda "code"); har showcase elementiga o'z so'rovi (nom bo'yicha), bir xil fayl qayta ishlatilmaydi; `backend/site_builder.py` showcase `<img>` (alt, lazy, width/height) va `credits`; `backend/site_art.py` — foto topilmasa har element uchun alohida (nom hash'idan seed) SVG, ro'yxatda 3 xil fayl. Test `backend/tests/test_site_photos_quality.py`.
Tugash sharti: generatsiya: >=3 `<img>` (yoki 3 xil art), `src` takrorlanmaydi, `CREDITS.json` va footer atributsiya bor; vaqt <= 20s; tarmoqsiz rejimda 3 xil SVG.
Eng sodda variant: Openverse so'rovini element nomi va seed bilan farqlash.

### 92.7 Sayt tipografiyasi va kompozitsiyasi

Nima qilinadi va qaysi fayllar: `backend/assets/fonts/` ga WOFF2 (Playfair Display / Inter, OFL — litsenziya fayli bilan), `site_builder.py` `<head>` dan Google Fonts havolalari olib tashlanib `@font-face` + `preload`; FAQ 2 ustun grid, `features` va quote to'liq kenglik markazlashtirilgan; `--muted` token kontrasti >= 4.5 (mavjud `contrast_ratio` bilan); `tools.measure_site_layout` ga `halfEmpty` o'lchovi (bo'lim kontenti konteynerning 50% dan kami va markazlashtirilmagan bo'lsa sanaladi). Testlar `backend/tests/test_site_typography.py`.
Tugash sharti: html'da `fonts.googleapis` 0, mahalliy shrift yuklanadi; `overflow==0`; kontrast ogohlantirishi 0; `halfEmpty==0`; vizual baho >= 8/10.
Eng sodda variant: faqat shriftlarni mahalliylashtirish + FAQ grid.

### 92.8 Designer: HTML mockup (SVG o'rniga)

Nima qilinadi va qaysi fayllar: yangi `backend/design_studio.py` — maqsad matnidan ekranlar (login, dashboard, landing, pricing) HTML/CSS mockup (dizayn tokenlari, real matn, 12 kolonka), Playwright bilan PNG 1600x1000; `backend/tools.py::tool_figma_local_spec` HTML yo'liga o'tadi (Playwright yo'q bo'lsa SVG zaxira); `subagents/designer/role.md` yangilanadi. Test `backend/tests/test_design_studio.py`.
Tugash sharti: "login sahifa dizayni" vazifasi: HTML + PNG 1600x1000, placeholder matn yo'q, vizual baho >= 8/10, evidence'da `render` + `mockup.html`.
Eng sodda variant: site_builder komponentlarini qayta ishlatib bitta sahifa HTML.

### 92.9 Routing va UI: ish taqsimoti

Nima qilinadi va qaysi fayllar: `backend/manager_router.py::route_task` — yangi qoidalar: "sayt", "veb sayt", "landing", "landing page" -> designer; "dizayn", "ui", "mockup", "figma" -> designer; 3D ("3d model", "3d ...", "render") -> sculptor; `inst_blender` faqat aniq primitiv so'ralganda ("kub", "sfera", "silindr", "konus", "torus" + "yarat"); `frontend/src/components/Window5Workspace.tsx` select: `auto` (standart), designer, sculptor, painter, editor, animator, scout, inspector, sentinel; `Window5Workspace.tsx` 87-qatordagi chip va `TaskComposer.tsx` shablonlari moslanadi. Testlar `backend/tests/test_routing_quality.py` (12 maqsad) + `test_ui_navigation_guard.py` yangilanishi.
Tugash sharti: "sayt yarat"->designer, "3D model yarat"->sculptor, "kub yarat"->inst_blender, "dizayn qil login"->designer; UI'da `auto` standart; testlar yashil.
Eng sodda variant: faqat router qoidalari + select ga auto.

### 92.10 Token hisobi (ixtiyoriy, past ustuvorlik)

Operator qarori: token harajati muhim emas — sifat birinchi. Shuning uchun bu qadam faqat hisobning to'g'riligi uchun: `backend/engine/cli_runner.py` — opencode JSONL `step_finish` dan haqiqiy token/cost o'qilib `resource_ledger` ga yoziladi (hozir 100-190 ko'rsatadi); prompt hajmi faqat o'lchanadi va logga yoziladi, qisqartirish shart emas. Testlar `backend/tests/test_token_usage_accounting.py`.
Tugash sharti: opencode vazifasi yozuvi haqiqiy token (sanash +-10%) va hisobotda ko'rinadi; testlar yashil. Prompt qisqartirish talabi yo'q.
Eng sodda variant: faqat JSONL dan token o'qish + o'lchovni logga yozish.

### 92.11a Testlar GPU'siz (qaror, 2026-12-16)

Barcha yangi testlar CPU'da yurishi shart: 92.1-92.3 uchun wrapper matni va meta bo'yicha unit testlar + Blender smoke faqat Blender mavjud bo'lsa (Cycles CPU, 480x360, 16 sample — o'lchandi 1.03s; Blender yo'q muhitda skip, CI'da shunday). `AI3D_GPU_TEST=1` (TripoSR/SF3D, 92.12) — standart to'plamga kirmaydi. 92.4 visual_review testlari stub runner bilan (tashqi LLM chaqirilmaydi). GPU faqat jonli qabul E2E'sida kerak (haqiqiy render va rasm->3D).
Nima qilinadi va qaysi fayllar: yangi testlar `backend/tests/test_bpy_studio_recipe.py`, `test_blender_standards.py`, `test_render_views.py` da `skipif(not blender)` qo'llanadi; GPU talab qiluvchi testlar `AI3D_GPU_TEST` ortida qoladi.
Tugash sharti: GPU'siz (Blender o'rnatilmagan CI kabi) muhitda to'liq `pytest backend/tests -q` 0 failed, GPU testlari skip.
Eng sodda variant: Blender smoke testlarini `pytest.mark.skipif` bilan o'rash, qolganini sof Python test qilish.

### 92.11 Yakuniy tekshiruv va hujjat

Nima qilinadi va qaysi fayllar: to'liq `pytest backend/tests -q`, frontend `tsc`/`lint`/`build`; jonli E2E: (1) UI'dan "3D stul..." -> 3 ko'rinish + review JSON; (2) "kafe uchun sayt" -> foto + mahalliy shrift + skrinshot; (3) "login sahifa dizayni" -> HTML+PNG; `docs/QUALITY.md` (mezonlar va o'lchov buyruqlari); `.deep-plan/{TEST,DEBUG,PROGRESS}.md`; `gate.py verify`; commit+push; CI 6/6.
Tugash sharti: 3 ta E2E dalili (skrinshot + JSON), to'liq to'plam 0 failed, CI 6/6, `gate.py verify` OK.
Eng sodda variant: E2E'larni API darajasida + bitta UI skrinshot.

### 92.12 TAKLIF (foydalanuvchi tasdig'i kerak): rasm->3D sifatini ko'tarish

Hozir TripoSR: 61s, 84 160 tri, tekstura yo'q. Kuchliroq variantlar: Stable Fast 3D (~6 GB VRAM, HF gated — token kerak) yoki Hunyuan3D-2mini (3-8 GB, low_vram_mode). Sinov: bir xil 3 rasmda uchala natija vizual baholanadi va vaqt/VRAM o'lchanadi; g'olib `AI3D_BACKEND` standartiga aylanadi.
Tugash sharti: qiyoslash jadvali (ball, vaqt, VRAM, tri) va bitta tanlov.
Eng sodda variant: faqat SF3D ni sinash, yaxshi bo'lsa backend sifatida qo'shish.

Taxminiy vaqt: 92.1-92.4 — 3 kun; 92.5-92.7 — 2.5 kun; 92.8 — 1 kun; 92.9 — 0.5 kun; 92.10 — 1 kun; 92.11 — 0.5 kun. Jami ~8.5 kun (92.12 alohida, ~0.5-1 kun).


## 93. Asosiy studiya layout v2: chat sidebar, Chat|Terminal panel, 3D ko'rinish doki (2026-12-19)

### Skaner natijasi — hozirgi layout qayerda
- `frontend/src/app/page.tsx` (1064 q): ildiz layout. Workstation uch ustunli qator 850-961: chap ustun `w-60 xl:w-72` (dvigatel chiplari 863-884 + `<Window5Workspace>` 885-919 + `<Window7Profile>` 922-928), markaz `flex-1` (`<Window2Browser>` 939-946), o'ng ustun `w-[380px] lg:w-[480px] xl:w-[560px] 2xl:w-[640px]` (`<Window1Terminal>` 953-960). Topbar `StudioTopBar`, pastda `DesktopStatusBar`; modallar: TaskComposer, AgentChoiceModal, CommandPalette, Evolution, Approvals, Resources, Connections.
- `frontend/src/components/Window2Browser.tsx` (1094 q): markaz paneli. Tablar `jonli|dalil|natija|hisobot|healer|yadro` (state 124-q, tugmalar 346+); `natija` 610-659 — "Ijro Natijasi" + status + Sandbox kartasi. 3D ko'rsatkich va render rasmi bu yerda YO'Q.
- `frontend/src/components/Window1Terminal.tsx` (463 q): o'ng ustundagi PTY terminal — xterm.js + FitAddon + `/ws/terminal` (ticket auth); unmount = dispose (WS yopiladi). Header 341+, output 419, pastda buyruq kiritish + "Yuborish" 427-463.
- `frontend/src/components/Window5Workspace.tsx` (594 q): chap ustundagi Tasklar/Widgetlar/Klonalar ro'yxati (faqat workstation da). `Window7Profile.tsx` (524 q): chap ustun pastidagi profil.
- Backend: `backend/database.py` — SQLite, `SCHEMA_VERSION = 1` (22-q), `schema_meta` (325-334); `backend/main.py` — FastAPI, token `security.SecurityMiddleware` (209-q) orqali; `backend/engine/cli_runner.py::get_engine_status()` (341-q) faqat `available` qaytaradi; `backend/artifacts.py`/`models_store.py` — `/api/artifacts`, `/api/models(/file)`.
- Chatlar (chats) jadvali/API hozir YO'Q; 3D GLB ko'rsatkich ham YO'Q (`frontend/package.json` da three yo'q) — ikkalasi shu reja bilan qo'shiladi.
- CI: pytest, `npm run lint`, `npx tsc --noEmit`, `npm run build`, UI probe `backend/ui_*_probe.js` (sections/modal/terminal...).

### 93.1 Backend: chatlar jadvali, migratsiya va API

Nima qilinadi va qaysi fayllar: `backend/database.py`: `SCHEMA_VERSION` 1 -> 2; migratsiya `schema_meta.version < 2` bo'lganda `chats` (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL DEFAULT '', engine TEXT, pinned INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL) va `chat_messages` (id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL REFERENCES chats(id) ON DELETE CASCADE, role TEXT NOT NULL, content TEXT NOT NULL, task_id TEXT, created_at TEXT NOT NULL) + `idx_chat_messages_chat`; funksiyalar: `list_chats()`, `create_chat(title, engine)`, `get_chat(chat_id)` (xabarlar bilan), `update_chat(chat_id, title=None, pinned=None)`, `delete_chat(chat_id)` (xabarlari bilan), `add_chat_message(chat_id, role, content, task_id=None)` (birinchi xabar sarlavhasi bo'sh bo'lsa — matnning birinchi 40 belgisi). `backend/main.py`: `GET /api/chats`, `POST /api/chats`, `GET /api/chats/{id}` (xabarlarga `task` qisqartmasi: status, evidence, target_agent, screenshot_url), `PATCH /api/chats/{id}` (title, pinned), `DELETE /api/chats/{id}`, `POST /api/chats/{id}/messages` (xabar saqlash). Auth — mavjud `SecurityMiddleware` (X-Conduit-Token), qo'shimcha o'zgartirish yo'q.
Tugash sharti: `pytest backend/tests/test_chats_api.py -q` yashil — CRUD (yaratish/ro'yxat/ochish/PATCH title+pinned/DELETE -> xabarlar ham o'chadi), auto-sarlavha birinchi xabardan, tokensiz 401, v1 bazadan v2 ga migratsiya jadvallarni yaratadi; `test_schema_version.py` yashil.
Eng sodda variant: `chats` + `chat_messages`, 5 CRUD endpoint + POST messages; migratsiya `init_db` ichida bir marta.

### 93.2 Backend: dvigatel holati nuqtalari va vazifa artefaktlari

Nima qilinadi va qaysi fayllar: `backend/engine/cli_runner.py`: `get_engine_status()` har engine uchun `state` (`"ok"|"auth"|"quota"|"missing"`) qaytaradi: `available=False` -> missing; xato matnidan quota (`usage limit`, `quota`, `free usage`) -> quota; auth (`auth`, `login`, `401`, `not authenticated`) -> auth; muvaffaqiyatli tugagach -> ok. Xotira + `config/engine_state.json` (restartga chidamli). `backend/main.py`: `GET /api/tasks/{task_id}/artifacts` — `workspaces/<agent>/{tasks,evidence}/<task_id>/` dagi fayllarni guruhlaydi: `{images:[{path,bytes}], models:[{path,bytes}], files:[...]}` (`path` — `workspaces/` ga nisbatan, `/api/artifacts/file?path=` va `/api/models/file?path=` ga mos).
Tugash sharti: `pytest backend/tests/test_engine_state_and_task_artifacts.py -q` yashil — state hisoblash (quota/auth/ok/missing), `config/engine_state.json` roundtrip, task artefaktlari (sculptor vazifasi: `render.png` + `model.glb` topiladi); `GET /api/engine/status` javobida har engine `state` ga ega.
Eng sodda variant: `state` — `available` + oxirgi xato turi; artefakt ro'yxati ikki papkani `os.walk` qiladi.

### 93.3 Frontend: chap ustun — ChatSidebar (chatlar + dvigatel tanlagich)

Nima qilinadi va qaysi fayllar: yangi `frontend/src/components/ChatSidebar.tsx`: tepada "+ Yangi chat" + qidiruv; o'rtada chatlar `Bugun / Kecha / Oldingi` guruhlarida (updated_at), hover da pin / nom o'zgartirish (o'rnida input) / o'chirish; pastda dvigatel tanlagichi — custom dropdown, har dvigatel yonida holat nuqtasi (yashil `ok`, sariq `auth`, qizil `quota`, kulrang `missing`), ma'lumot `GET /api/engine/status` dan (20s poll), tanlash `POST /api/engine/select`. Yig'ilgan rejim 56px: faqat ikonkalar. `page.tsx`: chap ustun o'rnida `<ChatSidebar>`; kenglik sudrab 56..360 (standart 232), localStorage `conduit.leftWidth`, `conduit.leftCollapsed` (try/catch); `Window5Workspace`/`Window7Profile` workstation dan olib tashlanadi (fayllar qoladi).
Tugash sharti: `npx tsc --noEmit` 0; 1920x1080 va 1280x720 skrinshotlarda overflow yo'q; nuqtalar `state` bilan mos (opencode hozir `quota` — qizil, agy — yashil); reloaddan keyin kenglik/yig'ilgan holat saqlanadi.
Eng sodda variant: pointer drag + `useState`, guruhlash `toDateString()` bo'yicha, dropdown — absolute ro'yxat.

### 93.4 Frontend: o'ng panel — "Chat | Terminal" tablari va resize

Nima qilinadi va qaysi fayllar: `Window1Terminal.tsx` ga `hidden?: boolean` prop — komponent DOM'da qoladi, `hidden` class bilan yashiriladi; yashirin paytda `fit()`/resize yuborilmaydi, ko'ringanda `fitAddon.fit()` + resize; WS/sessiya unmount bo'lmaydi. Yangi `frontend/src/components/ChatPanel.tsx`: joriy chat xabarlari (user/assistant, task_id bo'lsa status + evidence), pastda textarea + "Yuborish" (Enter yuboradi, Shift+Enter — yangi qator) -> `POST /api/chats/{id}/messages` -> `POST /api/tasks` -> xabar `task_id` bilan saqlanadi -> `currentTask` o'rnatiladi. `page.tsx`: o'ng ustun ichida tablar `Chat | Terminal`; `ChatPanel` va `Window1Terminal hidden={rightTab!=='terminal'}` ikkalasi DOM'da; global keydown `Ctrl+\`` -> `rightTab='terminal'` (preventDefault); kenglik drag 300..720 (standart 420), localStorage `conduit.rightWidth`, `conduit.rightTab`.
Tugash sharti: terminalda `conduit list` ishlaydi, Chat tabiga o'tib qaytganda chiqish joyida (WS uzilmaydi); `Ctrl+\`` terminalga o'tadi; 300/420/720 sudralganda markaz qayta o'lchamlanadi, xterm fit bo'ladi; `npx tsc --noEmit` 0.
Eng sodda variant: tab almashish — CSS `hidden`; kenglik — pointer drag; shortcut — bitta window keydown listener.

### 93.5 Frontend: markaz — scroll bo'luvchi yuqori qism va "3D ko'rinish" doki

Nima qilinadi va qaysi fayllar: `Window2Browser.tsx`: tab kontenti `flex-1 min-h-0 overflow-y-auto`, tablar qatori `shrink-0` — yuqori qism qolgan joyni oladi va o'zi scroll bo'ladi. Yangi `frontend/src/components/ResultDock.tsx`: sarlavha 36px ("3D ko'rinish" + chevron) — bosilganda yig'iladi/ochiladi; yig'ilganda tana unmount (3D loop to'xtaydi); tepa chegarani sudrab balandlik 120..640 (standart 300); localStorage `conduit.dockHeight`, `conduit.dockCollapsed`. Tana: ichki tablar `3D | Render`: `3D` — yangi `frontend/src/components/Model3DViewer.tsx` (WebGL, kutubxonalarsiz GLB: POSITION/NORMAL/indeks, orbit drag, g'ildirak zoom, Play/Pauza auto-aylanish; GLB `animations` bo'lsa klip tugmalari — `Wave`, `Idle`, ...); `Render` — `/api/artifacts/file?path=<render.png>` (`object-contain`, ustma-ust scroll yo'q). Manba: `GET /api/tasks/{task_id}/artifacts` (93.2), model `/api/models/file?path=`.
Tugash sharti: yig'iq (36px) va ochiq (300px) holat skrinshotda; yig'iqda 3D komponent DOM'da yo'q (unmount), ochiqda model aylanadi, `Pauza` to'xtatadi; sudrab 120/640 chegaralar; `3D` va `Render` — alohida tab.
Eng sodda variant: bitta GLB draw (N·L), orbit + auto-rotate; animatsiya bo'lmasa faqat Play/Pauza.

### 93.6 Chat oqimi: xabar -> vazifa -> markazda natija

Nima qilinadi va qaysi fayllar: `page.tsx`/`ChatPanel.tsx`/`ChatSidebar.tsx`: chat tanlanganda `GET /api/chats/{id}` -> oxirgi `task_id` li xabarga qarab `currentTask` tiklanadi (`GET /api/tasks/{id}`) — markaz `Window2Browser` va `ResultDock` o'sha vazifaning dalil/render/modelini ko'rsatadi; sahifa yuklanishida `GET /api/chats`; "+ Yangi chat" -> `POST /api/chats` `{engine}`; xabar -> `POST /api/chats/{id}/messages` -> `POST /api/tasks` `{prompt, target_agent:'auto', execution_mode: kernelMode}` -> xabar `task_id` bilan yangilanadi; vazifa holati 2-3s poll — xabarda status/evidence; `PATCH /api/chats/{id}` nom o'zgartirish.
Tugash sharti: chat yaratiladi, sahifa yangilanadi -> ro'yxatda va xabarlar joyida; xabar yuborilganda vazifa yaratiladi va `task_id` chatda saqlanadi; `task_id` li chat ochilganda markazda o'sha vazifa natijasi ochiladi; auto-sarlavha birinchi xabardan, PATCH bilan qo'lda o'zgartiriladi.
Eng sodda variant: `task_id` ni `POST messages` javobida qaytarish; chat ochilganda `GET /api/tasks/{id}`.

### 93.7 Tekshiruv: testlar, build, doctor, skrinshotlar

Nima qilinadi va qaysi fayllar: yangi `backend/tests/test_chats_api.py`, `backend/tests/test_engine_state_and_task_artifacts.py`; `pytest backend/tests -q`; frontend: `npx tsc --noEmit`, `npm run lint`, `npm run build`; `python conduit.py doctor`; UI probe (`ui_sections_probe.js`, `ui_modal_probe.js`, `ui_terminal_probe.js`); `.deep-plan/{DEBUG,PROGRESS,TEST}.md` yozuvlari.
Tugash sharti: barcha buyruqlar 0 xato; 1920x1080 va 1280x720 da skrinshotlar (3D yig'iq, 3D ochiq, terminal tabi, chat tabi, chap ustun yig'ilgan); `conduit list` dan keyin Chat tabiga o'tib qaytganda terminal matni joyida; chat yaratib sahifa yangilanganda chat saqlanadi.
Eng sodda variant: pytest + build + 2 skrinshot (dock ochiq/yopiq) va 1 chat reload tekshiruvi.

## 95. 1-band: Windows exe qabul sinovi — toza profil, port-band xatolari, VM qo'llanmasi (2026-12-20)

### Skaner natijasi — hozir nima bor
- `serve.py` (917 q, exe kirish nuqtasi): rejimlar `--backend | --no-window | --check | --print-config | --stop | --cli | --version`; `ensure_layout()` birinchi ishga tushirishda `config/ logs/ workspaces/` + `config/api_token` yaratadi; `classify_port()` `free|ready|blocked`; `run_check()` JSON `{ok, token_created, backend_port_state, frontend_port_state, backend, frontend, proxy, seconds}`; `kill_own_processes()` faqat cmdline'ida `--backend`/`server.js` yoki shu papkadagi `Conduit Studio.exe` ni o'ldiradi; instansiya qulfi `Local\NexusStudio-<hash>` — ikkinchi nusxa exit 2.
- `scripts/accept_app.py` (123 q): ishlab turgan ilovada bitta vazifa (`inst_image`, ~4s) -> PASS JSON. Toza profil / birinchi ishga tushirish qismi YO'Q.
- dist: `dist/Conduit Studio/` 528.5 MB, BUILD_INFO git `186ffff`; `config/`: `engine.json`, `empty_mcp.json`, `api_token`; DB `backend/conduit.db` 192 KB (demo chat bor), `nexus.db`, `user_memory.db`.
- Hujjatlar: `docs/APP_COMPLETENESS.md` 1.1-1.3 va 6.1-6.2 [ ] bo'lib turibdi (ish bajarilgan, checkbox eski); `RESUME.md` da HEAD `5b3d776`, `788 passed`; VM qabul qo'llanmasi yo'q.
- O'lchangan: `--check` 12.5-14.9s (94/94b), packaged 3D PASS task_7ed34fea.

### 95.1 Hujjat sinxroni: APP_COMPLETENESS va RESUME real holatga

Nima qilinadi va qaysi fayllar: `docs/APP_COMPLETENESS.md` — 1.1, 1.2, 1.3, 6.1, 6.2 [x] (dalil: 94/94b, 1236 passed/3 skipped, CI 50532836939 6/6, dist BUILD_INFO 186ffff); 1.4 [ ] — VM sinovi ochiq, `docs/WINDOWS_VM_QABUL.md` ga havola; 7.1 README [x] (README da Quickstart/O'rnatish/cheklovlar bor). `RESUME.md` — "Holat" bloki: HEAD `b17b052`, 1236 passed/3 skipped (420.48s), CI 50533781395 success, dist git `186ffff`, keyingi ish — 95-bo'lim.
Tugash sharti: `grep` bilan: APP_COMPLETENESS da 1.1-1.3 va 6.1-6.2 `[x]`, 1.4 `[ ]` + VM hujjatiga havola; RESUME.md da `5b3d776` va `788 passed` yo'q, `b17b052` va `1236 passed` bor.
Eng sodda variant: faqat checkbox va RESUME holat blokini tahrirlash (kod yo'q).

### 95.2 `scripts/accept_first_run.py` — toza profil bilan exe birinchi ishga tushirish poligoni

Nima qilinadi va qaysi fayllar: yangi `scripts/accept_first_run.py` (faqat stdlib): (1) `exe --stop`; (2) dist foydalanuvchi holatini zaxiralash va o'chirish — `config/api_token`, `config/engine_state.json`, `backend/conduit.db` (+ `-wal/-shm/-journal`), `backend/nexus.db`, `backend/user_memory.db`, `workspaces/`, `logs/`; `config/engine.json` va `config/empty_mcp.json` QOLADI; (3) `exe --print-config` JSON; (4) `exe --check` -> `ok:true, token_created:true, backend/frontend/proxy true`; (5) `exe --no-window` fon rejimida -> `/api/health` 200, token bilan `/api/subagents` 200, `/api/engine/status` 200, `/api/chats` 200; (6) `scripts/accept_app.py --agent inst_image` -> PASS; (7) `dist/bin/conduit.bat list`; (8) ikkinchi `exe --no-window` -> exit 2; (9) `exe --stop` -> 8000/3000 yopiladi; (10) `try/finally` da zaxirani qaytarish. Natija — bitta JSON (`--report` ixtiyoriy).
Tugash sharti: `python scripts/accept_first_run.py` exit 0, JSON `ok:true`, barcha qadamlar `true`; `pytest backend/tests/test_accept_first_run.py -q` yashil (parse/backup/restore/summary sof funksiyalari); qaytarishdan keyin `dist/Conduit Studio/backend/conduit.db` da demo chat joyida.
Eng sodda variant: bitta skript, `subprocess`+`urllib`; zaxira — `shutil.move` vaqtinchalik papkaga; exe chiqishidagi oxirgi `{...}` JSON qatorini parse qilish.

### 95.3 Port-band va begona jarayon himoyasi sinovi

Nima qilinadi va qaysi fayllar: `scripts/accept_first_run.py` ichida `--guards` bosqichi: 127.0.0.1:8000 ga begona child process (python socket tinglovchi, cmdline'ida `--backend`/`server.js` yo'q) qo'yiladi -> `exe --check` `ok:false`, `error` da "port 8000 band" va "Nexus backend emas"; `exe --stop` begona jarayonni o'ldirmaydi (port ochiq qoladi); 3000 uchun takror ("port 3000 band", "Nexus frontend emas"). Skript boshida portlar band bo'lsa va u bizniki bo'lmasa — hech narsani o'ldirmasdan xato bilan to'xtaydi.
Tugash sharti: JSON `guards: {backend_blocked:true, frontend_blocked:true, foreign_alive_after_stop:true, messages_ok:true}`; exit 0.
Eng sodda variant: `socket.listen` qiluvchi kichik child (`python -c`), `--check` JSON parse, `--stop` dan keyin `connect_ex` tekshiruvi.

### 95.4 Clean VM qabul qo'llanmasi

Nima qilinadi va qaysi fayllar: yangi `docs/WINDOWS_VM_QABUL.md`: VM talablari (Windows 10/11 x64, WebView2/Edge, 8 GB+ RAM, 5 GB disk, internet LLM engine uchun), `dist/Conduit Studio/` ni ko'chirish, buyruqlar (`--print-config`, `--check`, oyna bilan start, UI da bitta vazifa, `--stop`), kutilgan chiqishlar, natija jadvali (BUILD_INFO, `--check` JSON, task_id/status, skrinshot), lokal poligon (95.2/95.3) nima bilan qoplashi va VM da faqat nima qolishi (WebView2 oynasi, toza profil, birinchi foydalanuvchi oqimi). 1.4 bandi [ ] bo'lib qoladi — VM sinovi Operator tomonidan bajariladi.
Tugash sharti: hujjat mavjud; APP_COMPLETENESS 1.4 dan havola; `grep -c "Conduit Studio.exe --check" docs/WINDOWS_VM_QABUL.md` >= 1.
Eng sodda variant: ~70 qator: talablar, 5 qadam buyruq + kutilgan natija, hisobot jadvali.

### 95.5 Yakuniy tekshiruv, hujjat va CI

Nima qilinadi va qaysi fayllar: `pytest backend/tests -q` to'liq; `python scripts/accept_first_run.py --report <scratch>`; `gate.py scan`, `gate.py verify`; `.deep-plan/{PROGRESS,TEST,DEBUG}.md`; commit + push; CI 6/6; dist holati restavratsiyadan keyin toza (demo chat joyida, yangi test artefaktlari dist/workspaces da yo'q).
Tugash sharti: pytest 0 failed; accept JSON `ok:true` (raqamlar bilan qayd etilgan); gate verify OK; CI run 6/6 success; `git status` faqat kutilgan fayllar.
Eng sodda variant: to'liq pytest bir marta + accept skripti bir marta + docs + push.

## 96. 2-band: ChatPanel'da "Video yuklash" — klip `_inputs` ga, yo'l promptga (2026-12-21)

### Skaner natijasi — hozir nima bor
- 62-bo'lim (2026-12-13): `TaskComposer` modalida "Video yuklash" bor — `POST /api/inputs` (multipart), chip, `Kirish fayli: <path>` promptga; `test_ui_navigation_guard.py::test_composer_uploads_input_file_and_appends_path` shularni qulflaydi; E2E editor `task_88d300c7` **PASS 94.1s**, `out.mp4` 20 792 B.
- 93-bo'lim layout v2 (2026-12-19): asosiy vazifa kiritish joyi — o'ng paneldagi `ChatPanel` (Chat tab): faqat textarea + Yuborish, yuklash tugmasi YO'Q. `TaskComposer` modal endi faqat Agentlar katalogidan ochiladi (`openComposer`, page.tsx:1199 — bitta chaqiruv).
- `ChatPanel.onSend(content)` -> `handleSendChat(content)` -> `POST /api/chats/{id}/messages {content}` va `POST /api/tasks {prompt: content, target_agent:'auto'}`: matn ikkala joyga bir xil ketadi, `page.tsx` ni o'zgartirmasdan content oxiriga yo'l qo'shsa yetadi.
- `inputs_store.save_upload` -> `{name, path (absolyut), size, kind}`; allowlist video/audio/rasm/3D; 512 MB; nom tozalanadi; backendda `build_prompt_with_input(prompt, path)` bor (`\n\nKirish fayli: <path>`).
- `scripts/accept_video_input.py`: ffmpeg klip (`workspaces/_inputs/_accept_clip.mp4`, 16 763 B mavjud) -> `/api/inputs` -> `--agent editor` vazifasi -> PASS kutadi (o'zgartirmasdan ishlatiladi).
- `backend/tests/test_ui_navigation_guard.py` `COMPOSER` manbasidan literal satrlarni o'qiydi (`fetch('/api/inputs'`, `Kirish fayli: `) — refactor bo'lsa test lib'ga o'tkaziladi.

### 96.1 Umumiy yuklash moduli `frontend/src/lib/inputs.ts`

Nima qilinadi va qaysi fayllar: yangi `frontend/src/lib/inputs.ts`: `UploadedInput` tipi, `INPUT_ACCEPT = 'video/*,audio/*,image/*,.glb,.gltf,.obj,.fbx'`, `uploadInput(file)` (`POST /api/inputs`, `detail` xatosi, `{name, path, size}`), `buildPromptWithInput(prompt, path)` (`\n\nKirish fayli: <path>`). `TaskComposer.tsx` shu modulga o'tadi — xatti-harakat o'zgarmaydi (tugma, chip, `role="alert"`, default prompt).
Tugash sharti: `npx tsc --noEmit` 0, `npm run lint` 0 error; `test_ui_navigation_guard.py` dagi composer upload testi lib + composer ikkisini tekshiradi va yashil; `TaskComposer.tsx` da duplicate `fetch('/api/inputs'` qolmaydi.
Eng sodda variant: 30 qatorli modul; composerda faqat import va 2 chaqiruv almashtiriladi.

### 96.2 ChatPanel: "Video yuklash" tugmasi, chip, xato

Nima qilinadi va qaysi fayllar: `frontend/src/components/ChatPanel.tsx`: formada textarea chapida yashirin `input[type=file]` (`accept=INPUT_ACCEPT`, `data-testid="chat-upload-input"`) + ikonkali tugma (`type="button"`, Upload ikonka, `data-testid="chat-upload"`, `aria-label`/`title` "Video yuklash", uploading paytida disabled + spinner/`Yuklanmoqda...`); `uploadInput` natijasi `attached` state va chip (`data-testid="chat-attachment"`: nom `truncate max-w-[140px]`, KB, olib tashlash `aria-label="Faylni olib tashlash"`); xato `role="alert"`; bo'sh draft bo'lsa default prompt `Yuklangan klipdan qisqa montaj qil: <name>`; `sending || uploading` da Send disabled; qator `flex-wrap` (panel 300px gacha torayadi).
Tugash sharti: `npx tsc --noEmit` 0, `npm run lint` 0 error; `test_ui_navigation_guard.py::test_chat_panel_uploads_input_file_and_appends_path` yashil (ChatPanel manbasida "Video yuklash", `data-testid="chat-upload"`, `data-testid="chat-attachment"`, `role="alert"`, `buildPromptWithInput`).
Eng sodda variant: composerning sinalgan UI naqshini ko'chirish (yuklash mantiqi lib'da).

### 96.3 Yuborishda promptga yo'l

Nima qilinadi va qaysi fayllar: `ChatPanel.tsx::submit`: `onSend(buildPromptWithInput(draft.trim(), attached?.path))`; yuborilgach `attached = null`; `attached` bor bo'lsa draft bo'sh bo'lsa ham yuborish mumkin (default prompt bilan to'ldirilgan bo'ladi); `page.tsx` o'zgarmaydi.
Tugash sharti: probe'da chat xabari `content` ham, `GET /api/tasks/{task_id}` `prompt` ham `Kirish fayli: <abs path>` bilan tugaydi; fayl `workspaces/_inputs/` da mavjud.
Eng sodda variant: `onSend(content)` shartnomasini saqlash.

### 96.4 Jonli UI probe — `backend/ui_chat_upload_probe.js` (+ CI)

Nima qilinadi va qaysi fayllar: yangi Playwright probe (`ui_layout_v2_probe.js` naqshi: `CONDUIT_UI`, `STRICT=1`, `check()`/`req()`): sahifa -> Chat tab -> `setInputFiles('[data-testid=chat-upload-input]', workspaces/_inputs/_accept_clip.mp4)` -> chip nomi va default prompt -> Send -> xabar `Kirish fayli:` bilan -> API: chat xabari content, `task_id` -> `GET /api/tasks/{id}` prompt, fayl `_inputs` da mavjud (unique nom), 1280x720 overflow 0, pageerror 0; oxirida probe chatini DELETE va yuklangan nusxani `fs.unlinkSync` bilan o'chiradi. `.github/workflows/ci.yml` ui jobiga `node ui_chat_upload_probe.js` qo'shiladi (STRICT=1 muhitida).
Tugash sharti: `STRICT=1 node ui_chat_upload_probe.js` exit 0, >=8 check OK; CI ui jobi yashil.
Eng sodda variant: layout_v2 probe'dagi yordamchilarni ko'chirish; klip yo'q bo'lsa ffmpeg bilan yaratish.

### 96.5 E2E: yuklangan klip bilan `editor` PASS

Nima qilinadi va qaysi fayllar: jonli dev server (backend 8000 + frontend 3000) da `python scripts/accept_video_input.py --agent editor --timeout 900`; natija (`task_id`, status, artefakt `out.mp4` hajmi) TEST/PROGRESS ga yoziladi.
Tugash sharti: skript exit 0, JSON `status: PASS`, `task_id` bor, artefakt fayl >0 B.
Eng sodda variant: mavjud skriptni o'zgartirmasdan ishga tushirish.

### 96.6 Hujjat, to'liq tekshiruv, CI

Nima qilinadi va qaysi fayllar: `docs/APP_COMPLETENESS.md` 2-bo'lim ikkala band `[x]` + mezon dalili; `RESUME.md` holat/keyingi qadam; `.deep-plan/{PROGRESS,TEST}.md`; `gate.py scan`, `gate.py verify`; to'liq `pytest backend/tests -q`; frontend `tsc`/`lint`/`build`; commit + push; CI 6/6.
Tugash sharti: pytest 0 failed; tsc/lint/build 0; gate verify OK; CI 6/6 success; APP_COMPLETENESS 2-bo'lim `[x]`.
Eng sodda variant: 95-bo'lim yakun tartibi.

## 97. Subagentlarni kuchaytirish: 5 yangi rol-agent (code_reviewer, web_researcher, data_analyst, devops_engineer, qa_engineer) (2026-12-24)

Maqsad: 17 ta mavjud subagent qatoriga 5 ta yangi rol-agent qo'shish — kod auditi (code_reviewer), web tadqiqot (web_researcher), ma'lumot tahlili (data_analyst), DevOps/CI (devops_engineer), QA test (qa_engineer). Har biri mavjud mexanizm bilan ishlaydi, yangi infra yo'q: `app.json` + `role.md` + `inner.md` + `rubric.json`, `agent_rubric.DEFAULT_KINDS`, `cli_runner.DELIVERABLE_CONTRACT`, `evidence_gate`, `manager_router`, `native_subagents` sync, UI ikonka. Artifact kind — hammasi `report` (.md), har agentning o'z fayl nomi bilan.

### 97.1 Subagent papkalari: 5 × app.json, role.md, inner.md, rubric.json

Nima qilinadi va qaysi fayllar: `subagents/code_reviewer/`, `subagents/web_researcher/`, `subagents/data_analyst/`, `subagents/devops_engineer/`, `subagents/qa_engineer/` — har birida 4 fayl. `app.json`: id, name, display_name_uz/en, role_desc_uz/en, target_app, status `active`, icon, version `1.0.0`, timeout_seconds `900`. `role.md`: `# Subagent: <Nom>`, `## Vazifasi`, `## Universallik qoidasi`, `## Ruxsat etilgan toollar` (faqat mavjud `tools.TOOL_SPECS` nomlari — code_reviewer: run_process, get_logs, check_goal; web_researcher: web_search, screenshot, interact_web, get_logs, check_goal; data_analyst: run_process, get_logs, check_goal; devops_engineer: run_process, get_logs, check_goal; qa_engineer: run_process, get_logs, check_goal, screenshot), `## Ishlash tartibi`, `## Sifat talablari` (majburiy hisobot fayli: `review.md` / `research.md` / `analysis.md` / `devops_report.md` / `qa_report.md`; VERDICT JSON manifest; bo'sh hisobot FAIL). `inner.md`: `### REJA (planner)`, `### BAJARISH (doer)`, `### TEKSHIRISH (checker)`. `rubric.json`: `{"version": 1, "require_manifest": true, "limits": {"report": {"min_chars": 200}}}`.
Tugash sharti: `subagent_scanner.scan_subagents()` 22 ta agent qaytaradi; 5 yangi agentda has_planner/has_doer/has_checker = True; `security_guard.get_allowed_tools(id)` bo'sh emas va har bir tool `tools.TOOL_SPECS` da mavjud; `agent_rubric.load(id)["kinds"] == ("report",)`.
Eng sodda variant: inspector/sentinel papkalarining tuzilishini nusxalab, matnni yangi rolga moslash.

### 97.2 Backend registratsiya: rubric, deliverable contract, evidence gate, checker

Nima qilinadi va qaysi fayllar: `backend/agent_rubric.py` — `DEFAULT_KINDS` ga 5 yozuv (`"report"`); `backend/engine/cli_runner.py` — `DELIVERABLE_CONTRACT` ga 5 yozuv (code_reviewer → `review.md`, web_researcher → `research.md`, data_analyst → `analysis.md`, devops_engineer → `devops_report.md`, qa_engineer → `qa_report.md`; kind `report`; note fayl mazmuni talabi bilan) va `needs_screenshot` istisnosiga 5 nom qo'shiladi (inspector/sentinel/notion/slack qatoriga); `backend/evidence_gate.py` — yangi blok: `if agent_name in {...5 nom...}: require("report", TEXT_KEYS, (".md",), _validate_text_artifact, f"{agent_name} uchun mazmunli hisobot (.md) topilmadi.")`.
Tugash sharti: `pytest backend/tests/test_inst_agents_async.py::test_deliverable_contract_kinds_match_rubric backend/tests/test_agent_rubric.py backend/tests/test_agent_universality.py -q` yashil; `evidence_gate.finalize_task` 5 agent uchun haqiqiy .md hisobot bilan PASS, hisobotsiz NEEDS_INSPECTION qaytaradi (yangi testda).
Eng sodda variant: inspector/superagent bloklarini nusxalab, agent nomini almashtirish.

### 97.3 Marshrutlash va native sync

Nima qilinadi va qaysi fayllar: `backend/manager_router.py::route_task` — 5 yangi blok mavjud tartibdan oldin: qa_engineer ("test yoz", "test yarat", "pytest", "playwright", "avtotest", "regressiya testi", "qa engineer", "test qoplami") — inspector blokidan oldin; code_reviewer ("code review", "kod review", "kodni ko'rib chiq", "kod auditi", "pull request", "pr review", "review qil") — inspector/sentinel bloklaridan oldin; data_analyst ("ma'lumot tahlili", "statistika", "pandas", "csv", "excel", "diagramma", "grafik chiz", "analiz qil") — browser_intent tekshiruvidan oldin; devops_engineer ("ci/cd", "deploy", "docker", "kubernetes", "k8s", "nginx", "devops", "github actions", "workflow fayli"); web_researcher ("tadqiqot", "research", "manbalar bilan", "arxiv", "ma'lumot to'pla", "web research") — scout blokidan oldin. `native_subagents.sync_native_subagents()` ishga tushiriladi → `.agents/agents/conduit_<id>.md` (5 yangi fayl).
Tugash sharti: yangi testda 5 ta route_task o'z agentiga yo'naltiradi; eski routing testlari (`test_routing_quality.py`, `test_backend.py`, `test_manager_router_agent_ids.py`, `test_routing_evidence_mismatch.py`) yashil; `.agents/agents/conduit_code_reviewer.md` va qolgan 4 tasi mavjud, `name: conduit_<id>`.
Eng sodda variant: mavjud keyword bloklarini ko'chirish, tor keyword to'plami bilan.

### 97.4 Frontend ikonkalar + hujjatlar

Nima qilinadi va qaysi fayllar: `frontend/src/components/AgentsCatalog.tsx` — `ICONS` ga 5 yozuv (code_reviewer: Code2, web_researcher: Globe, data_analyst: BarChart3, devops_engineer: Server, qa_engineer: CheckCircle2; BarChart3 va Server lucide-react importiga qo'shiladi); `README.md` — 33-qator "17 subagent" → "22 subagent" va subagents daraxt ro'yxatiga 5 nom; `docs/PROJECT_MAP.md` — "17 subagent" → "22 subagent" va 5 yangi nom (rol-agent ro'yxati 9 → 14).
Tugash sharti: `cd frontend && npx tsc --noEmit` 0, `npm run lint` 0 error, `npm run build` muvaffaqiyatli; README va PROJECT_MAP 22 ni ko'rsatadi.
Eng sodda variant: mavjud ICONS yozuvlarini nusxalash.

### 97.5 Regressiya testlari (yangi fayl)

Nima qilinadi va qaysi fayllar: `backend/tests/test_extended_subagents.py` — 5 agent uchun: papka va 4 fayl borligi; app.json maydonlari (id mos, status active, timeout_seconds > 0); role.md tool ro'yxati faqat mavjud TOOL_SPECS nomlari; inner.md 3 bo'lim; rubric.load kinds == ("report",); route_task har biri; evidence_gate.finalize_task PASS/NEEDS_INSPECTION; sync_native_subagents 5 yangi fayl yaratadi; scan_subagents 22 ta.
Tugash sharti: `.venv/Scripts/python.exe -m pytest backend/tests/test_extended_subagents.py -q` → hammasi passed; so'ng to'liq `pytest backend/tests -q` (4 Blender smoke deselect) 0 failed.
Eng sodda variant: test_agent_universality naqshlarini ko'chirish.

### 97.6 To'liq tekshiruv, PROGRESS/TEST/DEBUG, commit, CI

Nima qilinadi va qaysi fayllar: `.deep-plan/PROGRESS.md` (97.1–97.6 `[x]` + o'lchangan dalil), `.deep-plan/TEST.md` (o'lchov jadvali), `.deep-plan/DEBUG.md` (topilgan xato bo'lsa raqamli bo'lim, `Ildiz sabab:` prefiksi bilan), `.agents/PROJECT.md` va `.agents/time-log.md`; to'liq pytest (4 Blender deselect), frontend `tsc`/`lint`/`build`; `gate.py scan`, `gate.py verify`; selective `git add` → commit (`feat(subagents): 5 yangi rol-agent ...`) → push → CI 6/6.
Tugash sharti: pytest 0 failed; tsc/lint/build 0; `gate.py verify` OK; commit pushed; CI 6/6 success.
Eng sodda variant: 96-bo'lim yakun tartibi.

## 98. 3D benchmark: qolgan murakkab subyektlar — villa va sport mashina -> PASS (2026-12-24)

Maqsad: 17 subyektli 3D benchmark'da ochiq qolgan 2 murakkab topshiriqni PASS ga chiqarish. O'lchangan holat (`evidence/3d_bench_hermes/`): hermes engine bilan velosiped PASS 7.0 (472.45s, `task_45539d98`), stul PASS 7.0 (427.54s, `task_20c56482`); villa NEEDS_INSPECTION 6.0 (6008.26s, `task_30fb3cea`, `review_model: agy`, 6 nuqson); sport mashina BLOCKED (`task_a66472d9` 1883.03s — "Umumiy vaqt limiti tugadi: 1200s"; `task_b27c7fed` 9390.25s — yana BLOCKED; oldingi 5 urinish ballari 3-5). Ildiz sababi: `blender_recipes.py` da (11 retsept) mashina retsepti yo'q, villa esa faqat `minimal_villa_mass` (yalang'och massa) — LLM erkin skripti barqaror emas; villa nuqsonlari: daraxtlar primitiv sfera sharlar, maysa to'rtburchak yamoq, gorizont tekis sarg'ish tasma, yorug'lik kontrastsiz (quyosh soyalari yo'q), fon past poligonli. Maqsad: retseptlar + prompt/retry tuzatishlari bilan ikkala subyekt PASS (ball >= 7.0) -> benchmark 17/17.

### 98.1 Ildiz tahlili: villa va mashina natijalarini o'lchash

Nima qilinadi va qaysi fayllar: `evidence/3d_bench_hermes/results_remaining.json`, `results_car.json`, `results_smoke.json`; workspace loglari `workspaces/sculptor/evidence/task_30fb3cea/` (villa), `task_a66472d9/`, `task_b27c7fed/` (mashina) — har urinish skripti, renderlar (3 ko'rinish), review JSON (ball, defects), vaqt taqsimoti (attempt seconds, review_seconds); `backend/blender_recipes.py` retseptlar ro'yxati va `subagents/sculptor/role.md` retsept qoidasi bilan solishtirish. Xulosa `.deep-plan/DEBUG.md` ga raqamli bo'lim (`Ildiz sabab:` prefiksi bilan).
Tugash sharti: DEBUG da har subyekt uchun o'lchangan sabab: qaysi urinishlarda qaysi nuqson qaytarilgan, vaqt qayerda ketgan (masalan urinish 1883s, review 153.6s), retsept bormi/yo'qmi; tahrirlanadigan fayllar ro'yxati.
Eng sodda variant: JSON larni o'qib nuqson chastotasini sanash va `grep -c` bilan retsept yo'qligini tasdiqlash.

### 98.2 `sport_car` retsepti

Nima qilinadi va qaysi fayllar: `backend/blender_recipes.py` — yangi `sport_car` retsepti (kuzov, kabina/tom, old oyna, 4 g'ildirak + disklar, chiroqlar, spoiler — 8+ nomlangan qism, 3+ material, real o'lcham ~4.5x1.9x1.2 m, hamma qism tekkizilgan/yig'ilgan); `backend/tests/test_blender_recipes.py` — retsept testi (mavjud naqsh: kalit bor, `build()` chizadi, qismlar >= 8, materiallar >= 3, assembly connected); `subagents/sculptor/role.md` — retsept qatoriga `sport mashina` -> `recipe:sport_car`; qo'shiladi.
Tugash sharti: `.venv/Scripts/python.exe -m pytest backend/tests/test_blender_recipes.py -q` yashil (yangi test bilan); `blender_headless_exec "recipe:sport_car" ...` render valid (stddev > 10, assembly.connected true) — dalil JSON PROGRESS ga yoziladi.
Eng sodda variant: `pc_case`/`sleek_speaker` retsepti tuzilishini nusxalab, qismlarni mashina qiyofasiga moslash.

### 98.3 `villa` retsepti (`minimal_villa_mass` o'rniga to'la uy)

Nima qilinadi va qaysi fayllar: `backend/blender_recipes.py` — `villa` retsepti: uy massasi (2 qavat/terrasa), tom, eshik/derazalar, ayvon; hovli: maysa tekis yuzasi, yo'l, 2-3 daraxt (barglar bir necha qatlam/subdiv — yalang'och sferalar emas) va butalar; 12+ qism, 4+ material; eski `minimal_villa_mass` saqlanib qoladi (regress test). `subagents/sculptor/role.md` — `villa` -> `recipe:villa` (eski qator yangilanadi). Test: `backend/tests/test_blender_recipes.py`.
Tugash sharti: retsept testi yashil; render valid; villa review nuqsonlaridan (daraxt sfera, maysa yamoq, gorizont, yorug'lik kontrasti, fon) kamida 3 tasiga retsept/prompt darajasida javob berilgani DEBUG da yozilgan.
Eng sodda variant: `minimal_villa_mass` ni kengaytirib yangi retsept qilish (massa saqlanadi, tom/deraza/hovli qo'shiladi).

### 98.4 Retry/vaqt: nuqson feedback va byudjetni qulflash

Nima qilinadi va qaysi fayllar: `backend/visual_review.py::build_retry_note` (nuqsonlar retry promptiga qo'shilishi) — mavjud xatti-harakatni test bilan qulflash (`backend/tests/test_visual_review*.py`); `backend/engine/cli_runner.py` — `attempt_budget`, `hermes` timeout (`config/engine.json` da hozir 4800s; mashina 1200s byudjetda BLOCKED bo'lgan) va retry loop: retsept ishlaganda urinish qisqarishini tekshirish. Kod o'zgartirish faqat o'lchov ko'rsatsa.
Tugash sharti: retry note testi yashil (promptda defect satri bor); byudjet bo'yicha DEBUG da o'lchangan xulosa; eski testlar yashil.
Eng sodda variant: kod tahrirlamasdan, retry note mavjudligini test bilan tasdiqlash va E2E da kuzatish.

### 98.5 Jonli E2E: villa va sport mashina (hermes engine)

Nima qilinadi va qaysi fayllar: ikkala vazifa hermes engine bilan `scripts/accept_app.py --prompt "..." --agent sculptor --timeout ...` orqali yuguriladi (vazifa matni avvalgidek: "zamonaviy uy (villa) yarat va render ol", "sport mashinasi yarat va render ol"); natijalar `evidence/3d_bench_hermes/results_remaining.json` va `results_car.json` ga yangilanadi (yoki `results_2026-12-25_*.json`).
Tugash sharti: ikkala natija `status: PASS`, `review_score >= 7.0`; vaqt yozilgan (har biri <= 3600s); task_id lar PROGRESS da.
Eng sodda variant: avval bitta subyekt (mashina — retsept bilan), PASS bo'lsa ikkinchisiga o'tish.

### 98.6 Yakun: hujjatlar, gate, commit, CI

Nima qilinadi va qaysi fayllar: `.deep-plan/PROGRESS.md` (98.1-98.6 `[x]` + o'lchangan dalil), `.deep-plan/TEST.md` (jadval), `.deep-plan/DEBUG.md`, `.agents/PROJECT.md`, `.agents/time-log.md`; to'liq pytest; `gate.py scan`, `gate.py verify`; selective commit; push; CI 6/6.
Tugash sharti: pytest 0 failed; `gate.py verify` OK; commit pushed; CI 6/6 success.
Eng sodda variant: 97-bo'lim yakun tartibi.

## 99. Birinchi ishga tushirish (onboarding): token holati, "Birinchi vazifa", aniq xato sabablari — APP 5-band (2026-12-24)

Maqsad: `docs/APP_COMPLETENESS.md` 5-bandini yopish. Hozir bor: `AgentChoiceModal` (agent/engine tanlash), `ChatSidebar` engine holati nuqtalari (ok/auth/quota/missing), `/api/engine/status`, `/api/health`, proksi tokeni (`frontend/src/app/api/[...path]/route.ts`), `scripts/accept_first_run.py` (1-band poligoni). Yo'q (grep 0 natija): "Birinchi vazifa" tugmasi, token holati ko'rsatkichi, xatolarning yig'ma aniq sababi (engine yo'q / token yo'q / port band). Mezon: yangi foydalanuvchi 2 daqiqada birinchi PASS vazifani oladi (inst_image 3.5s PASS dalili bor — PROGRESS 95.4).

### 99.1 Skan va dizayn: first-run oqimi

Nima qilinadi va qaysi fayllar: `frontend/src/app/page.tsx`, `frontend/src/components/{AgentChoiceModal,ChatSidebar,ChatPanel,TaskComposer}.tsx`, `backend/main.py` (`/api/health`, `/api/engine/status`), `frontend/src/app/api/[...path]/route.ts` — hozirgi first-run oqimini o'qib chiqish; "Birinchi vazifa" uchun eng ishonchli tezkor yo'l (inst_image, tayyor prompt) va token/engine/port holatlarining qayerdan olinishini yozib chiqish (DEBUG/PROGRESS).
Tugash sharti: qaysi fayl qo'shiladi/tahrirlanadi ro'yxati PROGRESS da; "Birinchi vazifa" prompti va agenti tanlangan (inst_image), 120s mezoniga asos.
Eng sodda variant: mavjud endpoint'larni curl bilan chaqirib javob maydonlarini yozish.

### 99.2 Backend: `/api/onboarding` holat endpointi

Nima qilinadi va qaysi fayllar: `backend/main.py` — `GET /api/onboarding` -> `{token: {ok: bool}, engine: {active, state, name}, ok: bool, hints: [...]}` — token fayli bor/yo'q (qiymat qaytarilmaydi!), engine holati `cli_runner.get_engine_status()` dan; `backend/tests/test_onboarding.py` — token bor/yo'q, engine ok/missing holatlari.
Tugash sharti: yangi testlar yashil; endpoint javobi haqiqiy serverda curl bilan o'lchangan (token qiymati chiqmasligi tekshirilgan).
Eng sodda variant: `/api/health` javobiga `onboarding` blokini qo'shish.

### 99.3 Frontend: "Birinchi vazifa" + token holati

Nima qilinadi va qaysi fayllar: `frontend/src/components/` — first-run kartasi (masalan `FirstRunCard.tsx`): token holati (ok/yo'q), engine holati, "Birinchi vazifa" tugmasi — bosilganda tayyor prompt bilan (`inst_image` agenti) vazifa yuboriladi va natija ChatPanel da ko'rinadi; `ChatPanel.tsx` bo'sh holatda karta ko'rsatiladi (vazifalar yo'q bo'lsa).
Tugash sharti: `npx tsc --noEmit` 0, lint 0, build OK; karta faqat birinchi holatda ko'rinadi (UI probe).
Eng sodda variant: ChatPanel bo'sh holatiga bitta karta + tugma; alohida sahifa yo'q.

### 99.4 Aniq xato sabablari

Nima qilinadi va qaysi fayllar: UI banner/karta matnlari bitta map da (`ONBOARDING_ERRORS`): engine yo'q ("Engine topilmadi: <nom> — sozlamalar"), token yo'q ("API token topilmadi (config/api_token) — ilovani qayta ishga tushiring"), port band ("8000 band: boshqa nusxa ishlayapti"); manbalar: `/api/onboarding.hints`, proksi xatolari, `--check` xabarlari.
Tugash sharti: 3 holat uchun matn unit testda tekshirilgan + UI probe'da xato holati ko'rsatilgan (onboarding endpoint xato javobi bilan).
Eng sodda variant: matnlarni bitta map da saqlash.

### 99.5 E2E probe: toza profil -> 2 daqiqada birinchi PASS

Nima qilinadi va qaysi fayllar: `backend/ui_onboarding_probe.js` (Playwright) — localStorage tozalanadi -> karta ko'rinadi -> "Birinchi vazifa" bosiladi -> vazifa PASS 120s ichida -> natija ekranda; `.github/workflows/ci.yml` ui jobiga qo'shiladi.
Tugash sharti: probe chiqishi JSON (`firstTask: PASS, seconds <= 120, cardVisible: true`); CI ui job yashil.
Eng sodda variant: mavjud `ui_chat_upload_probe.js` tuzilishini nusxalash.

### 99.6 Yakun: APP_COMPLETENESS yangilash, hujjatlar, CI

Nima qilinadi va qaysi fayllar: `docs/APP_COMPLETENESS.md` — 5-band `[x]` (dalil bilan), 3-band va 4-band qatorlarini haqiqiy holatga keltirish (87.1-87.3 bajarilgan, 87.4 ochiq; 58.7/86.2 bajarilgan); PROGRESS/TEST/DEBUG; to'liq pytest; gate verify; commit; CI.
Tugash sharti: pytest 0 failed; verify OK; CI 6/6; APP_COMPLETENESS da 5-band [x], qolgan bandlar dalil bilan.
Eng sodda variant: 97-bo'lim yakun tartibi.

## 100. Studio natijasi nega "yaxshi" chiqmayapti: rasm kompozitsiyasi, o'zbekcha qo'shimchali arxetip, hermes buyrug'i (2026-12-25)

Maqsad: 2026-12-25 o'lchangan 3 ildiz sababni tuzatish — (1) `tool_gen_image` bir nechta shaklni chizmaydi ("ko'k kvadrat ichida oq doira" -> faqat ko'k to'rtburchak) va "kvadrat" 4:3 chiqadi; (2) `site_archetypes._keyword_hit` o'zbekcha qo'shimchali so'zni tan olmaydi ("klinikasi" != "klinika") -> 16 real so'rovdan 9 tasi arxetipsiz (legacy) qoladi; (3) `site_copy._run_engine` hermes engine uchun `-p` buyrug'ini quradi -> CLI exit 2 ("is not a hermes command"), matn agy zaxirasiga tushadi, `site_spec.build_spec` esa zaxirasiz qoladi (LLM tuzilmasi hech qachon olinmaydi).

### 100.1 gen_image: ichma-ich shakl kompozitsiyasi + kvadrat 1:1

Nima qilinadi va qaysi fayllar: `backend/tools.py` — `tool_gen_image` ichidagi shakl chizish `draw_shape(shape, cx, cy, r, color, line_w)` yordamchisiga ajratiladi; `count == 1` va `len(shapes) > 1` bo'lsa birinchi shakl tashqi (r), keyingilari markazda kichik (r*0.45, keyin *0.55) chiziladi, ranglar `colors[0]`, `colors[1]`; `spec["square"]` true bo'lsa `rect` bbox 1:1 (cy-r..cy+r). `backend/app_adapter.py` — `parse_visual_spec` "kvadrat"/"square" so'zidan `square: True` qo'yadi (shakl nomi `rect` ligicha qoladi — Blender skripti buzilmaydi). Yangi `backend/tests/test_gen_image_compose.py` (bbox nisbati 0.95..1.05, markaziy piksel oq, tashqi piksel ko'k, mavjud uchburchak/shar regressi).
Tugash sharti: "qabul sinovi: ko'k kvadrat ichida oq doira, 512x512" -> 512x512 PNG; markazda #F8FAFC doira (kanallar >= 235), tashqi shakl #2563EB kvadrat (w/h 0.95..1.05); yangi testlar yashil.
Eng sodda variant: mavjud `for index in range(count)` tsiklini shakl ro'yxati bo'yicha ichma-ich chizishga aylantirish.

### 100.2 site_archetypes: o'zbekcha qo'shimchali kalit so'zlar

Nima qilinadi va qaysi fayllar: `backend/site_archetypes.py` — `_keyword_hit`: ASCII kalit so'z uzunligi >= 4 va `_EXACT_ONLY` da bo'lmasa `(?<![a-z0-9])KEY[a-z]{0,6}(?![a-z0-9])` (qisqalari va "kurs" — avvalgidek aniq so'z); kalit so'zlarga `mehmonxona`, `hotel`, `hostel`, `dam olish`, `do'kon`, `dokon`, `magazin`, `onlayn do'kon`, `banket`, `to'y` qo'shiladi ("shop" qo'shilmadi — "Barber Shop" ni ecommerce qilib yubordi, test bilan ushlandi). Yangi `backend/tests/test_archetype_uz_suffix.py` (14 talik kutilgan ro'yxat + 5 negativ holat). `backend/site_modules.py` — `.mod-doctor span` va `.mod-confirm` `var(--accent-2)` (kontrast 2.91) -> `var(--muted)` (min 5.37, barcha 14 arxetipda AA).
Tugash sharti: 16 real so'rovdan 14 tasida kutilgan arxetip (hozir 7 tasi), 2 tasi noaniq so'rov bo'lib bo'sh qoladi (it kompaniyasi, startap landing); negativ 5/5 bo'sh ("stul kursi" -> ""); `test_flagship_studio.py::test_detect_archetype_from_brief` yashil.
Eng sodda variant: `_keyword_hit` dagi yopuvchi chegarani uzun kalitlarga bo'shashtirish + 6 ta kalit so'z.

### 100.3 site_copy / site_spec: hermes buyrug'i va zaxira runner

Nima qilinadi va qaysi fayllar: `backend/site_copy.py` — `_engine_command`: aniq tarmoq topilmagan engine uchun buyruq `engine_meta["command_template"]` dan `shlex.split` bilan yig'iladi (`{prompt}` va `{model}` almashtiriladi, prompt yalang'ach argv element); hermes shu bilan `-z ... -t terminal,file --ignore-rules` oladi. `backend/site_builder.py` — `write_site` da `site_spec.build_spec(..., runner=site_copy._run_engine_with_fallback)`. Yangi `backend/tests/test_site_copy_engine.py` (hermes argv `-z` va prompt element, `-p` yo'q; hermes yiqilsa fallback agy; build_spec zaxira runner bilan JSON oladi).
Tugash sharti: `_engine_command("salom", "hermes")` da `-z` va `salom` bor, `-p` yo'q; tirik `generate_site` da `spec` LLM dan olinadi, `archetype == "medical_beauty"`; testlar yashil.
Eng sodda variant: hermes uchun alohida `if key == "hermes": return prefix + ["-z", prompt, "-t", "terminal,file", "--ignore-rules"]` + build_spec runnerini almashtirish.

### 100.4 Yakun: tirik o'lchov, hujjat, gate

Nima qilinadi va qaysi fayllar: tirik tekshiruv scratch sites root bilan ("Toshkent markazida stomatologiya klinikasi uchun sayt yarat" -> archetype medical_beauty, spec LLM: `['hero','features','showcase','stats','pricing','faq','quote','contact','cta']`, 195.8s — ilgari 79s edi, chunki hermes yiqilib agy zaxirasiga tushardi); "qabul sinovi" prompti bilan `tool_gen_image` (512x512, oq doira ko'k kvadrat ichida); `.deep-plan/{PROGRESS,TEST,DEBUG,TEKSHIRUV,SABOQLAR}.md`, `.agents/PROJECT.md`; `gate.py verify`.
Tugash sharti: targeted pytest 0 failed; tirik natijalar raqam bilan yozilgan; `gate.py verify` OK.
Eng sodda variant: 98/99 yakun tartibi.

Tekshiruv buyrug'i: .venv\Scripts\python.exe -m pytest backend/tests/test_gen_image_compose.py backend/tests/test_archetype_uz_suffix.py backend/tests/test_site_copy_engine.py backend/tests/test_visual_shapes.py backend/tests/test_visual_spec_quality.py backend/tests/test_site_generate_fallback.py backend/tests/test_site_copy.py backend/tests/test_site_copy_quality.py backend/tests/test_site_builder.py backend/tests/test_flagship_studio.py -q


## 102. 3D render sifat: sport mashina 5.0/10 → 7.0/10 (vizual qabul mezoni) (2026-12-26)

Kontekst: 98.2 da `sport_car` retsept-skripti (revision 2) yozildi, ammo 98.5 E2E da sport mashina **5.0/10** (7.0 qabul mezoniga yetmaydi), villa 7.0/10 qabul qilingan. DEBUG 108/2289: faralar clipping (tire→fender), louvers Z-fighting (Engine_Louver ↔ Engine_Vent_Panel), shisha/oyna (Transmission 0.70 kam, canopy roof panel zone kichik), kubik ko'zgular, kapot tuynuklari yassi (bevel yo'q), grille kichik, plastik lak (MAT_PAINT metallic 0.55), shisha shaffof emas, kamera juda baland (z=1.05) + bo'sh fon (world fon yo'q). Blender bu hostda yo'q — jinli render E2E (hermes byudjeti 4800s) keyingi Blender-host sessiyasiga quvlanadi; endi deterministic retseptni to'g'irlaymiz va bpyisiz unit testlar yozamiz.

### 102.1 Materiallar: candy lak + shaffof shisha (plastik lak, shisha shaffof emas)

Nima qilinadi va qaysi fayllar: `backend/recipe_scripts/sport_car.py`
- MAT_PAINT (`CarPaint_CandyRed`): metallic 0.55→0.88, roughness 0.16→0.11, Coat Weight 0.18→0.28, Coat Roughness 0.06→0.04 (kok renkli metalflake lak, kam "plastic" ko'rinishi).
- MAT_GLASS (`Glass_Tinted`): Transmission Weight 0.70→0.92, Transmission Roughness 0.0 qo'shadi (input bor bo'lsa).
- Canopy roof paint zone: `if -0.72 < _c.x < 0.30 and abs(_c.y) < 0.36 and _c.z > 0.95:` → `-1.00 < _c.x < 0.45 and abs(_c.y) < 0.55 and _c.z > 0.90:` (quyidagi panel aniq, oyna bo'lib qolmaydi).
Tugash sharti: MAT_PAINT metallic==0.88; MAT_GLASS transmission==0.92; maydon kengaytirildi (grep).
Eng sodda variant: faqat `default_value` qiymatlarini va `if` shartini o'zgartirish.
Tekshiruv: `python -c "compile(open('backend/recipe_scripts/sport_car.py').read(),'sport_car.py','exec')"` (sintaksis); material/constants — `backend/tests/test_sport_car_render_quality.py`.

### 102.2 Geometriya: faralar clipping, louvers Z-fighting, grille kichik

Nima qilinadi va qaysi fayllar: `backend/recipe_scripts/sport_car.py`
- Arch cutter radius 0.385→0.405 (tire→fender bo'shliqi, faral clipping yo'q).
- Wheel y: FL/FR 0.840→0.820, RL/RR 0.838→0.822 (tirelar arch ichiga to'liq satadi).
- Engine_Louver z: `0.768 + (_lx + 1.70) * 0.040` → `+ 0.025` (vent-panelidan oldinga, Z-fighting yo'q).
- Grille panel (0.085, 0.62, 0.130) → (0.095, 0.78, 0.175); slats kengligi 0.56→0.70.
Tugash sharti: arch radius 0.405; wheel y 0.820/0.822; louver z +0.025; grille 0.78/0.175.
Eng sodda variant: sonli konstant o'zgartirishlari.
Tekshiruv: compile + konstant tekshiruv testlari (`test_sport_car_render_quality.py`) — 10 passed.

### 102.3 Kamera va fon (kamera baland, bo'sh fon)

Nima qilinadi va qaysi fayllar: `backend/recipe_scripts/sport_car.py`
- Camera: location (3.00, -3.30, 1.05) → (3.10, -3.90, 0.80), lens 65→50, target z 1.02→0.70 (past 3/4 sport rakrsi).
- World Background: rang (0.05,0.05,0.05) → (0.06,0.07,0.09), Strength 1.2 (qora-ko'k fon; "bo'sh gris fon" yo'q).
Tugash sharti: camera z==0.80; world bg != (0.05,0.05,0.05); compile etadi.
Eng sodda variant: faqat kamera o'zgarishi; world — qo'shimcha (qualify).

### 102.4 Unit testlar (bpyisiz)

Nima qilinadi va qaysi fayllar: `backend/tests/test_sport_car_render_quality.py`
- `sport_car.py` `compile()` etiladi (sintaksis).
- MAT_PAINT metallic 0.88, roughness 0.11, coat 0.28 (source qat'iyama tekshiriladi).
- MAT_GLASS transmission 0.92; camera z <= 0.95; grille kengligi 0.78; arch cutter radius 0.405; louvers z +0.025; `nexus_finish()` sourcida bor.
Tugash sharti: `pytest backend/tests/test_sport_car_render_quality.py -q` — barcha testlar yashil.
Eng sodda variant: regex + `ast.literal_eval` bilan source qat'iyama tekshiruvi.

### 102.5 Yakun

Nima qilinadi va qaysi fayllar: `.deep-plan/{DEBUG,TEST,PROGRESS,SABOQLAR}.md` yangilanishi; DEBUG 119 (9 ta dokumentlangan nuqson → har birining to'g'rilanganligi); `gate.py scan` + `gate.py verify`; commit; push. Jinli render E2E hermes-budget bilan Blender-hostda keyingi sessiya (BU SÍKLDA IJRO BERILMAYDI — hostda blender yo'q, xulosanicha aytiladi).
Tugash sharti: unit testlar yashil; `sport_car.py` compile etadi; `gate.py verify` OK; commit/push qilindi; E2E render tekshiruv "Blender-hostda" deb ochiq belgilangan.
Eng sodda variant: faqat kod + testlar commit qilinadi.

Tekshiruv buyrug'i: .venv\Scripts\python.exe -m pytest backend/tests/test_sport_car_render_quality.py backend/tests/test_blender_recipes.py -q

## 101. CI ui job yiqildi: ui_onboarding_probe hermes TAYYOR tugmasini qotirib yozgan (2026-12-26)

Kontekst: 100-sikl push (8c00087..78603e5 -> main) -> CI **51903873654**: backend, backend-windows, frontend, voice, setup 5/6 success, **ui yiqildi** (5m29s).
Dalil (`gh run view 51903873654 --log-failed`): `PROBE-ERR: locator.click: Timeout 30000ms exceeded. - waiting for getByRole('button', { name: 'Hermes Agent CLI hermes TAYYOR' })`; MENU_PROBE_RESULTS da `"label":"hermes topilmadi"` -> CI runnerda hermes CLI yo'q: modalda tugma `Hermes Agent CLI hermes YO'Q`, "Bu agent bilan ishlash" o'chirilgan.
Ilgari (99-run 51765344276) bu branch tasodifan o'tgan: modal React render bo'lishidan oldin `count()==0` -> klik yo'q; `cardVisibleWhenNoTasks` esa FAIL bo'lgan (race: `domcontentloaded` dan keyin darhol count).

### 101.1 ui_onboarding_probe.js: modalni holatga bog'lamasdan yopish + render kutish

Nima qilinadi va qaysi fayllar: `backend/ui_onboarding_probe.js` — (1) `page.goto(BASE, { waitUntil: 'load' })` + 1200ms; modal ochiq bo'lsa boshqa probelar kabi `getByRole('button', { name: /Keyinroq|Later|Configure later|Sozlash/i })` bilan yopiladi (topilmasa Escape) — dvigatel nomi/`TAYYOR`/`YO'Q` yorlig'i qotirilmaydi, `POST /api/engine/select` chaqirilmaydi (CI dvigatel holati o'zgarmaydi); (2) `const card = page.getByText('Birinchi vazifa').first(); await card.waitFor({ state: 'visible', timeout: 10000 })` dan keyin `cardVisibleWhenNoTasks` sanaladi; (3) API oqimi qaytargan `chatId` bo'yicha oxirida `DELETE /api/chats/{id}` (qayta yugurishda karta yana ko'rinadi); (4) skrinshot oldidan `fs.mkdirSync('workspaces/ui_onboarding_probe', { recursive: true })`.
Tugash sharti: `STRICT=1 node ui_onboarding_probe.js` — (a) hermes bor mahalliy backendda PASS, (b) hermes PATH'dan olib tashlangan backendda ham PASS (modalda hamma agent YO'Q -> skip yo'li), ikkalasi `OK cardVisibleWhenNoTasks`, `OK firstTask`, exit 0, chat tozalangan.
Eng sodda variant: 1-qadamdagi `text=Qaysi AI agentdan foydalanasiz?` + `Hermes Agent CLI hermes TAYYOR` blokini skip-tugma naqshiga almashtirish, karta oldidan `waitFor` qo'shish.

### 101.2 Qo'riqchi test: probe dvigatel yorlig'iga qayta bog'lanmasin

Nima qilinadi va qaysi fayllar: yangi `backend/tests/test_ui_onboarding_probe_guard.py` — manba matnidan: `TAYYOR`, `Hermes Agent CLI`, `Qaysi AI agentdan` literal yo'qligi; `waitUntil: 'load'`; skip regex (`Keyinroq`) va Escape zaxirasi; `card.waitFor(` karta `count()` idan oldin; `/api/engine/select` chaqirilmasligi; `.github/workflows/ci.yml` da `node ui_onboarding_probe.js` borligi.
Tugash sharti: yangi fayl 4-5 test yashil; eski (HEAD) probe matnida bu testlar yiqilishi (`git show HEAD:backend/ui_onboarding_probe.js` bilan tekshiriladi).
Eng sodda variant: `test_ui_navigation_guard.py` uslubidagi statik matn testlari.

### 101.3 Ish daraxti gigienasi: takroriy `arch_archway` kaliti + 99-debug qoldiqlari

Nima qilinadi va qaysi fayllar: `backend/blender_recipes.py` — HEAD'da `"arch_archway"` ikki marta (bir xil mazmun, 255 va 332-qatorlar) e'lon qilingan, worktree'da ikkinchisi o'chirilgan -> commit qilinadi; `backend/tests/test_blender_recipes.py` ga takroriy kalit yo'qligi testi (AST: `RECIPES` dict kalitlari unikal); `backend/debug*.js` (13 fayl) va `backend/conduit-node-m0cfc5yf/` o'chiriladi (99-sikl onboarding diagnozi qoldiqlari, git'ga kirmagan).
Tugash sharti: `test_blender_recipes.py` yashil; `RECIPES['arch_archway']` 4 material/12 qism; `git status --short` da kutilmagan fayl yo'q.
Eng sodda variant: `git status` qoldiqlarini o'chirish + AST test.

### 101.4 Yakun: hujjat, to'liq pytest, gate, push, CI

Nima qilinadi va qaysi fayllar: `.deep-plan/{PROGRESS,TEST,DEBUG 117,TEKSHIRUV,SABOQLAR}.md`, `.agents/PROJECT.md`; targeted testlar; to'liq pytest; `gate.py scan` + `gate.py verify`; commit; `git push origin feat/3d-model-studio-v2:main`; CI kuzatuvi.
Tugash sharti: CI run **6/6 success** (ui job ichida `ui_onboarding_probe.js` PASS), `gate.py verify` OK, to'liq pytest 0 failed.
Eng sodda variant: 100.4 tartibi.

Tekshiruv buyrug'i: .venv\Scripts\python.exe -m pytest backend/tests/test_ui_onboarding_probe_guard.py backend/tests/test_blender_recipes.py backend/tests/test_flagship_studio.py -q

## 104. Sayt vizual sifati: fon, rang palitrasi, animatsiya va effektlar (2026-12-26)

Muammo (Operator shikoyati): saytlar plosk — fon bir rangli, rang palitrasi past-saturatsiya, effektlar/animatsiya kam, hero karta plosk, tugmalar flat. Dastlabki tahlil: `SyntaxError: Unexpected token '.'` (scene3d.js ga CSS sizib kirgan edi) tuzatildi; endi vizual qatlam.

### 104.1 Rang tizimi va fon: boy palitra, gradient mesh, glassmorphism

Nima qilinadi va qaysi fayllar: `backend/site_archetypes.py` — har arxetip palitrasi uchun canaytirilgan `accent`/`accent2`/`glow` (kontrastni buzmasdan); `backend/site_builder.py` `CSS_TEMPLATE` — `body::before` ko'p qatlamli radial gradient mesh fon, hero karta uchun glassmorphism (`backdrop-filter`) + ichki gradient, `.btn-primary:hover` sheen/glow.
Tugash sharti: 3 saytda `site_qa.evaluate_site` kontrast `fails: []` (WCAG AA 4.5:1), CSS da `body::before` mesh qatlami va `.btn-primary:hover` sheen bor.
Eng sodda variant: faqat accent/accent2 canaytirish va fon gradient qo'shish.

### 104.2 Hero vizual qadur: illustration, glow, steam ko'rinishli

Nima qilinadi va qaysi fayllar: `backend/site_art.py` — hero uchun katta SVG illustration (brend mavzusi), `backend/site_builder.py` — `hero-glow` kuchaytirish, `SCENE3D_JS` steam particle parametrlari (son/o'lcham) ko'rinishli qilish.
Tugash sharti: desktop skrinshotda hero kartada illustration/gradient mesh ko'rinadi, `active_pixels > 20000`, `three_d.ok: true`.
Eng sodda variant: hero SVG kattaroq + glow opacity oshirish.

### 104.3 Effektlar va mikro-interaksiyalar: hover, tilt, reveal, parallaks

Nima qilinadi va qaysi fayllar: `backend/site_builder.py` `CSS_TEMPLATE`/`FLAGSHIP_CSS` — `.card:hover` lift+glow, `.work:hover` zoom, `.plan:hover`, nav havola underline animation; `backend/assets/motion.js` — reveal stagger, hero parallaks; tilt qoidalari.
Tugash sharti: probe `animation.delta: true`, `three_d.ok: true`, `page_errors: []`; CSS da hover effektlari (lift/glow/zoom/underline/sheen) mavjud.
Eng sodda variant: faqat hover lift+glow qo'shish.

### 104.4 Yakun: 3 sayt qayta generatsiya, testlar, verify, commit

Nima qilinadi va qaysi fayllar: `workspaces/axion/site-*` qayta yaratish; `backend/tests/` targeted testlar; `.deep-plan/{PROGRESS,TEST,DEBUG,SABOQLAR}.md`; `gate.py verify`; commit.
Tugash sharti: 3 sayt `probe ok=True` (`page_errors: []`, `three_d.ok`, `animation.delta`), targeted pytest 0 failed, `gate.py verify` OK.
Eng sodda variant: 104.1-104.3 dan keyin `write_site` ×3 + probe.

Tekshiruv buyrug'i: .venv\Scripts\python.exe -m pytest backend/tests/test_site_typography.py backend/tests/test_site_block_qa.py backend/tests/test_sites_spec.py backend/tests/test_site_hero_variants.py -q

Tekshiruv buyrug'i: .venv\Scripts\python.exe -m pytest backend/tests/test_site_spec.py backend/tests/test_flagship_studio.py -q
