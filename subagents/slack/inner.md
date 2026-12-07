## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
Slack vazifasini aniq buyruqqa aylantir:

1. **Amal turi**: xabar yuborish (`post`), kanallar ro'yxati (`list`),
   kanal tarixi (`history`).
2. **Kanal**: `#general`, `#dev` yoki kanal ID (`C01234ABCDE`).
3. **Matn**: yuboriladigan xabar mazmuni.

Reja oxirida buyruq:

```bash
python tools.py slack_api <amal> "<kanal>" "<matn>"
```

Misollar:
```bash
python tools.py slack_api post "#general" "Deploy tugadi"
python tools.py slack_api list
```

**Muhim**: `SLACK_BOT_TOKEN` env o'zgaruvchisi kerak (bot token, `xoxb-...`).
Token yo'q bo'lsa tool halol xato qaytaradi — foydalanuvchidan token so'ra.

### BAJARISH (doer)
1. Token bormi — tekshir: `echo %SLACK_BOT_TOKEN%` (bo'sh bo'lsa lokal rejim).

2. **Lokal rejim (token yo'q)**: yuborilmagan xabar qoralamasini yarat.

   ```bash
   python tools.py slack_api draft "#kanal" "<xabar matni>"
   ```

   Qaytadi: `payload_path` (JSON), `preview_path` (MD), `channel`, `synced: false`.

3. **API rejimi (token bor)**: haqiqiy yuborish.

   ```bash
   python tools.py slack_api post "#kanal" "<xabar matni>"
   ```

4. Tekshir: `payload_path` fayli mavjud va hajmi > 50 bayt.

5. Dalil bilan yakunla: `VERDICT: PASS ...` — fayl yo'li va `synced` holati bilan.

TAQIQLANGAN: qoralama yaratib "yuborildi" deyish; `ts` to'qish.

### TEKSHIRISH (checker)
PASS shartlari (token bor bo'lsa):

1. `slack_api` chiqishida `success: true` va `ok: true`.
2. Javobda `ts` (xabar vaqt belgisi) mavjud — bu xabar haqiqatan yuborilganini bildiradi.
3. `channel` maydoni so'ralgan kanalga mos.

Token yo'q bo'lsa:
1. `configured: false` qaytgan.
2. Foydalanuvchiga token sozlash yo'riqnomasi berilgan.
3. Natija — **BLOCKED**, PASS emas.

Yakuniy tekshiruv:

```bash
python tools.py check_goal "<vazifa>" "{\"ok\": true, \"ts\": \"<ts>\"}"
```

`ok: true` va `ts` ikkalasi bo'lmasa — xabar yuborilmagan, PASS berma.
