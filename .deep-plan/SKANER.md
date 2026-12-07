# SKANER — Conduit, 2026-12-02

Avtomatik faktlar `gate.py scan` dan olinadi; pastdagi xulosalar kodni o'qib yozildi.

<!-- AUTO:START -->
## Avtomatik faktlar

- Fayllar (skaner qilingan): 11225
- Tillar (fayl soni / qator): .ts 7290/2111814, .py 317/65527, .java 56/13953, .c 41/1375, .html 33/16669, .tsx 26/8990
- Manifest va sozlama fayllari: .gitignore, README.md, backend\package.json, backend\requirements.txt, backend\tests\manual\README.md, clones\rea\.gitignore, clones\rea\README.md, clones\rea\assets\README.md, clones\rea\docs\README.md, clones\rea\licenses\README.md, clones\rea\native\windows\README.md, clones\rea\package.json, clones\rea\scripts\verify-tools\skills\package.json, clones\rea\scripts\verify\advertised-schemas\requirements.txt, clones\rea\tests\conformance\README.md, clones\rea\tests\conformance\ghidra\README.md, clones\rea\tests\conformance\psp\Makefile, clones\rea\tests\conformance\readiness\electron\package.json, clones\rea\tests\conformance\readiness\javascript-cli\package.json, clones\rea\tests\fixtures\abiword\README.md, clones\rea\tests\fixtures\android\jni-bindings\README.md, clones\rea\tests\fixtures\android\r8-mapping\README.md, clones\rea\tests\fixtures\devicetree-reservations\README.md, clones\rea\tests\fixtures\elf-extended-symbols\README.md, clones\rea\tests\fixtures\elf-gnu-unique\README.md, clones\rea\tests\fixtures\elf-rel-addends\README.md, clones\rea\tests\fixtures\fit-producer\README.md, clones\rea\tests\fixtures\freecad\README.md, clones\rea\tests\fixtures\golden\README.md, clones\rea\tests\fixtures\graphql\README.md, clones\rea\tests\fixtures\inkscape\README.md, clones\rea\tests\fixtures\javascript-endpoint-capture\README.md, clones\rea\tests\fixtures\libreoffice-runs\README.md, clones\rea\tests\fixtures\libreoffice\README.md, clones\rea\tests\fixtures\lz4-distance\README.md, clones\rea\tests\fixtures\native-macos\archive-xml-encoding\README.md, clones\rea\tests\fixtures\native-macos\dyld-inventory\README.md, clones\rea\tests\fixtures\native-macos\lipo-same-cpu\README.md, clones\rea\tests\fixtures\native-macos\load-command-text-values\README.md, clones\rea\tests\fixtures\nativeaot-producer\README.md, clones\rea\tests\fixtures\openapi\README.md, clones\rea\tests\fixtures\pcap\README.md, clones\rea\tests\fixtures\pe-icon-producer\README.md, clones\rea\tests\fixtures\playwright-trace\README.md, clones\rea\tests\fixtures\protobuf-scalars\README.md, clones\rea\tests\fixtures\riscv-initializers\README.md, clones\rea\tests\fixtures\safetensors-producer\README.md, clones\rea\tests\fixtures\wasm\README.md, clones\rea\tests\support\analysis-efficiency\README.md, clones\rea\third_party\README.md, clones\rea\third_party\evmole\README.md, clones\rea\third_party\pwndbg\README.md, clones\rea\third_party\pwntools\README.md, clones\rea\third_party\wabt\README.md, clones\rea\third_party\web-network-captures\README.md, clones\rea\tsconfig.json, clones\rea\website\README.md, clones\rea\website\locales\README.md, clones\rea\website\public\examples\notes-electron\package.json, clones\rea\website\requirements.txt, frontend\package.json, frontend\tsconfig.json, voice\.gitignore, workspaces\superagent\e2e_demo_app\.env.example, workspaces\superagent\e2e_demo_app\.gitignore, workspaces\superagent\e2e_demo_app\README.md, workspaces\superagent\e2e_demo_app\backend\requirements.txt, workspaces\superagent\e2e_demo_app\package.json, workspaces\superagent\e2e_demo_app\tsconfig.json
- Kirish nuqtalari (taxminiy): backend\main.py, backend\static\sites\zafar-osh-markazi\index.html, backend\static\sites\zafar-osh-markazi\assets\app.js, clones\rea\src\resources\index.ts, clones\rea\tests\conformance\readiness\electron\main.js, clones\rea\tests\conformance\readiness\javascript-cli\index.js
- Eng katta fayllar: clones\rea\src\ghidra\GhidraProvider.behavior.test.ts (7642), clones\rea\bridge\ghidra\ReaGhidraBridge.java (6825), clones\rea\src\artifacts\ReleaseExposureReader.test.ts (6033), clones\rea\tests\boundary\providers\GdbSessionManagerCoverage.test.ts (4224), clones\rea\src\application\javascript\JavaScriptArtifactPathResolution.test.ts (3869)
- Test fayllari: 4784
- CI (.github/workflows): bor
- Git: oxirgi commit: 205780f docs(test): jonli LLM agent E2E natijasi (task_44b58a9f PASS) va salbiy urinishlar sabablari; o'zgartirilgan fayllar: 13
- TODO/FIXME/HACK/XXX belgilari: 0
- MAXFIY QIYMAT GUMONI: 341 ta (qiymat ko'rsatilmaydi):
  - API kalit (sk-...): backend\inspector_executor.py:82
  - API kalit (sk-...): backend\inspector_executor.py:84
  - API kalit (sk-...): backend\tests\test_security.py:51
  - API kalit (sk-...): backend\tests\test_security.py:53
  - API kalit (sk-...): backend\tests\test_security_scan.py:18
  - Kodga yozilgan parol/kalit: backend\tests\test_security_scan.py:18
  - Kodga yozilgan parol/kalit: backend\tests\test_security_scan.py:121
  - Kodga yozilgan parol/kalit: clones\rea\bridge\agentenv\test_capture.py:294
  - Kodga yozilgan parol/kalit: clones\rea\bridge\agentenv\test_capture.py:352
  - Kodga yozilgan parol/kalit: clones\rea\bridge\agentenv\test_capture.py:362
- Xavfli naqshlar (qo'lda tekshirish kerak):
  - eval/exec: 633 ta, masalan backend\live_browser.py:82, backend\live_browser.py:85, backend\live_browser_session.py:107
  - SQL satrni birlashtirish: 70 ta, masalan backend\pipeline.py:283, backend\pipeline.py:320, backend\tests\test_bosqich2.py:64
  - jim except (xatoni yutadi): 62 ta, masalan conduit.py:84, conduit.py:399, conduit.py:651
  - shell=True / os.system: 11 ta, masalan .opencode\skills\webapp-testing\scripts\with_server.py:68, .opencode\skills\webapp-testing\scripts\with_server.py:71, backend\app_adapter.py:878
  - innerHTML / dangerouslySetInnerHTML: 6 ta, masalan frontend\src\app\layout.tsx:47, frontend\src\components\Window1Terminal.tsx:131, workspaces\inspector\evidence\frontend_page_2026-12-05c.html:1
  - verify=False (SSL o'chirilgan): 1 ta, masalan backend\tests\test_security_scan.py:22
<!-- AUTO:END -->

## 1. Tuzilma va asosiy oqim

`backend/main.py` API ni ochadi; `backend/engine/kernel.py` maqsadga qarab agent tanlaydi va "3d/model/blender/render/mesh/sahna" so'zlari uchun `sculptor` ni ajratadi. `backend/engine/cli_runner.py::run_real_agent_loop` agentga prompt yuboradi, uning chiqishidagi `VERDICT:` satrini oxirgi natija sifatida o'qiydi va uni DB hamda broadcast ga yozadi. `backend/app_adapter.py` Blender uchun wrapper yaratadi: agent kodi bajarilganda render kechiktiriladi, so'ng bitta render qilinadi va `NEXUS_RENDER_META` chop etiladi. `backend/tools.py::tool_blender_headless` shu adapterga chaqiruv; `check_goal` evidence tekshiradi, lekin faqat chaqirilsa. `backend/workspace_manager.py` agent papkalarini va `history/` arxivini boshqaradi. Muammo shundaki, natijaning haqiqiyligi agent matniga bog'liq, vosita chiqishiDBga yetib bormaydi.

## 2. Zaif va xavfli joylar

`cli_runner.py` taxminan 1213–1227-satrlarda agentning o'z VERDICT matnini tasdiqlovsiz qabul qiladi — bu asosiy alomat ildizi. `backend/tests/test_faza4_adapters_and_sculptor.py` taxminan 106, 169, 193-satrlarda `execute_blender_headless` va `/api/adapter/blender` ni ishchi `workspaces/sculptor/` ga yozadi; `app_adapter.py` taxminan 1085–1090 da `render_snapshot.png` va `generate_model.py` ni har chaqiruvda ustiga yozadi, shuning uchun testlar real izlarni o'chiradi. `tools.py::tool_check_goal` faqat `render`/`model` kalitlari berilsa ishlaydi, asosiy loop esa bunday kalitlarni bermaydi. `cli_runner.py` taxminan 1101–1105 da har sculptor vazifasi boshida fayllarni arxivlaydi; bu 20:11 dagi robot vazifasiga sabab bo'lmagan (funksiya 12/2 10:22 da qo'shilgan), lekin foydalanuvchi uchun kutilmagan xatti-harakat bo'lishi mumkin. Skanner ko'rsatgan 116 jim `except`, 10 `shell=True/os.system`, 8 `eval/exec`, 6 SQL satr birlashtirish gumonlari; ular bu muammoning ildizi emas, lekin keyingi audit uchun ro'yxatda qoladi.

## 3. Test va sifat holati

Avvalgi sessiyalarda backend 46/46 modul yashil bo'lgan (~264.5s), voice 68 test o'tgan, frontend lint/tsc/build OK (1 react-hooks ogohlantirish). Ammo bu testlar ishchi papkaga yozganligi uchun yashil natija ishchi holatni buzgan. `task_c444c18b` DB da PASS, evidence "201808 bytes, 60 meshes", lekin diskda na GLB, na skript yo'q; `render_snapshot.png` test yaratgan oddiy kub (1,174,909 bayt). Ya'ni mavjud testlar muammoni ushlamagan. Keyingi qadam: tuzatishdan oldin fail qiladigan regressiya testlari va keyin to'liq qayta ishga tushirish.

## 4. Bilmaydigan va tekshirilmagan joylar

Agent tool chaqiruvlarining to'liq JSON natijasi logda saqlanmagan, shuning uchun robot vazifasida vosita haqiqatda nima qaytarganini tiklab bo'lmaydi. Vaqt soatlaridagi 10 soatlik farq (DB 20:11, fayl 10:18) sababini aniq izohlaydigan dalil yo'q; shuning uchun freshlik uchun `mtime` ga tayanib bo'lmaydi. `check_goal` ning barcha chaqiruv joylari to'liq o'qilmadi; faqat asosiy loopda chaqirilmasligi tasdiqlandi. Frontend tomoni bu muammoga ta'sir qilmaydi, lekin oxirida build buzilmaganligini tekshirish kerak.
