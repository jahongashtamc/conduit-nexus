# Conduit (Nexus Studio) — bo‘limlari bo‘yicha aniq tushuntirish

> Maqsad: Conduit nima qiladi va har bir bo‘lim nima uchun borligini aniq ko‘rsatish.
> Sana: 2026-12-20. Manba: repo tuzilmasi, `README.md`, `RESUME.md`, `docs/APP_COMPLETENESS.md`, `.deep-plan/TEST.md`, `.deep-plan/PROGRESS.md`, `backend/main.py`, `backend/tools.py`, `backend/serve.py`, `backend/site_builder.py`, `Conduit Studio.spec`, `conduit.py`.

## 0. Bir qarashda

**Conduit / Nexus Studio** — lokal (local-first) AI agentlar studiyasi. U foydalanuvchi vazifasini qabul qiladi, mos subagentga topshiradi, real vositani ishga tushiradi va natijani **dalil** (artefakt fayl, render, skrinshot, log, hisobot) bilan qaytaradi.

- **Repo:** `C:\Users\Kapitan\Documents\Проект по умолчанию\conduit`
- **GitHub:** `https://github.com/jahongashtamc/conduit-nexus.git`
- **Branch/HEAD:** `main` / `b17b052` (tekshirilgan)
- **Holat:** gate `ok:true`; so‘nggi to‘liq test dalili `.deep-plan/TEST.md` da **1236 passed, 3 skipped**; CI run **50532836939** (6/6 success).
- **Chegara:** ochiq/lokal toolchain (Blender headless, Playwright, FFmpeg, PIL, lokal sayt/3D). After Effects/DaVinci/Premiere/Maya/Photoshop integratsiyasi yo‘q. Notion/Slack token bo‘lmasa real ishlamaydi.

---

## 1. Kirish nuqtalari (foydalanuvchi/agent qayerdan kiradi)

| Bo‘lim | Fayl/papka | Nima qiladi | Nima uchun |
|---|---|---|---|
| Desktop launcher (Windows) | `CONDUIT.bat` | Studiyani ish stoli/Windows oqimida ishga tushirish uchun kirish nuqtasi. | Foydalanuvchi terminal buyruqlarini bilmasa ham studiyani ochishi uchun. |
| Developer launcher | `conduit_app.py` | Repo ichida servislarni ko‘tarish/oyna ochish (dev oqimi). | Dasturchi rejimida tez ishga tushirish va debug. |
| Supervisor/serve | `backend/serve.py` | Backendni uvicorn bilan ko‘taradi; Windows proactor accept xatosiga qarshi guard o‘rnatadi; `--check/--cli` kabi rejimlarni qo‘llab-quvvatlaydi (dist ichida). | Backend yiqilib qolmasligi, dist exe o‘zini tekshirishi va servisni barqaror ushlashi uchun. |
| CLI (asosiy) | `conduit.py` | `run/status/result/wait/watch/list/tools/budget/kill-all` buyruqlarini beradi. | Agent yoki foydalanuvchi vazifani terminaldan boshqarishi, subagentni chaqirishi va dalilni olishi uchun. |
| Resume kirish | `RESUME.md`, `resume.py`, `RESUME.bat` | Joriy holat, gate natijasi va keyingi ish bandini chiqaradi. | Yangi sessiya kontekst yo‘qolmasdan davom etishi uchun. |
| Paketlangan ilova | `Conduit Studio.spec`, `scripts/build_app.py`, `dist/Conduit Studio/Conduit Studio.exe` | PyInstaller onedir build; frontend/backend/config/bin ni staging qiladi; smoke/check qiladi. | “Ilova” sifatida Windows exe tarqatish uchun. |

**Aniq oqim (exe):** `Conduit Studio.exe` -> `serve.py` -> backend/frontend servislar -> brauzer/pywebview oynasi. `--check` JSON self-check qaytaradi.

---

## 2. Backend API (markaziy boshqaruv)

