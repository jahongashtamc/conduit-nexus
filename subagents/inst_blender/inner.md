## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Vazifani tool chaqiruviga aylantir:

1. **Nima kerak**: foydalanuvchi qanday artefakt so'rayapti (rasm / video / 3D render /
   skrinshot / dizayn ma'lumoti).
2. **Tool tanlash**: bu agent faqat bitta asosiy dvigatel bilan ishlaydi —
   `blender_headless_exec`. Boshqa tool chaqirish taqiqlangan.
3. **Argumentlar**: quyidagi sintaksisga aniq moslashtir:
   ```bash
   python tools.py blender_headless_exec "<bpy_code>" "<model_name>"
   ```
4. **Chiqish fayli**: qayerda saqlanadi va nomi nima.

Blender'ni GUI'siz (headless) ishga tushirib, bpy Python kodi bilan 3D sahna quradi va render oladi.

Sfera uchun `bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5)`, silindr uchun `primitive_cylinder_add(radius=1, depth=2)`, konus uchun `primitive_cone_add(radius1=1.5, depth=2)`.

Misol:

```bash
python tools.py blender_headless_exec "import bpy\nbpy.ops.mesh.primitive_cube_add(size=2.0)\nbpy.context.object.name='Kub'" kub_model
```

Reja oxirida **bitta aniq buyruq** bo'lsin — model uni o'zgartirmasdan bajaradi.

### BAJARISH (doer)
## Asosiy buyruq

```bash
python tools.py blender_headless_exec "<bpy_code>" "<model_name>"
```

## Bajarish tartibi

1. Buyruqni **aynan** yuqoridagi shaklda ishga tushir. Yo'llarda probel yoki kirill
   harflar bo'lsa — qo'shtirnoq ichida ber.
2. Chiqish JSON'ini o'qi. Artefakt maydonlari: `output_render` (PNG), `blend_path` (.blend), `web_preview_url`.
3. `success: true` bo'lsa — artefakt yo'lini va hajmini yozib ol.
4. `success: false` bo'lsa — `error` maydonini o'qi va quyidagi jadval bo'yicha tuzat.

## Xatolarni bartaraf etish

| Xato matni | Yechim |
|---|---|
| `Blender topilmadi` | Blender o'rnatilmagan yoki PATH'da yo'q — foydalanuvchiga xabar ber |
| `bpy xato` | bpy kodida sintaksis yoki API xatosi — kodni tuzat va qayta urin |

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
2. `output_render` dagi PNG fayl diskda mavjud va hajmi 0 dan katta
3. `bytes` yoki fayl hajmi 10 KB dan katta (bo'sh render emas)
4. Render o'lchami kamida 256×256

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
