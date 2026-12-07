## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Vazifani tool chaqiruviga aylantir:

1. **Nima kerak**: foydalanuvchi qanday artefakt so'rayapti (rasm / video / 3D render /
   skrinshot / dizayn ma'lumoti).
2. **Tool tanlash**: bu agent faqat bitta asosiy dvigatel bilan ishlaydi —
   `screenshot / interact_web / web_search`. Boshqa tool chaqirish taqiqlangan.
3. **Argumentlar**: quyidagi sintaksisga aniq moslashtir:
   ```bash
   python tools.py screenshot <url> [out.jpg]
python tools.py interact_web <url>
python tools.py web_search "<so'rov>"
   ```
4. **Chiqish fayli**: qayerda saqlanadi va nomi nima.

Brauzer va qidiruv: sahifa skrinshoti (Playwright), sahifa konsoli/tarmoq tekshiruvi, DuckDuckGo orqali veb qidiruv.

Vazifada URL bo'lsa — `screenshot` yoki `interact_web`. URL bo'lmasa — `web_search`. Conduit dashboardi (localhost:3000) skrinshot qilish taqiqlangan.

Misol:

```bash
python tools.py screenshot "https://example.com" example.jpg
python tools.py web_search "python asyncio tutorial"
```

Reja oxirida **bitta aniq buyruq** bo'lsin — model uni o'zgartirmasdan bajaradi.

### BAJARISH (doer)
## Asosiy buyruq

```bash
python tools.py screenshot <url> [out.jpg]
python tools.py interact_web <url>
python tools.py web_search "<so'rov>"
```

## Bajarish tartibi

1. Buyruqni **aynan** yuqoridagi shaklda ishga tushir. Yo'llarda probel yoki kirill
   harflar bo'lsa — qo'shtirnoq ichida ber.
2. Chiqish JSON'ini o'qi. Artefakt maydonlari: `screenshot_path` (JPG/PNG), `output` (sahifa matni/konsol), `results` (qidiruv).
3. `success: true` bo'lsa — artefakt yo'lini va hajmini yozib ol.
4. `success: false` bo'lsa — `error` maydonini o'qi va quyidagi jadval bo'yicha tuzat.

## Xatolarni bartaraf etish

| Xato matni | Yechim |
|---|---|
| `CAPTCHA aniqlandi` | Sahifa inson tasdiqini talab qiladi — BLOCKED, foydalanuvchiga xabar ber |
| `Timeout` | Sahifa yuklanmadi — boshqa URL yoki qayta urin |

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
PASS faqat quyidagi 3 shart **hammasi** bajarilganda beriladi:

1. `success: true` qaytgan
2. `screenshot_path` dagi fayl diskda mavjud va hajmi 0 dan katta
3. Qidiruvda `results` ro'yxati bo'sh emas (kamida 1 natija)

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
