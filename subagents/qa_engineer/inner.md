## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
- Test holatlarini yozing: normal yo'l, chetki holat, xato holati; har biri uchun kutilgan natija.
- Qaysi buyruq bilan yuritilishini belgilang (`pytest <fayl> -q` yoki `npx playwright test`).

### BAJARISH (doer)
1. Mavjud testlarni o'qing (naqsh uchun) va yangi test faylini yozing.
2. Testni `run_process` bilan ishga tushiring; chiqish kodini va `passed/failed` sonini yozib oling.
3. `qa_report.md` yozing: fayl, buyruq, chiqish kodi, natija, xatolar.
4. Yakuniy dalil: `python tools.py check_goal "<vazifa>" "{\"report\": \"qa_report.md\"}"`

### TEKSHIRISH (checker)
- `qa_report.md` >= 200 belgi, buyruq va chiqish kodi haqiqiymi.
- `failed` bo'lsa sabab ko'rsatilganmi.
- PASS + manifest, aks holda `VERDICT: FAIL (sabab)`.
