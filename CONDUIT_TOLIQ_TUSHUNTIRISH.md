# Conduit (Nexus Studio) — to'liq tushuntirish

> Bu hujjat Conduit loyihasi nima ekanini, qanday ishlashini, hozirgi holatini va nima qolganini bitta joyda tushuntiradi.
> Sana: 2026-12-20 (repo holati bo'yicha). 

## 1. Bu nima

**Conduit** (brend nomi: **Nexus AI Agentlar Studiyasi**) — Windows/desktop uchun mahalliy (local-first) AI agentlar studiyasi. U foydalanuvchi bergan vazifani tahlil qiladi, kerakli subagentga topshiradi, vositalarni (brauzer, Blender, FFmpeg, rasm/video generator, sayt generatori, 3D model) ishga tushiradi va natijani **dalil** bilan qaytaradi (fayl, render, skrinshot, log, hisobot).

Loyiha ikki ko'rinishda ishlaydi:
- **Dasturchi rejimi**: repo ichida `CONDUIT.bat` / backend + frontend alohida.
- **Ilova rejimi**: `dist/Conduit Studio/Conduit Studio.exe` (PyInstaller, o'z ichida backend + frontend + serve supervisor). Ish stoli yorlig'i shu exega ulangan.

Muhim chegara: Conduit asosan **ochiq/lokal vositalar** bilan ishlaydi (Blender headless, Playwright/brauzer, FFmpeg, PIL, lokal sayt/3D generator). After Effects, DaVinci, Premiere, Maya, Photoshop bilan to'g'ridan-to'g'ri integratsiya **yo'q**. Notion/Slack real ishlashi uchun token kerak.

## 2. Loyiha qayerda

- **Papka:** `C:\Users\Kapitan\Documents\Проект по умолчанию\conduit`
- **GitHub:** `https://github.com/jahongashtamc/conduit-nexus.git`
- **Asosiy branch:** `main`
- **Joriy HEAD (tekshirilgan):** `b17b052 docs(progress): 94b CI 50532836939 6/6 success qayd etildi`
- **Ish daraxti:** toza (`main...origin/main`), faqat `backend/static/sites/kofe-menyu/` untracked (generatsiya natijasi)
- **Deep-plan gate:** `python resume.py` -> `{"ok": true, "evidence": 1}`

Tez kirish:
```bat
cd "C:\Users\Kapitan\Documents\Проект по умолчанию\conduit"
python resume.py
```
yoki `RESUME.bat`.

## 3. Hozirgi tasdiqlangan holat

| Ko'rsatkich | Qiymat (dalil) |
|---|---:|
| Backend testlar (so'nggi to'liq) | **1236 passed, 3 skipped** (420.48s, 94b) |
| Frontend build | `npm run build` OK, `/` 180 kB / First Load 283 kB (93) |
| TypeScript | `npx tsc --noEmit` exit 0 |
| Lint | `npm run lint` 0 error |
| Deep-plan verify | `{"ok": true, "evidence": 1}` |
| CI (94b, push `33d04d1`) | run **50532836939** — 6/6 success: setup, voice, frontend, backend, ui, backend-windows |
| DB schema | `schema_meta.version = 2` |
| Dist exe | `dist/Conduit Studio/Conduit Studio.exe` mavjud (build info: git `186ffff`, 2026-12-20T00:42:57+0500, 528.5 MB dist) |
| Dist smoke | `--check` -> `ok: true` (12.5-14.9s) |

Eslatma: `RESUME.md` ichidagi eski “788 passed / HEAD 5b3d776” yozuvi tarixiy snapshot; real repo holati yuqoridagi git/test yozuvlariga qarang (`git log -1`, `.deep-plan/TEST.md`, `.deep-plan/PROGRESS.md`).

## 4. Asosiy imkoniyatlar

### 4.1. Agentlar studiyasi
- **17 subagent** (`subagents/`): scout, inspector, sculptor, animator, editor, painter, designer, notion, slack, sentinel, superagent, inst_image, inst_blender, inst_figma, inst_video, inst_web, voice.
- Har agentning o'z `role.md`, `app.json`, `inner/{planner,doer,checker}.md` tuzilmasi bor. Yangi agent qo'shish — asosan `subagents/<nom>/` papkasini yaratish.
- Subagentlar `conduit` CLI orqali ishga tushadi: `run/status/result/wait/watch/list/kill-all/tools/budget`.
- Universal agent qatlami: `agents.json` (13 agent yozuvi) orqali tashqi CLI agentlar (agy, opencode, claude, codex, gemini, cursor, qwen, kimi, glm, copilot, aider va hokazo) bir xil interfeysda ulanadi.

### 4.2. Real vositalar (tooling)
`backend/tools.py` ichida 20+ CLI tool (kanonik nomlar): `screenshot`, `interact_web`, `web_search`, `model_create`, `site_build`, `run_process`, `get_logs`, `check_goal`, `blender_headless_exec`, `blender_video`, `blender_anim_scene`, `runscript`, `figma_sync`, `gen_image`, `video_render`, `anim_render`, `notion_api`, `security_scan`, `slack_api`, `voice_speak/clone/convert/doctor/catalog/stream`.
- Dalil/artefakt majburiy: bo'sh "bajarildi" emas, real fayl/URL/log kerak.
- `check_goal` dalilni tekshiradi; eski dalil qayta ishlatilmaydi.

### 4.3. Sayt generatori (design + code)
`backend/site_builder.py` (katta generator) + `site_spec.py`, `site_copy.py`, `site_art.py`, `site_images.py`, `site_3d.py`:
- Talab matnidan brend, soha, rang, bo'limlar, CTA, kontakt, 3D rejim aniqlanadi.
- `index.html` + `assets/{styles.css,app.js,editor.js}` + `design-spec.md` + `site.json` yoziladi.
- 4 layout/hero varianti, multi-page (about/contact), ko'p seksiyali kompozitsiya.
- LLM copy (`site_copy.py`): faol dvigatel orqali matn; `.cmd` shim muammosi va kvota uchun zaxira engine fallback bor; yiqilsa template fallback.
- Rasm: Openverse (commercial+modification) foto yoki deterministik SVG art (`site_art.py`).
- 3D: raw WebGL (`assets/scene3d.js`) + model embed imkoniyati; `prefers-reduced-motion` va WebGL fallback bor.
- Inline tahrir: `?edit=1` (editor.js), yuklab olish.
- Brend logotipi: `write_site(..., logo_path=...)` -> `assets/brand/logo.<ext>` va headerda `<img>`.
- Sifat o'lchovi: overflow/JS xato/asset/3D FPS (`site_quality`).

### 4.4. 3D / model pipeline
- Parametrik GLB: `model_create` (cube/chair/table/lamp/cup/vase/robot), `backend/model_gen.py`.
- Model kutubxonasi/API: `/api/models`, `/api/models/file` (`backend/model_library.py`).
- AI 3D (lokal/remote): `backend/ai3d/{generate,mesh_qc,postprocess,wsl_bridge,remote}.py`, hujjat `docs/AI_3D_LOKAL.md`. GPU/VRAM va alohida Python muhit talab qiladi; litsenziya foydalanuvchi zimmasida.
- Blender: `blender_recipes.py`, `blender_standards.py`, headless render/video.

### 4.5. Studio UI (frontend, Next.js)
`frontend/src/app/page.tsx` + komponentlar (`ChatSidebar`, `ChatPanel`, `Window1Terminal`, `Window2Browser`, `ResultDock`, `Model3DViewer`, `SitesView`, `AgentsView`, `ProjectsView`, `MemoryView`, `OperatorView` va boshqalar):
- Chat + Terminal panel (Ctrl+`), task holati/pill, evidence, “Natijani ochish”.
- Sidebar: chatlar, qidiruv, pin/rename/delete, dvigatel tanlash va holati.
- 3D/Render dock: GLB ko'rish (node/skin/animatsiya), render ko'rish.
- Sites bo'limi: sayt yaratish, preview, tahrirlash, 3D chip.
- Jonli brauzer ko'rinishi, WS eventlar.

### 4.6. Backend API
`backend/main.py` (FastAPI, ~120 endpoint). Asosiy guruhlar:
- Health/auth: `/api/health`, `/health`, `/api/ws-ticket`.
- Engine/agent: `/api/engine/status`, `/api/engine/select`, `/api/agent/status`, `/api/subagents`.
- Tasks: `/api/tasks`, `/api/tasks/{id}`, status/result/artifacts/logs/report/retry, deepx, swarm, project, self-heal.
- Chats: `/api/chats` CRUD, messages, task biriktirish.
- Browser: `/api/browser/*`, `/api/screenshot/latest`.
- Sites/models/files: `/api/sites*`, `/api/models*`, `/api/inputs`, `/api/artifacts/file`.
- Memory/brain/heart/approvals/healing/kernel settings/metrics.

### 4.7. Creative Suite — subagent-instrumentlar (AE / DaVinci / Premiere / Maya / Photoshop)
Ilovalar **butunlay o'rnatilmaydi** — ularning kerakli vositalari subagent-instrument sifatida qo'shilgan (UCTI — Universal Creative Tool Interface).

| Tool | Subagent | Real ilova | Fallback |
|---|---|---|---|
| `ae_motion` | animator | After Effects | `anim_render` |
| `resolve_timeline` | editor | DaVinci Resolve | `video_render` |
| `premiere_cut` | editor | Premiere Pro | `video_render` |
| `maya_rig` / `maya_anim` | sculptor / animator | Autodesk Maya | `blender_headless_exec` |
| `ps_image_edit` | painter | Photoshop | `gen_image` |

- Ishga tushirish: `python tools.py creative_tool <tool> "<loyiha>" <chiqish> [--app ...] [--cmd ...]`.
- Real ilova `apps.json` + PATH orqali aniqlanadi (`check_app_status`); topilmasa ochiq fallback ishlaydi va real fayl qaytaradi.
- Har bir tool: `tools/adapters/<nom>_adapter.py`, `skills/<nom>/SKILL.md`, `tools/registry.json` yozuvi (`inspector_passed: true`), subagent `role.md` allowlist.
- Token: subagent `config/api_token` dan oladi, alohida Adobe/Autodesk token talanmaydi; `config/engine_state.json` da `creative_token_borrowed: true` yoziladi.
- Audit: `python backend/verify_creative_suite.py` → `evidence/creative_suite/report.json` (GLOBAL VERDICT: PASS).
- Testlar: `backend/tests/test_creative_suite.py` (51 passed).

## 5. Arxitektura (oddiy oqim)

```text
Foydalanuvchi (UI / CLI / exe)
        |
        v
Frontend (Next.js :3000)  <->  Backend API (FastAPI :8000)
                                      |
                         +------------+-------------+
                         |            |             |
                    Subagent engine  Tools        Site/3D pipeline
                    (cli_runner,     (tools.py,   (site_builder,
                     task runner,     blender,     model_gen, ai3d,
                     watchdog)        ffmpeg, ...) site_images/spec)
                         |            |
                         +------> Artefaktlar / workspaces / logs / DB
```

Muhim papkalar:
- `backend/` — API, engine, tools, generatorlar, testlar.
- `frontend/` — Next.js UI.
- `subagents/` — agent rollari va ichki promptlar.
- `workspaces/` — vazifa chiqishlari/artefaktlar.
- `config/` — `api_token`, `engine.json`, `engine_state.json`.
- `docs/` — texnik hujjatlar.
- `scripts/` — build/acceptance/probe skriptlar.
- `dist/Conduit Studio/` — paketlangan ilova.

## 6. Ishga tushirish

### 6.1. Talablar
- Python 3.10+ (tekshirilgan 3.12/3.14 muhitlar bo'yicha yozuvlar bor).
- Node.js 18+.
- Windows uchun `pywinpty` (terminal PTY).
- FFmpeg (video/animatsiya).
- Playwright/Chromium (brauzer skrinshot/interact).
- ixtiyoriy: Blender, GPU (AI 3D), Notion/Slack tokenlari.

Tekshiruv:
```bash
python conduit.py doctor
```

### 6.2. Tez ishga tushirish (Windows)
```bat
CONDUIT.bat
```
yoki ish stoli yorlig'i orqali exe.

### 6.3. Dev rejim
```bash
# backend
cd backend
python -X utf8 serve.py        # supervisor, :8000

# frontend
cd frontend
npm run dev                    # :3000
```

### 6.4. CLI
```bash
python conduit.py list
python conduit.py run scout "https://example.com ni ochib skrinshot ol"
python conduit.py status <task_id>
python conduit.py result <task_id>
```

## 7. Build / dist (Windows exe)

Spec: `Conduit Studio.spec`. Build skript: `scripts/build_app.py`.

```bash
python scripts/build_app.py
```
Bu frontend standalone build + PyInstaller + staging + smoke qiladi. Natija: `dist/Conduit Studio/`.

Ishlatish:
```bash
"dist/Conduit Studio/Conduit Studio.exe"              # servislar + desktop oyna
"dist/Conduit Studio/Conduit Studio.exe" --no-window  # faqat servislar
"dist/Conduit Studio/Conduit Studio.exe" --check      # JSON self-check
"dist/Conduit Studio/Conduit Studio.exe" --stop
```

Cheklovlar: `--windowed` ishlatilmaydi (antivirus bootloader muammosi); konsol yashirilmaydi, desktop oyna pywebview orqali.

## 8. Xavfsizlik va konfiguratsiya

- Backend default `127.0.0.1:8000`.
- `/api/*` (healthdan tashqari) token talab qiladi: `X-Conduit-Token`; WS auth birinchi xabarda.
- Token: `config/api_token` (yoki `CONDUIT_API_TOKEN` / `CONDUIT_API_TOKEN_FILE`).
- Host/Origin allowlist: `CONDUIT_ALLOWED_HOSTS`, `CONDUIT_ALLOWED_ORIGINS`.
- `CONDUIT_API_TOKEN` subagent CLI kontekstiga ataylab berilmasligi kerak (token fayldan olinadi).
- Chegara: bu sandbox emas; agentlar foydalanuvchi huquqida ishlaydi. Ishonchsiz prompt/rol berilmasin.

## 9. Testlar va sifat darvozasi

Backend:
```bash
cd backend
python -X utf8 -m pytest -q
```

Frontend:
```bash
cd frontend
npx tsc --noEmit
npm run lint
npm run build
```

UI/probe skriptlar (repo ildizi/backend): `ui_layout_v2_probe.js`, `ui_sites_probe.js`, `ui_sites_create_probe.js`, `ui_terminal_probe.js` va boshqalar.

Deep-plan:
```bash
python "C:\Users\Kapitan\.config\opencode\skills\deep-plan\scripts\gate.py" scan
python "C:\Users\Kapitan\.config\opencode\skills\deep-plan\scripts\gate.py" verify --json
```

## 10. Nima qilish qolgan (aniq)

`docs/APP_COMPLETENESS.md` bo'yicha:
1. **Windows exe yakunlash** — dist bor, lekin toza Windows VM’da o‘rnatish/ishga tushirish/bitta vazifa PASS qabul sinovi va birinchi ishga tushirish UX tekshiruvi yakunlanishi kerak.
2. **Video yuklash tugmasi** — UI’dan `workspaces/_inputs/` ga yuklash va promptga avtomatik yo‘l qo‘shish.
3. **Operator** — LLM planner + “Operator” bo‘limi (maqsad yozish, start/stop, qadam jurnali); hozir backend/operator loop asosi bor.
4. **Statik sayt model embed** — publish qilingan saytda modelni build vaqtida `assets/models/` ga joylash (401 fallback yo‘q).
5. **Onboarding** — engine/token/“Birinchi vazifa” oqimi, aniq xato sabablari.
6. **Studio’da logo yuklash** — backend `write_site(logo_path=...)` tayyor; UI upload + API ulanishi qolgan.
7. **README/release** — o‘rnatish, ishlatish, cheklovlar, release checklist.

## 11. Muhim fayllar

- `README.md` — umumiy overview.
- `RESUME.md`, `resume.py`, `RESUME.bat` — sessiya davom ettirish kirish nuqtasi.
- `docs/APP_COMPLETENESS.md` — “to‘liq ilova” mezonlari.
- `docs/SESSION_DIAGNOSIS.md` — sessiya diagnostikasi.
- `docs/AI_3D_LOKAL.md` — lokal AI 3D o‘rnatish.
- `.deep-plan/REJA.md`, `PROGRESS.md`, `TEST.md`, `DEBUG.md` — reja, progress, test dalillari.
- `backend/main.py` — API.
- `backend/serve.py` — supervisor/serve/check.
- `backend/tools.py` — tool CLI.
- `backend/site_builder.py` — sayt generatori.
- `backend/operator_agent.py`, `backend/ui_operator.py` — operator.
- `frontend/src/app/page.tsx` — studio UI.
- `Conduit Studio.spec`, `scripts/build_app.py` — packaging.

## 12. Bir jumlada

Conduit — bu lokal AI agentlar studiyasi: chat/terminal/orchestrator + 17 subagent + real toolchain + sayt/3D/video/render pipeline + Windows exe packaging. Asosiy yadro ishlaydi va ko‘p qismi test/CI bilan tasdiqlangan; qolgan ishlar mahsulotni “to‘liq ilova” darajasiga yetkazish (exe qabul sinovi, upload/operator/onboarding/logo UI, model embed, release hujjati).
