## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Keyframe animatsiyani aniq rejaga aylantir:

1. **Vaqt o'qishi**: animatsiya davomiyligi (sekund). Ko'rsatilmasa — 2 soniya.
2. **Keyframe'lar**: kamida 2 ta nuqta — boshlanish (`t: 0`) va tugash (`t: 1`).
   `t` — 0..1 oralig'idagi nisbiy vaqt.
3. **Ranglar**: har keyframe uchun HEX rang (`#RRGGBB`), o'tish silliq interpolatsiya bo'ladi.
4. **Chiqish**: `animation.gif` (standart) yoki `.mp4`.

Reja oxirida aniq buyruq:

```bash
python tools.py anim_render '[{"t":0,"color":"#101828"},{"t":1,"color":"#38bdf8"}]' 2.0
```

Uch nuqtali misol (qizil → yashil → ko'k):

```bash
python tools.py anim_render '[{"t":0,"color":"#FF0000"},{"t":0.5,"color":"#00FF00"},{"t":1,"color":"#0000FF"}]' 3.0
```

**Diqqat**: JSON bitta qo'shtirnoq ichida, ichki kalitlar ikki qo'shtirnoq bilan.
PowerShell'da bu shakl ishlaydi. JSON buzilgan bo'lsa tool "Keyframe JSON noto'g'ri"
qaytaradi.

### BAJARISH (doer)
Bajarish qadamlari:

1. Keyframe JSON'ini tayyorla va buyruqni ishga tushir:

   ```bash
   python tools.py anim_render '[{"t":0,"x":0.12,"y":0.35,"color":"#38bdf8","shape":"circle","r":0.10},{"t":0.5,"x":0.50,"y":0.62,"color":"#f59e0b","shape":"star","r":0.14},{"t":1,"x":0.88,"y":0.30,"color":"#22c55e","shape":"square","r":0.09}]' 2.0 1280x720 24
   ```

   Argumentlar tartibi: `keyframes_json` → `duration` (sekund) → `WxH` → `fps`.
   `x`/`y` — kadrning 0..1 qismi; `r` — radius; `shape` — `circle`, `star` yoki
   `square`. Harakat turli yo'nalishda bo'lsin, bitta nuqta bilan cheklanma.
   `WxH` va `fps` ixtiyoriy (standart 480x270 @12fps). Vazifada o'lcham
   so'ralgan bo'lsa ("1080p", "1280x720") — albatta shu qiymatni ber.
   Natija `workspaces/animator/animation.gif` (yoki `output_path` berilsa o'sha;
   `.mp4` bilan tugasa MP4 chiqadi).

2. Chiqish JSON'ini o'qi:
   - `success: true` → `animation_path`, `frames`, `width`, `height`, `fps`, `bytes`.
   - `success: false` → `error`. `"Keyframe JSON noto'g'ri"` bo'lsa JSON sintaksisi
     buzilgan (qo'shtirnoqlar, vergullar). Qayta yoz va urin.

3. Tekshir: `frames >= 8`, `bytes > 0`, `width/height` vazifadagi o'lchamga mos
   va animatsiyada ko'rinadigan harakat bor (bir xil rangli bo'sh kadr emas).

4. GIF haqiqatan harakatlanishini tasdiqlash (ixtiyoriy, kuchli dalil):

   ```bash
   ffprobe -v error -show_entries stream=nb_frames,width,height -of csv=p=0 "<animation_path>"
   ```

**Diqqat**: `anim_render` — harakatlanuvchi shakllar va rang o'tishlaridan iborat
2D animatsiya (GIF/MP4). Bo'sh keyframe `success: false` beradi; nuqta-only
natija qabul qilinmaydi. 3D obyekt animatsiyasi kerak bo'lsa bu tool emas:
`blender_video` ishlatiladi (faqat sculptor/inst_blender agentlarida ruxsat bor).

TAQIQLANGAN: faylni tekshirmasdan "animatsiya tayyor" deyish; mavjud bo'lmagan
GIF yo'lini ko'rsatish.

### TEKSHIRISH (checker)
PASS shartlari (hammasi bajarilishi shart):

1. `anim_render` chiqishida `success: true`.
2. `animation_path` fayli diskda mavjud va hajmi 0 dan katta:
   ```bash
   python -c "import os; p=r'<animation_path>'; print(os.path.isfile(p), os.path.getsize(p))"
   ```
3. `frames >= 12` (kamida 1 sekund @ 12fps) — 1-2 kadr animatsiya emas.
4. `keyframes >= 2` — bitta rangdan animatsiya bo'lmaydi.
5. Fayl kengaytmasi `.gif` yoki `.mp4`.

Yakuniy tekshiruv:

```bash
python tools.py check_goal "<vazifa>" "{\"animation_path\": \"<path>\", \"frames\": <son>, \"bytes\": <son>}"
```

Animatsiya harakatlanishini isbotlash uchun kamida ikki xil kadr bo'lishi kerak:
`keyframes` maydoni 2 dan kichik bo'lsa FAIL.
