## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Videomontaj vazifasini aniq texnik rejaga aylantir:

1. **Kirish kliplari**: vazifa matnidan barcha mavjud video fayl yo'llarini ajrat
   (`.mp4`, `.mov`, `.mkv`, `.webm`, `.avi`, `.m4v`). Yo'llarda **probel va kirill**
   harflar bo'lishi mumkin — ularni to'liq, o'zgartirmasdan ol.
2. **Tartib**: kliplar qaysi ketma-ketlikda qo'shiladi (vazifada aytilgan tartibda).
3. **Davomiylik**: har bir klippan necha sekund olinadi. Ko'rsatilmagan bo'lsa —
   har klipdan 3 sekund.
4. **Audio**: fon musiqasi berilganmi (`.mp3`, `.wav`, `.m4a`, `.aac`, `.flac`, `.ogg`).
5. **Chiqish fayli**: `--out` bilan aniq yo'l yoki standart `montage.mp4`.

Reja oxirida **aniq bitta buyruq** bo'lsin:

```bash
python tools.py video_render "<klip1.mp4>" "<klip2.mp4>" --out "<natija.mp4>" <davomiylik>
```

Misol (ikki klip, har biridan 2 sekund):

```bash
python tools.py video_render "C:\Kliplar\a.mp4" "C:\Kliplar\b.mp4" --out "C:\Kliplar\montaj.mp4" 2.0
```

Audio bilan:

```bash
python tools.py video_render "a.mp4" "b.mp4" --out "montaj.mp4" 3.0 "music.mp3"
```

**Muhim**: `video_render` haqiqiy kirish fayllarisiz ishlamaydi (soxta gradient
yaratmaydi). Vazifada klip yo'li bo'lmasa — rejada buni aniq yoz va
foydalanuvchidan yo'l so'ra, o'zingdan yo'l to'qima.

### BAJARISH (doer)
Bajarish qadamlari:

1. Ishchi papkada `tools.py` bor. Montaj buyrug'i:

   ```bash
   python tools.py video_render "<klip1>" ["<klip2>" ...] --out "<natija.mp4>" <davomiylik_soniya>
   ```

   - Klip yo'llari **qo'shtirnoq ichida** — probel va kirill harflar uchun shart.
   - `--out` berilmasa natija `workspaces/editor/montage.mp4` ga tushadi.
   - Davomiylik — har bir klippan olinadigan sekund (masalan `2.0`). `0` bersangiz
     butun klip ishlatiladi.
   - Audio: oxirgi argument sifatida audio fayl yo'li (`music.mp3`) — u klip
     ovozlarini butunlay almashtiradi. Klip ovozi ustiga musiqa qo'shish uchun
     `--music "<musiqa.mp3>" --music-volume 0.3` ishlatiladi (klip ovozi
     chiqqanda musiqa avtomatik pasayadi).
   - Klip orasiga o'tish: `--transition fade` (yoki `dissolve`, `wipeleft`,
     `slideup`) va `--transition-seconds 0.5`. O'tish davomiyligi eng qisqa
     klipning yarmidan oshmaydi va yakuniy videoni shuncha qisqartiradi.

2. Chiqish JSON'ini o'qi:
   - `success: true` → `video_path`, `inputs`, `frames`, `fps`, `width`, `height`,
     `transition`, `music`, `clips`, `validation` maydonlari.
   - `success: false` → `error` maydonidagi sababni o'qi va tuzat.
     Eng ko'p uchraydigan sabab: kirish fayli topilmadi (yo'l xato yozilgan)
     yoki `validation.issues` (o'lcham/davomiylik/ovoz kutilganidek emas).

3. **Klip mavjudligini oldindan tekshir** (montajdan oldin, vaqtni tejaydi):

   ```bash
   python -c "import os,sys; [print(p, os.path.isfile(p), os.path.getsize(p) if os.path.isfile(p) else 0) for p in sys.argv[1:]]" "klip1.mp4" "klip2.mp4"
   ```

4. `frames > 0` va `bytes > 0` bo'lishi shart — aks holda video buzuq.

5. Natijani tekshir (ffprobe bilan haqiqiy davomiylik):

   ```bash
   ffprobe -v error -show_entries format=duration -of csv=p=0 "<video_path>"
   ```

   Montaj JSON'idagi `validation` allaqachon o'lcham, davomiylik va ovoz
   oqimini o'z ichiga oladi — `validation.valid: true` bo'lsa qo'shimcha
   tekshiruv shart emas, lekin `duration` kutilgan qiymatga mos bo'lsin.

TAQIQLANGAN: klip yo'qligida soxta video yaratishga urinish; `video_path` ni
o'zingdan to'qib yozish; faylni tekshirmasdan "tayyor" deyish.

## Muammolarni bartaraf etish

| Xato | Sabab | Yechim |
|---|---|---|
| `Haqiqiy montaj uchun kamida bitta mavjud kirish video fayli kerak` | Yo'l xato yoki fayl yo'q | `python -c "import os; print(os.path.isfile(r'<yo\'l>'))"` bilan tekshir |
| `FFmpeg topilmadi` | PATH'da ffmpeg yo'q | `python tools.py get_logs` bilan tekshir, foydalanuvchiga xabar ber |
| `ffmpeg xato` | Kod deklanmaydi yoki buzuq fayl | `error` oxiridagi ffmpeg matnini o'qi |
| `Montaj sifat tekshiruvidan o'tmadi` | `validation.issues` — o'lcham/davomiylik/ovoz mos emas | `issues` ro'yxatini o'qi; ovoz yo'q bo'lsa kirish kliplarida audio borligini tekshir |

### TEKSHIRISH (checker)
PASS faqat quyidagilar **hammasi** bajarilganda beriladi:

1. `video_render` chiqishida `success: true`.
2. `video_path` dagi fayl diskda mavjud va hajmi 0 dan katta:
   ```bash
   python -c "import os; p=r'<video_path>'; print(os.path.isfile(p), os.path.getsize(p))"
   ```
3. `frames > 0` — video haqiqiy kadrlardan iborat (0 bo'lsa kodlanmagan).
4. `inputs` ro'yxatida **barcha** so'ralgan kliplar bor (bittasi tushib qolsa FAIL).
5. Haqiqiy davomiylik ffprobe bilan tasdiqlansin:
   ```bash
   ffprobe -v error -show_entries format=duration -of csv=p=0 "<video_path>"
   ```
   Son 0 dan katta bo'lishi shart.
6. So'ralgan audio berilgan bo'lsa, `audio` maydoni `null` emas.

Yakuniy tekshiruv:

```bash
python tools.py check_goal "<vazifa>" "{\"video_path\": \"<path>\", \"frames\": <son>, \"bytes\": <son>}"
```

Qaysi shart bajarilmasa — aniq sabab bilan FAIL. "Video chiqdi" degan gap
dalil emas: yo'l, kadr soni va hajm ko'rsatilishi shart.
