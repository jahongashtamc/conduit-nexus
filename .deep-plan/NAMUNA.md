# NAMUNA

## 1. Namunalar (havola) va ulardan nima olaman

1. https://ceur-ws.org/Vol-3315/paper15.pdf — UzbekStemmer: o'zbek tili agglyutinativ, so'z = o'zak + qo'shimchalar zanjiri, qo'shimchalar o'ngdan chapga ajratiladi. Olindi: kalit so'zni so'z BOSHIDAN qidirib, qo'shimchaga yo'l qo'yish kerak — hozirgi `_keyword_hit` ASCII so'z chegarasi ("klinika" ≠ "klinikasi", "stomatolog" ≠ "stomatologiya") aynan shu sababdan yiqiladi.
2. https://pmc.ncbi.nlm.nih.gov/articles/PMC13416457/ — o'zbekcha qo'shimchalar inventari: -si/-i, -lar, -dan, -da, -ga/-qa/-ka, -ni, -ning, -imiz, -ingiz. Olindi: ruxsat etiladigan qo'shimcha uzunligi (1..6 lotin harfi) va tabiati haqida asos.
3. https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html — ImageDraw.ellipse/rectangle bbox'ni [x0,y0,x1,y1] bilan oladi; keyingi shakl avvalgisining ustiga chiziladi (qatlam tartibi). Olindi: "A ichida B" = avval A katta bbox, keyin B kichik bbox markazda.
4. https://docs.python.org/3/library/subprocess.html#security-considerations — argv ro'yxati afzal: Python o'zi qochiradi, Windows'da ro'yxat CreateProcess qoidalari bilan satrga aylanadi. Olindi: `site_copy._engine_command` promptni alohida argv element qilib berishi kerak, flaglarni taxmin qilmasligi kerak.
5. https://compile7.org/escaping/how-to-use-command-line-argument-escaping-in-python — `shlex.quote` faqat POSIX uchun; Windows'da ro'yxat + `shell=False` to'g'ri yo'l. Olindi: hermes buyrug'ini `command_template` dan `shlex.split` + alohida prompt element bilan yig'ish.

## 2. Qayerda ulardan sifatliroq qilaman (o'lchanadigan mezon)

- (2) inventaridan to'liq stemmer qurilmaydi — faqat 1 qadamli qo'shimcha tolerantligi olinadi. Mezon: 16 real o'zbekcha so'rovda kutilgan arxetip 16/16 (hozir 7/16), 4 negativ holatda noto'g'ri arxetip 0 ta.
- Pillow qatlam tartibini beradi, lekin o'lcham (kvadrat 1:1, ichki shakl r*0.45) va rang (tashqi = colors[0], ichki = colors[1]) qoidasini biz belgilaymiz. Mezon: 512x512 "ko'k kvadrat ichida oq doira" → bbox w/h 0.95..1.05, markaziy piksel #F8FAFC (kanallar >= 235), tashqi piksel #2563EB.
- Hermes namunasi (4) argv elementini talab qiladi; biz `config/engine.json` dagi `command_template` dan olamiz (yagona manba), `-z` ni qo'lda yozmaymiz. Mezon: `_engine_command(p, "hermes")` ichida `-z` va `p` element bor, `-p` yo'q; yiqilsa fallback agy natijasini qaytaradi.
- Har mezon testda raqam bilan qulflanadi: `test_gen_image_compose.py`, `test_archetype_uz_suffix.py`, `test_site_copy_engine.py`.
