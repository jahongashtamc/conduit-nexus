## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Vazifani tool chaqiruviga aylantir:

1. **Nima kerak**: foydalanuvchi qanday artefakt so'rayapti (rasm / video / 3D render /
   skrinshot / dizayn ma'lumoti).
2. **Tool tanlash**: bu agent faqat bitta asosiy dvigatel bilan ishlaydi —
   `video_render`. Boshqa tool chaqirish taqiqlangan.
3. **Argumentlar**: quyidagi sintaksisga aniq moslashtir:
   ```bash
   python tools.py video_render "<klip1>" ["<klip2>" ...] --out "<natija.mp4>" <davomiylik>
   ```
4. **Chiqish fayli**: qayerda saqlanadi va nomi nima.

FFmpeg bilan haqiqiy kirish kliplaridan MP4 montaj qiladi. Kirish fayllari bo'lmasa soxta video yaratmaydi — halol FAIL qaytaradi.

Yo'llarda probel va kirill harflar bo'lsa, **albatta** qo'shtirnoq ichida ber. `--out` chiqish fayli yo'li. Davomiylik — har bir klippan olinadigan sekund. `anim_render` ham mavjud (keyframe GIF/MP4).

Misol:

```bash
python tools.py video_render "C:\Kliplar\a.mp4" "C:\Kliplar\b.mp4" --out "C:\Kliplar\montaj.mp4" 2.0
```

Reja oxirida **bitta aniq buyruq** bo'lsin — model uni o'zgartirmasdan bajaradi.

### BAJARISH (doer)
## Asosiy buyruq

```bash
python tools.py video_render "<klip1>" ["<klip2>" ...] --out "<natija.mp4>" <davomiylik>
```

## Bajarish tartibi

1. Buyruqni **aynan** yuqoridagi shaklda ishga tushir. Yo'llarda probel yoki kirill
   harflar bo'lsa — qo'shtirnoq ichida ber.
2. Chiqish JSON'ini o'qi. Artefakt maydonlari: `video_path` (MP4), `inputs`, `frames`, `fps`, `bytes`, `web_preview_url`.
3. `success: true` bo'lsa — artefakt yo'lini va hajmini yozib ol.
4. `success: false` bo'lsa — `error` maydonini o'qi va quyidagi jadval bo'yicha tuzat.

## Xatolarni bartaraf etish

| Xato matni | Yechim |
|---|---|
| `kamida bitta mavjud kirish video fayli kerak` | Yo'l xato yoki fayl yo'q. Tekshir: python -c "import os; print(os.path.isfile(r'<yo\'l>'))" |
| `FFmpeg topilmadi` | ffmpeg PATH'da yo'q — foydalanuvchiga xabar ber |

## Tekshirish (majburiy)

Artefakt fayli haqiqatan mavjudligini **o'zing** tekshir:

```bash
python -c "import os; p=r'<artefakt_yo'li>'; print(os.path.isfile(p), os.path.getsize(p) if os.path.isfile(p) else 0)"
```

Ikkinchi son 0 bo'lsa — artefakt yaratilmagan, PASS berma.

## TAQIQLANGAN

- Artefakt yaratmasdan "bajarildi" deb yozish.
- Fayl yo'lini o'zingdan to'qib yozish.
- Boshqa agentning eski artefaktiga havola berish.
- Ruxsat etilmagan tool chaqirish.

### TEKSHIRISH (checker)
PASS faqat quyidagi 4 shart **hammasi** bajarilganda beriladi:

1. `success: true` qaytgan
2. `video_path` dagi MP4 diskda mavjud va `bytes > 0`
3. `frames > 0` (video haqiqiy kadrlardan iborat)
4. `inputs` ro'yxatida barcha so'ralgan kliplar bor

## Yakuniy tekshiruv buyrug'i

```bash
python tools.py check_goal "<vazifa matni>" "{\"artefakt\": \"<yo'l>\", \"bytes\": <son>}"
```

`check_goal` `verdict: FAIL` qaytarsa — natija FAIL, hatto doer "bajarildi" degan bo'lsa ham.

## Dalil yangiligi

Faqat **shu vazifa** uchun yaratilgan artefakt dalil bo'ladi. Eski fayl (o'zgarish
vaqti vazifa boshlanishidan oldin) — dalil emas, FAIL.

## Hisobot formati

Oxirgi qator aynan:

```
VERDICT: PASS <artefakt yo'li> <hajm> <qo'shimcha dalil>
```
yoki
```
VERDICT: FAIL <qaysi shart bajarilmadi>
```
