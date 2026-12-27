# MIYALAR — mustaqil tanqidlar, 2026-12-02

Har besh miya reja qoralamasini alohida olgan, boshqa miyalarning javobi ko'rsatilmagan.

## 1. Arxitektor

Muammolar: PASS ni faqat `cli_runner` da tuzatish yetarli emas — `brain.py:361-376`, `kernel.py:383`, `scout_executor.py:205/290`, `inspector_executor.py:106`, `main.py:757/1192/1624` ham yozadi. Ikkinchi mustaqil `evidence_verifier` yaratish `tool_check_goal` (`tools.py:840-908`) bilan zidd hukm beradi; agentning o'z bayt/mesh soni ishonchsiz. `_fresh_evidence_issue` faqat screenshot mtime ini tekshiradi, `captured_at` ni agent yozadi, `CONDUIT_TASK_STARTED_AT` backend `check_goal` da yo'q. `_builtin_goal_evaluator` faqat matnni tekshiradi, `NEEDS_INSPECTION` PASS deb o'qilishi mumkin. Test izolyatsiyasi ikki `WORKSPACES_ROOT`, `STATIC_SCREENSHOTS`, `user_memory.DB_PATH` va import paytidagi `makedirs` sabab to'liq emas. `NEXUS_SOFT_ARCHIVE=0` eski kubni yangi vazifaga dalil qiladi.

Tavsiya: yagona `finalize_task(task_id, claim, evidence)` chiqish nuqtasi; bitta `EvidenceGate` ni `tool_check_goal` ustiga qurish; 3D uchun PNG va GLB ikkalasini talab qilish; natijani strukturaviy JSON qilib DB ga yozish; bitta `isolated_runtime` fixture; arxivlashni o'chirishga yo'l qo'ymaslik; besh regressiya holati (fayl yo'q, eski kub, triangles=0, boshqa modullar, ketma-ket vazifalar).

## 2. Skeptik

Muammolar: `mtime >= task_time` ishonchsiz — DB 20:11, fayl 10:18, farq 10 soat; `touch` bilan vaqtni o'zgartirish nazoratni ma'nosiz qiladi. "60 mesh, 201808 bayt" kabi sonlar osongina soxtalashtiriladi, tegishli obyekt yo'q. `check_goal` ning o'zi matn evaluatoriga tayanadi. Test izolyatsiyasi stali PNG ni "yangi" deb hisoblashi mumkin. Arxivlashni env bilan o'chirish va o'z hisobotiga ishonish noto'g'ri. Xuddi shu yiqilgan yo'l bilan qayta tekshirish hech narsa isbotlamaydi.

Tavsiya: vaqt o'rniga kontent hash va ketma-keladigan yozish tartibi; verifikator hech qanday artefakt yaratmasligi; eski `task_c444c18b` "dalil yo'q / FAIL" deb ko'rsatilishi; mustaqil GLB/PNG parser; faqat deterministik tasdiqlar; regressionda soxta GLB, eski PNG va soat farqi majburiy; natijani DEBUG/TEST ga haqiqiy chiqish bilan yozish.

## 3. Xavfsizlik

Muammolar: `get_agent_workspace()` (`workspace_manager.py:29-30`), `execute_blender_headless` (`app_adapter.py:1085-1090`) va `stabilize_artifacts` (`pipeline.py:225,244`) `agent_id`/`pipeline_id` ni tozalamay `os.path.join` ga beradi — `..` bilan chegaradan chiqish. `check_goal` (`tools.py:843-871`) ixtiyoriy `model/glb/render` yo'lini o'qiydi, `.env` yoki tokenlarni tekshirish orqali oshkor qilishi mumkin; GLB `json_len` chegaralanmagan, Pillow decompression-bomb, symlink kuzatiladi. Testlar ishchi `backend/conduit.db` ga `DELETE FROM resource_ledger` yozadi (`conftest.py:60-97`). Arxivlashda nom to'qnashuvi eski arxivni ustiga yozadi; `restore_generated_data_files` foydalanuvchi o'zgarishini jim qaytaradi. Tokenlar 0600 siz, `/api/tokens` autentifikatsiyasiz, xom stderr logga chiqadi.

Tavsiya: barcha id yo'llariga `^[A-Za-z0-9_-]{1,64}$`, `resolve_safe_path`, `lstat` orqali symlink rad etish; GLB magic va `json_len <= 1MB`; `Image.MAX_IMAGE_PIXELS`; arxivlashda `uuid` + `copy2` + hash, so'ngra o'chirish; test DB sini `tmp_path` ga o'tkazish; loglarni sanitize qilish. Token autentifikatsiyasi va ACL alohida tasdiq talab qiladi — bu rejaga kiritilmaydi.

## 4. Tester

Muammolar: 3D tekshiruv kalitlari (`render`, `model`) `cli_runner.py:1842` da heber yuborilmaydi, shuning uchun `tools.py:841-878` ishlamaydi; `cli_runner.py:1213-1222` agent VERDICT ini tasdiqlovsiz PASS qiladi. Testlar ishchi papkaga yozadi: `render_snapshot.png` 10:18 va 23:35 da ustiga yozilgan. Robot GLB yo'q emas — `history/20261201-204231_task_2462744b/humanoid_robot.glb` da bor, 201808 B / 60 mesh / 5232 triangle, lekin keyingi vazifa uni arxivida qoldirgan. Hujjatdagi "46 modul" eskirgan: o'lchangan natija **52 modul, 329.7s, 52/52 yashil**; eng sekin 8 modul ~169s. Ishchi fayllar hash ini oldin/keyin solishtirish yo'q.

Tavsiya: avval qizil testlarni qo'sh (VERDICT dalilsiz PASS, check_goal majburiyati, izolyatsiya, arxivlash, E2E mosligi); faqat chiqish yo'lini `tmp_path` ga o'zgartir, validatorlarni monkeypatch qilma; freshlik uchun `mtime` emas, joriy `task_id` papkasi va o'lchangan bayt/mesh; dalilni `evidence/<task_id>/` ga nusxala; oxirida 52 modul + voice 68 + frontend qayta tekshir. Yangi o'lchov 340–360s kutiladi.

## 5. Foydalanuvchi / UX

Muammolar: foydalanuvchi "tayyor" so'ziga ishonmaydi — fayl yo'li, hajmi va ochib ko'rish imkoniyati kerak. Yiqilganda xabar qaysi bosqichda nima yetishmayotgani va keyin nima qilish kerakligini aytmaydi. Jim arxivlash fayl yo'qolganga o'xshaydi. "Universal" degani hayvon, uy, transport va robot uchun bir xil sifat demak; eski mashina skriptining ko'chib kelishi bu ishonchni buzadi.

Tavsiya: har vazifada "Tekshiruv natijasi" bloki (yo'l, bayt, o'lcham, mesh soni); xatoda sabab + bosqich + keyingi qadam; arxivlashda "N eski fayl arxivga ko'chirildi, o'chirilmadi" xabari; to'rt mavzu bo'yicha parametrli test; kutish paytida progress ko'rsatish (bu rejaga kiritilmaydi).

## 6. Qaror

Kelishmovchiliklar: Skeptik vaqt nazoratini butunlay olib tashlashni istadi; rejada marker fayl bilan bir xil soatda `st_mtime_ns` solishtirish va hash qo'shish tanlandi — DB ISO vaqti bilan solishtirish yo'q. Arxitektor ikkinchi verifikatordan voz kechishni talab qildi; yagona `EvidenceGate` va markaziy `finalize_task` qabul qilindi. Xavfsizlikning token ACL va `/api/tokens` autentifikatsiyasi bo'yicha tavsiyasi foydalanuvchi tasdiqlamagan yangi katta doira bo'lgani uchun rejaga kiritilmadi; yo'l/hash/GLB xavfsizligi kiritildi. Foydalanuvchining progress UI taklifi alohida vazifa sifatida qoldirildi; ko'rinadigan tekshiruv natijasi va arxiv xabari kiritildi. Testerning oxirgi E2E taklifi qabul qilindi, lekin bir marta bilan cheklandi.

Qo'shimcha qaror: Testerning GLB topilishi birinchi gipotezani (agent yolg'on gapirgan) rad etdi. Asosiy ildiz — dalilning task bilan bog'lanmaganligi: keyingi vazifa uni `history/` ga ko'chirgan, test esa render ustiga yozgan. Shu sabab REJA ga `evidence/<task_id>/` ga majburiy nusxalash va `history/` ni dalil sifatida rad etish qo'shildi; bu o'zgarish uchun foydalanuvchidan qayta tasdiq olindi.

Hal qilinmagan foydalanuvchi savoli yo'q.

## 7. Multi-miya — haqiqiy sifat rejasi (2026-12-06)

