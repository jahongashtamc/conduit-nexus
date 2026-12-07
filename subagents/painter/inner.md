## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Vazifani rasm spetsifikatsiyasiga aylantir:

1. **Mavzu va obyekt**: nima chiziladi (shakl turi: kub, shar, doira, uchburchak,
   yulduz, abstrakt pattern). Sondan ko'p bo'lsa — aniq sonni yoz.
2. **Ranglar**: asosiy rang(lar). Noma'lum bo'lsa `#2563EB` (ko'k) yoki `#EF4444` (qizil).
   Fon rangi alohida (`#111827` standart).
3. **O'lcham**: standart 512×512. Banner uchun 1024×512, ikonka uchun 256×256.
4. **Fayl nomi**: `gen_<seed>.png` (tool o'zi beradi) yoki aniq `output_path`.

Reja oxirida aniq bitta buyruq bo'lsin:

```bash
python tools.py gen_image "<tavsif: rang + shakl + son>" <kenglik> <balandlik> [out.png]
```

Misol: `python tools.py gen_image "ko'k sharlar, 3 ta" 512 512`

Agar vazifada bir nechta mustaqil rasm kerak bo'lsa — har biri uchun alohida
`gen_image` chaqiruvi, har safar boshqa tavsif bilan.

### BAJARISH (doer)
Bajarish qadamlari:

1. Ishchi papkada `tools.py` bor. Buyruq **aynan** shu shaklda:
   ```bash
   python tools.py gen_image "<tavsif>" <kenglik> <balandlik>
   ```
   - Tavsif qo'shtirnoq ichida; rang va shakl nomi o'zbekcha yoki inglizcha bo'lsin.
   - Standart o'lcham 512×512; foydalanuvchi boshqa o'lcham so'rasa — o'shani ber.
2. Buyruq chiqishida JSON keladi. Undan `success`, `image_path`, `bytes` ni o'qi.
3. `success: true` va `bytes > 0` bo'lsa — rasm haqiqatan yaratilgan.
4. `success: false` bo'lsa, `error` maydonini o'qi va sababini tuzat
   (masalan tavsif bo'sh bo'lsa — to'ldir; PIL yo'q bo'lsa — xato deb qayd et).
5. Natijani **o'zing** qayta tekshir: fayl mavjudmi, hajmi noldan katta emasmi,
   o'lchami vazifaga mosmi va rasmda bir nechta rang bormi.

6. Tekstura/pattern so'rovida `mode: "texture"` qaytadi. Bu holda natija butun
   kadrli naqsh bo'ladi; kub yoki bitta shakl chiqsa — parametrlarni tekshir va
   qayta urin. "Rasm tayyor" deyishdan oldin PNG'ni ochib ko'r.

Misol to'liq tsikl (obyekt):

```bash
python tools.py gen_image "qizil kub, 1 ta" 512 512
```

Misol to'liq tsikl (tekstura):

```bash
python tools.py gen_image "rangli abstrakt tekstura pattern, ko'k-yashil gradient" 512 512
```

Chiqish:
```json
{"success": true, "image_path": "C:\\...\\workspaces\\painter\\gen_12345.png",
 "width": 512, "height": 512, "bytes": 8432,
 "web_preview_url": "/static/screenshots/painter_gen_12345.png"}
```

Bu holatda dalil — `image_path` dagi haqiqiy PNG fayl.

TAQIQLANGAN: rasm yaratmasdan "tayyor" deb yozish; boshqa agentning rasmiga
havola berish; `image_path` ni o'zingdan to'qib yozish.

### TEKSHIRISH (checker)
PASS faqat quyidagi shartlar **hammasi** bajarilganda beriladi:

1. `gen_image` chiqishida `success: true` bo'lgan.
2. `image_path` da ko'rsatilgan fayl diskda **haqiqatan mavjud**:
   `python -c "import os; print(os.path.getsize(r'<image_path>'))"` — soni 0 dan katta.
3. Fayl kengaytmasi `.png` (yoki `.jpg`) va o'lchamlar so'ralganiga mos
   (`width`/`height` maydonlari).
4. Tavsif foydalanuvchi so'ragan rang/shaklga mos (chiqishdagi `spec.colors`,
   `spec.shapes`, `spec.count` maydonlarini solishtir).

Yakuniy tekshiruv buyrug'i:

```bash
python tools.py check_goal "<vazifa matni>" "{\"image_path\": \"<path>\", \"bytes\": <son>}"
```

Qaysi shart bajarilmasa — aniq sabab bilan FAIL va qaysi qadam qayta
bajarilishi kerakligini yoz.
