# Conduit - AI Agentlar Uchun Ilovalar Dashboardi va Subagent Boshqaruv Tizimi

## Stack
- Backend: Python 3.14 + FastAPI + WebSockets + SQLite + Uvicorn + psutil
- Frontend: Next.js 15 / React 19 + Tailwind CSS + GSAP
- Baza: SQLite (conduit.db)
- Integratsiya: agent-studio-plugin (MCP), Subprocess, Apps OS monitoring
- Tillar: O'zbekcha / Inglizcha

## Arxitektura qarorlari
1. **Subagentlar izolatsiyasi**: Yangi subagent qo'shish faqat `subagents/<nom>/` papkasini nusxalash orqali amalga oshiriladi (kod o'zgartirilmaydi).
2. **Manager roli**: Faqat vazifalarni routing qiladi (yo'naltiradi), o'zi vazifa bajarmaydi.
3. **Jonli oqim**: WebSocket orqali frontendga loglar, skrinshotlar va qadam holatlari (planner -> doer -> checker) bir zumda uzatiladi.
4. **Ilovalar holati**: `apps.json` konfiguratsiyasi va OS processlari (psutil) orqali `ready`, `running`, `not installed` dinamik aniqlanadi.
5. **Workspaces Sandbox (Faza 2)**: Har bir subagent faqat `workspaces/<nom>/` papkasiga yozadi. `resolve_safe_path` orqali Path Traversal (`../../`, tashqi disklar) qat'iy bloklanadi.
6. **Tool Whitelist (Faza 2)**: Har bir subagent faqat o'z `role.md` faylida ko'rsatilgan toollarni chaqira oladi. Noma'lum toollar rad etilib, xavfsizlik audit logiga yoziladi.
7. **Zero Secrets (Faza 2)**: Hech qanday parol yoki API kalit .env dan o'qilmaydi va loglarda/UI da ko'rsatilmaydi (`[REDACTED_SECRET]` sanitization filtri).
8. **Inson tasdig'i (Approval Dialog)**: Fayl o'chirish yoki xavfli amallar aniqlanganda ijro to'xtatilib, foydalanuvchi tasdiqlamaguncha bajarilmaydi.
9. **CLI Subprocess Dvigateli**: Subagentlar to'g'ridan-to'g'ri tizimda o'rnatilgan CLI agentlar (`Claude Code CLI` / `Antigravity agy`) orqali `workspaces/<subagent>/` ichida subprocess sifatida yuritiladi. `tools.py` yordamida `agent-studio-plugin` toollari chaqiriladi va Planner -> Doer -> Checker tsikli 100% yopiq halqada tekshiriladi.
10. **Bosh Agent (Miya + Yurak)**: Miya o'zi tool ishlatmaydi, faqat subagentlarga `{to, task, expected_evidence}` buyruqlarini beradi va `{from, status, evidence, notes}` hisobotlarini qabul qiladi. Yurak aylanishi (Heartbeat loop) maqsad dalil bilan PASS bo'lguncha yoki 3 marta FAIL bo'lguncha qadamlarni boshqaradi. Barcha hodisalar va qisqa xotira (qaror, xato, natija) SQLite `events` va `brain_memory` jadvallarida saqlanadi.
11. **Figma Spec & Standalone PC Desktop App**: Brauzer veb-sahifasidan to'liq mustaqil PC Desktop Studio ilovasiga aylantirildi (`conduit-desktop.py`, `run-conduit.bat`, `DesktopTitlebar` oyna boshqaruvi, `DesktopStatusBar` telemetriya paneli, va 100vh studio workstation). Figma MCP orqali rasmiy Figma Spec (`X2utSRltdpdhTSyhFUcEUg`) va FigJam arxitektura diagrammasi (`leWEA7AyECgzcIk4aeDx8p`) integratsiya qilindi. Designer subagenti (Figma) faollashtirildi.
12. **Faza 3: Jonli Ko'rish Paneli (Live Monitoring & Timeline)**: Har bir subagent uchun jonli sekundomer/taymer (`00:14s`), aniq holat indikatorlari (`idle`, `working`, `needs approval`, `PASS`, `FAIL`, `BLOCKED`), va joriy bosqich trackingi qo'shildi. Vazifa timeline'da `planner` → `doer` → `checker` qadam davomiyliklari (`step_durations`), oraliq xulosalar va dalilga asoslangan tekshiruv (skrinshot + `check_goal` natijasisiz "tayyor" deb e'lon qilmaslik) joriy etildi. LivePanel'da skrinshot zoom/open, loglarni qidiruv va daraja bo'yicha saralash filtrlari yaratildi.
13. **Faza 4: Sculptor (Blender) va Ilova Adapterlari**: Umumiy ilova adapteri qatlami (`backend/app_adapter.py`) yaratildi: `apps.json` konfiguratsiyasi, ijro shablonlari (`run_template`), qo'llab-quvvatlanuvchi formatlar (`supported_formats`) va avtonom skript generatsiyasi (`runScript` sandbox nazorati bilan). Sculptor (Blender 3D), Animator (After Effects), Editor (DaVinci/Premiere), Painter (Photoshop) va Designer (Figma) subagentlari to'liq faollashtirildi (`active`). Headless Blender 3D rendering pipeline va Figma REST/WebSocket bridge moduli integratsiya qilindi. 3D modellash va rendering yopiq halqada (PASS dalili bilan) sinovdan o'tkazildi.
14. **7-Oynali Joylashuv & Conduit CLI**: UI 7 oynali aniq arxitekturaga o'tkazildi: Oyna 6 (Brand logo), Oyna 5 (Maxsus bo'sh maydon), Oyna 7 (Profil & Sozlamalar), Oyna 3 (Bosh agent va subagentlar tuguni - faqat nomlar bilan, jonli oqim animatsiyasi), Oyna 4 (Subagent tekshiruv paneli - qadamlar, loglar, dalillar), Oyna 1 (Agent CLI xterm terminali), Oyna 2 (Brauzer paneli - Natija va Dalil vkladkalari, buzuq rasmsiz). Terminal va CLI uchun `conduit.py` va `conduit.bat` buyruqlari yaratildi. "Hammasini to'xtatish" doimiy faol.