**Arxitektor.** 9.1 (task papkasi) eng arzon va eng katta teshikni yopadi: dalil vazifaga bog'lanmagan. 9.2 da kontrakt prompt bilan bir manbadan (tools registry) generatsiya qilinishi shart, aks holda ikki manba darhol ajralib ketadi. 9.3 ni 9.1 va 9.2 dan keyin qilish kerak — resume ishonchsiz dalilni qayta ishlab chiqarsa, eski xatolar takrorlanadi.

**Skeptik.** Dastlabki 6 qadamning 4 tasi hisobotni tuzatardi, sifatni emas. 338/531 BLOCKED oddiy restart artefakti; ularni "resume" qilish yangi quyi tizim (DB checkpoint, state machine, UI, `conduit wait`, purge). Rubrikani majburiy qilish `inst_*` (101 PASS ning 44 tasi) uchun behuda LLM chaqiruvi yoki soxta NEEDS_INSPECTION beradi. Hujjat sonini "158→98" deb qisqartirish o'lchovi noto'g'ri edi: umumiy .md 467, loyihaniki 158.

**Xavfsizlik.** 9.1 `resolve_safe_path` bilan birga symlink va `..` ni rad etishi kerak, aks holda task papkasi yangi traversal nuqtasi bo'ladi. 9.3 da `INTERRUPTED` holati purge/WS/`wait` da qo'llanmasa, vazifa abadiy osilib qoladi. `.start` markerni qayta yozish eski dalilni "boshlanishdan oldin" deb rad etadi — resume paytida `report.json` ustiga yozilmasin.

**UX.** `INTERRUPTED` "tugagan" bo'lib ko'rinmasligi kerak; foydalanuvchi "to'xtatildi, davom ettirish" tugmasini ko'rsin. 9.2 da JSON parse xatosi foydalanuvchiga "natija formati noto'g'ri, qayta urinish" deb chiqsin, jim PASS bo'lmasin.

**Tester.** Har qadam deterministik test bilan: DB + stub + `tmp_path`, real uvicorn/LLM/sleep yo'q. Mavjud testlar `inner/*.md` va "mustaqil tekshirildi" matniga bog'liq — ularni birga yangilash shart. `gate.py` repo ichida yo'q, shuning uchun 6-qadam "gate.py verify" o'rniga `backend/scripts/gate.py` yaratish yoki skill gate'ini tashqaridan chaqirish deb yoziladi.

**Qaror.** Tartib: 9.1 → 9.2 → 9.3 → 9.4 → 9.5 → 9.6. Dastlabki rejadagi "avtomatik resume" olib tashlandi: checkpoint DB'ga yozilmaguncha resume to'liq qayta yurgizish bo'lardi. `inner/*.md` o'chirish olib tashlandi — ular real promptda tool sintaksisini beradi; o'rniga `rubric.json` (mashina o'qiy oladigan mezon) qo'shiladi. Hujjat qisqartirish "o'chirish" emas, "ko'chirish + generator" ga o'zgartirildi. `inst_*` yo'li LLM'siz qoladi. Foydalanuvchi tasdig'i kerak: 9.1-9.6 ning butun tartibi (taxminan 2-3 ish kuni).

## Multi-miya: P0 reja (2026-12-07)

Har miya rejani alohida oldi, boshqa miyalarning javobi ko'rsatilmagan.

**Arxitektor.** `@app.middleware("http")` WS'ni qoplamaydi -> pure-ASGI kerak; middleware CORS'dan keyin qo'shilsa 401 javoblarda CORS sarlavhasi yo'qoladi. Proksi yo'li `frontend/src/app` (App Router) bo'lishi shart, `frontend/app` mavjud emas. `/ws` rewrite prod `next start`da upgrade'ni proksilamaydi -> WS to'g'ridan-to'g'ri :8000 ga. `/ws/task` snapshot auth'dan oldin yuboriladi; `receive_text` loop auth xabarini "pong" deb yutishi mumkin. Token ikki yo'l bilan (brauzer + proksi) berilsa himoya teatrga aylanadi. `FileResponse` (mp4) uchun proksi `Range`/206 va sarlavhalarni saqlashi kerak. `conduit.py` token yubormasa butun CLI 401. `TestClient` default Host `testserver` -> 400.

**Skeptik.** Reja "eski testlar yashil" degani noto'g'ri: 68 `client.*`, 9 `websocket_connect`, Host/Origin/token hammasi buziladi. `..%2F` routerda 404 bo'ladi - traversal testi soxta o'tadi; haqiqiy vektor `..%5C`. `GET/POST /api/memory/{name}` dublikat emas, haqiqiy dublikat `GET /api/memory` (559 va 584). `Sec-Fetch-Site` faqat brauzerda keladi; Node/TestClient/CLI yubormaydi -> shu shartga tayanish xato. `config/api_token` ACL'i Windows'da `chmod` bilan emas. `reload=False` va Next config o'zgarishi restart talab qiladi, aks holda E2E eski kodni "OK" deb ko'rsatadi. `kernel` qatorlari: `security_score` 933, `plan_score/e1_score` 124/192.

**Xavfsizlik.** Token agentni izolyatsiya qilmaydi: agentlar bir xil foydalanuvchi huquqida va env/faylni o'qiy oladi -> bolalar env'idan olib tashlash, README'da halol yozish. Proksi backendga Origin'siz murojaat qilsa `origin_allowed(None)=True` -> proksi Origin'ni o'zgartirmasdan uzatishi va Next faqat `127.0.0.1` ga bind bo'lishi shart. `[::1]:8000` parse qavs bilan. `/ws/live` `init` auth'dan oldin ketadi. `artifacts.safe_artifact_path` faqat `abspath` -> symlink/junction orqali `config/tokens.json` berilishi mumkin. `run_isolated_script` `makedirs`ni validatsiyadan oldin qiladi.

**UX.** 401/403 hamma joyda jim yutiladi (`page.tsx:211-217`, `432-443`): approval "hal qilindi" bo'lib ko'rinadi, aslida yo'q. Terminal auth-first bo'lsa dastlabki kadrlar yo'qoladi -> ACK'gacha bufer. `onclose` 1008 sababini o'qimaydi -> sababsiz "uzildi" va 1s thunder-loop. Token "bir marta" olinadi, 401 dan keyin reloadgacha ilova o'lik. `/ws` rewrite qolishi kerak (App Router upgrade qilmaydi) - lekin prodda ishlamaydi, shuning uchun to'g'ridan-to'g'ri :8000.

**Tester.** ~93 test case Host/token gate bilan uriladi (17 fayl). Yechim: conftest import'dan oldin env token + `base_url=http://127.0.0.1:8000` + `X-Conduit-Token`; `testserver` Host ruxsat; `main._origin_is_allowed` aliasi. Soxta yashil xavfi: "status in (400,401,403)" yetarli emas - pozitiv 200 testi shart; deny-all middleware faqat negativ testlarni o'tkazadi. `%2F` 404 ni dalil qilmaslik. Mutatsiya dalili: tuzatish qaytarilsa test qizil bo'lishini bir marta qo'lda tekshirish.

