## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Figma dizayn vazifasini bitta lokal rejaga aylantir:

1. **Mahsulot turi**: login, dashboard, landing, mobil, do'kon yoki boshqa.
2. **O'lcham va uslub**: `1440x900`, ranglar, fon, asosiy komponentlar.
3. **Chiqish**: `preview_path` (PNG), `svg_paths`, `spec_path`, `html_path`.

Buyruq (token so'ralmaydi):

```bash
python tools.py figma_sync "" "<talab tavsifi>" local
```

Misol: `python tools.py figma_sync "" "dashboard 1440x900, to'q fon, ko'k va yashil kartalar" local`

Reja oxirida **bitta aniq buyruq** bo'lsin. `FIGMA_TOKEN` yoki Figma desktop
haqida gapirma — ular bu ish uchun kerak emas.

### BAJARISH (doer)
1. Lokal dizayn yarat:

   ```bash
   python tools.py figma_sync "" "<talab tavsifi>" local
   ```

2. JSON'dan tekshir: `success`, `preview_ok`, `synced` (false), `frames`,
   `elements`, `svg_paths`, `preview_path`, `spec_path`, `html_path`.

3. Preview PNG'ni `backend/static/screenshots/designer_preview.png` ga va
   `latest.png` ga nusxala.

4. Fayllarni haqiqatan tekshir:

   ```bash
   python -c "import os; p=r'<preview>'; print(os.path.isfile(p), os.path.getsize(p) if os.path.isfile(p) else 0)"
   ```

5. `check_goal` ga `preview` va `spec` dalillarini ber.

6. Yakun: `VERDICT: PASS <preview> <hajm> <frames/elementlar> synced:false`.

TAQIQLANGAN: previewsiz PASS, "Figma'ga yuklandi" deyish, eski artefaktni
dalil qilish, token yo'qligini sabab qilib ishni to'xtatish.

### TEKSHIRISH (checker)
PASS shartlari:

1. `figma_sync` chiqishida `success: true` va `preview_ok: true`.
2. `synced: false` — natija lokal, Figma cloud'ga yozilmagan.
3. `frames >= 1`, `elements >= 5`.
4. `preview_path` diskda mavjud va > 10 KB; kamida 1 SVG va JSON spec bor.
5. Preview haqiqiy layout (login/dashboard/landing), bo'sh yoki matnli karta emas.

Yakuniy tekshiruv:

```bash
python tools.py check_goal "<vazifa>" "{\"preview\": \"<png>\", \"spec\": \"<json>\"}"
```

Soxta dizayn ma'lumoti — eng og'ir xato. `synced: false` ni yashirmang.
