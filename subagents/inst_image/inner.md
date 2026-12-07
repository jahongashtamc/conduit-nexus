## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Vazifani tool chaqiruviga aylantir:

1. **Nima kerak**: foydalanuvchi qanday artefakt so'rayapti (rasm / video / 3D render /
   skrinshot / dizayn ma'lumoti).
2. **Tool tanlash**: bu agent faqat bitta asosiy dvigatel bilan ishlaydi —
   `gen_image`. Boshqa tool chaqirish taqiqlangan.
3. **Argumentlar**: quyidagi sintaksisga aniq moslashtir:
   ```bash
   python tools.py gen_image "<tavsif>" <kenglik> <balandlik> [out.png]
   ```
4. **Chiqish fayli**: qayerda saqlanadi va nomi nima.

Pillow (PIL) bilan deterministik PNG rasm yaratadi: rang, shakl va son tavsifdan ajratiladi (seed = tavsif hash → har safar bir xil natija).

Tavsifda rang nomi (qizil, ko'k, yashil, sariq, oq, qora) va shakl (kub, shar, doira, uchburchak, yulduz) bo'lishi kerak. Son: "3 ta" yoki "uchta". Standart o'lcham 512×512.

Misol:

```bash
python tools.py gen_image "qizil kub, 1 ta" 512 512
```

Reja oxirida **bitta aniq buyruq** bo'lsin — model uni o'zgartirmasdan bajaradi.

### BAJARISH (doer)
## Asosiy buyruq

```bash
python tools.py gen_image "<tavsif>" <kenglik> <balandlik> [out.png]
```

## Bajarish tartibi

1. Buyruqni **aynan** yuqoridagi shaklda ishga tushir. Yo'llarda probel yoki kirill
   harflar bo'lsa — qo'shtirnoq ichida ber.
2. Chiqish JSON'ini o'qi. Artefakt maydonlari: `image_path` (PNG), `width`, `height`, `bytes`, `spec`, `web_preview_url`.
3. `success: true` bo'lsa — artefakt yo'lini va hajmini yozib ol.
4. `success: false` bo'lsa — `error` maydonini o'qi va quyidagi jadval bo'yicha tuzat.

## Xatolarni bartaraf etish

| Xato matni | Yechim |
|---|---|
| `PIL o'rnatilmagan` | Pillow paketi yo'q — `pip install pillow` kerak |
| `Prompt bo'sh` | Tavsif berilmagan — aniq tavsif yoz |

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
2. `image_path` dagi PNG diskda mavjud va `bytes > 0`
3. `width`/`height` so'ralgan o'lchamga mos
4. `spec.colors` va `spec.shapes` tavsifga mos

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