| Bo‘lim | Fayl | Nima qiladi | Nima uchun |
|---|---|---|---|
| FastAPI kirish | `backend/main.py` | HTTP API va WS endpointlar (~120 route). Task/chat/site/model/browser/engine/memory/operator oqimlarini boshqaradi. | Barcha UI, CLI va subagentlar bitta nazorat nuqtasi orqali ishlashi uchun. |
| DB qatlami | `backend/database.py` | SQLite schema/migratsiya (`schema_meta`, chats/chat_messages va boshqa jadvallar), CRUD funksiyalar. | Task/chat/xotira holatini saqlash, sessiyalar orasida davom etish uchun. |
| Serve supervisor | `backend/serve.py` | Uvicorn ishga tushirish, WinError 64 accept guard (`win_accept_guard` bilan bog‘liq), restart/stability. | Windows’da uzoq ishlovchi server uzilib qolmasligi uchun. |
| Kontrakt/tekshiruv | `backend/agent_contract.py`, `backend/evidence_gate.py`, `backend/agent_rubric.py` | Dalil talabi, task kontrakti, baholash/qabul qoidalari. | “PASS” faqat real dalil bo‘lsa chiqishi uchun (soxta PASS oldini olish). |
| Task/artefaktlar | `backend/artifacts.py`, `backend/project_runner.py`, `backend/run_state.py` | Task artefaktlarini yig‘ish, ish holati, loyiha/run oqimi. | Natija fayllarini UI/CLI ga ko‘rsatish va tiklash uchun. |

**API guruhlari (aniq):**
- Health/auth: `/api/health`, `/health`, `/api/ws-ticket`
- Engine/agent: `/api/engine/status`, `/api/engine/select`, `/api/agent/status`, `/api/subagents`
- Tasklar: `/api/tasks`, `/api/tasks/{id}`, `/artifacts`, `/logs`, `/report`, `/retry`, `/deepx/*`, `/swarm`, `/project*`, `/self-heal`
- Chatlar: `/api/chats` CRUD, `/messages`, message-task biriktirish
- Browser: `/api/browser/state|frame|click|navigate`, `/api/screenshot/latest`
- Sayt/model/input: `/api/sites*`, `/api/models*`, `/api/inputs`, `/api/artifacts/file`
- Memory/brain/heart/approvals/healing/kernel/metrics: mos endpointlar

**Nima uchun kerak:** UI tugmasi, CLI buyrug‘i va agent tooli ham shu API orqali bir xil qoidada ishlaydi.

---

## 3. Subagentlar tizimi (ijrochilar)

| Bo‘lim | Fayl/papka | Nima qiladi | Nima uchun |
|---|---|---|---|
| Subagent katalogi | `subagents/` | 17 ta agent: `scout, inspector, sculptor, animator, editor, painter, designer, notion, slack, sentinel, superagent, inst_image, inst_blender, inst_figma, inst_video, inst_web, voice`. | Har ish turi uchun ixtisoslashgan rol va cheklangan toolset berish. |
| Rol ta’rifi | `subagents/<name>/role.md` | Agent nomi, roli, ruxsat etilgan toollar. | Agent nimani qilishi/qilmasligini aniq belgilash. |
| Ilova bog‘lanishi | `subagents/<name>/app.json` | Agentga tegishli app/ikonka/status metadata. | UI va app ro‘yxatida agentni ko‘rsatish. |
| Ichki bosqichlar | `subagents/<name>/inner/{planner,doer,checker}.md` | Rejalash, bajarish, tekshirish ko‘rsatmalari. | Agent ishini bosqichli va tekshiriladigan qilish. |
| Agent registry | `agents.json` | Tashqi CLI agentlar (agy/opencode/claude/codex/gemini/...) konfiguratsiyasi. | Kodni o‘zgartirmasdan yangi CLI agent qo‘shish. |
| Engine config | `config/engine.json`, `config/engine_state.json` | Faol engine, timeout/fallback/state. | Qaysi dvigatel ishlashi va holatini boshqarish. |

**Nima uchun kerak:** bitta “umumiy agent” hammasini qilganda xato ko‘p bo‘ladi; ixtisoslashgan subagent dalil bilan ishlashi osonroq.

---

## 4. Tooling qatlami (real amallar)

| Bo‘lim | Fayl | Nima qiladi | Nima uchun |
|---|---|---|---|
| Tool CLI | `backend/tools.py` | 20+ tool: `screenshot`, `interact_web`, `web_search`, `model_create`, `site_build`, `run_process`, `get_logs`, `check_goal`, `blender_headless_exec`, `blender_video`, `blender_anim_scene`, `runscript`, `figma_sync`, `gen_image`, `video_render`, `anim_render`, `notion_api`, `security_scan`, `slack_api`, `voice_*`. | Agent gap emas, real amal bajarsin (fayl/render/skrinshot). |
| Tool aliases/spec | `backend/tools.py` (`TOOL_SPECS`) | Kanonik nom + alias + usage + tavsif. | Turli agentlar bir xil toolni chaqira olishi uchun. |
| Ruxsat nazorati | `tools.py` + `role.md` + `CONDUIT_AGENT` | Agent faqat ruxsat etilgan toolni ishlatadi. | Xavfli/keraksiz tool chaqiruvini cheklash. |
| Dalil tekshiruvi | `check_goal` | Maqsad daliliga qarab PASS/FAIL beradi. | Yakuniy natija tekshirilgan bo‘lishi uchun. |

