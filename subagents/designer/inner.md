## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Figma dizayn vazifasini bitta lokal rejaga aylantir:

1. **Mahsulot turi**: login, dashboard, landing, mobil, do'kon yoki boshqa.
2. **O'lcham va uslub**: `1440x900`, ranglar, fon, asosiy komponentlar.
3. **Chiqish**: `mockup_path` (HTML/CSS mockup), `mockup_png` / `preview_path`
   (PNG 1600x1000), `screen`, `grid_columns`, `svg_paths`, `spec_path`, `html_path`.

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

2. JSON'dan tekshir: `success`, `preview_ok`, `mockup_render_ok`, `design`
   (`local_html` bo'lishi kutiladi), `screen`, `grid_columns` (12), `placeholders`
   (bo'sh), `synced` (false), `frames`, `elements`, `mockup_path`, `preview_path`,
   `svg_paths`, `spec_path`, `html_path`.

3. Preview PNG'ni `backend/static/screenshots/designer_preview.png` ga va
   `latest.png` ga nusxala.

4. Fayllarni haqiqatan tekshir:

   ```bash
   python -c "import os; p=r'<preview>'; print(os.path.isfile(p), os.path.getsize(p) if os.path.isfile(p) else 0)"
   ```

5. `check_goal` ga `preview`, `spec` va `mockup` dalillarini ber.

6. Yakun: `VERDICT: PASS <mockup.html> <preview.png> <hajm> <screen> synced:false`.

TAQIQLANGAN: previewsiz PASS, "Figma'ga yuklandi" deyish, eski artefaktni
dalil qilish, token yo'qligini sabab qilib ishni to'xtatish.

### TEKSHIRISH (checker)
PASS shartlari:

1. `figma_sync` chiqishida `success: true`, `preview_ok: true`, `mockup_render_ok: true`.
2. `synced: false` — natija lokal, Figma cloud'ga yozilmagan.
3. `mockup_path` (`mockup.html`) diskda, > 50 KB, `grid_columns: 12`,
   `placeholders: []`; `preview_path` = `mockup.png`, 1600x1000, > 20 KB.
4. `frames >= 1`, `elements >= 5`; kamida 1 SVG va JSON spec bor.
5. Mockup haqiqiy layout (login/dashboard/landing/pricing), real matnli —
   placeholder yoki bo'sh karta emas.

Yakuniy tekshiruv:

```bash
python tools.py check_goal "<vazifa>" "{\"preview\": \"<png>\", \"spec\": \"<json>\", \"mockup\": \"<html>\"}"
```

Soxta dizayn ma'lumoti — eng og'ir xato. `synced: false` ni yashirmang.
