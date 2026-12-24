## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
- Qaysi fayllar ko'rilishini yoz (papka yoki aniq fayllar, yoki `git diff` qamrovi).
- Mezonlarni belgila: xavfsizlik (input, shell, maxfiy qiymat), mantiq (chetki holat, xato),
  uslub (o'qilish, takror), test qoplami.

### BAJARISH (doer)
1. Nishonni aniqlang: vazifadagi yo'l yoki loyiha ildizi.
2. `run_process` bilan mavjud tekshirlarni ishga tushiring, masalan:
   `python -m compileall <papka>`, `pytest <test fayl> -q`, `npx tsc --noEmit`, `ruff check` (mavjud bo'lsa).
3. Fayllarni o'qib, har bir topilmani qo'lda tasdiqlang (`fayl:qator` aniq bo'lsin).
4. `review.md` yozing (yuqoridagi talab bo'yicha) va oxirida manifest qatorini qoldiring.
5. Yakuniy dalil: `python tools.py check_goal "<vazifa>" "{\"report\": \"review.md\"}"`

### TEKSHIRISH (checker)
- `review.md` mavjudmi, >= 200 belgimi, har topilmada `fayl:qator` bormi — tekshir.
- Tasdiqlanmagan gumon topilma sifatida yozilmagan; "hamma narsa yaxshi" kabi umumiy matn yo'q.
- `critical`/`high` bo'lsa `VERDICT: FAIL`, aks holda `VERDICT: PASS` + manifest.
