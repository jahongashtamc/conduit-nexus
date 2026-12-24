# Nexus / Conduit — loyiha xaritasi

> 2026-12-13 da kod bazasi to'liq o'rganildi. Barcha raqamlar **o'lchangan** (find/wc/AST/sqlite),
> taxmin emas. Maqsad: biriktirilgan ishni yaxlit tushunish va keyingi qadamlar uchun asos.

## 1. Bir qarashda

Conduit — **local-first AI agent studiyasi**: brauzerda ishlaydigan UI, FastAPI backend,
22 subagent, 13 ta CLI engine abstraksiyasi va bitta Windows `.exe` sifatida tarqatiladigan paket.
Agentlar vazifani bajaradi, natija **dalil darvozasi** (`evidence_gate`) bilan tekshiriladi.

| Ko'rsatkich | Qiymat |
|---|---|
| Python | 572 fayl, **90 370 qator** (`.venv/dist/build` siz) |
| Frontend manba | 47 `.tsx`, **11 302 qator** |
| Backend modul | 52 ta yuqori darajadagi `.py` + `engine/`, `ai3d/`, `providers/` |
| API route | **115** ta, 44 guruh |
| SQLite jadval | 23 ta, eng kattasi `logs` — 57 013 qator |
| Testlar | 108 fayl, 796 test funksiyasi, **896 collected** |
| CI | 6 job (backend, backend-windows, voice, frontend, ui, setup) |
| Tarqatish | `dist/Conduit Studio` — **502 MB**, boot ~11 s |

## 2. Qatlamlar

```
Brauzer / pywebview oyna
   │  (token brauzerga chiqmaydi)
   ▼
Next.js 15 (standalone)  ── Route Handler proksisi ──►  FastAPI :8000
   :3000, 27 komponent                                  115 route + 3 WS
                                                             │
                                    ┌────────────────────────┼─────────────────────┐
                                    ▼                        ▼                     ▼
                            ConduitKernel              tools.py (TOOL_SPECS)  site_builder
                       5 rejim: standard/eepx/       model_gen / ai3d        site_store
                       super_agent/deepx/deepsearch  operator / inputs       site_quality
                                    │                        │
                                    ▼                        ▼
                            engine/cli_runner          workspaces/<agent>/...
                           14 engine (agy, opencode, hermes,  (skrinshot, GLB, sayt,
                           claude, gemini, cursor…)   montaj, dalil)
                                    │
                                    ▼
                            SQLite backend/conduit.db (23 jadval)
```

## 3. Backend modullari — rol bo'yicha

| Modul | Vazifasi |
|---|---|
| `main.py` (2428) | 115 route, 3 WebSocket (`/ws/live`, `/ws/task`, `/ws/terminal`), startup reconcile |
| `engine/kernel.py` (1363) | 5 rejim, swarm missiyasi, EEPX/DEEPX tsikllari |
| `engine/cli_runner.py` (2612) | 14 CLI engine, model/fallback, timeout, stream |
| `tools.py` (3935) | agentlar ishlatadigan tool registri va instrumentlar |
| `site_builder.py` (3398) | sayt generatori: HTML/CSS/JS, 3D sahna, model embed |
| `app_adapter.py` (1519) | ilova adapterlari, GLB tekshirish, artefakt |
| `database.py` (1582) | SQLite sxemasi va so'rovlar |
| `evidence_gate.py` (769) | dalil darvozasi: PASS faqat mustaqil tekshiruvdan keyin |
| `agent_rubric.py` | har agent uchun o'lchanadigan mezon |
| `model_gen.py` / `ai3d/` / `models_store.py` | 3D: parametrik GLB, lokal AI 3D, kutubxona |
| `inputs_store.py` | fayl yuklash (allowlist, 512 MB, atomar yozish) |
| `operator_agent.py` / `ui_operator.py` / `operator_planner.py` | UI operatori (Playwright + LLM planner) |
| `security.py` / `security_guard.py` | token middleware, WS ticket, Origin, ruxsatlar |
| `workspace_manager.py` / `memory_manager.py` / `project_runner.py` | papkalar, xotira, loyiha oqimi |

Eng katta fayllar: `tools.py` 3935, `site_builder.py` 3398, `cli_runner.py` 2612,
`main.py` 2428, `database.py` 1582, `app_adapter.py` 1519, `kernel.py` 1363.
`TODO/FIXME`: **1** ta (loyiha toza).

## 4. API yuzasi (115 route)

Eng katta guruhlar: `tasks` 16, `sites` 7, `skills` 7, `memory` 6, `clones` 5, `operator` 5,
`browser` 4, `projects` 4, `approvals` 3, `kernel` 3, `lessons` 3, `tokens` 3, `tools` 3, `apps` 3.

Auth: `x-conduit-token` middleware; ochiq faqat `/api/health`; WS birinchi xabarida ticket
(`/api/ws-ticket`), token URL'ga qo'yilmaydi. Origin tekshiruvi state-changing so'rovlarda.

## 5. Ma'lumot modeli (`backend/conduit.db`, 11.9 MB)

| Jadval | Qator | Jadval | Qator |
|---|---:|---|---:|
| logs | 57 013 | tasks | 792 |
| deepsearch_citations | 1 743 | events | 1 190 |
| deepx_thought_steps | 748 | swarm_stages | 743 |
| user_interactions | 603 | eepx_traces | 352 |
| lessons | 316 | healing_events | 270 |
| approvals | 255 | brain_memory | 255 |
| pipelines | 252 | mvp_blueprints | 189 |
| resource_ledger | 171 | skills | 90 |
| memory | 10 | projects | 2 |

## 6. Agentlar tizimi