**Aniq qoida:** tool xatosi yashirilmaydi; token/config yo‘q bo‘lsa halol xato qaytadi.

---

## 5. Sayt generatori

| Bo‘lim | Fayl | Nima qiladi | Nima uchun |
|---|---|---|---|
| Generator yadrosi | `backend/site_builder.py` | Talabdan brend/soha/rang/bo‘limlarni ajratadi, `index.html`, `assets/styles.css`, `assets/app.js`, `assets/editor.js`, `design-spec.md`, `site.json` yozadi. | “Sayt yarat” so‘roviga real, ochiladigan sayt artefakti berish. |
| Spec/kompozitsiya | `backend/site_spec.py` | Layout/section order/hero variant tanlash. | Har sayt bir xil shablon bo‘lib qolmasligi uchun. |
| LLM copy | `backend/site_copy.py` | Matnni engine orqali generatsiya qiladi; fallback zanjiri bor. | Sayt matni talabga mos va tabiiy bo‘lishi uchun. |
| Rasm qatlami | `backend/site_images.py`, `backend/site_art.py` | Openverse fotolar yoki deterministik SVG art. | Tashqi model bo‘lmasa ham sayt vizual bo‘lishi uchun. |
| 3D sahna | `backend/site_3d.py` + generator chiqishi `assets/scene3d.js` | WebGL sahna/model ko‘rsatish, fallback/reduced-motion. | 3D talab qilinganda real 3D ko‘rinish berish. |
| Sifat o‘lchov | `backend/site_builder.py` (`site_quality`) | Overflow, JS xato, asset, 3D runtime/FPS tekshiruvlari. | Sayt “chiroyli ko‘rindi” emas, o‘lchangan bo‘lishi uchun. |
| API/UI | `backend/main.py` (`/api/sites*`), `frontend/src/components/SitesView.tsx` | Sayt yaratish/ro‘yxat/ko‘rish/o‘chirish. | Studiyadan sayt generatorini boshqarish. |

**Qo‘shimcha aniqlik:** logotip `write_site(..., logo_path=...)` bilan `assets/brand/logo.<ext>` ga ko‘chiriladi va headerda ko‘rsatiladi (logosiz holatda harf belgisi qoladi).

---

## 6. 3D / model pipeline

| Bo‘lim | Fayl | Nima qiladi | Nima uchun |
|---|---|---|---|
| Parametrik model | `backend/model_gen.py` | `cube/chair/table/lamp/cup/vase/robot` GLB yaratadi. | GPU/model xizmati bo‘lmasa ham tez 3D artefakt berish. |
| Model kutubxonasi | `backend/model_library.py` | Model fayllarni ro‘yxatlash/serve qilish. | UI va saytlar tayyor modelni qayta ishlatishi uchun. |
| AI 3D adapter | `backend/ai3d/{generate,mesh_qc,postprocess,wsl_bridge,remote}.py` | Lokal/remote AI 3D oqimi, QC/postprocess, bridge. | Matn/rasmdan murakkabroq model olishga tayyorlash. |
| Blender oqimi | `backend/blender_recipes.py`, `backend/blender_standards.py`, tools (`blender_*`) | Headless render/video/scene. | GUI ochmasdan 3D render/video artefakt olish. |
| Frontend 3D viewer | `frontend/src/components/Model3DViewer.tsx`, `frontend/src/lib/glb.ts` | GLB parse/render, animatsiya/skin/orbit. | Natijani studiya ichida ko‘rsatish. |

**Chegara:** AI 3D sifati GPU/VRAM va alohida muhitga bog‘liq; parametrik generator zaxira yo‘l.

---

## 7. Rasm, video, ovoz

