# Operator: maqsad → LLM planner → amallar

Operator — Conduit Studio ichidagi "ko'rinmas kursor": maqsad yoziladi, agent
skrinshotga qarab qadam-baqadam brauzerda ishlaydi. Playwright boshqaradi,
qaror qabul qilish — **opencode CLI** (vision model).

## Qanday ishlaydi

```
maqsad
  └─ operator_agent.run(goal, planner)
       ├─ ui_operator.Operator: Playwright, headless Chromium
       ├─ screenshot -> workspaces/operator/<session>/NNN-<label>.png
       ├─ planner(shot, history)           # operator_planner.make_planner
       │    └─ opencode run --format json --model <vision> --file <shot> "<prompt>"
       │         └─ JSON: {"action": "click", "target": "Saytlar"}  yoki DONE
       ├─ ui_operator.act(action) -> yangi skrinshot
       └─ steps.jsonl  (har qadam: action, shot, ms)
```

Ikki qatlam: **LLM** (0.2–1 Hz) — keyingi bitta amalni tanlaydi; **kod**
(Playwright) — amalni aniq bajaradi. LLM hech qachon to'g'ridan-to'g'ri
sichqonchani boshqarmaydi.

## Model talabi: VISION MAJBURIY

`opencode/big-pickle` (agents.json dagi standart) rasmlarni **ko'rmaydi** —
o'lchangan javob: `"this model does not support image input"`. Shuning uchun
planner default modeli:

```
opencode/nemotron-3.5-super-vl-free
```

O'zgartirish: `CONDUIT_OPERATOR_MODEL=<provider/model>` yoki `agents.json` dagi
`opencode.operator_model`. Model ro'yxati: `opencode models`.

## Ishga tushirish

UI: **≡ menyu → Operator** — maqsad yozing, "Boshlash". Qadamlar 2 soniyada
bir marta yangilanadi, "To'xtatish" stop fayli orqali ishlaydi (keyingi LLM
chaqiruvi boshlanmaydi).

CLI:

```bash
python scripts/operator_demo.py --goal "Saytlar bo'limiga o't" --steps 3
```

API:

```bash
curl -X POST http://127.0.0.1:8000/api/operator/goal \
  -H "x-conduit-token: $(cat config/api_token)" \
  -H "content-type: application/json" \
  -d '{"goal": "Saytlar bo‘limiga o‘t", "session": "operator"}'

curl -H "x-conduit-token: $(cat config/api_token)" \
  "http://127.0.0.1:8000/api/operator/status?session=operator"
```

## Xavfsizlik

- `--auto` **hech qachon** qo'shilmaydi: u opencode agentiga vosita ishlatish
  huquqini beradi, planner esa faqat JSON qaytarishi kerak (`test` bilan qulflangan).
- Skrinshot faqat `workspaces/operator/<session>/` ichidan olinadi.
- LLM javobi `ui_operator.normalize_action` bilan validatsiya qilinadi: faqat
  `click/type/key/scroll/wait/goto`, `goto` esa faqat lokal manzilga.
- Xato jim yutilmaydi: `status.error` da ko'rinadi, `planner` javobi rad etilsa
  bitta qat'iy qayta so'rov, keyin halol `PlannerError`.

## Cheklovlar

- Model javobi ba'zan JSON o'rniga matn bo'ladi — retry bor, lekin 2 urinishdan
  keyin vazifa xato bilan tugaydi (soxta muvaffaqiyat yo'q).
- Har chaqiruv ~27k input token (opencode system prompt) — 10 qadam qimmat;
  `steps.jsonl` va log orqali kuzatiladi.
- Refleks qatlami (10–20 Hz: jang, tez o'yinlar) hali yo'q — bu UI avtomatizatsiyasi.
