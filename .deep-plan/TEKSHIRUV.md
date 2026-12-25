# TEKSHIRUV

Har bandga: 'Natija: O'TDI - dalil' yoki 'Natija: TEKSHIRILMADI - sabab'.

## 1. [backend] Har endpoint haqiqiy so'rov bilan sinaldi

Natija: TEKSHIRILMADI - 100-sikl HTTP endpoint kodiga tegmadi (main.py o'zgarmadi); tirik tekshiruv `site_store.generate_site()` to'g'ridan-to'g'ri chaqirildi (195.8s, `archetype: medical_beauty`).

## 2. [backend] Noto'g'ri kiritishda tushunarli xato kodi

Natija: TEKSHIRILMADI - endpoint validatsiya kodi o'zgarmadi; bu sikl faqat `tools.py`, `app_adapter.py`, `site_archetypes.py`, `site_copy.py`, `site_builder.py`, `site_modules.py` ga tegdi.

## 3. [backend] Autentifikatsiyasiz va birovning ma'lumotiga so'rov rad etiladi

Natija: TEKSHIRILMADI - `security.py` middleware o'zgarmadi; endpoint qo'shilmadi.

## 4. [backend] SQL parametrlangan

Natija: TEKSHIRILMADI - bu sikl SQL so'rovlariga tegmadi (o'zgargan fayllarda SQL yo'q).

## 5. [backend] Migratsiya bo'sh bazada ishlaydi

Natija: TEKSHIRILMADI - DB sxema/migratsiya o'zgarmadi.

## 6. [backend] So'rov chastotasi cheklangan

Natija: TEKSHIRILMADI - rate-limit kodi o'zgarmadi.

## 7. [backend] Kalitlar .env da, jurnalda ko'rinmaydi

Natija: TEKSHIRILMADI - kalit/jurnal kodi o'zgarmadi; tirik `generate_site` jurnalida faqat sayt matni/`[site] Tuzilma` qatorlari chiqdi.

## 8. [sayt] Brauzerda ochib ko'rildi, konsolda xato yo'q

Natija: O'TDI - `site_qa.evaluate_site` (Playwright probe, medical_beauty sayti): 3 viewport console_errors [], page_errors [], network_failures []; static ok True, issues [].

## 9. [sayt] 360px va 1440px kenglikda buzilmaydi

Natija: O'TDI - probe 1440x900, 768x1024, 390x844: overflow 0, clipped [], truncated [], squeezed []; 360px alohida o'lchanmadi (probe eng kichik 390px).

## 10. [sayt] Har tugma, havola va forma sinaldi

Natija: TEKSHIRILMADI - sayt modullari (doctor_cards, appointment_scheduler, faq_accordion) uchun flow probi bu sikl yurgizilmadi; sahifa statik/probe tekshiruvidan o'tdi.

## 11. [sayt] Bo'sh, yuklanish va xato holatlari

Natija: TEKSHIRILMADI - bu sikl sayt UI kodi o'zgarmadi; mavjud holatlar avvalgi 92.7 tekshiruvidan.

## 12. [sayt] Klaviatura bilan boshqarish va kontrast

Natija: O'TDI - kontrast: probe desktop checked 94, tablet 92, mobile 92, **fails 0** (tuzatishdan oldin 3 ta 2.91 edi: `.mod-doctor span` -> `var(--muted)`); klaviatura alohida sinalmadi.

## 13. [sayt] Rang tizimi, tipografika va mazmunli animatsiya

Natija: O'TDI - desktop three_d ok True, active_pixels 84882, animatsiya delta bor; images 5, broken 0; shriftlar lokal (probe metasi).

## 14. [sayt] Foydalanuvchi kiritgani XSS dan himoyalangan

Natija: O'TDI - `site_qa.evaluate_site` static ok True, issues [] (security_guard.audit_web_dir); sayt generatsiyasi foydalanuvchi matnini `_esc` bilan chiqaradi.
