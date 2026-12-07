## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
- Dastur kodi va arxitekturasini tahlil qil.
- Ataka vektorlari va zaiflik nuqtalarini (API, inputlar, fayl yozish joylari) aniqla.
- Stress-test rejasi va xavfsizlik sinovlarini tuz.

### BAJARISH (doer)
1. Nishonni aniqlang:
   - Vazifada papka/URL bo'lsa — shuni ishlat.
   - Bo'lmasa — loyiha ildizi (standart): `python tools.py security_scan ""`

   ```bash
   python tools.py security_scan "<abs papka>" [max_files]
   ```

2. JSON'dan o'qing: `files_scanned`, `counts` (critical/high/medium/low),
   `score`, `verdict`, `findings[]` (har biri `file`, `line`, `code`, `advice`).

3. Eng jiddiy 3–5 topilmani **qo'lda tasdiqlang** (kontekstni o'qing):

   ```bash
   python -c "print(open(r'<fayl>', encoding='utf-8').read().splitlines()[<qator>-3:<qator>+2])"
   ```

   Tasdiqlanmagan topilma (masalan, izohdagi matn yoki test namunasi) — hisobotda
   "ehtimoliy" deb yoziladi, zaiflik deb e'lon qilinmaydi.

4. Zaxira tekshiruvlar (nishon URL bo'lsa): `screenshot "<url>"` bilan javob
   sarlavhalari/konsol xatolarini ko'ring; `get_logs` bilan server loglarini o'qing.

5. Yakuniy tekshiruv:

   ```bash
   python tools.py check_goal "<vazifa>" "{\"screenshot\":\"<skan natijasi fayli yoki screenshot>\"}"
   ```

   `VERDICT: PASS` faqat `critical` va tasdiqlangan `high` topilma bo'lmaganda.
   Aks holda `VERDICT: FAIL (Zaiflik: fayl:qator — tavsiya)`.

TAQIQLANGAN: skan o'tkazmasdan "xavfsiz" deyish; `score` yoki `counts` ni
o'zingdan yozish; topilma qatorini ko'rsatmaslik.

## Nishon tekshiruvi (majburiy)
- `files_scanned >= 20` bo'lishi shart. Agar kamroq bo'lsa — nishon juda tor
  (masalan o'z ish papkangiz). To'g'ri nishon: loyiha ildizi yoki vazifadagi
  aniq papka. Qayta skan qiling.
- `warning` maydoni bo'sh bo'lmasa — hisobotda "to'liq audit emas" deb yozing.
- `workspaces/` dagi generatsiya qilingan fayllar "(workspace artefakt)" belgisi
  bilan `low` darajada keladi — ular hisobotda "topilma" sifatida qoladi, lekin
  loyiha PASS/FAIL darvozasini yiqitmaydi.

### TEKSHIRISH (checker)
- Stress-test va audit dalillarini tekshir.
- Agar birorta xavf yoki zaiflik bo'lsa, statusni BLOCKED/FAIL qil va hisobot ber.
- Tizim 100% mustahkam bo'lsa, xavfsizlik sertifikatini tasdiqlab PASS ber.