- **22 subagent**: 5 instrument (`inst_image`, `inst_video`, `inst_web`, `inst_blender`, `inst_figma`)
  — LLM'siz, to'g'ridan-to'g'ri tool chaqiradi; 17 rol-agent (`scout`, `designer`, `editor`,
  `painter`, `sculptor`, `animator`, `inspector`, `sentinel`, `voice`, `notion`, `slack`,
  `superagent`, `code_reviewer`, `web_researcher`, `data_analyst`, `devops_engineer`,
  `qa_engineer`) — engine orqali.
- **14 engine** (`agents.json`): agy, opencode, opencode_agent, gemini_cli, cursor_cli, qwen_cli, hermes,
  kimi_cli, glm_cli, copilot_cli, aider, crush, claude_code, codex_cli + `env`.
  Har birida model, fallback, timeout, command template.
- **10 ilova** (`apps.json`): blender, after_effects, davinci, premiere, maya, figma, slack,
  notion, unreal_engine_5, sentinel.

## 7. Frontend

- 2 app route: `page.tsx` (butun studio) va `api/[...path]` (tokenli proksi).
- 27 komponent, 12 bo'lim: workstation, agents, brain, network, memory, gallery, apps, projects,
  sites, **operator**, metrics, models.
- Aloqa: `fetch('/api/...')` → Next proksisi → token qo'shadi → FastAPI. Brauzer tokenni ko'rmaydi.

## 8. Testlar va CI

108 fayl, 796 test funksiyasi (parametrlar bilan 896 collected, 1 skipped).
Eng katta to'plamlar: `test_serve_app` 33, `test_operator_planner` 30, `test_evidence_gate` 29,
`test_agent_universality` 22, `test_agent_video_chain` 17, `test_security_gate` 17.

CI 6 job: **backend**, **backend-windows**, **voice**, **frontend**, **ui**, **setup**
(Ubuntu + Windows, Python 3.12, Node 20). Oxirgi run: 6/6 success.

## 9. Tarqatish

`dist/Conduit Studio` (502 MB) = PyInstaller onedir payload + Next standalone + `node.exe` +
backend manbalari. Ishga tushirish `serve.py` orqali (bir xil kod manba va frozen rejimda):
`--check` (o'z-o'zini sinash, JSON), `--stop`, `--print-config`, `--no-window`, `--dev`.
Birinchi ishga tushirish: `config/` + token, port tekshiruvi, oyna (pywebview → Edge `--app`).

## 10. Xavfsizlik chegarasi (kod bo'yicha)

- Token middleware; `/api/health` dan boshqa hamma `/api` token talab qiladi.
- WS: ticket birinchi xabarida, `CONDUIT_WS_AUTH_TIMEOUT` bilan.
- Yuklash: kengaytma allowlist, 512 MB, yarim fayl o'chiriladi.
- Logo: PNG/JPG/WebP, 2 MB, magic-bayt; **SVG rad etiladi** (XSS).
- Nashr saytlari API tokenni bilmaydi → 3D model sayt ichiga nusxalanadi (401 yo'q).
- Operator: `--agent plan` (read-only), `--auto` taqiqlangan, skrinshot sessiya papkasidan.

## 11. Kuchli tomonlar

1. **Dalil darvozasi** — "PASS" faqat mustaqil tekshirilgan artefakt bilan.
2. **Deterministik testlar** — tarmoqsiz, soxta engine/operator bilan; 896 test.
3. **Engine abstraksiyasi** — 13 CLI, bittasi ishlamasa fallback.
4. **Offline-first** — CDN yo'q, `vendor/` va `node.exe` ichida.
5. **Self-healing** — `engine/healer.py`, 270 ta healing event tarixi.
6. **Tarqatish tayyor** — 502 MB exe, `--check` 11 s.

## 12. Texnik qarz va xavflar (o'lchangan)

| Muammo | Dalil | Ta'sir |
|---|---|---|
| `tools.py` 3935 qator monolit | wc -l | har o'zgarish regressiya xavfi |
| `cli_runner.py` 2612 qator, 14 engine | wc -l | paritetni saqlash qiyin |
| SQLite + in-memory holat | `OPERATOR_RUNS`, WS ro'yxatlari | restartda yo'qoladi; ikki instansiya portlashadi |
| Operator LLM narxi | ~27 000 input token/chaqiruv | 10 qadam ≈ 270k token |
| Operator model beqarorligi | 87.4: bo'sh javob (kvota) | demo hali yopilmagan |
| Sayt fayllari testdan o'zgargan | `static/sites/zafar-osh-markazi` (2 marta) | izolyatsiya guard testi yo'q |
| CI vs lokal Python | CI 3.12, lokal 3.14 | versiyaga xos xatolar kech topiladi |
| `actions/*@v4` | CI ogohlantirishi | Node 20 → 24 deprecation |
| Imzosiz exe | `dist` | SmartScreen/antivirus ishqalashi |
| `clones/rea` 168 MB | du | repo hajmi; mahsulot kodi emas |

## 13. Keyingi 5 qadam (prioritet)

1. **Test izolyatsiyasi guard** — "test paytida repo fayllari o'zgarmadi" testi (git snapshot).
2. **Release darvozasi** — `scripts/release.py`: pytest + tsc + lint + build + dist + `gate.py verify`.
3. **Onboarding** — engine/token/port holati + "Birinchi vazifa" (yangi foydalanuvchi 2 daqiqada PASS).
4. **Operator 87.4** — model fallback zanjiri + cooldown, demo PASS bilan yopish.
5. **CI gigienasi** — `actions/checkout@v5`, Python 3.12/3.14 matritsasi.