| Bo‘lim | Tool/modul | Nima qiladi | Nima uchun |
|---|---|---|---|
| Rasm | `gen_image` (PIL) | Deterministik PNG yaratadi. | Tez vizual artefakt va test/smoke uchun. |
| Video montaj | `video_render` (FFmpeg) | Kliplarni birlashtiradi, xfade/musiqa/ducking. | Real MP4 chiqishi uchun. |
| Animatsiya | `anim_render`, `blender_video`, `blender_anim_scene` | GIF/MP4/Blender animatsiya. | Harakatli vizual dalil yaratish. |
| Ovoz | `voice_speak/clone/convert/doctor/catalog/stream` | TTS/ovoz konvertatsiya/diagnostika. | Ovozli artefakt va lokal ovoz pipeline. |

**Nima uchun kerak:** studiya faqat matn emas, multimedia artefakt ham ishlab berishi uchun.

---

## 8. Operator (UI avtomatlashtirish)

| Bo‘lim | Fayl | Nima qiladi | Nima uchun |
|---|---|---|---|
| UI operator | `backend/ui_operator.py` | Brauzer/UI bilan past darajadagi amallar. | Operator agenti bosqichlarni bajarishi uchun. |
| Operator agent | `backend/operator_agent.py` | Maqsad -> qadamlar (screenshot/amal sikli) uchun asos. | “Studiya ichida vazifani bosib-bosib bajar” oqimi uchun. |
| API | `backend/main.py` (`/api/operator*`) | Operator ishga tushirish/holat. | Frontend/CLI orqali boshqarish. |

**Holat (aniq):** operator asosi mavjud; `docs/APP_COMPLETENESS.md` bo‘yicha LLM planner va to‘liq Operator UI hali yakuniy band.

---

## 9. Frontend (Studio UI)

| Bo‘lim | Fayl | Nima qiladi | Nima uchun |
|---|---|---|---|
| Asosiy sahifa | `frontend/src/app/page.tsx` | Layout, chat/task/engine holati, markaziy oynalar, dock. | Butun studiyani bitta ish stolida boshqarish. |
| Chat panel | `frontend/src/components/ChatPanel.tsx` | Xabar yuborish, task pill, evidence, natijani ochish. | Foydalanuvchi va agent oqimini bir joyda ko‘rish. |
| Chat sidebar | `frontend/src/components/ChatSidebar.tsx` | Chatlar ro‘yxati, qidiruv, pin/rename/delete, engine select. | Sessiyalarni boshqarish va dvigatelni almashtirish. |
| Terminal | `frontend/src/components/Window1Terminal.tsx` | PTY terminal, buyruq ishlatish. | CLI va diagnostika bevosita UI ichida. |
| Brauzer/jonli ko‘rinish | `frontend/src/components/Window2Browser.tsx` | Sahifa/frame/navigate/click ko‘rinishi. | Agent ishini vizual kuzatish. |
| Natija doki | `frontend/src/components/ResultDock.tsx` | Render/3D natijalarni pastki dokda ko‘rsatish. | Artefaktni tez ochish/yopish. |
| 3D viewer | `frontend/src/components/Model3DViewer.tsx` | GLB ko‘rish, animatsiya, orbit. | 3D modelni tashqi dastursiz ko‘rish. |
| Saytlar | `frontend/src/components/SitesView.tsx` | Sayt yaratish/preview/edit/open. | Site builderni foydalanuvchi boshqarishi uchun. |
| Boshqa bo‘limlar | `AgentsView.tsx`, `ModelsView.tsx`, `ProjectsView.tsx`, `MemoryView.tsx`, `BrainView.tsx`, `OperatorView.tsx`, `WorldView.tsx` | Agentlar, modellar, loyiha, xotira, aqliy holat, operator, muhit ko‘rinishlari. | Studiyaning turli jihatlarini alohida boshqarish. |

**Nima uchun kerak:** backend kuchi UI orqali ko‘rinadi; foydalanuvchi dalilni darhol ko‘radi.

---

## 10. Konfiguratsiya va xavfsizlik

| Bo‘lim | Fayl/joy | Nima qiladi | Nima uchun |
|---|---|---|---|
| Token | `config/api_token` (`.gitignore`), env `CONDUIT_API_TOKEN` | API/WS so‘rovlarini autentifikatsiya qiladi. | Lokal API ni begona chaqiruvdan himoyalash. |
| Engine sozlama | `config/engine.json` | Dvigatellar, model, timeout, fallback. | Qaysi CLI agent/model ishlashini boshqarish. |
| Engine holati | `config/engine_state.json` | ok/auth/quota/missing holati. | UI’da dvigatel muammosini ko‘rsatish. |
| Ruxsat/chegara | Host/Origin allowlist, token tekshiruvi | Faqat ruxsatli lokal manbadan ulanish. | Tasodifiy tashqi ulanish riskini kamaytirish. |

