# Sessiya diagnostikasi (diagnosing-superpowers uslubida)

Sana: 2026-12-13. Kontekst: Conduit + deep-plan plagin ustida uzoq ish sessiyasi.
Bu hujjat **kuzatilgan faktlar** asosida yozildi; dalil manbasi — commitlar, test chiqishlari va DB.

## 1. Nima uchun sessiya cho'zildi

1. **Har safar qayta qurish** — bir xil muammo (sayt sifati) ustida 4 marta qaytarildi
   (54 → 55 → 60 → 64 → 65 → 66 → 67 → 77 → 84-bo'limlar). Har marta "yana yaxshilash"
   so'rovi yangi qatlam qo'shdi, arxitektura esa bitta qolip bo'lib qolaverdi.
2. **Avval kod, keyin tasdiq** — 54-65-bo'limlarda kod REJA tasdiqlanishidan oldin yozilgan,
   keyin "ha" so'ralgan. Bu deep-plan protokolini buzgan va qayta ishlashga olib kelgan.
3. **Kontekst chegarasi** — 150+ siqilgan blokdan keyin har javob qimmatga tushdi; ish
   qismlarga bo'linib, har safar holat tiklandi.
4. **O'lchovsiz da'volar** — "tayyor" so'zi bir necha marta test yurgizilmasdan aytilgan
   (keyin gate `verify` va to'liq suite bilan tuzatilgan).

## 2. Nima ishladi

- **Gate + suite intizomi**: har bo'lim oxirida `pytest`, `gate.py scan/verify`, commit, CI.
  Oxirgi holat: 777 passed / 1 skipped / 235.59 s, CI 6/6.
- **Kichik, tekshiriladigan qadamlar**: `models_store`, `site_spec`, `VIDEO_CONTRACT`,
  `_inputs` — har biri alohida test bilan.
- **Halol cheklovlarni yozish**: 401 fallback, GPU yo'qligi, remote GPU sinovi yo'qligi.

## 3. Takrorlanmasligi uchun qoidalar

1. Har bo'lim: REJA → tasdiq → kod → test → dalil (`gate.py record`) → commit → CI.
2. "Tayyor" faqat `gate.py verify --json` `{"ok": true}` va yashil testdan keyin.
3. Katta ish 5 soatlik rejaga bo'linadi; har soat oxirida commit.
4. Bitta muammoni ikki marta "qayta qurish" taqiqlanadi: avval ildiz sabab yoziladi
   (DEBUG), keyin bitta tuzatish.

## 4. Ochiq ishlar (REJA 85)

- 85.4–85.5: ko'rinmas kursor operatori (`backend/ui_operator.py`, `backend/operator_agent.py`).
- 85.6: shu hujjat (bajarildi).
- 85.7: yakuniy suite/gate/commit/CI.
