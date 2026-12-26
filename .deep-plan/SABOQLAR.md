# SABOQLAR

- PASS faqat "fayl bor" degani: `evidence_gate` rasm mazmunini tekshirmaydi. Rasm so'ralganda natijani piksel bilan tekshir (markaziy piksel, bbox nisbati), aks holda PASS yolg'on ishonch beradi.
- O'zbekcha so'zlar qo'shimchali: kalit so'z qidiruvida so'z chegarasi yetarli emas ("klinika" != "klinikasi"). Uzun kalitga 1..6 harf qo'shimcha ruxsat, qisqa va ko'p ma'noli ("kurs") — aniq so'z.
- "shop" kabi inglizcha umumiy so'zni arxetip kalitiga qo'shma: "Barber Shop" ni ecommerce qilib yubordi. Har yangi kalit so'zdan keyin mavjud testlarni yugur.
- Engine buyrug'ini `config/engine.json` dagi `command_template` dan yig' — har CLI o'z flagiga ega (hermes `-z`, claude/agy `-p`). Taxmin qilingan `-p` hermesda exit 2 beradi.
- LLM zaxira yo'lini faqat matnga emas, tuzilmaga ham ber (`site_spec.build_spec` runneri): aks holda birlamchi engine yiqilsa tuzilma doim standart qoladi.
- Yangi arxetip ishlay boshlaganda uning CSS modullari ham ko'rinadi: `site_qa.evaluate_site` ni tirik yurgiz — kontrast xatolari (2.91) faqat shunda chiqadi; `contrast_issues()` accent2 ni tekshirmaydi.
- CI'da hermes CLI bo'lmasligi mumkin: probe dvigatel tugma yorlig'iga (TAYYOR/YO'Q) bog'lanmasin — modalni "Keyinroq sozlash"/Escape bilan yopsin; "Bu agent bilan ishlash" `POST /api/engine/select` qilib keyingi probelar holatini o'zgartiradi.
- React komponentda yuklanayotgan prop null bo'lishi mumkin: `onboarding?.ok ?? false`, `(onboarding?.hints ?? [])` — aks holda client-side exception butun sahifani "Application error" ga almashtiradi va keyingi render tiklanishi kafolatlanmaydi.
- Playwright tekshiruvini `domcontentloaded` dan keyin bir marta `count()` bilan emas, `waitUntil: 'load'` + deadline poll (8s/400ms) bilan qil; karta/Xabar hali chizilmagan bo'lishi mumkin.
- Probe o'zi yaratgan chatni oxirida `DELETE` qilsin: qolib ketgan task'li xabar keyingi yugurishda "Birinchi vazifa" kartasini yashiradi.
- Python dict literalida takroriy kalit jimgina oldingisini bosadi — AST skaneri bilan qulfla (`test_recipe_dict_has_no_duplicate_keys`).

- Blender-hostsiz muhitda "render 7.0/10" qabuli kafolatlanmaydi: unit testlar faqat kod darajasini tekshiradi (material/constants/kamera), vizual baho E2E hermes 4800s + blender bilan tekshiriladi; "tayyor" deishmaslik shart — 102.5 ochiq saqlangan.
- `write_site` ichida `block_variants` manbasi `brief` emas, validated `design_spec` (yoki `site_spec.default_spec`) bo'lishi kerak — avval `brief.get("block_variants")` `None` qaytardi va blok variantlari standartga qayardi (tuzatildi).
- f-string ichida `"\` eskirgan variant Python 3.14 (PEP 701) da `SyntaxError` beradi; f-string turli yozuv bo'lishi kerak (`execute_code` bilan tekshirildi).
- `workspaces/axion/` ichida yozilgan 3 ta sayt `backend/static/sites/` (REJA 103) bilan bir xil funksiya bilan, lekin alohida papka — bu navbat maydoni `saytlar-bloklar` ga tegishli, foydalanuvchi qarori kutilmoqda.
- CSS token nomlarini bir xil usulda ishlash: `CSS_TEMPLATE` `:root` da `--accent-2`, `--glow-1` (chiqmoqli) deb ta'riflangan — yangi qo'shimchalar `var(--accent-2)`/`var(--glow-1)` ishlatsa; test_site_typography `--accent2`/`--glow1` kabi mos kelmaydigan nomni avtomatik ushlaydi.
- `HTML_TEMPLATE`/`Template` ichida f-string `"\` eskirganda Python 3.14 (PEP 701) `SyntaxError` beradi; `patch` old_string'ini `execute_code` bilan tekshirib, qatorni aniq qilib o'zgartirish xavfsiz.
- Blender embedded Python'da `blender --background --python` rejimida `__file__` aniq emas bo'lishi mumkin — HDRI/yordamchi resurslar uchun `__file__` ga bog'lanmasdan, bir necha qo'llaniladigan yo'lni qidirish kerak (`hdri_candidates`).
- `render_turntable.py` ichida `setup_scene(profile_key)` chaqirilishi `quality` muhiti oldin aniqlanishi kerak (`clear_scene()` dan oldin), aks holda `NameError` beradi.