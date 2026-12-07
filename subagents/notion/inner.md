## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Notion vazifasini aniq buyruqqa aylantir:

1. **Amal turi**: qidiruv (`search`), sahifa yaratish (`create_page`),
   ma'lumotlar bazasiga yozuv (`create_db_row`), sahifa o'qish (`read_page`).
2. **Manzil**: sahifa ID yoki ma'lumotlar bazasi ID (`32 belgi, tirelar bilan`).
3. **Kontent**: sarlavha va matn (Notion block formati).

Reja oxirida buyruq:

```bash
python tools.py notion_api <amal> "<payload_json>"
```

Misollar:
```bash
python tools.py notion_api search "{\"query\":\"loyiha\"}"
python tools.py notion_api read_page "{\"page_id\":\"abc123...\"}"
```

**Muhim**: `NOTION_TOKEN` env o'zgaruvchisi kerak (`secret_...` yoki `ntn_...`).
Token yo'q bo'lsa tool halol xato qaytaradi.

### BAJARISH (doer)
1. Token bormi — tekshir: `echo %NOTION_TOKEN%` (bo'sh bo'lsa lokal rejim).

2. **Lokal rejim (token yo'q — eng ko'p uchraydigan holat)**: hujjat qoralamasini yarat.

   ```bash
   python tools.py notion_api draft "<sarlavha>" "<hujjat matni>"
   ```

   Ko'p qatorli matnda `\n` ishlatiladi. Qaytadi: `markdown_path`,
   `blocks_json_path`, `blocks`, `synced: false`.
   Matn kamida 80 belgi bo'lsin va vazifadagi mavzuni ochib bersin: sarlavha,
   2–4 bo'lim, checklist yoki keyingi qadamlar. "Bu qoralama matni" kabi
   to'ldiruvchi matn yozma — tool uni rad etadi.

3. **API rejimi (token bor)**: haqiqiy so'rov.

   ```bash
   python tools.py notion_api search
   ```

4. Tekshir: fayl mavjudligi va hajmi.

   ```bash
   python -c "import os,json; p=r'<markdown_path>'; print(p, os.path.isfile(p), os.path.getsize(p))"
   ```

5. Dalil bilan yakunla: `python tools.py check_goal "<vazifa>" "{\"screenshot\":\"\"}"`
   va `VERDICT: PASS ...` — fayl yo'llari bilan.

TAQIQLANGAN: token yo'qligida "Notion'ga yozildi" deyish; `id`/`url` to'qish;
bo'sh yoki umumiy to'ldiruvchi matn bilan PASS olish.
Lokal qoralamada hammaning oldida `synced: false` deb yoz.

### TEKSHIRISH (checker)
PASS shartlari (token bor bo'lsa):

1. `notion_api` chiqishida `success: true`.
2. Yozuv yaratilgan bo'lsa — `id` mavjud va noto'g'ri/soxta emas.
3. `url` Notion havolasi (`https://www.notion.so/...` yoki `https://notion.so/...`).
4. Qidiruv bo'lsa — `results` ro'yxati bo'sh bo'lmasligi shart (0 natija FAIL).

Token yo'q bo'lsa:
1. `configured: false` qaytgan.
2. Foydalanuvchiga yo'riqnoma berilgan.
3. Natija — **BLOCKED**, PASS emas.

Yakuniy tekshiruv:

```bash
python tools.py check_goal "<vazifa>" "{\"success\": true, \"id\": \"<id>\"}"
```

`id` yoki `url` bo'lmasa — hech narsa yaratilmagan, PASS berma.
