# Tarqatish: `Conduit Studio.exe`

Nexus Studio bitta papka sifatida tarqatiladi (`dist/Conduit Studio/`). Ichida
Python ham, Node ham **o'z** nusxasi bilan keladi — foydalanuvchi mashinasida
Python, Node yoki `pip install` kerak emas.

## Nima yig'iladi

```
dist/Conduit Studio/
├── Conduit Studio.exe      PyInstaller launcher = serve.py (supervisor)
├── _internal/              Python payload: fastapi, uvicorn, numpy, onnxruntime, ...
├── backend/                backend manbalari (frozen payload shu yerdan `main` import qiladi)
├── frontend/               Next.js standalone: server.js + traced node_modules + .next/static
├── node/node.exe           o'z Node runtime'i (tizim PATH'iga bog'liq emas)
├── subagents/             17 agent (role.md, app.json, rubric.json)
├── skills/, vendor/
├── agents.json, apps.json
├── BUILD_INFO.json         build vaqti, git sha, Python versiyasi
└── config/                 birinchi ishga tushirishda `api_token` shu yerda yaratiladi
```

Hajm: **~500 MB** (voice modellari `--with-voice` bilan +220 MB).

## Yig'ish

```bash
cd <repo>
python scripts/build_app.py                # frontend build + PyInstaller + staging + smoke
python scripts/build_app.py --skip-frontend # frontend qayta build qilmaslik
python scripts/build_app.py --with-voice    # voice/models ham kiradi (220 MB)
python scripts/build_app.py --no-smoke      # smoke testni o'tkazib yuborish
```

`build_app.py` oxirida **haqiqiy exe'ni** ishga tushiradi:

```
Conduit Studio.exe --check
{"ok": true, "backend": true, "frontend": true, "proxy": true, "seconds": 8.9}
```

`--check` o'lchangan: 8.9 s (backend ~3 s, frontend ~5 s). Skript exit code'ga
qarab 0/1 qaytaradi — yashil bo'lmagan build "tayyor" hisoblanmaydi.

## Ishga tushirish

| Buyruq | Vazifasi |
|---|---|
| `Conduit Studio.exe` | servislar + desktop oyna (pywebview → Edge/Chrome `--app` → brauzer) |
| `Conduit Studio.exe --no-window` | faqat servislar (server/CI uchun) |
| `Conduit Studio.exe --check` | o'z-o'zini sinash: 8000/3000 + proksi, JSON, exit 0/1 |
| `Conduit Studio.exe --print-config` | hal qilingan yo'llar (JSON) |
| `Conduit Studio.exe --stop` | shu ilovaning backend/frontend jarayonlarini o'ldirish |
| `Conduit Studio.exe --dev` | Next.js dev server bilan |

Birinchi ishga tushirishda:
1. `config/`, `logs/`, `workspaces/` yaratiladi;
2. `config/api_token` (64 belgili hex, 0600) yoziladi — brauzer tokenni ko'rmaydi,
   uni Next proksisi server tomonda qo'shadi;
3. portlar tekshiriladi: band bo'lsa **aniq sabab** aytiladi
   (`port 8000 band, lekin u Nexus backend emas`), jim qolmaydi.

## Qabul sinovi

```bash
# ilova ishlab turganda (--no-window yoki oddiy rejim):
python scripts/accept_app.py --agent inst_image
{"ok": true, "task_id": "task_121f5e1f", "status": "PASS", "seconds": 0.8}
```

O'lchangan (2026-12-13, shu mashina): `task_121f5e1f` PASS 0.8 s,
dalil `workspaces/inst_image/evidence/task_121f5e1f/`, PNG 512×512, 6 549 B,
sha256 `de050a284f06`.

## Ma'lum cheklovlar

- **GPU/Blender**: 3D render tashqi `blender.exe` ni talab qiladi; exe ichida
  Blender yo'q. `doctor` uni PATH/env/standart yo'llardan qidiradi.
- **LLM agentlar**: `agy`, `claude`, `codex` — tashqi CLI'lar, tarqatishga
  kirmaydi. Ularsiz `inst_*` agentlari ishlaydi (LLM'siz), rol-agentlar BLOCKED.
- **Playwright Chromium**: brauzer agenti uchun `%LOCALAPPDATA%\ms-playwright`
  kerak (`python -m playwright install chromium`), exe ichida emas.
- **Voice modellari** (`voice/models/*.onnx`, 220 MB): `--with-voice` bilan
  qo'shiladi; aks holda `voice_doctor` "model yo'q" deydi.
- **Terminaldagi `conduit ...` buyruqlari**: PTY ichida `python conduit.py`
  tarjimasi frozen build'da mavjud emas — `conduit.py` repo bilan ishlaydi.

## Portlar

| Port | Xizmat | Env bilan o'zgartirish |
|---|---|---|
| 8000 | FastAPI backend (`Conduit Studio.exe --backend`) | `CONDUIT_BACKEND_PORT` |
| 3000 | Next.js (`node server.js`) | `CONDUIT_FRONTEND_PORT` |

## Nega aynan shunday

- **Backend manba bo'lib qoladi** (`dist/backend/`): backend `__file__` dan
  loyiha ildizini topadi (`apps.json`, `subagents/`, `workspaces/`). Frozen
  modulga o'girilsa bu yo'llar `_internal` ichiga tushib, yozish buzilardi.
- **Node runtime ichida**: statik export qilinsa Next Route Handler proksisi
  yo'qoladi va API token brauzerga chiqadi (xavfsizlik regressiyasi). Shuning
  uchun standalone server + `node.exe` birga tarqatiladi.
- **`--backend` o'zi**: supervisor backendni **bolalar jarayonida** ko'taradi,
  shuning uchun u o'lib qayta tirilsa ham oyna va frontend omon qoladi.
