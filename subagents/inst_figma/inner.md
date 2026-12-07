## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Vazifani bitta lokal dizayn buyrug'iga aylantir:

1. **Nima kerak**: qaysi ekran turi (login, dashboard, mobil, landing, do'kon),
   o'lcham (masalan `1440x900`), ranglar va asosiy komponentlar.
2. **Rejim**: har doim `local` — `FIGMA_TOKEN` so'ralmaydi va kutilmaydi.
3. **Buyruq**:
   ```bash
   python tools.py figma_sync "" "<talab tavsifi>" local
   ```
4. **Kutilgan chiqish**: `preview_path` (PNG), `svg_paths` (SVG ro'yxati),
   `spec_path` (JSON), `html_path`, `frames`, `elements`, `synced: false`.

Misol:

```bash
python tools.py figma_sync "" "zamonaviy login sahifasi, to'q fon, ko'k tugma, 1440x900" local
```

Reja oxirida **bitta aniq buyruq** bo'lsin — model uni o'zgartirmasdan bajaradi.
Token yoki Figma desktop haqida gapirma.

### BAJARISH (doer)
## Asosiy buyruq

```bash
python tools.py figma_sync "" "<talab tavsifi>" local
```

## Bajarish tartibi

1. Buyruqni **aynan** yuqoridagi shaklda ishga tushir.
2. Chiqish JSON'ini o'qi. Muhim maydonlar:
   - `success`, `preview_ok`, `synced` (false bo'lishi kerak),
   - `preview_path`, `svg_paths`, `html_path`, `spec_path`,
   - `frames`, `elements`.
3. `preview_ok: true` va `preview_path` mavjud bo'lsa — PNG'ni workspace'dagi
   `inst_figma_preview.png` ga nusxala.
4. Har bir SVG va spec fayli diskda borligini tekshir:

```bash
python -c "import os,json; p=r'<preview_yo'li>'; print(os.path.isfile(p), os.path.getsize(p) if os.path.isfile(p) else 0)"
```

5. Natijani `check_goal` ga `preview` va `spec` dalillari bilan ber.

## Xatolarni bartaraf etish

| Xato | Yechim |
|---|---|
| `preview_ok: false` | Playwright/Chromium mavjudligini tekshir; previewsiz PASS berma |
| `Talab matni bo'sh` | Vazifadagi ekran tavsifini buyruqqa qo'sh |

## TAQIQLANGAN

- Preview yaratmasdan "bajarildi" deb yozish.
- `synced: true` deb da'vo qilish (token ishlatilmaydi).
- Eski workspace artefaktini yangi dalil sifatida ko'rsatish.
- Ruxsat etilmagan tool chaqirish.

### TEKSHIRISH (checker)
PASS faqat quyidagi shartlar **hammasi** bajarilganda beriladi:

1. `success: true` va `preview_ok: true`.
2. `synced: false` — natija lokal, Figma cloud'ga yozilmagan.
3. `frames >= 1` va `elements >= 5`.
4. `preview_path` diskda mavjud va hajmi > 10 KB.
5. Kamida bitta SVG fayl va JSON spec mavjud.

## Tekshiruv

```bash
python tools.py check_goal "<vazifa matni>" "{\"preview\": \"<png>\", \"spec\": \"<json>\"}"
```

`check_goal` `verdict: FAIL` qaytarsa — natija FAIL, hatto doer "bajarildi"
degan bo'lsa ham.

## Dalil yangiligi

Faqat **shu vazifa** uchun yaratilgan artefakt dalil bo'ladi. Eski yoki
`history/` ichidagi fayl dalil emas.

## Hisobot formati

Oxirgi qator aynan:

```
VERDICT: PASS <preview yo'li> <hajm> <frames/elementlar/SVG soni> synced:false
```

yoki

```
VERDICT: FAIL <qaysi shart bajarilmadi>
```
