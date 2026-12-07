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
