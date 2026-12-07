# OZIM

## 1. Bu ishni qilish uchun menda hozir nima yetishmaydi?

Haqiqiy 3D artefaktlarning qayerda yaratilganini bilish uchun to'liq log yetishmaydi: agent tool chaqiruvlarining JSON natijasi saqlanmagan. Shuning uchun avval kod yo'llarini o'qib, qaysi funksiya qaysi faylni yozishini aniqlandim va etishmaydigan dalil o'rniga tekshiruv funksiyasi yozish rejalandi.

## 2. Mutaxassis darajasiga yetish uchun nimani bilishim yoki ishlatishim kerak?

Blender headless render, GLB strukturasidagi JSON chunk, Pytest `tmp_path`/`monkeypatch`, FastAPI TestClient va agent loopning VERDICT o'qish tartibini bilishim kerak. Bularning hammasi loyihada mavjud va avvalgi sessiyalarda ishlatilgan; yangi texnologiya o'rganish talab qilinmaydi.

## 3. Unumdorligimni qanday oshiraman?

`read`/`grep` bilan aniq funksiyalarni topish, `gate.py scan` faktlari, 5 mustaqil subagent tanqidi va kichik tajribalar (test qo'lda ishga tushirish) eng samarali usul. Internet qidiruvi mavjud bo'lsa-da, 402 xato berganligi uchun rasmiy hujjatlarni `webfetch` bilan o'qidim va bu MANBALAR.md ga yozildi.

## 4. Bu loyiha uchun o'zim nimalarni avtomatlashtira olaman?

Tekshiruvni avtomatlashtiraman: `validate_render_image` va `inspect_model_file` chaqirib, agent matni bilan solishtirish; test izolyatsiyasini `tmp_path` bilan avtomatlashtirish; arxivlash hisobotini avtomatik logga yozish. Qo'lda faqat yakuniy E2E vazifa va vizual ko'rik qoladi.

## 5. Jonsiz, yoqimsiz natijadan qanday qochaman?

Oddiy kub renderi haqiqiy natija emas; shuning uchun tasvirning ranglar soni, kontrast va o'lchami tekshiriladi, GLB dagi mesh soni talab qilinadi. Foydalanuvchiga natija fayl yo'li va hajmi bilan ko'rsatiladi. Arxivlashda fayl o'chirilmaganligi ochiq aytiladi, shunda natija "g'oyib bo'ldi" degan taassurot qoldirmaydi.

## 6. Berilgan ishni qanday qilib to'liq va sifatli yetkazaman?

Har bir o'zgarish uchun avval fail qiladigan test yozaman, keyin ildiz sababini tuzataman, so'ng butun to'plamni qayta ishga tushiraman. Natijalar TEST.md ga haqiqiy chiqish bilan yoziladi; DEBUG.md da besh maydon to'ldiriladi; `gate.py verify` OK bermaguncha "tayyor" deyilmaydi.

## 7. Qaysi joyda foydalanuvchi yordami yoki ruxsati shart, qaysi joyda mustaqil ishlay olaman?

Foydalanuvchi doirani tasdiqladi; keyin to'liq REJA ko'rsatilib, alohida "ha" olinadi. Reja o'zgarsa qayta tasdiq so'raladi. Kod o'zgartirish, test yozish va hujjatlarni yangilash mustaqil bajariladi; xavfli o'chirish yoki tashqi xizmat kalitlariga tegish uchun ruxsat so'ralmaydi, chunki ular rejaga kirmaydi.

## 8. Kamchiliklar

yetishmaydi: agent tool natijalari logda saqlanmaydi -> qanday olaman: verifikator haqiqiy fayllarni o'qib, natijani DB ga yozadi -> holat: rejalashtirildi, hali kod yozilmadi
yetishmaydi: testlar ishchi papkaga yozadi -> qanday olaman: tmp_path va monkeypatch bilan izolyatsiya qilaman -> holat: rejalashtirildi, hali kod yozilmadi
yetishmaydi: besh mustaqil tanqid natijasi -> qanday olaman: parallel subagentlarga alohida roller beraman -> holat: boshlandi, natijalar kutilmoqda

## 9. Bu bosqich (10) uchun o'z-o'zini baholash (2026-12-07)

1. **Nima yetishmaydi?** Jonli brauzer bilan WS/terminal E2E ni avtomatlashtirish uchun tayyor skript yo'q; hozir qo'lda tekshiruv + `testclient` bor. Yechim: `backend/tests/test_security_gate.py` da `TestClient` bilan chegaralarni tekshirish, brauzer qismini qo'lda bir marta yurish va natijani TEST.md ga yozish.
2. **Mutaxassislik uchun nima kerak?** FastAPI middleware + WS handshake semantikasi (rasmiy hujjat o'qildi), `Sec-Fetch-Site` header xatti-harakati (Chrome/Firefox, `same-origin`/`cross-site`), Next.js App Router proksi. Yetishmayotgani: `Sec-Fetch-Site` ning eski brauzerlarda yo'qligi - shuning uchun Origin tekshiruvi asosiy, `Sec-Fetch-Site` qo'shimcha qatlam.
3. **Unumdorlikni qanday oshiraman?** Har qadamdan keyin faqat tegishli test faylini yuritish (`pytest -k security`), oxirida to'liq to'plam. Parallel: backend testlari va `tsc` bir vaqtda.
4. **Nimani avtomatlashtiraman?** Token generatsiyasi va `.gitignore` yozuvini startupda; testlarda `CONDUIT_API_TOKEN=test-token` env bilan izolyatsiya; WS auth kutish vaqtini testda qisqartirish (env `CONDUIT_WS_AUTH_TIMEOUT`).
5. **Jonsiz natijadan qanday qochaman?** UI o'zgarmaydi (proksi orqali), shuning uchun vizual regressiya kutilmaydi; baribir terminal va vazifa yaratish qo'lda tekshiriladi. Xato holatida UI 401/403 ni tushunarli ko'rsatishi shart - `apiFetch` xatosini toast/log bilan ko'rsatish.
6. **To'liq va sifatli yetkazish?** Har qadam: kod + test + PROGRESS yozuvi; oxirida to'liq pytest, tsc, build, E2E, `gate.py scan` va `verify`.
7. **Qayerda ruxsat shart?** (a) `config/api_token` yangi fayl yaratish - lokal, ruxsat talab qilmaydi; (b) ishlab turgan backend/frontend jarayonlarini qayta ishga tushirish - ular men ishga tushirmaganman, shuning uchun avval foydalanuvchidan so'rayman; (c) `.env` ga tegish - yo'q, env faqat hujjatlashtiriladi.

## 10. Kamchiliklar (bu bosqich)
- yetishmaydi: brauzerda WS auth oqimini avtomatik tekshirish -> qanday olaman: `TestClient` + qo'lda E2E -> holat: rejalashtirildi (10.6)
- yetishmaydi: ishlab turgan servislarni qayta ishga tushirish huquqi -> qanday olaman: foydalanuvchidan so'rash -> holat: ochiq
- yetishmaydi: `Sec-Fetch-Site` eski brauzerlarda yo'qligi bo'yicha aniq versiya chegarasi -> qanday olaman: Origin asosiy qatlam qilib qoldirish, qo'shimcha qatlamni faqat header bor bo'lsa qo'llash -> holat: hal qilindi (dizayn)

## 11. O'zim — generatsiya/evolyutsiya/agent ulanishi (2026-12-07)

**Bilaman (kod bilan tasdiqlangan):**
- scaffold_mvp faqat MVP_BLUEPRINT.json yozadi, spetslar hardcoded; scaffold_status='ready' yolg'on.
- Saboqlar PASS da yaratiladi, lekin mazmuni vazifa matni; \`build_agent_prompt skills/lessons ni o'qimaydi; /api/skills/{id}/test hardcoded PASS.
- Chaqirilgan agentga CONDUIT_API/conduit PATH/token berilmaydi; promptda conduit faqat --help uchun; \`tools.py _mirror_to_backend tokensiz 401.

**Bilmayman / tekshirilmagan:**
- \`bin/conduit.bat barcha muhitlarda (\`venv yo'q bo'lsa) to'g'ri ishlashi — faqat shu mashinada python borligi tasdiqlangan.
- Real \`agy/claude agent bilan conduit status E2E — hali o'lchanmagan (P0 da faqat API darajasida sinalgan).
- Scaffold fayllarining 
pm install/pip install siz ishlashi — ataylab tekshirilmaydi, 
untime_verified=false deb yoziladi.

**Qo'rquvlarim:**
- Scaffold "haqiqiy" deb e'lon qilinishi, lekin ichidagi kod hech qachon ishga tushirilmagani (shuning uchun manifestda ochiq yoziladi).
- Skill in'ektsiyasi promptni shishirib, agentni chalg'itishi — 3-5 skill chegarasi.
- Token env orqali bolaga tasodifan o'tib ketishi — scrub + salbiy test.