**Chegara:** bu to‘liq sandbox emas; agentlar mahalliy foydalanuvchi huquqida ishlaydi.

---

## 11. Workspaces, artefaktlar va dalil

| Bo‘lim | Papka/fayl | Nima qiladi | Nima uchun |
|---|---|---|---|
| Ish papkalari | `workspaces/` | Har task/subagent chiqishi: screenshot, render, model, video, sayt, log. | Dalilni fayl sifatida saqlash va qayta tekshirish. |
| Kiritmalar | `workspaces/_inputs/` (tool/oqim) | Video/rasm/audio yuklangan manbalar. | Agent kirish faylini aniq yo‘ldan olishi uchun. |
| Artefakt API | `/api/tasks/{id}/artifacts`, `/api/artifacts/file` | Artefakt ro‘yxati va yuklab olish/ko‘rish. | UI/CLI natijani ko‘rsata olishi uchun. |
| Browser dalili | screenshot/frame endpointlar | Brauzer holati va kadrlar. | Web vazifasi bajarilganini ko‘rsatish. |

**Nima uchun kerak:** Conduitning asosiy farqi — natija dalilli bo‘lishi.

---

## 12. Test, diagnostika, build, CI

| Bo‘lim | Fayl/papka | Nima qiladi | Nima uchun |
|---|---|---|---|
| Backend testlar | `backend/tests/` (132 test fayli) | Unit/integration/regression. | Funksiya buzilmasligini tekshirish. |
| Frontend sifat | `frontend/` (`tsc`, `lint`, `build`) | UI tipi/lint/build tekshiruv. | UI ishga tushadigan holatda qolishi uchun. |
| Deep-plan gate | `.deep-plan/*`, `scripts/gate.py` (skill) | Reja, progress, test dalili, verify. | “Tayyor” deyishdan oldin dalil majburiy bo‘lishi. |
| Diagnostika | `python conduit.py doctor`, `backend/doctor.py` | Muhit/tool/port/token tekshiruv. | Nima yetishmayotganini tez topish. |
| Build | `scripts/build_app.py`, `Conduit Studio.spec` | Dist exe yig‘ish va smoke check. | Tarqatiladigan ilova olish. |
| CI | `.github/workflows/*` (badge/readme dalili) | Backend/frontend/setup/ui/voice oqimlari. | Har pushda avtomatik tekshiruv. |

---

## 13. Nima qiladi / nima qilmaydi

**Qiladi:**
- Vazifani subagentga ajratadi va bajaradi.
- Real artefakt yaratadi (PNG/MP4/GIF/GLB/HTML/log/JSON).
- Sayt generatsiya qiladi (matn, rasm, 3D, tahrir).
- 3D render/model oqimini boshqaradi.
- Lokal studiya UI + CLI + API beradi.
- Windows exe paket qiladi.

**Qilmaydi (hozirgi chegara):**
- After Effects/DaVinci/Premiere/Maya/Photoshop’ni to‘g‘ridan boshqarmaydi.
- Token/is-siz Notion/Slack real chaqiruvini bajarmaydi.
- GPU’siz og‘ir AI 3D generatsiya qilmaydi.
- Bu agentlar uchun to‘liq sandbox emas.

---

## 14. Qolgan ishlar (to‘liq mahsulot uchun)

`docs/APP_COMPLETENESS.md` bo‘yicha:
1. **Windows exe qabul sinovi** — toza Windows VM’da o‘rnatish/ishga tushirish/bitta vazifa PASS.
2. **Video yuklash UI** — `workspaces/_inputs/` ga yuklash + promptga yo‘l.
3. **Operator** — LLM planner + Operator UI (start/stop/qadam jurnali).
4. **Statik sayt model embed** — build vaqtida `assets/models/` ga joylash (401 fallback yo‘q).
5. **Onboarding** — engine/token/birinchi vazifa oqimi.
6. **Studio’da logo yuklash UI** — backend tayyor, UI/API ulanishi qolgan.
7. **README/release** — o‘rnatish/cheklovlar/release checklist.

**Xulosa:** yadro ishlaydi va dalillar bilan tasdiqlangan; qolgan ishlar mahsulotni “yangi foydalanuvchi uchun to‘liq tayyor ilova” holatiga olib chiqish.
