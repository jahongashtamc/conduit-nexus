# Nexus — AI Agentlar Studiyasi

> Ilgari Conduit nomi bilan tanilgan. CLI buyrug'i `conduit` va repo papkasi o'zgarishsiz qoldi — barcha mavjud skriptlar ishlayveradi.

![CI](https://github.com/jahongashtamc/conduit-nexus/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-black?logo=next.js)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

Nexus — AI agentlar studiyasi: vazifalarni subagentlarga bo'lib beradi va natijani dalil (fayl, render, hisobot) bilan tekshiradi. Hozircha ochiq texnologiyalar bilan ishlaydi: Blender (headless render), Figma REST API (token bo'lsa), FFmpeg va brauzer (Playwright). After Effects, DaVinci, Premiere, Maya va Photoshop bilan integratsiya **hali yo'q** — ular haqida hech qanday "toolari olindi" degan da'vo qilinmaydi.

## ⚡ 3 Qadamda Boshlash (Quickstart)

1. **Ishga tushirish:** ish stolidagi `Conduit AI Studio` yorlig'ini bosing — u `dist/Conduit Studio/Conduit Studio.exe` ni ishga tushiradi (dasturchi yo'li: `CONDUIT.bat`).
2. **Tekshirish:** terminalda `python conduit.py doctor` — hamma narsa tayyorligini ko'rsatadi.
3. **Birinchi vazifa:** `python conduit.py demo scout` — agent brauzer ochadi, skrinshot oladi va PASS qaytaradi.

Har bir agentni sinash:
```bash
python conduit.py demo sculptor   # haqiqiy Blender 3D render
python conduit.py demo painter    # gen_image bilan PNG
python conduit.py demo editor     # FFmpeg bilan MP4 video
python conduit.py demo animator   # keyframe'dan GIF animatsiya
python conduit.py demo designer   # Figma spec sinxronizatsiya
```

## 📦 MVP Holati (nima tayyor)

