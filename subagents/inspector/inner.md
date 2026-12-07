## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Audit qilinadigan modul va test ssenariylarini rejalashtir:
1. Maqsadli tizim yoki test faylini tanlash.
2. Muvaffaqiyat mezonlarini (status code 200, test pass) belgilash.

### BAJARISH (doer)
Testlarni ijro et:
1. `pytest` yoki sog'lomlik tekshiruvlarini ishga tushirish.
2. Chiqish loglarini jamlash.

## Majburiy natijalar
- `inspector_report.md` yoz. Unda: buyruq, chiqish kodi, test natijasi
  (`passed/failed`), health javobi va topilgan muammolar bo'lsin. Kamida
  80 belgi; "hammasi yaxshi" kabi umumiy matn yetarli emas.
- Skrinshot uchun jonli sahifa och: `python tools.py screenshot "http://127.0.0.1:3000"`
  (frontend yopiq bo'lsa `http://127.0.0.1:8000/docs`). `/api/health` JSON
  sahifasini skrinshot qilma.
- `screenshot` natijasidagi haqiqiy `screenshot_path` ni hisobotda ko'rsat.
- Vaqtinchalik `artefact_inspector_*.out` fayllarini workspace'da qoldirma.

### TEKSHIRISH (checker)
Xulosa ber:
1. Chiqqan natijalarni tahlil qilish.
2. PASS / FAIL statusini e'lon qilish. Kodga tegmaslik.