### Qaror
- **Kiritildi:** pure-ASGI `SecurityMiddleware` (HTTP+WS, CORS ichkarida); `frontend/src/app/api/[...path]/route.ts` proksi token bilan, Origin uzatiladi, stream/Range saqlanadi; Next `-H 127.0.0.1`; `/ws` to'g'ridan-to'g'ri :8000, token birinchi xabar, ACK'gacha bufer, `1008` sababi UI'da; `/ws/task` va `/ws/live` da `init/snapshot` auth'dan keyin; `safe_join` hamma joyda + `artifacts`; `%5C` testlari; `tool_run_process` cwd/timeout/kill; `cli_runner` fallback exec; `conduit.py` token; conftest/test migratsiyasi; `scout` `report_card` + `inspector` hisoblangan matn; 10.7 restart qadami.
- **Rad etildi:** `/api/session/token` + `Sec-Fetch-Site: same-origin` talabi (brauzer same-origin GET'da Origin yubormaydi; Node/CLI yubormaydi) - o'rniga proksi tokeni + WS ticket. `test_no_fake_pass` da "manbada PASS yo'q" grep testi (docstring/konkatenatsiya yashiradi) - o'rniga xatti-harakat/spy. `..%2F` traversal testi (router 404 sababli soxta). Middleware'ni `BaseHTTPMiddleware` bilan qilish (WS'ni qoplamaydi).
- **Ataylab yopildi:** LAN (`192.168.*`, `10.*`, `172.*`) terminal kirishi - P0 doirasida faqat loopback; `CONDUIT_ALLOWED_HOSTS` bilan qaytarish mumkin. Bu odat o'zgarishi, README'da yoziladi.
- **Ochiq savol (foydalanuvchiga):** (1) LAN/pywebview orqali kirish kerakmi? (2) 10.7 da backend/frontendni qayta ishga tushirishga ruxsat bormi? (3) `config/api_token` faylini `Documents` (OneDrive) ichida saqlash ma'qulmi yoki `%LOCALAPPDATA%\Conduit`?

## Multi-miya: generatsiya/evolyutsiya/ulanish (2026-12-07)

### 1. Arxitektor
- Scaffold generatorni alohida modulga ajratish (project_scaffolder.py) — kernel faqat chaqiradi. Fayl shablonlari bitta joyda, testlanadi.
- Skills bloki \`build_agent_prompt ichida (bitta nuqta), \`agent_contract esa API kontraktini beradi — 17 role.md tahrirlanmaydi.

### 2. Skeptik
- "Generatsiya yaxshilandi" da'vosi faqat fayl borligi bilan bo'lmaydi: sintaksis tekshiruvi ham yetarli emas, lekin halol chegarada (
untime_verified=false).
- conduit PATH orqali chaqirilsa ham, agent token faylini o'qiy oladi — bu sandbox emas; README'da ochiq yozilishi shart.

### 3. Xavfsizlik
- Token env/argv/promptga tushmasin; proc_env.pop("CONDUIT_API_TOKEN"); conduit.py fayldan o'qiydi.
- Scaffold yo'llari safe_join; loyiha nomi regex; GET .../project/file faqat safe_join ichida.
- _mirror_to_backend token qo'shilsa, u faqat lokal 127.0.0.1 ga ketadi.

### 4. Tester
- Har da'vo uchun salbiy test: traversal, tokensiz 401, enabled=0 skill chiqmasligi, FAIL -> skill yo'q.
- E2E: agent conduit status natijasi evidence faylida; scaffold fayllari manifestda.

### 5. Foydalanuvchi / UX
- Blueprint oynasida fayl soni + "Yuklab olish"; "ishga tushirilmagan" yorlig'i — yolg'on "tayyor" yo'q.
- Evolution'da saboq mazmuni (dalil + xato) ko'rinadi; "Test" tugmasi yolg'on PASS qaytarmaydi.

### Qaror
- **Kiritildi:** project_scaffolder, scaffold status halolligi, saboq->skill->prompt halqasi, agent env/PATH/contract, tokensiz mirror tuzatish, salbiy testlar.
- **Rad etildi:** scaffold paytida 
pm install/pip install (sekin, tarmoqqa bog'liq), MCP to'liq ulash (hozir faqat scout/inspector — yolg'on bo'ladi), conduit ni allowlist tool ro'yxatiga qo'shish (testlar va semantika buziladi).
- **Ataylab o'zgartirildi:** agent CONDUIT_API_TOKEN env olmaydi (avval meros bo'lib o'tardi); LAN emas, loopback.
- **Ochiq savol:** read-only agent tokeni kerakmi? Hozir bitta token kill-all huquqini beradi — kelgusi tsikl.

## Multi-miya: 3D sayt rejasi (2026-12-09)

**Arxitektor.** Raw WebGL to'g'ri tanlov: repo'da three.js yo'q, CDN esa
offline kafolatini buzadi. 20 uchburchakli ikosaedr + bitta shader yetarli;
geometriya va shader bitta faylda, shuning uchun sayt og'irligi +6 KB.
Xavf: WebGL konteksti ochilmasa sahna bo'sh qoladi — shuning uchun CSS
fallback majburiy.

**Skeptik.** "3D" so'zi reklama bo'lib qolmasligi kerak: agar canvas bor-u
ichida hech narsa aylanmasa, bu soxta 3D. Shuning uchun FPS o'lchovi
majburiy, `webgl:true` va `fps > 0` bo'lmasa `site_quality` ogohlantiradi.
Yana bir xavf: `prefers-reduced-motion` foydalanuvchisi uchun aylanma
harakat o'chirilishi shart — bitta statik kadr.

**Xavfsizlik.** Shader matni qat'iy yozilgan (foydalanuvchi matni shaderga
tushmaydi), `innerHTML` ishlatilmaydi, canvas `aria-hidden`, sahna
ma'lumotlari faqat sonlar. Tashqi skript yo'q -> CSP va SRI muammosi yo'q.

**UX.** 3D hero matnni bosib ketmasligi kerak: canvas o'ng ustunda, matn
chapda; mobil 375px'da canvas pastga tushadi va balandligi cheklanadi.
Kartalar tilt effekti faqat `hover: hover` qurilmalarda.

**Tester.** Testlar deterministik: `parse_site_brief` bayrog'i, fayl
mavjudligi, canvas markup, CDN yo'qligi, fallback/reduced-motion matni.
Brauzer o'lchovi (FPS, WebGL) alohida Playwright tekshiruvi sifatida —
CI'da headless Chromium WebGL bermasligi mumkin, shuning uchun CI'da
`webgl` natijasi `null` bo'lsa test yiqilmaydi, faqat qayd etiladi.

### Qaror
- Kiritildi: `three_d` bayrog'i, `immersive` layout, raw WebGL renderer,
  CSS fallback, tilt, FPS o'lchovi, reduced-motion.
- Rad etildi: three.js/CDN (offline kafolati), GLB yuklash (alohida
  bosqich — TAKLIF sifatida qoldirildi), WebGPU (brauzer qamrovi past).
- Ochiq savol: yo'q — foydalanuvchi "tek qil" dedi, qamrov ichki vosita.

## Wave 86 — multi-miya tanqidi

### Arxitektor
Muammolar:
1. 86.2 da GLB nusxasini kim egallashi aniq emas: `write_site` har chaqirilganda (logo, spec tahriri,
   qayta generatsiya) nusxa takror yozilishi mumkin — bitta egasi (`site_store.write_site`) bo'lishi shart.
2. 86.1 test izolyatsiyasini faqat fake psutil bilan yopish tizimli sababni qoldiradi: modul
   darajasidagi yo'l konstantalari (`INPUTS_ROOT`, `site_store.default_root`) yana sizib chiqadi.
Tavsiya: model nusxasini `write_site` ichida markazlashtirish; conftest'ga "repo fayli o'zgarmadi"
guard testi qo'shish (git status --porcelain bo'sh).

### Skeptik
Muammolar:
1. Figma va MCP yiqilishlari kodmi yoki muhitmi — hali o'lchanmagan; reja "tuzatish" deb oldindan
   qabul qilgan. Avval izolyatsiyada yugurib, `playwright` chromium bor-yo'qligi aniqlanishi kerak.
2. 401 da'vosi kod o'qishga asoslangan, empirik tekshirilmagan: token bo'lmagan so'rov bilan
   `/api/models` javobini o'lchash kerak (kutilgan 401).
Tavsiya: 86.1 ga "ajratish" qadamini qo'shish (kod/muhit); 401 ni `curl` bilan isbotlash.

### Xavfsizlik
Muammolar:
1. Logo yuklashda SVG qabul qilinsa, ichidagi `<script>` saytga XSS bo'lib kiradi.
2. Model nusxasi uchun manba yo'li tashqaridan (`path=` parametri) olinmasligi shart — aks holda
   ixtiyoriy faylni saytga ko'chirish yo'li ochiladi.
Tavsiya: SVG yoki rad etilsin, yoki sanitizatsiya (script/onload olib tashlanadi); manba faqat
`models_store` allowlist'idan; hajm chegarasi (masalan 25 MB).

### Foydalanuvchi/UX
Muammolar:
1. Logo yuklanganda preview va xato matni bo'lmasa, foydalanuvchi nima bo'lganini bilmaydi.
2. Model yuklanmasa `<canvas>` bo'sh qoladi — mavjud `scene-fallback` ishlashi va layout siljimasligi
   kerak; model yo'q saytda umuman 3D rejim ko'rsatilmasligi kerak.
Tavsiya: logo chip + `role="alert"` xato; model yuklanmasa protsedural shaklga qaytish (allaqachon bor)
va `data-model` bo'sh bo'lsa canvas yashirilishi.

### Tester
Muammolar:
1. Mutatsiya tekshiruvisiz testlar "yashil" bo'lib qolishi mumkin: nusxa qadami olib tashlansa test
   yiqilishi shart.
2. Testlar jonli backendga bog'lanmasligi kerak; `TestClient` + `tmp_path` bo'lishi shart.
Tavsiya: har yangi qadam uchun kamida 2 test + 1 mutatsiya tekshiruvi; `.exe`/noto'g'ri tur → 400;
model nusxasi olib tashlansa `quality.models.count == 0` va test FAIL.

### Qaror
- Kiritildi: model nusxasi `write_site` ichida; 401 ni empirik isbotlash; figma/mcp ni avval
  ajratish; SVG sanitizatsiya yoki rad; hajm/allowlist chegaralari; guard test (git status);
  har qadamga mutatsiya tekshiruvi.
- Rad etildi: bu wave'da LLM operator (band 3) — keyingi wave'ga; chromium avtomatik o'rnatish
  (bu Operator qarori).
- Ochiq savol: bu muhitda chromium o'rnatilsinmi (figma/mcp testlari uchun)?

## Wave 87 — multi-miya tanqidi (Operator, opencode)

### Arxitektor
Muammolar:
1. opencode chaqiruvi bir joyda bo'lishi shart: prompt, bayroqlar va JSONL tahlili `operator_planner`
   ichida qolsin, `main.py` faqat `make_planner` ni ishlatsin — aks holda ikki xil chaqiruv paydo bo'ladi.
2. Engine/model `agents.json` dan olinishi kerak (`opencode` yozuvi), kodda qotirilmasin.
Tavsiya: `load_engine_defaults()` — agents.json'dan model/fallback; testda monkeypatch.

### Skeptik
Muammolar:
1. `--format json` oqimi o'zgarishi mumkin (tool part, error part). Qat'iy sxema emas — har qatorni
   `json.loads` qilib, faqat `type == "text"` bo'lsak yig'ish kerak; buzuq qator o'tkazib yuboriladi.
2. Har chaqiruv ~27k input token (o'lchandi: input 27467). 10 qadam ≈ 270k token — kvota/limit tekshirilsin,
   `steps.jsonl` ga `tokens` va `cost` yozilsin.
Tavsiya: JSONL tahlili bag'rikeng; har qadamda token/cost jurnalga; `timeout` 120 s.

### Xavfsizlik
Muammolar:
1. `opencode run --auto` agentga ruxsatsiz vosita ishlatish huquqini beradi — planner uchun **taqiqlanadi**
   (u faqat JSON qaytarishi kerak).
2. Skrinshot ichida maxfiy ma'lumot bo'lishi mumkin; fayl faqat sessiya papkasidan berilsin,
   tashqi yo'l qabul qilinmasin.
Tavsiya: `--auto` hech qachon qo'shilmaydi (test bilan qulflanadi); `shot` yo'li `session_dir` ichida bo'lishi tekshiriladi.

### Foydalanuvchi/UX
Muammolar:
1. Qadam jurnali "click target=..." kabi xom JSON bo'lsa tushunarsiz — har qadamga odam o'qiydigan matn.
2. "To'xtatish" bosilganda keyingi LLM chaqiruvi boshlanmasligi kerak (stop fayl planner'dan oldin tekshiriladi).
Tavsiya: `describe_action(action)` (uz matn); stop faylni `operator_agent` allaqachon qadamlardan oldin tekshiradi.

### Tester
Muammolar:
1. Faqat "baxtli yo'l" test qilinsa, buzuq JSON / bo'sh javob / noma'lum amal o'tkazib yuboriladi.
2. `build_command` da `--auto` yo'qligi alohida test bo'lishi shart (regressiya).
Tavsiya: 10+ test: fence, ```json, qo'shimcha matn, `DONE`, `{"action":"done"}`, noma'lum amal,
tarix cheklovi, `--file` faqat mavjud fayl, `--auto` yo'qligi, JSONL aralash qatorlar.

### Qaror
- Kiritildi: bitta planner modul; agents.json'dan model; bag'rikeng JSONL; `--auto` taqiqi;
  `describe_action`; token/cost jurnali; 10+ test.
- Rad etildi: refleks qatlami (10-20 Hz) — keyingi wave; `--agent` bilan opencode subagentlar.
- Ochiq savol: yo'q — Operator engine sifatida opencode'ni tanladi.

## 2026-12-15 — 6 soatlik reja (88.A6/A7) multi-miya tekshiruvi

### 1. Arxitektor
Muammolar: (a) tartib xato — 88-A6 commit qilinmasa CI fix "tugadi" deb bo'lmaydi, chunki yangi test track qilinmagan;
(b) ikki push `cancel-in-progress: true` (ci.yml:11-12) sabab birinchi run'ni bekor qiladi va "yashil" dalili yo'qoladi;
(c) vaqt hisobi to'liq emas: CI 6 job (backend, voice, backend-windows, frontend, ui, setup), backend-windows 56 modul.
Tavsiya: bitta push + lokal to'liq suite majburiy; gigiena va agent-verify CI kutish oynasida parallel.
Eslatma: "HEAD uchun CI run yo'q" da'vosi **rad etildi** — `gh run list` HEAD 37765f2 uchun 49214514387 (failure, 2026-12-14T04:45Z) ko'rsatadi.

### 2. Skeptik
Muammolar: (a) faqat `status:` sentinel qo'shilsa, `diff:--numstat:` asserti (test_repo_untouched.py:50) ham yiqiladi — toza daraxtda ikkala bo'lim bo'sh; (b) `conftest.py:78-83` git xatosida `rows=[]` qiladi — guard jim o'chadi, marker esa bu nuqsonni yashirishi mumkin;
(c) lokal "yashil" dalil iflos repo (4 M + 1 ??) hisobiga; (d) `git add -A` .deep-plan fayllarini commitga tortadi.
Tavsiya: ikkala sentinel (status+diff) faqat `returncode==0` da; git xatosida `error:git:<rc>` qatori + fail-loud; selektiv `git add <path>`;
git bo'lmagan muhit uchun `tmp_path` da haqiqiy `git init` fixture bilan deterministik test.

### 3. Xavfsizlik
Muammolar: (a) `approvals.unattended_mode: approve` webhook/api/cron turnlarida flaglangan buyruqni odamsiz tasdiqlaydi;
(b) `hermes-agent` detached HEAD, upstream'ga yozish huquqi yo'q — source patch update'da conflict bilan jimgina yo'qolishi mumkin;
(c) uv/pnpm keshini o'chirish keyingi installni to'liq qayta yuklashga majbur qiladi.
Tavsiya: `approvals.deny` ga halokatli naqshlar (`rm -rf /*`, `git reset --hard*`, `git push --force*`) — ular mode=off/yolo'da ham bloklanadi;
patch'ni `~/patches/error_classifier.patch` ga saqlash + `git apply --check` skripti; keshda faqat `cache/pruned` va 24 soatdan oshgan scratch tozalanadi.
Eslatma: `unattended_mode: approve` Operator talabiga ko'ra qoldiriladi (ochiq qayd etildi).

### 4. UX
Muammolar: birinchi hisobot T+60 da (juda kech); trigger faqat "blok tugadi" — cho'zilishda jimlik; hisobot "nima qildim" bo'lib qolishi mumkin.
Tavsiya: 1-blok 30 daqiqaga; hisobot = blok tugashi YOKI 70 daqiqa; har hisobot 4 qator: natija+dalil / keyingi blok / ETA / qaror (sababi bilan).

### 5. Tester
Muammolar: (a) 88-A6 testlari startup wiring'ni qoplamaydi (conftest `--lifespan off`) — `mark_stale_operator_runs()` chaqiruvi o'chirilsa test qizarmaydi;
(b) `test_list_operator_runs_newest_first` tartibni tekshirmaydi, `changed >= 1` juda keng; (c) `SCHEMA_VERSION` o'zgarmagan, eski bazadan upgrade testi yo'q;
(d) `run_tests_by_module.py` skip'ni OK deb sanaydi; (e) `agent-verify.py` Conduit'ni qoplamaydi, `hermes doctor` exit=1.
Tavsiya: lifespan fixture bilan seed→startup→interrupted assert; tartibni aniq tekshirish; har testga alohida DB; SCHEMA_VERSION qadamini hujjatlashtirish;
CI'ni `gh run view <id> --json jobs` bilan 6 job bo'yicha tasdiqlash.

### Qaror
- Kiritildi: bitta push + lokal to'liq suite; ikkala sentinel + `error:git:<rc>` fail-loud; selektiv `git add`; `git init` fixture; deny globs; patch fayli + apply-check; lifespan test; alohida DB; hisobot har blok/70 daq, 4 qator.
- Rad etildi: uv/pnpm keshini o'chirish (faqat pruned + 24h scratch); "HEAD CI run yo'q" da'vosi (dalil bilan rad etildi); 88-A6'ni CI fixdan keyin qoldirish.
- Ochiq savol: yo'q — Operator 6 soatlik rejani tasdiqladi.

## 7. Multi-miya: sifat rejasi (92-bo'lim) tanqidi (2026-12-16)

### 1. Arxitektor
Muammo: 92.1-92.4 retsept va tanqid halqasi qo'shadi, lekin geometriya sifati baribir LLM yozgan skriptga bog'liq; shartnoma bajarilmasa subsurf/bevel bo'lmaydi va eski natija qaytadi.
Tavsiya: `nexus_finish()` va `quality` pasportini gate'da majburiy qilish (qismsiz/material'siz/model'siz PASS yo'q); `export_apply=True` ni wrapper tekshirsin.

### 2. Skeptik
Muammo: vizual baho subyektiv — bir render bir modelda 7, boshqasida 9 bo'lishi mumkin; "score >= 7" soxta ishonch beradi. HDRI va shriftlarni yuklab olish tashqi manbaga bog'liq; LLM vision'ga rasm yuborish maxfiylik savoli.
Tavsiya: asosiy mezon o'lchanadigan bo'lsin (triangles, parts, materials, views, HDRI bor, kontrast); vision ball faqat yordamchi va 2 marta o'lchovda barqarorligi tekshirilsin; HDRI/shriftlar repo ichida, litsenziyasi yozilgan; rasm yuborish faqat lokal model yoki operator roziligi bilan.

### 3. Xavfsizlik
Muammo: yangi yuklab olinadigan fayllar (hdr, woff2) manba va litsenziya ko'rsatilmasa keyin muammo bo'ladi; `visual_review` subprocess chaqiruvi "buyruq in'ektsiyasi" yuzasini ochishi mumkin (fayl yo'li, matn).
Tavsiya: fayllarni qo'lda bir marta yuklab, sha256 ni testda qulflash; `visual_review` argumentlarni ro'yxat bilan uzatadi (shell yo'q), yo'lni `safe_join` bilan tekshiradi, timeout va chiqish hajmi cheklanadi.

### 4. Foydalanuvchi va UX
Muammo: foydalanuvchi sifatni qayerdan ko'radi? Hozir vazifa kartasida faqat PASS/vaqt bor; ball, ko'rinishlar, "qabul/rad" yo'q. UI'da agentlar ko'payganda chalkashlik.
Tavsiya: vazifa kartasida sifat bloki (score, tri, views) va "Qabul/Rad" tugmasi; select `auto` standart va izohli.

### 5. Tester
Muammo: vizual sifatni avtomatik test qilib bo'lmaydi; regression faqat meta/fayl borligini tekshiradi. Bevel/subsurf bloki ishlamasa test yashil qolishi mumkin.
Tavsiya: mutatsiya sinovi: subsurf/bevel o'chirilgan skript -> `finishing.bevel == 0` -> test yiqilishi shart; har bosqichda oldin/keyin skrinshot saqlanadi; to'liq pytest + CI.

### 6. Qaror
Kiritilgan o'zgarishlar: 92.1 HDRI/AgX/raytracing; 92.2 finishing bloki + sifat shartnomasi; 92.3 3 ko'rinish + quality pasporti; 92.4 vision review (gate'da majburiy yozuv, lekin ball asosiy mezon emas — o'lchovlar asosiy); 92.5-92.7 kontent/foto/shrift/kompozitsiya; 92.8 HTML mockup; 92.9 routing + UI auto; 92.10 token hisobi; 92.11 yakun; 92.12 SF3D/Hunyuan sinovi — TAKLIF, operator tasdig'i kerak.
Ochiq savollar: (1) Operator uchun etalon sayt/3D namunalari; (2) 92.12 uchun ruxsat (HF token / model yuklab olish); (3) vizual ball chegarasi 7 dan boshlanadi va birinchi operator bahosidan keyin sozlanadi.

## Multi-miya: 95-bo'lim (1-band — exe qabul sinovi) tanqidi (2026-12-20)

### 1. Arxitektor
Muammo: skript dist holatini o'chirib-tiklaydi; xato yoki Ctrl+C o'rtasida uzilsa foydalanuvchining demo chati/DB si yo'qoladi.
Tavsiya: zaxirani `try/finally` da majburiy qaytarish; zaxira manzili JSON hisobotda; `--keep` faqat ongli flag bo'lsin; zaxira nusxasi o'chirilmasin.

### 2. Skeptik
Muammo: "toza profil" chegarasi noaniq — `memory/`, `research/` ham dist ichida bor; ularni o'chirish demo holatini buzadi, qoldirish "toza" degan da'voni zaiflashtiradi. `--check` servislarni to'xtatadi, `--no-window` qayta ko'taradi — vaqt limitlari yetmasa soxta yiqilish.
Tavsiya: "toza profil" = foydalanuvchi holati (token, DB lar, engine_state, workspaces, logs) tozalanadi; staged konfig (engine.json, empty_mcp.json) va kod qoladi — bu yangi o'rnatishga teng. Limitlar: check 240s, no-window 150s, task 120s, stop 20s. `memory/`, `research/` tegmaydi — cheklov hujjatda yoziladi.

### 3. Xavfsizlik
Muammo: `--stop` begona port egasini o'ldirmasligi shart; skript ishga tushganda 8000/3000 ni dev server egallagan bo'lsa, "guard sinovi" ni bajarish uchun uni o'chirishga urinmasligi kerak. Token qiymati logga chiqmasligi kerak.
Tavsiya: skript boshida portlar band bo'lsa va bizniki bo'lmasa — hech narsani o'ldirmasdan xato bilan to'xtaydi; guard sinovi uchun begona process faqat skriptning o'z farzandi (`python -c`) va u `finally` da to'xtatiladi; hisobotda token faqat yo'l sifatida, qiymati emas.

### 4. Foydalanuvchi va UX
Muammo: uzun log ichida qaysi qadam yiqilgani ko'rinmay qolishi mumkin.
Tavsiya: har qadam `[ok]`/`[xato]` qatori, yakunda bitta JSON; xatoda `error` maydonida qadam nomi va sabab.

### 5. Tester
Muammo: "ok" faqat bitta muhitni bildiradi; haqiqiy toza Windows VM sinovsiz "VM o'tdi" deyish soxta da'vo bo'lardi. Ikkinchi nusxa exit 2 ni kutish eski instansiya qulfi tufayli chalg'itishi mumkin.
Tavsiya: skript boshida `--stop` + portlar bo'shligini tekshirish; ikkinchi nusxada exit code va stdout matni ikkalasi tekshiriladi; VM bandi 1.4 [ ] ochiq qoladi, `docs/WINDOWS_VM_QABUL.md` qo'llanma beradi.

### 6. Qaror
Kiritildi: `try/finally` majburiy restore; guard sinovi faqat portlar oldindan bo'sh bo'lsa; har qadam status + yakuniy JSON; VM 1.4 ochiq qoladi; README 7.1 yopiladi (matn bor).
Rad etildi: `memory/`, `research/` ni o'chirish (demo holatiga aloqasi yo'q, restore ni murakkablashtiradi).
Ochiq savol: yo'q.

## Multi-miya: 96-bo'lim (2-band — ChatPanel video yuklash) tanqidi (2026-12-21)

### 1. Arxitektor
Muammo: yuklash mantiqi TaskComposer va ChatPanel'da ikki nusxada qolsa xatti-harakat ajralib ketadi (biri default prompt qo'shadi, biri yo'q; xato formati boshqa).
Tavsiya: `frontend/src/lib/inputs.ts` — bitta `uploadInput` + `buildPromptWithInput`; composer shu modulga o'tadi, guard testi lib + komponentni tekshiradi.

### 2. Skeptik
Muammo: APP_COMPLETENESS "SitesView/Workspace" deb yozadi; SitesView — sayt ro'yxati (o'z textarea'si sayt spec uchun), video yuklash unga aloqador emas; 93 dan keyin "Workspace" — o'ng paneldagi ChatPanel. E2E `editor` ~94s va LLM kvotasiga bog'liq — kvota tugasa PASS bo'lmasligi mumkin.
Tavsiya: scope — faqat ChatPanel; SitesView o'zgarmaydi, izohda shu yoziladi. E2E yiqilsa sabab (kvota/engine) DEBUG'ga yoziladi va ochiq aytiladi.

### 3. Xavfsizlik
Muammo: `accept` faqat UI maslahati; haqiqiy nazorat serverda (`safe_filename`, allowlist, 512 MB, `unique_target`). Xabar DB'siga absolyut yo'l yoziladi (62 dagi kabi). Probe yuklagan fayl `_inputs` da to'planib qolmasin.
Tavsiya: server validatsiyasi o'zgartirilmaydi; probe oxirida unique yuklangan nusxa `unlink`, `_accept_clip.mp4` qoladi.

### 4. Foydalanuvchi va UX
Muammo: o'ng panel 300px gacha torayadi; uzun fayl nomi chip'i gorizontal overflow beradi; matnli "Video yuklash" tugmasi Send yonida textarea'ni toraytiradi.
Tavsiya: icon-tugma + `aria-label`/`title` "Video yuklash"; chip nomi `truncate max-w-[140px]`; qator `flex-wrap`; bo'sh draft'da default prompt to'ldiriladi.

### 5. Tester
Muammo: "yuklangan klip bilan editor PASS" mezonini faqat UI probe bilan qoplab bo'lmaydi — ChatPanel `target_agent:'auto'` yuboradi, router "montaj qil" + ".mp4" ni `inst_video` ga olishi mumkin; API skripti esa UI yuklashni isbotlamaydi.
Tavsiya: uch qatlam dalil: (a) ChatPanel source guard testi; (b) UI probe — fayl ChatPanel'dan yuklandi, xabar va task promptida yo'l bor; (c) `accept_video_input.py --agent editor` — PASS + `out.mp4`. Probe'da `target_agent` qat'iy tekshirilmaydi.

### 6. Qaror
Kiritildi: `lib/inputs.ts` umumiy modul; ChatPanel icon-tugma + chip + `role="alert"` + default prompt; truncate/flex-wrap; probe + CI; uch qatlamli dalil; SitesView tegilmaydi.
Rad etildi: SitesView'ga yuklash qo'shish (sayt spec formasi, video unga aloqador emas).
Ochiq savol: yo'q.

## Multi-miya: 97-bo'lim (5 yangi rol-agent) tanqidi (2026-12-24)

### 1. Arxitektor
Muammo: 5 agentni bitta `report` kind bilan qo'shish gate'ni soddalashtiradi, lekin `data_analyst` va `qa_engineer` tabiatan grafik/skrinshot ham beradi — kelajakda alohida kind kerak bo'lsa `DEFAULT_KINDS` + `DELIVERABLE_CONTRACT` + `evidence_gate` + `rubric.json` birga o'zgaradi.
Tavsiya: hozircha hammasi `report` (`.md` ≥ 200 belgi + manifestda `report`), dalil agentning o'z hisoboti ichida: raqamlar, `fayl:qator`, manba havolasi, test chiqishi; kind kengaytmasi alohida bo'lim bo'ladi.

### 2. Skeptik
Muammo: `scout` allaqachon "brauzer/qidiruv" egasi; keng keyword to'plami mavjud routing testlarini buzadi ("Google qidiruvidan Conduit haqida ma'lumot top" -> scout; "Tizim testlarini ishga tushir va audit qil" -> inspector; "tahlil qil" browser_intent ichida -> scout).
Tavsiya: tor, ko'p so'zli iboralar: `"test yoz"`, `"test yarat"`, `"pytest"`, `"playwright"`, `"avtotest"`, `"code review"`, `"kod auditi"`, `"ma'lumot tahlili"`, `"statistika"`, `"diagramma"`, `"deploy"`, `"docker"`, `"github actions"`, `"tadqiqot"`, `"arxiv"`; `data_analyst` bloki `browser_intent` tekshiruvidan oldin; 4 eski routing test fayli regressiya sifatida yurgiziladi.

### 3. Xavfsizlik
Muammo: `code_reviewer`, `data_analyst`, `devops_engineer`, `qa_engineer` ga `run_process` beriladi (inspector'da ham bor) — ishchi papka tashqarisiga yozish yoki tizim buyrug'ini bajarish nazorat talab qiladi; `web_researcher` `interact_web` + `screenshot` bilan URL ochadi.
Tavsiya: `dedicated tool` qo'shilmaydi — mavjud `security_guard` allowlist va `tool_gate` tekshiruvi ishlaydi; rol matnida `devops_engineer` ga "deploy/purge bajarmaysan, faqat tahlil va plan yozasan" qoidasi qat'iy yoziladi; `test_agent_universality` har bir allowed tool nomini `tools.TOOL_SPECS` bilan tekshiradi.

### 4. Foydalanuvchi va UX
Muammo: katalog 22 agentga to'ydi; ikonkasiz yangi agentlar `Bot` fallback'ga tushadi; `status: later` bo'lsa katalog filtrlari ularni yashiradi.
Tavsiya: `app.json` da `status: active`, `display_name_uz/en` + `role_desc_uz/en` qisqa, `ICONS` ga 5 yozuv; katalog API skaneridan oziqlanadi — qo'shimcha ro'yxat o'zgartirilmaydi.

### 5. Tester
Muammo: `role.md`/`inner.md` matnini unit test sifatini o'lchamaydi; agentlar `report`ni haqiqatan yozadimi — faqat jonli E2E ko'rsatadi; `finalize_task` yozuvchi `workspaces/<agent>` papkasiga ega bo'lishi kerak.
Tavsiya: 97.5 — unit testlar (papka, app.json, role tool, inner 3 bo'lim, rubric kinds, route_task, finalize_task PASS/NEEDS_INSPECTION, sync_native_subagents, scan 22); E2E bitta agent bilan — vaqt/kvota imkon bersa PROGRESS'ga dalil, aks holda "tekshirilmadi" deb ochiq qoladi.

### 6. Qaror
Kiritildi: hammasi `report` kind + `rubric.json` `min_chars 200`; tor ibora keyword'lari; `devops_engineer` deploy qilmaydi (hisobot/plan); `needs_screenshot` istisnosi 5 nom bilan; 5 ta ikonka; yangi test fayli; E2E ochiq qoladi.
Rad etildi: `data_analyst` ga alohida `image` kind (gate image o'lcham talabi qo'shimcha yiqilish manbai); `Window5Workspace` legacy select'ni tahrirlash (asosiy yo'l — `TaskComposer`, ro'yxatni API'dan oladi).
Ochiq savol: yo'q.

## Multi-miya: 98-99-bo'lim (3D benchmark qolgan subyektlar + onboarding) tanqidi (2026-12-24)

### 1. Arxitektor
Muammo: 98 da benchmark subyektlariga retsept yozish "testga o'rgatish" ga aylanishi mumkin — retsept faqat shu ikki topshiriq uchun bo'lsa, benchmark haqiqiy sifatni o'lchamaydi.
Tavsiya: retsept — mavjud mahsulot mexanizmi (11 retsept bor, `role.md` qoidasi bilan); `sport_car` va `villa` umumiy subyektlar (butun transport/bino turkumi emas); `role.md` da "boshqa subyektlarda o'z skriptingni yoz" qoidasi saqlanadi; 98.1 o'lchovi retseptdan oldin turadi.
Muammo: 99 da `/api/onboarding` holati `/api/health` va `get_engine_status()` bilan takrorlanishi mumkin — holat manbai ikkita bo'lsa ajralib ketadi.
Tavsiya: manba bitta — `get_engine_status()` + token fayli mavjudligi; `/api/onboarding` yig'ma javob, o'z holatini saqlamaydi; UI faqat shu endpointdan o'qiydi.

### 2. Skeptik
Muammo: 98.5 E2E uzoq (villa 6008s, mashina 9390s yugurishlari) va model kvotasiga bog'liq — kvota tugasa PASS bo'lmasligi mumkin; bundan tashqari villa nuqsonlarining bir qismi (gorizont, yorug'lik) retsept emas, wrapper (lighting/fon) sozlamasidan bo'lishi mumkin.
Tavsiya: 98.1 da nuqson manbasini ajratish (retseptmi yoki wrapper yorug'lik/fon); E2E ni bitta subyektdan boshlash; kvota/limit yiqilsa "tekshirilmadi" deb ochiq yozish, soxta PASS qilmaslik; hermes timeout (config 4800s) yetishini tekshirish.
Muammo: 99 ning "yangi foydalanuvchi 2 daqiqada PASS" mezoni toza profil simulyatsiyasini talab qiladi (token, DB, localStorage) — UI probe buni to'liq qamlamaydi.
Tavsiya: probe brauzer localStorage ni tozalaydi va mavjud holatda ham ishlaydi; toza profil tekshiruvi `accept_first_run.py` (1-band poligoni) bilan birga yoziladi; VM bandi 1.4 Operator'da qoladi.

### 3. Xavfsizlik
Muammo: 98 da `recipe:<kalit>` dispatch — yangi retseptlar faqat ro'yxatdagi kalitlar orqali chaqirilishi kerak; retsept kodi Blender ichida bpy ishlatadi.
Tavsiya: mavjud `RECIPES` dict dispatch pattern; kalitlar ASCII snake_case; retseptlarda tashqi fayl/network yo'q; E2E promptlari qat'iy matn; ish papka workspace ichida qoladi.
Muammo: 99 da `/api/onboarding` token fayli haqida ma'lumot beradi — token qiymati yoki uzunligi chiqib ketmasligi va endpoint boshqa API lar kabi token middleware ostida bo'lishi shart.
Tavsiya: javobda faqat `{ok: bool}` (qiymat yo'q); test: javob matnida token sub-string yo'qligi; endpoint auth talab qiladi.

### 4. Foydalanuvchi va UX
Muammo: 98 retseptlari chiroyli render bersa ham foydalanuvchi kutgan ko'rinishga mos bo'lishi kerak ("zamonaviy uy" — 2 qavat/terrasa/bog'; "sport mashina" — sport silueti).
Tavsiya: retseptda stil belgilari (kuzov egri chizig'i, spoiler, g'ildirak arklari; uyda terrasa, katta derazalar, bog'); `role.md` retsept ro'yxati yangilanadi; 98.5 renderlari PROGRESS da path bilan ko'rsatiladi.
Muammo: "Birinchi vazifa" kartasi keyingi ishlarda xalaqit berishi va xato matnlari texnik bo'lib qolishi mumkin.
Tavsiya: karta faqat vazifalar yo'q bo'lganda (bo'sh holat) ko'rinadi; matnlar qisqa, harakat ko'rsatilgan; uz/en mavjud til tizimi ishlatiladi.

### 5. Tester
Muammo: retsept unit testi review balli >= 7.0 ni kafolatlamaydi; review modeli (agy) beqaror — bitta E2E yugurish yetarli emas.
Tavsiya: 98.5 mezoni: `PASS` + `review_score >= 7` bitta yugurishda; yiqilsa nuqsonlar DEBUG ga va 1 marta retry; 98.4 `build_retry_note` testi; retsept testlari `test_blender_recipes.py` da; PROGRESS da task_id va score.
Muammo: onboarding probe CI da backend + frontend server bilan ishlaydi; xato holatlarini real uchida qayta yaratish qiyin.
Tavsiya: `ui_onboarding_probe.js` — localStorage clear -> karta visible -> click -> status PASS <= 120s; xato matnlari unit test bilan (`test_onboarding.py`), endpoint holatlari test bilan; probe CI ui jobiga qo'shiladi.

### 6. Qaror
Kiritildi: 98.1 o'lchov birinchi qadam (nuqson manbai: retseptmi yoki wrapper yorug'lik/fon); `sport_car` + `villa` retseptlari mahsulot yo'li sifatida, `minimal_villa_mass` regress uchun saqlanadi; `build_retry_note` test bilan qulflanadi; 99: `/api/onboarding` token qiymatini chiqarmaydi, auth ostida, yagona manba `get_engine_status()`; karta bo'sh holatda; `ui_onboarding_probe.js` 120s mezon bilan; 99.6 da APP_COMPLETENESS 3/4/5 bandlari dalil bilan yangilanadi.
Rad etildi: benchmark uchun maxsus "benchmark-mode" yo'l; retseptlarni faqat benchmarkda ishlatish; `/api/onboarding` da token uzunligi kabi maydonlar.
Ochiq savol: yo'q.

## Multi-miya: 100-bo'lim (studio natijasi sifatsizligi — 3 ildiz sabab) tanqidi (2026-12-25)

### 1. Arxitektor
Muammo: 100.1 da shakl chizish mantiqi `tool_gen_image` ichida monolit — kompozitsiya qo'shilsa, mavjud `count > 1` yo'li (3 ta ko'k doira) buzilib ketishi mumkin; `square` bayrog'i spec sxemasiga qo'shilsa, uni o'qiydigan boshqa joylar (Blender skripti, testlar) e'tiborsiz qoldirishi mumkin.
Tavsiya: chizishni `draw_shape(...)` yordamchisiga ajratish, `count > 1` yo'lini o'zgartirmaslik; `square` faqat `tool_gen_image` da ishlatiladi, eski spec kalitlari o'zgarmaydi; regress: uchburchak/shar/3 ta doira.

### 2. Skeptik
Muammo: `_keyword_hit` ni bo'shashtirish noto'g'ri yo'naltirishga olib kelishi mumkin ("kurs" -> "kursi" = stul; "bank" -> "banket"); arxetip tanlovi `ARCHETYPES` dict tartibiga bog'liq — yangi kalit so'z ("do'kon") oldingi arxetipni ("hardware_pc": "texnika do'koni") o'zgartirmasligi kerak.
Tavsiya: uzunlik chegarasi >= 4; negativ testlar ("stul kursi" -> "", "banket tashkil qilish"), mavjud 7 case `test_flagship_studio` bilan qulflash; yangi kalit so'zlar faqat o'z arxetipiga, tartib o'zgarmaydi.

### 3. Xavfsizlik
Muammo: `command_template` dan `shlex.split` promptni alohida argv element qilib beradi — yaxshi; lekin shablon ichida kutilmagan `{}` bo'lsa `str.format` xato beradi; Windows `.cmd` o'rami bo'lsa prompt yana cmd.exe qochirishiga tushadi.
Tavsiya: faqat `{prompt}`/`{model}` ni almashtirish (qolgan qavslar tegilmaydi); template bo'lmasa eski xatti-harakat; prompt har doim bitta element; test: prompt ichida `"` va `&` bo'lsa ham argv elementi aynan teng.

### 4. Foydalanuvchi va UX
Muammo: foydalanuvchining "qabul sinovi" prompti ("ko'k kvadrat ichida oq doira") to'g'ri rasm berishi shart; arxetip topilmasa sayt "legacy" (umumiy) ko'rinish oladi, brend esa tavsif bo'lib qoladi ("Toshkent markazida stomatologiya klinika").
Tavsiya: 100.1/100.2 dan keyin aynan shu ikki stsenariy tirik yozib olinadi (rasm, sayt site.json), raqam bilan PROGRESS ga; brend muammosi bu sikl doirasidan tashqarida (TAKLIF).

### 5. Tester
Muammo: bbox/piksel testlari seed jitteriga bog'liq bo'lishi mumkin; `_engine_command` testi `config/engine.json` ga bog'liq bo'lsa CI muhitida yiqilishi mumkin.
Tavsiya: pikselni bbox markazidan olish (jitterga chidamli), label zonasini (pastki ~18%) chetlab o'tish; engine testida `load_engine_config` monkeypatch (faylga bog'lanmaslik); fallback testi `test_site_generate_fallback.py` naqshida.

### 6. Qaror
Kiritildi: 100.1 draw_shape + square (count>1 yo'li tegilmaydi); 100.2 uzunlik >= 4 bo'shashtirish + 6 kalit so'z + negativ testlar; 100.3 command_template shlex buyrug'i + build_spec zaxira runner; 100.4 tirik o'lchov va hujjatlar. Brend tavsif bo'lib qolishi — bu siklga kiritilmadi (TAKLIF).
Rad etildi: to'liq o'zbek stemmeri; arxetip tartibini o'zgartirish; `-z` ni kodda qo'lda yozish (config yagona manba).
Ochiq savol: yo'q.


## Multi-miya: 102-bo'lim (3D render sifat: sport mashina 5.0/10 → 7.0/10) tanqidi (2026-12-26)

### 1. Arxitektor
Muammo: `sport_car.py` monolit ~920 qator; `nexus_finish()` (Bevel+Subsurf+smooth) finishingni qabirishi bilan bir xil oqimda — bevel width `diag*0.006` katta obyektlarga 0.03 ga chegaydi, shuning uchun "kapot tuynuklari" silliqlashtirilishi kafolatlanmagan. `boolean` arch cut + loft + ray-cast conforming zinciri saqlanishi shart.
Tavsiya: o'zgartirishlarni punktli (material/constants) qilmoq, arxitekturani qayta qurmoq; `nexus_finish()` chaqirishi sourcida qoladi (testda tekshiriladi).

### 2. Skeptik
Muammo: Blender bu hostda yo'q — render-based qabul (7.0/10 vizual baho) uni tekshirib bo'lmaydi; unit testlar faqat source-level konstantlarni tekshiradi, vizualni kafolatlamaydi. `"Transmission Roughness"` input nomi Blender 4.x-ga bog'li, eski versiyada input yo'q bo'lsa `_set` xato bermaydi lekin effekt ham yo'q bo'ladi. `world` node o'rnatishi wrapper render settingsiga qarab yuroq/fonni o'zgartirishi mumkin.
Tavsiya: E2E render tekshiruvini "Blender-hostda keyingi sessiya" deb ochiq belgilash (102.5); shu sababli "tayyor" demaslik. Blender kelsa `blender --python sport_car.py` smoke tekshiruvini qo'shish.

### 3. Xavfsizlik
Muammo: `bpy.ops.mesh.primitive_*` wrapper contextida ishlaydi — xavfsizlik muammo yo'q; yangi fayl/io yo'q.

### 4. Foydalanuvchi va UX
Muammo: foydalanuvchiga ko'rinadigan natija (render) 7.0/10 mezoniga yetmay qoldi; E2E tekshiruv kechikishi (Blender yo'q) ochiq aytishi shart, aks holda "ishladi" deb yolg'on bildiriladi.
Tavsiya: 102.5 da E2E ni ochiq saqlash; foydalanuvchiga "blender kerak" xabari berilishi.

### 5. Tester
Muammo: testlar bpyisiz — compass source-level, vazansiz vizual darajada; `grep`/`ast` tekshiruvi material haqida ishonch bermaydi (runtime `node.inputs` mavjudligini tekshirmaydi).
Tavsiya: `test_sport_car_render_quality.py` da compile + konstantlar; blender kelsa `blender --python` smoke test qo'shish (TAXMIN).

### 6. Qaror
Kiritildi: 102.1 (MAT_PAINT metallic 0.88, transmission 0.92, roof zone kengaytirildi); 102.2 (arch 0.405, wheel y 0.820, louver z +0.025, grille 0.78); 102.3 (kamera z 0.80, lens 50, world bg); 102.4 (bpyisiz unit testlar). 102.5 E2E — "Blender-hostda" deb ochiq, bu siklga kirilmadi.
Rad etildi: to'liq hermes E2E 4800s bu siklga (hostda blender yo'q, byudjet); arxitekturani qayta yozish.
Ochiq savol: yo'q.

## Multi-miya: 101-bo'lim (CI ui — ui_onboarding_probe hermes tugmasi) tanqidi (2026-12-26)

### 1. Arxitektor
Muammo: modalni "skip" bilan yopish tanlov oqimini qoplamaydi; probe har yugurishda chat yaratib qoldiradi — takroriy yugurishda `cardVisibleWhenNoTasks` yolg'on FAIL beradi; karta `domcontentloaded` dan keyin darhol sanaladi (99-rundagi FAIL aynan shu race).
Tavsiya: skip — boshqa 6 probel bilan bir xil naqsh (`ui_sites_probe.js` 37-39-qatorlar); API oqimi qaytargan `chatId` ni oxirida DELETE qilish; `waitUntil:'load'` + `card.waitFor` bilan kutish; screenshot papkasini `mkdirSync` qilish.

### 2. Skeptik
Muammo: skip tugmasi faqat modal ochiq bo'lsa bor; modal "Agentlar yuklanmoqda..." holatida ham footer (Keyinroq) chiziladi, lekin 1200ms kutish CI sekinligida yetmasligi mumkin. Yana: "Bu agent bilan ishlash" ni bosish CI'da `POST /api/engine/select` qilib active_engine ni opencode'ga o'zgartiradi — keyingi probelar (terminal, engine_launch) holatini buzishi mumkin.
Tavsiya: "Bu agent bilan ishlash" ni bosmaslik — faqat skip; skip ko'rinmasa Escape (AgentChoiceModal Escape ni ushlaydi); regex ikki tilda; 1200ms o'rniga `skip.waitFor({ state: 'visible', timeout: 3000 }).catch()` bilan kutish.

### 3. Xavfsizlik
Muammo: o'zgarish faqat test-probe; yangi API/tarmoq yo'q. Lekin `DELETE /api/chats/{id}` faqat probe o'zi yaratgan chatga bo'lishi shart (foydalanuvchi chatini o'chirmaslik uchun id evaluate ichidan qaytadi); `backend/debug*.js` o'chirishdan oldin ularda token/parol qolmaganiga ishonch kerak.
Tavsiya: chatId faqat o'zi yaratgan chat; o'chirishdan oldin grep bilan token/parol yo'qligini tekshirish.

### 4. Foydalanuvchi va UX
Muammo: CI'da hermes yo'q — foydalanuvchi modalda "Hermes ... YO'Q" ko'radi; bu holatda ilova javob beradimi? AgentChoiceModal "Bu agent CLI topilmadi" ogohlantirishi + topbar "hermes topilmadi" bor (mavjud), ya'ni foydalanuvchi jim qolmaydi.
Tavsiya: bu siklda UI o'zgarmaydi; modal orqali agent tanlash oqimini qoplash kerak bo'lsa alohida TAKLIF (keyingi sikl).

### 5. Tester
Muammo: statik qo'riqchi test faqat matnni tekshiradi — probe haqiqiy hermes-siz muhitda yugurmasa xato qaytishi mumkin; qo'lda ikki rejimda yugurish shart: hermes bor va hermes PATH'dan olib tashlangan backend (PATH dan `.hermes/bin` chiqariladi).
Tavsiya: 101.1 tugash shartida ikkala rejim; CI'ning o'zi uchinchi tasdiq; eski probe matnida qo'riqchi testlar yiqilishini isbotlash.

### 6. Qaror
Kiritildi: (1) modalni doim skip (`Keyinroq sozlash`, zaxira Escape) bilan yopish — `skip.waitFor` bilan kutish, dvigatel tanlash API'si chaqirilmaydi; `waitUntil:'load'`, `card.waitFor`, chat cleanup, mkdirSync; (2) statik qo'riqchi test 4-5 ta; (3) `arch_archway` takrorini commit qilish + AST unikal kalit testi + debug qoldiqlarini o'chirish; (4) yakun: hujjat, to'liq pytest, verify, push, CI.
Rad etildi: birinchi TAYYOR agentni tanlab "Bu agent bilan ishlash" ni bosish (CI'da active_engine o'zgaradi — keyingi probelarga yon ta'sir); modaldagi matnni (`Qaysi AI agentdan...`) tekshirishni qoldirish (holatga bog'liq).
Ochiq savol: yo'q.

## Multi-miya: saytlar va blok yig'ish sifati (2026-12-26)

**Arxitektor.** `block_variants` (features/showcase/pricing) `site_spec.default_spec` -> `validate_spec` orqali `build_site_files` oqimini bunga kiritildi; har blok alohida variant bilan renderlanadi va `assets/design-spec.json` da saqlanadi. Kengaytirish: yangi blok turi qo'shganda `BLOCK_VARIANTS` va `_BLOCK_SIGNATURES` ni birga yangilash shart.

**Skeptik.** `site_block_qa` regexlari (feature karta `<article class="...card...">`, rasm `<img\salt=`, `class="btn[^"]*"`) HTML struktura o'zgarsa yolg'un `passed` berishi mumkin; `_build_pricing` "list" varianti avval nested `for` + f-string `"\` eskirganda `SyntaxError` bergan (PEP 701), `execute_code` bilan aniq tekshirib tuzatildi.

**Xavfsizlik.** CTA `href="#aloqa"` faqat sahifa ichida; foydalanuvchi matni `html.escape` bilan chiqariladi (XSS vektori yo'q); `band_rhythm` faqat "alternate"/"single" qabul qiladi (`validate_spec` normalizatsiya qiladi).

**Foydalanuvchi / UX.** `.skip-link` (klaviatura orqali kontentga o'tish), `:focus-visible` kontur, `prefers-reduced-motion`, `aria-label` (features/quote/faq), mobil `clamp` padding — kichik ekranda va ekran o'quvchisi uchun qulaylik oshirildi.

**Tester.** `site_block_qa` per-blok `passed`/`issues` + `static_site_checks` daromadati `test_site_block_qa.py` (5 ta) va 4 ta site test fayli (34 ta) bilan acmas bo'ladi; `quality.passed` verkti `write_site` da haqiqiyatlansa.

**Qaror.** `block_variants` + per-blok QA + pricing variantlari qabul qilindi; saytlar `workspaces/axion/` ichida tayyor, `backend/static/sites/` ga ko'chirish foydalanuvchi qarori bo'ldi.

## Multi-miya: saytlar vizual sifati (2026-12-26)

**Arxitektor.** CSS qo'shimchalari (`body::before` mesh, glass karta, hover effektlar) faqat `CSS_TEMPLATE`/`FLAGSHIP_CSS` ichida; token arxitekturasi buzilmaydi. `HERO_CENTER_SECTION` gridi `html:not(.has-3d-world)` bilan cheklangan — 3D dunyo sahifalari eski tartibda qoladi.

**Skeptik.** `test_css_uses_no_undefined_tokens` token nomlari mosligini avtomatik ushladi (`--accent2` -> `--accent-2` tuzatildi); hero-art 3D world'da oldin yashirilgan edi — olib tashlandi, lekin `.hero-visual`/`.hero-band-art` hali ham yashiriladi (canvas bilan chovlashmaslik uchun).

**Xavfsizlik.** SVG illustration `hero.svg` brend palitrasidan generatsiya qilinadi (tarmoq yo'q), foydalanuvchi matni o'zgarmaydi; `aria-hidden="true"` decoration sifatida.

**Foydalanuvchi / UX.** `prefers-reduced-motion` saqlanadi (mesh opacity kichrayadi, tilt/reveal o'chadi); kontrast 0 fail; tugma sheen hoverda ko'rinadi.

**Tester.** `site_qa.evaluate_site` 3 viewport: `page_errors: []`, kontrast `fails: []`, 3D `ok=True` (`active_pixels` 5553–167604, `animation.delta: True`); targeted testlar 94 passed.