| Tizim | Holat |
|---|---|
| 22 subagent (`subagents/`), `run/status/wait/list/kill-all` | ✅ |
| Real instrumentlar: screenshot, interact_web, blender (haqiqiy render — 1080p MP4 tekshirilgan), figma, gen_image (PIL), video_render (FFmpeg MP4), anim_render (GIF), notion_api, slack_api | ✅ |
| Creative Suite instrumentlari: `ae_motion`, `resolve_timeline`, `premiere_cut`, `maya_rig`, `maya_anim`, `ps_image_edit` — UCTI (real ilova yoki Blender/FFmpeg/PIL fallback), `creative_tool` CLI | ✅ 51 test, audit PASS (`evidence/creative_suite/report.json`) |
| Jonli brauzer ko'rinishi (Jonli tab, 1.5s yangilanish) | ✅ |
| Studio terminali: haqiqiy PTY (pywinpty), `conduit` CLI terminal ichida ishlaydi | ✅ |
| Suhbat xotirasi (agent foydalanuvchi uslubini o'rganadi) | ✅ |
| DeepSearch (jonli GitHub/npm/PyPI qidiruv) + DeepX (litsenziya/xavfsizlik baholash) | ✅ end-to-end tekshirilgan: task_ff8168e6 — DeepSearch 5 manba → DeepX 5 nomzod → 4 bosqichli fikrlash → MVP scaffold → Swarm 3 bosqich PASS → Sentinel audit hisoboti (798.57s; ball hali qattiq yozilgan, DEBUG.md 30-bo'lim) |
| DeepX Swarm artefaktlari: haqiqiy fayl yoziladi (`workspaces/<agent>/artefact_*.out`) | ✅ soxta nom bug'i tuzatildi, `test_write_stage_artifact_real_file` |
| Sentinel sertifikati faqat auditdan keyin: blueprint `PENDING_AUDIT` → real ball bilan yangilanadi; UI qattiq "100% XAVFSIZ" o'rniga real holat | ✅ |
| Watchdog: heartbeat timeout, osilgan jarayonlarni yopish | ✅ |
| Watchdog: backend/frontend o'lsa 10s da avtomatik qayta ishga tushirish (desktop_app.py + conduit_app.py) | ✅ |
| Desktop ilova (Edge/Chrome --app, ish stoli yorlig'i) | ✅ |
| Standalone exe: `dist/Conduit Studio/Conduit Studio.exe` (PyInstaller, konsol log oynasi bilan) | ✅ qurilgan: 527 MB, `python scripts/build_app.py`, `--check` → `ok:true` (13.5s) |
| Dvigatel: `agy` (Gemini) | ✅ |
| Dvigatel: `opencode` (OpenCode CLI) | ✅ o'z auth'i orqali — inspector PASS (task_14b5715b), painter PASS (task_775c4bf5, gen_52861.png), sculptor PASS (task_d7836011), DeepX quvuri PASS (task_ff8168e6), standart rejim regressiya PASS (task_2d710907, test_qalqon.png) |
| Dvigatel: `crush` (Charm) | ⚠️ sozlangan; Gemini free kunlik token kvotasi tugagan — ertalab ~11:00 RTZST dan keyin ishlaydi (halol "retry in 19h14m" xatosi ko'rinadi, task_91ecaeba) |
| Dvigatel: `claude` (Claude Code CLI) | ⚠️ auth kerak — OmniRoute gateway o'chirildi (foydalanuvchi talabi); login qilingach ishlaydi |
| Dvigatel: `codex` (OpenAI Codex CLI) | ⚠️ OpenAI auth kerak (`codex login`) |
| OmniRoute | ❌ olib tashlandi — har bir agent o'z auth/backend'idan foydalanadi |
| Qabul sinovi (H): 3 agent PTY terminalda `conduit run` → PASS | ✅ claude (task_c8ddeccd), agy (task_e7ca6e3b), codex (task_d56165f4) |
| Jonli sahna model shakllanishi: 128 preview_frame, dalil kadrlari | ✅ task_af027ef3, `live_scene_evidence_*.png`, `form_scene_agy.mp4` (5s 1080p) |
| Universal agent qatlami: `agents.json` — har qanday CLI agent (agy, claude, Codex, Gemini CLI...) bitta JSON yozuv bilan qo'shiladi | ✅ |
| MCP'siz rejim: Conduit chaqiruvlari MCP yuklamaydi (claude `--strict-mcp-config`, ~9s) | ✅ |
| Jonli sahna: `/ws/task/{task_id}` — qadam hodisalari + preview kadrlar | ✅ |
| `conduit watch <task_id>` — vazifani jonli kuzatish | ✅ |
| Haqiqiy Blender video render: `tools.py blender_video` (120 kadr 1080p → MP4 tekshirilgan) | ✅ |
| FFmpeg | ✅ o'rnatilgan (WinGet `Gyan.FFmpeg` 9.0.2), PATH'da |
| Notion/Slack real integratsiya | ⚠️ token kerak (`NOTION_TOKEN`, `SLACK_BOT_TOKEN`) |
| `tools/vendor/` (uchinchi tomon asboblari) | ❌ repo ichida yo'q — `THIRD_PARTY.md` ga qarang |
| Ko'p foydalanuvchi / auth / cloud | ❌ MVP doirasidan tashqari |

## 2026-11-21 qayta tekshiruv (dalil bilan)
- `python conduit.py doctor` → **0 FAIL** (FFmpeg 9.0.2, Blender 5.2, agy/opencode/claude/codex PATH'da).
- Haqiqiy Blender video: `workspaces/sculptor/conduit_spin_cube.mp4` — 120 kadr, 1920x1080, 24 fps, 5.0 s, h.264, ~925 KB (test-pattern emas, yoritilgan 3D kub).
- Universal: `agents.json` ga bitta yozuv qo'shish bilan yangi agent qo'shiladi (kod o'zgarishi yo'q) — `/api/engine/status` darrov ko'rsatadi.
- DeepSearch manba xatolari (masalan GitHub code search HTTP 401) `source_errors` ga yozilib, Report/log'larda ko'rinadi.

## 🚀 O'rnatish va Talablar

- **Python**: 3.10+ (tekshirilgan: 3.12.10)
- **Node.js**: v18+ (tekshirilgan: v24.21.0)
- **pywinpty**: `pip install pywinpty` — terminal PTY uchun **majburiy**. Busiz interaktiv CLI (`agy`, `claude`) osilib qoladi.
- **FFmpeg**: `winget install Gyan.FFmpeg` — `video_render` va `anim_render` uchun. PATH'da bo'lishi shart.

Tekshirish: `python conduit.py doctor` — 0 FAIL bo'lishi kerak.

### Desktop ilova sifatida ishga tushirish (tavsiya etiladi)

Windows'da ish stolidagi **Conduit AI Studio** yorlig'ini bosing, yoki:
```bash
CONDUIT.bat
```

Launcher backend (8000) va frontendni (3000) o'zi ishga tushiradi, tayyor
bo'lishini kutadi va Conduit'ni manzil qatorisiz alohida desktop oynasida
ochadi. To'xtatish uchun `stop_conduit.bat`.

### Standalone exe (app versiyasi) — `serve.py`

`dist/Conduit Studio/` — **o'z-o'zini to'ldiradigan** ilova: Python ham, Node ham
ichida. Foydalanuvchi mashinasida `pip install` / `npm install` kerak emas.

```bash
python scripts/build_app.py      # frontend standalone build + PyInstaller + staging + smoke
```

Build oxirida haqiqiy exe o'zini sinaydi:

```
[build] Smoke test: --check
[build] --check JSON: {"ok": true, "backend": true, "frontend": true, "proxy": true, "seconds": 8.9}
```

Ishga tushirish va boshqarish:

```bash
"dist/Conduit Studio/Conduit Studio.exe"              # servislar + desktop oyna
"dist/Conduit Studio/Conduit Studio.exe" --no-window  # faqat servislar
"dist/Conduit Studio/Conduit Studio.exe" --check      # JSON bilan o'z-o'zini sinash
"dist/Conduit Studio/Conduit Studio.exe" --print-config
"dist/Conduit Studio/Conduit Studio.exe" --stop
```

Qabul sinovi (ishlab turgan ilovaga haqiqiy vazifa):

```bash
python scripts/accept_app.py --agent inst_image
# {"ok": true, "task_id": "task_121f5e1f", "status": "PASS", "seconds": 0.8}
```

Tafsilot: [docs/DISTRIBUTION.md](docs/DISTRIBUTION.md) — dist tarkibi, portlar,
cheklovlar (Blender/GPU, LLM CLI'lar, Playwright, voice modellari).

**Muhim:** `--windowed` ishlatmang — antivirus PyInstaller'ning `runw.exe`
bootloaderini o'chirib tashlayapti. `--console` bilan build qilinadi; konsol
oynasi `serve.py` ichida yashirilmaydi (u log manbai), oyna esa pywebview orqali
ochiladi.

`conduit_app.py` — dasturchi uchun launcher (repo ichida, `.venv` + Node kerak).

Watchdog: ikkala launcher ham har 10s da backend/frontend sog'lig'ini
tekshiradi — xizmat o'lsa avtomatik qayta ishga tushiriladi.

Qo'lda boshqarish:
```bash
python conduit_app.py              # odatdagi ishga tushirish
python conduit_app.py --dev        # Next.js dev server bilan
python conduit_app.py --no-window  # faqat servislar, oyna ochilmaydi
```

### Backendni alohida sozlash:
```bash
cd backend
python -m pip install -r requirements.txt
npm install            # jonli brauzer paneli uchun Node playwright
python main.py
# Backend http://localhost:8000 da ishga tushadi
```

`npm install` faqat backend papkasida kerak: brauzer paneli Node helper
ishlatadi va Python Playwright uning `require('playwright')` talabini
qondirmaydi. `python conduit.py doctor` buni alohida tekshiradi.

### Frontendni alohida sozlash:
```bash
cd frontend
npm install
npm run dev
# Dashboard http://localhost:3000 da ochiladi
```

---

## 🧩 Yangi Subagent Qo'shish (Faqat papka nusxalash orqali!)

Conduit'da yangi subagent yaratish uchun **birorta qator dastur kodi o'zgartirilmaydi**. Tizim avtomatik ravishda `subagents/` papkasini skan qiladi.

1. `subagents/` papkasi ichida yangi nomli papka yarating, masalan `subagents/writer`:
   ```bash
   cp -r subagents/scout subagents/writer
   ```
2. Fayllarni o'zgartiring:
   - `subagents/writer/role.md` — Subagent nomi, uning roli, vazifasi va ruxsat berilgan toollar.
   - `subagents/writer/app.json` — Bog'langan dastur (masalan VS Code yoki Figma), faollik holati (`active` yoki `later`), ikonka va tavsif.
   - `subagents/writer/inner/planner.md` — Vazifani rejalashtirish ko'rsatmasi.
   - `subagents/writer/inner/doer.md` — Vazifani bajarish qadamlari.
   - `subagents/writer/inner/checker.md` — Natijani tekshirish qoidalari.
3. Backend darhol yangi agentni aniqlaydi va dashboard'da ko'rsatadi!

---

## 🏛️ Arxitektura va Tuzilma

```
conduit/
├── apps.json                  # Boshqariladigan ilovalar ro'yxati va holati
├── subagents/                 # Subagentlar katalogi (modular)
│   ├── scout/                 # Brauzer qidiruv agenti (Faol)
│   │   ├── role.md
│   │   ├── app.json
│   │   └── inner/
│   │       ├── planner.md
│   │       ├── doer.md
│   │       └── checker.md
│   ├── inspector/             # Tizim sinovchisi va auditori (Faol)
│   ├── sculptor/              # 3D agenti (Blender headless render)
│   ├── animator/              # Animatsiya agenti (GIF/MP4)
│   ├── editor/                # Montaj agenti (FFmpeg)
│   ├── painter/               # Rasm agenti (PIL)
│   ├── designer/              # Dizayn agenti (sayt generatori / Figma spec)
│   ├── code_reviewer/         # Kod auditi agenti (review.md)
│   ├── web_researcher/        # Manbali web tadqiqot agenti (research.md)
│   ├── data_analyst/          # Ma'lumot tahlili agenti (analysis.md)
│   ├── devops_engineer/       # CI/CD va infratuzilma agenti (devops_report.md)
│   └── qa_engineer/           # Test muhandisi agenti (qa_report.md)
├── backend/                   # FastAPI + SQLite + WebSockets
│   ├── main.py
│   ├── database.py
│   ├── apps_manager.py
│   ├── subagent_engine.py
│   └── tests/
└── frontend/                  # Next.js + React + Tailwind + GSAP
    ├── src/
    │   ├── app/
    │   ├── components/
    │   └── lib/
    └── package.json
```

## 🔐 Xavfsizlik chegarasi (lokal API)

- Backend faqat `127.0.0.1:8000` da tinglaydi. Barcha `/api/*` (dan `GET /api/health` mustasno) `X-Conduit-Token` talab qiladi; WebSocket'lar ulangandan keyin birinchi xabar sifatida `{"type":"auth","token":"..."}` yuboradi (aks holda `1008` bilan yopiladi).
- Token birinchi ishga tushishda `config/api_token` faylida yaratiladi (`.gitignore`da). Boshqa joy: `CONDUIT_API_TOKEN` env yoki `CONDUIT_API_TOKEN_FILE`.
- Brauzer token olmasligi uchun frontend `/api/*` so'rovlarini Next Route Handler orqali proksilaydi; `/ws/*` to'g'ridan-to'g'ri backendga ulanadi.
- `Host` va `Origin` oq ro'yxat bilan tekshiriladi: `CONDUIT_ALLOWED_HOSTS`, `CONDUIT_ALLOWED_ORIGINS` (vergul bilan), WS auth kutish vaqti `CONDUIT_WS_AUTH_TIMEOUT` (soniya, standart 1.5).
- Terminal endi faqat loopback'dan ochiladi — LAN (`192.168.*`, `10.*`, `172.*`) yopildi; kerak bo'lsa `CONDUIT_ALLOWED_HOSTS` ga qo'shing.
- Halol chegara: token CSRF/DNS-rebind himoyasi, agent sandbox emas. Agentlar sizning foydalanuvchi huquqlaringizda ishlaydi, shuning uchun ishonchsiz prompt/rol bermang.

## 🏗️ Generatsiya, evolyutsiya va agent ulanishi

**MVP scaffold (DEEPX rejimi).** `scaffold_mvp` endi faqat spets JSON yozmaydi: `backend/project_scaffolder.py` haqiqiy minimal loyiha fayllarini yaratadi (Next + FastAPI + `schema.sql` + smoke test + README). Halollik qoidalari:

- Manifest `SCAFFOLD_MANIFEST.json` da `status: written_unverified`, `runtime_verified: false`, `install_run: false` — qaramliklar o'rnatilmagan va ilova ishga tushirilmagan.
- Bo'sh SQLite'da `schema.sql`, `py_compile`, `json.loads` haqiqatan bajariladi; TypeScript/Next build tekshirilmagan (`tsc_verified: false`).
- Spetslar `template_baseline` deb belgilanadi — promptga moslashtirilgan deb da'vo qilinmaydi.
- UI'da fayllar soni, sintaksis holati va «Loyihani yuklab olish (.zip)» ko'rinadi.

**Evolyutsiya.** Saboq (`lessons`) vazifa natijasidan yoziladi: PASS bo'lsa ham faqat dalilda takrorlanadigan buyruq zanjiri bo'lsa skill taklif qilinadi; FAIL/BLOCKED uchun diagnostik saboq. Tasdiqlash (`POST /api/lessons/{id}/approve`) skill yaratmasa 409 qaytaradi — «approved» yolg'on holati yo'q. Faol skilllar `build_agent_prompt` orqali agent promptiga kiradi (agent + kalit so'z bo'yicha, maksimum 4). `/api/skills/{id}/test` agent ishga tushirmaydi; faqat prompt in'ektsiyasini tekshiradi.

**Agent ↔ studiya.** Chaqirilgan CLI agent `CONDUIT_API` oladi, `PATH`da `<loyiha>\bin` bo'ladi (`conduit` ishlaydi). `CONDUIT_API_TOKEN` ataylab berilmaydi — `conduit` tokenni `config/api_token` dan o'qiydi va hech qachon chop etmaydi. `conduit run/wait/status/result --json` orqali agent boshqa agentni chaqira oladi; dalil sifatida `task_id` va status JSON ko'rsatiladi.

**Sayt generatori.** `tools.py build_site "<talab>"` bitta sahifali sayt yaratadi: `index.html` + `assets/{styles.css,app.js,editor.js}` + `design-spec.md` + `site.json`. Brend, soha, rang va aniq taklif talab matnidan o'qiladi (`<Brend> uchun sayt: ...`), bo'limlar tartibi 4 layout variantidan tanlanadi, `?edit=1` bilan matnni brauzerda tahrirlash va `index.html` yuklab olish mumkin. Rasmlar ham kod bilan generatsiya qilinadi: `site_art.py` brend palitrasida deterministik SVG art yozadi (`assets/art/hero.svg`, `backdrop.svg`, `work-N.svg`), showcase kartochkalarida `<img alt loading>` sifatida ishlatiladi - tashqi rasm modeli yoki tarmoq kerak emas. Foto rejimi (standart): `site_images.py` Openverse'dan kalitsiz, faqat `commercial`+`modification` litsenziyali haqiqiy fotolarni yuklaydi (`assets/photos/*.jpg` + `CREDITS.json`), CTA foniga va showcase kartalariga qo'yiladi; foto topilmasa SVG art zaxira bo'lib qoladi, `CONDUIT_SITE_IMAGES=code` bilan o'chiriladi.

**3D rejim.** Talabda `3D` (yoki `uch o'lcham`, `WebGL`, `volumetrik`) bo'lsa sayt `immersive` layoutda chiqadi: hero'da haqiqiy `<canvas>` va `assets/scene3d.js` — tashqi kutubxonasiz raw WebGL (ikosaedr, flat shading, `--accent`/`--accent-2` yorug'lik, DPR chegarasi, `IntersectionObserver` pauza). `prefers-reduced-motion` da bitta statik kadr, WebGL bo'lmasa CSS gradient fallback. Sifat o'lchanadi: `quality.three_d.runtime {canvas, webgl, fps}`; canvas yo'q, WebGL yo'q yoki fps < 10 bo'lsa ogohlantirish yoziladi. Brauzer regressiyasi: `node backend/site3d_probe.js <index.html>` (`STRICT=1` bilan CI uchun).

**Saytlar bo'limi.** Studiyada ≡ → «Saytlar»: talab yoziladi, «3D rejim» chipi immersive layoutni tanlaydi, natija darhol kartada ko'rinadi (jonli preview iframe), «Tahrirlash» `?edit=1` rejimini ochadi. API: `GET/POST /api/sites`, `GET/DELETE /api/sites/{slug}` — generatsiya `static/sites/<slug>/` ga yoziladi, `measure=true` bo'lsa gorizontal toshish, JS xatolari va 3D FPS o'lchanadi. Brauzer regressiyasi: `node backend/ui_sites_probe.js`.


## O'rnatish (boshqa PC)

Loyiha boshqa kompyuterga ko'chirilganda bitta buyruq yetarli:

```bash
# Linux / macOS
bash setup.sh
```

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -File setup.ps1
```

Skript nima qiladi: `.venv` yaratadi, `backend/requirements.txt` ni o'rnatadi, frontend uchun `npm ci`,
Playwright Chromium'ni yuklaydi, `config/api_token` ni yaratadi (mavjud bo'lsa qayta ishlatadi) va
`python backend/doctor.py` bilan muhitni tekshiradi.

Tez sinov uchun (CI kabi):

```bash
SKIP_FRONTEND=1 SKIP_BROWSER=1 CONDUIT_SETUP_SKIP_DOCTOR=1 bash setup.sh
```

Windowsda mos muhit o'zgaruvchilari: `$env:SKIP_FRONTEND=1` va hokazo.

Ishga tushirish:

```bash
cd backend && python -X utf8 serve.py     # API :8000 (supervisor bilan)
cd frontend && npm start                  # UI :3000
```

`doctor` endi API token mavjudligini va DB sxema versiyasini (`schema_meta`) ham tekshiradi.