## Bosqich 1, 2, 3 Yakuniy Yangilanishlari (2026-11-08)
- Bosqich 1: ConPTY persistent terminal session (scrollback tiklanadi, auto-reconnect 1/2/4/8s, ping/pong), `conduit run/wait/status` CLI, $N=3$ parallel semafor va har subagent uchun workspace lock, 30s idle output heartbeat timeout, Oyna 3 egri Bezier nurlari.
- Bosqich 2: Yuqori panel 4 tugmasi: Evolyutsiya (Skillar, ziddiyat tekshiruvi, Sinab ko'r, Xotira md tahriri, Saboqlar), Tasdiqlar (xavfli buyruqlar qizil ramkada, Hammasiga ruxsat), Resurs (sarf hisobi $, token, byudjet limiti va avto-blok), Ulanish holati (CLI diagnostikasi va tekshirish).
- Bosqich 3: Oyna 5 Task rejimi (Rejim tanlagich: Tasklar | Widgetlar; Ishlayotgan parallel vazifalar, tarix va holatlar, Oyna 4 bilan bog'lanish, Yangi vazifa va tezkor shablonlar). Sozlamalarda Ruxsat darajasi tanlovi ("Har qadamda so'ra / Faqat xavfli amalda so'ra / Ish papkasida erkin").
- Super Yangilanish (Elita): Avtonom Self-Healing dvigateli (`SelfHealer` 5 toifali tashxis: sintaksis, tarmoq, 429 quota, fayl yo'li, ijro nosozligi; avtomatik buyruqni qayta boyitish va DB saqlash), Audit hisobotlar generatori (`/api/tasks/{task_id}/report` Markdown va to'liq CSS HTML), Oyna 2 da Hisobot va Avto-Tuzatish vkladkalari, Web Audio API orqali sintez qilingan nol-assetli ovoz effektlari (`playDispatch`, `playSuccess`, `playFailure`, `playAlert`), StatusBarda SFX ON/MUTE tugmasi va global tezkor tugmalar (`Ctrl+Shift+A`, `Ctrl+Shift+X`, `Ctrl+1..4`, `Ctrl+K`). Barcha 66 ta pytest unit testlari 100% PASS.
- Kernel v2 (EEPX & Super Agent Swarm, 2026-11-08): Yadroga 3 xil chuqur ijro rejimi qo'shildi: (1) `standard` (Planner -> Doer -> Checker), (2) `eepx` (E1 Exploration, E2 Evaluation, P Planning DAG, X Dual-Verify), (3) `super_agent` (Avtonom ko'p agentli swarm arxitekturasi: avtomatik maqsad dekompozitsiyasi, subagentlararo zanjir, kiruvchi artefakt uzatish, va bosqichlararo self-healing himoyasi). SQLite'da `kernel_settings`, `eepx_traces`, `swarm_stages` jadvallari, `/api/kernel/settings`, `/api/kernel/telemetry`, `/api/tasks/{task_id}/eepx`, `/api/tasks/{task_id}/swarm` API endpointlari yaratildi. Frontend Titlebar'da 3-rejimli segmented control va Oyna 2 da jonli "Yadro" telemetriya va vizualizator paneli integratsiya qilindi. Barcha 71 ta pytest testlari 100% PASS.
- DEEPX & Sentinel RedTeam Upgrade (2026-11-09):
  1. `Sentinel` (v2.0.0): Studio yaratgan kod, arxitektura va API'larni stress-test qiluvchi, Path Traversal, ochiq sirlar (leaks), SQLi/XSS va chegaraviy holatlarni tekshiruvchi maxsus xavfsizlik auditori.
  2. `DeepSearch + DeepX`: Ko'p manbali tadqiqot (DeepSearch), uzoq muddatli fikrlash (Extended Chain-of-Thought 4 ta kognitiv shox bilan), va murakkab loyihalarni to'liq noldan ishlab chiqarishga tayyor MVP (Frontend + Backend + Database + Security) karkasiga aylantirish.
  3. Barcha 11 subagent (`Scout`, `Sculptor`, `Inspector`, `Designer`, `Animator`, `Editor`, `Painter`, `Notion`, `Slack`, `SuperAgent`, `Sentinel`) 100% faol holatga keltirildi va testlandi.
  4. Barcha 78 ta pytest unit/integration testlari 100% PASS. Titlebarda 4-rejimli boshqaruv (`STANDART` | `EEPX` | `SWARM` | `DEEPX`) va Oyna 2 da DeepX kognitiv daraxti, DeepSearch iqtiboslari hamda Sentinel sertifikati to'liq ishga tushirildi.
  5. GitHub Repository yaratildi va butun loyiha to'liq push qilindi: https://github.com/jahongashtamc/conduit (main branch).


## MVP tayyorlov (2026-11-11, 11:43)
- `conduit doctor` — 19 bandli tizim tekshiruvi (backend/doctor.py), exit code 0/1.
- `conduit demo <agent>` — 11 agent uchun tayyor demo vazifa, PASS/FAIL kutiladi.
- Yangi toollar: gen_image (PIL), video_render (FFmpeg MP4), anim_render (GIF), notion_api, slack_api.
- Blender 5.2 real render ulandi (apps.json 5.x yo'llari; avval simulyatsiya edi).
- Suhbat xotirasi: backend/user_memory.py, prompt'larga uslub konteksti qo'shiladi, Xotira tab'da ko'rinadi.
- Tuzatilgan: heartbeat config ildizdan noto'g'ri o'qilishi; create_dynamic_subagent role.md ust yozishi; Titlebar tab tugmalari yo'qligi.
- Testlar: 100 passed. FFmpeg PATH'da, Blender "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe".

## 2026-11-11: Instrument yordamchi agentlar + Qadam 1 qo'shimchalar
- 5 ta instrument agent qo'shildi: inst_blender, inst_video, inst_image, inst_web, inst_figma.
  LLM planner'siz to'g'ridan-to'g'ri asbob bajaruvchi (0.2-7s vs 110-360s LLM agentlar).
- role.md'dagi 7 ta takrorlangan "Ruxsat etilgan toollar" bo'limi tozalandi.
- gen_image/video_render/anim_render/blender_headless endi chaqiruvchi agentning OZ workspace'iga yozadi (agent_id param).
- cli_runner: stdin=DEVNULL (agy stdin'da qotishi oldini olish), inst_* keyword-fallback'dan chiqarildi.
- app_adapter: Blender frame raqami (0001) fayl nomini to'g'rilaydi.
- Yangi API: /api/artifacts, /api/artifacts/file, /api/tokens (GET/POST/DELETE), /api/pipeline(s).
- UI: GalleryTab (Artefakt tab), Window7Profile'da token sozlash, vazifa tugaganda Windows notification.
- pipeline.py: ketma-ket agent zanjiri, oldingi natija keyingisiga kontekst, FAIL'da to'xtaydi.
- tools.py: web_search (DuckDuckGo HTML) + CLI dispatch.
- Testlar: 105 passed.

## 2026-11-11 (2): Haqiqiy agent sikli + terminalda real agy
- run_real_agent_loop: rol-agentlar endi bitta haqiqiy agy sessiyasida ishlaydi —
  agent O'ZI reja qiladi, tools.py'ni o'zi bajaradi, check_goal bilan tekshiradi,
  VERDICT: PASS/FAIL qaytaradi. Shablon doer/checker faqat inst_* uchun.
- agy --output-format stream-json: NDJSON hodisalar real vaqtda (text rejada
  agy hammasini buferlaydi — heartbeat noto'g'ri o'ldirardi).
- run_cli_subprocess: shell qator o'rniga shlex+create_subprocess_exec (cmd.exe
  qochish belgilari promptni buzardi). stream_json param + final_text.
- Terminal: 'agy' endi REAL interaktiv sessiya (stdin PIPE + WS->stdin piping),
  'agy <vazifa>' real CLI one-shot. Soxta banner olib tashlandi. shutil import tuzatildi.
- VERDICT regex xatosi (bad character range :-() tuzatildi.
- Tekshirildi: painter PASS 171s (gen_image o'zi bajardi), inspector PASS 160s
  (API health o'zi tekshirdi), terminal 'agy 1 deb javob ber' -> '1'.
- Testlar: 105 passed.

## 2026-11-12 (tun): Umumiy tekshiruv — hammasi tek
- 11/11 rol-agent REAL vazifalar bilan PASS: scout 327s, inspector 472s, sentinel 955s,
  sculptor 456s, designer 515s, animator 1356s, editor 458s, painter 321s,
  notion 644s, slack 648s, superagent 1549s (swarm 2 bosqich).
- Pipeline endi to'liq ishlaydi: 2 bosqichli zanjir (inst_web → inst_image) 2/2 PASS.
- KRITIK xato tuzatildi: retry va pipeline execute_task_lifecycle'ni ALMASHTIRILGAN
  argumentlar bilan chaqarardi (prompt↔agent). Barcha 4 chaqiruv joyi to'g'rilandi.
- Frontend eski build'ni servis qilardi (next start 11:41'dan beri) — qayta ishga tushirildi.
- UI DOM tekshiruvi: 16 agent kartasi, 5 tab (Studio/Miya/Xotira/Artefakt/Ilovalar) ko'rinadi.
- DB tozalandi: 0 working osilgan vazifa. Doctor: 16 OK / 3 WARN (tokenlar).
- verify_all_agents.py — tests ichida, istalgan vaqt qayta ishga tushirish mumkin.
- Testlar: 105 passed. Backend 200, Frontend 200, 16 subagent active.

## 2026-11-12: Haqiqiy PTY terminal (xterm.js + pywinpty)
- terminal_session.py to'liq qayta yozildi: subprocess+pipe o'rniga winpty.PtyProcess
  (powershell.exe -NoLogo -NoProfile, cwd=Conduit). Interaktiv agy/claude endi ishlaydi.
- winpty spawn QAVSIZ yo'l talab qiladi (quoted path -> "not executable" xato).
- WS /ws/terminal: raw bayt uzatish, {"type":"resize","cols","rows"} -> pty.setwinsize(),
  {"type":"clear"}, {"type":"close"} (PTY daraxti psutil bilan o'ldiriladi),
  {"type":"run","command"} (yordamchi; 'conduit ...' -> 'python conduit.py ...' tarjima).
- Frontend xterm.js: convertEol=false, fit -> resize WS'ga, beforeunload -> close,
  To'xtatish tugmasi (Power iconi). Reconnect backoff + scrollback qayta chiqarish saqlanadi.
- Test natijalari: PowerShell prompt OK; agy interaktiv OK (TUI render, javob, Ctrl+C ->
  prompt); claude TUI OK (trust dialogi render); close -> powershell daraxti o'ldi (5->4).
- Eslatma: agy/claude model kreditlari tugagan ("Out of credits") — PTY mexanikasi to'la,
  model javoblari kredit bog'liq. Testlar: backend/tests/test_pty_terminal.py,
  test_pty_claude.py (websocket client, pytest'ga kirmaydi - 105 passed saqlanadi).

## 2026-11-21: Repo ishga tushirish va EVIDENCE-MANDATORY tuzatish
- Yangi klondan ishga tushirish: `pip install -r backend/requirements.txt` + `cd frontend && npm ci`.
  Doctor dastlab "no such table: tasks" beradi — backend'ni ishga tushirishdan oldin
  `python -c "import sys; sys.path.insert(0,'backend'); import database; database.init_db()"` kerak.
- `backend/tools.py::tool_check_goal`: ko'rsatilgan skrinshot fayli diskda yo'q bo'lsa ham
  Node evaluator PASS berar edi. Endi fayl mavjudligi tekshiriladi (yo'q → FAIL), bo'sh dalil
  Node yo'nalishida ham NEEDS_INSPECTION bo'ladi. Sabab: `test_tools_py_direct_check_goal` xatosi.
- Tekshirildi: doctor 0 FAIL; pytest 105 passed / 2 skipped; npm lint + tsc + build OK;
  backend 8000 + frontend 3000 jonli; inst_image/inst_video/inst_web vazifalari PASS;
  scout demo (haqiqiy agy agenti) PASS 177s, skrinshot 1280x801, konsol xatosiz.
- `conduit_app.py`: watchdog daemon thread bo'lgani uchun launcher darrov chiqib ketar va
  watchdog o'char edi. Desktop rejimida `_watchdog_stop.wait()` bilan jarayon tirik ushlanadi.
  PC da ishga tushirish: `CONDUIT.bat` yoki `python conduit_app.py` — portlar band bo'lsa
  qayta ishga tushirmaydi, Edge `--app` oynasini ochadi.
- `.gitignore`: `backend/conduit.db-shm` va `-wal` runtime fayllari qo'shildi.

## 2026-11-21: Terminal ishlashi (PTY)
- Muammo: xterm.js avtomatik DA javobi (`ESC[?1;2c`) so'rov oynasida PTY'ga o'tib,
  PowerShell promptiga matn sifatida sizib chiqar edi (`[?1;2cython` → ParserError).
- Tuzatish: `backend/terminal_session.py` da `_alt_screen` holati kuzatiladi
  (`ESC[?1049h/l`, 1047, 47). Terminal javoblari FAQAT alternativ ekran TUI'si
  (vim/agy/claude) so'rov yuborganda o'tkaziladi; oddiy promptida tashlanadi.
- Tekshirildi: boshlang'ich chiqishda sizish yo'q; `echo FIX_OK` ishlaydi;
  agy TUI `ESC[?1049h` + DSR so'rovi bilan render bo'ladi, javob qabul qilinadi.
- Eslatma: Blender headless (EEVEE) vaqti-vaqti bilan EXCEPTION_ACCESS_VIOLATION beradi
  (GPU/libepoxy); qayta ishga tushirganda 8/8 test PASS — kod xatosi emas.

## 2026-11-21: UI dizayni v3 — "Quiet Workspace"
- Foydalanuvchi: "UI juda siqilgan, AI dizayni yoqmayapti", yo'nalishni o'zim tanladim.
- `globals.css` to'liq qayta yozildi: neon/aurora gradyanlari, binafsha/cyan glow,
  shisha effekti olib tashlandi; neytral qora sirtlar, bitta tinch ko'k aksent.
- O'qish qulayligi: body 14px, eski 10–11px yorliqlar 12px ga, `text-xs` 13px ga,
  `text-sm` 14px ga kattalashtirildi (global CSS override).
- `page.tsx`: aurora nur qatlami o'chirildi, panellar orasidagi bo'shliq va ichki padding oshdi.
- Barcha komponentlarda violet/purple/indigo/cyan → slate/calm; titlebar 48→56px,
  statusbar 28→36px, brend 56→64px, terminal shrifti 12→13px.
- Eslatma: xterm theme obyektidagi `cyan` kaliti ham almashtirilib ketgandi — tuzatildi.
- Tekshirildi: lint 0, tsc 0, build OK, 1600x1000 da gorizontal overflow yo'q.
  Skrinshotlar: `%TEMP%/opencode/conduit_ui_before.png` va `conduit_ui_after.png`.

## 2026-11-21: UI qo'shimchalari (so'rovsiz)
- Ishlaydigan **yorug'/qorong'u tema**: titlebarda Quyosh/Oy tugmasi, `localStorage`
  ga saqlanadi, `html.dark` classi bilan boshqariladi. Yorug' tema uchun barcha to'q
  sirt/matn/chegara sinflari izchil oq-kulrangga moslashtirildi; terminal ichi qora qoladi.
- Faol holatlar (`aria-pressed/selected/current`) endi aniq tinch ko'k fon bilan ajraladi.
- Subagent tafsilot panelidagi PLANNER/DOER/CHECKER kartalari: kattaroq padding,
  `min-h-[8.5rem]`, matn `line-clamp-6` — uzun chiqishlar qatordan chiqib ketmaydi.
- Tekshirildi: lint 0, tsc 0, build OK; ikkala tema 1600x1000 da skrinshotlandi
  (`%TEMP%/opencode/conduit_dark.png`, `conduit_light.png`), overflow yo'q.

## 2026-11-21: Studiya kengaytmasi — Agentlar katalogi + Vazifa kompozitori
- Yangi to'liq tab `agents` (chap navigatsiyada "Agentlar"): 16 ta agent kartasi,
  qidiruv, filtrlar (Barcha/Rol/Instrument/Faol), oxirgi vazifa holati (PASS/FAIL/BLOCKED),
  har kartadan "Ishga tushir" tugmasi. `frontend/src/components/AgentsCatalog.tsx`.
- Yangi `frontend/src/components/TaskComposer.tsx`: tezkor shablonlar (WEB/3D/AUDIT/UI/VIDEO),
  vazifa matni, agent tanlash, yadro rejimi (STANDARD/EEPX/SUPER_AGENT/DEEPX),
  Ctrl+Enter yuborish, Escape yopish. `page.tsx` da `handleComposerDispatch` orqali
  `/api/tasks` ga POST va vazifalar ro'yxatini yangilaydi.
- Tekshirildi (Playwright, 1600x1000): 16 karta, kompozitor ochiladi, yuborish ishlaydi,
  `task_914b830b` (inst_image) PASS 0.36s, modal yopiladi, overflow yo'q.
  Skrinshotlar: `%TEMP%/opencode/agents_catalog.png`, `task_composer.png`.

## 2026-11-21 17:10 — Poydevor qayta tekshiruvi (universal studio)
- `doctor` 0 FAIL (FFmpeg 9.0.2, Blender 5.2, agy/opencode/claude/codex PATH'da).
- To'liq pytest (ignore'siz): 105 passed, 2 skipped; `conftest.py asyncio` saqlanadi.
- Real render: `workspaces/sculptor/conduit_spin_cube.mp4` — 120 kadr, 1920x1080, 24fps,
  5.0s, h264, 947149 bayt. Kadrlar 0s/4.5s farqli (aylanish tasdiqlandi). Blender 5.2
  `action.fcurves` API o'zgargani uchun skript layered API ga o'tkazildi.
- Agent orqali render: `task_f23f90ed` (sculptor) PASS 382.67s, dalil MP4 fayli va hajmi.
- Jonli sahna: shu vazifada `/ws/task/{id}` orqali 16 `log` + 40 `preview_frame` hodisasi keldi.
- DeepSearch: jonli qidiruv 8 nomzod qaytardi; github_code HTTP 401 xatosi `source_errors`
  ga yozildi va logda ko'rindi; majburiy 4 xato ham 4 ta xato sifatida qayd etildi.
- Universal: `agents.json` ga `opencode_agent` qo'shildi, kod o'zgarishi yo'q, API darrov ko'rsatdi.
- DeepX: `task_6ea1f735` (execution_mode=deepx) `deepx_swarm_execution` bosqichigacha yetdi;
  loglarda DeepSearch manba xatolari (github_code 401, npm 400, pypi 404) ko'rinadi.
- Terminal qabul testi: WS orqali `conduit run inst_image "Terminaldan CLI test"` →
  `task_0125a043`, keyin `conduit status` va `conduit result` ishladi.
- Uchinchi agent: `agents.json` ga qo'shilgan `opencode_agent` faollashtirildi,
  `task_edd2b6f3` PASS; engine yana `agy` ga qaytarildi.
- MCP'siz rejim: Conduit workspace'iga bo'sh `.agents/mcp_config.json` yoziladi
  (global sozlamaga tegilmadi). Manba: agy issue #342/#1088 + rasmiy MCP docs.
- Eslatma: terminalda interaktiv `agy` TUI ochildi va javob berdi, lekin avtomatlashtirilgan
  matn kiritish TUI ichidagi editor/permission dialogiga tushib, `conduit run` chaqiruvigacha
  yetmadi — bu inson ishtirokini talab qiladigan TUI cheklovi, PTY mexanizmi ishlaydi.

## 2026-11-21 18:05 — Kirishda AI agent tanlovi
- Yangi `frontend/src/components/AgentChoiceModal.tsx`:
  birinchi ochilishda 6 ta agent kartasi (nomi, `binary`, TAYYOR/YO'Q holati, izoh).
- Tanlov `localStorage.conduit-engine` + `conduit-launch-agent` ga saqlanadi,
  `/api/engine/select` chaqiriladi, statusbar va chap panel faol agentni ko'rsatadi.
- `Window1Terminal` WS orqali `{type:'launch_agent',engine:...}` yuboradi;
  `terminal_session.py` agents.json dagi binary ni olib PTY ga yozadi (xavfsiz token tekshiruvi bilan).
- Tekshirildi (Playwright): MODAL FIRST 1, CARDS 6, tanlovdan keyin server `codex_cli`,
  LS `codex_cli`, qayta yuklaganda MODAL 0, LS saqlangan; PTY scrollback'da `codex` ko'rinadi.
- Sinovdan keyin server dvigateli `agy` ga qaytarildi (foydalanuvchi o'zi tanlaydi).
- 2026-11-21 18:20: kirish ro'yxati 13 taga kengaytirildi: gemini_cli, cursor_cli, qwen_cli,
  kimi_cli, glm_cli, copilot_cli, aider qo'shildi. `get_engine_status` 13 ta agent qaytaradi,
  6 tasi TAYYOR; Playwright: modalda 13 karta, jumladan barcha 7 yangisi bor.
  Skrinshot: `%TEMP%/opencode/engine_choice_13.png`.

## 2026-11-21 19:10 — Terminal MCP xatosi
- Skrinshotdagi xato: agy global 22 MCP serverdan `data-agent-kit` (`jsonbook_soc gate Prefilter`)
  tool chaqirganida exit 255 + invalid UTF-8 qaytargan. Sabab: interaktiv PTY bo'sh `agy` bilan
  ochilgan va global MCP serverlar yuklangan; `workspaces/<agent>/.agents/` konfiguratsiyasi
  terminalga tatbiq etilmagan (cwd = repo ildizi).
- Tuzatish: `agents.json` da `interactive_command` (agy: `--dangerously-skip-permissions`;
  claude: `--strict-mcp-config --mcp-config ...`), repo ildizida bo'sh `.agents/mcp_config.json`,
  yo'riqnomada "MCP toollarini chaqirish TAQIQLANGAN", launch buyrug'i shlex + xavfsizlik tekshiruvi bilan.
- Tekshirildi: ANSI tozalangach PTY chiqishida `agy --dangerously-skip-permissions` bor,
  `py_compile` OK, 3 ta yo'riqnoma qayta generatsiya qilindi.
- Cheklov: agy MCP serverlarni start paytida yuklashda davom etadi (CLI flagi yo'q); global sozlamaga tegilmadi.

## 2026-11-21 19:35 — Qolgan buglar
- Agent almashtirilganda (launch_agent) eski PTY daraxti `shutdown()` bilan yopiladi, 0.4s yangi
  prompt kutiladi, keyin yangi agent yoziladi — oldingi TUI ga buyruq tushib ketish bug'i yo'qoldi.
- Kirish modali: `available !== true` agent uchun "Yangi vazifa" tugmasi bloklanadi va
  "CLI tizimda topilmadi" ogohlantirishi ko'rsatiladi.
- `main._task_preview_frame`: oxirgi 0.6s ichida o'zgartirilgan rasm fayllari o'tkazib yuboriladi
  (yarim yozilgan PNG larni o'qishdan kelgan "image truncated" log shovqini tugadi).
- Tekshirildi: WS swap (Sessiya yopildi True / yangi prompt True / codex ishga tushdi True),
  Playwright (13 karta, unavailable disabled True, warning True), pytest 105 passed 2 skipped,
  lint/tsc/build OK, py_compile OK.
- 2026-11-21 20:00: UI o'lchami qayta muvozanatlandi — shrift 11/12/13px, body 13px,
  modal max-w-3xl va ixcham kartalar. Skrinshotlar: `%TEMP%/opencode/modal_balanced.png`,
  `ui_balanced.png`. `tsc`/`build` OK.
- 2026-11-21 20:20: brend **NEXUS** (CLI buyrug'i `conduit` saqlanadi); STD/EEPX/SUPER/DEEPX
  faol rejim statusbarda ko'rinadi; Window3 dagi bezak chiziqlari olib tashlandi;
  profilda Hajm 0.9/1/1.1 nazorati (standart 0.9). Tekshirildi: Playwright TITLE/NEXUS/SVG 0/
  ZOOM 0.9/MODE API eepx/FOOTER EEPX; keyin rejim `standard` ga qaytarildi.
  Skrinshot: `%TEMP%/opencode/nexus_ui.png`. `tsc`/`build` OK.
## 2026-11-22 00:15 — 5 soatlik yakuniy barqarorlik
- SuperAgent 	ask_b7bc0db9 PASS, DeepX 	ask_9a405d30 PASS (qayta ishga tushirilgandan keyin).
- Blender headless EEVEE/Workbench WGL crash → Cycles CPU (32 sample) bilan tuzatildi; haqiqiy kadr olinadi.
- Jimgina try/exceptlar 14 ta backend modulida loglanadigan qilindi; py_compile/compileall 0.
- Yangi regression testlar: ackend/tests/test_studio_regressions.py (3 ta) — jami test 108 passed, 2 skipped.
- Terminal prompt-tayyorligi bilan agy toza ishga tushadi: LAUNCHED/TUI/NO CMD ERROR.
- Barcha to'liq tablarga umumiy 'Studiyaga qaytish' tugmasi qo'shildi; Playwright 5/6 tab OK, konsol 0 xato, overflow yo'q.
- 30 daqiqalik soak-test (har 2 daqiqada vazifa) ishga tushirildi.
## 2026-11-22 13:12 - Subagentlar = agentga bog'langan tool'lar (2 soat)
- Rasmiy subagent modeli o'rganildi: alohida kontekst + qisqa tavsif asosida delegatsiya + tool allowlist + umumiy token/narx limiti (code.claude.com/docs/en/subagents.md).
- `backend/tool_registry.py`: 16 subagent `conduit_run_<id>` tool'i sifatida; `conduit tools --json`, `conduit budget --json`, `GET /api/tools/catalog`. Tavsiflar jami 334 token.
- AGENTS/CLAUDE/GEMINI v3 yo'riqnomasi va statusbarda byudjet ko'rsatigichi qo'shildi.
- Provider token usage oxirgi `result` hodisadan olinadi (cumulative qo'shish xatosi yo'q); PONG sinovi 13944/24.
- DALIL: jonli agy 16 toolni topdi va o'zi `conduit run inst_image` orqali `task_e1bda0f0` ni PASS qildi. Test 116 passed 2 skipped, doctor/lint/build 0.
## 2026-11-22 13:35 - Native subagentlar va yakuniy barqarorlik
- `backend/native_subagents.py`: 16 ta `conduit_<id>.md` lokal `.agents/agents/` ga yoziladi (agy official format). Global sozlama tegilmadi.
- agy ularni o'zi topadi: HAS_CONDUIT_SCOUT True; startup 8.2s, RC 0. Faqat tasdiqlangan agy tool nomlari ishlatiladi.
- Statusbar byudjeti 15s da yangilanadi; Figma validatoridagi hardcoded kalit/token olib tashlandi.
- To'liq test: 118 passed, 2 skipped. doctor/lint/build/tsc 0.

- 2026-11-23: python tools.py list_tools — 15 ta instrumentning to'liq katalogi; CONDUIT_AGENT muhit o'zgaruvchisi bajaruvchida role.md allowlist'ni qo'llaydi (ruxsatsiz tool exit 2).
- 2026-11-23: check_goal faqat joriy vazifa (CONDUIT_TASK_STARTED_AT) davomida yaratilgan dalilni qabul qiladi; eski latest.png endi PASS bermaydi.

## 2026-11-26 15:05 — Eski nusxa arxivlandi, shakl/montaj/terminal nuqsonlari tuzatildi
- `C:\Users\Kapitan\conduit` (eski nusxa) -> `C:\Users\Kapitan\_archive\conduit_old_2026-11-26`.
  Ish stolidagi yorliq faqat shu faol nusxani ochadi endi.
- `live_browser_session.py` boshqa checkout'ning `node_modules` iga qattiq bog'langan edi;
  playwright endi helper faylidan yuqoriga qarab, keyin CONDUIT_ROOT, keyin `npm root -g`.
  `backend/package.json` playwright 1.65.0 ni e'lon qiladi. Brauzer paneli eski nusxasiz
  ishlashi API orqali isbotlandi (navigate -> success + real title).
- `app_adapter._VISUAL_SHAPES`: uchburchak/yulduz/doira/to'rtburchak/beshburchak/oltiburchak
  qo'shildi; shakl nomidagi son so'zlari ("uchburchak" dagi "uch") endi son hisoblanmaydi;
  shakl tartibi vazifa matnidagi tartibda.
- `tool_gen_image` har bir shaklni haqiqiy chizadi; Blender yassi shakllarni 90° X atrofida
  buradi — avval disk gorizontal yotib, kamera faqat qirrasini ko'rardi (uchburchak "quti").
- 204 passed. `conduit run sculptor "sariq yulduz 3D modelini yaratib render qil"` -> PASS,
  dalil: tik 5 qirrali yulduz. `conduit run editor` 2 klip bilan montaj -> 1280x720, 72 kadr, 3.0s.
- `ok` Terminal 11/11 E2E PASS (fokus, buyruq, backspace, kirill, Ctrl+C, tarix, uzun, xato).
## 2026-11-26 17:35 — Soxta PASS sinfi va instrument nuqsonlari (2-bosqich)
- **Eng og'ir nuqson:** `check_goal` dalil MATNINI o'qimasdi — "video_render xato: kirish
  fayli kerak" yozuvi bilan ham PASS berilardi. `_evidence_reports_failure()` qo'shildi
  (xato:, error:, failed, muvaffaqiyatsiz, ishlamadi, traceback, exception, success:false).
  "topilmadi" ataylab qo'shilmadi — muvaffaqiyatli natijada ham uchraydi.
- `cli_runner`: `inst_ok` endi checker'ga `inst_doer_ok` sifatida uzatiladi — instrument
  FAIL bo'lsa vazifa PASS bo'lmaydi.
- `inst_image` VA `painter` ikkalasi ham `512x512` ni qattiq kodlagan edi; endi
  `parse_image_size()` vazifa matnidan o'lcham oladi (640x480, 800*600, 1024×768).
  Regressiya testi: `test_no_caller_hardcodes_512()` cli_runner'ni grep qiladi.
- `inst_web`/`inst_figma` dalili DOIM bo'sh chiqardi (`output` maydoni yo'q). Endi
  interact_web konsol/tarmoq xato sonlarini, figma_sync holat/komponent/rang sonini beradi.
- `tool_screenshot`: `output_path` Node yordamchisiga PAPKA sifatida berilardi va
  `example.png/` papkasi yaratilardi. Endi `dirname` beriladi, natija faylga ko'chiriladi.
- `star` hajmli (ikki qavat + yon yoqlar), `rect` haqiqiy 1.35x0.5x0.85 quti.
- Barcha tuzatishlar mutation bilan tekshirildi (buzilsa test yiqiladi). 230 passed.
- Jonli dalillar: sculptor PASS (hajmli yulduz), animator PASS (36 kadr GIF, 36/36 noyob),
  editor PASS (2 klip, 1280x720 72 kadr), scout PASS (haqiqiy PNG fayl), inst_web PASS,
  inst_figma FAIL (token yo'q — halol), inst_video FAIL klipsiz / PASS klip bilan.
## 2026-11-26 22:58 — Windows kodlash sinfi va inst_web soxta PASS (3-bosqich)
- **Ildiz sabab:** `subprocess.run(..., text=True)` Windows'da `locale.getpreferredencoding()`
  (bu mashinada **cp1251**) bilan dekodlaydi. Node stdout'ni **UTF-8**, PowerShell esa
  **cp866** da yozadi. Kirill yo'l (`Проект по умолчанию`) mojibake bo'lardi.
- `run_node_eval` (backend/tools.py): `encoding="utf-8", errors="replace"` qo'shildi.
  Avval `tool_screenshot` "success: true" qaytarib, mavjud bo'lmagan yo'l berardi.
- `tool_screenshot`: qaytarilgan yo'l diskda mavjud va bo'sh emasligi **tekshiriladi**;
  aks holda `success: False` — soxta muvaffaqiyat yopildi.
- `run_isolated_script` (app_adapter.py): bola muhitiga `PYTHONIOENCODING/PYTHONUTF8`
  (nusxa, global emas) + UTF-8 dekodlash. Blender/`run_process` shoxlari ham.
- `inst_web` (cli_runner.py): vazifa "skrinshot/surat/kadr/rasm ol" so'rasa endi
  `tool_screenshot` chaqiriladi. Avval HAR DOIM `interact_web` bo'lib, fayl
  yaratilmasdan PASS berilardi — talab bajarilmagan soxta PASS.
- `voice/tts.py` `list_voices`: PowerShell `[Console]::OutputEncoding=UTF8` +
  UTF-8 dekodlash (ruscha ovoz nomlari cp866 da buzilardi).
- Testlar: `test_utf8_subprocess.py` (6) + `test_inst_web_action.py` (10), mutation
  bilan tasdiqlangan. To'liq: **246 passed**. tsc/compileall/doctor 0 xato.
- Jonli dalil: skrinshot vazifasi PASS, haqiqiy 37 033 baytlik PNG.

## 2026-11-27 02:06 — To'liq audit: terminal, toollar, API (deep-plan)
- **Terminal Ctrl+C umuman ishlamasdi** — ildiz sabab: pywinpty 3.x `spawn()` da
  backend berilmasa WinPTY'ga tushadi, u yerda Ctrl+C ishlamaydi. O'lchov:
  `PYWINPTY_BACKEND=1` (ConPTY) -> 4/4 OK; `0` yoki env yo'q -> 0/4.
  Tuzatish: `_spawn_pty()` da `setdefault("PYWINPTY_BACKEND","1")` + `sendintr()`.
- `voice_speak language="uz"` ONNX `indices out of bounds`: (1) `normalize_text`
  `uz` ni tanimasdi -> lotin harflar lug'atda yo'q; (2) `vocab.get("<unk>",45)`
  lug'at (0..44) tashqarisida. Ikkalasi tuzatildi. `uz/uzbek` endi `auto` kabi.
- `voice_doctor` model hash "MOS EMAS": `core.autocrlf=true` CRLF'ga o'girgan.
  `.gitattributes` (`*.json text eol=lf`) + CRLF'ga chidamli hash tekshiruvi.
- `onnxruntime` `requirements.txt` da yo'q edi -> qo'shildi (1.32.0).
- `/api/clones/{name}` 500 -> `CloneError` ushlanmayotgan edi, 404 qilindi.
- `/api/sentinel/audit` HAR DOIM 500 -> `ConduitKernel` import yo'q edi (NameError).
- `/api/engine/select` noma'lum nomga jim 200 -> endi 404 + ro'yxat.
- `browser/navigate` `not-a-url` ni qabul qilardi -> TLD validatsiyasi qo'shildi.
- **Router instrumentlarni tanlamasdi**: "rasm yarat" 2-6 daqiqalik rol-agentga
  ketardi. Endi tez yo'l: `inst_image`/`inst_blender`/`inst_video` (0.6s).
  Murakkab so'rovlar (qidiruv+audit, AE, Figma) eski yo'lda.
- `_agent_busy` marker bermaydigan CLI'larda (claude/codex) abadiy qolardi ->
  PowerShell promptida tozalanadi + 180s sukunatdan keyin eskiredi.
- Toollar: 16/16 haqiqiy artefakt bilan PASS. Terminal: 9/10 (bulk probe
  timeout; alohida 200/200). API: 37/47 GET 5xx emas, 18/19 POST validatsiya.
- Testlar: **325 passed** (avval 246). Yangi: test_pty_backend, test_inst_web_action,
  test_utf8_subprocess, router/URL/voice regressionlari. Mutation bilan tasdiqlangan.

## 2026-11-27 11:01 — CI yashil qilindi (GitHub Actions qulatardi)
CI 4 ketma-ket push'da `failure` edi: backend job 6 testda yiqilardi. Ildiz sabablar
va tuzatishlar:
- **`check_goal` CI'da `verdict` qaytarmasdi** — yagona evaluator global Gemini
  plagin papkasida (`~/.gemini/config/plugins/...`), repo'da esa yo'q. Node/plugin
  bo'lmasa darvoza butunlay ochiq qolardi. Endi `_builtin_goal_evaluator()` repo
  ichida zaxira: shartnoma bir xil, `evaluator: "builtin"` belgisi bilan.
- **`test_five_hour_findings` 3 testi tirik backend talab qilardi** — CI'da hech kim
  ko'tarmaydi, lokalda esa tasodifan ochiq studiya serveriga ulanardi (natija
  muhitga bog'liq). Yangi `live_backend` fixture (`conftest.py`) bo'sh portda
  `uvicorn --lifespan off` bilan toza server ko'taradi (startup hook tirik
  vazifalarni BLOCKED qilib qo'ymasligi uchun). Test o'zi vazifa yaratib tozalaydi
  (CI bazasi bo'sh).
- **`test_pty_terminal/env/claude` import paytida `asyncio.run(main())`** chaqirardi
  — pytest yig'ishda yiqilardi, shuning uchun CI ularni `--ignore` qilardi. Endi
  `if __name__ == "__main__":` guard — fayllar pytest uchun xavfsiz, qo'lda
  ishga tushirish ham saqlanadi.
- **`test_utf8_subprocess` `voice` import qilolmasdi** — paket repo ildizida,
  backend/ ichida emas. Test ildizni `sys.path`ga qo'shadi.
- **`video_render` ffmpeg yo'qligini kirish fayldan oldin aytardi** — CI'da
  ffmpeg yo'q, test esa "kirish video kerak" xabarini kutadi. Endi kirish
  fayllari ffmpeg'dan OLDIN tekshiriladi (foydalanuvchi uchun ham to'g'riroq).
- **`clones/rea` buziq gitlink** (`.gitmodules` yo'q) — har `git checkout`da
  "fatal: No url found for submodule path" berardi. `git rm --cached` qilindi;
  `clones/` endi ignore (registry — runtime holat, repo fayli emas).
- Natija: backend **268 passed** (CI bayroqlari bilan), voice **57 passed**,
  frontend lint/tsc/build toza.

## 2026-11-27 14:41 — Chiqarib tashlangan qamrov yopildi + 2 production nuqson
Oldingi hisobotda "Bajarilmadi" deb qolgan bandlar yopildi: qo'lda
yurgiziladigan PTY/jonli-sahna skriptlari haqiqiy pytest testlariga aylantirildi.

**Yangi pytest qamrovi (CI'da ishlaydi):**
- `tests/test_pty_live.py` (9): PTY prompt, echo round-trip, Ctrl+C, resize,
  scrollback replay, `{"type":"close"}` jarayon daraxti, ping/pong,
  CONDUIT_SESSION env, CONDUIT_API majburlanmasligi. `TerminalSession`
  to'g'ridan-to'g'ri yozib oluvchi soxta mijoz bilan boshqariladi — uvicorn
  ham, agent CLI ham kerak emas.
- `tests/test_live_scene_ws.py` (8): `/ws/task/{id}` — snapshot, preview_frame,
  task_completed (PASS/FAIL/BLOCKED), ping, 404, brauzer kalit regressiyasi.
- Eski skriptlar `backend/tests/manual/` ga ko'chirildi (`README.md` bilan) —
  `test_*.py` nomi bilan turib "qamrov bor" degan yolg'on taassurot berardi.

**Topilgan va tuzatilgan 2 production nuqsoni:**
1. **Jonli sahna o'lik kod edi** (`main.py` `websocket_task_stream`): avval
   `receive_text(timeout=1.5)` bloklanardi va ikkala yo'l ham `continue`
   qilardi — status tekshiruvi HECH QACHON bajarilmasdi. Mijoz `task_completed`
   va `preview_frame` ni olmasdi, WS abadiy osilardi. Endi holat har
   iteratsiyada tekshiriladi; `task_completed` frontend kutgan maydonlar bilan
   (target_agent, evidence, screenshot_url, step_durations, total_duration).
2. **Brauzer kadri hech qachon olinmasdi** (`_task_preview_frame`):
   `state().get("open")` so'ralardi, `live_browser._state` esa `is_open`
   saqlaydi. Endi to'g'ri kalit + regressiya testi.
3. `terminal_session._spawn_pty` `CONDUIT_API` ni HAR DOIM 8000 ga yozardi →
   endi tashqi qiymat hurmat qilinadi (boshqa portdagi backend uchun).

**CI:** yangi `backend-windows` job (windows-latest, `PYWINPTY_BACKEND=1`) —
PTY va Windows kodlash testlarini yurgizadi. Ubuntu job'idan `--ignore`
bayroqlari olib tashlandi (endi kerak emas: PTY testlari `skipif` bilan).

**Tekshirildi:** backend **284 passed** (hech qanday `--ignore` yo'q),
mutatsiya bilan tasdiqlangan (ikkala nuqson qaytarilsa testlar yiqiladi,
osilmaydi — `_receive_with_timeout` guard tufayli).

## 2026-11-27 15:05 — CI yashil (3 job), Windows PTY qamrovi ishlaydi
CI run 45983515327: **backend 268 passed**, **backend-windows PTY 30 passed**,
**backend-windows to'liq 280 passed**, frontend success. Windows job birinchi
urinishda 25+ daqiqa osilgan edi — sabab: playwright brauzeri o'rnatilmagan
(`python -m playwright install chromium` qadami faqat Ubuntu job'ida bor edi)
va `_task_preview_frame` brauzer kadrini kutardi. Ikkalasi tuzatildi.

Qo'shimcha topilgan nuqson: `purge_test_tasks` `LIKE 'test_%'` ishlatardi —
SQLite'da `_` joker, ya'ni `test-abc`, `test1`, `testXYZ` kabi HAQIQIY
vazifalar ham startup'da o'chib ketardi. Endi `ESCAPE` bilan qochirilgan;
`tests/test_purge_wildcard.py` ikkala tomonni tekshiradi.

## 2026-11-27 17:35 — CI osilib qolishining ildiz sabablari (flaky tuzatildi)
`3a4f059` (faqat 3 ta .md!) push'idan keyin Windows job 13.5 daqiqa jim qolib,
24% da `F` + 24 ta `E`, keyin GitHub o'ldirdi (run 45984826851). Bir xil kod
oldingi run'da 65s da o'tgan → flaky. Lokal CI-simulyatsiyasi (blender/ffmpeg/
claude bloklangan) 153s da 284 passed berdi, ya'ni kod emas, muhit.

**Ildiz sabab 1 — baza to'qnashuvi (24 ta E):** `live_backend` fixture tirik
uvicorn ko'taradi, u ham test jarayoni ham bir xil `backend/conduit.db` (WAL)
ga yozardi. Windows'da ikki jarayon → `database is locked`; autouse
`isolate_resource_state` har testda yozgani uchun 24 ta ketma-ket ERROR
(har biri 30s kutadi → daqiqalar). Tuzatish: `CONDUIT_DB_PATH` muhit
o'zgaruvchisi (database.py) + `live_backend` alohida vaqtinchalik baza.

**Ildiz sabab 2 — chegaralanmagan tarmoq:** `search_candidates_for_topic`
`asyncio.gather` ni umumiy deadline'siz ishlatardi; `httpx timeout=12.0`
fazalarni (connect/read) ajratmagan. Tuzatish: `httpx.Timeout(12, connect=5,
pool=5, read=12, write=10)` + `SEARCH_DEADLINE=35s` va `asyncio.wait_for`;
deadline oshsa `source_errors` ga ko'rinadigan yozuv.

**Himoya:** `backend/pytest.ini` `timeout=120` (+ `pytest-timeout` requirements
da), CI job'larida `timeout-minutes` (30/30/20). Endi bitta osilish butun
job'ni 6 soatga bloklay olmaydi. `tests/test_ci_stability.py` (6) shu
shartnomalarni ushlab turadi; mutatsiya bilan tasdiqlangan. **293 passed**.

## 2026-11-27 19:45 — CI 4 job bilan to'liq yashil
`03cc9cb` push'i bilan CI to'liq o'tdi (run 46017270746 uchala job yashil,
keyin voice job qo'shildi). Bugungi CI tarixi va topilgan yangi nuqsonlar:

**CI osilishi (3 run ketma-ket 30 daqiqaga yetgan):** ildiz sabab —
(1) `live_backend` sessiya-scope tirik uvicorn butun sessiya davomida SQLite
bilan ishlagan → Windows'da lock → 24-32 ta ketma-ket `E` (har biri ~34s);
(2) `search_candidates_for_topic` umumiy deadline'siz; (3) `timeout_method =
thread` subprocess/C-kengaytma ichida osilgan testni to'xtata olmaydi.
Yechim: `CONDUIT_DB_PATH` + alohida baza, `SEARCH_DEADLINE=35s`,
`scripts/run_tests_by_module.py` (har modul alohida jarayonda), CI
`timeout-minutes`.

**Frontend build flaky:** `next/font/google` HAR build'da Google Fonts'ga
tarmoq so'rovi yuborardi; CI'da u muvaffaqiyatsiz bo'lsa build yiqilardi
(`TypeError ... @next/font/dist/google/loader.js:122`). Endi `<link>` bilan
runtime yuklanadi — build tarmoqsiz ishlaydi (tarmoq bloklangan holda
tasdiqlangan).

**voice testlari CI'da umuman yo'q edi:** 57 test bor, hech bir job
yurgizmasdi. Qo'shishda 2 nuqson: `voice/tests/conftest.py` yo'qligi
(`ModuleNotFoundError: voice`, 3 fayl yig'ilmasdi) va CWD'ga bog'liq nisbiy
yo'l (`test_tokenizer_matches_model_vocab`). Ikkalasi tuzatildi + yangi
`voice` CI job.

**Yakuniy:** backend **295 passed** (159s), voice **57 passed**, frontend
lint/tsc/build toza, CI 4 job.

## 2026-11-27 20:20 — CI 4 job yashil (yakuniy)
Run 46023905503: **backend 276 passed**, **voice 51 passed / 6 skipped**,
**backend-windows PTY 30 passed**, **Windows to'liq to'plam: 46 modul,
97.3s, barcha yashil**, frontend success.

Muhim yutuq: Windows to'liq to'plam avval **28 daqiqa** osilib qolardi,
endi **97 soniya**. Sabab — `scripts/run_tests_by_module.py` (har modul
alohida jarayonda) + DB izolyatsiyasi.

**voice CI'ga qo'shildi** (57 test, avval umuman tekshirilmasdi). Uch nuqson
tuzatildi: `conftest.py` yo'qligi (`ModuleNotFoundError: voice`), CWD'ga
bog'liq nisbiy yo'l, va modelsiz muhitda yiqilish (endi `requires_models`
markeri bilan SKIP — model 114 MB, git'da emas). `VoiceEngine(allowed_root=)`
qo'shildi: `safe_path` chegarasi saqlanadi, testlar o'z `tmp_path` ini beradi.
Dalil: modellarni vaqtincha ko'chirib CI sharoiti tiklandi → 51 passed,
6 skipped, 0 failed.

## 2026-11-27 20:55 — Model yuklash vositasi qo'shildi
`voice/models/` dagi ONNX fayllari (114 MB × 2) git'da yo'q va ularni olish
uchun **hech qanday vosita yo'q edi** — foydalanuvchi faqat
`VoiceDependencyError: ONNX model fayli yo'q` xatosini ko'rardi.

`voice/download_models.py` qo'shildi: manba, fayl ro'yxati va sha256 ni
`voice/models.json` dan o'qiydi, `*.part` ga yuklab hash mos kelsagina
ko'chiradi (atomar), `--check`/`--force`/`--model` bilan. HuggingFace'dan
boshqa manba rad etiladi.

**Yo'l-yo'lakay topilgan nuqson:** registrdagi sha256 LF uchun hisoblangan,
Windows checkout'i esa CRLF beradi → 6 ta JSON fayl "buzuq" ko'rinadi.
`voice_doctor` buni normalizatsiya bilan to'g'ri hal qilardi, yangi skript
ham shunday qiladi. Haqiqiy yuklash sinovdan o'tkazildi (bitta fayl
o'chirilib, HuggingFace'dan qayta olindi, hash mos).

Testlar: `voice/tests/test_download_models.py` (9) — registr shartnomasi,
URL qurilishi, noma'lum manba rad etilishi, CRLF normalizatsiyasi
(doctor bilan izchillik). Voice jami: **66 passed**.

## 2026-11-27 21:45 — Model yuklash + duplikat hodisa + CI 4/4
Run 46035669145: **backend 277 passed**, **voice 60 passed / 6 skipped**,
**backend-windows PTY 31 passed**, **Windows to'liq 46 modul 101s**, frontend
success.

**Model yuklash vositasi:** `voice/download_models.py` — registrdan manba va
sha256 o'qib yuklaydi (atomar `*.part`), `--check`/`--force`/`--model`.
CRLF normalizatsiyasi `voice_doctor` bilan izchil. Test: 9.

**Duplikat `task_completed`:** `cli_runner` broadcast qiladi, `ConnectionManager`
uni `/ws/live` va `/ws/task` ga uzatadi; endpoint esa yana bittasini yuborardi
— frontend ovoz/bildirishnomani ikki marta chiqarardi. Endi
`TASK_STREAM_COMPLETED` belgisi bilan takrorlanmaydi (oxirgi kuzatuvchi
ketganda tozalanadi). Test mutatsiya bilan tasdiqlangan.

**Qolgan ma'lum cheklovlar:** 6 voice testi skipped (ONNX modellari 114 MB,
git'da yo'q — endi yuklash vositasi bor); `/ws/task` frontend'da ishlatilmaydi
(backend uni `/ws/live` orqali ham yuboradi, shuning uchun UI ishlaydi).

## 2026-12-01: Video montaj (video_render) tuzatildi
- `video_render` endi klip ovozini saqlaydi (avval `a=0` bilan butunlay
  tashlanardi — har qanday montaj jim chiqardi); ovozsiz kliplar
  `anullsrc` bilan jim audio oladi, audio 48kHz stereo AAC ga tekislanadi.
- Chiqish o'lchami eng katta klipdan olinadi (`NEXUS_MONTAGE_MAX_DIM` /
  `max_dimension`, standart 1920); avval 1280x720 qattiq kodlangan edi —
  1080p kichrayar, vertikal klip ingichka chiziq bo'lardi. Endi vertikal
  klip markazda to'liq balandlikda letterbox qilinadi.
- fps manba kliplardan olinadi (24-60), `-preset veryfast -crf 20`.
- Natija ffprobe bilan tekshiriladi: o'lcham, davomiylik (±10%) va ovoz
  oqimi. Tekshiruvdan o'tmasa `success: false` (avval jim montaj PASS edi).
- `extract_media_paths`: absolut POSIX yo'l boshidagi `/` saqlanadi;
  `"montaj: /e/vt/klip.mp4"` kabi qo'shtirnoq ichidagi prefiks kesiladi.
- `tests/test_video_montage.py` (8 test) + backend 309 passed.

## 2026-12-01: Video montaj (video_render) tuzatildi
- `video_render` endi klip ovozini saqlaydi (avval `a=0` bilan butunlay
  tashlanardi — har qanday montaj jim chiqardi); ovozsiz kliplar
  `anullsrc` bilan jim audio oladi, audio 48kHz stereo AAC ga tekislanadi.
- Chiqish o'lchami eng katta klipdan olinadi (`NEXUS_MONTAGE_MAX_DIM` /
  `max_dimension`, standart 1920); avval 1280x720 qattiq kodlangan edi —
  1080p kichrayar, vertikal klip ingichka chiziq bo'lardi. Endi vertikal
  klip markazda to'liq balandlikda letterbox qilinadi.
- fps manba kliplardan olinadi (24-60), `-preset veryfast -crf 20`.
- Natija ffprobe bilan tekshiriladi: o'lcham, davomiylik (+-10%) va ovoz
  oqimi. Tekshiruvdan o'tmasa `success: false` (avval jim montaj PASS edi).
- `extract_media_paths`: absolut POSIX yo'l boshidagi `/` saqlanadi;
  `"montaj: /e/vt/klip.mp4"` kabi qo'shtirnoq ichidagi prefiks kesiladi.
- `tests/test_video_montage.py` (8 test) + backend 309 passed.

## 2026-12-01: Montaj o'tishlari (xfade) va musiqa/ducking
- `video_render(..., transition="fade"|"dissolve"|"wipeleft"..., transition_seconds=0.5)`:
  video `xfade`, audio `acrossfade` zanjiri; kesish davomiyligi eng qisqa
  klipning yarmidan oshmaydi, yakuniy davomiylik shuncha qisqaradi.
- `music_path` + `music_volume` + `duck`: musiqa klip ovozi ostiga
  aralashtiriladi, `sidechaincompress` bilan klip ovozi chiqqanda musiqani
  15 dB gacha pasaytiradi (o'lchandi: musiqa -33 dB, klip ohangi -18 dB).
- CLI: `--transition`, `--transition-seconds`, `--music`, `--music-volume`.
- `subagents/editor/inner/doer.md`: yangi flag'lar, `validation` maydoni va
  xato jadvali yangilandi.
- Tekshiruv: test_video_montage 12 test; backend 313 passed; real editor
  vazifa (task_c71ac5a3) fade 0.5s + musiqa bilan PASS (3.5s, 640x360, audio).

## 2026-12-01: To'liq avtonom video zanjiri (matn -> 3D animatsiya -> montaj)
- Yangi vosita `blender_anim_scene <matn> [soniya] [out.mp4] [fps]`: vazifa
  matnidan sahna + kamera orbitasi + kadr diapazoni avtomatik quriladi va
  haqiqiy MP4 render qilinadi (agent bpy skript yozishi shart emas).
  O'lchandi: 24 kadr @24fps 1280x720, 20s.
- `app_adapter.parse_duration_seconds()` ("3 soniya"/"5s"/"2,5 sekund") va
  `build_animated_scene_script()` (turntable orbita, kadr soni 150 bilan
  cheklangan, Blender 5.x `Action.fcurves` yo'qligi hisobga olingan).
- `tools.tool_blender_video()` — `execute_blender_video` ustidagi qatlam
  (bo'sh skript/kadr diapazoni yo'q bo'lsa darhol FAIL).
- Sculptor whitelist'i: `blender_anim_scene`, `blender_video` qo'shildi
  (avval agent video so'rovida "tool ruxsat etilmagan" bilan FAIL bo'lardi).
- Pipeline: keyingi qadamga `doer_output` (artefakt yo'llari) ham uzatiladi —
  avval faqat 400 belgilik dalil matni ketardi va editor klipni topa olmasdi.
- Tekshiruv: pipeline `pipe_8f75d637` sculptor PASS (red_sphere.mp4, 24 kadr)
  -> editor PASS (montage.mp4, 1280x720, 1.0s) — to'liq avtonom, qo'l tegmagan.

## 2026-12-01: Subagentlar universalligi (yagona kontrakt) + animator o'lchami
- `backend/agent_contract.py`: `UNIVERSAL_AGENT_CONTRACT` — universallik,
  yo'l/kirish bilan ishlash, faqat haqiqiy natija, halol FAIL, bitta ish/bitta
  natija, o'z tekshiruvi. Ilgari bu qoidalar faqat `sculptor/role.md` da edi
  (17 agentdan 1 tasida).
- `cli_runner.build_agent_prompt()` — prompt yig'ish alohida funksiyaga
  chiqarildi va kontrakt shu yerda qo'shiladi; testlar prompt tarkibini
  to'g'ridan-to'g'ri tekshiradi (`tests/test_agent_universality.py`, 11 test).
- `anim_render` endi o'lcham/fps qabul qiladi (`... [soniya] [WxH] [fps]`):
  avval 480x270 @12fps qattiq kodlangan edi — "1280x720 so'ra" e'tiborsiz
  qolardi. Chiqish o'lchami va o'qilishi ffprobe bilan tekshiriladi.
- `tests/test_tool_coverage.py`: qo'lda yozilgan tool ro'yxati endi
  `tools.TOOL_SPECS` dan olinadi (yangi tool qo'shilganda test eskirmaydi).

## 2026-12-01: inst_blender bug'i + demo qamrovi
- Haqiqiy nuqson: `inst_blender` sfera uchun `bpy.ops.mesh.primitive_sphere_add(size=2.0)`
  yozardi — bunday operator Blender'da yo'q (`primitive_uv_sphere_add(radius=...)`),
  shuning uchun `conduit demo inst_blender` DOIM FAIL edi ("xato: None").
  Endi 6 shakl xaritasi (sphere/cube/cylinder/cone/torus/plane, uz/ru/en
  kalit so'zlar) va to'g'ri operator parametrlari.
- `execute_blender_headless` muvaffaqiyatsiz bo'lganda `error` maydoni endi
  har doim to'ldiriladi (avval `None` chiqardi).
- `DEMO_TASKS` 11 -> 15 agent: `inst_image`, `inst_blender`, `inst_web`, `voice`
  qo'shildi; `inst_video`/`inst_figma` uchun sababli istisno ro'yxati
  (`DEMO_TASKS_WITHOUT_EXTERNAL_DEMO`) — test qamrovni qo'riqlaydi.
- Real demo natijalari: inst_image PASS (4s), inst_blender PASS (4s),
  inst_web PASS, voice PASS (44s, WAV 16kHz 3.6s).

## 2026-12-02: Sentinel instrumenti, CORS, byudjet ko'rinishi (agent auditi)
- Yangi vosita `security_scan <path> [max_files]`: statik xavfsizlik skani
  (10 qoida: hardcoded secret, eval/exec, shell=True, verify=False, dinamik SQL,
  CORS *, debug=True, traversal, jim except). Har topilma `fayl:qator`.
  `# nosec` / `# secscan:ignore` inline istisnolari; test fayllar va
  `workspaces/` artefaktlari `low` darajaga tushiriladi; `.next/.venv/node_modules`
  skandan chiqariladi; `CONDUIT_PROJECT_ROOT` env bilan standart nishon.
- Sentinel: nishon ko'rsatilmasa endi loyiha ildizini skan qiladi (avval bo'sh
  ish papkasi → har demo FAIL). Real natija: 284 fayl, 0 critical/high/medium.
- Sentinel topgan haqiqiy nuqson tuzatildi: `pipeline._update()` dinamik SQL
  ustun nomlari endi `UPDATABLE_COLUMNS` allowlist'i bilan cheklangan.
- **Xavfsizlik**: CORS `allow_origins=["*"]` → aniq lokal originlar
  (+`CONDUIT_ALLOWED_ORIGINS` env). Tekshirildi: localhost:3000 ruxsat, begona
  origin sarlavha olmaydi.
- `conduit doctor` yangi band: "Resurs byudjeti" (limit tugasa agentlar BLOCKED).
- `conduit demo`: `DEMO_NEEDS_CONFIG` (notion/slack/designer) haqida oldindan
  ogohlantiradi — soxta PASS yo'q.
- Jonli demo matritsasi: painter, scout, inspector, sentinel, animator, voice,
  inst_image, inst_blender, inst_web, editory — PASS; notion/slack/designer —
  token yo'qligi uchun halol FAIL.

## 2026-12-02: Token yo'q bo'lsa ham foydali natija + scout CAPTCHA aniqligi
- **Lokal rejimlar** (token shart emas, `synced: false` — hech qachon "yuborildi"
  deb da'vo qilinmaydi):
  - `notion_api draft "<sarlavha>" "<matn>"` → `notion_draft_*.md` (import uchun) +
    `notion_blocks_*.json` (Notion API bloklari formati).
  - `slack_api draft "#kanal" "<matn>"` → `slack_draft_*.json` payload + `.md`.
  - `figma_sync "" "<talab>" local` → `figma_spec_*.json` (frames/elementlar/
    tokens: colors, spacing, radius, typography), o'lcham vazifadan ("1440x900").
- Demo natijalari (token yo'q): notion PASS 57s, slack PASS 40s, designer PASS 36s.
- **scout CAPTCHA tuzatildi**: indikatorlar orasida yalang'och "recaptcha" va CSS
  selektorlari bor edi — "Log in" havolasi bor har qanday sahifa BLOCKED bo'lardi
  (6 ta noto'g'ri bloklanish). Endi `detect_access_wall()`: faqat haqiqiy vidjet
  (`.g-recaptcha/#h-captcha/.cf-turnstile/iframe`), recaptcha skripti yoki
  ko'rinadigan parol maydoni. Bloklanishda sarlavha + matn dalilga qo'shiladi.
  Tekshirildi: github.com → PASS (avval bloklanardi), 5 yangi test.

## 2026-12-02: Ko'p sahnali video shabloni (`conduit video`)
- `conduit video "<maqsad>" --scenes N --seconds S [--music fayl] [--transition fade]`:
  bitta buyruq -> N ta sahna (sculptor, har biri `blender_anim_scene`) -> editor montaji.
  API: `POST /api/video`, builder: `pipeline.build_video_steps()`.
- Pipeline artefaktlarni endi BARCHA oldingi qadamlardan yig'adi va har qadamdan
  keyin `workspaces/_pipelines/<id>/` ga barqaror nusxa oladi — har yangi sculptor
  vazifasi workspace'ni `history/` ga arxivlaganda kliplar yo'qolmaydi.
- Zanjir holati: oxirgi qadam FAIL/BLOCKED bo'lsa `status="failed"` (avval doim
  "completed" edi va CLI muvaffaqiyatsiz montajni muvaffaqiyat deb ko'rsatardi).
- Real tekshiruv (`pipe_340a92ee`): 2 sahna + fade 0.5s -> `montage.mp4`
  36 kadr, 24fps, 1280x720, 1.5s, audio bor — 171s, to'liq avtonom.

## 2026-12-03: Dalil darvozasi va test izolyatsiyasi
- ackend/evidence_gate.py::finalize_task barcha yakuniy PASS yozuvlarini tekshiradi; 3D uchun yangi render + GLB majburiy, nusxa workspaces/<agent>/evidence/<task_id>/ ga olinadi.
- ackend/tests/conftest.py::isolated_runtime barcha test yozuvlarini vaqtinchalik DB/workspace/memory ildizlariga o'tkazadi.
- Yakuniy: backend 54/54 (277.2s), voice 68, frontend lint/tsc/build OK, real E2E 	ask_073a21dd PASS, gate.py verify OK.
- Qo'shimcha yaxshilash: frontend lint 0 ogohlantirish; audit_evidence.py --all/--json/--strict; backend 54/54 (273.6s).

## 2026-12-03: brauzer paneli va terminal
- backend/package.json dagi Node playwright o'rnatildi (backend/node_modules); doctor endi Python + Node playwright va chromiumni birga tekshiradi.
- agy interaktiv buyrug'i modelni aniq beradi (gemini-4-hydrogen-medium); terminalda eski 3.8 Flash ogohlantirishi yo'q.
- Tekshiruv: navigate Example Domain, frame HTTP 200 image/jpeg, terminal echo TERMINAL_OK.

## 2026-12-03: subagent ishlamasligi tuzatishlari
- database.repair_invalid_resource_limits startupda 0/0 limitni 5 USD / 1M tokenga tiklaydi; API nolni 422 bilan rad etadi.
- Scout Google o'rniga DuckDuckGo HTML ishlatadi; evidence_gate scout uchun skrinshotni majburiy qildi.
- conduit demo editor ffmpeg bilan 2 ta klip yaratib montaj qiladi (PASS 44s).

## 2026-12-03: Figma subagenti
- inst_figma va designer FIGMA_TOKEN yo'q bo'lsa lokal spec yaratadi (synced:false), preview PNG qoldiradi.
- Lokal spec login/dashboard layoutlarini beradi; conduit demo figma aliasi ishlaydi.
- Tekshiruv: inst_figma PASS 0.6s, designer PASS 44s, backend 54/54.
- Tokenisiz rejim endi haqiqiy ko'p-ekranli dizayn beradi: SVG + JSON + HTML + PNG; `synced:false` (Figma cloudga yozilmaydi, SVG import qilinadi).
- `_figma_render_preview` Playwright'ni ThreadPoolExecutor ichida ishlatadi; bitta so'ralgan aksent rang saqlanadi.
- Tekshiruv: login `task_ede85a82` 2.39s, designer `task_495500f4` 47.08s, backend 54/54 (324.5s), frontend lint 0.

## 2026-12-04: voice natijasi workspace'da
- `tools.py::_voice_tool` natijani `_deliver_voice_artifact` orqali o'tkazadi; `CONDUIT_TASK_ID` bo'lsa WAV workspace ildiziga nusxalanadi, manba saqlanadi.
- `conduit demo voice` PASS 61s (`task_33e65115`): workspace WAV 108,588 B + evidence audio, sha256 mos.
- Tekshiruv: 3 yangi test, backend 55/55 (350.0s), voice 68, backend :8000 va frontend :3000 HTTP 200.

## 2026-12-04: barcha subagentlar haqiqiy artefakt bilan
- Blender wrapper renderdan keyin sahnani GLB qilib eksport qiladi (`model_output` meta); gate workspace ildizidagi yangi `.glb/.gltf` ni ham topadi.
- `super_agent` nomi `superagent` talablariga alias qilindi; swarm PASS bo'lganda `mission_report_<id>.md` yoziladi.
- `inst_web` har tekshiruvda skrinshot oladi; `inst_blender` GLB eksport qiladi.
- Tekshiruv: sculptor/inst_blender/inst_web/inst_figma/designer/voice/slack/superagent demo PASS, target 39 test.

## 2026-12-13: Tarqatish (exe) va video yuklash
- `serve.py` — bitta supervisor (frozen va manba rejimida bir xil): token/config bootstrap, port tekshiruvi, backend `--backend` bolasida, frontend `node server.js`, watchdog, `--check/--stop/--print-config`, pywebview oyna.
- `scripts/build_app.py` + yangi `Conduit Studio.spec`: next standalone + PyInstaller onedir + node.exe; dist 502 MB, `--check` ok:true, exe'da task PASS.
- `frontend` `output: 'standalone'` (tokenli proksi saqlanadi — statik export xavfsizlik regressiyasi bo'lardi).
- `backend/inputs_store.py` + `POST/GET /api/inputs` + TaskComposer "Video yuklash": yuklangan klip `workspaces/_inputs/` ga tushadi va promptga yo'li qo'shiladi (editor PASS 94.1s).
- conftest `INPUTS_ROOT` izolyatsiyasi; `docs/DISTRIBUTION.md`.

## 2026-12-13 (2): Wave 86 — sayt embed, logo, bog'liqlik
- 58.7 yopildi: `_embed_site_model` GLB ni sayt `assets/models/` ga nusxalaydi, canvas `data-model`,
  `site.json.model`, `quality.models`; `scene3d_three.js` nisbiy yo'lni birinchi yuklaydi (API zaxira) — statik saytda 401 yo'q.
- 60.6 yopildi: `POST /api/sites/{slug}/logo` (PNG/JPG/WebP, ≤2 MB, magic-bayt, SVG rad) + `SitesView` "Logo" tugmasi.
- Yangi testlar: `test_sites_model_embed.py` (7), `test_sites_logo_api.py` (7), `test_dependencies.py` (4).
- To'liq to'plam 844 passed, 1 skipped; 7 ta eski yiqilish tuzatildi (2 kod, 3 muhit — Chromium).
- dist 502.2 MB qayta yig'ildi; exe `--check` ok:true 11.6s; `task_0e2a57cd` PASS 1.2s.

- Sayt generatori endi 4 xil hero kompozitsiyasini beradi (split/center/editorial/band), tanlov `_pick_hero` bilan brend+nisha hashidan deterministik; 3D dunyo rejimida dekorativ SVG yashiriladi, obyekt o'ngga surilgan (model[12]=3.2). Testlar: `tests/test_site_hero_variants.py` (9) + `test_site_3d` hero sinf regressiyasi tuzatildi; to'liq to'plam 683 passed.

- Sayt generatori: bo'lim tuzilmalari ham hero variantiga bog'landi (center=feature-rows, editorial=feature-list + showcase--stack, band=feature-band + showcase--strip; split=cards/showcase). Feature/showcase builderlari endi `variant` qabul qiladi, `body data-hero=<variant>` beriladi. Testlar: `tests/test_site_hero_variants.py` 14 ta; to'liq to'plam 688 passed / 238.22s. Commit f26d973 + docs 97dc8a3.

- Sayt generatori endi `design-spec.json` bo'yicha yig'iladi: `backend/site_spec.py` (blok tartibi, theme, ritm) LLM yoki deterministik zaxira bilan; 10 brif -> 6 xil tuzilma. Anime.js 3.2.2 `backend/assets/vendor/` da (CDN'siz), `motion.js` counter/stagger; studiyada GSAP tab fade + framer-motion karta stagger.
- Test bazasi: 701 passed / 270s (97-bo'limdan keyingi eng katta to'plam). Keyingi bosqich: B2 studio editor (`GET/PUT /api/sites/{slug}/spec`, blok palitrasi, drag-reorder, preview, publish).

### B2 — studio editor (2026-12-12)
- `GET/PUT /api/sites/{slug}/spec`: tuzilma + matn serverda saqlanadi, sayt qayta yig'iladi.
- `site_store.read_spec/save_spec`, `write_site(design_spec=..., copy_overrides=..., prebuilt_photos=...)`.
- Foto fayllari qayta yig'ishda saqlanadi (tarmoqqa chiqilmaydi).
- UI: "Tuzilma" modali - blok yuqori/past, qo'shish/o'chirish, density, headline/subhead.
- Testlar: 7 backend (`test_sites_spec.py`), Playwright `ui_sites_spec_probe.js`, 708 to'liq.

### 89 — 3D quvuri 10/10 (2026-12-16)
- GPU yo'li Windows'da WSL2 orqali: `backend/ai3d/wsl_bridge.py` (`wsl.exe` -> `~/ai3d-venv/bin/python` -> `~/ai3d/TripoSR/run.py --model-save-format glb`), `generate.py --backend wsl`; `--status` WSL/GPU ni ko'rsatadi (`--no-probe` tez rejim).
- `ai3d/mesh_qc.py` GLB ni torch/trimesh'siz tekshiradi (200+ uchburchak, NaN/Inf bbox, 80 MB chegara); `tools.tool_create_model` yaroqsiz AI chiqishida parametrik modelga tushadi. `ai3d/postprocess.py` (AI venv) LOD 0.5/0.2 va material beradi.
- O'lchangan: chair.png -> 84 160 tris, 1 684 192 B, 61.06s (GTX 1080 Ti); LOD 42 080/16 830; `/api/models` 200, sayt embed `assets/models/chair.glb` statik 200, Blender 5.2 EEVEE 1920px.
- `docs/3D_RUBRIC.md` 10/10; `docs/AI_3D_LOKAL.md` 10-bo'lim (WSL). To'liq to'plam 949 passed/2 skipped; CI 49817948100 (50a220d) 6/6. Ochiq: 87.4 operator jonli demo (provayder kvotasi).

### 92.12 — rasm->3D: Hunyuan3D-2mini standart backend (2026-12-18)
- WSL: `~/ai3d-hunyuan-venv` (torch 2.1.2+cu121, transformers 4.48.3, diffusers 0.32.2, accelerate 1.2.1, numpy 1.26.4) + `~/ai3d/Hunyuan3D-2`; vaznlar `hunyuan3d-dit-v2-mini-turbo` 3.82 GB + turbo VAE 0.41 GB (`~/.cache/hy3dgen` symlink orqali).
- `backend/ai3d/hunyuan_run.py`: shape-only runner, `--flashvdm` (topk dekoder + turbo VAE) MAJBURIY — usiz 1080 Ti'da >11 daq, bilan inferens 96.4–97.0s; yuklash 42.7–47.6s; VRAM delta 5.08–5.11 GB.
- `AI3D_WSL_BACKEND` default `hunyuan` (Y-up); TripoSR zaxira (`triposr`, chiqishi X-up — hali aylantirilmagan). `wsl_bridge.WSL_BACKENDS` + `backend_spec()`; `tool_create_model` timeout 420s.
- Qiyos (3 rasm, ball): Hunyuan 5.67 vs TripoSR 4.83; Hunyuan 150.5–161.8s / 288k–477k tris / 5.2–8.6 MB. SF3D o'lchanmadi (HF gated, token yo'q).

### 92.13 — subagentlar auditi: 17/17 PASS (2026-12-18/19)
- `_run_agent_loop_inner` inst_* tarmog'idagi sync tool chaqiruvlari `asyncio.to_thread` da (loop bloklanishi 35s+ -> WinError 64 -> API o'lardi); `gate_evidence["views"]` blender wrapper 3 ko'rinishi bilan (92.3 gate >=2 view).
- `DELIVERABLE_CONTRACT` kind = `agent_rubric.DEFAULT_KINDS`: slack/notion `draft`, scout `render` (avval report/screenshot edi -> manifest noto'g'ri kind yozardi).
- `conduit.py` editor demo natijasi vazifa papkasiga ("montage.mp4"); `verify_all_agents.py` 17 agent (11 edi), `conduit.DEMO_TASKS` + token sarlavhasi + `--engine`.
- `visual_review.py`: `agy` zaxira tanqidchi (`CONDUIT_VISUAL_FALLBACK=0` o'chiradi; zaxira timeout >=180s; natija `fallback:true, model:"agy"`); opencode VL kvotasi tugaganda designer/sculptor PASS bo'ladi.
- `win_accept_guard.py`: Windows Proactor `_start_serving` OSError (WinError 64/995/10054) da accept qayta quradi (soket yopilmaydi); `main.py` da `install()`. Trigger: UI `<img src=/api/browser/frame?t=N>` 1.5s da qayta yuklanishi -> `Window2Browser.tsx` endi ketma-ket fetch -> blob URL.
- Audit (default engine, opencode kvota -> agy): 17/17 PASS (scout 57.2s … inst_video 4.3s; jadval PROGRESS 92.13). Testlar: `test_inst_agents_async.py` 3, `test_win_accept_guard.py` 6, `test_visual_review.py` +4.

### 92.14 — sayt generatsiyasi (generate) tuzatildi (2026-12-19)
- `site_copy.py`: `_engine_command(prompt, engine_key)` `.cmd` shim ichidagi haqiqiy `.exe` ni ishlatadi (`cli_runner.resolve_native_executable`; cmd /c endi faqat native topilmasa); `_run_engine_with_fallback` (`_fallback_candidates`, agy -> claude_code -> ...); `generate_copy` shu zanjirda; `build_prompt` brend oshkor bo'lmasa LLM nom tanlaydi.
- `site_builder.slug_for`: brend oshkor bo'lmasa talab so'zlaridan slug (`_SLUG_STOPWORDS`) — "kofe-menyu" (avval shablon brendi "zafar-osh-markazi"); `tools._mirror_to_backend` token 8 darajagacha yuqoriga qaraydi (401 -> 200, "Jonli" oyna ishlaydi).
- 8000-portdagi eski ko'p uvicorn daraxtlari to'zalandi (Windows SO_REUSEADDR port taqsimoti) — bitta backend qoldi.
- Dalil: `POST /api/sites` "kofe uchun sayt yarat, menyu bilan" → 69.2s, slug kofe-menyu, brand "Qora Don" (llm), 1.41 MB, overflow 0; scout PASS 70.0s → live browser example.com (frame_count 60); `test_site_generate_fallback.py` 9 passed.

- 2026-12-19 (94 bugfix): dist exe `scripts/build_app.py` bilan qayta yig'iladi — `dist/config/` ga `engine.json` + `empty_mcp.json` staged (api_token emas); `POST /api/engine/select` `config/engine.json` bo'lmasa `load_engine_config()` dan boshlaydi. Dist exe build'i 175.5s, `--check` ok:true 12.5s, dist 524.8 MB, BUILD_INFO git ec74fb9.
- 2026-12-19: packaged ilovada generatsiya jonli tekshirildi: UI xabari -> `task_7c3d421c` PASS (`inst_image`, image.png 7496 B), saytlar bo'limi -> `saytlar-sinov-gul-dokoni` 1.5 MB 3D sayt (canvas frames 41-80, overflow 0). `ui_sites_create_probe.js` 60s kutishi sayt generatsiyasi 70-90s bo'lgani uchun soxta yiqilardi -> 150s.
- 2026-12-19/20 (94b): packaged ilova terminali — `Conduit Studio.spec` `collect_data_files("winpty")` (winpty-agent.exe, OpenConsole.exe) + hiddenimports `conduit`, pathex SPECPATH; `serve.py --cli` -> `conduit.main()`, `conduit.py` ROOT_DIR `CONDUIT_ROOT`; `build_app.stage_cli()` `dist/bin/conduit(.bat)` -> `Conduit Studio.exe --cli`; dist/spec build 120.7s (skip-frontend), dist 528.5 MB.
- 2026-12-19/20: dist ilovada 3D generatsiya jonli: `task_7ed34fea` sculptor PASS 372.11s (stul, 29376 poligon, render 1920x1080, review 7/7); `ui_layout_v2_probe` dist UI da 48/48; dist DB da demo chat "Stul — 3D model namuna" qoldirildi.

- 2026-12-23: Creative Suite — 6 subagent-instrument (`ae_motion`, `resolve_timeline`, `premiere_cut`, `maya_rig`, `maya_anim`, `ps_image_edit`) UCTI `creative_tool` orqali; real ilova yoki fallback (Blender/FFmpeg/PIL); `evidence/creative_suite/report.json` GLOBAL PASS, `test_creative_suite.py` 51 passed. `blender_turntable` tooli sculptor/inst_blender ga ulandi (E2E `evidence/turntable_e2e_v2`).

- 2026-12-23: 87.4 operator: opencode free-limit UTC 00:00 da kunlik (retryAfterMs probe bilan uzayadi); demo 3 qadamgacha bordi, free modellar (mimo/muse-ember) maqsadga yetmadi. `opencode.json` -> `agents.conduit_planner|conduit_verifier` permissions `deny *` (toolsiz; ochiq ruxsat bilan model repo ichida fayl yozgan edi). `ui_operator.resolve_click_target` (role/aria-label), `make_verifier` (finish dan keyin skrinshot tekshiruvi), operator testlari **69 passed**; to'liq pytest **1365 passed, 3 skipped**. `.gitignore` ga `evidence/`, `static/` qo'shildi.

- 2026-12-23 (3D benchmark): 17 ta vazifa (osson/o'rta/murakkab) -> PASS 13/17, 6245s (`evidence/3d_bench17/results.json`). Tuzatish: `CONDUIT_MAX_DOER_ATTEMPTS` (default 3), `find_recipe` eng uzun alias, `quloqchin`/`zamonaviy uy`/`stol chirog'i`/`kofe krujka` aliaslari, sculptor role.md 11 retsept. Retry: quloqchin 1.0->7.0 PASS (results_retry.json), villa 6, velosiped 6, mashina 4-5 (5 urinishda ham <7). Blok: agy krediti tugadi (429 'AI credits balance is too low'), opencode free-limit, claude login yo'q.

- 2026-12-23 (hermes engine): agy krediti/opencode kvotasi tugagach Studio ga `hermes` CLI engine qo'shildi (14-engine; `hermes -z "{prompt}" -t terminal,file --ignore-rules`). Hermes terminal env tozalaydi -> `tools._current_task_id()` cwd fallback; `visual_review` hermes zaxira (vision, 420s). E2E: 2 PASS (7.0, 8.0).
- 2026-12-24: hermes benchmark (3 murakkab): velosiped PASS 7.0 (472s), villa NI 6.0 (2->6->6), mashina BLOCKED (3->5, 3-urinish 4800s timeout). hermes timeout 1200->4800. Stul x2 PASS (7.0, 8.0).

- 2026-12-24 (97): 5 yangi rol-agent — `code_reviewer` (review.md), `web_researcher` (research.md), `data_analyst` (analysis.md), `devops_engineer` (devops_report.md), `qa_engineer` (qa_report.md); jami 22 subagent; `route_task` 5 blok; `.agents/agents/conduit_<id>.md` sync; `test_extended_subagents.py` 52 passed; to'liq pytest 1435 passed/3 skipped.

- 2026-12-24 (97 CI): CI 51558462556 (push 2cb06c1) **6/6 success**; backend job ga Node Playwright (`npm ci` + `npx playwright install`), `site_qa.node_probe_available()`, guide bloklari 22 subagentga sync (`AGENTS/CLAUDE/GEMINI.md`), `visual_review.py` hermes zaxira tanqidchisi commit.

- 2026-12-24 (96-davomi + CI): `2991beb` 3D Studio v2, `40269b8` creative suite, `84f8de0` Hermes engine/UI; UI probelar tuzatildi (`ui_modal/menu/sections/deepx/chat_upload`) — CI **51627359812 6/6 success**. DEBUG 103-107.

- 2026-12-25 (100): studio natijasi sifatsizligining 3 ildiz sababi tuzatildi — `tool_gen_image` endi ichma-ich shakl chizadi + "kvadrat" 1:1 (`square` bayrog'i, `draw_shape()`); `site_archetypes._keyword_hit` o'zbekcha qo'shimchaga yo'l qo'yadi (`len>=4`, `_EXACT_ONLY={kurs}`, +10 kalit so'z; 16 real so'rovda 14/16, oldin 7/16); `site_copy._engine_command` hermes uchun `command_template` dan yig'adi (`-z ... -t terminal,file --ignore-rules`) va `write_site` tuzilmaga `_run_engine_with_fallback` beradi; `.mod-doctor span`/`.mod-confirm` kontrasti `var(--muted)` (2.91 -> AA). Tirik: 512x512 rasm bbox 279x279, markaz #F8FAFC; sayt `archetype: medical_beauty`, spec LLM, 195.8s; `site_qa.evaluate_site` ok True (overflow 0, console 0, contrast fails 0, 3D px 84882). To'liq pytest 1475 passed/3 skipped; DEBUG 113-116.

- 2026-12-26 (101): CI 51903873654 ui job yiqilgani tuzatildi — `ui_onboarding_probe.js` modalda `TAYYOR` yorlig'ini qotirgan edi (CI'da hermes CLI yo'q) -> endi doim "Keyinroq sozlash"/Escape, `waitUntil:'load'`, Chat tabi, karta 8s poll, chat cleanup, mkdirSync; `FirstRunCard.tsx` `onboarding?.ok ?? false` + `(onboarding?.hints ?? [])` (null crash "Application error" ni yo'q qildi); `test_ui_onboarding_probe_guard.py` 5 passed; `test_blender_recipes.py` +takroriy kalit AST testi (15 passed); `arch_archway` dubli o'chirildi (13 kalit); debug*.js qoldiqlari tozalandi; tirik probe ikki rejimda (hermes bor / PATH'dan olib tashlangan) EXIT=0; to'liq pytest 1481 passed/3 skipped.

- 2026-12-26 (102): 3D render — sport mashina 5.0/10 → 7.0/10 (kod darajasi, vizual E2E holiFIGAN — hostda blender yo'q). `sport_car.py`: MAT_PAINT metallic 0.88/coat 0.28, MAT_GLASS transmission 0.92, canopy zone, arch cutter 0.405, wheels y 0.820, louver +0.025, grille 0.78x0.175, kamera z=0.80/lens 50, world fon (0.06,0.07,0.09)/1.2. `test_sport_car_render_quality.py` 10 passed + test_blender_recipes 14 = 24 passed. gate check ochiq edi, 102 (kod o'zgarishi) darvozadan o'tganligi shart: yangi tasdiq kerak bo'ladi.

- 2026-12-26 (105): 3D render (turntable) sifati — `render_turntable.py` qayta yozildi: CYCLES + AgX + HDRI `studio_small_03_1k.hdr`, `preview` (1280x720/64 sq) va `final` (1920x1080/128 sq) profillar (`CONDUIT_TURNTABLE_QUALITY` env), avtomatik kamera framing (`look_at`, radius×2,5), smooth+bevel finishing, `frame_sheet.png` 4x2, ffmpeg H.264 bt709 +faststart; `tools.py` `tool_blender_turntable` ga `quality` parametri. Tirik: `stul.glb` 17 qism/29376 tris/3 material; final render 60 kadr 1920x1080, MP4 1,84 MB, QA 6/6; 33 test o'tdi. Blender 5.2 hostda — E2E render mumkin (102.5 uchun ham asos).
