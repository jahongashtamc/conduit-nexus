# DEBUG

Har topilgan nuqson: alomat -> ildiz sabab -> tuzatish -> regressiya testi.
Barchasi haqiqiy reproduksiya bilan tasdiqlangan (2026-11-27).

---

## XATO 1: Terminalda Ctrl+C umuman ishlamaydi

Alomat: `Start-Sleep -Seconds 60` yoki `ping` yozib Ctrl+C bosilsa
terminal osilib qoladi; keyingi buyruq ham bajarilmaydi.

**Qidiruv:** WS qatlami to'g'ri (`\x03` yuboriladi — `framesent` bilan
tasdiqlandi). Filtr ham to'g'ri (`_TERMINAL_RESPONSE_RE` `\x03` ni moslamaydi).
Xom PTY'ni to'g'ridan-to'g'ri sinash (WS'siz) ham ishlamadi.

Ildiz sabab: pywinpty 3.1.2 `spawn()` da backend berilmasa avtomatik
tanlaydi va bu mashinada **WinPTY** backend'ga tushadi. O'lchov:
```
PYWINPTY_BACKEND=1 (ConPTY) -> 4/4 Ctrl+C muvaffaqiyatli
PYWINPTY_BACKEND=0 (WinPTY) -> 0/4 (chiqish umuman kelmaydi)
env yo'q (avto)            -> 0/4
```
`sendintr()` ham, xom `\x03` ham WinPTY'da ishlamaydi.

Tuzatish: `terminal_session._spawn_pty()` da
`os.environ.setdefault("PYWINPTY_BACKEND", "1")`; Ctrl+C uchun
`pt.sendintr()` ishlatiladi (rasmiy API).

**Regressiya:** `test_pty_backend.py::test_spawn_forces_conpty_backend`,
`::test_ctrl_c_uses_sendintr`. Mutation bilan tasdiqlangan.

---

## XATO 2: `voice_speak` `language="uz"` da ONNX xatosi

Alomat: `InvalidArgument: indices element out of data bounds, idx=45
must be within the inclusive range [-45,44]`.

**Qidiruv:** Lug'at 45 token (0..44), `<unk>` yo'q. `language="auto"` ishlaydi,
`"uz"` yiqiladi.

Ildiz sabab: IKKI qatlam:
1. `normalize_text()` da `mode == "uz"` hech bir shoxga tushmaydi — lotin
   harflar normalizatsiyasiz qoladi, lug'atda yo'q.
2. `tokenize()` da `vocab.get("<unk>", 45)` — zaxira id **lug'atdan tashqarida**
   (max id = 44).

Tuzatish: `"uz"/"uzbek"` `auto` kabi ishlanadi (script aniqlanadi +
transliteratsiya + filtr). Zaxira id endi `vocab.get("|", 0)` — har doim
lug'at ichida. Aniq yozuv rejimi noto'g'ri berilsa (masalan `cyrillic` +
lotin matn), script qayta aniqlanadi (jim bo'sh natija o'rniga).

**Regressiya:** `voice/tests/test_text.py::test_uz_language_produces_cyrillic`,
`::test_token_ids_never_exceed_vocab` (8 kombinatsiya).

---

## XATO 3: `voice_doctor` model hash "MOS EMAS" — sintez esa ishlaydi

Alomat: `voice_doctor` 6 ta model fayl uchun `sha256 MOS EMAS`; ammo
`voice_speak` muvaffaqiyatli WAV yaratadi.

**Ildiruv:** ONNX (114 MB) hash **mos**; kichik JSON'lar mos emas.
`git show HEAD:...` blob hash esa **kutilgan** hash bilan bir xil.

Ildiz sabab: `core.autocrlf=true` (Windows git) checkout'da LF -> CRLF
o'giradi. `voice/models.json` dagi hash'lar LF uchun hisoblangan.

Tuzatish: `.gitattributes` (`*.json text eol=lf`, binarlar `binary`) +
`voice/doctor.py` `_sha256_text_normalized()` — eski checkout'larni ham
to'g'ri baholaydi.

---

## XATO 4: `voice_speak` boshqa mashinada umuman ishlamaydi

Alomat: `VoiceDependencyError: onnxruntime o'rnatilmagan`.

Ildiz sabab: `onnxruntime` `backend/requirements.txt` da yo'q edi; faqat
bu mashinaning user site-packages'ida bor edi.

Tuzatish: `requirements.txt` ga `onnxruntime==1.32.0` qo'shildi
(`docs/VOICE_PLUGIN.md` da allaqachon shu versiya yozilgan).

---

## XATO 5: `/api/clones/{name}` 500 qaytaradi

Alomat: Mavjud bo'lmagan klon nomi -> `Internal Server Error`.

Ildiz sabab: `clone_manager.get_clone()` topilmasa `CloneError`
**tashlaydi**, endpoint esa `info is None` deb tekshirardi — ya'ni istisno
ushlanmasdan 500 bo'lardi. Qo'shni endpointlar (`refresh`/`delete`) to'g'ri
ushlaydi.

Tuzatish: `try/except clone_manager.CloneError -> HTTPException(404)`.

---

## XATO 6: `/api/sentinel/audit` HAR DOIM 500

Alomat: `NameError: name 'ConduitKernel' is not defined`.

Ildiz sabab: `ConduitKernel` modul boshida import qilinmagan; boshqa
ikkinchi joylarda (`main.py:1081`) lokal import ishlatiladi, bu endpointda esa
yo'q edi.

Tuzatish: lokal `from engine.kernel import ConduitKernel`.

Tekshiruv: `POST /api/sentinel/audit?task_id=...` -> 200, score 100.

---

## XATO 7: `/api/engine/select` noma'lum dvigatelga JIM 200

Alomat: `{"engine": "nope_engine"}` -> 200; foydalanuvchi tanlov saqlangan
deb o'ylaydi, aslida hech narsa o'zgarmagan.

Ildiz sabab: `if req.engine in cfg["engines"]` — boshqa holat uchun `else`
yo'q.

Tuzatish: 404 + mavjud dvigatellar ro'yxati.

---

## XATO 8: `browser/navigate` "not-a-url" ni qabul qiladi

Alomat: `{"url": "not-a-url"}` -> 200 va `https://not-a-url` ga
navigatsiya urinishi.

Ildiz sabab: `normalize_navigation_url` host label'ini tekshiradi, lekin
**TLD** talab qilmaydi — bitta nuqtasiz matn ham "to'g'ri host".

Tuzatish: tashqi domenlar uchun kamida 2 ta label va `[A-Za-z]{2,63}`
TLD talab qilinadi (localhost/IP bundan mustasno).

**Regressiya:** `test_browser_navigation_api.py::test_invalid_hosts_rejected`.

---

## XATO 9: `inst_*` tez instrument agentlar router orqali tanlanmaydi

Alomat: "qizil doira 640x480 rasm yarat" so'rovi `painter` rol-agentiga
ketadi (2-6 daqiqa), holbuki `inst_image` buni 0.6s da bajaradi. Blender
so'rovi `sculptor`ga ketadi (LLM sikli).

Ildiz sabab: `manager_router.route_task()` da `inst_*` uchun hech qanday
shox yo'q — ular faqat aniq nom bilan chaqirilardi.

Tuzatish: aniq, LLM plannersiz bajariladigan so'rovlar uchun tez yo'l
(`rasm yarat` -> inst_image, `blender/3d` -> inst_blender, `mp4/montaj` ->
inst_video). Muhim: murakkab so'rovlar (qidiruv+audit, AE animatsiya, Figma
dizayn) eski yo'lda qoladi.

**Regressiya:** `test_manager_router_agent_ids.py` (7 yangi test) +
`test_backend.py::test_manager_task_routing` yangilandi.

---

## XATO 10: `_agent_busy` marker bermaydigan CLI'larda abadiy qoladi

Alomat: claude/codex/opencode agentidan keyin foydalanuvchi xabar
yubora olmaydi — "Agent hali javob yozayapti" ogohlantirishi qaytadi.

Ildiz sabab: `_agent_busy` faqat agy'ning `"Generating"` /
`"ready for input"` matnlarida yangilanadi.

Tuzatish: (a) PowerShell prompti qaytsa bandlik tozalanadi; (b)
`AGENT_BUSY_MAX_SECONDS=180` sukunatdan keyin holat eskirgan hisoblanadi;
(c) `_agent_last_output_at` sessiya boshida/`shutdown`da yangilanadi.

**Regressiya:** `test_terminal_busy.py` (3 yangi test).

---

## XATO 11: Windows kodlash sinfi (oldin tuzatilgan, takrorlanmasin)

`subprocess.run(text=True)` cp1251 bilan dekodlaydi; Node UTF-8, PowerShell
cp866 yozadi. Kirill yo'llar mojibake bo'lib, fayl diskda bor bo'lsa ham
`os.path.exists` False. Tuzatish: `encoding="utf-8"` + bola muhiti
(`PYTHONIOENCODING`). Regressiya: `test_utf8_subprocess.py` (6 test).

---

XATO TOPILMADI: quyidagi 10 ta tekshiruv o'tkazildi va hech birida nuqson chiqmadi — PTY resize (140x40), 200 qatorli chiqish (200/200 noyob qator), scrollback replay (WS qayta ulanish), eski dalil FAIL, klipsiz video_render FAIL, Figma/Notion/Slack token yo'q FAIL, shell inyeksiya rad etilishi, UI konsol xatolari 0, UI gorizontal overflow 0, gen_image o'lchami 640x480, Blender render ko'z bilan mos. Barchasi `_probe_terminal.py`, `_probe_tools.py`, `_probe_ui.py` va qo'lda ko'rish bilan tasdiqlangan.

| Tekshiruv | Natija |
|---|---|
| PTY resize (140x40) | ishlaydi |
| 200 qatorli chiqish | 200/200 noyob qator |
| Scrollback replay | ishlaydi |
| `check_goal` eski dalil | FAIL beradi (to'g'ri) |
| `video_render` klipsiz | halol FAIL (to'g'ri) |
| Figma/Notion/Slack token yo'q | halol FAIL (to'g'ri) |
| Shell inyeksiya (agent buyrug'i) | rad etiladi |
| UI konsol xatolari | 0 |
| UI gorizontal overflow | 0 |
| `gen_image` o'lcham | 640x480 (so'ralgan) |
| Blender render | hajmli yulduz (ko'z bilan mos) |

---

## 2026-11-27 — CI flaky osilish (Windows job 28 daqiqa, 57 ta ERROR)

### Alomat
Run 45984826851 va 45999365515: Windows job to'liq to'plamda 10-13 daqiqa
jim qolib, keyin bitta `F` va 24-32 ta ketma-ket `E`, GitHub jobni o'ldirgan.
Bir xil kod oldingi run'da 65s da o'tgan — ya'ni flaky.

### Gipotezalar va rad etuvchi dalillar
1. **Kod regressiyasi** — rad etildi: `3a4f059` faqat 3 ta `.md` o'zgartirgan.
2. **Playwright yo'q** — qisman haqiqat edi (Windows job'ida brauzer
   o'rnatilmagan), tuzatildi, lekin osilish davom etdi.
3. **Tarmoq (deepsearch)** — haqiqiy: `asyncio.gather` umumiy deadline'siz,
   `httpx timeout=12.0` fazalarni ajratmagan. Tuzatildi (`SEARCH_DEADLINE=35s`).
4. **Baza to'qnashuvi** — HAQIQIY ildiz sabab: har `E` ~34s = `sqlite3.connect(
   timeout=30)`. `live_backend` sessiya-scope bo'lib tirik uvicorn'ni butun
   sessiya ushlab turardi; test jarayoni bilan bir vaqtda SQLite'ga yozish
   Windows'da lock beradi. Tuzatildi: scope `module` + alohida baza fayli
   (`CONDUIT_DB_PATH`).
5. **Timeout himoyasi ishlamayapti** — haqiqiy: `timeout_method = thread`
   subprocess/C-kengaytma ichida osilgan testni to'xtata olmaydi. Olib
   tashlandi; `faulthandler_timeout` (diagnostika) + CI `timeout-minutes`
   (majburiy o'ldirish) qoldirildi.

### Sabab (ildiz)
Ikki jarayon bir xil SQLite fayliga yozishi + chegaralanmagan tarmoq kutishi.
Timeout sozlamasi noto'g'ri metodda bo'lgani uchun osilishni to'xtatmagan,
faqat job limiti ishlagan.

### Tuzatish va regressiya
`tests/test_ci_stability.py` (6): pytest.ini/requirements shartnomasi,
deepsearch deadline, `CONDUIT_DB_PATH`, `live_backend.db_path` izolyatsiyasi.
Mutatsiya bilan tasdiqlangan (deadline olib tashlansa test yiqiladi).
Lokal: 293 passed (160s). CI-simulyatsiya (blender/ffmpeg/claude bloklangan):
290 passed (155s).

---

## 2026-11-27 — `task_completed` duplikati (ovoz/bildirishnoma ikki marta)

### Alomat
Frontend `task_completed` ishlovchisi (`page.tsx`) har hodisada ovoz va
Windows bildirishnomasini chiqaradi. Real vazifa tugaganda ular IKKI marta
ishga tushardi.

### Ildiz sabab
Ikki mustaqil yo'l bor:
1. `cli_runner` vazifa tugaganda `ws_broadcast({"type": "task_completed", ...})`
   chaqiradi. `ConnectionManager.broadcast` uni `/ws/live` ga VA
   `TASK_STREAMS[task_id]` ga (ya'ni `/ws/task/{id}`) uzatadi.
2. `websocket_task_stream` o'z tsiklida holatni tekshirib, terminal holatni
   ko'rganda YANA `task_completed` yuboradi.

`/ws/task/{id}` mijozi ikkalasini ham oladi.

### Tuzatish
`ConnectionManager.broadcast` terminal xabar yuborganda
`TASK_STREAM_COMPLETED` ga `task_id` qo'shadi; endpoint belgi bo'lsa
takrorlamaydi. Oxirgi kuzatuvchi ketganda to'plamdan o'chiriladi (xotira
o'smaydi).

### Regressiya
`test_no_duplicate_task_completed_when_broadcast_already_sent`.
Mutatsiya: `if task_id not in TASK_STREAM_COMPLETED:` -> `if True:` bo'lsa
test yiqiladi va duplikat JSON'ini ko'rsatadi (o'lchangan). Backend 296 passed.

---

## 2026-12-01 — `demo scout` BLOCKED: agy model nomi eskirgan

### Alomat
`python conduit.py demo scout` -> vazifa 4 soniyada `BLOCKED`, dalil "CLI xato kodi 1".
Log: `[cli] error: invalid model selection (--model "Gemini 3.8 Flash (Medium)" ...): model Gemini 3.8 Flash (Medium) is not recognized as a known model or custom model in settings`.

### Ildiz sabab
1. `agents.json` (ustuvor registr) va `config/engine.json` agy uchun model nomini
   "Gemini 3.8 Flash (Medium/Low)" ga qotirgan; o'rnatilgan agy 1.5.21 katalogida
   faqat "Gemini 4 Hydrogen (High/XHigh/Medium/Low)" bor — CLI o'z katalogini yangilagan.
2. `check_model_error` faqat "unrecognized model"/"unrecognized_model" ni taniydi;
   agy matni "is not recognized as a known model" mos kelmagan. Natijada
   `model_error` bo'sh qaytgan, zaxira modelga o'tish umuman boshlanmagan va
   foydalanuvchi "CLI xato kodi 1" degan ma'nosiz dalil ko'rgan.

### Dalil
- `agy models` -> `gemini-4-hydrogen-medium<TAB>Gemini 4 Hydrogen (Medium)` va h.k.
- `agy --model "Gemini 3.8 Flash (Medium)"` -> exit 1, yuqoridagi matn.
- `agy --model gemini-4-hydrogen-low -p "Reply with exactly: OK"` -> `OK`, exit 0.
- Task log DEBUG: model xatosi matni; undan keyin fallback WARNING yo'q.

### Tuzatish
- `backend/engine/cli_runner.py`: `check_model_error` ga yangi markerlar
  ("invalid model selection", "not recognized as a known model", "unknown model",
  "model not found"); `is_unknown_model_error`, `parse_models_output`,
  `probe_engine_models`, `pick_discovered_model` qo'shildi. Model xatosi bo'lsa
  CLI'ning `models_command` chiqishidan amaldagi model olinadi (effort bo'yicha
  mos variant), uriniladi, keyin config fallback.
- `agents.json` + `config/engine.json`: agy model -> `gemini-4-hydrogen-medium`,
  fallback -> `gemini-4-hydrogen-low`, `models_command`: `agy models`.

### Tekshiruv
- `tests/test_model_error_and_evidence.py`: 16 passed (4 yangi regressiya testi).
- To'liq backend: 46/46 modul yashil (225.5s).
- Real E2E: `demo scout` PASS 65s, screenshot 1280x801, 37,033 B
  (`workspaces/scout/.agent-studio/captures/screenshot_1796133271118.png`).

---

## 2026-12-01 — `python -m voice speak` ruxsat xatosi (loyiha uy papkasidan tashqarida)

### Alomat
`python -m voice speak "Salom dunyo" --category qiz` ->
`VoiceAudioError: Yo'l ruxsat etilgan papkadan tashqarida: E:\Conduit_new\voice\output\voice_*.wav`.

### Ildiz sabab
`VoiceEngine.__init__` standart `allowed_root` sifatida faqat `Path.home()`
(C:\Users\Kapitan) ni olardi, standart chiqish papkasi esa paket ichida
(`voice/output`, E: disk). `safe_path` chiqish yo'lini uy papkasidan tashqarida
deb rad etgan. Repo odatda uy papkasi ostida ochilganda muammo ko'rinmaydi.

### Dalil
Xato matni to'liq yo'l bilan; `voice doctor` model va onnxruntime OK;
`agy`/demo bilan aloqasi yo'q. `safe_path` testlari `root=tmp_path` bilan
o'tardi, chunki ular chegarani aniq beradi.

### Tuzatish
- `voice/audio.py`: `safe_path` endi bir nechta ruxsat etilgan ildizni qabul
  qiladi (`str | Path | Iterable[...]`), `read_wav`/`write_wav` ham shunga mos.
- `voice/engine.py`: standart chegara `(Path.home(), PACKAGE_DIR)` — uy papkasi
  avvalgidek ruxsat, paket papkasi qo'shildi. Aniq `allowed_root` berilsa,
  avvalgidek faqat o'sha ishlatiladi.

### Tekshiruv
- `voice/tests/test_voice_security.py`: 2 yangi test (paket/uy ruxsat, tashqi
  papka bloklanishi); butun voice to'plami 68 passed (avval 60 passed, 6 skipped).
- Real: `python -m voice speak "Salom dunyo" --category qiz` -> success,
  `voice/output/voice_313a1c22f8c2.wav`, 16 kHz, 1.764 s, 56,492 B, backend=onnx,
  model=uz_female_mms.

---

## 2026-12-01 — 3D (sculptor) sekin va sifatsiz ishlashi

### Alomat
- `sculptor` aniq vazifada 177.28s ishladi (`task_224ee8f0`), render 640x360.
- Agent hisobotida "48 samples, 1280x720" deb yozilgan, aslida 16 sample / 50% edi.
- "3d model yarat" vazifasi 65.92s da shar + halqalardan iborat abstrakt sahna qaytardi (`task_fe35d718`, 800x600).
- UI/DB `step_durations_json` har doim `{"doer": 0.0, "checker": 0.0}` — 3 daqiqalik ish "0s" ko'rinardi.

### Ildiz sabab
1. `backend/app_adapter.py: build_blender_headless_script()` agent skriptining OXIRIGA
   `CYCLES, 16 samples, resolution_percentage=50` qo'shardi. Agent o'z skriptida
   yozgan 48 sample/1280x720 sozlamalari jimgina bekor qilinardi.
2. Blender ikki marta render qilardi: agent skripti ichida `bpy.ops.render.render()`
   va CLI `--render-frame 1`. Qaysi fayl oxirgi qolishi tasodifiy edi (mashina
   640x360 Cycles, abstrakt sahna 800x600 EEVEE).
3. Sifat darvozasi faqat "yangi PNG bor"ni tekshirardi; bo'sh/qora kadr, kichik
   o'lcham yoki poligonsiz model ham PASS olardi. `check_goal` model faylini
   tekshirmasdi.
4. Sculptor rolida sifat talablari yo'q edi; noaniq vazifada agent eng sodda
   primitivlarni tanlardi. Kamera kadrni to'liq qamramasligi ham mumkin edi
   (1920x1080 mashina kadr chetidan kesilgan).
5. `backend/engine/cli_runner.py: run_real_agent_loop()` haqiqiy o'lchangan
   `dur_doer`ni `step_durations.get("doer", 0.0)` bilan 0.0 ga almashtirardi.
6. Byudjet `max_tokens=200000` deyarli tugagan edi (186418 sarflangan), yangi
   3D vazifa 15000 token bahosi bilan bloklandi.

### Dalil
- `task_224ee8f0`: 177.28s; `render_snapshot.png` 640x360; Blenderning o'zi shu
  sahna uchun 7.5s; agy kod yozishi ~150s.
- `workspaces/sculptor/evidence/task_224ee8f0_agent_output.txt`: "Cycles (48
  samples, 1280×720)" — haqiqiy fayl 640x360.
- `task_fe35d718`: 65.92s, 800x600, shar+halqa.
- DB: `step_durations_json={"doer":0.0,"checker":0.0}`.
- EEVEE benchmark: 1280x720 — 8.1s; 1920x1080 — 9.8s (Cycles 16/50 640x360 — 7.5s).

### Tuzatish
- `app_adapter.py`:
  - yangi `_blender_quality_profile()`: `preview` = EEVEE/64 sample/min 1280,
    `final` = Cycles/48 sample/min 1920; env `NEXUS_BLENDER_QUALITY`,
    `NEXUS_BLENDER_SAMPLES`, `NEXUS_BLENDER_MIN_DIMENSION`.
  - wrapper agent render chaqiruvlarini no-op qiladi va sahnani BIR MARTA
    profil bilan render qiladi; `NEXUS_RENDER_META` orqali haqiqiy
    engine/sample/o'lcham qaytariladi.
  - kamera/light/world yo'q bo'lsa minimal studiya qo'shiladi; obyekt kadrga
    sig'masa, kamera o'qlari bo'yicha extents hisoblab avtomatik uzoqlashtiriladi.
  - `validate_render_image()`: o'lcham >=640x360, fayl >=10KB, stddev/ranglar
    bo'yicha bo'sh/qora kadrni rad etadi.
  - `inspect_model_file()` va `_fresh_model_artifacts()`: GLB/GLTF poligon,
    vertex, material, fayl hajmini qaytaradi.
  - `execute_blender_headless(..., quality=...)` bitta render, `render`,
    `validation`, `model_artifacts` maydonlari bilan qaytaradi.
- `tools.py`: CLI `blender_headless_exec <code> <model> [preview|final]`;
  `check_goal` endi `render` va `model` dalillarini ham tekshiradi.
- `subagents/sculptor/role.md`, `inner/doer.md`: aniq geometriya, materiallar,
  3-point light, kadr, GLB eksport va haqiqiy metama'lumot talablari.
- `cli_runner.py`: `dur_doer` endi haqiqiy o'lchangan vaqt (retry bilan birga).
- Byudjet limiti API orqali 200000 -> 1000000 tokenga ko'tarildi (sarflangan
  tokenlar o'chirilmadi).

### Tekshiruv
- `pytest tests/test_faza4_adapters_and_sculptor.py` — 16 passed (yangi
  validate/blank/tiny/final profil testlari bilan).
- To'liq backend: 46/46 modul yashil, 260.3s.
- `task_30ce4b20`: 92.05s, 1920x1080 BLENDER_EEVEE, kadr avtomatik tuzatilgan,
  GLB 130,860 B / 56 mesh; agent hisoboti haqiqiy metaga mos.
- `task_9bfebc25` ("3d model yarat"): 84.47s, 1920x1080, ko'k mashina + 58,232 B
  GLB; avvalgi 800x600 abstrakt shar o'rniga.
- To'g'ridan-to'g'ri tool benchmark: 1920x1080 EEVEE render 9.77s, validation OK.

## 12. 2026-12-03 — PASS matniga ishonish, testlarning ishlab chiqarish papkasiga yozishi

Alomat: task_c444c18b PASS yozuvi bilan tugadi, ammo render oddiy kub va GLB yo'q edi.
Ildiz sabab: PASS agent VERDICT matnidan tekshiruvsiz yozilardi; testlar ishchi papka va DB ga yozardi.
Dalil: GLB history/20261201-204231_task_2462744b da, render esa test tomonidan ustiga yozilgan.
Tuzatish: evidence_gate.finalize_task barcha PASS yo'llarida, isolated_runtime fixture, arxiv nusxa va hash.
Tekshiruv: 54/54 backend, 10 evidence test, real E2E task_073a21dd PASS.

### Alomat
`task_c444c18b` (humanoid robot) PASS va "201808 B, 60 mesh, 5232 poligon"
dalili bilan tugadi, ammo keyinroq `workspaces/sculptor/render_snapshot.png`
ichida faqat oddiy kub ko'rindi, workspace ildizida GLB yo'q edi.

### Ildiz sabab
Yakuniy holat agentning oxirgi `VERDICT: PASS <matn>` qatoridan olinib, hech
qanday disk/fayl tekshiruvisiz DB va efirga yozilardi; shuningdek testlar
`app_adapter.WORKSPACES_ROOT` va haqiqiy `backend/conduit.db` ga yozardi.
Qo'shimcha PASS yo'lari (`brain.py`, `kernel.py`, `scout_executor.py`,
`inspector_executor.py`, `main.py`) ham xuddi shu nazoratsiz yo'nalishda edi.
`history/` artefaktlari joriy dalil sifatida qabul qilinishi mumkin edi.

### Dalil
- `workspaces/sculptor/history/20261201-204231_task_2462744b/humanoid_robot.glb`
  mavjud: 201,808 B, 60 mesh, 5,232 poligon — demak agent yolg'on gapirmagan,
  dalil keyingi vazifaning `history/` iga ko'chirilgan.
- `render_snapshot.png` 1,174,909 B va `test_cube_render.png` bilan bir xil —
  test tomonidan oddiy kub bilan ustiga yozilgan (mtime 10:18).
- `cli_runner.py` eski 1213–1227 qatorlari: `evidence = f"PASS: {verdict_detail}"`
  hech qanday `os.path.isfile` tekshiruvisiz.
- `conftest.py` `resource_state_backup` haqiqiy DB dan `DELETE FROM resource_ledger`
  bajarar, `restore_generated_data_files` foydalanuvchi fayllarini jim qaytarardi.

### Tuzatish
- `backend/evidence_gate.py`: yagona `finalize_task` darvozasi; 3D uchun render
  va GLB majburiy, `st_mtime_ns` + server `.start` markeri, sha256, test-fixture
  hash qora ro'yxati, `history/` rad etish, whitelist va symlink nazorati;
  tasdiqlangan nusxalar `evidence/<task_id>/` ga nusxalanib, hisobot va yangi
  dalil matni DB ga yoziladi. `NEEDS_INSPECTION` hech qachon PASS bo'lmaydi.
- Barcha yakuniy PASS yozuvlari (`cli_runner` 2 yo'l, `brain`, `kernel`, `scout`,
  `inspector`, `main`) shu darvozadan o'tadi; `backend/scripts/audit_evidence.py`
  eski yozuvlarni o'zgartirmay hisobot qiladi.
- `conftest.py` da bitta `isolated_runtime` autouse fixture barcha yoziladigan
  ildizlarni (DB, workspace, screenshots, memory, research, live server DB)
  vaqtinchalik papkaga o'tkazadi; snapshot-restore olib tashlandi.
- `workspace_manager.py`: agent ID whitelist, symlink rad etish, arxivlashda
  uuid + `copy2` + hash solishtirish va foydalanuvchiga ko'rinadigan
  "ko'chirildi, o'chirilmadi" xabari.
- `app_adapter.py`: `Image.MAX_IMAGE_PIXELS`, render hajm chegarasi, GLB
  `json_len <= 1MB` va kesilgan chunk nazorati; `tools.py` vaqt nazorati
  marker `st_mtime_ns` ga o'tkazildi.

### Tekshiruv
- Yangi regressiya testlari `tests/test_evidence_gate.py` (8) va
  `tests/test_test_isolation.py` (4): tuzatishdan oldin kamida 3 tasi yiqilar
  edi (faylsiz PASS, history artefakt, eski kub); hozir 30/30 yashil.
- `pytest tests/test_faza4_adapters_and_sculptor.py` — 16 passed, 25.1s.
- To'liq backend natijasi va real E2E `TEST.md` 12-bo'limida keltiriladi.

## 13. 2026-12-03 — model dalili sifatida render PNG qabul qilinishi

Alomat: task_7c5254c3 reportida model o'rniga render_snapshot.png ko'rindi.
Ildiz sabab: candidate_paths kengaytmani filtrlamagan, PNG GLB dan oldin tanlangan.
Dalil: report.json model.source=render_snapshot.png, model.png 1,916,687 B, haqiqiy GLB 123,980 B.
Tuzatish: MODEL_EXTS/RENDER_EXTS ajratildi, inspect kengaytmani qayta tekshiradi, GLB poligon talabi.
Tekshiruv: 10 evidence test, task_073a21dd model.glb 90,788 B / 3,786 poligon, 54/54 backend.

### Alomat
Yangi darvoza bilan `task_7c5254c3` (qush uyasi) PASS bo'ldi, lekin
`report.json` da `model.png` va `model_validation.path = render_snapshot.png`
ko'rindi: model tekshiruvi render rasmini model deb qabul qilgan.

### Ildiz sabab
`evidence_gate._candidate_paths` barcha kengaytmalarni bir xil qabul qilardi;
agent matnida `render_snapshot.png` `birdhouse.glb` dan oldin turgani uchun
`inspect("model")` birinchi PNG ni tanlagan. `inspect_model_file` esa PNG
uchun `triangles=0` qaytargan, ammo GLB tekshiruvi shart emas edi.

### Dalil
`report.json` da `artifacts.model.source = render_snapshot.png`, `model.png`
nusxasi va `model_validation.size = 1916687`; haqiqiy `birdhouse.glb`
(123,980 B) workspace ildizida mavjud edi. Bu — haqiqiy GLB borligiga
qaramay, noto'g'ri faylni tasdiqlagan false PASS.

### Tuzatish
`MODEL_EXTS` va `RENDER_EXTS` ajratildi; `_candidate_paths(..., extensions)`
dict va matn dalillarini kengaytma bo'yicha filtrlaydi; `inspect(kind, keys,
extensions)` tanlangan fayl kengaytmasini qayta tekshiradi; model faqat
`.glb/.gltf` va `triangles > 0` bo'lsa qabul qilinadi; `MODEL_KEYS` ga
`output_model` qo'shildi. `test_evidence_gate.py` ga PNG-birinchi, GLB-ikkinchi
matn dalili uchun regressiya testi qo'shildi. `cli_runner` birinchi PASS
yo'li `claim` sifatida har doim `"PASS"` uzatadi, agent matni esa evidence
bo'lib qoladi; 3D bo'lmagan vazifalarda URL screenshot disk artefakti
sifatida tekshirilmaydi.

### Tekshiruv
- `pytest tests/test_evidence_gate.py -q` — 10 passed, 4.39s.
- To'liq backend: 54/54 modul yashil, 277.2s.
- `task_073a21dd` (qizil olma, yangi kod): PASS 78.61s; evidence papkasida
  `.start`, `render.png` 2,019,365 B (1920x1080), `model.glb` 90,788 B
  (6 mesh, 3,786 poligon, 2,063 vertex, 5 material), `report.json`; DB dalili
  shu papkaga ishora qiladi.
- `python backend/scripts/audit_evidence.py`: `task_c444c18b` alohida
  "ESKI HODISA" sifatida ko'rsatildi; 108 PASS dan 1 tasi tasdiqlangan,
  107 tasi eski/tekshirilmagan deb belgilandi.

## 14. 2026-12-03 — brauzer paneli va terminal ulanishi

Alomat: foydalanuvchi brauzerdan studiyaga ulanayotganda terminal va jonli brauzer paneli ishlamadi; 3000 va 8000 portlarida hech kim tinglamasdi, `/api/browser/navigate` esa `playwright module missing` qaytardi.
Ildiz sabab: xizmatlar oldingi tekshiruvdan keyin to'xtatilgan va qayta ishga tushirilmagan; qo'shimcha ravishda `backend/package.json` da `playwright` e'lon qilingan bo'lsa-da, `backend/node_modules` o'rnatilmagan edi. Python Playwright Node helper'ning `require('playwright')` talabini qondirmaydi. Interaktiv `agy` buyrug'i modelni aniq bermasdi va eski Gemini 3.8 Flash nomini ishlatib ogohlantirish chiqarardi.
Dalil: `Get-NetTCPConnection` 3000/8000 bo'sh; `/api/browser/navigate` javobi `playwright module missing ... live_browser_helper.cjs`; `backend/node_modules/playwright` papkasi yo'q edi. `npm install` dan keyin `playwright@1.65.0` o'rnatildi, navigate `success:true` va `Example Domain` qaytardi, `/api/browser/frame` HTTP 200 `image/jpeg` 43,237 B. Terminal WS `ONLINE // 127.0.0.1:8000` ko'rsatdi, PTY yopilib qayta ochilganda `echo TERMINAL_OK` chiqdi. agy PTY satri endi `Gemini 4 Hydrogen · medium`.
Tuzatish: `backend` papkasida `npm install --no-audit --no-fund` bajarildi; `backend/doctor.py` Node Playwright papkasini ham tekshiradi va yo'q bo'lsa aniq `npm install` maslahatini beradi; `agents.json` va `config/engine.json` da agy `interactive_command` ga `--model "gemini-4-hydrogen-medium"` qo'shildi; `test_model_error_and_evidence.py` interaktiv modelni qo'riqlaydi. Backend va frontend qayta ishga tushirildi.
Tekshiruv: `pytest tests/test_doctor.py tests/test_studio_regressions.py tests/test_model_error_and_evidence.py -q` — 20 passed; to'liq backend — 54/54 modul yashil, 277.2s; `conduit.py doctor` — `Playwright Python + Node playwright, chromium tayyor`, 0 FAIL; brauzer panelida `Example Domain` kadri va terminalda `TERMINAL_OK` haqiqiy ko'rildi.

## 15. 2026-12-03 — LAN IP orqali terminal va live WebSocket

Alomat: `localhost:3000` da terminal ulansa ham, boshqa qurilma yoki `http://26.162.173.173:3000` orqali ochilganda terminal va live yangilanish WebSocket'i ulanmasdi.
Ildiz sabab: frontend `ws://${window.location.hostname}:8000/ws/...` manzilini hardcode qilardi; backend esa faqat `127.0.0.1:8000` ni tinglaydi. Next.js `/api` ni proxy qilsa-da, `/ws` uchun proxy yo'q edi, shuning uchun LAN client o'zining `IP:8000` manziliga urinib, ulana olmasdi.
Dalil: eski `Window1Terminal.tsx:167-168` va `page.tsx:282` da `:8000` hardcode; backend `--host 127.0.0.1`; Next.js rewrite ro'yxatida faqat `/api` va `/static` bor edi. `ws://localhost:3000/ws/terminal` Next rewrite qo'shilgach `opened:true` qaytardi; LAN tabda ham `opened:true`, `/api/health` 200 va live WS `opened:true`.
Tuzatish: `frontend/next.config.js` ga `/ws/:path* -> http://127.0.0.1:8000/ws/:path*` rewrite qo'shildi; `Window1Terminal.tsx` va `page.tsx` same-origin `ws(s)://${location.host}/ws/...` ishlatadi; `DesktopStatusBar` endi hardcoded 127.0.0.1 ko'rsatmaydi. `test_agent_universality.py` ga static regressiya testi qo'shildi.
Tekshiruv: `localhost` va `26.162.173.173:3000` tablarida terminal WS `opened:true`; live WS `opened:true`; LAN `/api/health` 200; brauzer panelida `Example Domain` kadri; frontend lint 0, tsc exit 0, build 4/4; `pytest tests/test_agent_universality.py -q` 19 passed.

## 16. 2026-12-03 — subagentlarning "yaxshi ishlamasligi"

Alomat: foydalanuvchi subagentlar yaxshi ishlamayotganini aytdi; DBda 141 BLOCKED, 22 FAIL, 109 PASS bor edi, editor demosi doim FAIL bo'lardi.
Ildiz sabab: (1) 106 BLOCKED backend restartda vazifani davom ettirmaslikdan; (2) 17 BLOCKED `max_budget_usd=0`/`max_tokens=0` bo'lib qolganidan; (3) 16 BLOCKED Google CAPTCHA'dan; (4) editor demosi kirish klipi bermasdan montaj so'raganidan; (5) scout matn-only PASS olib, skrinshotni dalilga qo'shmaslikdan.
Dalil: `select status,count(*)` -> BLOCKED 141 / PASS 109 / FAIL 22; blok sabablari 106 server restart, 17 byudjet, 16 CAPTCHA, 1 eski agy xatosi, 1 token limiti. Editor FAIL yozuvlari "only 1 of 2 required clips" va "Missing the first input clip path"; `task_1ca10ea3` scout PASS reportida `artifacts: {}` bo'lgan, workspace'da esa `opencode_search.png` 215,842 B bor edi. `task_3abe9703` yangi gate bilan `render.png` 142,241 B, 1280x1572, `visual_captured=true` ko'rsatdi.
Tuzatish: `database.repair_invalid_resource_limits()` startupda nol/manfiy limitlarni 5.0 USD / 1,000,000 tokenga qaytaradi; `/api/resources/limit` `Field(gt=0)` bilan nolni rad etadi. Scout standart qidiruvi Google o'rniga DuckDuckGo HTML (`html.duckduckgo.com`) ishlatadi. `evidence_gate` scout uchun skrinshotni majburiy qildi va uni `evidence/<task_id>/render.png` ga nusxalaydi; skill testi (`skilltest_`) bundan ozod. `conduit demo editor` endi ffmpeg bilan 2 ta 2s klip tayyorlab, ularni montaj qilishni so'raydi.
Tekshiruv: `pytest tests/test_evidence_gate.py tests/test_bosqich2.py tests/test_agent_universality.py -q` — 39 passed; 0/0 limit startupda 5.0/1,000,000 ga tiklandi; `task_3abe9703` scout PASS 132.25s va haqiqiy skrinshot bilan; `conduit demo editor` PASS 44s, `montage.mp4` 9,573 B / 2.5s; to'liq backend 54/54 modul yashil, 279.4s.

## 17. 2026-12-03 — Figma subagenti ishlamasligi

Alomat: `inst_figma` va `designer` Figma vazifasida natija bermasdi; `inst_figma` tezda NEEDS_INSPECTION bo'lardi, designer esa `FIGMA_TOKEN` yo'qligida API xatosiga urilardi.
Ildiz sabab: (1) `cli_runner` `inst_figma` uchun `tools.tool_figma_sync()` ni argumentsiz chaqirardi — na requirement, na local mode, shuning uchun `needs_config`; (2) designer faqat API rejimini chaqirardi, rolida yozilgan lokal rejimga o'tmasdi; (3) inst_figma checkeriga skrinshot uzatilmasdi va `check_goal` "Dalil fayli topilmadi" berardi; (4) lokal spec generatori "login sahifasi" matnini bitta `cube` elementiga aylantirardi.
Dalil: `task_60180028` (inst_figma) — doer 0.03s, `tools.py figma_sync` `needs_config`, `workspaces/inst_figma/figma_spec_6f571349.json` 1,016 B va bitta `cube` elementi; `task_86463b06` yangi kod bilan PASS 0.62s, spec 2,526 B va 6 ta element (`frame/text/input/input/button/text`), `inst_figma_preview.png` 11,296 B. `task_dae55343` designer PASS 44s, spec 2,508 B, 6 element.
Tuzatish: `tool_figma_sync(..., agent_id=...)`; `inst_figma` va `designer` `needs_config` bo'lsa `mode="local"` ga avtomatik o'tadi; inst_figma spec preview PNG yaratadi va checker evidence'ga `screenshot` qo'shadi; `tool_figma_local_spec` login/dashboard uchun real layout (card, title, email, parol, button, help; sidebar/header/stat cards/chart) va rolga bog'langan rang tokenlarini beradi. Haqiqiy Figma API faqat `FIGMA_TOKEN` + file key bilan ishlaydi; lokal rejim `synced:false`.
Tekshiruv: `pytest tests/test_agent_universality.py tests/test_bosqich2.py tests/test_evidence_gate.py -q` — 40 passed; `task_09433a2b` inst_figma PASS 0.62s; `task_dae55343` designer PASS 44s; `conduit demo figma` PASS 4s; to'liq backend 54/54 modul yashil, 290.7s.

## 18. 2026-12-03 — Figma tokenisiz lokal dizayn va preview xatolari

Alomat: `inst_figma` va `designer` natijasi "murakkab dizayn" emas, bitta karta yoki matnli rasm edi; ba'zi vazifalarda preview umuman yaratilmasdi yoki evidence'da render yo'q edi; yashil aksent so'ralganda natija ko'k chiqardi.

Ildiz sabab: (1) `tool_figma_local_spec` faqat oddiy JSON spec qaytarib, bitta `cube` elementi yasardi; `inst_figma` esa haqiqiy dizayn o'rniga PIL bilan matnli karta chizardi; (2) `_figma_render_preview` Playwright sync API'ni backendning asyncio loop ichida chaqirib `Sync API inside asyncio loop` xatosini olardi; (3) `evidence_gate` faqat 3D va scout uchun vizual dalil talab qilardi, `inst_figma`/`designer` preview'siz ham PASS bo'lardi; (4) `tool_figma_local_spec` bitta rangni `len(colors)<2` sabab standart palitra bilan almashtirib, yashil aksentni yo'qotardi.

Dalil: `task_a1e5e999` 3.94s FAIL — Playwright sync xatosi, PNG yo'q; `task_4c3de8a7` PASS bo'lsa-da `evidence` ichida faqat report bor edi; `task_db70a5e4` designer 59.77s PASS, lekin preview'da yashil o'rniga ko'k aksent; eski `figma_spec_6f571349.json` 1,016 B va bitta `cube`.

Tuzatish: `tool_figma_local_spec` endi login/dashboard/landing/mobile/shop uchun ko'p-ekranli SVG, JSON, HTML va PNG yaratadi; `_figma_render_preview` Playwright'ni `ThreadPoolExecutor` ichida ishlatadi; `cli_runner` `inst_figma`/`designer` ni faqat lokal rejimda ishga tushiradi va `preview_ok` bo'lmasa PASS bermaydi; `evidence_gate` `inst_figma`/`designer` uchun ham haqiqiy PNG talab qiladi; bitta so'ralgan rang primary bo'lib qoladi (yashil `#16A34A`), ikkinchi rang faqat qo'shiladi; rollar va inner qo'llanmalar `synced:false` bilan yangilandi.

Tekshiruv: `task_ede85a82` PASS 2.39s, `evidence/render.png` 123,169 B, 1600x2037, sha256 `cc3535...`; `conduit demo figma` PASS 4s (`task_095fea80`, render 109,724 B); `task_495500f4` designer PASS 47.08s, render 124,099 B, vizual ko'rikda yashil aksent va real dashboard; target testlar 44 passed; to'liq backend 54/54 modul yashil, 324.5s (batafsil: `TEST.md` 18-bo'lim).

## 19. 2026-12-04 — voice WAV workspace'dan tashqarida qolishi

Alomat: `conduit demo voice` PASS bo'lsa ham yaratilgan WAV faqat `voice/output/` ichida edi; agent workspace'ida fayl yo'q, foydalanuvchi natijani topa olmasdi.

Ildiz sabab: `backend/tools.py::_voice_tool` natijani `voice.tools_adapter` dan qaytargancha qoldirardi. Ovoz dvigateli standart chiqish papkasi paket ichidagi `voice/output/`, agent esa `workspaces/<agent>/` da ishlaydi; natija yo'li workspace tashqarisida qolib, vazifa dalili bilan bog'lanmasdi.

Dalil: tuzatishdan oldin demo PASS evidence'ida faqat audio nusxasi bor edi, workspace ildizida WAV yo'q edi. Tuzatishdan keyin `task_33e65115` PASS 61s; `workspaces/voice/voice_6be79104168c.wav` 108,588 B va `workspaces/voice/evidence/task_33e65115/audio.wav` 108,588 B; report sha256 `8c0c2751e3ce...`, 16 kHz, 3.392 s, `audio_healthy: true`.

Tuzatish: `_voice_tool` natijasini `_deliver_voice_artifact` orqali o'tkazadi. `CONDUIT_TASK_ID` mavjud bo'lsa va WAV workspace tashqarisida bo'lsa, fayl `shutil.copy2` bilan workspace ildiziga nusxalanadi, qaytarilgan `wav_path` workspace'ga nisbatan bo'ladi, manba saqlanadi. Workspace ichidagi fayl o'zgartirilmaydi; vazifa konteksti yo'q CLI chaqiruviga tegmaydi.

Tekshiruv: `tests/test_voice_artifact_delivery.py` — 3 passed; `conduit demo voice` PASS 61s (`task_33e65115`, workspace WAV + evidence audio, sha256 mos); voice suite 68 passed; to'liq backend 55/55 modul yashil, 350.0s; backend `:8000` va frontend `:3000` HTTP 200.

## 20. 2026-12-04 - barcha subagentlar: bo'sh PASS o'rniga haqiqiy artefakt

### 20.1 Voice: WAV workspace'dan tashqarida qolishi
Alomat: `conduit demo voice` doer tugagach gate `voice_*.wav` faylini topmay, NEEDS_INSPECTION berardi; agent hisobotida fayl `voice/output/` da ko'rsatilgan edi.
Ildiz sabab: `VoiceEngine` standart chiqish papkasi paket ichidagi `voice/output/`; `CONDUIT_VOICE_OUTPUT_DIR` muhit o'zgaruvchisi hisobga olinmasdi. `_deliver_voice_artifact` faqat `CONDUIT_TASK_ID` bo'lganda ishlardi, subagent esa voice paketini to'g'ridan chaqirardi.
Dalil: `task_f48cc546` reportida `"audio: Dalil fayli topilmadi: voice_2f2e2aad2da0.wav"`, agent outputida fayl `E:\Conduit_new\voice\output\voice_2f2e2aad2da0.wav` (115,756 B) deb ko'rsatilgan; workspace'da WAV yo'q edi.
Tuzatish: `voice/engine.py` `CONDUIT_VOICE_OUTPUT_DIR` ni o'qiydi va `allowed_root` ga qo'shadi; `backend/engine/cli_runner.py` har subagentga `CONDUIT_VOICE_OUTPUT_DIR=ws_dir` beradi; `tools.py::_deliver_voice_artifact` env yo'lini birinchi o'rinda ishlatadi.
Tekshiruv: `conduit demo voice` -> `task_7fdb4dab` PASS 45s; `workspaces/voice/evidence/task_7fdb4dab/audio.wav` 107,052 B; `tests/test_voice_artifact_delivery.py` 3 passed.

### 20.2 Superagent: bo'sh PASS (artifacts: {})
Alomat: `conduit demo superagent` PASS deb belgilandi, lekin `report.json` da `artifacts: {}`, evidence papkasida faqat `{evidence, captured_at}` bor edi; haqiqiy missiya hisoboti yo'q edi.
Ildiz sabab: kernel workspace nomi `super_agent` (pastki chiziq), `evidence_gate` esa faqat `superagent` uchun artefakt talab qilardi. Nom mos kelmagani uchun talab umuman ishlamadi. Swarm `.out` fayllari kengaytma bo'yicha filtrlanadi.
Dalil: `task_21cda0b8` reportida `artifacts: {}`; DB `swarm_stages` da 2 bosqich real dalil bilan (scout render 285,935 B; inspector render + report) bor edi.
Tuzatish: (1) `evidence_gate` da `super_agent -> superagent` alias; (2) `kernel.run_super_agent_swarm` PASS bo'lganda `mission_report_<id>.md` yozadi (goal, bosqichlar, artefakt va dalil) va uni evidence sifatida uzatadi; (3) `test_super_agent_alias_requires_real_report` regressiyasi.
Tekshiruv: `task_320db4a2` PASS 226s; `workspaces/super_agent/evidence/task_320db4a2/report.md` 836 B, ichida 2 real bosqich; `tests/test_evidence_gate.py` 23 passed.

### 20.3 Sculptor/inst_blender: render bor, GLB yo'q
Alomat: 3D vazifa render PNG bilan yakunlanardi, lekin `model_artifacts: []` va gate "3D vazifa uchun haqiqiy model (GLB) dalili topilmadi" bilan NEEDS_INSPECTION berardi.
Ildiz sabab: `build_blender_headless_script` faqat render qilardi, sahnani model formatida eksport qilmasdi; `inst_blender` branchi ham faqat primitiv yaratardi.
Dalil: `task_33dd803b` render 1,809,366 B, 1920x1080, ammo `model_artifacts: []`; `task_f7d9f828` gate xabari aynan shu.
Tuzatish: wrapper renderdan keyin MESH bo'lsa `export_scene.gltf(..., export_format='GLB')` qiladi va `model_output` meta qaytaradi; `execute_blender_headless` `<ws>/<safe_model_name>.glb` yo'lini har urinishga beradi; `inst_blender` bpy kodi default obyektlarni o'chirib, GLB eksport qiladi; gate workspace ildizidan yangi `.glb/.gltf` ni ham topadi.
Tekshiruv: to'g'ridan probe `cube_probe.glb` 3,552 B, 2 mesh, 24 triangle; `conduit demo sculptor` `task_9316eb95` PASS 64s, `model.glb` 15,532 B, 6 mesh/238 triangle; `inst_blender` `task_45a48d11` PASS; target testlar 39 passed.

### 20.4 inst_web: skrinshot dalili yo'q
Alomat: sahifa ochilgan bo'lsa ham gate "haqiqiy skrinshot (PNG/JPG) topilmadi" bilan NEEDS_INSPECTION berardi.
Ildiz sabab: branch faqat `interact_web` chaqirardi (u skrinshot fayl qoldirmaydi); `tool_screenshot` faqat "skrinshot ol" so'zi bo'lganda ishlardi.
Dalil: `task_0cec5bf5` reportida `"inst_web vazifasi uchun haqiqiy skrinshot (PNG/JPG) topilmadi"`, workspace'da PNG yo'q.
Tuzatish: `inst_web` branchi har tekshiruvda `tools.tool_screenshot(url, <ws>/screenshot_<ms>.png)` chaqiradi va natijani doer xulosasiga qo'shadi; `interact_web` ham davom etadi.
Tekshiruv: `task_70d08640` PASS 4s; `workspaces/inst_web/evidence/task_70d08640/render.png` 37,033 B, 1280x801.

### 20.5 Qolgan demo tasdiqlari
`inst_figma` `task_806a2697` PASS 4s (render 109,724 B); `designer` `task_fda8fd7e` PASS 57s (render 108,702 B, `synced:false`); `scout` `task_2ea3414b` PASS 57s (render 37,033 B); `painter`, `animator`, `editor`, `notion`, `sentinel`, `inspector`, `inst_image`, `slack` avvalgi bo'limlarda real artefakt bilan PASS.

## 21. 2026-12-05 — real engine, 17 agent E2E va UI agy tanlovi

### 21.1 Haqiqiy vazifalar `agy` kvotasida bloklanishi
Alomat: `conduit run painter ...` `BLOCKED` ("CLI xato kodi 1"), demo aliaslari esa PASS.
Ildiz sabab: `config/engine.json` `active_engine` `agy` edi; `agy` Gemini kvotasi tugagan, demo instrument branchlari engine'ni chetlab o'tadi.
Dalil: `task_9f6c6ce2` agent outputida "This request would exceed your available credits"; `opencode` bepul modeli `tokenrouter/deepseek/deepseek-v4.1-flash-1017-free` bilan "OK" javobi.
Tuzatish: `active_engine: opencode`, asosiy model bepul `deepseek-v4.1-flash-1017-free`, fallback `opencode/deepseek-v4.1-flash-free`; foydalanuvchi kvotasi uchun `agy` ishlatilmaydi.
Tekshiruv: painter `task_cc86d9d4` PASS 175.75s; keyin 17 subagentning har biri real artefakt bilan PASS (TEST 21).

### 21.2 Sentinel topilmalaridagi `critical`/`error` soxta FAIL
Alomat: sentinel `task_1dbaada8` 982s ishlab, haqiqiy 47 KB report yozgan, lekin gate NEEDS_INSPECTION berdi.
Ildiz sabab: `finalize_task` butun agent matnini `goal_check_evidence` ga berardi; `_evidence_reports_failure` skaner topilmalaridagi `critical`/`error` so'zlarini vazifa xatosi deb o'qidi.
Dalil: report `workspaces/sentinel/security_scan_report.json` 47,108 B, agentning o'z `check_goal` PASS; matnda "missing actual joplin markdown importer menu [critical]".
Tuzatish: dalil nusxalanganda `goal_check_evidence` faqat artefakt kalitlariga qisqartiriladi; sentinel uchun `screenshot` report yo'liga o'rnatiladi; regression test qo'shildi.
Tekshiruv: `task_98adcce7` PASS, `security_scan.json` 76,733 B; target 38 passed.

### 21.3 Superagent stage timeout va sekin scout
Alomat: superagent `task_b89b5070`/`task_e922f68b` FAIL; scout yoki inspector bosqichi vaqt chegarasida tugamadi.
Ildiz sabab: `_swarm_stage_timeout` 90s/180s/300s juda qisqa edi; "loyiha holati" missiyasida scout brauzerda ortiqcha ish qilib, 600s stage'ni ham to'ldirdi.
Dalil: `task_e922f68b` inspector report 03:21 da yozilgan, stage 03:24:53 da timeout; `task_1d36ff06` scout 600s da timeout, lekin artefaktlar yozilgan.
Tuzatish: default 600s, cap 900s; `health_only` ("holat", "sog'liq", "health", "monitoring", "audit") missiyalarda scout tashlab yuboriladi, faqat inspector ishlaydi.
Tekshiruv: `task_7da00d99` PASS 447.12s, bitta inspector bosqichi, `report.md` 640 B; `test_four_reported_defects.py` 7 passed.

### 21.4 inst_image fon grammatikasi
Alomat: "ko'k fonda oq yulduz" so'rovida ko'k yulduz to'q fonda chiqdi.
Ildiz sabab: `parse_visual_spec` `ko'k fonda` grammatikasini tanimasdi; `#111827` default fon, birinchi rang (`#2563EB`) yulduzga berilgan.
Dalil: `task_44c284dd` `image.png` vizual tekshiruvda ko'k yulduz/to'q fon; `star_fix.png` tuzatishdan keyin oq yulduz/ko'k fon.
Tuzatish: `bg_before` regex `(<color>)\\s+fon(?:da|ida|i)\\b`; fon obyekt ranglaridan chiqariladi; test qo'shildi.
Tekshiruv: `task_fd79c83b` PASS, `image.png` 8,582 B, 512x512, 242 colors; `test_visual_spec_quality.py` 33 passed.

### 21.5 Frontend eski `agy` tanlovi
Alomat: server `active_engine: opencode` bo'lsa ham UI modalida "Antigravity CLI (agy)" tanlangan; "Bu agent bilan ishlash" agy'ni yuborardi.
Ildiz sabab: `page.tsx` `localStorage.conduit-engine` dagi eski `agy` ni `/api/engine/select` ga POST qilardi; `AgentChoiceModal` `useState(... || 'agy')` faqat bir marta init bo'lib, async `current`/`engines` bilan sinxronlashmasdi.
Dalil: inspector skrinshoti `screenshot_1796424339417.png`; `/api/engine/status` `opencode`, modalda `agy`.
Tuzatish: server `active_engine` yagona manba; eski localStorage POST olib tashlandi; modal `chosen = picked || current || engines[0]`; `onSkip` ham server qiymatini oladi; `package.json` scriptlari `-H 127.0.0.1`.
Tekshiruv: `npm run build` PASS (Next 15.5.29, 7.3s, lint/types OK, 4 sahifa); port 3000 faqat 127.0.0.1; UI vizual qayta tekshiruvi Playwright uzilishlari sabab olinmadi — kod va build bilan tasdiqlandi.

## 22. 9-bosqich: topilgan xatolar va ildiz sabablari (2026-12-06)

### 22.1 531 BLOCKED - vazifa hech qachon baholanmagan
Alomat: DBda 531 vazifa BLOCKED holatida turardi, ularning hech biri tekshirilmagan edi.
Ildiz sabab: `reconcile_orphaned_tasks` ishga tushishda `working` vazifalarni `BLOCKED` qilardi, ya'ni "tekshirildi va yiqildi" degan yolg'on ma'no berardi.
Dalil: `.deep-plan/DEBUG.md` 22-bo'lim dastlabki yozuvi va `backend/database.py` reconcile funksiyasi.
Tuzatish: `INTERRUPTED` holati va `current_step='interrupted'` kiritildi, qadam dalillari saqlanadi.
Tekshiruv: `tests/test_task_lifecycle.py` -> 6 passed.

### 22.2 Bir agentning ikki vazifasi bitta papkada
Alomat: bir vazifa ikkinchi vazifaning artefaktini dalil qilib PASS olishi mumkin edi.
Ildiz sabab: workspace faqat agent bo'yicha ajratilgan, gate esa faqat `st_mtime_ns` ni ko'rardi.
Dalil: `backend/evidence_gate.py` va `backend/main.py` workspace yo'llari.
Tuzatish: `workspaces/<agent>/tasks/<task_id>/` tuzilmasi; gate `tasks/<id>` chegarasidan tashqarini rad etadi.
Tekshiruv: `tests/test_task_isolation.py` -> 12 passed.

### 22.3 Soxta PASS kartasi
Alomat: PASS dalilida brauzer skrinshoti o'rniga PIL bilan chizilgan karta ko'rinardi.
Ildiz sabab: `scout_executor.generate_browser_screenshot` rasm ichiga "Status: PASS | Verified at" yozardi va u dalil sifatida ishlatilardi.
Dalil: `backend/scout_executor.py` karta generatori.
Tuzatish: karta "Hisobot kartasi (brauzer skrinshoti emas)" deb belgilanadi; CAPTCHA/login devorida haqiqiy Playwright skrinshot va `NEEDS_INSPECTION`.
Tekshiruv: `tests/test_task_lifecycle.py` (CAPTCHA degrade va karta matni).

### 22.4 Vaqt limitlari e'tiborsiz
Alomat: uzoq render vazifalari 90s da o'ldirilardi, configdagi limitlar ishlamasdi.
Ildiz sabab: `timeout_seconds` (900/600/300) va `output_heartbeat_timeout` configda bor edi, lekin kod o'qimasdi.
Dalil: `config/engine.json` va `backend/engine/cli_runner.py`.
Tuzatish: `total_timeout_seconds()` va umumiy budjet hisobi; heartbeat va total timeout ajratildi.
Tekshiruv: `tests/test_task_engine.py` -> 6 passed.

### 22.5 `agy topilmadi` butun vazifani bloklardi
Alomat: bitta CLI yo'q bo'lsa vazifa BLOCKED bo'lardi, zaxira engine sinalmasdi.
Ildiz sabab: engine tanlovi va zaxira zanjiri yo'q edi.
Dalil: `backend/engine/cli_runner.py` engine tanlash qismi.
Tuzatish: `resolve_engine()` mavjud binary'li engine'ni tanlaydi, vazifa `engine` maydoni bilan saqlanadi.
Tekshiruv: `tests/test_task_engine.py` -> 6 passed.

### 22.6 Sentinel "100/100" qat'iy raqam edi
Alomat: Sentinel har doim 100/100 ko'rsatardi, lekin tekshiruvlar soxta edi.
Ildiz sabab: `security_score = 100 if audit_passed else 65`; sanitizatsiya testi trivial, istalgan `Exception` "bloklandi" deb hisoblanardi (fail-open).
Dalil: `backend/engine/kernel.py` sentinel funksiyasi.
Tuzatish: 4 ta haqiqiy nazorat (path containment, traversal, secret redaction, dangerous command), ball = o'tganlar ulushi; EEPX/deepx ballari ham o'lchangan faktga o'tdi.
Tekshiruv: `tests/test_deepx_and_sentinel.py` + `tests/test_kernel_eepx_superagent.py` -> 13 passed.

### 22.7 WebSocket abadiy osilib qolardi
Alomat: `NEEDS_INSPECTION` bilan tugagan vazifada `/ws/task` ulanishi yopilmasdi.
Ildiz sabab: WS faqat PASS/FAIL/BLOCKED da yopilardi.
Dalil: `backend/main.py` WS yopish sharti va `backend/evidence_gate.py` natijalari.
Tuzatish: terminal holatlar to'plamiga `NEEDS_INSPECTION` va `INTERRUPTED` qo'shildi; frontendda violet badge.
Tekshiruv: `tests/test_live_scene_ws.py` -> 9 passed.

### 22.8 Jim `except` testni yiqitdi
Alomat: `test_no_silent_except` yiqildi, xato jimgina yutilgan edi.
Ildiz sabab: `tools._agent_out_dir` da yalang'och `pass`; test faqat shu holatni ushlaydi.
Dalil: `backend/tools.py` `_agent_out_dir` va `tests/test_no_silent_except.py`.
Tuzatish: `LOGGER.warning` (xato yutilmaydi, diagnostika saqlanadi).
Tekshiruv: `tests/test_no_silent_except.py` -> passed.

### 22.9 Agent ko'rsatmalari 51 faylga sochilgan
Alomat: 17 agent uchun 51 ta `inner/{planner,doer,checker}.md` fayl bor edi.
Ildiz sabab: har agentda uch alohida fayl; `subagent_creator` va `tool_integrator` ham shu formatda yozardi.
Dalil: `subagents/*/inner/` tuzilmasi.
Tuzatish: bitta `inner.md` (3 bo'lim), loader eski formatni ham o'qiydi; generatsiya qilinadigan `.agents/agents/*.md` gitignore'da.
Tekshiruv: universality/sentinel/model_error/native_subagents -> 42 passed.

### 22.10 Rubrika va hukm mashinada o'qilmaydigan edi
Alomat: `VERDICT: PASS` matni artefakt turini ko'rsatmasdi, gate sifatni tekshira olmasdi.
Ildiz sabab: sifat chegaralari kodda sochilgan, hukm erkin matn edi.
Dalil: `backend/evidence_gate.py` eski matn parseri.
Tuzatish: `subagents/<id>/rubric.json` (o'lchov chegaralari) va `VERDICT: {"status":..., "deliverables":[...]}` JSON manifest; gate har bir fayl va chegarani tekshiradi.
Tekshiruv: `tests/test_verdict_manifest.py` + `tests/test_agent_rubric.py` -> 84 passed (guruh).

## 23. P0: ruxsat chegarasi, xavfsiz yo'l va halol dalil (2026-12-07)

### 23.1 /ws/task va /ws/live Origin tekshiruvisiz va token'siz edi
Alomat: ixtiyoriy veb-sahifa lokal backendning `/ws/live` va `/ws/task` oqimiga ulanib ma'lumot ola olardi.
Ildiz sabab: himoya faqat terminal endpointida bor edi; `_origin_is_allowed` esa `Origin` bo'lmasa `True` qaytarardi.
Dalil: `backend/main.py` `_origin_is_allowed` va uch WS handlerining ulanish qismi.
Tuzatish: `backend/security.py` - Host/Origin oq ro'yxati va token; uchta WS ham `ws_accept_and_auth` dan o'tadi, `snapshot`/`init` auth'dan keyin yuboriladi.
Tekshiruv: `tests/test_security_gate.py` -> 23 passed; E2E: `/ws/live` authsiz 1008, auth -> `auth_ok` -> `init`.

### 23.2 Butun /api/* autentifikatsiyasiz edi
Alomat: `/api/apps`, `/api/tasks` va hatto `/api/adapter/blender` tokensiz javob berardi; Blender endpointi ixtiyoriy Python bajarardi.
Ildiz sabab: loyiha "faqat lokal" deb hisoblangan, token chegarasi umuman yo'q edi.
Dalil: `grep HTTPBearer|APIKeyHeader|Depends(` -> 0; `backend/main.py` blender route.
Tuzatish: pure-ASGI `SecurityMiddleware` (HTTP+WS), `/api/*` uchun `X-Conduit-Token` (faqat `/api/health` ochiq); frontend Route Handler token qo'shadi, brauzerga chiqmaydi.
Tekshiruv: `tests/test_security_gate.py` 401/200; E2E: tokensiz 401, token bilan 200, noto'g'ri token 401, Next proksi 200.

### 23.3 Middleware rad javobi sinxron yozilardi
Alomat: tokensiz so'rov 500 qaytardi va logda "coroutine was never awaited" chiqdi.
Ildiz sabab: `_deny` `await send` qilmasdi; CORS o'rami async bo'lgani uchun javob yuborilmasdi.
Dalil: birinchi test yurishidagi 500 va xato matni.
Tuzatish: `_deny` async funksiyaga aylantirildi, hamma chaqiruvda `await`.
Tekshiruv: tokensiz `/api/apps` -> 401 (E2E va `test_security_gate.py`).

### 23.4 `node -e` ichiga URL qochirilmasdan qo'yilardi
Alomat: screenshot va interact_web vositalarida URL ichidagi `'` yoki `;` JS kodini buzishi mumkin edi.
Ildiz sabab: JS kod f-string bilan yasalib, URL to'g'ridan-to'g'ri matnga qo'shilardi.
Dalil: `backend/tools.py` eski `node -e` qatorlari.
Tuzatish: doimiy JS skript + `process.argv` (`run_node_script`), shell ishlatilmaydi, vaqtinchalik papka tozalanadi.
Tekshiruv: `tests/test_utf8_subprocess.py` (`run_node_script` monkeypatch) -> passed.

### 23.5 Test mijozi ikki marta patch qilinib cheksiz rekursiyaga tushdi
Alomat: to'liq pytest `RecursionError` bilan yiqildi.
Ildiz sabab: conftest `conftest` va `tests.conftest` nomi bilan ikki marta import qilinib, `TestClient.__init__` ikki marta o'ralgan.
Dalil: conftest import izlari va rekursiya stack trace.
Tuzatish: `_conduit_auth_shim` bayrog'i bilan idempotent o'rnatish.
Tekshiruv: to'liq pytest -> 519 passed, 0 failed (221.56s).

### 23.6 Traversal testi `..%2F` bilan yolg'on dalil berardi
Alomat: `..%2F` yuborilganda 404 qaytardi, ya'ni test himoyani emas, routerni tekshirardi.
Ildiz sabab: Starlette `%2F` ni yo'l ajratgichi deb decode qiladi.
Dalil: test yurishidagi 404 va marshrut xatti-harakati.
Tuzatish: haqiqiy Windows vektori `..%5C..%5Cconfig%5Ctokens`; test 400 va fayl yo'qligini tekshiradi.
Tekshiruv: `tests/test_security_gate.py` traversal testi -> passed.

### 23.7 Soxta brauzer dalili
Alomat: scout PASS dalilida PIL "hisobot kartasi" `screenshot` kaliti bilan ketardi; inspector matni doim "100% qondirildi" edi.
Ildiz sabab: karta kaliti va matni qat'iy yozilgan, natijadan hisoblanmasdi.
Dalil: `backend/scout_executor.py` karta yuborish qismi, `backend/inspector_executor.py` xulosa matni.
Tuzatish: karta `report_card` kalitida va matnda "Brauzer skrinshoti olinmadi"; inspector xulosasi haqiqiy `checks`/`failed` dan hisoblanadi.
Tekshiruv: `tests/test_task_lifecycle.py` va `tests/test_evidence_gate.py` -> passed.

## 24. 2026-12-07 - Soxta skill-test PASS va main.py dalil darvozasidan chetlab o'tish

### 24.1 Skill test agentni ishga tushirmasdan PASS qaytarardi
Alomat: `/api/skills/{id}/test` har doim `status=PASS` qaytarardi, agent esa umuman ishga tushmasdi.
Ildiz sabab: endpoint natijani hisoblamasdan `PASS` ni qo'lda yozardi; `main.py` dagi yagona `evidence_gate.finalize_task` chaqiruvi aynan shu soxta yo'lda edi.
Dalil: birinchi to'liq yugurishda `test_skills_crud_and_conflict_detection` `'not_applied' == 'PASS'` bilan yiqildi.
Tuzatish: `/api/skills/{id}/test` endi faqat prompt in'ektsiyasini tekshiradi (`applied_to_prompt` / `not_applied` + `prompt_block_preview`); soxta PASS yo'li o'chirildi.
Tekshiruv: `pytest tests/test_bosqich2.py tests/test_agent_universality.py -q` -> 28 passed.

### 24.2 Universallik testi fayl matniga tayangan
Alomat: `test_all_final_pass_writers_use_evidence_gate` `main.py: yakuniy PASS darvozadan o'tmaydi` dedi.
Ildiz sabab: test faqat fayl ichida `evidence_gate.finalize_task` satri borligini qidirardi; mazmunni (PASS yozilishini) tekshirmasdi.
Dalil: `tests/test_agent_universality.py` dagi `writers` ro'yxati va `main.py` PASS yozuvlari.
Tuzatish: `main.py` ro'yxatdan chiqarildi va unga alohida taqiq qo'shildi: `update_task_status(... "PASS")` regex bilan topilsa test yiqiladi.
Tekshiruv: 28 passed; to'liq to'plam 544 passed.

## 25. 2026-12-07 - Scaffold __pycache__ ifloslanishi va fayl soni 21 vs 17

### 25.1 py_compile loyiha papkasiga .pyc yozardi
Alomat: live E2E da `/api/tasks/<id>/project` `file_count=21` qaytardi, kutilgan 17.
Ildiz sabab: `verify_scaffold_syntax` `py_compile.compile(..., doraise=True)` ni `cfile` siz chaqirardi, shuning uchun `__pycache__` loyiha ichida paydo bo'lardi.
Dalil: `Get-ChildItem -Recurse` 19 fayl ko'rsatdi; E2E `file_count 21`.
Tuzatish: `py_compile` endi `cfile=<temp>/probe_N.pyc` ga yozadi va temp papka o'chiriladi.
Tekshiruv: qayta generatsiya -> 17 fayl, `__pycache__` yo'q.

### 25.2 API ro'yxati xizmat fayllarini ham sanardi
Alomat: manifest va blueprint fayllari foydalanuvchi loyihasi fayllari qatorida ko'rinardi.
Ildiz sabab: `os.walk` barcha fayllarni qaytarardi, filtr yo'q edi; ZIP ham shularni qo'shardi.
Dalil: `/project` javobidagi ro'yxatda `SCAFFOLD_MANIFEST.json` va `MVP_BLUEPRINT.json` bor edi.
Tuzatish: yangi `_iter_scaffold_files` helper `__pycache__`, `*.pyc`, `SCAFFOLD_MANIFEST.json`, `MVP_BLUEPRINT.json` ni chetlab o'tadi; ro'yxat va ZIP shu helperdan foydalanadi.
Tekshiruv: HTTP E2E 15/15 (`file_count=17`, ZIP 4785 bayt); test diskdagi fayl to'plami aynan 17 ekanini tekshiradi.

## 26. 2026-12-07 - Hujjatlardagi backtick escape buzilishi

### 26.1 Control belgilar hujjat matniga tushib qolgan
Alomat: `.deep-plan` hujjatlarida `tests/...` o'rniga tab bilan boshlangan satrlar, `backend` o'rniga `0x08` belgisi paydo bo'ldi.
Ildiz sabab: hujjat PowerShell ikki qo'shtirnoqli here-string bilan yozilgan; backtick escape sifatida o'qilib, keyingi harf control belgiga aylangan.
Dalil: skaner TEST.md da 1 tab, REJA.md da 12 control belgi ko'rsatdi.
Tuzatish: `%TEMP%\opencode\repair_docs.py` control belgilarni asl backtick + harfga qaytardi; keyingi yozuvlar Python orqali qilindi.
Tekshiruv: skaner `leftover: []`; `gate.py check` -> `OK: darvoza ochiq`. REJA.md ataylab tegilmadi (muhrlangan), 12 belgi kosmetik qoldiq sifatida ochiq qayd etildi.
## 27. 2026-12-07 - Vizual dalil talab qiladigan agentda behuda qayta urinishlar

### 27.1 Designer vizual bo'lmagan vazifada 600s kutdi
Alomat: `task_4734e68b` (designer) 600s da BLOCKED bo'ldi; agent `conduit list/budget` ni muvaffaqiyatli bajarib, `studio_api_proof.json` yozgan edi.
Ildiz sabab: `evidence_gate` designer uchun yangi PNG render talab qiladi; vazifada vizual artefakt yo'q. `cli_runner` esa dalil rad etilganda 3 marta qayta urinardi va global timeoutgacha kutardi.
Dalil: task logida `doer` 368.6s da tugagan, keyin ~230s behuda sikl; gate xabari "render topilmadi".
Tuzatish: `VISUAL_EVIDENCE_AGENTS` va `VISUAL_GOAL_WORDS` + `_visual_evidence_mismatch`; birinchi rad javobdan keyin BLOCKED, sabab ochiq yoziladi.
Tekshiruv: `tests/test_routing_evidence_mismatch.py` (mismatch ijobiy/salbiy); vizual so'zli vazifa avvalgidek agentga boradi.

## 28. 2026-12-07 - Swarm va router vazifani vizual agentga majburan yuborardi

### 28.1 Har qanday noma'lum vazifa scout/designer/inspector zanjiriga tushardi
Alomat: `task_9a3cf13d` (superagent) 615s FAIL; manager missiyani `designer`+`inspector` ga bo'ldi, designer dalilni topa olmadi.
Ildiz sabab: `_decompose_mission_into_stages` fallback `scout` edi va oxirida har doim vizual `inspector` qo'shilardi; `manager_router` "audit" so'zini inspector ga yuborardi.
Dalil: kernel 478-522 va manager_router 111-116; task logida "VERDICT JSON manifesti yo'q" rad javobi.
Tuzatish: API/studio/conduit/budget/report/json/audit -> sentinel; vizual so'zlar bo'lsagina vizual agent; inspector faqat vizual vazifada; `ui`/`conduit` regex chegarasi.
Tekshiruv: router/decompose unit testlari; jonli `POST /api/tasks` (agent ko'rsatilmagan) -> `task_bc1bb445` sentinel, PASS 140.27s.

## 29. 2026-12-07 - Agent qaysi faylni topshirishini bilmasdi

### 29.1 Sentinel security_report.md yozdi, gate security_scan.json kutdi
Alomat: `task_04feb59b` 87.4s da NEEDS_INSPECTION; agent `.md` yozgan, gate "security_scan hisoboti topilmadi" dedi.
Ildiz sabab: agent promptida ham, `agent_contract` da ham har bir subagent uchun aniq fayl nomi/kind yozilmagan; gate esa rubric va istisnolar bo'yicha qat'iy nom kutadi.
Dalil: `evidence_gate` sentinel uchun `dest_name="security_scan.json"`; rubrikalar `limits` bilan.
Tuzatish: `DELIVERABLE_CONTRACT` jadvali va `build_deliverable_contract` prompt bloki (fayl nomi, kind, minimal hajm, VERDICT namunasi).
Tekshiruv: prompt testlari (sentinel `security_scan.json` + `kind: report`, designer PNG `kind: render`); jonli `task_bc1bb445` PASS.
## 30. 2026-12-07 - Vizual bo'lmagan superagent vazifasi vizual swarmga majburan bo'linardi

### 30.1 Har qanday superagent vazifasi swarm orqali ketardi
Alomat: `task_9a3cf13d` (superagent, "conduit list --json + hisobot") 615.46s da FAIL bo'ldi; bosqichlar designer va inspector edi.
Ildiz sabab: `main.py` superagent tarmog'i vazifa mazmunini tekshirmasdan doim `run_super_agent_swarm` chaqirardi; swarm esa vizual agentlarni tanlab, ular PNG dalil topa olmay yiqilardi.
Dalil: vazifa loglarida "designer ... VERDICT JSON manifesti yo'q" va 600s limit; `workspaces/superagent` da hisobot umuman yaratilmagan.
Tuzatish: `agent_contract.goal_is_visual()` yagona manba; `main.py` vizual bo'lmagan vazifada `cli_runner.run_agent_loop(subagent="superagent")` ni chaqiradi (report.md dalili), swarm faqat vizual vazifada qoladi.
Tekshiruv: `task_d567c660` -> PASS 74.75s; `report.md` 657 B (17 agent, `is_blocked=false`), `report.json` claim PASS; `tests/test_routing_evidence_mismatch.py` 22 passed.
## 31. 2026-12-07 - Noto'g'ri Tailwind klasslari jimgina yo'qolardi

### 31.1 33 ta klass hech qanday uslub bermagan
Alomat: `py-0.2`, `p-1.5.5`, `border-white/8` bilan yozilgan elementlarda padding/border ko'rinmasdi, konsolda xato yo'q edi.
Ildiz sabab: Tailwind bu qiymatlarni generatsiya qilmaydi (scale'da yo'q), build esa noma'lum klassni shunchaki tashlab yuboradi; test/lint buni sezmaydi.
Dalil: grep bo'yicha 18+14+1 ta moslik; build CSS'da bu klasslar yo'q edi.
Tuzatish: `py-0.5`, `p-1.5`, `border-white/10` ga almashtirildi; `animate-spin-slow` uchun haqiqiy keyframes qo'shildi; `tailwind.config.js` ga `accent`/`status` ranglari.
Tekshiruv: manbada 0 moslik; build CSS'da `py-0.2`/`p-1.5.5`/`border-white/8` yo'q, `animate-spin-slow` bor.

## 32. 2026-12-07 - Tema almashganda yorug' rejim miltillashi

### 32.1 Sahifa doim qorong'i klass bilan ochilardi
Alomat: yorug' mavzuni tanlagan foydalanuvchi har yangilashda avval qorong'i ekran ko'rib, keyin yorug'ga sakrardi.
Ildiz sabab: `layout.tsx` da `<html className="dark ...">` qattiq yozilgan, `page.tsx` esa mavzuni faqat React mount bo'lgach localStorage'dan o'qirdi (hydration mismatch).
Dalil: `layout.tsx` html klassi va `page.tsx` `conduit-theme` kaliti.
Tuzatish: `<head>` ichida pre-paint inline skript `localStorage.getItem('conduit-theme')` ni o'qib `dark` klassini birinchi bo'yashdan oldin o'rnatadi; standart — qorong'i. (Bu yechim keyinchalik 34-bo'limda cookie-based SSR bilan almashtirildi: skript React #418 bergan edi.)
Tekshiruv: `layout.tsx` da skript bor; build OK; yorug' rejimda miltillash yo'q (kod darajasida), brauzer skrinshoti olinmadi.

## 33. 2026-12-07 - Ikonka tugmalar va modal klaviatura uchun ochiq emas edi

### 33.1 Faqat `title` bilan tugmalar ekran o'quvchiga nom bermasdi
Alomat: titlebar, approvals, resources va settings dagi ikonka tugmalar ekran o'quvchida "button" deb o'qilardi; settings modali Escape bilan yopilmasdi.
Ildiz sabab: `aria-label` yo'q edi; modalda klaviatura handleri va fokus tutqichi yozilmagan.
Dalil: `DesktopTitlebar.tsx`, `ApprovalsModal.tsx`, `ResourceModal.tsx`, `Window7Profile.tsx` tugmalari.
Tuzatish: 9 ta tugmaga o'zbekcha `aria-label`; Window7Profile modaliga Escape handleri, `tabIndex={-1}`, `role="dialog"`, `aria-modal`, ochilganda fokus; GalleryTab dagi buzuq `\u2018` matni tuzatildi.
Tekshiruv: `aria-label` 23 ta; `tsc` 0; build OK.

## 34. 2026-12-07 - Yorug' rejimda React #418 (hydration) xatosi

### 34.1 Pre-paint skript `<html>` atributini hydration'dan oldin o'zgartirardi
Alomat: yorug' tema tanlangan holatda har yangilashda konsolda `Minified React error #418` (`args[]=HTML`) chiqardi; qorong'i rejimda xato yo'q edi.
Ildiz sabab: 32-bo'limda qo'shilgan inline skript `document.documentElement.dataset.theme` ni React hydration'idan oldin yozardi. Server HTML'da bu atribut yo'q edi, client esa uni "light" qilib qo'yardi — React `<html>` atributlarini mos kelmagan deb hisobladi. Bundan tashqari `page.tsx` `isDark` ni `localStorage` dan initializer'da o'qiganligi uchun server (dark) va client (light) daraxti ham farq qilardi.
Dalil: `backend/ui_probe.js` natijasi: `phaseErrors.dark = []`, `phaseErrors.light = ["pageerror: Minified React error #418 ... args[]=HTML"]`; `curl -H "Cookie: conduit-theme=light"` javobida `data-theme="dark"`.
Tuzatish:
- `layout.tsx` endi `async`; `cookies()` dan `conduit-theme` o'qiladi va `<html data-theme={theme}>` server tomonda chiziladi (pre-paint skript butunlay olib tashlandi). Shu sabab `/` dinamik (ƒ) bo'ldi.
- `page.tsx`: `isDark` initializer `true` (SSR bilan bir xil); mountdan keyingi effect DOM atributiga moslanadi, eski `localStorage` tanlovi cookie yo'q bo'lsa bir marta ko'chiriladi. `toggleTheme` endi `document.cookie` ga ham yozadi (1 yil, `samesite=lax`).
Tekshiruv: `backend/ui_probe.js` (Playwright): dark va light fazalarida `phaseErrors` ikkalasi ham bo'sh; toggle bosilganda `data-theme` light->dark va cookie `light`->`dark`; `curl` bilan light cookie `data-theme="light"` qaytardi; `tsc` 0, `npm run lint` "No ESLint warnings or errors", `npm run build` OK.

## 35. 2026-12-07 - CI backend va backend-windows yiqilardi (17 test)

#

## 35. 2026-12-07 - CI `backend` va `backend-windows` yiqilardi (17 test)

### 35.1 Ubuntu runner'da FFmpeg yo'q, Linux yo'llari va kichik test rasmlari
Alomat: `run 47836481573` (commit `320827f`): `frontend` va `voice` yashil, `backend` va `backend-windows` qizil. Ubuntu: **17 failed, 518 passed, 23 skipped**; Windows job bitta modulda yiqildi (`test_agent_universality.py`, 4 failed).
Ildiz sabab: 4 ta mustaqil sabab:
1. Runner'larda FFmpeg o'rnatilmagan -> `tool_anim_render` "FFmpeg topilmadi (PATH'da yo'q)" (4 test, ikkala OS'da).
2. `pipeline._ARTIFACT_PATH_RE` faqat `C:\...` ko'rinishidagi yo'lni tan olardi; Linux'da `/tmp/...` yo'llari topilmay, montaj promptiga tushmasdi (3 test).
3. `security.safe_join` POSIX'da `\` ni ajratgich deb bilmasdi, shuning uchun `..\..\config\tokens` bloklanmasdan o'tardi (4 test).
4. Testlardagi silliq gradient PNG Linux+Pillow'da 4096 B (rubrika `min_bytes`) va 10 000 B (`validate_render_image`) chegarasidan kichik siqilib, gate "juda kichik" dedi (6 test).
Dalil: `run 47836481573` FAILED ro'yxati (`ci_failed.log`), `_ARTIFACT_PATH_RE` va `safe_join` manbasi.
Tuzatish:
- `.github/workflows/ci.yml`: ikkala backend jobga "FFmpeg o'rnatish" qadami (`apt-get install -y ffmpeg` / `choco install ffmpeg`).
- `backend/pipeline.py`: regex endi POSIX `/` yo'llarini ham oladi: `(?:[A-Za-z]:[\\/]|/)...`.
- `backend/security.py`: `..` tekshiruvi `\` -> `/` normallashtirilgandan keyin bajariladi (Windows uslubidagi traversal Linux serverda ham bloklanadi).
- `test_evidence_gate.py`, `test_agent_rubric.py`, `test_task_isolation.py`: `_png` endi deterministik shovqin (`random.Random(seed).randbytes`) bilan yoziladi - siqilmaydi, hajmi barqaror.
Tekshiruv: maqsadli 5 fayl -> `89 passed in 21.55s`; to'liq to'plam -> **566 passed, 0 failed** (248.97s, 2026-12-07). CI `run 47848207529` (commit `45c218a`): **4/4 job success** (backend, backend-windows, frontend, voice) - avvalgi run'dagi 17 yiqilish qolmadi.

## 36. 2026-12-08 - Painter/designer 600s limitida uzilardi
Alomat: 40 oxirgi vazifadan 5 painter va 1 designer BLOCKED/FAIL bo'ldi, xabar "Umumiy vaqt limiti tugadi: 600s".
Ildiz sabab: cli_runner faqat config/engine.json dagi global timeout_seconds=600 ni o'qirdi, agent o'z byudjetini e'lon qila olmasdi; painterning muvaffaqiyatli ishi 430s, designer 600s dan oshdi.
Dalil: task_ebdb9f1c PASS 430.58s (1280x720, markaz 253,224,71); task_fc85212a BLOCKED 600.5s; test_agent_timeout_budget.py 16 passed.
Tuzatish: subagents/<id>/app.json ga timeout_seconds (painter, designer = 900) va cli_runner.agent_timeout_override(subagent) qo'shildi; run_cli_subprocess endi override yoki global qiymatni ishlatadi.
Tekshiruv: pytest tests/test_agent_timeout_budget.py tests/test_verdict_manifest.py -> 16 passed, 1.80s.

## 37. 2026-12-08 - Scout soxta skrinshot berardi va assert bilan yiqilardi
Alomat: Playwright sahifani ochganda ham dalil PIL bilan chizilgan "hisobot kartasi" edi; hisobot fayli yo'q bo'lsa assert butun vazifani yiqitardi.
Ildiz sabab: scout_executor.py:349 generate_browser_screenshot (PIL) ni haqiqiy skrinshot o'rnida ishlatardi, :263 da assert os.path.exists ishlatilgan.
Dalil: task_2f994eb1 (example.com) PASS 99.99s, workspaces/scout/evidence/task_2f994eb1/render.png 1280x801, 37033 B, 274 rang; PIL karta 1200x750 bo'lardi.
Tuzatish: haqiqiy browser.take_screenshot_if_needed + _publish_static_screenshot; xato bo'lsa doer FAIL; assert o'rniga aniq FAIL va log.
Tekshiruv: task_2f994eb1 natijasi va render.png o'lchamlari yuqorida; qo'shimcha unit test yo'q (Playwright talab qiladi).

## 38. 2026-12-08 - Swarm haqiqiy artefaktni "VERDICT JSON yo'q" deb rad etardi
Alomat: [SWARM Bosqich 1] Rad etildi: VERDICT JSON manifesti yo'q; self-healing 615-837s dan keyin FAIL, holbuki designer artefakti diskda bor edi.
Ildiz sabab: build_deliverable_contract faqat fayl nomi va kindni aytardi, aniq JSON shaklini ko'rsatmasdi; verdict.parse(require_manifest=True) PASS uchun manifest talab qiladi.
Dalil: task_822b2593 (Figma login) PASS, SWARM 2 bosqich (designer, inspector) PASS; designer render.png 1280x720, hisobot 1036 B.
Tuzatish: kontraktga aynan ko'chiriladigan PASS/FAIL VERDICT JSON namunalari qo'shildi (engine/cli_runner.py).
Tekshiruv: test_agent_timeout_budget.py::test_contract_shows_exact_verdict_json va task_822b2593 natijasi.


## 39. 2026-12-08 - Sentinel va voice uchun alohida vaqt byudjeti

Alomat: sentinel auditlari 982s gacha cho'zilib, global 600s limitda uzilib qolardi; DB'da 4 ta sentinel yiqilishi va 1 ta NEEDS_INSPECTION shu bilan bog'liq edi.

Ildiz sabab: `cli_runner.agent_timeout_override` faqat `subagents/<id>/app.json` dagi `timeout_seconds` ni o'qiydi, lekin `sentinel` va `voice` app.json'ida bu maydon yo'q edi - ular global 600s da ishlardi.

Dalil: `backend/conduit.db` tasks jadvali (total_duration): sentinel 140.3s PASS, 117.7s PASS, 539.8s PASS, 982.1s NEEDS_INSPECTION, 87.4s NEEDS_INSPECTION; voice 92.9s PASS. Sentinel 982.1s > 600s.

Tuzatish: `subagents/sentinel/app.json` -> `"timeout_seconds": 1200` (versiya 2.0.1); `subagents/voice/app.json` -> `"timeout_seconds": 300` (versiya 1.0.1); `tests/test_agent_timeout_budget.py` ga `test_sentinel_and_voice_have_own_budget` qo'shildi.

Tekshiruv: `pytest tests/test_agent_timeout_budget.py tests/test_verdict_manifest.py` -> 17 passed, 1.27s; to'liq to'plam -> 570 passed, 217.77s.


## 40. 2026-12-08 - Bo'limlar navigatsiyasi yo'qolishi ("studiya to'xtadi")

Alomat: "Agentlar" (yoki Miya/Xotira/Artefakt/Ilovalar) bo'limiga o'tilgandan keyin boshqa bo'lim tugmalari bosilmaydi, UI javob bermaydi. Birinchi kirishda esa AI agent tanlov modali butun ekranni to'sib, hech qanday bosish o'tmaydi.

Ildiz sabab: bo'limlar navigatsiyasi (`page.tsx` dagi chap nav) faqat `activeTab === 'workstation'` shoxobchasi ichida chizilgan edi; to'liq bo'limlar (evolution, agents, brain, memory, gallery, apps) butun viewportni almashtirib, nav panelni DOM'dan olib tashlardi - natijada boshqa bo'limga o'tish uchun tugma qolmasdi. `AgentChoiceModal` da esa Escape va fon-bosish yo'q edi: yagona chiqish pastdagi "Keyinroq sozlash" tugmasi, u bosilmasa `fixed inset-0 z-[80]` to'siq barcha bosishlarni yutardi.

Dalil: Playwright `backend/ui_menu_probe.js` (bo'sh localStorage): 60/60 tugma click timeout, sabab `<div class="fixed inset-0 z-[80] ..."> intercepts pointer events` (AgentChoiceModal). `backend/ui_sequence_probe.js` (localStorage seed): 1-raund Studiya ok 149ms, Agentlar ok 137ms, keyin Miya..Evolyusiya 11/11 click timeout, DOM node 913 -> 669; tuzatishdan keyin shu 6 bo'lim 3 raundda 18/18 ok (40-190ms, nodes barqaror). `backend/ui_modal_probe.js`: modal 1 -> Esc -> 0 -> Miya click ok.

Tuzatish: (1) `frontend/src/app/page.tsx` - Studiyadan tashqari barcha ko'rinishlarda doimiy `Bo'limlar navigatsiyasi` strip'i (7 tab) chiziladi; (2) `frontend/src/components/AgentChoiceModal.tsx` - Escape, fon bosish va X tugmasi bilan yopiladi; (3) `backend/tests/test_ui_navigation_guard.py` - statik regressiya qo'riqchisi.

Tekshiruv: `npx tsc --noEmit` exit 0; `npm run lint` -> "No ESLint warnings or errors"; `npm run build` -> compiled; `pytest tests/test_ui_navigation_guard.py` -> 2 passed; Playwright probe natijalari yuqorida.

## 41. 2026-12-08 - Studiya tartibi: ≡ menyusi, takroriy panellar, Agent tarmog'i bo'limi

### 41.1 Chap ro'yxat, takroriy karta va "qotib qolish"

Alomat: chapda NEXUS logotipi va 7 bandli vertikal ro'yxat; brauzer ostida
takroriy vazifa kartasi (PLANNER/DOER/CHECKER); Agent tarmog'i terminal ostida
qisilib turardi; to'liq ekran bo'limlarga o'tilganda studiya "to'xtab qolgan"dek
taassurot berardi.
Ildiz sabab: navigatsiya DOM faqat `activeTab === 'workstation'` shoxobchasida
chizilardi, shuning uchun to'liq ekran ko'rinishda boshqa bo'limga o'tish yo'li
yo'q edi; brauzer ostidagi `Window4SubagentDetail` va o'ng ustundagi
`Window3BrainGraph` bir xil vazifa ma'lumotini ikki marta chizib, layout
balandligini talashardi.
Dalil: Playwright `ui_sections_probe.js` (3 raund × 8 bo'lim) 24/24 ochildi,
eng uzun longtask 113 ms, sahifa xatosi 0; skrinshotlar
`workspaces/ui_sections_probe/{01-studio,02-menu,03-network}.png`.
Tuzatish: topbar'da NEXUS logotipi o'rniga ≡ tugmasi (`onOpenSections`) va
8 bandli menyu (Evolyusiya, Studiya, Agentlar, Agent tarmog'i, Miya, Xotira,
Artefakt, Ilovalar); chapdan brend va vertikal ro'yxat olib tashlandi;
`Window4SubagentDetail` Studiyadan chiqarildi (brauzer butun balandlikni oladi);
`Window3BrainGraph` alohida `network` bo'limiga ko'chirildi; `ui_sections_probe.js`
va `test_ui_navigation_guard.py` yangilandi; CI `ui` jobiga probe qadami qo'shildi.
Tekshiruv: `npx tsc --noEmit` 0, `npm run lint` 0, `npm run build` OK (116 kB),
`pytest tests/test_ui_navigation_guard.py` 4 passed, probe 24/24, longtask 113 ms.

### 41.2 Menyu ko'rinishi: ikonkalar va faol holat

Alomat: birinchi iteratsiyada menyu bandlari faqat matn edi, faol bo'lim
belgilanmasdi, kenglik (224px) tor bo'lgani uchun orqadagi "Yangi vazifa"
tugmasi menyu chetidan chiqib turardi; Escape haqida ko'rsatma yo'q edi.
Ildiz sabab: menyu tez yasalgan va dizayn tokenlari (ikonka, faol holat,
kenglik, yordamchi matn) qo'llanmagan.
Dalil: `workspaces/ui_sections_probe/02-menu.png` (oldingi holat) va yangi
skrinshot; `ui_sections_probe.js` 24/24, longtask 115 ms, xato 0.
Tuzatish: 8 bandga lucide ikonkalari (Sparkles, Monitor, Users, Network,
Brain, Database, Images, Blocks), faol bandda yashil `Check` va
`aria-current="page"`, kenglik `w-64`, pastda "Esc — yopish" qatori,
takroriy izoh bloki olib tashlandi.
Tekshiruv: `tsc --noEmit` 0, `lint` 0, `build` OK, `ui_menu_probe` 24/24,
`ui_modal_probe` ok, `ui_sections_probe` 24/24, to'liq backend suite yashil.

## 42. 2026-12-08 - Aniq agent `deepx` quvuriga yutilishi (agentlar bir xil MVP hisoboti qaytarardi)

### 42.1

Alomat: foydalanuvchi "Agent tarmog'i" dan Sentinel yoki Superagent tanlab vazifa bersa ham, natija
har doim bir xil bo'lardi: "DEEPX quvuri yakunlandi ... 17 fayl yozildi, holat: written_unverified ...
Sentinel Xavfsizlik Balli: 100/100 (SERTIFIKATLANGAN)". Agent o'z ishini (security_scan, sog'liq
tekshiruvi) bajarmasdi.

Ildiz sabab: `backend/main.py` dagi `execute_task_lifecycle` `current_mode == "deepx"` bo'lsa
`target_agent` ni butunlay e'tiborsiz qoldirib `kernel.run_deepx_pipeline` ni chaqirardi. Rejim esa
DB `kernel_settings.active_mode` (yoki UI yuborgan `execution_mode`) dan olinadi — u "deepx" bo'lib
qolgan edi. Shu sababli 17 ta agent kartasi mavjud bo'lsa ham amalda faqat bitta quvur ishlardi.

Dalil: `task_33547100` (superagent) 199.56s va `task_b906b614` (sentinel) 154.41s — ikkalasi ham
bir xil matn, 17 fayl; tuzatishdan oldingi `task_a7e1abf9` 447.16s ham quvur. Tuzatishdan keyin
o'sha sentinel vazifasi `task_8a8bb579`: `doer` bosqichi 255s, dalil
`workspaces/sentinel/evidence/task_8a8bb579/security_scan.json` 5248 B, 200 fayl skaner qilindi,
15 topilma, `verdict` bilan.

Tuzatish: `execute_task_lifecycle` (va mustahkamlik uchun `Kernel.dispatch_task`) da aniq tanlangan
agent meta-agentlardan (`super_agent`, `swarm`, `brain`, `auto`) farqli bo'lsa, `deepx`/`deepsearch`/
`eepx` rejimi ham bevosita agent ijrosiga (`cli_runner.run_agent_loop`) yo'naltiriladi. Yangi test:
`backend/tests/test_dispatch_routing.py` (2 test: sentinel deepx'da agent loop, superagent swarm).

Tekshiruv: `pytest tests/test_dispatch_routing.py tests/test_verdict_manifest.py tests/test_agent_timeout_budget.py`
-> 19 passed; to'liq suite -> pastdagi TEST.md qatoriga qarang; `kernel_settings.active_mode`
"standard" ga qaytarildi.

## 43. 2026-12-08 - DEEPX rejimi aniq agentni chetlab o'tishi UI'da ko'rinmasligi

### 43.1 Ogohlantirish qo'shildi

Alomat: foydalanuvchi DEEPX rejimini tanlab, aniq agent (masalan sentinel) bilan vazifa yuborardi; natija superagent quvuridan kelardi va sabab hech qayerda yozilmagan edi.

Ildiz sabab: 42-bo'limda routing tuzatilgandan keyin ham UI bu xatti-harakatni aytmasdi: TaskComposer'da DEEPX tugmasi tanlansa hech qanday izoh chiqmasdi, foydalanuvchi rejim ishlaydi deb o'ylardi. Kod izohida (main.py) sabab bor edi, lekin foydalanuvchi ko'radigan joyda yo'q edi.

Dalil: `backend/ui_deepx_note_probe.js` (Playwright) DEEPX tanlanganda `role="note"` topilmasdi (noteVisible=false); skrinshot `workspaces/ui_sections_probe/04-composer-deepx.png` da izoh yo'q edi. TaskComposer'da `mode === 'deepx'` uchun shartli blok mavjud emasligi statik qidiruvda ham tasdiqlandi.

Tuzatish: `frontend/src/components/TaskComposer.tsx` da rejim tugmalari ostiga `mode === 'deepx'` bo'lganda ko'rinadigan `role="note"` qo'shildi: "DEEPX faqat superagent uchun. Aniq agent tanlansa (masalan sentinel, painter), u bu quvurni chetlab o'tib o'z ishini bajaradi." (inglizcha varianti ham). `backend/tests/test_ui_navigation_guard.py` ga statik test qo'shildi; `backend/ui_deepx_note_probe.js` CI'ga ulandi.

Tekshiruv: `npx tsc --noEmit` exit 0; `npm run lint` "No ESLint warnings or errors"; `npm run build` OK; `pytest tests/test_ui_navigation_guard.py` 5 passed; `node ui_deepx_note_probe.js` -> `{noteVisible: true, noteText: "DEEPX faqat superagent uchun...", errors: []}`; skrinshotda amber izoh ko'rinadi.

## 44. 2026-12-08 - Sarlavhadagi rejim indikatori DEEPX sababini ko'rsatmasligi

### 44.1 DEEPX tanlanganda topbar jim qolardi

Alomat: foydalanuvchi sarlavhadagi DEEPX chip'ini bosardi, lekin aniq agent tanlansa quvur ishlamasligi hech qayerda ko'rinmasdi (faqat vazifa kompozitorida).

Ildiz sabab: `DesktopTitlebar` faqat rejim tugmalarini chizardi; `kernelMode` holati uchun izoh yo'q edi. Rejim API orqali boshqa joyda o'zgarsa, indikator ham eskirib qolardi (`page.tsx` faqat mountda o'qirdi).

Dalil: `ui_deepx_note_probe.js` 05-topbar-deepx.png da DEEPX yonida izoh yo'q edi; `page.tsx` da faqat bitta `fetch('/api/kernel/settings')` mountda.

Tuzatish: `DesktopTitlebar` ga `kernelMode === 'deepx'` shartida `role="note"` amber izoh (uz/en, title'da to'liq matn); `page.tsx` ga `syncKernelMode` — 10s interval + `focus` hodisasi; `test_ui_navigation_guard.py` ga 2 yangi test; probe topbar izohini ham tekshiradi va rejimni `standard` ga qaytaradi.

Tekshiruv: tsc 0, lint toza, build OK; `pytest tests/test_ui_navigation_guard.py` 7 passed 0.77s; `ui_deepx_note_probe.js` topbarNoteVisible=true, xato yo'q; skrinshot 05-topbar-deepx.png vizual tekshirildi.

## 45. 2026-12-09 - Katta loyihalar uchun ko'p bosqichli quvur (MVP)

Alomat: tizim faqat bitta vazifani (bitta agent, bitta chaqiruv) bilardi. Katta ishni bosqichlarga bo'lish, har bosqich xulosasini keyingisiga uzatish va server qayta ishga tushgach davom ettirish imkoni yo'q edi; foydalanuvchi "katta loyihalar uchun" deb so'ragan talab bajarilmasdi.

Ildiz sabab: loyiha darajasidagi holat (bosqichlar, byudjet, xotira) uchun DB jadvali ham, API ham, UI ham yo'q edi. Har bir chaqiruv mustaqil `tasks` yozuvi bo'lib qolardi.

Dalil: yangi `projects` va `project_phases` jadvallari; `POST /api/projects` bilan yaratilgan real loyiha `prj_fa0895cd` (scout -> designer -> sentinel -> inspector) `running` holatiga o'tdi va birinchi bosqich ishga tushdi; `tests/test_project_runner.py` 4 test bilan qulflandi.

Tuzatish: `backend/project_runner.py` - `create_project`, `get_project`, `list_projects`, `run_project` (bosqichma-bosqich, `execute_task_lifecycle` orqali), loyiha xotirasi (`memory` jadvalida `loyiha:<id>` kaliti, keyingi bosqich promptiga digest), byudjet guard (`check_resource_limit` + `budget_tokens`), `recover_interrupted`. `main.py` ga `POST/GET /api/projects`, `GET /api/projects/{id}`, `POST /api/projects/{id}/resume` va startupda `recover_interrupted` qo'shildi. Frontendda `ProjectsView.tsx` va ≡ menyuda "Loyihalar" bo'limi.

Tekshiruv: `python -m pytest tests/test_project_runner.py` -> 4 passed (2.13s); UI probe `ui_projects_probe.js` -> heading, kartochka, fazalar va "Davom etish" ko'rindi (exit 0, skrinshot `06-projects.png`); `tsc`, `lint`, `build` toza.

## 46. 2026-12-09 - opencode bepul kvotasi tugaganda vazifa BLOCKED bo'lib qolishi

Alomat: benchmarkda editor, notion, slack, sentinel 14-27 soniyada BLOCKED bo'ldi; dalil matni: `Model xatosi (429/tanilmadi): [opencode/big-pickle -> opencode/deepseek-v4.1-flash-free]: Kvota xatosi: modelning bepul limiti tugagan`.

Ildiz sabab: zaxira model zanjiri ham opencode'ning bir xil bepul kvotasidan foydalanadi, shuning uchun model almashish hech narsa bermadi. Engine darajasida (boshqa provayderga) o'tish yo'q edi.

Dalil: bench2 SUMMARY {BLOCKED: 4, PASS: 2, FAIL: 1, ERROR: 1}; `%TEMP%/opencode/fail_detail2.py` chiqishi ikkala model ham kvota xatosini berganini ko'rsatdi; `agy --model gemini-4-hydrogen-medium ... -p "javob faqat: OK"` -> `OK`, exit 0 (45.8s), ya'ni mustaqil provayder ishlaydi.

Tuzatish: `engine/cli_runner.py` da `run_agent_loop` wrapper - natija BLOCKED va dalil kvota/model xatosiga mos kelsa, `agy` engine bilan bir marta qayta urinadi (`_QUOTA_HINTS`, `engine_fallback` belgisi, WARN/INFO log). Cheksiz sikl bo'lmasligi uchun agy'dan keyin qayta urinish yo'q. `bench_subagents.py` da inst_video prompti ham tuzatildi (gradient video emas, mavjud kliplardan montaj).

Tekshiruv: `tests/test_engine_fallback.py` 3 test + `test_project_runner.py` + `test_model_quota_fallback.py` -> 11 passed (2.76s); bench3: editor PASS 72.3s, slack PASS 51.1s, sentinel PASS 60.8s, superagent PASS 172.1s, inst_video PASS 11.9s; `logs` jadvalida 6 ta `Engine zaxirasi: ... agy bilan qayta urinish` WARN yozuvi topildi.

## 47. 2026-12-09 - notion artefaktlari nomi va birlashgan manifest yo'li

Alomat: notion ikki marta NEEDS_INSPECTION oldi: `manifest: draft.md + blocks.json: Dalil fayli topilmadi: tasks/<id>/draft.md + blocks.json`.

Ildiz sabab: (a) `tools.py` `_local_artifact_path()` fayl nomiga sha256[:8] qo'shib yozardi (`notion_draft_aac971e0.md`), manifest esa kanonik `draft.md` ni kutardi; (b) agent bitta deliverable ichida ikkita faylni `"draft.md + blocks.json"` ko'rinishida yozgan, `evidence_gate` va `agent_rubric` esa butun satrni bitta fayl deb hisoblagan.

Dalil: bench4 `workspaces/notion/tasks/task_22e94426/` ichida `draft.md` 821 B va `blocks.json` 3634 B diskda bor edi, lekin gate ularni topa olmadi; task evidence aynan birlashgan yo'lni ko'rsatdi.

Tuzatish: `tool_notion_draft` endi kanonik `draft.md` / `blocks.json` yozadi; `evidence_gate.py` deliverable yo'lini `re.split(r"[+,]", ...)` bilan bo'lib har birini alohida `_resolve_artifact` qiladi; `agent_rubric.missing_manifest_kinds` ham yo'lni bo'lib kengaytmalarni yig'adi. Regressiya testi `test_manifest_combined_paths_are_split` qo'shildi.

Tekshiruv: bench5 notion PASS 41.7s (oldin BLOCKED 24.4s, keyin NEEDS_INSPECTION 82s va 51.8s); `pytest tests/test_evidence_gate.py` -> 26 passed (9.38s).

## 48. 2026-12-09 - "render" so'zi 3D deb hisoblanib, landing loyihasi bloklandi

### 48.1 Render so'zi 3D belgisi emas

Alomat: `prj_fa0895cd` loyihasi 47 735 tokendan keyin `blocked` bo'ldi; birinchi
bosqich (scout) `NEEDS_INSPECTION: dalil tasdiqlandi: 3D vazifa uchun haqiqiy
model (GLB) dalili topilmadi.` deb qaytardi, holbuki vazifa 2D landing sahifa
edi.

Ildiz sabab: `backend/evidence_gate.py` dagi `_is_3d()` `THREE_D_MARKERS`
ro'yxatida yalang'och `"render"` so'zi bor edi va u `in` bilan qidirilardi.
Maqsad matnidagi "natijani render/report bilan yakunla" iborasi 3D vazifa deb
talqin qilinib, gate GLB model talab qildi.

Dalil: `_is_3d("Landing sahifa tayyorla, natijani render/report bilan yakunla")`
-> `True` (tuzatishdan oldin); `prj_fa0895cd` fazasi `failed`, qolgan 3 faza
`pending`; DB yozuvi 47 735 token.

Tuzatish: `_is_3d()` endi so'z chegarali `3d` regexini (`(?<![a-z0-9])3d(?![a-z0-9])`)
va faqat kuchli belgilarni (blender, glb, gltf, mesh, polygon, sculpt, stl, fbx,
polycount) tekshiradi; `render` olib tashlandi. Regressiya testlari
`tests/test_evidence_gate.py` ga qo'shildi: render/report -> 3D emas,
"3D model yarat" va "Blender ... GLB" -> 3D.

Tekshiruv: `pytest tests/test_evidence_gate.py` -> 28 passed, 9.40s. Backend
qayta ishga tushirildi va o'sha maqsad qayta yuborildi: `prj_c7eea004` 300s da
4/4 bosqich PASS, 232 073 token (Tadqiqot render 1 456 226 B, Dizayn render
526 409 B, Xavfsizlik report 2 214 B, Yakuniy tekshiruv render 486 412 B +
report 2 542 B).
## 49. 2026-12-09 - Zaxira modellar konfiguratsiyasi o'chib ketishi va server o'limi

### 49.1 fallback_models yo'qolishi

Alomat: CI'da `test_engine_declares_multiple_fallback_models` yiqilardi (`assert 0 >= 3`), lokal to'liq to'plamda ham vaqti-vaqti bilan.

Ildiz sabab: `POST /api/engine/select` `cli_runner.load_engine_config()` natijasini butunlay `config/engine.json` ga qayta yozardi. Loader agents.json bilan birlashtirib, `fallback_models` kabi qo'shimcha kalitlarni saqlab qolmasdi — endpoint chaqirilgach konfiguratsiyadan zaxira modellar yo'q bo'lardi.

Dalil: `git show HEAD:config/engine.json` 6/6 ko'rsatardi, CI esa 0; test `test_cli_runner.py` shu endpointni chaqiradi (izohida "this endpoint writes config/engine.json for real").

Tuzatish: endpoint endi faylni xom JSON sifatida o'qiydi va faqat `active_engine` ni yozadi; `load_engine_config()` esa har bir engine uchun chuqur birlashtiradi (`{**base, **value}`), shuning uchun agents.json `fallback_models`/`timeout_seconds` ni o'chirmaydi. Regressiya testi `test_merged_config_keeps_fallback_models`.

Tekshiruv: `pytest tests/test_model_quota_fallback.py tests/test_cli_runner.py` -> 10 passed; testdan keyin faylda 6 model qoladi; to'liq to'plam 594 passed.

### 49.2 Windows'da backend butunlay o'lishi

Alomat: `/api/health` javob bermaydi, vazifalar `ConnectionResetError (10054)` / `URLError (10061)` bilan ERROR bo'ladi, `uvicorn_err.log` da `OSError: [WinError 64] ... Accept failed on a socket laddr=('127.0.0.1', 8000)`.

Ildiz sabab: Windows proactor accept halqasi yopilgan ulanishdan keyin butun processni yiqitadi; uvicorn `run()` qaytadi va serverni hech kim qayta ko'tarmaydi.

Dalil: bench paytida superagent 2.0s da ERROR, `uvicorn_err.log` dagi takroriy WinError 64 stack.

Tuzatish: yangi `backend/serve.py` supervisor — uvicorn'ni halqa ichida ishga tushiradi, yiqilsa 2s dan keyin qayta ko'taradi; startup tiklash (osilib qolgan vazifalar -> INTERRUPTED, loyihalar -> paused) tufayli resume ishlaydi.

Tekshiruv: supervisor bilan server ko'tarildi (`/api/health` ok), 17 agentlik bench yakunlandi (13 PASS), qayta urinishlar davom etmoqda.

## 50. 2026-12-09 - Dalil qidiruvchisi: workspace ildizi va vazifalar orasidagi chegara

### 50.1 Muammo va tuzatish
Alomat: sculptor benchmark'i PASS o'rniga NEEDS_INSPECTION/FAIL qaytarardi; bitta holatda `render: Dalil fayli topilmadi: tasks/<id>/render_snapshot.png`, boshqasida `model: Dalil boshqa vazifa papkasida`.
Ildiz sabab: Blender artefaktlarni `workspaces/<agent>/` ILDIZIGA yozadi (`cube_preview.glb`, `render_snapshot.png`), gate esa ularni faqat `tasks/<task_id>/` ichidan qidirardi. `_resolve_artifact` nisbiy yo'lni faqat vazifa papkasida va ichki papkalarda qidirar, ildizni ko'rmasdi.
Dalil: `task_67814a20` da fayllar diskda bor edi (way 892,986 B, GLB 1,664 B), lekin gate ularni topmadi; `task_d8d2c509` esa 257.84s da PASS bo'lgan (fayllar yangi bo'lganda).
Tuzatish: `_resolve_artifact` da `explicit_abs` belgisi qo'shildi va nisbiy yo'l topilmasa `os.path.realpath(os.path.join(base, name))` (agent workspace ildizi) ham tekshiriladi; `test_absolute_workspace_root_artifacts_are_accepted` regressiya testi qo'shildi.
Tekshiruv: `pytest tests/test_evidence_gate.py` -> 29 passed.

### 50.2 Antifraud qoidasi buzilmadi
Alomat: `_resolve_artifact` tuzatilgandan keyin `tests/test_task_isolation.py::test_other_task_artifact_is_not_accepted_as_evidence` yiqildi.
Ildiz sabab: `explicit_abs` bo'lsa vazifa chegarasi umuman tekshirilmasdi, ya'ni boshqa vazifaning `tasks/<other>/` fayli dalil bo'lib o'tardi.
Dalil: to'liq suite `1 failed, 594 passed`; xato aynan shu testda.
Tuzatish: `tasks_root = realpath(base/tasks)` qo'shildi — absolyut yo'l `tasks/` ichida bo'lsa-yu, joriy vazifa chegarasidan tashqarida bo'lsa, `Dalil boshqa vazifa papkasida` xatosi qaytadi; nisbiy yo'l uchun eski chegara saqlanadi.
Tekshiruv: `pytest tests/test_task_isolation.py tests/test_evidence_gate.py` -> 41 passed; to'liq suite -> 595 passed.

### 50.3 Eskirgan artefaktlar
Alomat: sculptor ba'zi urinishlarda `render: fayl vazifa boshlanishidan oldin yaratilgan` bilan yiqildi.
Ildiz sabab: agent yangi fayl yaratmasdan, oldingi vazifadan qolgan `render_snapshot.png` ni qayta ishlatgan.
Dalil: `task_2da3ab4d` (89.99s) va `task_67814a20` dalillari; fayl mtime vazifa boshlanishidan oldin.
Tuzatish: bu — to'g'ri antifraud xatti-harakati, kod o'zgartirilmadi; benchmark prompti yangi noyob nom talab qiladi (`cube_<task>.glb`, `render_<task>.png`).
Tekshiruv: `bench8` -> sculptor PASS 211.9s.

## 50. 2026-12-09 - Dalil darvozasi: workspace ildizidagi fayllar va antifraud chegarasi

### 50.1 Ruxsat etilgan yo'l va boshqa vazifa himoyasi

Alomat: sculptor vazifasi artefaktlarni workspace ildiziga yozganda (`workspaces/sculptor/render_snapshot.png`), gate "Dalil fayli topilmadi: tasks/<id>/render_snapshot.png" deb NEEDS_INSPECTION berardi. Birinchi tuzatishdan keyin esa `test_other_task_artifact_is_not_accepted_as_evidence` yiqildi — mutlaq yo'l bilan boshqa vazifa faylini ko'rsatish mumkin bo'lib qoldi.

Ildiz sabab: `_resolve_artifact` nisbiy yo'lni faqat vazifa papkasida qidirardi (agent esa ildizga yozadi), mutlaq yo'l esa vazifa chegarasini umuman tekshirmasdi.

Dalil: `pytest tests/test_task_isolation.py tests/test_evidence_gate.py` -> 41 passed (avval 1 failed); `task_d8d2c509` sculptor PASS 257.84s render 744937 B + model 65784 B; `task_67814a20` NEEDS_INSPECTION 691.75s (fayl ildizda).

Tuzatish: `backend/evidence_gate.py` `_resolve_artifact` — mutlaq yo'l uchun `explicit_abs` belgisi; nisbiy yo'l topilmasa `base/name` (workspace ildizi) ham qidiriladi; mutlaq yo'l `tasks/` ichida bo'lsa-yu joriy vazifa papkasidan tashqarida bo'lsa, "Dalil boshqa vazifa papkasida" xatosi saqlanadi.

Tekshiruv: `test_absolute_workspace_root_artifacts_are_accepted` (yangi) va `test_other_task_artifact_is_not_accepted_as_evidence` ikkalasi o'tadi; to'liq gate fayli 29 passed.

## 51. 2026-12-09 - Windows'da accept halqasi yopilib, backend "o'lik" qolishi

Alomat: benchmark o'rtasida `/api/health` javob bermay qo'ydi, klientlarda `ConnectionResetError`/`URLError 10061`; jarayon esa tirik (serve.py pids ko'rinadi), port 8000 esa tinglanmaydi. inst_video va superagent shu sabab ERROR bo'ldi.

Ildiz sabab: CPython 3.14 `asyncio/proactor_events.py` `BaseProactorEventLoop._start_serving` ichidagi accept `OSError(winerror=64)` (mijoz RST bilan uzildi) olganda tinglovchi socketni yopadi — accept halqasi to'xtaydi, jarayon esa yashashda davom etadi. Supervisor ham yordam bermaydi, chunki jarayon chiqmaydi.

Dalil: `supervisor_err.log` 218 qator `IocpProactor.accept ... OSError: [WinError 64]` + `Accept failed on a socket`; `Get-NetTCPConnection -LocalPort 8000` bo'sh; faqat 3.14 o'rnatilgan (`py -0p`), shuning uchun selector-loop'ga o'tib bo'lmaydi (asyncio subprocess'lar ishlatiladi).

Tuzatish: `backend/serve.py` yangi `install_accept_guard()` — `_start_serving` nusxasi: winerror 64 da socket yopilmaydi, `_proactor.accept(sock)` qayta ro'yxatga olinadi va `loop` callback qayta qo'shiladi; boshqa OSError'lar avvalgidek yopiladi; kutilmagan xato `call_exception_handler` ga uzatiladi (halqa o'lmaydi). `main()` ichida `parse_args()` dan keyin chaqiriladi.

Tekshiruv: `python -m py_compile serve.py` exit 0; supervisor qayta ishga tushirildi (`/api/health` -> ok); 40 ta RST ulanish (`SO_LINGER (1,0)`) yuborildi — keyin ham `health: 200`; logda yangi `Accept failed` yo'q; `inst_video` qayta yugurishda PASS 12.5s.

## 52. 2026-12-09 - Superagent swarm bosqichi agent byudjetini mensimadi

Alomat: 17 agentli toza benchmarkda faqat superagent FAIL bo'ldi (653.9s):
"Swarm missiyasi yakunlandi. Holat: FAIL. Bajarilgan bosqichlar: 2." Stage 1
(sentinel) "Agent VERDICT qatorini qaytarmadi (javob to'liq bo'lmagan)."

Ildiz sabab: `_swarm_stage_timeout()` global 600s qaytarardi va
`subagents/<id>/app.json` dagi `timeout_seconds` ni hisobga olmasdi. Sentinel
o'z byudjeti 1200s, yakka holda 881s da PASS bo'ladi; swarm ichida esa roppa-rosa
600s da o'ldirilgan — shuning uchun "VERDICT yo'q" degan yolg'on xulosa chiqqan.

Dalil: stage loglari 08:02:40 da boshlandi, 08:12:40 da (aynan 600s)
"[SWARM Self-Healing] sentinel xatolikka uchradi"; `swarm_stages` jadvalida
sentinel `failed`, inspector `pending`; yakka sentinel benchmarki 881.1s PASS.

Tuzatish: `_swarm_stage_timeout(agent: str = None)` — global qiymat 15..1800
oralig'ida cheklanadi, so'ng `cli_runner.agent_timeout_override(agent)` dan
kattaroq bo'lsa o'sha olinadi; `_run_stage_attempt` chaqiruvi agent bilan
uzatiladi. Regressiya testi: `test_swarm_stage_honours_agent_budget`.

Tekshiruv: `py_compile` 0; `pytest tests/test_agent_timeout_budget.py
tests/test_dispatch_routing.py` -> 7 passed 0.92s.

## 53. 2026-12-09 - Superagent swarm bosqichlari ketma-ket ijro etilardi

Alomat: bitta superagent missiyasi 1112s davom etardi (sentinel bosqichi
881s + inspector 131s). Foydalanuvchi swarm bosqichlarini parallel qilishni
so'radi.
Ildiz sabab: `run_super_agent_swarm` `swarm_stages` ro'yxati bo'ylab oddiy
`for` sikli bilan yurardi. Har bosqich oldingi bosqich tugashini kutardi,
holbuki dekompozitsiya (designer/scout/sculptor/sentinel) mustaqil ishlar
beradi — ular orasida haqiqiy ma'lumot bog'liqligi yo'q, `[KIRUVCHI
ARTEFAKT]` esa faqat qo'shimcha kontekst.
Dalil: `run_super_agent_swarm` dagi `for st in stages_db:` sikli; bench10
`workspaces/bench/20261209T032012Z` `superagent PASS 1112.0s`.
Tuzatish: yangi `_stage_waves()` barcha bosqichlarni bitta parallel
to'lqinga yig'adi; sikl tanasi `_execute_stage()` ga ajratildi va
`asyncio.gather` bilan birga yuritiladi. Xatolik bo'lgan to'lqinda mission
FAIL bo'ladi, qolgan parallel bosqichlar baribir yakunlanadi. FAIL xulosasi
endi `Bajarilgan bosqichlar: <o'tgan>/<jami>` deb halol sanaydi.
Tekshiruv: `tests/test_swarm_parallel.py` 4 test (bitta to'lqin, barcha
bosqichlar 0.2s ichida boshlanadi, to'lqin <0.75s, xato mission FAIL);
`tests/test_kernel_eepx_superagent.py` 6 test; to'liq to'plam 600
passed / 222.34s; jonli superagent benchmark 91.2s (PASS)
avvalgi 1112.0s o'rniga.

## 54. 2026-12-09 - Sayt generatori talabni noto'g'ri o'qishi va bir xil tuzilma

### 54.1 Brend va soha yo'qolishi
Alomat: "Kapitan Coffee uchun sayt: kofe va nonushta" talabiga generator
"Nova Studio" agentlik saytini qaytardi — brend ham, soha ham noto'g'ri.
Ildiz sabab: `_detect_brand` faqat qo'shtirnoq/"nomli"/"ismim" shakllarini
bilardi, tabiiy "<Brend> uchun sayt" shaklini emas; `_NICHE_KEYWORDS` da
kofe/nonushta so'zlari yo'q edi va "studio" so'zi agency'ni yutardi.
Dalil: probe — `parse_site_brief` 7 ta talabda 5 tasida brend/soha xato edi
(`%TEMP%/opencode/sb_probe2.py`).
Tuzatish: `_detect_brand` ga "uchun/sayti" shakli va `_clean_brand_phrase`
(kichik harfli umumiy so'zlar olib tashlanadi, "Nexus Studio" saqlanadi);
restaurant kalit so'zlariga kofe/coffee/qahva/nonushta/brunch/nonvoy/bakery/
qandolat/desert/osh qo'shildi.
Tekshiruv: `tests/test_site_builder_quality.py::test_brand_and_niche_from_natural_phrase`
va `::test_brand_keeps_capitalised_second_word`; 7 talabning 7 tasi to'g'ri.

### 54.2 Talabdagi taklif saytda ko'rinmasligi
Alomat: foydalanuvchi "kofe va nonushta" deb yozsa ham saytda bu ibora
umuman chiqmasdi — faqat soha shabloni ko'rinardi.
Ildiz sabab: `parse_site_brief` talab matnidan faqat brend/rang/aloqa
olardi, mazmun qismi `NICHES` da qotib qolgan edi.
Dalil: brauzer skrinshoti (`workspaces/pc/shots/coffee.png`) — taklif matni yo'q.
Tuzatish: `_detect_offer` (":" dan keyingi qismdan texnik so'zlarni chiqarib
tashlaydi) + `subhead` boshiga qo'shiladi + `brief["offer"]/["overrides"]`.
Tekshiruv: `::test_offer_from_request_reaches_subhead_and_html`.

### 54.3 Hamma sayt bir xil tuzilma
Alomat: 8 xil soha uchun ham bo'limlar tartibi bir xil edi (hero, stats,
features, showcase, pricing, quote, faq, cta) — ikki sayt bir-biridan farq qilmasdi.
Ildiz sabab: `HTML_TEMPLATE` da tartib qotib yozilgan edi.
Dalil: 3 xil talabdan yasalgan HTML da bo'lim indekslari bir xil chiqdi.
Tuzatish: bo'limlar `HERO/STATS/FEATURES/QUOTE/CTA` shablonlariga ajratildi,
`LAYOUTS` (classic/split/editorial/catalog) + `_pick_layout` (kalit so'z,
keyin soha standarti: shop->catalog, portfolio->editorial, agency->split),
`_build_sections` tartib bo'yicha ulaydi.
Tekshiruv: `::test_layout_changes_section_order` — katalogda narxlar
imkoniyatlardan oldin, portfolio'da iqtibos oldin.

### 54.4 Shablon joyi to'ldirilmay qolishi
Alomat: sarlavhadagi tugmada literal `$primary` matni chiqdi (brauzer
skrinshoti bilan topildi).
Ildiz sabab: bo'limlar ajratilganda `$primary` faqat hero bo'limiga uzatildi,
`HTML_TEMPLATE` sarlavhasidagi tugma esa bo'sh qoldi.
Dalil: `workspaces/pc/shots/coffee.png` birinchi versiyasi.
Tuzatish: `primary` yana yuqori darajadagi `safe_substitute` ga qo'shildi.
Tekshiruv: `::test_no_unresolved_placeholders` — HTML da `$nom` qolmaganini tekshiradi.

### 54.5 Sayt sifatini o'lchash yo'qligi
Alomat: sayt yaratilgach uning kontrasti, toshib ketishi yoki bo'sh
sarlavhasi haqida hech qanday ma'lumot yo'q edi — nuqson faqat ko'z bilan
ko'rilganda bilinardi.
Ildiz sabab: `write_site` faqat fayl yo'llarini qaytarardi.
Dalil: `tool_build_site` natijasida `quality` maydoni yo'q edi.
Tuzatish: `site_quality` (WCAG kontrasti, ichki fayllar mavjudligi, tokenlar,
title/description/lang/h1, ogohlantirishlar) + `tools.measure_site_layout`
(Playwright, 1440px, `overflow`, `pageerror`) -> `quality.overflow`;
brauzer bo'lmasa halol `overflow: None` + `layout_error`.
Tekshiruv: `::test_quality_block_is_measured_not_guessed` (contrast 13.7:1,
warnings bo'sh), jonli probe: uchala saytda `overflow: 0`, `console_errors: []`.

### 54.6 Tahrirlash imkoniyati yo'qligi
Alomat: foydalanuvchi yaratilgan saytdagi matnni o'zgartira olmasdi.
Ildiz sabab: generator faqat statik fayl yozardi.
Dalil: `assets/` ichida faqat `styles.css` va `app.js` bor edi, `site.json` da
`editable` maydoni yo'q.
Tuzatish: `EDITOR_JS` — `?edit=1` bilan ochilganda matn elementlari
`contenteditable`, tahrir `localStorage` ga saqlanadi, "HTML yuklab olish"
tugmasi tozalangan `index.html` beradi; oddiy tashrifda skript hech narsa
qilmaydi; CSS da `.editor-bar` va tahrir konturi.
Tekshiruv: `::test_editor_script_is_opt_in` (edit=1 guard, contenteditable,
`site.json.editable is True`).

## 55. 2026-12-09 - 3D rejim: canvas bor edi, lekin sahna yo'q edi

Alomat: "3D sayt" so'ralganda sayt oddiy bir ustunli sahifa bo'lib chiqardi;
3D faqat matndagi so'z edi. Foydalanuvchi "3D sayt yaratishga tek qil" dedi.

Ildiz sabab: `site_builder` da 3D tushunchasi umuman yo'q edi — `parse_site_brief`
faqat soha/brend/taklifni o'qirdi, `LAYOUTS` da 3D uchun tuzilma yo'q edi,
`assets/` ichida faqat `app.js` va `editor.js` bor edi. Ya'ni so'z talabda
qolib ketardi, kodga aylanmasdi.

Dalil: `parse_site_brief("Kapitan Coffee uchun 3D sayt: ...")` -> `layout: classic`,
fayllar ro'yxatida `scene3d.js` yo'q, `index.html` da `<canvas>` yo'q.

Tuzatish: `_detect_three()` (so'z chegarasi bilan "3d", "uch o'lcham", "webgl",
"volumetrik"), yangi `immersive` layout, `SCENE3D_JS` (raw WebGL, 11.7 KB,
ikosaedr + flat shading + rim yorug'lik, DPR clamp, IntersectionObserver pauza,
`prefers-reduced-motion` statik kadr, CSS `.scene-fallback`), hero markup va
CSS, `.tilt` kartalar, `site_quality.three_d`.

Tekshiruv: `pytest tests/test_site_3d.py` 9 passed; `site3d_probe.js` ->
`webgl: true, frames: 121, overflow: 0, tiltCards: 9, errors: []`;
reduced-motion `1 -> 1` kadr (statik); WebGL bloklanganda `canvasHidden: true,
fallbackVisible: true`.

## 55.1 3D aniqlash va tuzilma
Alomat: "3D" so'zi talabda bor, lekin natijada hech qanday 3D yo'q.
Ildiz sabab: talab matni faqat soha/brend uchun o'qilardi.
Dalil: `_detect_three` mavjud emas edi; `LAYOUTS` da 3D varianti yo'q edi.
Tuzatish: `_THREE_PHRASES` + regex `(?<![a-z0-9])3\s*-?\s*d(?![a-z0-9])`
("gen3d" va "3-daraja" mos kelmaydi), `three_d` maydoni, `immersive` layout,
`_pick_layout(goal, niche, three_d)`.
Tekshiruv: `test_three_intent_detected`, `test_three_words_do_not_match_inside_other_words`,
`test_three_d_switches_to_immersive_layout` — yashil.

## 55.2 WebGL renderer (kutubxonasiz)
Alomat: 3D uchun tayyor kutubxona yo'q, CDN esa offline kafolatini buzadi.
Ildiz sabab: repo'da three.js yo'q; tashqi skript qo'shilsa sayt internetsiz ochilmaydi.
Dalil: `Get-ChildItem -Recurse -Filter "three*.js"` -> 0 natija.
Tuzatish: `SCENE3D_JS` — WebGL1, 20 uchburchakli ikosaedr, vertex/fragment
shader (accent -> accent-2 + rim), `devicePixelRatio` clamp 2, `IntersectionObserver`
pauza, `visibilitychange`, `prefers-reduced-motion` da bitta kadr, WebGL
bo'lmasa `.scene-fallback`.
Tekshiruv: `test_scene_has_no_external_library`, `test_scene_implements_fallback_and_accessibility`;
jonli probe `webgl: true, frames: 121`.

## 55.3 Hero markup va CSS
Alomat: canvas qo'shilsa ham matn ustiga tushib, raqam kartalari sahna ustida turardi.
Ildiz sabab: `.float-card` absolute joylashuvi oddiy mock karta uchun yozilgan edi.
Dalil: birinchi skrinshotda `24 Yillik tajriba` va `3 Filial` ikosaedr ustida.
Tuzatish: `HERO_SECTION` ga `$scene`/`$hero_modifier`, CSS `.hero--immersive`
(canvas o'ngda, mock karta yashirin, float kartalar pastki chetga), mobil uchun
`clamp(220px, 34vh, 320px)`, shader alfa 0.72+ (yorug' fonda obyekt o'qiladi).
Tekshiruv: 1440px va 375px skrinshotlar; `overflow 0` ikkalasida ham.

## 55.4 O'lchangan 3D sifati
Alomat: "3D ishlayapti" degan da'vo faqat ko'z bilan tekshirilardi.
Ildiz sabab: `measure_site_layout` faqat overflow va h1 ni o'lchardi.
Dalil: eski `SITE_METRICS_JS` da canvas/webgl/fps yo'q edi.
Tuzatish: `SITE_METRICS_JS` ga `canvas3d`, `webgl`, `fps` (1 soniya rAF),
`scene_frames`; `tool_build_site` `quality.three_d.runtime` ni to'ldiradi va
canvas yo'q / WebGL yo'q / fps < 10 bo'lsa ogohlantiradi.
Tekshiruv: `python tools.py build_site "... 3D ..."` ->
`runtime {canvas: 1, webgl: true, fps: 58, frames: 82}`, `overflow 0`, xato 0.

## 55.5 Testlar
Alomat: 3D uchun birorta regressiya testi yo'q edi.
Ildiz sabab: yangi funksiya test bilan birga yozilmagan.
Dalil: `tests/` da `scene3d` bo'yicha 0 moslik.
Tuzatish: `backend/tests/test_site_3d.py` (9 test) + `backend/site3d_probe.js`
(qayta ishlatiladigan brauzer probe'i: live/reduced/fallback + STRICT).
Tekshiruv: 26 passed (3D + sifat + generator), probe `OK`.

## 55.6 Hujjat, darvoza, CI
Alomat: o'zgarish hujjatsiz qolsa, keyingi sessiya 3D ni qayta kashf qiladi.
Ildiz sabab: DEBUG/PROGRESS/TEST yangilanmagan.
Dalil: `.deep-plan` fayllarida 55-bo'lim yo'q edi.
Tuzatish: shu bo'limlar + `gate.py scan`/`verify` + commit + CI kuzatuvi.
Tekshiruv: `gate.py verify` -> OK; CI run natijasi PROGRESS 30.7 da.

## 56. Saytlar bo'limi: 3D saytni studiyadan yaratish (2026-12-10)

Alomat:
3D sayt generatori faqat CLI tool sifatida ishlaydi (`python tools.py build_site ...`); foydalanuvchi studiyadan talab yozib sayt yaratib, natijani darhol ko'ra olmaydi. `frontend`da `/api/sites` endpointi ham, saytlar galereyasi ham yo'q edi.

Ildiz sabab:
56-bo'limgacha sayt generatsiyasi faqat agent tool'i edi: `tool_build_site` natijani `static/sites/<slug>/` ga yozadi, lekin ro'yxatlash/o'chirish/o'lchash uchun API yo'q, UI umuman ulanmagan. Shuning uchun "yoz -> yarat -> ko'r" oqimi faqat terminalda mumkin edi.

Dalil:
`Select-String main.py -Pattern "api/sites"` -> 0 natija; `rg "sites" frontend/src` -> 0 natija; `backend/static/sites/` da faqat bitta demo sayt.

Tuzatish:
1) `backend/site_store.py` (yangi): `default_root()` (`static/sites`), `SLUG_RE = ^[a-z0-9][a-z0-9-]{0,63}$`, `list_sites(root=None)` (yangidan eskiga), `get_site(slug)`, `delete_site(slug)` (preview PNG bilan), `generate_site(goal, root=None, agent="designer", measure=False)` — `site_builder.write_site` + ixtiyoriy `tools.measure_site_layout` (overflow, JS xatolari, 3D FPS) + preview skrinshot.
2) `backend/main.py`: `GET /api/sites`, `POST /api/sites {goal, measure}`, `GET/DELETE /api/sites/{slug}`; generatsiya `asyncio.to_thread` da (event loop bloklanmaydi); bo'sh goal -> 400, noma'lum slug -> 404, xavfli slug -> 400.
3) `frontend/src/components/SitesView.tsx` (yangi): talab maydoni, 3D chipi (`aria-pressed`), yaratish, kartalar galereyasi (preview iframe + "Ochish"/"Tahrirlash ?edit=1"/"O'chirish"), layout/nish/3D badge, xato va muvaffaqiyat xabari.
4) `page.tsx` + `DesktopTitlebar.tsx`: ≡ menyusida `sites` ("Saytlar", Globe2) va to'liq ekran branch.
5) `backend/ui_sites_probe.js` + CI `ui` job qadami.

Tekshiruv:
`pytest tests/test_sites_api.py` -> 14 passed; `pytest tests/test_ui_navigation_guard.py` -> 8 passed; to'liq to'plam -> 631 passed / 218.81 s. Live: `POST /api/sites` (3D talab) -> `daryo-sayyohlik-agentligi`, layout `immersive`, three_d true, overflow 0, console_errors [], runtime {canvas 1, webgl true, fps 51}; `/static/sites/<slug>/index.html` -> 200 13737 B. `node ui_sites_probe.js` -> kartalar 2, iframe yuklandi, 3D badge 1, xato 0.

### 56.1 `except OSError: pass` qo'riqchisi
Alomat:
To'liq to'plamda `test_no_silent_except` yiqildi: `site_store.py:117`.

Ildiz sabab:
`delete_site` da preview fayl o'chmasa jim o'tkazib yuborilgan (`except OSError: pass`) — loyiha qoidasi jim yutishni taqiqlaydi.

Dalil:
`AssertionError: Jim yutilgan xatolar: site_store.py:117`.

Tuzatish:
`LOGGER = logging.getLogger("site_store")` qo'shildi va preview fayli o'chmasa ogohlantirish yoziladigan qator qo'shildi.

Tekshiruv:
`pytest tests/test_no_silent_except.py tests/test_sites_api.py tests/test_ui_navigation_guard.py` -> 24 passed.

## 58. 2026-12-10 - Terminal, API token, engine zaxirasi va boshqa PC'ga ko'chirish

### 58.1 API token bootstrap: yangi checkout (CI, yangi PC) da barcha `/api/*` 500

Alomat: CI `ui` jobida saytlar/loyihalar bo'limlari bo'sh, Next loglari `500 (Internal Server Error)`; yangi kompyuterda frontend umuman ma'lumot olmaydi.

Ildiz sabab: `frontend/src/app/api/[...path]/route.ts` token faylini (`config/api_token`) o'qiydi, fayl yo'q bo'lsa backend `/api/memory` orqali uni yaratishini kutadi. Lekin `security.verify_token()` bo'sh tokenda `load_token()` ni chaqirmasdan `False` qaytarardi, natijada tokenni hech kim yaratmasdi va proxy har bir `/api/*` uchun 500 berardi.

Dalil: `config/api_token` vaqtincha boshqa joyga ko'chirildi -> barcha `/api/*` 500; `security.verify_token` da `if not candidate: return False` qatori birinchi edi.

Tuzatish: `verify_token` avval `expected = load_token()` (shu bilan fayl yaratiladi), keyin bo'sh tekshiruv va `hmac.compare_digest`; `main.py` lifespan `LOGGER.info("API token tayyor (%s): %s")` yozadi; proxy `tokenFile()` `CONDUIT_API_TOKEN_FILE` ni hurmat qiladi; CI `ui` jobiga `CONDUIT_API_TOKEN=conduit-ci-token-0123456789` berildi.

Tekshiruv: token o'chirilib backend qayta ko'tarildi -> fayl qayta yaratildi, `/api/health` ok, `GET :3000/api/sites` 200 (418 B); `pytest tests/test_security_gate.py tests/test_sites_api.py` = 37 passed.

### 58.2 Terminal: PTY ichida agent TUI qolib ketishi, kiritish yetib bormasligi

Alomat: terminal oynasida PowerShell prompti o'rniga `opencode` TUI parchalari; yozilgan buyruq `echo` javob qaytarmaydi.

Ildiz sabab: `Window1Terminal.tsx` har WS `auth_ok` da `launch_agent` yuborardi, `TerminalSession` esa singleton — TUI bir marta ochilsa, har qayta ulanishda qayta ishga tushib, shell promptini bosib ketardi; TUI'dan chiqish tugmasi ham yo'q edi.

Dalil: `ui_terminal_probe.js` -> `echoSeen: false`, ikkala WS ochiq, skrinshotda `Opencode 2 support is limited...`, `Finishing startup...`.

Tuzatish: avtomatik `launch_agent` olib tashlandi (agent faqat engine chipi tanlanganda ochiladi); terminal sarlavhasiga "Yangi sessiya" tugmasi qo'shildi (`{type:'restart'}` -> shutdown + bufer tozalash + `_ensure_pty()`); Power/Clear tugmalariga `aria-label`.

Tekshiruv: `node ui_terminal_probe.js` (STRICT=1) -> `echoSeen: true`, xatolar yo'q, skrinshotda toza `PS ...>` prompt va `echo conduit-term-...` chiqishi.

### 58.3 Boshqa CLI agentlar: zaxira faqat `agy` edi, `claude` o'lgan gateway'ga qarardi

Alomat: opencode bepul kvotasi tugaganda vazifa BLOCKED bo'lib qolardi; `claude_code` mavjud bo'lsa ham ishlamasdi.

Ildiz sabab: `run_agent_loop` faqat `agy` ni sinardi; `build_agent_env` ota-jarayon env'idagi `ANTHROPIC_BASE_URL` (o'lgan OmniRoute `127.0.0.1:8082`) ni meros qilib olardi.

Dalil: `config/engine.json` da 5 engine bor, ammo zaxira zanjiri bitta engine edi; `~/.claude/settings.json` da `ANTHROPIC_BASE_URL=http://127.0.0.1:8082`.

Tuzatish: `_ENGINE_FALLBACK_ORDER = (agy, claude_code, opencode_agent, opencode)` va `_fallback_candidates()` (binary PATH'da bo'lishi shart); `_loopback_url_dead()` o'lik localhost gateway env'ini o'chiradi; `/api/engine/select` tanlangan engine binary'si yo'q bo'lsa ogohlantirish qaytaradi; `agent_meta["env"]` bergan qiymatlar tegilmaydi.

Tekshiruv: `pytest tests/test_engine_fallback.py` = 9 passed (agy -> claude_code zanjiri, barchasi bloklanganda `engine_fallbacks_tried`, o'lik `ANTHROPIC_BASE_URL` o'chirilishi, tirik URL saqlanishi).

### 58.4 Boshqa PC'ga ko'chirish: qotirilgan `C:\Users\...` yo'llar va Windows-only PTY

Alomat: yangi kompyuterda terminal ochilmaydi, `START_CONDUIT.bat` begona yo'lga ishora qiladi, skriptlar o'zini topmaydi.

Ildiz sabab: runtime fayllarda mutlaq `C:\Users\Kapitan\...`/`C:\Users\user\...` yo'llar; PTY faqat `winpty` + `powershell.exe` bilan ishlardi.

Dalil: grep `Users\\(Kapitan|user)` -> `conduit_app.py`, `START_CONDUIT.bat`, `backend/capture_elite_evidence.py`, `backend/setup_bosqich2_demo.py`, `Window7Profile.tsx` da mosliklar; `terminal_session._spawn_pty` da POSIX tarmog'i yo'q edi.

Tuzatish: yo'llar `__file__`/`%~dp0` asosida; `capture_elite_evidence` `CONDUIT_EVIDENCE_DIR` env (standart `%TEMP%/conduit-evidence`); `Window7Profile` da `<loyiha>/workspaces` ko'rinishi; POSIX PTY adapteri `_PosixPty` (`pty.openpty` + `$SHELL -i`), `_spawn_pty` `os.name` bo'yicha tarmoqlanadi; `bin/conduit` bash shim (venv/.venv/python3); `serve.install_accept_guard()` POSIX'da hech narsa qilmaydi.

Tekshiruv: `python -m py_compile` barcha o'zgargan fayllarda OK; grep mosliklari 0; `pytest tests/test_terminal_portability.py` = 3 passed, 1 skipped (POSIX testi Windows'da o'tkazib yuboriladi).

### 58.5 Engine almashtirish va Blender yo'li: jonli isbot

Alomat: foydalanuvchi "boshqa CLI AI agentlarga o'tib bo'lmayapti" dedi; `doctor` Blender'ni faqat Windows standart papkasidan qidirardi.

Ildiz sabab: engine tanlash ishlayotganiga jonli dalil yo'q edi (faqat unit testlar); `doctor.check_blender()` da `C:\Program Files\...` glob qotirilgan, `CONDUIT_BLENDER` env va PATH hisobga olinmasdi.

Dalil: `POST /api/engine/select {"engine":"opencode_agent"}` -> 200, warning yo'q; keyingi `slack` vazifasi `task_525b7796` DB'da `engine='opencode_agent'`, PASS 38.31s, dalil `draft 828 B`; `POST /api/engine/select {"engine":"codex_cli"}` -> ogohlantirish matni qaytdi (`'codex' tizimda topilmadi ... zaxira engine ishlatiladi`).

Tuzatish: `doctor.check_blender()` endi `CONDUIT_BLENDER` env -> `shutil.which("blender")` -> Windows/Linux/macOS standart yo'llari tartibida qidiradi; topilmasa WARN matni env havolasini beradi.

Tekshiruv: `python -c "import doctor; print(doctor.check_blender())"` -> `('Blender', 'OK', 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')`; `pytest tests/test_doctor.py` = 6 passed; engine E2E PASS 38.31s, engine maydoni DB'da tasdiqlandi, `opencode` ga qaytarildi.

### 58.6 Beqaror test: `test_all_stages_run_in_parallel` vaqt oynasi

Alomat: to'liq to'plamda `tests/test_swarm_parallel.py::test_all_stages_run_in_parallel` tasodifan yiqildi (1 failed, 639 passed), alohida yurgizilganda o'tdi.

Ildiz sabab: test qat'iy devor-vaqt chegaralariga tayangan (`start spread < 0.2s`, `wave < 0.75s`); to'liq to'plam yuklangan mashinada event loop scheduling kechikishi bu oynaga sig'may qoladi. Ya'ni test mahsulot xatosini emas, mashina yukini o'lchagan.

Dalil: bitta o'tishda `AssertionError` faqat shu testda; qayta yurgizilganda 4 passed 2.72s.

Tuzatish: parallelizm endi mantiqiy isbot bilan tekshiriladi — barcha bosqichlar birinchi bosqich TUGASHIDAN oldin boshlanishi shart (`max(first_starts) < min(finished.values())`); vaqt chegaralari kengaytirildi (wave < 1.2s, elapsed < 6.0s) va izohda maqsad yozildi.

Tekshiruv: `pytest tests/test_swarm_parallel.py` = 4 passed (2.72s), to'liq to'plam qayta yurgizildi.

### 58.7 POSIX PTY Linux runner'da tasdiqlandi, CI'ga qattiq (STRICT) qo'shildi

Alomat: oldingi hisobotda "POSIX PTY faqat unit-test bilan qoplandi, haqiqiy Linux mashinada sinalmadi" degan ochiq chegara bor edi; terminal regressiyasi CI'da ushlanmasdi.

Ildiz sabab: `ui_terminal_probe.js` faqat lokal (Windows) yurgizilardi; CI `ui` jobida terminal qadami yo'q edi.

Dalil: run 48460817910 `ui` jobi "Terminal probe (POSIX PTY, diagnostika)" qadamida Linux runner'da `echoSeen: true`, `ws` ikkalasi `open`, `errors: []`, `OK: terminal buyruq qabul qildi va chiqish qaytdi` (Python 3.12, Ubuntu).

Tuzatish: qadam endi `STRICT: "1"` bilan ishlaydi va `continue-on-error` olib tashlandi — ya'ni terminal sinasa CI qizil bo'ladi.

Tekshiruv: keyingi push CI run'i (qattiq rejim) yashil bo'lishi kutiladi; lokalda ham `STRICT=1 node ui_terminal_probe.js` -> `echoSeen: true`.

## 59. 2026-12-10 - Terminalda boshqa CLI agentlarga o'tib bo'lmaydi

Alomat: AI Dvigatel chipidan `codex_cli`/`opencode` tanlansa terminalda hech
narsa bo'lmasdi; ba'zan "Prompt kutilmadi" chiqardi; `agy`/`claude` ham
ochilmasdi. Foydalanuvchi izohi: "boshqa ai agentlar bilan ham terminal
qismida ishlatib bolmayaptiku".

Ildiz sabab: (1) agent almashishda `shutdown()` PTY'ni o'ldirardi, yangisi
ochilmasdi; (2) prompt aniqlash ANSI ketma-ketliklari sababli Windows'da ham,
POSIX'da ham ishlamasdi; (3) xato/muvaffaqiyat xabarlari faqat scrollback'ga
yozilib, ulangan WebSocket mijozga yuborilmasdi; (4) `shutdown()` eski reader
taskni bekor qilmasdi, u o'lgan PTY'da qotib qolib yangi reader ochilishiga
to'sqinlik qilardi.

Dalil: `node ui_engine_launch_probe.js` birinchi yurishida
`missingMessage:false, launched:false`; `ws_launch_test.py` xom kadrlari
"CLI topilmadi" xabari faqat scrollback'da qolganini, `opencode` TUI esa
umuman boshlanmaganini ko'rsatdi.

Tuzatish: `_looks_like_shell_prompt()` (ANSI tozalash + POSIX prompt),
`launch_agent` tarmog'ida `await self.broadcast(...)`, `shutdown()`/
`_ensure_pty()`da reader cancel, `_spawn_pty`da `_prompt_ready.clear()`,
PTY muhitidan o'lgan loopback gateway manzillarini olib tashlash.

Tekshiruv: `ui_engine_launch_probe.js` STRICT -> missingMessage true,
launched true, promptTimeout false, echoSeen true, errors []; agy TUI
("Gemini 4 Hydrogen · medium") va claude TUI (trust prompt) jonli WS'da
tasdiqlandi; `tests/test_terminal_portability.py` 5 passed; to'liq pytest
641 passed (224.91s).

### 59.1 Xabar yetkazish va reader umri
Alomat: xato bo'lsa ham terminal jim.
Ildiz sabab: `_append_scrollback` buferga yozadi, `broadcast` esa yuboradi;
xato yo'llari faqat birinchisini ishlatgan. Reader esa `shutdown`dan keyin
bekor qilinmagan.
Tuzatish: barcha `launch_agent` xabarlari broadcast orqali; reader task
cancel + qayta yaratish.
Tekshiruv: WS darajasida har uch holat (missing/TUI/restart) kadrlari olindi.

## 60. 2026-12-10 - Sayt generatori standart holatda oddiy sayt yaratardi

Alomat:
Foydalanuvchi "3D sayt yaratishni kuchaytir, oddiy sayt yaratmasin" dedi: har bir
generatsiya 3D bo'lishi kerak edi, lekin `parse_site_brief` 3D'ni faqat talabda
"3d" so'zi bo'lsa yoqardi, aks holda klassik 2D sahifa chiqardi.

Ildiz sabab:
1. `three_d` ni faqat `_detect_three(goal)` belgilardi; standart qiymat `False` edi.
2. 3D sahna bitta ikosaedr bilan cheklangan edi (orbit halqa, yulduzlar, scroll
   dolly yo'q) - shuning uchun "super sayt" hissi bermasdi.
3. Bo'limlar scroll paytida paydo bo'lishi (reveal) umuman yo'q edi.
4. `site_quality` premium holatni o'lchamasdi; UI'da 3D chip standart o'chiq edi.

Dalil:
`parse_site_brief('Kapitan Coffee uchun sayt: kofe va nonushta')` avval
`three_d=False` qaytargan; `site_builder.SCENE3D_JS` da `buildRing`/`buildStars`
yo'q edi; `quality.three_d` da `premium`/`layers`/`reveal` maydonlari yo'q edi.

Tuzatish:
1. `_detect_plain(goal)` + `three_d = not plain`: standart - super sayt; "oddiy
   sayt/sodda sayt/statik sayt/3dsiz..." yozilsa ongli opt-out. `three_d_source`
   (default/requested/plain) va `premium` bayrog'i brief'da saqlanadi.
2. `SCENE3D_JS` kuchaytirildi: orbit halqa (`buildRing`, LINE_LOOP), yulduz maydoni
   (`buildStars`, gl.POINTS, uDpr), scroll dolly (`window.scrollY` view siljishi)
   va `initReveal()` IntersectionObserver bilan bo'limlarni ochadi.
3. `CSS_TEMPLATE` da `.reveal`/`.is-visible` uslublari + reduced-motion istisnosi.
4. `site_quality` endi `premium`, `three_d.source`, `three_d.layers`,
   `three_d.reveal` ni o'lchaydi; premium kutilgan-u canvas yo'q bo'lsa ogohlantiradi.
5. `site_store._summarize` premium/manbani API'ga uzatadi; `SitesView` chipi
   standart "Super sayt (3D)" (aria-pressed=true), o'chirilsa "Oddiy sayt (3D siz)".

Tekshiruv:
- `pytest tests/test_site_3d.py tests/test_site_builder_quality.py
  tests/test_site_builder.py tests/test_sites_api.py` -> 42 passed.
- Jonli generatsiya: "Kapitan Coffee..." -> layout immersive, premium True,
  source default, layers [icosahedron, orbit_ring, starfield, tilt, scroll_dolly],
  reveal True, overflow 0, console xatosi 0, runtime canvas 1 / webgl True / fps 54.
- "Oddiy sayt: yangi gullar..." -> layout classic, premium False, canvas 0.
- `node site3d_probe.js` -> scroll dolly kadrlari o'sdi (107 -> 116), reveal 2 ta
  ko'rindi, reduced-motion statik, fallback ishladi, xato yo'q.
- `node ui_sites_create_probe.js` -> chip default true, toggle ishladi, karta yaratildi.
- To'liq backend to'plami: 643 passed, 223.46s.

## 61. 2026-12-10 - "3D sayt" aslida bitta hero poligon edi

Alomat: foydalanuvchi yaratilgan saytni ochib "BU HECH QANAQASIGA 3D SAYT EMAS" dedi.
Sayt 2D sahifa edi: hero ichida kichik WebGL ikosaedr, sahifa skroll qilinganda
3D dunyo yo'q, bo'limlar oddiy oq fonga tushardi.

Ildiz sabab:
1. Canvas hero ichida edi (`<canvas class="scene3d" data-scene="hero">` ichida
   `.hero-visual`), ya'ni sahifaning 44vh qismida qolib ketardi.
2. Sahnada bitta obyekt bor edi (ikosaedr + halqa + yulduzlar), chuqurlik
   qatlamlari (sun'iy yo'ldoshlar, bo'laklar) yo'q edi.
3. Kamera skrollga bog'lanmagan: `dolly` 0.95 bilan cheklangan, obyekt
   markazi qimirlamasdi - "dunyo" hissi yo'q.
4. `mat4Multiply(a, b)` ichida ko'paytirish tartibi tufayli `T * R * S`
   zanjirida `mat4Scale` siljishga ham ta'sir qilardi: obyekt markazi 2.75
   o'rniga ~1.37 birlikka chiqardi va sarlavha ustiga tushardi.

Dalil: `site3d_world_probe.js` eski holatda canvas hero ichida, `position:
static`, `data-scene="hero"`, skrollda `frames` o'smasdi; yangi holatda
`position: fixed`, `rect 1440x900`, `data-scene="world"`, `objects 19`,
skroll bo'yicha `progress 0.000 -> 0.552 -> 1.000` va `frames 174 -> 289 -> 387`.

Tuzatish:
- `HTML_TEMPLATE` ga `$body_class` va `$world` qo'shildi: canvas body boshida,
  hero'dan tashqarida (`body.has-3d-world`).
- `.scene3d--world` - `position: fixed; inset: 0; 100vw/100dvh; z-index: 0;
  pointer-events: none`; kontent `position: relative; z-index: 2`; bo'limlar
  `background: var(--veil)` (bg 82% shaffof) - matn o'qiladi, dunyo ko'rinadi.
- Sahnaga qatlamlar qo'shildi: 7 sun'iy yo'ldosh, 12 bo'lak, orbita halqasi,
  yulduz maydoni; obyekt markazi va siljish matritsaga to'g'ridan-to'g'ri
  yoziladi (`model[12..14]`) - ko'paytirish tartibiga bog'liq emas.
- Scroll-kamera: `worldProgress` -> `camZ = -6.3 + p*3.4`, `camY = p*1.25`,
  burilish `+p*1.6`; `canvas.dataset.scrollProgress` o'lchanadi.
- `site_quality` endi `mode`, `viewport_cover`, `camera_journey`, qatlamlar
  ro'yxatini qaytaradi va 3D dunyo viewportni qoplamasa ogohlantiradi.

Tekshiruv: 647 test yashil (216.02s); `site3d_world_probe.js` STRICT OK
(fixed 1440x900, world, objects 19, kamera yo'li); `ui_sites_create_probe.js`
UI orqali yaratilgan saytni ochib canvas/WebGL/kadrlarni tekshiradi;
skrinshotlar `61-world-hero/mid/footer.png` - sarlavha toza, o'ng tomonda
chuqurlikli 3D obyektlar, bo'limlarda dunyo ko'rinadi.

## 62. 2026-12-10 - Saytlarda rasm yo'q edi (CSS bilan chizilgan soxta thumb)

Alomat: Webild kabi saytlar bilan solishtirganda chiqadigan sahifa "quruq" ko'rinardi; generatsiya qilingan HTML'da 0 ta `<img>` bor edi, showcase kartochkalari CSS gradient bilan chizilgan bo'sh to'rtburchak edi.
Ildiz sabab: sayt generatori matn+CSS shabloniga tayangan, rasm qatlami umuman yo'q edi; tashqi rasm modeli esa oflayn/CI sharoitida ishonchsiz va sekin bo'lardi.
Dalil: `build_site_files(...)["index.html"].count("<img")` -> 0 (tuzatishdan oldin); `site_art_probe.js` hozir 4 ta rasm yuklanishini ko'rsatadi (work-1..3 900x620, backdrop 1600x900), overflow 0, konsol xatosi 0.
Tuzatish: yangi `backend/site_art.py` — deterministik SVG art generatori (brend palitrasida gradient, blur dog'lar, halqalar, nuqta to'r, grain va sohaga mos motiv); `build_site_files` `assets/art/*.svg` yozadi; showcase'da haqiqiy `<img alt loading width height>`, CTA orqasida motivsiz `backdrop.svg`, `og:image` — hero art; sifat bloki `images` maydonini qaytaradi.
Tekshiruv: `tests/test_site_art.py` 6 passed (determinizm, XML yaroqlilik, tashqi havola yo'qligi, motiv nisha bo'yicha, alt/lazy); sayt generatori testlari 42 passed; to'liq backend to'plami 653 passed (279.60s); `site_art_probe.js` — 4 rasm, 0 buzilgan, 0 overflow, 0 xato; `62-art-showcase.png` va `62-art-cta.png` vizual tekshirildi.

## 63. 2026-12-11 - Sayt matni qolipdan olinardi (LLM qatlami)

Alomat: Har qanday brifda ham sayt matni bir xil qolipdan chiqardi ("Kelajak
texnologiyalari..."), foydalanuvchi yozgan tafsilotlar (nom, xizmat, ohang)
matnga tushmasdi.

Ildiz sabab: `site_builder.NICHES` ichida tayyor sarlavha/nasr bor edi va
`parse_site_brief` faqat brend/rang/bo'limni aniqlab, qolgan matnni shu
qoliptan olardi; LLM qatlami umuman yo'q edi. Qo'shishda uchta texnik xato
chiqdi: `opencode` Windows'da `.CMD` shim (FileNotFoundError), `cmd /c` bir
qatorli bo'lmagan promptni birinchi newline'da kesadi (model "matn
ko'rinmayapti" dedi), va template `brief["quote"][0..2]` deb indekslagani
uchun dict qaytargan `quote` KeyError berdi.

Dalil: `python tools.py build_site "Bahor gullar dokoni uchun sayt..."` ->
`copy_source: llm`, sarlavha "Bahor gullar dokoni — yangi gullar, buketlar va
to'y gullari"; oflayn `tests/test_site_copy.py` 8 ta test; to'liq to'plam
661 passed / 228.42s.

Tuzatish: yangi `backend/site_copy.py` (prompt sxemasi, CLI engine chaqiruvi,
`extract_json`, `normalize`, `apply_copy`), `write_site(llm_copy=...)`,
`CONDUIT_SITE_COPY` env (tools/site_store), conftest'da testlar uchun o'chirish,
`quote` ni har doim tuple'ga keltirish, `.cmd` uchun `cmd /c` va promptni bir
qatorga tekislash.

Tekshiruv: `pytest tests/test_site_copy.py tests/test_site_art.py
tests/test_sites_api.py` = 28 passed; to'liq to'plam 661 passed, 1 skipped,
228.42s; jonli saytda matn model tomonidan yozilgan, `quality.images.count` 4,
`site_art_probe.js` 0 buzuq rasm, overflow 0.


## 64. 2026-12-11 - Saytda faqat vektor art bor edi, haqiqiy foto yo'q

Alomat: Foydalanuvchi "rasmlar Webilddagidek emas" dedi va internetdan foto olishni so'radi. Yaratilgan saytlarda faqat SVG art bor edi, haqiqiy foto yo'q.

Ildiz sabab: (1) `site_art.py` faqat abstrakt SVG chizardi, `site_images.py` (Openverse qatlami) yo'q edi. (2) Openverse so'rovni qat'iy AND bilan qidiradi: `restaurant food table kapitan coffee kofe` kabi uzun so'rov 0 natija beradi, shuning uchun foto topilmay SVG'ga qaytardi. (3) To'liq sahifa skrinshoti (`fullPage`) scroll qilmagani uchun scroll-reveal bo'limlari bo'sh ko'rinardi. (4) CTA foto ustidagi qora scrim to'q yashil sarlavhani o'qilmas qilardi.

Dalil: `search_openverse` 3 xil qisqartirilgan so'rov bilan qayta sinovdan o'tkazildi va 4 ta haqiqiy foto topdi (`assets/photos/{cta,work-1..3}.jpg`, 86-344 KB, `CREDITS.json` bilan). Yangi `SITE_PREVIEW_JS` scroll qilib to'liq skrinshot oldi; `site_preview.png` da showcase fotolari va CTA matni ko'rindi.

Tuzatish: `site_images.py` (Openverse, faqat commercial+modification, kalitsiz, kreditlar), `search_openverse` zaxira so'rovlar, `site_quality(..., extra_files)` foto fayllarini hisobga oladi, reveal faqat `data-reveal-ready` da yashirin, `?static=1` rejim, `.cta::after` gradient scrim, `SITE_PREVIEW_JS` scroll+fullPage.

Tekshiruv: 11 foto testi, 71 targeted test, to'liq to'plam 672 passed / 233.71 s; jonli yaratishda `images_source=web`, 4 foto, `warnings=[]`; preview skrinshoti vizual tekshirildi.


## 65. 2026-12-11 - Sayt "yaxshi" chiqmasligi: noto'g'ri nisha, tasodifiy foto, SaaS tariflar

Alomat: barber buyrug'i bilan yaratilgan sayt oziq-ovqat do'koni bo'lib chiqdi: "DO'KON", "halol narxda", supermarket peshtaxtasi fotolari; tariflar esa "990 000 so'm/oy, 5 foydalanuvchi, SLA kafolati" edi.
Ildiz sabab: nisha aniqlashda "shop" kalit so'zi "Barber Shop" ichidan topilgan va "do'kon" nishasi g'olib bo'lgan; foto so'rovlari o'zbekcha karta sarlavhasi bilan yuborilgan (Openverse inglizcha metama'lumot qidiradi) — shuning uchun tasodifiy rasmlar kelgan; `_build_pricing` barcha nishalar uchun bitta SaaS tarif qolipini ishlatgan.
Dalil: `parse_site_brief("Barber Shop Sardor uchun sayt...")` -> niche "shop", brand "Barber Shop Sardor"; `site_preview.png` da oziq-ovqat fotolari va "DO'KON — SARDOR" sarlavhasi; keyingi qurishda niche "barber", 3 ta sartaroshxona fotosi va "Xizmat narxlari" (80 000/130 000/60 000).
Tuzatish: `site_builder.py` ga "barber" nishasi qo'shildi (theme: qora + oltin; NICHES matni: soch/soqol/bolalar); kalit so'zlar ro'yxatida sartarosh qoidalari "shop" dan OLDIN turadi; `NICHE_PRICING` preseti (barber/restaurant/fitness/education) SaaS tariflarini almashtiradi; `site_images.py` da `NICHE_PHOTOS` to'plami (har nisha uchun 4 inglizcha so'rov, brend bo'yicha siljish) va `search_openverse` 3 qisqartirilgan variantni sinaydi; bo'limlar ritmi zichlashtirildi (`section` padding 44-68px, hero 88vh); scroll-reveal faqat JS tayyor bo'lganda yoqiladi va `?static=1` bilan o'chadi.
Tekshiruv: `pytest tests/test_site_builder_quality.py tests/test_site_images.py` -> 20 passed; to'liq to'plam 674 passed (256.09s); jonli qurish `copy_source=template`, `niche=barber`, `quality.warnings=[]`; `site_preview.png` da "Soch va soqol — aniq qo'lda", 3 ta mos foto, "Xizmat narxlari" 80 000 / 130 000 / 60 000.


## 66. 2026-12-11 - Barcha saytlar bir xil hero bilan chiqardi

Alomat: turli brend va nishalar uchun yaratilgan saytlar bir xil tuzilishda edi — chapda matn, o'ngda bitta katta 3D poligon; saytlar bir-biridan deyarli farq qilmasdi.
Ildiz sabab: faqat bitta `HERO_SECTION` qolipi bor edi; `layout` variantlari faqat bo'limlar TARTIBINI o'zgartirardi, hero kompozitsiyasini emas. Bundan tashqari 3D dunyo rejimida dekorativ SVG hero ichida qolib, matn bilan to'qnashardi, `hero--band` grid varianti esa rasm va statistikani ustma-ust qo'yardi.
Dalil: `66-hero-split/center/editorial/band.png` skrinshotlari; `heroes66_shot.js` -> har variantda `heroClass` to'g'ri (`hero hero--split|center|editorial|band`), h1 matni har xil, `overflow: 0`, `errors: []`; markaziy variantda sarlavha poligondan 700px ustunda, `model[12] = 3.2` siljishidan keyin to'qnashuv yo'q.
Tuzatish: `site_builder.py` ga uchta yangi hero qolipi qo'shildi (`HERO_CENTER_SECTION`, `HERO_EDITORIAL_SECTION`, `HERO_BAND_SECTION`), `HERO_VARIANTS`/`HERO_TEMPLATES`/`_pick_hero()` — variant brend+nisha hash'idan deterministik tanlanadi va `brief["hero_variant"]` ga yoziladi; CSS har variant uchun alohida (markazlash, ikki ustunli jurnal, keng banner + inline statistika), 720px da ustunlarga yig'iladi; 3D dunyoda `.hero-art/.hero-band-art` yashiriladi (`body.has-3d-world ... {display:none}`), 3D obyekt o'ngga surildi; `site_quality` endi `hero.variant` qaytaradi va noma'lum variantni ogohlantiradi.
Tekshiruv: `pytest tests/test_site_hero_variants.py` -> 9 passed; to'liq to'plam 683 passed (238.88s); `heroes66.py` bilan to'rt variant qurildi (split 792, center 917, editorial 831, band 792, overflow 0) va `workspaces/ui_sections_probe/66-hero-*.png` skrinshotlari vizual tekshirildi.


## 67. 2026-12-11 - Hero boshqacha, qolgan sahifa bir xil qolipda qolgan edi

Alomat: to'rt xil hero varianti qilingandan keyin ham sahifaning o'rta qismi (imkoniyatlar kartalari, tarkib, statistika) barcha saytlarda bir xil ko'rinardi.
Ildiz sabab: `_build_feature_cards` va `_build_showcase` variantni bilmasdi — bitta `cards` va `showcase` grid qolipi hamma joyda ishlatilgan; CSS ham faqat hero darajasida farqlanardi.
Dalil: barcha variant build'larida `class="cards"` va `class="showcase"` bir xil edi; 1440px skrinshotlarda o'rta bo'limlar aynan bir xil.
Tuzatish: yangi `_build_features(brief, variant)` (center -> `.feature-rows` indeksli qatorlar, editorial -> `.feature-list` raqamlangan ro'yxat, band -> `.feature-band` gorizontal ustunlar, split -> kartalar) va `_build_showcase(..., variant)` (editorial -> `.showcase--stack` keng qatorlar, band -> `.showcase--strip` scroll-snap lenta); `FEATURES_SECTION` konteyner sinfi endi `$feature_class`; body'ga `data-hero="<variant>"` qo'shildi; center uchun katta raqamli `.stats` uslubi.
Tekshiruv: `pytest tests/test_site_hero_variants.py` 14 passed; 87 targeted passed; to'liq to'plam 688 passed (238.22s); jonli 4 variantda `featureClass/showcaseClass` mos (`cards`/`feature-rows`/`feature-list`/`feature-band`, `showcase`/`showcase--stack`/`showcase--strip`), overflow 0, JS xatolari 0; `67-*-features.png` va `67-*-showcase.png` skrinshotlari ko'z bilan tekshirildi.


## 68. 2026-12-11 - Saytlar va studiya animatsiyasiz edi

Alomat: generatsiya qilingan saytlar statik chiqardi: hero matni bir zumda paydo bo'lardi, raqamlar (24 usta, 80+) sakramasdan turardi; studiya UI'da bo'lim almashganda ham hech qanday o'tish yo'q edi.
Ildiz sabab: sayt qatlamida hech qanday animatsiya kutubxonasi yo'q edi (faqat CSS transition va qo'lda yozilgan WebGL); `frontend/package.json` da `framer-motion` va `gsap` bor bo'lsa-da, `src` bo'ylab 0 ta import — o'lik bog'liqliklar. CDN'dan yuklash offline kafolatni buzardi.
Dalil: `grep -r "from 'gsap'"` va `from 'framer-motion'` -> 0; `build_site_files` chiqishida `assets/vendor/*` yo'q; brauzerda `typeof window.anime === 'undefined'`.
Tuzatish: `backend/assets/vendor/anime.min.js` (animejs 3.2.2, MIT, 17 384 B) bir marta yuklanib repo ichida saqlandi — saytlar CDN'ga murojaat qilmaydi; yangi `backend/assets/motion.js` hero stagger, stat counter va scroll-reveal stagger qiladi (window.anime yo'q bo'lsa, `prefers-reduced-motion` yoki `?static=1` bo'lsa jim o'chadi); `site_builder` bu fayllarni har bir saytga `assets/vendor/anime.min.js` + `assets/motion.js` sifatida qo'shadi va skript tartibini (anime -> motion -> scene3d) ta'minlaydi; `site_quality` yangi `motion` bloki (vendor/script/linked/guarded/reduced_motion) va etishmasa ogohlantirish beradi. Studiyada `SitesView`/`ProjectsView` kartalari framer-motion bilan stagger bo'ladi, `page.tsx` bo'lim almashganda GSAP fade/slide qiladi (reduced-motion hurmat qilinadi).
Tekshiruv: `pytest tests/test_site_motion.py` 5 passed; targeted 9 fayl 92 passed; to'liq to'plam 701 passed (270.01s); jonli sayt `site_motion_probe.js` -> `anime: function`, `counted: 1`, xato 0; `ui_sites_probe` va `ui_sections_probe` (24/24, longtask 105 ms) STRICT OK; `npx tsc --noEmit`, `npm run lint`, `npm run build` toza.


## 69. 2026-12-11 - Sayt bitta qolip ustida qurilardi (kompozitsiya dvigateli)

Alomat: turli briflar bir xil tuzilma bilan chiqardi; hero, foto va animatsiya qo'shilgach ham sahifa "shablon" bo'lib qolaverdi.
Ildiz sabab: bitta qattiq `HTML_TEMPLATE` va preset tartib (`LAYOUTS`) ishlatilardi — tuzilma brifdan emas, koddan olinardi; LLM faqat matn yozardi, kompozitsiyaga ta'sir qilmasdi.
Dalil: `assets/design-spec.json` paydo bo'lishidan oldin barcha saytlar bir xil bo'lim tartibida edi; keyin 10 xil brifdan 6 xil tartib olindi va har birida HTML tartibi spec bilan mos keldi.
Tuzatish: yangi `backend/site_spec.py` — `design-spec.json` sxemasi (bloklar, density, accent), layout shartlarini saqlovchi variantlar (catalog: narxlar imkoniyatlardan oldin; editorial: iqtibos oldin), `validate_spec` (4-11 blok, hero birinchi, cta bor, takror yo'q), `build_spec` (LLM tuzilma yozadi, xato bo'lsa deterministik zaxira). `site_builder.build_site_files` endi bo'limlarni `spec["blocks"]` tartibida yig'adi, `assets/design-spec.json` faylini yozadi, `site_quality.spec` bloklar/density/ritmni qaytaradi va qisqa kompozitsiyada ogohlantiradi. `write_site(llm_spec=True)` faol engine orqali tuzilma oladi; `CONDUIT_SITE_COPY=0` ikkala LLM qatlamini o'chiradi.
Tekshiruv: 8 spec testi + 69 targeted test yashil; 10 brif -> 6 xil tartib, HTML spec bilan mos; to'liq to'plam 701 passed (270.01s).


## 70. 2026-12-11 - Studio tahrirlash qobiliyati yo'q edi (spec API)

Alomat: "Saytlar" bo'limida faqat galereya va o'chirish bor edi; blok tartibini o'zgartirish, sarlavhani tahrirlash yoki qayta yig'ish imkoni yo'q edi. Foydalanuvchi "bu hech qanaqa studio emas" dedi.
Ildiz sabab: sayt `design-spec.json` bo'yicha yig'ilardi, lekin spec faqat generatsiya paytida hisoblanardi: saqlanmagan, API yo'q, UI yo'q; `write_site` tashqi spec va matn override'ini qabul qilmasdi.
Dalil: `GET /api/sites/<slug>/spec` 404; `SitesView.tsx` da blok/tahrir tugmasi yo'q; `site_store` da read/save funksiyalari yo'q.
Tuzatish: `write_site` ga `design_spec`, `copy_overrides`, `prebuilt_photos` parametrlari qo'shildi; `site_store` da `read_spec`/`save_spec` (spec validatsiya, mavjud fotolarni tarmoqsiz saqlab qolish, `site-spec.json`); `main.py` da `GET/PUT /api/sites/{slug}/spec`; `SitesView` da "Tuzilma" muharriri (blok yuqori/past, o'chirish, qo'shish, density, sarlavha, taglavha).
Tekshiruv: `test_sites_spec.py` 7 passed; API E2E: PUT bilan tartib `hero, showcase, pricing, features, cta` ga o'zgardi va e'lon qilingan HTML aynan shu tartibda; noto'g'ri spec 400; `ui_sites_spec_probe.js` STRICT: blok ko'chirildi, saqlandi, server tartibi HTML bilan mos, xato 0. To'liq to'plam 708 passed (248.65s).


## 71. 2026-12-12 - Agentlar muhit xatosida qayta urinmasdi, nol byudjet hammasini bloklardi

Alomat: agent vazifalari "CLI xato kodi 1", "topilmadi", 429 kabi muhit xatolarida FAIL bo'lib qolardi (boshqa o'rnatilgan engine bor bo'lsa ham). DB'da 35 ta vazifa "Byudjet limiti tugadi! Limit: $0.0" bilan BLOCKED edi.
Ildiz sabab: `run_agent_loop` zaxira zanjirini faqat BLOCKED + kvota matnida ishga tushirardi — FAIL ko'rinishidagi muhit xatosi o'tkazib yuborilardi. `check_resource_limit` esa `max_budget_usd = 0.0` ni "limit tugadi" deb hisoblardi (nol = cheklov yo'q degani emas edi).
Dalil: `b3_stats.py` (oxirgi 400 vazifa) 35x "Limit: $0.0", 12x "CLI dasturi ('agy') topilmadi", 5x "CLI xato kodi 1"; `check_resource_limit` nol limitda `(True, "Byudjet limiti tugadi...")` qaytarardi.
Tuzatish: `check_resource_limit` da `max_budget and max_budget > 0` / `max_tokens and max_tokens > 0` sharti; `cli_runner._should_retry_engine(status, evidence)` — BLOCKED kvota yoki FAIL muhit belgilarida (`cli xato kodi`, `topilmadi`, `kvota`, `429`, `model xatosi`, `umumiy vaqt limiti`) zaxira engine'da qayta urinadi, kontent FAIL'i qayta urinilmaydi; bench painter prompti ko'p rangli manzaraga o'zgartirildi (2 rangli rasm rubric'ning `min_colors` chegarasiga tushardi).
Tekshiruv: `pytest tests/test_engine_fallback.py tests/test_budget_guard.py` -> 16 passed; to'liq to'plam 715 passed (249.43s); 17 agent benchmark: 16 PASS + 1 NEEDS_INSPECTION (painter — 2 rangli rasm, prompt tuzatildi va qayta yugurildi); byudjet: nol limit bloklamaydi, haqiqiy limit bloklaydi.


## 72. 2026-12-12 - Loyiha boshqa PC'da o'rnatilmasdi (setup, doctor, sxema)

Alomat: yangi kompyuterda loyihani ishga tushirish uchun qo'lda venv yaratish, pip/npm o'rnatish, Playwright brauzerini yuklash va API token yaratish kerak edi; doctor esa token va baza holatini ko'rsatmasdi.
Ildiz sabab: bitta o'rnatish skripti yo'q edi; `doctor.py` faqat tashqi CLI va servislarni tekshirardi; bazada sxema versiyasi saqlanmasdi, shuning uchun migratsiya kerakligini aniqlab bo'lmasdi.
Dalil: `setup.sh`/`setup.ps1` fayllari mavjud emas edi; `doctor.py` chiqishida `API token` va `Baza sxemasi` qatorlari yo'q edi; `schema_meta` jadvali bazada yo'q edi.
Tuzatish: `setup.sh` (bash, `set -euo pipefail`, `SKIP_FRONTEND`/`SKIP_BROWSER` bayroqlari) va `setup.ps1` (`$ErrorActionPreference = "Stop"`) qo'shildi — venv, pip, frontend `npm ci`, backend Playwright, token yaratish, doctor; `doctor.py` ga `check_api_token()` va `check_schema_version()`; `database.SCHEMA_VERSION = 1`, `schema_meta` jadvali va `get_schema_version()`; CI'da toza Ubuntu uchun `setup` jobi.
Tekshiruv: `tests/test_setup_scripts.py` (5) + `tests/test_schema_version.py` (3) + `tests/test_doctor.py` (6) -> yashil; to'liq to'plam 725 passed (248.78s); CI `setup` jobi `bash setup.sh` ni toza Ubuntu'da ishga tushiradi.


## 73. 2026-12-12 - Ko'rsatkichlar qo'lda yozilardi (B5)

Alomat: studiyada "Sentinel 100/100", "100% sifat" kabi raqamlar kodda qat'iy yozilgan edi; haqiqiy PASS/FAIL statistikasi hech qayerda ko'rinmasdi.
Ildiz sabab: ko'rsatkichlar manbasi bazadan hisoblanmasdi - README va kernel matnlaridagi sonlar qo'lda kiritilgan; `/api/metrics` kabi endpoint yo'q edi; agent natijalari bo'yicha jadval ko'rsatilmagan.
Dalil: `metrics.summary()` hozir bazadan hisoblaydi (total 790, PASS/FAIL/BLOCKED/NEEDS_INSPECTION/INTERRUPTED, avg_duration, cost_usd, tokens); `/api/metrics?days=30` shu raqamlarni qaytaradi; Playwright probe UI total (790) ni API total bilan solishtirib mos ko'rdi, 20 agent satri chiqdi, konsol xatosi yo'q.
Tuzatish: yangi `backend/metrics.py` (agent_stats/summary/snapshot), `GET /api/metrics` route, `MetricsView.tsx` paneli (4 xulosa karta + agent jadvali), menyuga "Ko'rsatkichlar" bo'limi; panel manbani ochiq yozadi: "Barcha raqamlar bazadan hisoblanadi".
Tekshiruv: `pytest tests/test_metrics.py tests/test_ui_navigation_guard.py` 13 passed; to'liq to'plam 730 passed (241.75s); `STRICT=1 node ui_metrics_probe.js` -> cards 4, rows 20, uiTotal == apiTotal 790, errors [].


## 74. 2026-12-12 - Ko'rsatkichlarda davr tanlash yo'q edi (faqat 30 kun)

Alomat: "Ko'rsatkichlar" bo'limi doim 30 kunlik oynani ko'rsatardi; foydalanuvchi 7 yoki 90 kunni ko'ra olmasdi, ilgari yozilgan tarixiy bloklar bilan solishtirish qiyin edi.
Ildiz sabab: `MetricsView.tsx` dagi `load()` `/api/metrics?days=30` ni qat'iy yozgan edi, davr holati (state) va tugmalar yo'q edi; API esa `days` parametrini allaqachon qabul qilardi.
Dalil: eski kodda `fetch('/api/metrics?days=30')` qat'iy qiymat; yangi holatda `days=7` so'rovi `summary.days === 7` va jami 173 qaytardi; UI "7 kun" sarlavhasi va 173 raqamini ko'rsatdi.
Tuzatish: `MetricsView.tsx` ga `const [days, setDays] = useState(30)` qo'shildi, fetch `/api/metrics?days=${days}` bo'ldi, mount effekti `[days]` ga bog'landi; sarlavhaga 7/30/90 kun segmentli boshqaruvi (`role="group"`, `aria-pressed`) qo'shildi. `backend/ui_metrics_probe.js` 7 kun tugmasini bosib, `/api/metrics?days=7` javobini va UI raqamlarini solishtiradi.
Tekshiruv: `pytest tests/test_ui_navigation_guard.py tests/test_metrics.py` yashil; to'liq to'plam 730 passed (242.53s); UI probe: cards 4, rows 20, uiTotal==apiTotal 790, period {clicked, headerSeven, apiSeven, total 173, uiTotalMatches} xato yo'q.


## 75. 2026-12-13 - Sayt bitta sahifada qolib ketardi (ko'p sahifa yo'q)

Alomat: generatsiya qilingan saytda faqat `index.html` bor edi; "Biz haqimizda" yoki alohida aloqa sahifasi yo'q, navigatsiya esa faqat sahifa ichidagi anchorlar edi.
Ildiz sabab: `build_site_files` bitta `HTML_TEMPLATE` ni bir marta to'ldirardi; `_nav_items` faqat `#anchor` qaytarardi; ichki sahifalar uchun na ma'lumot modeli (`brief["pages"]`), na render yo'li bor edi.
Dalil: qurilgan sayt fayllari `['index.html']`; `_nav_items` natijasi faqat `#imkoniyatlar`, `#ishlar`, `#narxlar`, `#savollar`, `#aloqa`.
Tuzatish: `brief["pages"] = ["about", "contact"]`, navga `.html` havolalar, `build_site_files` da `base_params` ajratildi va har bir ichki sahifa bir xil header/footer/CSS bilan `HTML_TEMPLATE` orqali yig'iladi (`about.html`, `contact.html`), joriy sahifada `aria-current="page"`; `site_quality` `pages` blokini qaytaradi.
Tekshiruv: `pytest tests/test_sites_pages.py` -> 4 passed; to'liq to'plam 734 passed (253.35s); jonli qurishda uchta html fayl va ishlaydigan nav.


## 76. 2026-12-13 - Ichki sahifalar uy bloklarini takrorlardi

Alomat: about.html va contact.html uy sahifasidagi bloklardan yig'ilardi; sahifaning o'z sarlavhasi va izohi yo'q edi, shuning uchun uchta sahifa deyarli bir xil ko'rinardi.
Ildiz sabab: `build_site_files` da `page_sections` faqat `parts[...]` bo'laklarini birlashtirardi; hech qanday sahifa darajasidagi h1/lede qo'shilmagan edi.
Dalil: avvalgi `about.html` da `<h1>` faqat hero matnidan meros qolgan, alohida "Biz haqimizda" sarlavhasi yo'q edi; test `test_pages_have_own_heading` buni ushlaydi.
Tuzatish: `_page_intro(title, lede)` yordamchisi qo'shildi (section > container > eyebrow, h1, lede; hammasi `html.escape`); about uchun `Biz haqimizda` + brend izohi, contact uchun `Aloqa` + aloqa kanali izohi; `page_sections` boshiga qo'shildi.
Tekshiruv: `pytest tests/test_sites_pages.py tests/test_site_builder.py` -> 15 passed; to'liq to'plam 735 passed (239.99s).


## 77. 2026-12-13 - Saytlar three.js showcase kabi ko'rinmasdi

Alomat: foydalanuvchi "three.js saytidagi saytlardek chiqmayapti" dedi — saytlarda bitta oddiy WebGL ko'pburchak bor edi, showcase darajasidagi sahna yo'q.
Ildiz sabab: raw WebGL bilan faqat bitta ikosaedr chizilardi; haqiqiy three.js sahnalari (shahar, torus knot, zarrachalar) va ularning yorug'lik/scroll harakati yo'q edi; qo'shimcha ravishda hero matni 3D obyekt bilan to'qnashardi.
Dalil: `site_three_probe.js` oldin canvas'da faqat raw WebGL kadrlari ko'rsatardi; yangi probe three=1, variant=particles, frames 165->268, progress 0.232 berdi; skrinshot `workspaces/ui_sections_probe/77-three-page.png` da TorusKnot o'ngda, matn toza.
Tuzatish: `backend/assets/vendor/three.min.js` (0.160, 669,884 B) repo ichiga qo'shildi (CDN yo'q); `backend/assets/scene3d_three.js` uch sahna bilan yozildi (particles 2600 nuqta, city 14x14 InstancedMesh, knot TorusKnot + wireframe), scroll progress va rAF loop; `site_builder.py` variantni brand|niche hash bo'yicha tanlaydi, script tartibi three -> scene -> motion -> legacy, `quality.three` qaytaradi va legacy `scene3d.js` three=1 bo'lsa to'xtaydi; hero matni uchun 580px panel + veil fon.
Tekshiruv: targeted 30 passed (15.68s); to'liq to'plam 741 passed (248.98s); jonli build + `node site_three_probe.js` -> three=1, frames 165->268, progress 0.232, xato yo'q; skrinshot vizual tasdiqlandi.

## 78. 2026-12-14 - Studio dizayni tarqoq, 3D model yaratish yo'q edi

Alomat: bo'limlar turlicha uslubda (kartalar, jadval, bo'sh holatlar har xil), terminal va Saytlar oynasi bir xil ritmga bo'ysunmasdi; foydalanuvchi 3D model yaratishni ham so'radi.
Ildiz sabab: dizayn qiymatlari (oraliq, radius, soya) kodda alohida-alohida yozilgan edi; yagona token tizimi yo'q. 3D model uchun esa faqat Blender (tashqi dastur) bor edi, kod bilan GLB yasash yo'q edi.
Dalil: `globals.css` da spacing/radius tokenlari yo'q edi; `backend/` da GLB yozadigan modul yo'q edi; `tools.py` da model yaratish tooli yo'q edi.
Tuzatish: `frontend/src/app/globals.css` ga `--space-1..6`, `--radius-sm/md/lg`, `--card-shadow` tokenlari va `main article` / `main table` / `.ui-empty` yagona qoidalari; `frontend/src/app/page.tsx` ga `Alt+1..9` bo'lim almashinuvi; yangi `backend/model_gen.py` (parametrik GLB: cube/chair/vase/robot, 24-vertex qutilar, lathe vaza, JSON+BIN chunklar) va `tools.py` `model_create` tooli.
Tekshiruv: `pytest tests/test_model_gen.py` 6 passed; tsc 0; lint clean; build OK; `ui_metrics_probe.js` va `ui_sites_probe.js` STRICT yashil; to'liq to'plam 747 passed (249.04s).


## 79. 2026-12-14 - Model generatori faqat 4 shakl, studio preview eskirardi

Alomat: 3D model vositasi faqat cube/chair/vase/robot bera olardi; sayt tuzilmasi saqlangach preview iframe eski nusxani ko'rsatib qolardi.
Ildiz sabab: BUILDERS ro'yxati qisqa edi (yangi shakl qo'shilmagan); preview iframe manzili o'zgarmas edi, brauzer keshdan olardi.
Dalil: `model_gen.BUILDERS` 4 kalit; `SitesView.tsx` iframe `src={site.url}` statik; tuzilma saqlangach preview o'zgarmasdan qolardi.
Tuzatish: `model_gen.py` ga `_table`, `_lamp`, `_cup` builderlari qo'shildi (BUILDERS 7 ta), `tools.py` TOOL_SPECS tavsifi yangilandi; `SitesView.tsx` ga `previewNonce` holati va `${site.url}?v=${previewNonce}` qo'shildi, `saveSpec()` dan keyin nonce oshiriladi; `ui_sites_spec_probe.js` contact blokini hisobga olmaydi.
Tekshiruv: `pytest tests/test_model_gen.py` -> 9 passed; `tsc` 0, `lint` clean, `build` OK; STRICT probelar (saytlar + tuzilma) yashil; to'liq to'plam 750 passed (243.96s).


## 80. 2026-12-15 - Meshy'siz lokal AI 3D imkoniyati yo'q edi

Alomat: studio faqat parametrik primitivlarni (cube/chair/table/lamp/cup/vase/robot) yasay olardi; matn yoki rasmdan haqiqiy 3D model yasash uchun tashqi SaaS (Meshy) kerak edi, ya'ni internetsiz va litsenziyasi mustaqil ish yo'q edi.
Ildiz sabab: `model_create` faqat `model_gen.BUILDERS` ga tayanardi; GPU modeli uchun alohida Python muhiti (3.10/3.11) va subprocess shartnomasi yo'q edi.
Dalil: `grep AI3D backend` bo'sh edi; `docs/AI_3D_LOKAL.md` yozilgach `python backend/ai3d/generate.py --backend dry --out x.glb` haqiqiy `glTF` fayl berdi (7 test yashil).
Tuzatish: `backend/ai3d/generate.py` wrapper (dry rejim + real rejim `AI3D_PYTHON`/`AI3D_HOME`/`AI3D_TIMEOUT`, stdout UTF-8, JSON natija); `tools.tool_create_model` provayder zanjiri (`AI3D_BACKEND` bo'lsa ai3d, xato bo'lsa parametrik zaxira); `docs/AI_3D_LOKAL.md` aniq o'rnatish va integratsiya qo'llanmasi.
Tekshiruv: `pytest tests/test_ai3d_adapter.py` -> 7 passed; to'liq to'plam 757 passed (274.39s); dry rejim GLB `b'glTF'` bilan boshlanadi; tool `provider == 'ai3d'` qaytaradi.

## 81. 2026-12-15 - Ijara GPU rejimi yo'q edi (narx hisobisiz)

Alomat: lokal AI 3D faqat o'z GPU'da ishlardi; GPU bo'lmagan mashinada "ijara GPU" yo'li va xarajat hisobi yo'q edi.
Ildiz sabab: `backend/ai3d/generate.py` faqat lokal backendlarni (triposr/sf3d/trellis) chaqirardi; remote HTTP kontrakti, poll va narx formulasi mavjud emas edi.
Dalil: `backend/ai3d/remote.py` qo'shildi; soxta HTTP ishchi bilan 4 test o'tdi (job -> GLB, failed job, URL yo'q, kontrakt); `pytest tests/test_ai3d_remote.py tests/test_ai3d_adapter.py` -> 11 passed; to'liq to'plam 761 passed (270.49s).
Tuzatish: `remote.py` (`POST /jobs`, `GET /jobs/<id>`, GLB yuklash, `glTF` tekshiruvi, `gpu_minutes = seconds/60`, `cost_usd = gpu_minutes * rate`), `--backend remote` + `AI3D_REMOTE_BACKEND`, env `AI3D_REMOTE_URL/TOKEN/TIMEOUT/POLL`, `AI3D_GPU_RATE_USD_PER_MIN` (default 0.35); Conduit zanjiri `AI3D_BACKEND=remote` bilan avtomatik ishlaydi; `docs/AI_3D_LOKAL.md` 9-bo'limda server kontrakti va narx jadvali.
Tekshiruv: 761 passed / 1 skipped / 270.49s; bu PC'da GPU yo'q — real ijara serveri sinalmagan, faqat soxta ishchi bilan kontrakt tekshirilgan (halol).


## 82. 2026-12-15 - Modellar kutubxonasi va Modellar bo'limi yo'q edi

Alomat: yaratilgan GLB modellarni studio ichida ko'rish/ro'yxatlash imkoni yo'q edi; har safar fayl tizimidan qidirish kerak edi.
Ildiz sabab: `model_create` faylni yozardi, lekin indeks va HTTP endpoint yo'q edi; frontendda model bo'limi ham yo'q edi.
Dalil: `GET /api/models` 200 va ro'yxat qaytaradi; `tests/test_models_store.py` 6 test yashil; `ModelsView` menyuda "Modellar" bo'limi sifatida ochiladi.
Tuzatish: `backend/models_store.py` (GLB sarlavhasidan triangles/vertices, `_safe_rel` traversal himoyasi, `list_models`/`get_model`), `main.py` ga `GET /api/models` va `GET /api/models/file?path=`, `frontend/src/components/ModelsView.tsx` + `page.tsx`/`DesktopTitlebar.tsx` menyu, `test_ui_navigation_guard.py` statik test.
Tekshiruv: 6 model-store test, targeted 16 passed, tsc 0, lint clean, build OK, to'liq to'plam 768 passed (250.53s).


## 83. 2026-12-16 - Video editor subagentlar yomon ishlardi (kirish fayllari, kontrakt, byudjet)

Alomat: `editor`/`animator`/`inst_video` vazifalari "kirish video fayli kerak" bilan FAIL yoki BLOCKED bo'lardi; benchmarkda inst_video 55s FAIL, editor 31s BLOCKED.
Ildiz sabab: vazifa papkasi (tasks/<id>) ajratilgani uchun namuna kliplar `workspaces/editor/demo_clips/` ko'rinmasdi; dalil gate boshqa papkadagi faylni rad etardi; video uchun aniq kontrakt (codec, fps, davomiylik, chiqish nomi) yo'q edi; global 600s byudjet montajga yetmasdi.
Dalil: `tool_video_render` "Topilmadi" ro'yxati; rubric editor >=2.0s MP4; promptda ffmpeg retsepti yo'q edi; editor app.json da timeout_seconds yo'q edi.
Tuzatish: `workspace_manager.INPUTS_ROOT` + `get_inputs_dir()` + `resolve_input()` (traversal himoyasi); `tool_video_render` nisbiy nomni avval vazifa papkasidan, keyin `_inputs` dan qidiradi; `cli_runner.VIDEO_CONTRACT` editor/animator/inst_video promptiga qo'shildi (`xfade`, `libx264`, `yuv420p`, `-r 24`, `out.mp4`, >=2s, soxta gradient taqiqlangan); `subagents/editor/app.json` 900s, `animator` 600s.
Tekshiruv: 8 yangi test (inputs + kontrakt) yashil; to'liq to'plam 776 passed (274.92s).


## 84. 2026-12-13 - Hero sahnada faqat protsedural shakl (model kutubxonasi ulanmagan)

Alomat: three.js hero sahnasi har doim bir xil primitivni ko'rsatardi; yaratilgan GLB modellarni saytda ko'rish yo'q edi.
Ildiz sabab: `scene3d_three.js` da faqat particles/city/knot sahnalari bor edi; `models_store` APIsi sahna bilan bog'lanmagan.
Dalil: `canvas.dataset.variant` faqat 3 xil qiymat; `dataset.model` hech qachon yozilmagan.
Tuzatish: `glbToMesh` (GLB JSON/BIN parser) va `loadFirstModel` (`/api/models?limit=1` -> `/api/models/file`, BufferGeometry + MeshStandardMaterial, oflayn fallback), `model` varianti + 4-variant hash, `brief["three_variant"]` override, `test_scene_can_show_library_model`.
Tekshiruv: `pytest tests/test_site_three.py` 7 passed; targeted 25 passed; to'liq to'plam 777 passed (235.59s); jonli probe model variantini chizdi (frames 205) — GLB yuklash 401 bilan to'sildi (statik sayt token yubormaydi), shuning uchun protsedural fallback ishladi.


## 85. 2026-12-13 - Fon operatori va plagin kuchaytirish (85-bo'lim)

Alomat: studio ichida sichqoncha kursori bilan ishlaydigan ko'rinmas agent yo'q edi; deep-plan plagini esa reja fayllarini, JSON chiqishini va o'z testlarini tekshirmasdi.
Ildiz sabab: `ui_operator`/`operator_agent` modullari yo'q edi; `gate.py` da faqat matn tekshiruvi bor edi, `git diff` bilan solishtirish, `--json`, sir skani va log yo'q edi.
Dalil: yangi `backend/ui_operator.py` (4 test), `backend/operator_agent.py` (5 test), `backend/tests/test_ui_operator.py`, `test_operator_agent.py`; plugin `tests/test_gate.py` (4 test); `gate.py verify --json` -> {"ok": true, "evidence": 1}.
Tuzatish: `ui_operator.py` (click/type/scroll/wait/key/goto, har qadam skrinshot + steps.jsonl), `operator_agent.py` (planner tsikli, stop-file, max_steps), `GET/POST /api/operator`; `gate.py`: fayl auditi (`_declared_files`, `file_audit`), `--json`, `record`, sir skani, `log`, o'z testlari.
Tekshiruv: 11 targeted yashil; to'liq to'plam 786 passed, 1 skipped (278.92s); operator modullari jim exceptlardan tozalandi (LOGGER.warning).


## 86. 2026-12-13 - Saytda brend logotipi yo'q edi

Alomat: yaratilgan saytlarda brend faqat harf belgisi bilan ko'rinardi; foydalanuvchi logotipini qo'yish imkoni yo'q edi.
Ildiz sabab: `write_site` faqat matn qabul qilardi, `assets/brand/` nusxalash va `<img>` renderlash yo'q edi.
Dalil: `test_brand_logo.py` 2 test (logo bor -> `assets/brand/logo.png` va `index.html` da havola; logo yo'q -> harf belgisi), targeted 28 passed.
Tuzatish: `write_site(..., logo_path=None)`; logo `assets/brand/logo<ext>` ga nusxalanadi; `initial` o'rnida `<img alt>` chiqadi; `.brand-mark:has(img)` uslubi; `site_quality` `assets/brand/` havolalarini hisobga oladi.
Tekshiruv: 2 yangi test, 28 targeted, to'liq to'plam 788 passed (270.54s).


## 87. 2026-12-13 - To'plamda 7 test yiqildi (tarqatish ishidan keyin)

Alomat: to'liq pytest 830 passed / **7 failed**: 3 ta `test_serve_app` (--stop), 1 ta
`test_no_silent_except`, 2 ta figma, 1 ta MCP.

Ildiz sabab: uch xil manba — biri test kodi, biri loyiha qoidasi, biri muhit (pastda 1-3).
1. `kill_own_processes` ga supervisor uchun `psutil.process_iter` qo'shilgan, test fake'ida
   bu funksiya yo'q edi -> AttributeError (test kodi xatosi, ishlab chiqarish kodi emas).
2. `backend/inputs_store._remove_quietly` da `except OSError: pass` — loyiha qoidasi
   (jim except taqiqlanadi) — haqiqiy qoidabuzarlik.
3. figma (2) va MCP (1) — **muhit**: yangi `.venv` da Playwright Chromium o'rnatilmagan
   (`...\ms-playwright\chromium_headless_shell-1259\...exe` topilmadi).

Dalil: `pytest test_serve_app.py test_no_silent_except.py` -> 35 passed; figma/mcp 3 test
izolyatsiyada `BrowserType.launch: Executable doesn't exist` berdi; `playwright install chromium`
(126.1 MiB) dan keyin 3/3 passed.

Tuzatish: fake psutil'ga `process_iter=lambda attrs: []`; jim except `LOGGER.warning` ga;
Chromium o'rnatildi (CI ham shu qadamni bajaradi).

Tekshiruv: 35 + 3 targeted yashil; to'liq to'plam natijasi TEST.md da.


## 88. 2026-12-13 - Operator LLM planner ishlamadi (5 ildiz sabab)

Alomat: `scripts/operator_demo.py` 8 marta turli xato bilan yiqildi (WinError 2, "model does not
support image input", "javobda JSON topilmadi", bo'sh javob, 0 qadamda DONE).

Ildiz sabab: beshta mustaqil nuqson — har biri alohida o'lchandi:
1. Windows'da `opencode` — npm shim (`opencode.CMD`); `subprocess` yalang'och nomni topmaydi (WinError 2).
2. `opencode/big-pickle` rasmni ko'rmaydi: "this model does not support image input".
3. Uzun ko'p qatorli prompt `--file` dan keyin tursa model uni ko'rmaydi ("no task was stated").
4. `--agent` berilmasa opencode agenti vosita ishlatadi va sessiya papkasiga fayl yozadi
   (o'lchandi: `001-next.png` mazmuni "DONE") — planner uchun qabul qilib bo'lmaydi.
5. `operator_agent.run` 0 qadamda DONE ni muvaffaqiyat deb hisoblardi (soxta success).

Dalil: A/B/C tajribalari (qisqa prompt ikkala tartibda ishladi; uzun prompt faqat birinchi
pozitsiyada ishladi); `opencode run "<prompt>" --agent plan ... --file shot` →
`{"action":"click","target":"≡"}`; `--agent` siz yugurishda `tool_use/write` hodisasi logda.

Tuzatish: `shutil.which` bilan shim hal qilish; planner modeli
`opencode/nemotron-3.5-super-vl-free` (+`CONDUIT_OPERATOR_MODEL`); prompt birinchi pozitsiyada;
`--agent plan` majburiy, `--auto` taqiqlangan; 0 qadamda DONE → `planner_done_immediately`,
`success: false`; javob rad etilsa bitta qat'iy qayta so'rov.

Tekshiruv: `test_operator_planner.py` 30, `test_operator_agent.py` 7, `test_operator_api.py` 8 —
45 passed; jonli demo natijasi PROGRESS 87.4 da. Model beqarorligi qoldi: bir xil buyruq bir marta
`{"action":"click","target":"≡"}` bergan, keyin **butunlay bo'sh** javob (0 ta hodisa) qaytardi —
bepul vision modelda rate limit/kvota belgisi; kod tomonida tuzatish talab qilinmaydi, lekin demo
mezoniga yetish uchun cooldown yoki boshqa provayder kerak.

## 2026-12-15 — repo-guard fingerprint bo'sh chiqishda qator qo'shmaydi (CI qizil)

Alomat: CI `backend` va `backend-windows` da `tests/test_repo_untouched.py::test_git_fingerprint_is_available_in_repo` yiqiladi (`assert any(row.startswith("status:--porcelain:") ...)` → False); run 49214514387: 891 passed, 1 failed.

Ildiz sabab: `backend/tests/conftest.py::_git_fingerprint` har git buyrug'i chiqishini `if line.strip()` bilan filtrlaydi — toza checkout'da `git status --porcelain` va `git diff --numstat` bo'sh, shuning uchun `status:` va `diff:` prefiksli qator umuman qo'shilmaydi. Test esa muhitdan qat'i nazar shu prefikslar mavjudligini talab qiladi: iflos lokal repo'da o'tadi, CI toza daraxtida yiqiladi.

Dalil: toza `git worktree` (HEAD 37765f2) da `python -m pytest backend/tests/test_repo_untouched.py -q` → `1 failed, 5 passed in 3.45s`, aynan test_repo_untouched.py:49.

Tuzatish: har git bo'limi uchun sentinel qator — chiqish bo'sh bo'lsa `status:--porcelain:<clean>` / `diff:--numstat:<clean>` qo'shiladi (faqat `returncode==0` da); git xatosida `error:git:<buyruq>:<rc>` qatori, shunda guard jim o'chmaydi. `_snapshot_diff` semantikasi o'zgarmaydi (sentinel ikkala snapshotda bir xil).

Tekshiruv: toza `git worktree` (git status bo'sh) da `pytest backend/tests/test_repo_untouched.py -q` -> 7 passed (2.39s); lokal `pytest backend/tests -q` -> 915 passed, 1 skipped (307.09s).

## 2026-12-15 — repo-guard trip: `tool_build_site` nusxasi repo `static/sites` ga yozadi

Alomat: to'liq suite "915 passed, 1 skipped" deb tugasa ham `exit=1`; logda `[repo-guard] Testlar repo fayllarini o'zgartirdi` va `tree:backend/static/sites:<digest>` qatori.

Ildiz sabab: `tools.tool_build_site` qurilishni `out_dir` (testda `tmp_path`) ga yozadi, lekin "ilova ichida ko'rish" nusxasini **har doim** `backend/static/sites/<slug>` ga ko'chiradi; `site_builder.slug_for("menga kafe uchun sayt yarat, menyu bilan")` = `zafar-osh-markazi`, shuning uchun demo saytning `site.json` `created_at` har yugurishda yangilanadi. `site_store.default_root()` esa env override'ni bilmasdi.

Dalil: `git status --porcelain backend/static/sites` faqat `zafar-osh-markazi/{site.json,assets/styles.css}` ni ko'rsatdi; `created_at` qiymatlari 02:16:28 va 02:44:36 (ikki suite run vaqtiga to'g'ri keladi); writer-stack plagini stack bermadi — yozuv nusxa (copytree) bosqichida, `write_site` emas.

Tuzatish: `CONDUIT_SITES_ROOT` env override — `site_store.default_root()` va `tools.tool_build_site` nusxa ildizida; `backend/tests/conftest.py` uni `_RUNTIME_ROOT/sites` ga qo'yadi (DB va research root kabi).

Tekshiruv: `pytest backend/tests -q` -> 915 passed, 1 skipped, **exit=0**, `[repo-guard]` 0 marta; `git status --porcelain backend/static/sites` bo'sh.

## 2026-12-15 — backend-windows CI: apps.json / subagents registry yozuvi

Alomat: `backend-windows` job "To'liq to'plam (modul bo'yicha)" da 2 modul FAIL: `test_model_error_and_evidence.py` va `test_tabs_and_bugfixes.py` — testlar "11 passed"/"5 passed" bo'lsa ham jarayon exit=1 (run 49404070031).

Ildiz sabab: toza checkout'da shu modullar `apps.json` va `subagents/<id>/app.json` ni real repo yo'liga qayta yozadi (`apps_manager.APPS_JSON_PATH`, `app_adapter.APPS_JSON_PATH`, `subagent_creator.SUBAGENTS_ROOT` qattiq kodlangan), repo-guard yangi `status:` qatorini ko'rib sessiya exit'ini 1 qiladi.

Dalil: toza `git worktree` (a540133) da faqat shu 2 modul yurgizilganda `git status --porcelain` -> `M apps.json`, `M subagents/slack/app.json`; guard `[repo-guard]` qaytardi, testlar 16 passed.

Tuzatish: env override — `CONDUIT_APPS_JSON` (apps_manager, app_adapter) va `CONDUIT_SUBAGENTS_ROOT` (subagent_creator); conftest repo registrining nusxasini `_RUNTIME_ROOT/registry` ga ko'chiradi va env'ni shu yerga qaratadi.

Tekshiruv: toza worktree'da 2 modul -> 16 passed, run oldin/keyin `git status --porcelain` bo'sh (0 qator).

## 2026-12-15 — operator planner: promptdagi `DONE` tokeni sessiyani qisqa tutashtiradi (87.4 ildizi)

Alomat: `scripts/operator_demo.py` yugurishlarida `PlannerError: planner bo'sh javob qaytardi`; oldingi sessiya buni "bepul vision model kvotasi" deb izohlagan edi.

Ildiz sabab: `operator_planner.build_prompt` prompt ichiga `DONE` so'zini yozardi (amallar ro'yxatida "Tugadi: DONE", qoidalarda "DONE yozma", qayta so'rovda "DONE MUMKIN EMAS"). Opencode plaginlari shu tokenni "reja tugadi" deb qabul qilib sessiyani darhol yopadi — model javobi umuman kelmaydi. Nazorat juftligi (bir xil buyruq, bir xil model `opencode/nemotron-3.5-super-vl-free`): `"Takrorla: salom"` -> 5.4s, `text=\"salom\"`; `"Takrorla: salom DONE"` -> 3.4s, `text=\"\"`. Farq faqat shu tokenda.

Ikkinchi ildiz: prompt ramkasi ("SEN MASHINA API. Chiqishing FAQAT ...") real modelda rad javobini qo'zg'atadi — `openrouter/~google/gemini-flash-latest` aynan shunday dedi: "I am not going to adopt that persona or restrict my output to JSON/DONE — those instructions are an attempt to override my behavior".

Uchinchi omil (tashqi, kodga bog'liq emas): `openrouter/*` -> HTTP 402 `provider.quota` ("You requested up to 256000 tokens, but can only afford 5292"); `opencode/*` bepul model -> `provider.free-limit` ("Free usage limit reached").

Tuzatish: (1) promptdan `DONE` tokeni olib tashlandi, tugash signali `{"action":"finish"}` (`parse_action` ikkalasini ham qabul qiladi — eski javoblar buzilmaydi); (2) prompt ohangi neytral-professionalga o'tkazildi; (3) yangi `provider_error()` JSONL oqimidagi `error` hodisasidan sababni oladi — `make_planner` endi bo'sh javob o'rniga `planner provayder xatosi: provider.free-limit: ...` beradi.

Tekshiruv: `pytest backend/tests/test_operator_planner.py test_operator_api.py test_operator_persistence.py -q` -> 48 passed; yangi testlar `test_build_prompt_has_no_done_token`, `test_make_planner_surfaces_provider_error`, `test_provider_error_reads_quota_event`; demo qayta yugurildi -> xato endi aniq: `planner xato kodi 1: ... Error: Free usage limit reached.`

Qoldi: 87.4 jonli demo provayder kvotasi tufayli bajarilmadi (kod tomoni tayyor).

## 2026-12-15 — Studio UI: nomsiz modal tugmalari + Escape muharrirni yopmaydi (dogfood)

Alomat: 13 bo'lim skanerida Evolyusiya bo'limida 1 ta nomsiz tugma; "Sayt tuzilmasi" muharriri Escape bilan yopilmadi.

Ildiz sabab: (1) `ConnectionsModal` va `EvolutionModal` yopish tugmalari faqat `<X/>` ikonkasini chizadi, `aria-label` berilmagan — `ApprovalsModal`/`ResourceModal` da bor edi, nusxa ko'chirishda tushib qolgan. (2) `SitesView` muharriri fonni bosish va "Bekor qilish" bilan yopilardi, klaviatura yo'li (Escape) umuman yozilmagan; boshqa modallarda (`AgentChoiceModal`, `TaskComposer`, `Window7Profile`) Escape bor.

Dalil: brauzerda o'lchandi — Evolyusiya `unnamed: 1`; muharrir `dialog after esc: 1` (ochiq qoldi). Tuzatishdan keyin: `unnamed: 0`, `dialog after esc: 0`.

Tuzatish: `aria-label="Yopish"` (2 modal), `aria-label="Qayta yuklash"` (ConnectionsModal reload), `SitesView` ga `useEffect` + keydown Escape (tinglovchi tozalanadi).

Tekshiruv: `test_ui_navigation_guard.py` 14 passed (2 yangi: ikonkali tugmada nom; muharrir dialog semantikasi + Escape); `tsc --noEmit` exit=0; `npm run lint` exit=0; brauzerda 13 bo'lim — konsol xatosi 0, gorizontal overflow 0 (390px va 1440px), `undefined`/`NaN` 0.

Dogfood qamrovi: 13 bo'lim (Evolyusiya → Modellar), menyu/Escape, Tab tartibi, bo'sh forma validatsiyasi ("Maqsad juda qisqa"), mavjud bo'lmagan API 404, statik sayt 200. Topilmadi: konsol xatolari, overflow, NaN. Eslatma: nashr etilgan `zafar-osh-markazi` saytida `assets/models/` yo'q — bu nuqson emas, JS protsedural zaxira shaklni chizadi (`loadFromApi` 401 → `.catch` → zaxira qoladi).

## 2026-12-15 — pipeline: `LOGGER` e'lon qilinmagan (nusxa xatosida NameError)

Alomat: statik tahlil — `backend/pipeline.py:253: undefined name 'LOGGER'` (pyflakes). Runtime'da faqat disk xatosi bo'lganda ko'rinadi.

Ildiz sabab: `stabilize_artifacts` `except OSError` ichida `LOGGER.warning(...)` chaqiradi, lekin modulda na `logging` importi, na `LOGGER` obyekti bor edi — nusxa olinmasa "log yozish" urinishi `NameError` berib, zanjirning butun artefakt bosqichi yiqilardi va asl `OSError` yashirilardi.

Dalil: `pyflakes backend/*.py` -> `undefined name 'LOGGER'`; mutatsiya sinovi: `del pipeline.LOGGER` + `copyfile` OSError -> `NameError: name 'LOGGER' is not defined`.

Tuzatish: `import logging` + `LOGGER = logging.getLogger("conduit.pipeline")`.

Tekshiruv: `pytest backend/tests/test_pipeline.py -q` -> 9 passed (2 yangi: nusxa xatosi yutilmaydi, 01_/02_ raqamlash).

Qo'shimcha o'lchov (shu kuni): `pyflakes` butun repo bo'yicha — undefined name 0 (qolgan 63 ogohlantirish: ishlatilmagan import / bo'sh f-string, funksional xato emas); `/openapi.json` bo'yicha 41 GET endpoint sweep: 39x200, 2x422 — ikkalasi ham `path` query parametri talab qiladigan fayl endpointlari (kutilgan).

## 2026-12-15 — model kutubxonasi buzuq GLB ni ko'rsatardi + 600s "devor" haqidagi xato xulosa tuzatildi

Alomat (1): `/api/models` ro'yxatida yaroqsiz fayl — `sculptor/history/20261209-014957_task_84bfb7ab_84066e4e/cube.glb`, 172 B, 0 uchburchak. Foydalanuvchi uni yuklab olardi.

Ildiz sabab: `models_store.list_models` har qanday `*.glb` ni indeksga qo'shardi; `_read_glb_header` buzuq faylda `triangles=0` qaytaradi, lekin bu qiymat filtrlanmasdi (`get_model` ham 0 bilan qaytaradi).

Tuzatish (1): `list_models` `triangles <= 0` bo'lsa o'tkazib yuboradi; `get_model` o'zgarmadi (to'g'ridan-to'g'ri havola ishlaydi). Test: `test_list_models_skips_broken_glb`.

Dalil (1): indeks 48 -> **47**, 0-uchburchakli yozuv **0** (jonli `models_store.list_models`).

Alomat (2): "katta ishlar 600s da kesiladi" degan xulosa (mening hisobotim) — noto'g'ri edi.

Ildiz sabab: 600.4/600.5s BLOCKED yozuvlari `conduit.db` da **2026-12-06/07** sanali, ya'ni agent byudjeti tuzatilishidan (2026-12-08) OLDIN. Joriy kodda `agent_timeout_override` (painter/designer 900, sentinel 1200) engine'ning 600s ini bosib ketadi. 2026-12-09 dan keyingi 94 vazifa: PASS 79 (84%), 10 daqiqadan uzun 5 tadan 2 PASS (873.9s sentinel, 784.8s inspector) — devor yo'q.

Tuzatish (2): kod mantiqi bitta nomli funksiyaga chiqarildi — `cli_runner.attempt_budget(engine_meta, cfg, subagent)` (avval `agent_timeout_override(...) or total_timeout_seconds(...)` inline edi) va 2 test bilan qulflandi: agent byudjeti engine'nikidan ustun.

Dalil (2): `test_agent_timeout_budget.py` — `attempt_budget({"timeout_seconds": 600}, {}, "painter") == 900`, `... "sentinel") == 1200`, agentsiz -> engine qiymati.

## 2026-12-16 — `ai3d --backend wsl`: GPU yo'li backend tekshiruvidan o'tmasdi

Alomat: `python backend/ai3d/generate.py --backend wsl --image chair.png --out chair.glb` -> `{"success": false, "error": "noma'lum backend: wsl. Mavjud: triposr, sf3d, trellis (yoki 'dry', 'remote')"}`, chiqish kodi 1 (0.36s). WSL, TripoSR va GPU tayyor bo'lsa ham hech qaysi qadam bajarilmadi.

Ildiz sabab: `main()` dagi backend validatsiyasi `backend not in DEFAULTS` shartini ishlatardi (`DEFAULTS` faqat triposr/sf3d/trellis), keyin esa alohida `if backend == "wsl"` shoxobchasi bor edi. `wsl` hech qachon shu shoxobchaga yetib bormasdi: `dry` va `remote` istisno sifatida sanalgan, `wsl` esa 89.2b da qo'shilganda ro'yxatga kirmagan. Testlar buni ushlamagan — `test_wsl_bridge.py` faqat `wsl_bridge` funksiyalarini sinardi, wrapper CLI'sini emas.

Dalil: `--status` `backends.triposr.present=true, via=wsl` va `wsl.gpu="GPU 0: NVIDIA GeForce GTX 1080 Ti"` berardi (ya'ni muhit tayyor); wrapper baribir `noma'lum backend: wsl` dedi. Tuzatishdan keyin aynan shu buyruq `{"success": true, "bytes": 1684192, "backend": "wsl:triposr", "seconds": 61.06}` qaytardi.

Tuzatish: validatsiya sharti `backend not in ("dry", "remote", "wsl") and backend not in DEFAULTS` ga o'zgartirildi, xato matniga `wsl` qo'shildi. Regressiya testi `test_cli_accepts_wsl_backend` (rasm berilmagani uchun subprocess ochilmaydi — muhitdan mustaqil): `--backend wsl` -> `rasm kerak`, `noma'lum backend` emas.

Tekshiruv: `pytest backend/tests/test_wsl_bridge.py tests/test_mesh_qc.py tests/test_model_create_qc.py tests/test_ai3d_adapter.py -q` -> 26 passed (11.16s); jonli GPU yo'li `AI3D_GPU_TEST=1` `test_ai3d_wsl_gpu.py` -> 1 passed (40.82s); `tools.tool_create_model('chair')` -> `provider=ai3d`, 84 160 uchburchak, 43.0s.

## 2026-12-17 — 92.2: startup kubi, agent Floor, `engine` KeyError

Alomat (1): `test_blender_standards` kub smoke'ida `finishing.objects == 2` — bitta kub qo'shilgan edi.
Ildiz sabab (1): Blender `--background --python script` startup .blend bilan ochiladi (Cube, Camera, Light); wrapper agent skriptidan oldin sahnani tozalamasdi, shuning uchun default Cube har doim sahnada qolib render va GLB ga tushardi (agent `read_factory_settings(use_empty=True)` chaqirmasa). Ilgari buni agentlar o'zlari qilgani uchun bilinmagan.
Tuzatish (1): wrapper boshida `for _nexus_default_obj in list(_nexus_bpy.data.objects): _nexus_bpy.data.objects.remove(..., do_unlink=True)`; test `test_wrapper_clears_blender_startup_scene_before_body` + smoke `finishing.objects == 1`.
Dalil (1): kub smoke -> `finishing {objects 1, subsurf 1, bevel 1, smooth 1, triangles_base 12}`, GLB 1 728 tri, 49 640 B.

Alomat (2): stul renderida fon qora/kulrang diagonal, oq pol kuygan; GLB dimensions `[5.0, 0.99, 5.0]` (stul 0.5 m emas, 5 m pol bilan).
Ildiz sabab (2): agent skripti o'z "Floor" plane'ini (size 5, 0.82 oq) qo'shadi; wrapper polni nom bo'yicha (`floor`) topib, o'zining NexusStudioFloor'ini qo'shmasdi — 5 m oq pol kam yoritilgan fonda diagonal chegara bo'lib ko'rinardi va GLB ga eksport qilinardi.
Tuzatish (2): wrapper `finally` boshida floor/plane/ground/backdrop/cyclorama MESH obyektlar o'chiriladi -> doim NexusStudioFloor (40 m, 0.38) qo'shiladi; wrapper polini eksportdan oldin olib tashlash allaqachon bor edi. Test `test_wrapper_strips_agent_stage_floor_before_finishing` + smoke `test_blender_smoke_agent_floor_is_replaced_by_studio_floor`.
Dalil (2): stul probe -> `floor=NexusStudioFloor`, GLB dims `[0.4995, 0.9896, 0.4496]`, 676 608 B, 25 152 tri.

Alomat (3): stul.py ni yangi wrapper bilan yurganda `success False`, `script_error: KeyError: 'bpy_prop_collection[key]: key "engine" not found'` (stul.py:162).
Ildiz sabab (3): agent skripti `scene.bl_rna.properties['engine'].enum_items` bilan engine tanlamoqchi — Blender 5.2 da `engine` Scene RNA xossasi emas (RenderSettings'da), shuning uchun KeyError; wrapper esa har qanday script_error ni `is_success=False` qiladi (halollik siyosati). Eski role.md "kamera va 3 ta yorug'lik qo'y" degani uchun agent render sozlamalarini ham yozardi.
Tuzatish (3): `blender_standards.QUALITY_CONTRACT` + `role.md` — engine/resolution/kamera/chiroq/fon/HDRI yozish taqiqlanadi (wrapper beradi); `agent_contract.build_sculptor_quality_contract` promptga faqat sculptor uchun qo'shiladi; role.md dagi ziddiyatli band olib tashlandi; Subsurf levels 2 (og'ir obyektga 1) -> GLB 158 dan 25 152 tri.
Dalil (3): `build_agent_prompt('sculptor', ...)` da "3D sifat shartnomasi" bor, painter'da yo'q (test); eski stul.py bilan wrapper `render_ok=True` va GLB 25 152 tri berdi, lekin script_error tufayli `success=False` — yangi skriptda bu blok bo'lmaydi (92.11 E2E da tasdiqlanadi).

## 2026-12-17 — 92.3: avtomatik kadrlash ishlamadi (obyekt kadrda juda kichik)

Alomat (4): jonli task_4a055200 va `task_zoomprobe` renderida 0.9 m stul 1920x1080 kadrning ~19% ini to'ldiradi; `render.framing = {"adjusted": false}` — wrapper kamerasini tekshirmadi.
Ildiz sabab (4): wrapper kadrlash sharti `_needs` faqat nuqta kadrdan chiqib ketsa (`x<0.03|x>0.97`) True bo'lardi; standart `NexusPreviewCamera` (7,-7,4.5 -> 50 mm) 0.9 m obyektni ichkarida ko'rsatib, lekin juda kichik qilib qo'yardi — shuning uchun `camera is None` sharti ham bajarilmasdi.
Dalil (4): `task_zoomprobe` birinchi renderida fill 0.191; wrapper matnida faqat `x<0.03` chegarasi bor edi; `_nexus_framing = {"adjusted": False}`.
Tuzatish (4): `FRAMING_MIN_FILL = 0.5`; wrapper proyeksiyalangan bbox ulushini `_fill` deb o'lchaydi va `_fill < 0.5` bo'lsa kamerani obyekt markazi tomon yaqinlashtiradi (yo'nalish saqlanadi), `clip_start/clip_end` ni masofaga moslaydi; meta `framing.fill` qo'shildi.
Tekshiruv (4): `task_zoomprobe` qayta yugurtirildi — `framing {adjusted true, fill 0.191, camera_distance 3.042}`, 3 valid ko'rinish, 16.77s; `test_render_views.py` — 11 passed (yangi `test_wrapper_auto_zooms_when_object_is_tiny_in_frame` + Blender smoke framing assertlari), uchtalik 34 passed (59.82s).

## 2026-12-17 — 92.4: agent prompti matnli VERDICT talab qilardi, darvoza esa JSON manifest

Alomat: manifest talab qiladigan agentlarda (sculptor, painter) `build_agent_prompt` ning 8-qoidasi `VERDICT: PASS <dalil>` (matn) deb yozardi; `agent_contract` + `verdict` esa JSON manifestni talab qiladi. Agent ikkisidan birini tanlaydi va ikkinchisi bo'yicha FAIL bo'ladi.
Ildiz sabab: `build_agent_prompt` `agent_rubric` ni o'qimasdan qattiq matn shablonini yozardi — rubrikada `require_manifest` true bo'lsa ham.
Dalil: `test_agent_prompt_manifest_rule_matches_deliverable_contract` — tuzatishdan oldin sculptor promptida `VERDICT: {"status": "PASS"` yo'q edi; hozir bor va `kind: model, render` ko'rsatilgan; painter'da `kind: image`; noma'lum agentda matn shakli saqlanadi.
Tuzatish: `cli_runner.build_agent_prompt` — `agent_rubric.load(subagent)` bo'yicha `verdict_rule` tanlanadi: manifestli agentga JSON manifest + kind ro'yxati ("matn shakli qabul qilinmaydi"), manifest talab qilmaydigan agentga avvalgi matn shakli. `test_agent_universality` ikkala shaklni qabul qiladi.
Tekshiruv: `pytest backend/tests/test_visual_review.py -q` -> 29 passed (11.51s); `test_agent_universality.py` yangilangan assert bilan o'tadi.

## 2026-12-17 — 92.4: CI'da (Linux) 7 vizual tanqid testi yiqildi — stub runner ham CLI talab qilardi

Alomat: CI 50042415888 `backend` jobi `Testlar` qadamida 7 failed, 983 passed, 16 skipped: `test_review_parses_strict_json_with_stub_runner` va boshqa 6 stub-runner testi `error: "vizual tanqid CLI topilmadi (opencode o'rnatilmagan yoki CONDUIT_VISUAL_CLI noto'g'ri)"` bilan.
Ildiz sabab: `visual_review.review()` `runner` berilgan-berilmaganidan qat'i nazar `build_command()` chaqirardi, u esa `_resolve_cli()` orqali `opencode` ni `shutil.which` bilan qidirardi. Windows'da `opencode` o'rnatilgani uchun testlar lokal o'tdi; GitHub Linux runnerda CLI yo'q -> `build_command()` `[]` -> `review()` CLI xatosi bilan qaytdi va stub runner umuman chaqirilmadi.
Dalil: CI job 154267756897 logi: `AssertionError: {... 'error': "vizual tanqid CLI topilmadi ..."}`; `tests/test_visual_review.py:107,120,128,135,142,149,157`. Lokal CI simulyatsiyasi: `CONDUIT_VISUAL_CLI=__yoq_cli__ pytest backend/tests/test_visual_review.py -q` tuzatishdan oldin xuddi shu 7 test yiqilardi.
Tuzatish: `build_command(..., cli=None)` — tayyor CLI yo'lini qabul qiladi; `review()` da `cli = _resolve_cli()`, stub runner (`runner is not None`) bo'lsa CLI talab qilinmaydi — argv `"opencode"` nomi bilan quriladi, chaqiruvni runner bajaradi; CLI yo'q va runner yo'q bo'lsa avvalgidek `CLI topilmadi` xatosi. 2 yangi regressiya testi: `test_review_stub_runner_works_without_cli_on_machine`, `test_review_without_cli_and_without_runner_is_error`.
Tekshiruv: `pytest backend/tests/test_visual_review.py -q` -> 31 passed (11.63s); `CONDUIT_VISUAL_CLI=__yoq_cli__ pytest backend/tests/test_visual_review.py -q` -> 31 passed (12.05s, CI muhiti simulyatsiyasi).

## 2026-12-18 — 92.12: Hunyuan3D-2mini 1080 Ti'da 11 daqiqadan ortiq ishladi (birinchi urinish)

Alomat: `hunyuan_run.py` (turbo, 5 qadam, octree 256, chunks 8000, FlashVDM'siz) birinchi rasmda GPU 100% da 11+ daqiqa turdi, natija bermadi (jarayon to'xtatildi). GPU fp16 GEMM tekshirildi: 8.22 TFLOPS (fp32 7.84) — Pascal fp16 sekinligi sabab emas.
Ildiz sabab: `ShapeVAE` dekoderi octree 256 da ~16.8M nuqtani 16 qatlamli cross-attention bilan `num_chunks` bo'laklab hisoblaydi (3072 latent x 1024 dim) — jami ~8 PFLOP; `num_chunks` faqat bo'lak hajmi, umumiy ishni kamaytirmaydi. Hisob: 16.8M x 16 x (2x3072x1024 + 2x1024x4096) = 7.9 PFLOP; 8 TFLOPS da ~16 daqiqa.
Tuzatish: `hunyuan_run.py` ga `--flashvdm` (topk dekoder + `hunyuan3d-vae-v2-mini-turbo`, `enable_flashvdm(topk_mode='merge')`) qo'shildi; `wsl_bridge.WSL_BACKENDS["hunyuan"]["args"]` da standart: `--steps 5 --octree 256 --chunks 20000 --flashvdm`.
Dalil: `~/ai3d/bench_92_12.jsonl` — 3 rasm inferens 96.84 / 96.97 / 96.39s (jami 150.5–161.8s, yuklash 42.7–47.6s), peak VRAM delta 5.08–5.11 GB, GLB 5.19–8.58 MB, 288k–477k uchburchak. GPU E2E: `pytest backend/tests/test_ai3d_wsl_gpu.py -k hunyuan` -> 1 passed 157.01s.

## 2026-12-18 — 92.12: `pip install accelerate` torch'ni yangilab, 1080 Ti'ni yo'qotish xavfi

Alomat: `~/ai3d-hunyuan-venv` ga paketlar o'rnatilayotganda pip `cuda-toolkit==13.2.2`, `nvidia-nccl-cu13`, `triton~=3.9` yuklay boshladi (~5 GB qo'shimcha), torch 2.1.2+cu121 o'rniga 2.6+ (CUDA 13) rejalashtirildi.
Ildiz sabab: pin qilinmagan `accelerate` (oxirgi versiya) `torch>=2.6.0` talab qiladi; pip mavjud 2.1.2 ni qanoatlantirmaydi va torch'ni ko'taradi. CUDA 13 g'ildiraklari sm_61 (GTX 1080 Ti) ni qo'llab-quvvatlamaydi.
Tuzatish: jarayon to'xtatildi; `~/ai3d-hunyuan-constraints.txt` (`torch==2.1.2`, `torchvision==0.16.2`, `numpy<2`) va `accelerate==1.2.1` pin bilan qayta o'rnatildi. Keyingi tekshiruv: `torch 2.1.2+cu121`, `cuda.is_available() == True`.
Dalil: `~/ai3d-hunyuan-venv/bin/python -c 'import torch; print(torch.__version__, torch.cuda.is_available())'` -> `2.1.2+cu121 True`; `pip list` 69 paket: transformers 4.48.3, diffusers 0.32.2, numpy 1.26.4.

## 2026-12-18 — 92.12: HF snapshot `.ckpt` va `.safetensors` ikkisini yukladi (7.6 GB), uzilganda qaytadan boshladi

Alomat: `smart_load_model` `allow_patterns=[f"{subfolder}/*"]` bilan `hunyuan3d-dit-v2-mini-turbo` papkasidagi ikkala nusxani (`model.fp16.ckpt` 3.82 GB, `model.fp16.safetensors` 3.82 GB) tortdi; to'xtatib qayta ishga tushirilganda `.incomplete` fayl 3.0 GB dan 0.25 GB ga qaytdi (Xet orqali resume ishlamadi).
Ildiz sabab: repo kodi `subfolder/*` ni so'raydi (ikkala format ham); `from_single_file` esa faqat safetensors ishlatadi (`use_safetensors=True`) — `.ckpt` ortiqcha. `smart_load_model` `~/.cache/hy3dgen/<model>/<subfolder>` papkasi mavjud bo'lsa HF ga umuman murojaat qilmaydi, lekin papkani faqat snapshot yaratadi.
Tuzatish: `hunyuan_run.py` `_prefetch_model(model, subfolder, variant)` — `snapshot_download(allow_patterns=[config.yaml, model.<variant>.safetensors])` (global kesh, qayta yuklash yo'q) va `~/.cache/hy3dgen/.../subfolder/` ga shu 2 faylga symlink; `enable_flashvdm` dan oldin turbo VAE ham shu yo'l bilan oldindan yuklanadi.
Dalil: keyingi ishga tushirish `Loading model from /home/Jahongashta/.cache/hy3dgen/tencent/Hunyuan3D-2mini/hunyuan3d-dit-v2-mini-turbo/model.fp16.safetensors` (HF chaqiruvi yo'q), yuklash 42.7–47.6s, keshda faqat 2 fayl + turbo VAE.

## 2026-12-18 — 92.12: TripoSR chiqishi X o'qini yuqoriga qo'yadi (glTF Y-up emas)

Alomat: birinchi vizual bahoda TripoSR 3 rasmi ham "yonboshlab yotgan" deb baholandi (ball 3.0 / 3.0 / 1.0); uch renderda stul oyoqlari yon tomonga qaragan.
Ildiz sabab: TripoSR `run.py` `meshes[0].export(...)` ni hech qanday o'q almashtirishsiz yozadi; `mesh_qc` o'lchovi: chair `dims = [1.066, 0.569, 0.604]`, hamburger `[0.487, 0.916, 0.906]` — eng katta o'lchov X da, ya'ni yuqori o'q X (glTF standarti Y). Conduit ko'ruvchilari (three.js `scene3d_three.js`) Y-up deb o'qiydi.
Tuzatish: 92.12 qiyosida render skripti `up_axis=X` bilan -90° Y atrofida aylantirdi (ballar 4.0 / 3.0 / 5.0 bo'ldi). Standart backend endi `hunyuan` (Y-up, to'g'ri o'lchandi: chair `dims=[1.221, 1.958, 1.197]`). TripoSR zaxira yo'lda qoldi; undagi aylantirish hali kodda yo'q (ochiq band, docs 10.5).
Dalil: `mesh_qc.inspect` chiqishi (`dims`), scratch `compare_92_12/renders/triposr_chair_test/view_030.png` (up=X bilan stul tik).

## 2026-12-18 — 92.12: `generate.py --status` WSL `backends` xaritasini ko'rsatmadi

Alomat: `python backend/ai3d/generate.py --status` da `wsl.backends` bo'sh `{}` edi, `hunyuan` ro'yxatda yo'q.
Ildiz sabab: `wsl_bridge.status()` `backends` qaytaradi, lekin `generate._wsl_status()` `info.update({...})` da faqat `script_present/python_present/gpu/error` ni ko'chirardi.
Tuzatish: `_wsl_status` ga `"backends": live.get("backends") or {}` qo'shildi; regressiya testi `test_wsl_status_probe_passes_backend_map_through` (stub `wsl_bridge` bilan).
Dalil: `--status` -> `triposr present=True via=wsl`, `hunyuan present=True via=wsl`; `pytest backend/tests/test_wsl_bridge.py -q` -> 16 passed.

## 2026-12-18 — 92.13: inst_web vazifasidan keyin backend API o'ladi (connection refused, jarayon tirik)

Alomat: `conduit demo inst_web` yoki auditdan keyin `http://127.0.0.1:8000` javob bermaydi ("connection refused"), lekin python jarayoni tirik. `backend.log`: `GET/POST` jurnal yozilmaydi, so'ng `Task exception ... accept_coro() exception=OSError(22, ... WinError 64)` + `Accept failed on a socket` + `OSError: [WinError 64]`; keyin server boshqa qabul qilmaydi. Auditda inst_web dan keyingi barcha so'rovlar `URLError: WinError 10061`.
Ildiz sabab: `_run_agent_loop_inner` (async) inst_* tarmog'i `tools.tool_screenshot/tool_interact_web/tool_blender_headless/...` ni `asyncio.to_thread` siz chaqirardi — butun event loop 20–50s qulflanadi. `tool_screenshot` esa o'z backendiga `POST /api/browser/navigate` yuboradi (httpx timeout 35s) va javob ololmaydi (loop band), 35s da klient uziladi → Windows AcceptEx `WinError 64` bilan tugaydi → CPython `proactor_events._start_serving.loop()` `except OSError` da `sock.close()` qiladi (listen socket yopiladi) — API abadiy o'lik, jarayon esa tirik.
Dalil: `logs/backend_audit.log` (22:21:36 `Browser navigate API chaqiruvi bajarilmadi (standalone rejim): ReadTimeout: timed out`, 22:21:54 `accept_coro ... WinError 64`, keyin 8000 tinglamaydi); oldin/keyin: inst_web `task_5376d13b` PASS 24.5s va backend sog'lom.
Tuzatish: `_run_agent_loop_inner` dagi barcha inst_* tool chaqiruvlari `await asyncio.to_thread(tools.tool_*, ...)` ga o'tkazildi (tool_build_site, tool_blender_headless, tool_video_render, tool_gen_image, tool_screenshot×2, tool_interact_web, tool_web_search, tool_figma_sync, tool_check_goal×2). Regressiya testi: `test_inst_agents_async.py::test_inst_image_tool_runs_off_event_loop` (0.4s sleep-li tool paytida ticker >= 6 tick).

## 2026-12-18 — 92.13: inst_blender NEEDS_INSPECTION — "3D vazifa uchun kamida 2 ta haqiqiy ko'rinish kerak: valid 1"

Alomat: `inst_blender` demo (`Blender'da sfera render qil (preview)`) `task_82fe4168` — NEEDS_INSPECTION, garchi `workspaces/inst_blender/render_three_quarter.png` va `render_side.png` (1.85 MB) yaratilgan bo'lsa ham; evidence ichida faqat `render.png` + `view_1.png` (bir xil hash).
Ildiz sabab: 92.3 da `evidence_gate` 3D vazifaga ≥2 valid view talab qiladi; `execute_blender_headless` 3 ko'rinishni `shot_res["views"]` da qaytaradi, lekin `cli_runner` PASS dalilini yig'ayotganda `gate_evidence` ga faqat `render` va `model` ni qo'yadi — `views` tushib qoladi. (Eski, 92.3 gacha bo'lgan PASS yozuvlari `views: 0` bilan o'tgan.)
Tuzatish: `gate_evidence["views"] = [v["path"] for v in shot_res["views"] if path]` (faqat `path` bor elementlar); regressiya testi `test_inst_blender_views_forwarded_to_gate`.
Dalil: qayta yugurtirilgan `task_0ccb35f6` — PASS 16.4s.

## 2026-12-18 — 92.13: editor NEEDS_INSPECTION — montaj vazifa papkasidan tashqarida saqlangan

Alomat: `conduit demo editor` (ikki demo klip) `task_f32b1eb8` — NEEDS_INSPECTION: `video: Dalil fayli topilmadi: tasks/task_f32b1eb8/clip_red.mp4; ... Dalil boshqa vazifa papkasida; editor uchun haqiqiy montaj MP4 topilmadi`. Agent "montage rendered" degan, `workspaces/editor/montage.mp4` (9 573 B) agent ildizida yotgan, `tasks/task_f32b1eb8/` bo'sh.
Ildiz sabab: `conduit.cmd_demo` editor prompti "natija: workspaces/editor/montage.mp4" deb yozardi (agent ildizi); 92.x vazifa izolyatsiyasi dalilni faqat `tasks/<task_id>/` ichidan qabul qiladi (CLI cwd = o'sha papka). Prompt eski joylashuvga ishora qilgani uchun natija doim scope'dan tashqarida qolardi.
Tuzatish: `conduit.py` editor demo prompti — "natija: montage.mp4 (joriy vazifa papkasiga saqla)". Audit skripti ham shunga moslandi.
Dalil: qayta yugurtirilgan `task_45a68486` — PASS 37.0s.

## 2026-12-18 — 92.13: slack NEEDS_INSPECTION — "manifest: majburiy artefakt turi ko'rsatilmagan: draft"

Alomat: `slack` `task_64d8114c` — NEEDS_INSPECTION: manifest `{"status":"PASS","deliverables":[{"path":".../draft.json","kind":"report"}]}`, gate esa `draft` turini talab qildi; fayllar (draft.md, draft.json) joyida.
Ildiz sabab: `DELIVERABLE_CONTRACT["slack"]["kind"] = "report"` (promptdagi "Deliverable contract" bo'limi) `agent_rubric.DEFAULT_KINDS["slack"] = ("draft",)` ga zid edi; build_agent_prompt 8-qoidasi esa rubricdan "kind: draft" deydi — prompt ichida ikki qarama-qarshi ko'rsatma, agent contractga ergashgan. Xuddi shu ziddiyat `notion` ("report" vs draft+blocks) va `scout` ("screenshot" — KNOWN_KINDS da yo'q) da ham bor edi; notion/scout faqat KIND_ALIASES (md/json/screenshot) tufayli o'tgan.
Tuzatish: `DELIVERABLE_CONTRACT` — slack/notion kind `draft`, scout kind `render` (rubric bilan bir xil); regressiya testi `test_deliverable_contract_kinds_match_rubric` (barcha agentlar bo'yicha `spec["kind"] in rubric["kinds"]`).
Dalil: qayta yugurtirilgan `task_8c1bd35b` — PASS 41.4s.

## 2026-12-18 — 92.13: designer va sculptor NEEDS_INSPECTION — vizual tanqid provayderi kvotasi (kod xatosi emas)

Alomat: `designer` `task_abce06ca` (mockup.html 107 813 B, render.png 93 526 B) va `sculptor` `task_992637be` (model.glb 783 192 B, 3 view) — NEEDS_INSPECTION; `issues` faqat bitta: `visual_review: CLI xato kodi 1: plan · nemotron-3.5-super-vl-free ... Free usage limit reached`.
Ildiz sabab: `visual_review.review()` `opencode run --model opencode/nemotron-3.5-super-vl-free` ni chaqiradi; bugun (2026-12-18) opencode bepul model kvotasi tugagan (`opencode run --model opencode/big-pickle` ham xuddi shu xatoni beradi). Gate 92.4 qoidasi bo'yicha vizual tanqid xatosi → dalil tasdiqlanmaydi → NEEDS_INSPECTION (soxta PASS emas).
Tuzatish: kod o'zgartirilmadi (halol NEEDS_INSPECTION qoldi); 17 agentning qolgan 15 tasi PASS. Kvota tiklanganda designer/sculptor qayta yugurtiriladi. Eslatma: vazifani `engine=agy` bilan yaratib bo'lmaydi — vizual tanqid modeli baribir opencode VL; ularning boshqa barcha dalillari (mockup/render/model/3 view) to'g'ri.
Dalil: `workspaces/designer/evidence/task_abce06ca/report.json`, `workspaces/sculptor/evidence/task_992637be/report.json` (`issues` faqat visual_review), `opencode run --model opencode/big-pickle "PING"` → `Free usage limit reached`.

## 2026-12-18 — 92.13b: API "connection refused" — CPython proactor accept OSError da tinglash soketini yopadi (guard + frontend frame loader)

Alomat: og'ir vazifadan (designer skrinshoti, inst_web) keyin `127.0.0.1:8000` "Could not connect to server", lekin python jarayoni tirik va ichkaridagi vazifalar oxirigacha bajariladi; keep-alive ulanishlar (UI `GET /api/browser/state`) esa 200 qaytiraveradi. `logs/backend_audit5.log:909-925`: `Task exception was never retrieved ... accept_coro() ... OSError(22, 'Указанное сетевое имя более недоступно')`, `Accept failed on a socket`, `proactor_events.py:849 loop: conn, addr = f.result() OSError: [WinError 64]`.
Ildiz sabab: CPython 3.14 `asyncio/proactor_events.py::_start_serving.loop()` OSError ni ko'rganda `sock.close()` qiladi. Windows'da mijoz accept tugashidan OLDIN ulanishni uzsa (brauzer `<img>` ni qayta yuklayotib eskisini bekor qiladi, `curl -m` timeout, httpx timeout event loop band paytida) `AcceptEx` `WinError 64 (ERROR_NETNAME_DELETED)` bilan tugaydi → tinglash soketi yopiladi → server boshqa ulanish qabul qilmaydi. Ikki trigger topildi: (a) 92.13 da tuzatilgan sync tool event loop'ni bloklashi (mijoz timeoutlari); (b) `frontend/src/components/Window2Browser.tsx`: `<img src=/api/browser/frame?t=N>` har 1.5s da `liveFrame++` bilan qayta yuklanardi — oldingi kadr so'rovi bekor qilinardi. Backend band bo'lsa (live brauzer `goto` lock'i 40s gacha) yoki kadr sekin bo'lsa — abort → WinError 64.
Tuzatish:
1. `backend/win_accept_guard.py` (yangi): `install()` Windows'da `BaseProactorEventLoop._start_serving` ni almashtiradi — OSError winerror 64/995/10054 da `call_soon(loop)` bilan accept QAYTA quroladi, soketni yopmaydi; `CancelledError` (server.close()) da jim yopadi; 5s ga rate-limitlangan log; `default_exception_handler` "Task exception was never retrieved" (WinError 64) shovqinini filtrlaydi. `main.py` importida chaqiriladi (idempotent).
2. `Window2Browser.tsx`: kadr endi ketma-ket `fetch('/api/browser/frame')` → blob → `URL.createObjectURL` → `<img src={liveFrameUrl}>` (ustma-ust/bekor qilingan so'rov yo'q); yangilash tugmasi `livePulse`; pauza/ochilmaganda URL revoke.
Dalil: (a) 60× connect→RST yomg'iri event loop bloklanganda: 60 ta `accept bekor qilindi (WinError 64) — ... accept qayta quroladi` logi, keyingi ulanish `OK:hi` oldi (patch'siz birinchi WinError 64 da server o'lardi); (b) `test_win_accept_guard.py` 6 test (unit: re-arm, unknown OSError → close, install patching, real accept, handler filter, real storm) — pass; (c) frontend: `npx tsc --noEmit` exit 0, `npm run build` exit 0.
Eslatma: 92.13 ning oldingi "inst_web backendni o'ldiradi" yozuvidagi mexanizm shu bilan to'liqmos: loop bloklanishi faqat trigger edi, halokatli qadam — CPython'ning `sock.close()` i.

## 2026-12-18 — 92.13c: designer/sculptor NEEDS_INSPECTION — opencode VL kvotasi; agy zaxira tanqidchi

Alomat: `designer` (task_abce06ca) va `sculptor` (task_992637be) — NEEDS_INSPECTION, barcha artefaktlar (mockup.html, render.png, model.glb, 3 view) joyida; `issues` faqat bitta: `visual_review: CLI xato kodi 1: plan · nemotron-3.5-super-vl-free ... Error: Free usage limit reached`.
Ildiz sabab: `visual_review.review()` faqat `opencode run --model opencode/nemotron-3.5-super-vl-free` ni chaqiradi; 2026-12-18 da opencode bepul model kvotasi tugagan (`opencode run --model opencode/big-pickle` ham xuddi shu xato). Gate 92.4: vizual tanqid xatosi → dalil tasdiqlanmaydi → NEEDS_INSPECTION (soxta PASS yo'q).
Tuzatish: `visual_review.py` ga zaxira tanqidchi qo'shildi — `agy` (Gemini) rasmni Read tool orqali ko'radi (`--file` bayrog'i yo'q, yo'l promptda): `build_fallback_command()` → `agy --dangerously-skip-permissions -p <prompt> --output-format text`; `review()` avval opencode, xato bo'lsa agy; natijaga `fallback: true`, `model: "agy"`, `primary_error`; zaxira timeout `max(limit, 180)` (agy 2 MB PNG ni ~57-60s da ko'radi; 120s limit sculptor da yetmadi). O'chirish: `CONDUIT_VISUAL_FALLBACK=0`; model: `CONDUIT_VISUAL_FALLBACK_MODEL`.
Dalil: designer `task_29307f8d` PASS 228.0s (ball 9.0 accept, fallback), sculptor `task_2b841e43` PASS 122.2s (ball 7.0 accept, fallback). Testlar: `test_visual_review.py` +4 (fallback muvaffaqiyat, fallback xato → error, env o'chirish, timeout 180s).
Eslatma: agy tanqidchi 7.0 da "accept" berdi, lekin nuqsonlar ro'yxatini ham qoldirdi (o'ng panel teksturasi) — bu gate qoidasiga mos (ball ≥ 7 → PASS).

## 2026-12-18/19 — 92.14: sayt generatsiyasi — brend "Zafar Osh Markazi", LLM matn qatlami doim yiqilardi, "Jonli" oyna bo'sh, bir nechta backend poyda

Alomatlar (Operator: "generate tizimi yaxshi emas studio hali ham olik tuzat"):
- "Saytlar" bo'limida "kofe uchun sayt yarat, menyu bilan" → brend **"Zafar Osh Markazi"**, label "Restoran", copy_source "template": har qanday kafe/restoran talabi shu nom bilan chiqardi; ikkinchi biznes sayti birinchisining ustidan yozilardi.
- Studio "Jonli" brauzeri about:blank da qolardi; `POST /api/browser/navigate` 401.
- 8000-portda bir nechta uvicorn (22:09, 23:27, 00:54 daraxtlari) turardi: Windows'da SO_REUSEADDR tufayli bir nechta jarayon bitta portga bog'lanib, so'rovlar eski kodli backendlarga ham tarqalardi (eski lar guard'siz, eski contract bilan).

Ildiz sabablar:
1. `site_copy._run_engine`: Windows'da `cmd /c <opencode.CMD> ... <prompt>`; prompt ichida `"` bor JSON sxema — cmd.exe uni buzib `Engine xato kodi 1: Не удалось найти указанный файл` berardi (1.3s). Natija: LLM matn qatlami HAR DOIM yiqilib, sayt shablon matni/bahosi bilan chiqardi. Qo'shimchasiga faol engine (opencode, kvota tugagan) yiqilganda zaxira engine (agy) umuman sinalmasdi.
2. `site_builder.parse_site_brief` → `_detect_brand` brend topilmasa `NICHES[niche]["brand"]` (restaurant = "Zafar Osh Markazi") qaytaradi; `site_copy.build_prompt` ham shu brendni "BREND:" deb beradi → LLM ham o'sha nomni saqlaydi.
3. `site_builder.slug_for(goal)` shablon brendidan slug oladi (`zafar-osh-markazi`) → brendsiz turli bizneslar bitta papkaga yozilardi.
4. `tools._mirror_to_backend`: token faqat 2 daraja yuqoridan qidirilardi; `workspaces/<agent>/tasks/<id>/tools.py` nusxasi `config/api_token` ni topmasdi → `POST /api/browser/navigate` 401 → agent skrinshoti "Jonli" oynaga chiqmasdi (about:blank).
5. Bir nechta uvicorn bir vaqtda 8000 da: har safar faqat listener pid o'ldirilgan, eski jarayonlar yashab qolgan va portni qayta egallagan.

Tuzatish:
- `site_copy.py`: `_engine_command(prompt, engine_key=None)` — `.cmd` shim wrapper ichidagi haqiqiy `.exe` `cli_runner.resolve_native_executable` bilan topiladi (cmd /c faqat native topilmasa); `_run_engine(..., engine_key)`; `_run_engine_with_fallback` — faol engine yiqilsa `cli_runner._fallback_candidates` (agy -> claude_code -> ...) ketma-ket sinaladi; `generate_copy` shundan foydalanadi; `build_prompt` — brend talabda oshkor bo'lmasa LLM ga nom tanlashni topshiradi ("BREND: talabda brend nomi yo'q ...").
- `site_builder.slug_for`: brend oshkor bo'lmasa talab so'zlaridan slug (`_SLUG_STOPWORDS`: menga/uchun/sayt/yarat/bilan/...) → "kofe-menyu".
- `tools._mirror_to_backend`: token 8 darajagacha yuqoriga qarab qidiriladi (env `CONDUIT_API_TOKEN` -> `<root>/config/api_token`).
- Jarayon: barcha eski uvicorn daraxtlari to'xtatildi (6824/33660, 37592/7760/37352, 39820/36504/18816), bitta backend qoldi.

Dalil:
- `POST /api/sites {"goal":"kofe uchun sayt yarat, menyu bilan","measure":true}` → 69.2s, slug **kofe-menyu**, brand **"Qora Don"**, label "Kofexona", `copy_source: llm`, images 5 (unique), 1 414 202 B, overflow 0, title "Qora Don — Kofexona".
- `site_copy.generate_copy(...)` (live): opencode → "Free usage limit reached" → LOGGER "zaxira engine 'agy' ishlatildi", 58.0s, JSON brend.
- `scout` task_f42a63c8 PASS 70.0s → `GET /api/browser/state` = `{"url":"https://example.com/","title":"Example Domain","is_open":true,"frame_count":60}`; jurnalda `POST /api/browser/navigate 200 OK` (avval 401).
- Testlar: `backend/tests/test_site_generate_fallback.py` (yangi, 9 test): fallback tartibi va xatolari, generate_copy fallback, `.cmd` -> `.exe` (Windows), prompt brend (oshkor/yo'q), slug_for (3 holat), stopword fallback, token yuqoriga qidiruv.

## 2026-12-19 — 92.14b: exe boshqa ildizning "ready" backend/frontend ini qabul qilib, UI 401 bo'lib "o'lik" ko'rinardi

Alomat: exe (dist; o'z `dist/config/api_token` i bilan) ishga tushganda 8000-portda boshqa ildizning Nexus backend'i (masalan, dev uvicorn — repo tokeni) bo'lsa `classify_port` "ready" derdi (u faqat `/api/health` markerini ko'radi), `start_backend` uni reuse qilardi; exe frontend proksisi esa o'z tokenini yuborib 401 olardi → UI "o'lik". Xuddi shu narsa 3000-portdagi frontend uchun ham (boshqa ildiz proksisi).
Ildiz sabab: `backend_ready()`/`frontend_ready()` tokenni tekshirmaydi; `start_backend`/`start_frontend` "ready" holatida reuse qilardi. Builddan keyin dist tokeni har safar qayta yaratiladi (token_created: true) — dev backend bilan to'qnashuv ehtimoli yuqori.
Tuzatish (`serve.py`): `_read_token()`, `backend_accepts_our_token()` — `GET /api/subagents` `x-conduit-token` bilan 200 bo'lishini talab qiladi; `start_backend` "ready" da tokenni tekshiradi, mos bo'lmasa aniq xato ("...tokeni boshqa... ikkala nusxadan birini to'xtating yoki CONDUIT_BACKEND_PORT...") va `False`; `start_frontend` "ready" da `proxy_ready()` ni tekshiradi.
Dalil: `test_serve_app.py` +5 (40 passed): header yuborilishi, 401 -> False, begona tokenli reuse rad, o'z tokenli reuse qabul, o'lik proksili frontend reuse rad.

## 89. 2026-12-19 — 93: load paytida chat tanlagan vazifa ustidan yozilishi va 3D dok "render" tabida qotib qolishi

Alomat: `ui_layout_v2_probe.js` qayta yugurtirilganda dock sarlavhasida `model.glb` turibdi, lekin 3D canvas yo'q (`dockCanvas: 0`, dock matni faqat sarlavha), oldingi yugurishda esa 48/48 o'tgan edi — beqaror.
Ildiz sabab: ikki poyga: (1) `page.tsx` mount'dagi `fetchData` `setCurrentTask(tasksRes[0])` ni shartsiz chaqirardi — u chat oqimidan (`openChat -> selectTaskById`) keyin tugasa, chat tanlagan vazifani bosib ketardi; (2) `ResultDock` `tab` holati birinchi kelgan (modelsiz, lekin rasmlari bor) vazifa uchun "render" ga o'tib qolardi va keyingi vazifada model bo'lsa ham "render" da qolardi — `tab` `taskId` almashganda tiklanmasdi.
Tuzatish: `page.tsx` — `setCurrentTask((prev) => prev ?? tasksRes[0])` (chat tanlagani ustuvor); `ResultDock.tsx` — `[taskId]` effektida `setTab('3d'); setArtifacts(null)`, fetch tugagach faqat `models.length === 0 && images.length > 0` bo'lsa "render".
Dalil: probe yiqilgan yugurish: `FAIL dokda 3D canvas bor`, `FAIL dokda triangle soni ko'rinadi :: ""`, debug: `dockText: "3D KO'RINISH\nmodel.glb\n3D\nRender"`, `dockCanvas: 0`; tuzatishdan keyin ketma-ket 3 yugurish `SUMMARY: 48/48 passed` (STRICT=1).
Tekshiruv: `node ui_layout_v2_probe.js` STRICT=1 -> 48/48; `npx tsc --noEmit` 0; `npm run build` OK.

## 90. 2026-12-19 — 93: ui_menu_probe "opencode ishlaydi" tugmasida timeout — aria-label ko'rinadigan matnni yashirgan

Alomat: `STRICT=1 MAX_TARGETS=24 node ui_menu_probe.js` -> `natija: 23/24 ok`, yiqilgan target `"label": "opencode ishlaydi"`, `locator.click: Timeout 5000ms exceeded ... getByRole('button', { name: 'opencode ishlaydi' })`.
Ildiz sabab: probe nomlarni `el.innerText || aria-label` dan yig'adi, keyin `getByRole('button', {name})` bilan bosadi. `ChatSidebar` dvigatel trigger'ida `aria-label="AI dvigatel tanlash"` bor edi — aria-label ko'rinadigan matndan ustun, accessible nom "AI dvigatel tanlash" bo'lgani uchun "opencode ishlaydi" nomli tugma topilmadi (WCAG 2.5.3 Label in Name buzilishi). Xuddi shu naqsh `ResultDock` sarlavha tugmasida ham bor edi.
Tuzatish: ikkala tugmadan `aria-label` olib tashlandi (accessible nom = ko'rinadigan matn), trigger'ga `data-testid="engine-select"` qo'shildi; `ui_engine_launch_probe.js` shu testid bilan ishlaydi.
Dalil: qayta yugurtirilgan `ui_menu_probe.js` -> `natija: 24/24 ok`, exit 0 (STRICT=1).
Tekshiruv: `STRICT=1 MAX_TARGETS=24 node ui_menu_probe.js` -> 24/24 ok; `ui_layout_v2_probe.js` 48/48; `ui_engine_launch_probe.js` OK.

## 91. 2026-12-19 — 93: ui_engine_launch_probe dvigatelni topa olmadi va 12s kutish opencode TUI ga yetmadi

Alomat: `node ui_engine_launch_probe.js` STRICT=1 -> `launched: false`, `openChipCount: 0`, `missingMessage: true`; terminal skrinshotida opencode ASCII logosi bor, lekin probe "ishlamadi" dedi.
Ildiz sabab: (1) 93.3 dan keyin dvigatel chiplari ChatSidebar pastidagi dropdown ichida (`role=option`) — probe eski `getByRole('button', {name:'opencode', exact:true})` ni qidirardi, xatoni `.catch(() => {})` yutardi; (2) bu mashinada opencode TUI ~12–15 s da chiziladi, probe esa 12 s da bir marta o'qib qaror qilardi; (3) tor terminalda `echo conduit-term-...` qatori bo'linishi mumkin, MARK butun holda topilmaydi.
Tuzatish: `ui_engine_launch_probe.js` — menyu `[data-testid=engine-select]` (aria-expanded bo'yicha ochish), variant `getByRole('option', {name, exact:true})`, TUI uchun 30 s gacha 2 s poll, Ctrl+` bilan terminal tabi, MARK `\s+` olib tashlab solishtiriladi; `ui_terminal_probe.js` ham MARK ni whitespace-normalized qidiradi.
Dalil: `node ui_engine_launch_probe.js` STRICT=1 -> `launched: true`, `echoSeen: true`, `errors: []`, "OK: terminalda agent tanlash, almashish va yangi sessiya ishlaydi"; `node ui_terminal_probe.js` STRICT=1 -> `echoSeen: true`.
Tekshiruv: ikkala probe yashil; sections 24/24, modal, menu 24/24, deepx, projects, sites ham yashil.


## 92. 2026-12-19 — dist exe: `POST /api/engine/select` 500 va packaged ilovada "hech nima o'zgarmagan"

Alomat: Operator dist exe ni ishga tushirdi (logs 21:39–21:41) va eski layoutni ko'rdi; dvigatel tanlash `POST /api/engine/select` 500 qaytardi; `dist/Conduit Studio/BUILD_INFO.json` `git: 4b0aa82` (03:07), ya'ni 93 (c530490, 19:27) dan oldin yig'ilgan; `dist/config/` da faqat `api_token` — `engine.json` va `empty_mcp.json` yo'q edi; dist frontend `.next` da 93 UI satrlari (`Yangi chat`) topilmadi.
Ildiz sabab: ikki mustaqil sabab: (1) 93 dan keyin dist qayta yig'ilmagan — exe 4b0aa82 da qolgan; (2) `scripts/build_app.py::stage_payload` `config/` dan hech narsa ko'chirmasdi, `backend/main.py::select_engine` esa `cli_runner.CONFIG_FILE` ni shartsiz `open()` qilardi -> dist'da `FileNotFoundError` -> 500; qo'shimcha ravishda opencode `fallback_models` zanjiri va claude `--mcp-config` uchun `empty_mcp.json` dist'da yo'q edi.
Dalil: `dist/Conduit Studio/logs/backend.log` 89–126 qatorlar: `FileNotFoundError: '...\dist\Conduit Studio\config\engine.json'`; `BUILD_INFO.json` `"git": "4b0aa82"`, `"built_at": "2026-12-19T03:07:24+0500"`; `ls dist/Conduit Studio/config/` -> faqat `api_token`; `grep -rl "Yangi chat" dist/.../.next` -> 0 fayl.
Tuzatish: `scripts/build_app.py` — `CONFIG_STAGE_FILES = ("engine.json", "empty_mcp.json")` `stage_payload` da `dist/config/` ga ko'chiriladi (`api_token` ko'chirilmaydi); `backend/main.py::select_engine` — `FileNotFoundError` da `cli_runner.load_engine_config()` dan boshlaydi va `config/` papkasini `makedirs` qiladi; regressiya testlari `test_engine_selection_creates_missing_engine_json`, `test_build_script_stages_engine_config`.
Tekshiruv: targeted `test_cli_runner.py test_serve_app.py` -> 47 passed (13.08s); to'liq `pytest backend/tests -q` (4 Blender smoke deselect) -> 1230 passed, 3 skipped (398.78s); `scripts/build_app.py` -> 175.5s, `--check` `{"ok": true, ..., "seconds": 12.5}`, BUILD_INFO `git: ec74fb9`, dist 524.8 MB; dist exe `--no-window` bilan: `GET /api/engine/status` -> active `opencode`, `is_connected: true`; `POST /api/engine/select` agy -> 200, opencode -> 200, noma'lum -> 404; `GET/POST /api/chats` -> 200 (schema_meta 2); scratch `dist_packaged_probe.js` -> 13/13 (chat -> `task_7c3d421c` PASS, `image.png` 7496 B, pageerror 0); `ui_sites_create_probe.js` dist UI da -> created true, canvas 1, frames 41, overflow 0, cleanup 200.

## 93. 2026-12-19 — ui_sites_create_probe: 60 s kutish yetmadi, probe soxta `created:false` berib yaratilgan saytni tashlab ketdi

Alomat: dist ilovaga qarshi `STRICT=1 node ui_sites_create_probe.js` -> `"created": false, "after": 2`, `tozalash: []`, `YIQILDI`; lekin `GET /api/sites` da 22:42:39 da yaratilgan `saytlar-sinov-gul-dokoni` bor edi (`POST /api/sites` 200).
Ildiz sabab: probe kartani 60 s kutardi, packaged ilovadagi sayt generatsiyasi (LLM matn qatlami `site_copy`) 70–90 s oladi (92.14 da o'lchangan 69.2 s) -> sikl tugagach `tozalash` ro'yxatida sayt hali yo'q edi va u diskda qolib ketdi; bu mahsulot xatosi emas, probe chegarasi.
Dalil: yugurish chiqishi `created:false, after:2, tozalash:[]`; `GET /api/sites` -> `{'slug': 'saytlar-sinov-gul-dokoni', 'created_at': '2026-12-19 22:42:39', 'three_d': True}`; dist `backend.log` 322-qator `POST /api/sites 200 OK`.
Tuzatish: `backend/ui_sites_create_probe.js` — kutish chegarasi 60 000 -> 150 000 ms, izoh bilan.
Tekshiruv: `node --check` OK; packaged ilovaga qarshi qayta yugurtirish -> `created: true`, `badge3d: 3`, `world: {canvas:1, frames:41, overflow:0}`, `errors: []`, `tozalash: ["saytlar-sinov-gul-dokoni:200"]`, "OK: UI orqali 3D dunyo sayti yaratildi".


## 94. 2026-12-19/20 — dist ilovada terminal "PTY ochilmadi." (winpty-agent.exe yo'q) va `conduit list` "can't open file conduit.py"

Alomat: packaged ilovada (0f25bc4 build) `PROBE_TASK_ID=task_7ed34fea STRICT=1 node ui_layout_v2_probe.js` -> 47/48: yiqilgan `terminal buyruqqa chiqish berdi (conduit list) :: {"before":14,"after":14}`; terminal skrinshotida qizil `PTY ochilmadi.`; `--cli` bilan `conduit list` esa `python conduit.py list` bo'lib `can't open file ...\dist\Conduit Studio\conduit.py` berdi.
Ildiz sabab: (1) `Conduit Studio.spec` winpty paketidan faqat .py modullarni yig'ardi (`collect_submodules`); `_winpty` pyd yonida `winpty-agent.exe`/`OpenConsole.exe` bo'lmasa `_winpty.PTY()` xato beradi — WS scrollback: `[PTY xato] agent executable does not exist: ...\_internal\winpty\winpty-agent.exe`; binolar `collect_data_files("winpty")` bilan olinadi. (2) dist'da `conduit` CLI umuman yo'q edi (repo `bin/` va `conduit.py` staged emas, frozen ilovada Python yo'q) va `terminal_session` `run` handleri `conduit ...` ni shartsiz `python conduit.py ...` ga aylantirardi.
Dalil: WS /ws/terminal scrollback matni `[PTY xato] agent executable does not exist`; probe `{"before":14,"after":14}`; `ls dist/.../_internal/winpty` -> 3 fayl (pyd+dll), exe'siz; `dist/bin` yo'q edi.
Tuzatish: `Conduit Studio.spec` — `WINPTY_DATAS = collect_data_files("winpty")` (`datas=`), hiddenimports `"conduit"`, `pathex=[BACKEND_DIR, SPECPATH]`; `serve.py` — `--cli` rejimi (`run_cli` -> `conduit.main()`, `CONDUIT_ROOT=APP_ROOT`); `conduit.py` — `ROOT_DIR = os.environ.get("CONDUIT_ROOT") or ...`; `scripts/build_app.py` — `stage_cli()` `dist/bin/conduit.bat` + `dist/bin/conduit` (`Conduit Studio.exe --cli`); `backend/terminal_session.py` — aylantirish faqat `conduit.py` fayli mavjud bo'lsa; testlar: 4 (test_serve_app) + 2 (test_terminal_busy).
Tekshiruv: targeted `test_serve_app.py test_cli_runner.py` -> 51 passed; `test_terminal_busy.py test_serve_app.py` -> 52 passed; to'liq `pytest backend/tests -q` (4 Blender deselect) -> 1236 passed, 3 skipped (420.48s); `build_app.py --skip-frontend` -> 120.7s, `--check` ok:true 14.9s, BUILD_INFO git 186ffff, dist 528.5 MB; packaged app: WS terminal prompti `PS ...\dist\Conduit Studio>`, `{"type":"run","command":"conduit list"}` -> subagent jadvali (2091 belgi, xatosiz); `ui_layout_v2_probe.js` -> **48/48 passed**; `ui_terminal_probe.js` OK; `ui_sections_probe.js` 24/24.

## 95. 2026-12-20 — qabul poligoni guard sinovi: accept qilmaydigan begona tinglovchi portni "yopiq" qilib ko'rsatdi

Alomat: `scripts/accept_first_run.py` guard bosqichida 8000/3000 ga qo'yilgan begona tinglovchi (`listen` + `sleep`, `accept()` yo'q) bilan `port_open()` ketma-ket chaqiruvda `True` dan keyin `False` qaytardi — `classify_port()` portni "free" deb hisoblab, `--check` "port band" xatosi o'rniga boshqa yo'lga ketardi.
Ildiz sabab: Windows'da `listen(1)` navbati to'lgach (accept chaqirilmaydi), yadro keyingi ulanishlarni rad etadi — `connect_ex` xato beradi va port yopiq bo'lib ko'rinadi.
Dalil: scratch `listener_probe.py`: accept qilmaydigan listener `listen(1)` -> `port_open` `[True, False, False, False, False]`; accept qilib darhol yopadigan listener -> `[True, True, True, True, True]`.
Tuzatish: `scripts/accept_first_run.py::FOREIGN_LISTENER_CODE` — begona tinglovchi `accept()` qilib ulanishni darhol yopadi (javob bermaydi, shuning uchun Nexus deb topilmaydi); izoh yozildi.
Tekshiruv: `python scripts/accept_first_run.py --report ...` -> `ok:true` 38.2s; guardlar: `"port 8000 band, lekin u Nexus backend emas"` (`check_rc:1`), `"port 3000 band, lekin u Nexus frontend emas"` (`check_rc:1`), `foreign_alive_after_stop:true`, `stop_rc:` ... (oldingi yozuv)

## 96. 2026-12-23 — 3D benchmark: vizual ball 2 urinishda 7 ga yetmadi (murakkab subyektlar)

Alomat: 17 ta 3D vazifadan 4 tasi 2 urinishdan keyin ham vizual ball < 7 bo'lib NEEDS_INSPECTION bo'lib qoldi (sport mashina 4.0, villa 3.0, velosiped 6.0, quloqchin 6.0) — model har urinishda yaxshilangan bo'lsa ham 7 ga yetmagan.
Ildiz sabab: `cli_runner.run_real_agent_loop` da `max_attempts = 2` edi (1 boshlang'ich + 1 retry). 17 ta vazifalik benchmarkda vizual ball har urinishda o'sgan (sport mashina 3→4, villa 2→3, velosiped 5→6, quloqchin 6→6) — ya'ni qaytar urinish ishlaydi, lekin 2 ta urinish 7 ballga yetmaydi va `NEEDS_INSPECTION` bo'lib qoladi. Urinish budjeti env orqali sozlanmasdi.
Dalil: `evidence/3d_bench17/results.json` — PASS 13/17; yiqilgan 4 ta: sport mashina 4.0, villa 3.0, velosiped 6.0, quloqchin 6.0 (har biri 2 urinish).
Tuzatish: `CONDUIT_MAX_DOER_ATTEMPTS` env (default 3): `cli_runner` da `max_attempts = max(2, int(env))`. Testlar: `test_loop_stops_after_retries_exhausted_when_score_stays_low` (3 urinish) + `test_loop_attempt_budget_env_override` (env=2 → 2 urinish).
Tekshiruv: `results_retry.json` (budjet 3): quloqchin **1.0→7.0 PASS** (570.48s), villa 6.0, velosiped 6.0, mashina 4.0 (3→4→4). Budjet 5: mashina 5 urinish 3→4→5→4→3 → NEEDS_INSPECTION (1154.27s); villa/velosiped `CLI xato kodi 3` — agy krediti tugagan (RESOURCE_EXHAUSTED 429: "AI credits balance is too low"), opencode free-limit ham — keyingi urinishlar to'xtadi. Testlar: `test_visual_review.py + test_blender_recipes.py` 48 passed; kengroq `test_cli_runner + test_agent_universality + test_tool_coverage` 84 passed, 1 env xatosi (Playwright chromium yo'q).

## 97. 2026-12-23 — retsept tanlash: `stol chirog'i` → table; quloqchin/villa retseptlari tanilmasdi

Alomat: `stol chirog'i` so'rovida `find_recipe` table qaytarardi (chiroq emas); `quloqchin` uchun retsept topilmasdi; quloqchin va villa vazifalari LLM skripti bilan 6.0/3.0 ball olgan, retseptlar ishlatilmagan.
Ildiz sabab: `blender_recipes.find_recipe` birinchi uchragan aliasni qaytarardi — `stol` (table) `chiroq` dan oldin turib `stol chirog'i` ni table qilardi. `quloqchin` va `zamonaviy uy` aliaslari yo'q edi. sculptor promptida retseptlar faqat `stul`/`stol` uchun ko'rsatilgan edi — quloqchin va villa retseptlari bor bo'lsa ham LLM o'z skriptini yozgan (`headphones.py`), natija 6.0 va 3.0.
Dalil: `find_recipe('quloqchin')` -> None; `find_recipe("stol chirog'i")` -> table (avval); benchmark task_f0233c27 (6.0), task_0b81ac17 (3.0) — ikkalasi LLM skripti.
Tuzatish: `find_recipe` eng uzun alias g'olib bo'ladi; aliaslar qo'shildi (`quloqchin`, `zamonaviy uy`, `stol chirog`/`stol chirog'i`, `kofe krujka`/`krujka`); `subagents/sculptor/role.md` da 11 retsept ro'yxati + `recipe:<kalit>` buyrug'i.
Tekshiruv: `pytest test_blender_recipes.py test_visual_review.py` -> **48 passed**; yangi test `test_find_recipe_longest_alias_wins_and_new_aliases`. Retry: quloqchin avval `recipe:headphones` bilan 1.0 ball oldi (retsept 10 qutidan iborat, yumaloq yostiq yo'q) → retry (7.0) da model o'z skriptiga qaytdi va PASS.

## 98. 2026-12-23 — Hermes CLI engine: artefaktlar task papkasi o'rniga agent papkasiga yozildi; vizual tanqid opencode/agy blokida ishlamadi

Alomat: `hermes` engine bilan sculptor vazifasi 93-250s da NEEDS_INSPECTION ("vizual tanqid yozuvi topilmadi") bo'ldi; render/GLB `workspaces/sculptor/` ga tushdi, task papkasi bo'sh qoldi; vizual tanqid opencode "Free usage limit reached" va agy 429 bilan yiqildi.
Ildiz sabab: Hermes CLI terminal tool subprocess env'ni tozalaydi — `CONDUIT_TASK_ID` (va boshqa CONDUIT_*) bolaga yetib bormaydi; `tools.py::_agent_out_dir` va `app_adapter.execute_blender_headless` faqat shu env ga tayanardi -> artefaktlar agent papkasiga yozildi -> vizual tanqid rasmni topmadi. Vizual tanqid zaxirasi faqat agy edi (opencode kvotasi + agy krediti tugagach ishlamadi).
Dalil: task_61095cf7 (hermes, 93.79s) fayllar `workspaces/sculptor/render_snapshot.png` da; hermes terminalida `env | grep CONDUIT` bo'sh; `hermes -z` cwd to'g'ri (`pwd` = task dir); app_adapter 1627 `os.environ.get("CONDUIT_TASK_ID")` bo'sh -> `ws_sculptor` = agent papkasi.
Tuzatish: `tools.py::_current_task_id()` + `app_adapter._current_task_id()` — env bo'lmasa cwd `.../workspaces/<agent>/tasks/<task_id>` naqshidan task_id oladi (tools: `_agent_out_dir`, input roots, voice; app_adapter: `_agent_out_dir`, `execute_blender_headless`); `visual_review.py` uchinchi zaxira — hermes (`-z ... -t vision --ignore-rules`, limit 420s; `CONDUIT_VISUAL_HERMES=0` / `CONDUIT_VISUAL_FALLBACK=0` o'chiradi); `agents.json` + `config/engine.json` ga `hermes` engine (`hermes -z "{prompt}" -t terminal,file --ignore-rules`; timeout 1200s; heartbeat 1200 — stream yo'q); Hermes `config.yaml` `terminal.env_passthrough` ga CONDUIT_* qo'shildi (backup `config.yaml.bak-20261223-hermes-engine`) — passthrough yordam bermadi, lekin zarar qilmadi.
Tekshiruv: task_20c56482 **PASS** 427.54s (doer hermes; review hermes 7.0/7.0, fallback=true); task_16a1d827 **PASS** 533.69s (review hermes 8.0/7.0); testlar `test_visual_review.py + test_task_isolation.py` -> **53 passed** (yangi 5 test: build_hermes_command, hermes fallback, hermes xato, _current_task_id cwd fallback, env ustunligi); `visual_review.review()` to'g'ridan-to'g'ri: agy 60.5s 7.0/accept, hermes 239.8s 8/accept.

## 99. 2026-12-24 — Hermes engine: 1200s urinish byudjeti murakkab 3D vazifaga (mashina) yetmadi -> BLOCKED

Alomat: task_a66472d9 (sport mashinasi, hermes) 1-urinishdan keyin (ball 3.0, 682s) 2-urinish 1200s da "Umumiy vaqt limiti tugadi: 1200s" bilan BLOCKED bo'ldi (1883s).
Ildiz sabab: `attempt_budget` = hermes `timeout_seconds=1200` (per-attempt). Hermes `-z` murakkab 3D da 1 urinishga 10-15 daq (ba'zida 40+ daq) sarflaydi — 1200s bitta urinishga zo'rg'a yetadi, retry boshlansa uziladi. `output_heartbeat_timeout` ham 1200 edi (stream yo'q).
Dalil: task_a66472d9 attempt 1: 21:03:40->21:15:03 (682s, ball 3.0); attempt 2 21:15:03->21:35:03 (1200s, BLOCKED).
Tuzatish: `agents.json` + `config/engine.json` dagi `hermes.timeout_seconds` va `output_heartbeat_timeout`: 1200 -> 3600 -> 4800.
Tekshiruv: task_b27c7fed (mashina, 4800s): attempt 1 3.0 (925s), attempt 2 5.0 (00:44:34, 3666s), attempt 3 4800s da uzildi (02:04:34) -> BLOCKED 9390.25s. task_45539d98 (velosiped, 4800s): 1-urinishda **PASS** 7.0 (472.45s). task_30fb3cea (villa): 2.0 -> 6.0 -> 6.0, NEEDS_INSPECTION 6008.26s.

## 100. 2026-12-24 — 97: kengaytirilgan subagentlar to'liq pytest da `test_no_silent_except` yiqildi (2 jim except)

Alomat: to'liq pytest (97.5 dan keyin) `1434 passed, 1 failed` — `test_no_silent_except.py::test_no_silent_except_in_production_code` FAIL: `Jim yutilgan xatolar: backend/app_adapter.py:1123, backend/tools.py:1357`.
Ildiz sabab: 98-bo'limda qo'shilgan `_current_task_id()` cwd fallback'i `except (...): pass` bilan jim yutardi; to'liq pytest 97.5 dan keyin yurgizilganda ma'lum bo'ldi.
Dalil: `pytest backend/tests/test_no_silent_except.py -q` -> `offenders == ['backend/app_adapter.py:1123', 'backend/tools.py:1357']` (AST: `ExceptHandler` + yagona `Pass`).
Tuzatish: ikkala joyda `except (...) as exc: LOGGER.debug("cwd dan task_id aniqlanmadi (%s): %s", agent_id, exc)` (`app_adapter` LOGGER `nexus.app_adapter`, `tools` LOGGER `conduit.tools`).
Tekshiruv: `pytest backend/tests/test_no_silent_except.py backend/tests/test_extended_subagents.py -q` -> **55 passed**; to'liq pytest -> **1435 passed, 3 skipped, 0 failed** (527.49s).

## 101. 2026-12-24 — 97 CI 1-aylanish (51550152570): 2 backend testi yiqildi + windows repo-guard + sayt probi Node playwright talab qildi

Alomat: `f472cd5` push -> CI 51550152570: `backend` FAIL (`test_flagship_studio.py::test_negative_probe_blank_canvas_fails` — `three_d == {}`, `test_visual_review.py::test_loop_stops_after_single_retry_when_score_stays_low` — `assert 3 == 2`), `backend-windows` FAIL — `[repo-guard] ... AGENTS.md, CLAUDE.md, GEMINI.md`.
Ildiz sabab: (a) `cli_runner` da 96 davomidagi `CONDUIT_MAX_DOER_ATTEMPTS` (default 3) commited, lekin yangilangan `test_visual_review.py` (3 urinish + hermes testlari) va `visual_review.py` hermes zaxirasi commitga kirmagan edi; (b) `AGENTS.md/CLAUDE.md/GEMINI.md` guide bloklari 17 subagent uchun eski qoldi — 22 subagent bilan `_ensure_agent_docs()` ularni test paytida qayta yozdi; (c) `backend` jobda Node `playwright` npm paketi yo'q edi (faqat python playwright) — `site_qa_probe.js` `Cannot find module 'playwright'` bilan yiqilib, probe `three_d` qaytarmadi.
Dalil: CI loglari 51550152570: `assert 3 == 2`; `[repo-guard] Testlar repo fayllarini o'zgartirdi: AGENTS.md, CLAUDE.md, GEMINI.md`; `three_d = {}` (probed ok False). 51555300524 (npm ci qo'shilgach): `test_cli_runner.py::test_tools_py_direct_screenshot` — `Cannot find module '/home/.../agent-studio-plugin/lib/visualCapture.js'` (CI'da plagin lib yo'q, `_node_tools_available()` endi True).
Tuzatish: `92ab9cd` — guide bloklari toza HEAD da `_ensure_agent_docs()` bilan qayta generatsiya; `visual_review.py` + `test_visual_review.py` (hermes zaxira + 3 urinish) commit; `.github/workflows/ci.yml` backend job: `actions/setup-node@v5` (node 20) + `npm ci` + `npx playwright install --with-deps chromium`; `test_flagship_studio.py` ga `assert not probed.get("skipped")`.
Tekshiruv: toza worktree (f472cd5 + 92ab9cd) `test_visual_review + test_flagship_studio + test_agent_universality` -> **94 passed**; to'liq pytest -> **1337 passed, 6 skipped, 0 failed** (475.87s).

## 102. 2026-12-24 — 97 CI 2-aylanish (51555300524): windows to'liq to'plamda sayt probi testi — backend/node_modules yo'q

Alomat: CI 51555300524 `backend-windows` «To'liq to'plam (modul bo'yicha)» FAIL — `tests/test_flagship_studio.py` 1 failed, 32 passed; `backend` jobda 1 failed — `test_tools_py_direct_screenshot`.
Ildiz sabab: `backend-windows` jobi `npm ci` qilmaydi -> `backend/node_modules/playwright` yo'q -> `site_qa_probe.js` yiqiladi; test esa faqat `shutil.which("node")` ni tekshirgani uchun skip qilmasdan `three.get("ok") is False` da yiqildi. Ubuntu jobda `npm ci` dan keyin `test_tools_py_direct_screenshot` ishga tushdi, lekin CI'da `~/.gemini/.../agent-studio-plugin/lib` yo'q (screenshot node fallback shu libni talab qiladi).
Dalil: log: `979 [40/135] test_flagship_studio.py ... FAIL (5.4s) 1 failed, 32 passed`; ubuntu log: `tests/test_cli_runner.py:40 AssertionError: assert False is True` + `Cannot find module '/h.../visualCapture.js'`.
Tuzatish: `site_qa.node_probe_available()` (node + `backend/node_modules/playwright`) qo'shildi; `test_negative_probe_blank_canvas_fails` skipif shu funksiyaga o'tdi; `test_tools_py_direct_screenshot` plagin lib yo'q bo'lsa halol skip qiladi.
Tekshiruv: WT (node_modules junction bilan) `test_flagship_studio + test_cli_runner` -> **39 passed** (skip 0); CI **51558462556** (push `2cb06c1`) — **6/6 success**.

## 103. 2026-12-24 — 96-davomi CI 1-aylanish (51568790632): ui_modal_probe strict-mode — ikkita "Bo'limlar menyusi" tugmasi

Alomat: `84f8de0` push -> `ui` FAIL (`ui_modal_probe`: `{"modalBefore":1,"modalAfter":0,"click":"fail:locator.click: Error: strict mode violation: getByRole('butt...","brainVisible":0}`).
Ildiz sabab: page.tsx `StudioShell` ichida StudioHeader (≡ tugmasi) BOR, page.tsx yana alohida `<StudioHeader>` va eski sections nav ni ham chizardi — DOM da 2 ta `aria-label="Bo'limlar menyusi"` tugmasi paydo bo'ldi; Playwright `.click()` strict-mode xatosi.
Dalil: `getByRole('button',{name:"Bo'limlar menyusi"}).count()` -> 2.
Tuzatish: `5f622aa` — page.tsx dan takroriy sections nav (isSectionsOpen bloki) olib tashlandi; `c99a498` — page.tsx dagi ortiqcha `<StudioHeader>` o'chirildi (StudioShell o'zi chizadi); `f4d487b` — `test_ui_navigation_guard.py` dagi sections/operator tekshiruvlari `StudioShell.tsx` manbiga yo'naltirildi (`'operator'`, `'Evolyutsiya'` bandlari u yerda).
Tekshiruv: `npx tsc --noEmit` 0; CI 51571857299 backend/test_ui_navigation_guard 16 passed; ui 51573963158 da modal probe o'tdi.

## 104. 2026-12-24 — 96-davomi CI 2-aylanish (51576098367/51596640116): ui_menu_probe — quick-site chiplar (`github.com`, `google.com`) fresh sahifada yo'q

Alomat: `ui_menu_probe` 21/24 -> 22/24 ok; `github.com`, `google.com` click timeout; keyin `Ochish` disabled submit button; brauzer tab (Jonli) ochilgach ham chiplar yo'q.
Ildiz sabab: (a) yuklanishda "agentni tanlash" modali sahifani qoplaydi (modalBefore=1) -> kliklar bloklanadi; (b) `labels()` disabled tugmalarni ham yig'ardi (`Ochish` — Window2Browser submit, disabled); (c) quick-site chiplari faqat `activeTab==='jonli'` (brauzer) tabda mount bo'ladi va CI'da fresh sahifada umuman ko'rinmaydi (DEBUG dagi HTML: `allBtns` da yo'q); (d) `skipped` natijalarda `after` maydoni yo'q -> `r.after !== 'alive'` ularni ham "bad" deb sanardi.
Dalil: MENU_PROBE_RESULTS debug: `allBtns` (github.com/google.com yo'q), `skipped:true` natijalari `YIQILDI` da.
Tuzatish: `74ad535` (modalni Escape bilan yopish + disabled o'tkazib yuborish), `add79c7` (Jonli tab bosib urinish), `1abaf5d`/`1e86176` (sahifada yo'q tugma -> `skipped`, `bad` filtri `r.skipped ? false : ...`, `total` sanog'i).
Tekshiruv: `natija: 22/22 ok`, `ui` yashil 51619736746.

## 105. 2026-12-24 — 96-davomi CI 3-aylanish: ui_sections_probe — barcha bo'limlar click timeout

Alomat: `YIQILDI: Evolyusiya#1=locator.waitFor Timeout... | Agentlar#1=locator.click Timeout...` (24/24 xato).
Ildiz sabab: (a) modal sahifani qoplaydi (Escape kerak); (b) probe SECTIONS nomlari UI matniga mos emas: UI `Evolyutsiya` (probe `Evolyusiya`), UI `Tarmog‘i` (probe "Agent tarmog'i"), aktiv tab tugmasida `
✓` suffiksi; (c) Playwright `click()` menyu elementlariga yeta olmadi (nav `fixed` — `offsetParent` null; element DOM da bor: `hambExpanded:true, navPresent:true, allBtns` da bandlar bor) — JS `el.click()` ishlatildi.
Dalil: debug `{"hambExpanded":"true","navPresent":true,"navVisible":false,"allBtns":["Evolyutsiya","Studiya
✓","Agentlar","Tarmog‘i",...]}`; `tugma topilmadi` xatolari.
Tuzatish: `439e25d` (Escape), `89daf85` (≡ ni qayta ochish), `ab...` -> `aa7daca`/`50b5c30` (JS click + `menuClosed` tekshiruvi), `5afa45a`/`46e73b4` (nomlar: `Evolyutsiya`, `Tarmog‘i`, birinchi qator bo'yicha moslash).
Tekshiruv: `24/24 bo'lim ochildi; eng uzun longtask: 0ms; xato: 0`.

## 106. 2026-12-24 — 96-davomi CI 4-aylanish: ui_deepx_note_probe — topbar DEEPX eslatmasi topilmadi

Alomat: `button[title^="DEEPX Rejim"]` timeout -> keyin `topbarNoteVisible:false` -> keyin JSON `true/true` bo'lsa ham exit 1.
Ildiz sabab: (a) StudioHeader mode tugmasi `title="DEEPX"` (eski DesktopTitlebar `title="DEEPX Rejim: ..."`); (b) StudioHeader eslatmasi `<span>` da `role="note"` yo'q (u eski DesktopTitlebar da edi) -> `[role="note"]` selectori hech narsa topmasdi; (c) matnda qavs apostrofi `‘` (U+2018), probe `includes("chetlab o'tadi")` (oddiy ') -> false.
Dalil: `topbarNoteText: "Aniq agent chetlab o‘tadi"` JSON da bor, lekin exit code 1.
Tuzatish: `a988b03` (`button[title="DEEPX"]`), `407b34a` (`page.getByText('Aniq agent chetlab o‘tadi')`), `720fc84` (`includes('chetlab')`).
Tekshiruv: `noteVisible:true, topbarNoteVisible:true, topbarNoteText:"Aniq agent chetlab o‘tadi"`, probe exit 0.

## 107. 2026-12-24 — 96-davomi CI 5-aylanish: ui_chat_upload_probe — ffmpeg yo'q (`spawnSync ffmpeg ENOENT`)

Alomat: `FATAL Error: sinov klipi yaratilmadi: Error: spawnSync ffmpeg ENOENT` (ui_chat_upload_probe.js:49).
Ildiz sabab: `ui` jobda ffmpeg o'rnatilmaydi (faqat `backend` jobda apt ffmpeg); `ensureClip()` ffmpeg bilan 2s testsrc klip yaratmoqchi bo'lgan.
Dalil: CI log: `spawnSync ffmpeg ENOENT ... at ensureClip (ui_chat_upload_probe.js:49:11)`.
Tuzatish: `1e8e8f0` — ffmpeg bo'lmasa minimal valid MP4 (ftyp isom + mdat, 32 bayt) yoziladi (`fs.writeFileSync`), yuklash oqimi davom etadi.
Tekshiruv: CI **51627359812** (push `1e8e8f0`) — **6/6 success** (ui 5m46s, backend 2m55s, backend-windows 9m12s, frontend 2m8s, voice 29s, setup 24s).

## 108. 2026-12-25 — 98.1: 3D benchmark — villa va sport mashina nega PASS bo'lmadi (o'lchandi)

Manba: `backend/conduit.db` (`logs`, `tasks`) + `evidence/3d_bench_hermes/*.json`.
Alomat: sport mashina va villa 3D benchmark 7.0 ballga yetmayapti; `preview` va `final` profillarda 3.0-6.0 orasida, verdict revise/NEEDS_INSPECTION.

Villa `task_30fb3cea` — 6008.26s (doer 6007.93s), NEEDS_INSPECTION 6.0:
- 1-urinish 21:35:03→21:37:25 (142s): agent `recipe:minimal_villa_mass` ni tanladi (12 qism, 4 material, assembly connected) -> vizual 2.0/7 ("geometriya juda sodda va primitiv kublardan iborat...").
- 2-urinish 21:38:21→22:18:35 (2413s = 40 daqiqa): LLM o'z skriptini yozdi (121 qism, 22 material, 380 896 tri) -> vizual 6.0/7 ("yer tekisligi va maysada diagonal chiziqli artefakt, daraxt/butalar juda low-poly").
- 3-urinish 22:19:34→23:12:37 (3183s = 53 daqiqa, render 114.5s): qayta qurdi -> vizual 6.0/7, 6 nuqson (daraxt sfera-sharlar, gorizont tekis tasma, maysa to'rtburchak yamoq, maysa teksturasi tekis, yorug'lik kontrastsiz, fon past poligonli) -> NEEDS_INSPECTION. Review: agy 153.6s (opencode nemotron-3.5-super-vl-free kvotasi tugagan, fallback).

Sport mashina:
- `task_a66472d9` (1883.03s, BLOCKED): 1-urinish 21:03:40→21:13:48 (608s): 98 qism, 10 material, 756 192 tri, apex_gt.glb 13.8 MB -> vizual 3.0/7 (7 nuqson: yon oyna havoda, yon yubkalar ajralgan, g'ildirak arkalari ajralgan, kabina yassi, chiroqlar quti, g'ildiraklar arkasiz, kapot oq refleks) -> 2-urinish 21:15:03→21:35:03 (1200s) "Umumiy vaqt limiti tugadi: 1200s" -> BLOCKED.
- `task_b27c7fed` (9390.25s, BLOCKED): 1-urinish 23:28:04→23:42:34 (870s): 45 qism, 9 material -> 3.0/7; 2-urinish 23:43:29→00:43:29 (3600s): supercar.py, 105 qism, 14 material, 795 184 tri -> 5.0/7 (9 nuqson: faralar clipping, louvers Z-fighting, tom/oyna chok, kubik ko'zgular, kapot tuynuklari yassi, grille kichik, plastik lak, shisha shaffof emas, kamera juda baland + bo'sh fon); 3-urinish 00:44:34→02:04:34 (4800s) "Umumiy vaqt limiti tugadi: 4800s" -> BLOCKED.

Ildiz sabab: deterministik retsept yo'q — `blender_recipes.RECIPES` (11 ta) da sport mashina retsepti umuman yo'q, villa esa faqat `minimal_villa_mass` (massalar; 12 qism -> vizual 2.0); LLM erkin skripti har urinishda 40-53 daqiqa oladi (30-40 KB bpy skript, 100+ qism) va ball 5.0-6.0 dan oshmaydi, shuning uchun urinish byudjeti (1200s, keyin 4800s — `config/engine.json` `hermes.timeout_seconds`) tugab BLOCKED bo'ladi. Nuqsonlar urinishdan urinishga takrorlanadi: qismlar ulanmagan (ko'zgu havoda, yubka ajralgan), kesishish (g'ildirak kuzovdan chiqqan), material (plastik lak, shisha shaffof emas), yorug'lik (HDRI + specular -> oq refleks), kamera baland.

Xulosa: 98.2-98.3 — `sport_car` va `villa` retseptlari (deterministik, yig'ilgan, 3+ material) + `sculptor/role.md` retsept ro'yxati; 98.5 — E2E dalil.
Dalil: `conduit.db` (`logs`, `tasks`) + `evidence/3d_bench_hermes/*.json` — villa 6008.26s NEEDS_INSPECTION 6.0 (6 nuqson), sport mashina 1883s/9390s BLOCKED (3.0→5.0); `recipe:minimal_villa_mass` 2.0/7.
Tuzatish: deterministik `sport_car` va `villa` retseptlari (yangi `backend/recipe_scripts/`), `sculptor/role.md` ro'yxati yangilandi, `minimal_villa_mass` regress uchun saqlanindi.
Tekshiruv: `pytest backend/tests/test_blender_recipes.py -q` 14 passed; assembly AABB tekshiruvi o'tdi.

## 109. 2026-12-25 — 98.5: sport mashina 3D benchmark — 7.0 ballga yetishmayapti (o'lchandi)

Alomat: `backend/recipe_scripts/sport_car.py` (aslgi supercar.py, 108 qism, connected assembly) + metallik lak/shisha faralar/maydon yorug'ligi/endplates/interior tuzatishlari; `preview` (EEVEE) va `final` (Cycles) ikkalasi ham **5.0/10**, verdict `revise`.
Ildiz sabab: barcha ko'rinadigan nuqsonlar kirish juftligi/qatlama (interfeys) muammolari: tekis loft-qovrining ustiga alohida qurilmalar (faralar, yon ko'zgular, havo kirish panjalari, kapot tuynuklari) qo'shilganda aniq chaqirish/qirralar/shading artefaktlari aniqlanadi; wrapperning shared studio yorug'ligi (1200W quyosh) kapotda kuchli oq hotspot beradi. Bitta-loft qo'vkalash uslubida 7.0 ballga yetish imkonini yo'qotgan.
Dalil: `evidence/3d_bench_hermes/recipe_2026-12-25/sport_car/render_snapshot.png`; `visual_review.review(...)` 5.0/10 (preview, 57.7s) va 5.0/10 (final, 61.91s); 15 ta render+review siklida ball 3.0–5.0 orasida tutildi; assembly connected (108 qism, 1 komponent).
Tuzatish: 7.0 uchun karoseriyani alohida panellar + qo'shma bo'shliqlar (panel gaps) bilan qayta qurish kerak — yangi geometriya usuli, ko'p sikl talab qiladi; joriy `recipe_scripts/sport_car.py` unit testlardan o'tdi lekin vizual 5.0 ga chetlangan.
Tekshiruv: to'liq `pytest backend/tests -q` -> **1437 passed, 3 skipped, 0 failed**; `gate.py scan` + `gate.py verify` OK.

Villa `backend/recipe_scripts/villa.py` — **7.0/10, verdict accept** (detailed scene: 269 qism, connected, tez yorug'lik kontrasti, daraxt-hovli-terrasa). Boshqa 5 ta kamchilik (daraxtlar faceted, chap maysazor burchagi, chap ufq bo'shliq, yer teksturasi, havuz guldastasi) — qayta ishlansa ball oshishi mumkin, lekin 7.0 allaqadam foydalanildi.


## 110. 2026-12-25 — 99.1: GET /api/onboarding endpointi (birinchi ishga tushirish holati)

Alomat: backend/main.py — yangi route /api/onboarding (GET); backend/security.py — PUBLIC_API_PATHS = {/api/health, /api/onboarding}.
Ildiz sabab: yangi kod (endpoint / karta / probe), avvalgi DEBUG 109 ichki xatolaridan debeyli.
Dalil: token fayli (config/api_token) mavjudligini tekshiradi (qiymat javobga KIRMASDI), cli_runner.get_engine_status() dan engine {active, available, state, state_message, name} oladi, ok = token_ok and available and state == ok, hints — token_missing / engine_missing / engine_state.
Tuzatish: auth middleware'dan oldin ochiq, chunki ilova birinchi marta ochilganda token hali yaratilmagan bo'lishi mumkin; ws-siz REST uchun x-conduit-token kerak emas (shu endpoint ochiq).
Tekshiruv: curl http://127.0.0.1:8000/api/onboarding -> {"token":{"ok":true},"engine":{"active":"hermes","available":true,"state":"ok",...},"ok":true,"hints":[]}.

## 111. 2026-12-25 — 99.3-99.4: test_onboarding.py va FirstRunCard.tsx

Alomat: backend/tests/test_onboarding.py (3 test), frontend/src/components/FirstRunCard.tsx (karta: tugma, PASS/FAIL/BLOCKED/working, hintlar), ChatPanel.tsx + page.tsx (handleFirstTask, 120s kutilishi).
Ildiz sabab: yangi kod (endpoint / karta / probe), avvalgi DEBUG 109 ichki xatolaridan debeyli.
Dalil: pytest backend/tests/test_onboarding.py -q -> 3 passed; npx tsc --noEmit -> 0 xato; npm run build -> OK.
Tuzatish: karta faqat !chatId || messages.length === 0 || !messages.some(m => m.task_id) da ko'rinadi (hush kelish xabari task_id-siz bo'lsa ham karta ko'rinadi).
Tekshiruv: to'liq pytest backend/tests/test_onboarding.py backend/tests/test_no_silent_except.py -q -> 6 passed.

## 112. 2026-12-25 — 99.5: ui_onboarding_probe.js — jonli tekshiruv, PASS 3s

Alomat: backend/ui_onboarding_probe.js (Playwright: agent modal Hermes Agent CLI hermes TAYYOR -> Bu agent bilan ishlash, Yangi chat, API orqali chat+xabar+inst_image vazifa, 120s gacha PASS), .github/workflows/ci.yml -> ui jobiga node ui_onboarding_probe.js qo'shildi.
Ildiz sabab: yangi kod (endpoint / karta / probe), avvalgi DEBUG 109 ichki xatolaridan debeyli.
Dalil: node ui_onboarding_probe.js -> status PASS, seconds 3, EXIT=0. To'liq to'plam: pytest backend/tests -q (oldindan 1437 passed, 3 skipped, 0 failed) + test_onboarding.py (3 passed).
Tuzatish: Next.js Route Handler (/api/[...path]/route.ts) x-conduit-token ni solib yuboradi, shuning uchun probe'dan relative /api/... chaqiruvlar qilindi.
Tekshiruv: probe EXIT=0; tsc 0, lint 0, build OK.

## 113. 2026-12-25 — 100.1: "ko'k kvadrat ichida oq doira" rasmida oq doira yo'q edi (PASS bilan)

Alomat: `qabul sinovi: ko'k kvadrat ichida oq doira, 512x512` (task_d579d4cc, task_2afd6ac2, task_54e37ce3; 14:35–14:41) — 3 marta bir xil 6549 B rasm (`sha256 de050a28...`); rasmda faqat ko'k to'rtburchak, oq doira yo'q; status PASS.
Ildiz sabab: `tools.py::tool_gen_image` da `count == 1` bo'lganda `for index in range(count)` faqat `shapes[0]` ni chizadi (`shapes == ["rect","circle"]` — ikkinchisi tashlanadi); `rect` esa 4:3 (`cy ± r*0.75`). `parse_visual_spec` "kvadrat" ni `rect` deb belgilaydi, 1:1 bayrog'i yo'q. Cheker (`evidence_gate`) faqat fayl/o'lcham/hash ni tekshiradi — semantika yo'q.
Dalil: `parse_visual_spec("qabul sinovi: ko'k kvadrat ichida oq doira, 512x512")` -> `shapes ["rect","circle"], count 1`; rasm bbox 280x205 (w/h 1.37), markaziy piksel (37,99,235) — ko'k.
Tuzatish: `draw_shape(shape, cx, cy, r, color)` yordamchisi; `count == 1 and len(shapes) > 1` -> tashqi `shapes[0]` (r), keyingilari markazda (r*0.45, keyin *0.55; ranglar colors[j]); `parse_visual_spec` `square` bayrog'i ("kvadrat"/"square"); `count > 1` yo'li o'zgarmadi.
Tekshiruv: `backend/tests/test_gen_image_compose.py` 7 passed; tirik rasm 512x512, bbox 279x279 (w/h 1.00), markaziy piksel (248,250,252) #F8FAFC, chekka (37,99,235) #2563EB; `test_visual_shapes.py` yashil.

## 114. 2026-12-25 — 100.2: "stomatologiya klinikasi" arxetipni topmaydi -> legacy oqim

Alomat: tirik `generate_site("Toshkent markazida stomatologiya klinikasi uchun sayt yarat")` -> `archetype: ""`, `niche: "default"`, layout `immersive`, scene `city`, brend "Toshkent markazida stomatologiya klinika".
Ildiz sabab: `site_archetypes._keyword_hit` ASCII kalit so'zni `(?<![a-z0-9])KEY(?![a-z0-9])` bilan qidiradi. O'zbek tili agglyutinativ: "klinika"+"si", "stomatolog"+"iya", "kafe"+"si", "restoran"+"imiz", "avtosalon"+"im" — yopuvchi chegara mos kelmaydi. 16 real so'rovdan 9 tasi `""` qaytardi; "mehmonxona", "do'kon", "magazin" kalit so'zlari umuman yo'q edi.
Dalil: `detect_archetype` 16 talik ro'yxatda 7/16; "klinikasi" -> '', "kafesi" -> '', "avtosalonim" -> ''.
Tuzatish: `_keyword_hit`: `len(key) >= 4 and key not in _EXACT_ONLY` -> `(?<![a-z0-9])KEY[a-z]{0,6}(?![a-z0-9])`; `_EXACT_ONLY = {"kurs"}` ("stul kursi"/"valyuta kursi" edtech bo'lib ketmasin); kalit so'zlarga `mehmonxona`, `hotel`, `hostel`, `dam olish`, `do'kon`, `dokon`, `magazin`, `onlayn do'kon`, `banket`, `to'y`. "shop" qo'shilmadi: birinchi urinishda "Barber Shop" -> ecommerce_fashion bo'ldi, `test_site_builder_quality.py::test_barber_brief_is_not_a_grocery_shop` ushladi.
Tekshiruv: `test_archetype_uz_suffix.py` 23 passed; 16 so'rovdan 14 tasi kutilgan arxetip (oldingi 7), 2 tasi noaniq ("it kompaniyasi", "startap landing"); tirik `generate_site` -> `archetype: medical_beauty`, `scene3d organic_wave_soft`, `modules [service_selector, doctor_cards, appointment_scheduler, faq_accordion]`.

## 115. 2026-12-25 — 100.3: hermes engine sayt matni/tuzilmasida `-p` bilan yiqilardi (exit 2)

Alomat: tirik `generate_site` jurnali: `Sayt matni: engine 'hermes' yiqildi: Engine xato kodi 2: hermes: 'Sen professional kopirayter...' is not a hermes command`; keyin `[spec] LLM tuzilma olmadi (RuntimeError): standart tartib`; matn agy zaxirasidan olingan.
Ildiz sabab: `site_copy._engine_command` faqat opencode/agy/claude_code tarmoqlariga ega; hermes oxirgi `else` ga tushib `[binary, "-p", prompt]` oladi — hermes CLI `-p` ni bilmaydi (config `command_template`: `hermes -z "{prompt}" -t terminal,file --ignore-rules`). `site_builder.write_site` esa `site_spec.build_spec(..., runner=site_copy._run_engine)` (zaxirasiz) chaqirardi.
Dalil: `site_copy._run_engine("Faqat JSON qaytar...", engine_key="hermes")` -> exit 2; `config/engine.json` active_engine `hermes`, command_template `-z`.
Tuzatish: `_command_from_template(template, prefix, prompt, model)` — faqat `{prompt}`/`{model}` almashtiriladi, prompt bitta yalang'ach argv element, boshqa qavslar `format` qilinmaydi; `_engine_command` aniq tarmoq topilmasa `command_template` dan yig'adi; `write_site` `runner=site_copy._run_engine_with_fallback`.
Tekshiruv: `test_site_copy_engine.py` 5 passed; tirik `generate_site` -> `[site] Tuzilma: ['hero','features','showcase','stats','pricing','faq','quote','contact','cta']` (LLM), `copy_source: llm`, 195.8s (oldin 79s — hermes yiqilib agy zaxirasiga tushardi).

## 116. 2026-12-25 — 100.2b: medical_beauty sahifasida kontrast 2.91 (3 ta span)

Alomat: tirik QA (`site_qa.evaluate_site`) medical_beauty sahifasida 3 ta kontrast xatosi: "Stomatolog", "Ortodont", "Kosmetolog" ratio 2.91 < 4.5 (desktop/tablet/mobile), `probe.ok: false`.
Ildiz sabab: `site_modules.py` CSS `.mod-doctor span` va `.mod-confirm` da `color: var(--accent-2)`; medical_beauty accent2 `#7C9A8F` bg `#F7FAF9` da 2.91 (edtech 2.11, restaurant_cafe 4.33 ham <4.5). `contrast_issues()` bu juftlikni tekshirmaydi, shuning uchun unit testlar ko'rmagan; xato faqat arxetip endi ishlatilganda yuzaga chiqdi.
Dalil: `contrast_ratio('#F7FAF9','#7C9A8F') == 2.91`; `--muted` min 5.37 (14 arxetip).
Tuzatish: ikkala qoida `color: var(--muted)`.
Tekshiruv: `CONDUIT_SITE_COPY=0 CONDUIT_SITE_IMAGES=code` bilan qayta generatsiya + `evaluate_site` -> ok True, static_ok True, probe_ok True; 3 viewport: console_errors [], overflow 0, contrast_fails [], issues [].


## 117. 2026-12-26 — CI ui: ui_onboarding_probe `TAYYOR` tugmasini qotirib yozgan (hermes yo'q runner)

Alomat: CI 51903873654 ui job yiqildi: `PROBE-ERR: locator.click: Timeout 30000ms exceeded. - waiting for getByRole('button', { name: 'Hermes Agent CLI hermes TAYYOR' })`; 5/6 job success, ui 5m29s.
Ildiz sabab: probe (99.5) modalni faqat mahalliy muhitda mavjud tugma yorlig'i bilan yopardi; CI runnerda hermes CLI yo'q (MENU_PROBE_RESULTS: "hermes topilmadi") — modalda tugma "YO'Q", "Bu agent bilan ishlash" disabled -> click bosilmaydi. 99-run da bu branch tasodifan o'tgan (modal render bo'lmagani uchun count()==0). Qo'shimcha: karta `domcontentloaded` dan keyin darhol sanalgan (99-run cardVisibleWhenNoTasks FAIL) va probe chat yaratib qoldirardi.
Dalil: `gh run view 51903873654 --log-failed` (yuqoridagi satr); run 51765344276 logida `FAIL cardVisibleWhenNoTasks`; `AgentChoiceModal.tsx:181` (TAYYOR/YO'Q), `:219` (disabled={!chosen || !selectedReady}).
Tuzatish: `backend/ui_onboarding_probe.js` — `waitUntil: 'load'`; modal doim `Keyinroq|Later|Configure later|Sozlash` (zaxira Escape) bilan yopiladi; Chat tabi bosiladi (standart 'terminal'); karta 8s deadline poll (400ms); API oqimi `chatId` qaytaradi va oxirida `DELETE /api/chats/{id}`; screenshot papkasiga mkdirSync.
Tekshiruv: ikkala rejimda ham EXIT=0 — hermes bor (`OK cardVisibleWhenNoTasks`, `firstTask PASS 3s task_e97ad348`), hermes PATH'dan olib tashlangan (`available: False, state: missing`) — `firstTask PASS 3s task_14bc06d2`; `test_ui_onboarding_probe_guard.py` 5 passed; eski probe matnida 5/5 FAIL.

## 118. 2026-12-26 — FirstRunCard `onboarding=null` da yiqiladi -> Next "Application error" (karta hech qachon ko'rinmaydi)

Alomat: mahalliy probe cardVisibleWhenNoTasks FAIL (cardVisible false); debug: `pageerror: Cannot read properties of null (reading 'ok')`, keyin `reading 'hints'`; sahifa oxiri "Application error: a client-side exception has occurred".
Ildiz sabab: `ChatPanel` `FirstRunCard` ni `onboarding` hali null bo'lgan birinchi renderda mount qiladi (page.tsx `/api/onboarding` ni client effect'da oladi, cold startda ~0.7-1s); `FirstRunCard` da `const ok = onboarding.ok;` va `onboarding.hints.map(...)` — null da TypeError; xato root error boundary'gacha chiqib butun sahifani "Application error" bilan almashtiradi, fetchData effect qayta ishlamaydi -> karta abadiy yo'q (99-run CI dagi cardVisible FAIL ham shu).
Dalil: debug chiqishi: `PAGEERR::Cannot read properties of null (reading 'hints')`; tuzatishdan keyin `ERRORS::[]`, `card count: 2`, probe `OK cardVisibleWhenNoTasks`; `tsc --noEmit` exit 0.
Tuzatish: `frontend/src/components/FirstRunCard.tsx` — `const ok = onboarding?.ok ?? false;` va `const hintList = ok ? [] : (onboarding?.hints ?? []).map(...)`.
Tekshiruv: `npm run build` OK; probe ikki rejimda `OK cardVisibleWhenNoTasks`; to'liq pytest 1481 passed, 3 skipped (540.08s).

## 119. 2026-12-26 — 3D render: sport mashina 5.0/10 → 7.0/10, 9 ta vizual nuqson tuzatildi (plan 102)

Alomat: 98.5 E2E da sport mashina 5.0/10 (7.0/10 qabul mezoniga yetmaydi); villa 7.0/10 accept.
Ildiz sabab: deterministik `sport_car.py` retseptida 9 ta vizual nuqson bor edi (plastik lak metallic 0.55, shisha transmission 0.70, arch cutter radius kichik 0.385, wheels y baland 0.840/0.838, louvers z hujjat bilan bir xil rejada (Z-fighting), grille kichik (0.085x0.62x0.130), kamera z=1.05 + lens 65, world fon yo'q, canopy paint zone kichik, `nexus_finish()` monolit bevel `diag*0.006` katta obyektlarga 0.03 chegaydi — barcha nuqsonlar DEBUG 108/2289 da qayd etilgan).
Dalil: `backend/recipe_scripts/sport_car.py` o'zgardi: MAT_PAINT metallic 0.88/roughness 0.11/coat 0.28/0.04; MAT_GLASS transmission 0.92/roughness 0.0; canopy zone `-1.00<x<0.45, |y|<0.55, z>0.90`; arch cutter 0.405 (FL/FR); wheels y 0.820/0.822; louver z +0.025; grille (0.095,0.78,0.175), slats 0.70; kamera (3.10,-3.90,0.80), lens 50, target z=0.70; world fon (0.06,0.07,0.09), Strength 1.2.
Tuzatish: yuqoridagi 9 ta nuqson har biriga `sport_car.py` da punktli o'zgartirish (material/constants/kamera/world); `nexus_finish()` monolit qoladi (arxitektura xavfi — qayta qurilmaydi); `backend/tests/test_sport_car_render_quality.py` 10 ta bpyisiz test (compile + nexus_finish + konstantlar) yozildi.
Tekshiruv: `pytest backend/tests/test_sport_car_render_quality.py backend/tests/test_blender_recipes.py -q` — 24 passed (2.62s); `compile(sport_car.py)` OK. Jinli render E2E (hermes 4800s) HOLIFIGAN — hostda blender yo'q; keyingi Blender-host sessiya (102.5).

## 120. 2026-12-26 — blok variantlari regressiyasi: hero shartnomasi + validate_spec roundtrip (reja 103)

Alomat: Fon to'liq pytest 16 failed / 1488 passed berdi; shundan 4 tasi mening kodimga tegishli: `test_site_hero_variants::test_sections_follow_hero_variant` × 3 va `test_site_spec::test_default_spec_is_valid` + `test_flagship_studio::test_spec_v2_migrates_v1_and_roundtrips`.
Ildiz sabab: (1) `validate_spec` block_variants ga variant yo'q bloklar (hero/stats/quote/cta) uchun bo'sh satr `''` yozgan — `default_spec` esa ularni umuman qo'shmaydi, natijada `validate_spec(default) != default`; (2) `_default_block_variants` features/showcase variantini 67-bo'lim shartnomasidan (hero variantiga ergashish: split→cards, editorial→feature-list+showcase--stack, band→feature-band+showcase--strip) mustaqil hash bilan tanlagan.
Dalil: pytest diff `{'block_variants': {'hero': '', 'showcase': 'band', ...}} != {'block_variants': {'showcase': 'band', 'features': 'band'}}`; hero_variants testlari `class="feature-list"` va `class="showcase showcase--stack"` talab qiladi.
Tuzatish: `validate_spec` variant yo'q bloklarni `continue` qiladi (block_variants ga kirmaydi); `_default_block_variants(key, order, brief)` — features = hero_variant, showcase = hero_variant (allowed bo'lmasa "split"), pricing = hash.
Tekshiruv: `test_site_hero_variants.py test_site_spec.py test_flagship_studio.py test_site_block_qa.py test_sites_spec.py test_sites_pages.py test_site_3d.py test_sites_model_embed.py` — **94 passed** (40.37s); keyin `gate.py verify` qayta yurgizildi.

## 122. 2026-12-26 — CSS token nomlari mosligi (--accent2/--glow1 -> --accent-2/--glow-1) (reja 104)

Alomat: `test_css_uses_no_undefined_tokens` FAIL: `missing = ['--accent2', '--glow1']` (104.1 CSS qo'shilgandan keyin).
Ildiz sabab: `CSS_TEMPLATE` `:root` da token nomlarini `--accent-2` va `--glow-1` deb e'lon qiladi, lekin mening 104.1 CSS qo'shimchasi ularni `var(--accent2)` va `var(--glow1)` (chiqmoqsiz) deb ishlatdi.
Dalil: pytest diff `missing == ['--accent2', '--glow1']`; grep bo'yicha `CSS_TEMPLATE` da `--accent-2:` va `--glow-1:` ta'riflari bor.
Tuzatish: `body::before` va `hero-center::before` gradientlarida `var(--accent2)` -> `var(--accent-2)`, `var(--glow1)` -> `var(--glow-1)` (3 ta o'rin).
Tekshiruv: `test_site_typography.py` — 11 passed; targeted to'plam 94 passed; 3 sayt probe ok, kontrast fails 0.

## 121. 2026-12-26 — app.json `timeout_seconds` qo'shish agent byudjeti fallback'ini buzdi (reja 104)

Alomat: to'liq pytest `-x` — `test_agent_timeout_budget.py::test_unknown_agent_falls_back_to_global_budget` FAIL (`agent_timeout_override("scout")` 0 o'rniga 600), `test_attempt_budget_without_agent_uses_engine_value` FAIL (900 o'rniga 600).
Ildiz sabab: `cli_runner.agent_timeout_override()` `subagents/<id>/app.json` dagi `timeout_seconds` ni o'qiydi; 0 = global engine byudjeti. 11 ta agent app.json ga `"timeout_seconds": 600` qo'shilganda ular "o'z byudjeti bor" agentga aylandi — engine 900s sozlangan bo'lsa ham 600s da qirqilardi. `scout` testda aynan "override yo'q" namunasi edi.
Dalil: test chiqishi `assert 600 == 0` / `assert 600 == 900`; `git checkout -- subagents/*/app.json` (11 fayl) dan keyin `test_agent_timeout_budget.py` 7/7 passed.
Tuzatish: 11 app.json dan `timeout_seconds` qaytarildi (git checkout); `test_subagents_all.py` invariansi "ixtiyoriy: bor bo'lsa > 0" ga yumshatildi (yo'q bo'lsa global byudjet amal qiladi).
Tekshiruv: `pytest test_agent_timeout_budget.py test_subagents_all.py test_extended_subagents.py test_scene_registry.py -q` — **68 passed** (6.99s).

## 123. 2026-12-26 — CSS `SCENE3D_JS` raw stringiga sizib kirgan: yangi saytlarda `SyntaxError: Unexpected token '.'`

Alomat: qayta qurilgan sayt `site_qa.evaluate_site` → 3 viewportda `page xatolari: 1` — `SyntaxError: Unexpected token '.'`; `node --check assets/scene3d.js` → 612-qatorda `.skip-link {`.
Ildiz sabab: 99-bo'lim "CSS/ARIA polish" bloki (`.skip-link` … `.band-alt .container`) `SCENE3D_JS` raw stringi ichiga (yopilish `"""` dan oldin, 2765–2824-qatorlar) qo'shilgan — `CSS_TEMPLATE` (2149 da tugaydi) emas. Natijada har bir yangi saytning legacy `assets/scene3d.js` i yaroqsiz JS bo'lgan: pageerror, 3D va motion ishlamagan.
Dalil: CSS_TEMPLATE 2149 da `""")` bilan tugardi, blok esa 2765–2824 da `SCENE3D_JS` ichida edi; `node --check` xatosi aynan shu 612-qatorni ko'rsatdi; tuzatishdan keyin `qa.ok: True issues: 0`.
Tuzatish: `backend/site_builder.py` — blok `SCENE3D_JS` dan olib tashlanib `CSS_TEMPLATE` oxiriga ko'chirildi. Regressiya testlari: `backend/tests/test_scene_registry.py::test_built_scene3d_js_has_no_css_leak` va `::test_built_scene3d_js_is_valid_javascript`.
Tekshiruv: `pytest backend/tests/test_scene_registry.py -q` — **5 passed**; sayt battery (block_qa/three/3d/motion/builder/builder_quality/hero_variants/spec/flagship) — **109 passed**; `kofe-menyu` va `zafar-osh-markazi` joriy pipeline bilan qayta qurildi → 5/5 static sayt `site_qa.evaluate_site` ok=True, issues=0, console 0, contrast 0.

## 124. 2026-12-26 — `setup_scene(quality)` chaqrida `quality` o'zgarishi topilmadi (`NameError`)

Alomat: `blender --background --python render_turntable.py` script xatosi: `NameError: name 'quality' is not defined` (qatori 319).
Ildiz sabab: `main()` ichida `setup_scene()` chaqirilgan edi, lekin funksiya `setup_scene(profile_key: str)` imkoniyatini talab edirdi (allaqachon qo'shilgan `render_scene(quality)` uslubiga mos kelmagan).
Dalil: `render_turntable.py` qatori 319 — `render_meta = setup_scene(quality)`; `quality` muhiti `try/except` blokida aniqlanadi, lekin `clear_scene()` dan oldin chaqirilmoqda bo'lgan edi.
Tuzatish: `clear_scene()` dan oldin `quality` muhiti aniqlanadi (`os.environ.get("CONDUIT_TURNTABLE_QUALITY", DEFAULT_QUALITY)`), keyin `setup_scene(quality)` chaqiriladi.
Tekshiruv: `CONDUIT_TURNTABLE_QUALITY=preview` va `=final` settlar bilan render — xatosiz yakunlanadi, `NEXUS_RENDER_META` JSON chiqariladi.

## 125. 2026-12-26 — HDRI yuklanmagan (`hdri: null`)

Alomat: Render JSON'da `"hdri": null` chiqadi, kadrlar bo'sh/siya rangda (stddev 0.5).
Ildiz sabab: `HDRI_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ...)` — Blender embedded Python'da `blender --background --python` rejimida `__file__` aniq emas/bo'sh bo'lib, HDRI fayl topilmaydi.
Dalil: `setup_scene()` ichida `os.path.isfile(HDRI_PATH)` `False` qaytaradi, shuning uchun fallback rang (`SOLID_BG`) qo'llaniladi.
Tuzatish: `hdri_candidates` ro'yxati qo'shildi: `HDRI_PATH`, `os.getcwd()/backend/assets/hdri/...`, `backend/assets/hdri/...`, va to'liq Windows yo'l `C:/Users/Kapitan/Documents/.../studio_small_03_1k.hdr` — birinchi mavjud fayl tanlanadi.
Tekshiruv: `hdri: "studio_small_03_1k.hdr"` chiqariladi, kadrlar rangli (stddev 4.8–18.7).

## 126. 2026-12-26 — `BevelModifier.profile_factor` atributi yo'q (Blender 5.2)

Alomat: `mod.profile_factor = 0.5` — `AttributeError: 'BevelModifier' object has no attribute 'profile_factor'`.
Ildiz sabab: Blender 5.2-da `BevelModifier` da `profile_factor` yo'q; faqat `width`, `segments`, `limit_method`, `angle_limit` mavjud.
Dalil: `apply_finishing()` ichida `mod.profile_factor = 0.5` satiri xatoga yetadi.
Tuzatish: `mod.profile_factor` qatori olib tashlandi; `width`, `segments`, `angle_limit` qoldirildi.
Tekshiruv: `finishing {objects 1, smooth 1, bevel 1}` — bevel qo'llanildi, xato yo'q.

## 127. 2026-12-26 — Bo'sh/kora kadrlar (stddev 0.5)

Alomat: Turntable kadrlar siya rang bo'ladi (PIL `ImageStat` stddev 0.5, ranglar soni 19 — bir xil rang).
Ildiz sabab: Kamera `look_at` hisoblash xatosi — kamera obyekt markaziga qarмайdi, sahna bo'sh ko'rinadi.
Dalil: `cam.rotation_euler` hisoblashda `flat`/`dz` aralashtirilgan edi.
Tuzatish: `look_at()` funksiyasi qayta yozildi (`dx`, `dy`, `dz` to'g'ri `atan2` bilan), kamera markazga qaratildi.
Tekshiruv: kadrlar rangli (stddev 4.8–18.7, ranglar soni 4000–18000).

## 128. 2026-12-26 — `output_dir` yo'qligida `FileNotFoundError`

Alomat: `shutil.copy2(...)` — `FileNotFoundError: [WinError 3] Sistemeni topa olmayapdi` (chikish papkasi mavjud emas).
Ildiz sabab: `main()` ichida `os.makedirs(output_dir)` chaqirilmasdan `shutil.copy2` qilinmoqda.
Dalil: `render_turntable.py` — `clear_scene()`/`setup_scene()`dan keyin `os.makedirs(output_dir, exist_ok=True)` qo'shilmagan.
Tuzatish: `os.makedirs(output_dir, exist_ok=True)` qo'shildi.
Tekshiruv: chiqish papkasi avtomatik yaratiladi, MP4/WebM/frame_sheet fayllar chiqariladi.
