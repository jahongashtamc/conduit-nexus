# Windows VM qabul qo'llanmasi — 1.4 band (toza Windows)

Maqsad: `dist/Conduit Studio/` ni **toza Windows 10/11 x64** mashinada tekshirish:
birinchi ishga tushirish → `:8000` va `:3000` → bitta vazifa **PASS**.

Lokal kompyuterda buning deyarli barchasi avtomatlashtirilgan poligon bilan
o'lchangan (`python scripts/accept_first_run.py`, 2026-12-20: `ok:true`,
37.9s) — bu hujjat **VM da qoladigan** qismni (haqiqiy toza Windows,
WebView2/Edge oynasi, Defender/SmartScreen, birinchi foydalanuvchi oqimi)
qo'lda tekshirish uchun.

## 0. VM talablari

- Windows 10 22H2 yoki Windows 11 x64; 8 GB+ RAM; 5 GB bo'sh disk.
- Internet (birinchi ochilishda oyna/WebView2 va LLM engine uchun).
- Microsoft Edge WebView2 Runtime — Windows 11 da bor; Windows 10 da Edge o'rnatilgan bo'lsa yetarli.
- Python va Node **shart emas**: backend exe ichida (PyInstaller), frontend `dist/node/node.exe` bilan ishlaydi.
- VM da oldindan Conduit o'rnatilmagan bo'lsin (barcha holat `dist/Conduit Studio/` papkasida yashaydi).

## 1. Ko'chirish

`dist/Conduit Studio/` papkasini (528.5 MB) VM ga ko'chiring, masalan:

```powershell
C:\Nexus\Conduit Studio\
```

Zip qilib ko'chirish ham mumkin — papka tuzilmasi saqlanishi shart
(`Conduit Studio.exe`, `_internal\`, `backend\`, `frontend\`, `node\`, `config\`, `bin\`).

## 2. Yo'llarni tekshirish — `--print-config`

```powershell
cd "C:\Nexus\Conduit Studio"
.\Conduit Studio.exe --print-config
```

Kutiladi (JSON): `frozen: true`, `backend_port: 8000`, `frontend_port: 3000`,
`app_root: "C:\\Nexus\\Conduit Studio"`, `node` — `...\node\node.exe`.

## 3. O'z-o'zini sinash — `--check` (birinchi ishga tushirish)

```powershell
.\Conduit Studio.exe --check
$LASTEXITCODE
```

Kutiladi:

```json
{"ok": true, "version": "1.0.0", "frozen": true, "token_created": true,
 "backend_port_state": "free", "frontend_port_state": "free",
 "backend": true, "frontend": true, "proxy": true, "seconds": 11.0}
```

`$LASTEXITCODE` = `0`. `token_created: true` — `config\api_token` yaratildi
(birinchi ishga tushirish). `--check` servislarni ko'taradi, proksini
tekshiradi va to'xtatadi.

Xato bo'lsa `error` maydoni sababni aytadi, masalan:
`"port 8000 band, lekin u Nexus backend emas (boshqa dastur). Bo'shating yoki CONDUIT_BACKEND_PORT bering."`

## 4. Oyna bilan ishga tushirish

```powershell
.\Conduit Studio.exe
```

Kutiladi: konsolda `Backend tayyor.`, `Frontend tayyor.`, `Tayyor: http://localhost:3000`;
oyna (Edge/WebView2) ochiladi — chap sidebar (chatlar, dvigatel), Chat|Terminal
panel, pastda 3D|Render doki.

## 5. UI da bitta vazifa (PASS)

1. Chatga yozing: `qabul sinovi: ko'k kvadrat ichida oq doira, 512x512 rasm yarat` va yuboring.
2. Kutiladi: vazifa kartasi **PASS**, natijada rasm ochiladi (tarmoq/LLM kerak emas — `inst_image` lokal).
3. Xatoni ko'rsangiz, Terminal panelida (Ctrl+`) sinab ko'ring:

```powershell
bin\conduit.bat run inst_image "qabul sinovi: ko'k kvadrat ichida oq doira, 512x512"
bin\conduit.bat status <task_id>
```

Kutiladi: `status` — `PASS` va dalil (`workspaces\inst_image\evidence\<task_id>\`).

## 6. Ikkinchi nusxa va to'xtatish

```powershell
.\Conduit Studio.exe --no-window   # ikkinchi nusxa: "Ilova allaqachon ishlayapti..." exit 2
.\Conduit Studio.exe --stop         # barcha servislar to'xtaydi
```

Kutiladi: ikkinchi nusxa 2-kod bilan chiqadi; `--stop` dan keyin
`127.0.0.1:8000` va `127.0.0.1:3000` yopiladi
(`Get-NetTCPConnection -State Listen -LocalPort 8000,3000` bo'sh).

## 7. Natijani yozish jadvali

| Qadam | Buyruq / joy | Natija |
|---|---|---|
| Build | `BUILD_INFO.json` (version, git, built_at) | |
| Yo'llar | `Conduit Studio.exe --print-config` | ok / xato |
| Birinchi start | `Conduit Studio.exe --check` | ok: … , seconds: … |
| Oyna | `Conduit Studio.exe` | ochildi / ochilmadi, xato matni |
| Vazifa | UI chat yoki `bin\conduit.bat run inst_image ...` | task_id: …, status: … |
| Ikkinchi nusxa | `--no-window` | exit code: … |
| To'xtatish | `--stop` + portlar | bo'sh / band |
| VM | Windows versiyasi, sana, bajaruvchi | |

## 8. Lokal poligon nima bilan qoplangan (2026-12-20)

`python scripts/accept_first_run.py` (`--report` bilan JSON saqlanadi):

- toza profil: `config/api_token`, `config/engine_state.json`, DB lar, `workspaces/`, `logs/` zaxiraga olinib o'chiriladi (`config/engine.json`, `config/empty_mcp.json` qoladi);
- `--stop` → 8000/3000 bo'shligi → port-band guardlari (begona tinglovchi: `--check` aniq xato beradi, `--stop` unga tegilmaydi);
- `--print-config` → `--check` (`ok:true`, `token_created:true`) → `--no-window` fon → `/api/health`, `/api/subagents`, `/api/engine/status`, `/api/chats` 200;
- `scripts/accept_app.py --agent inst_image` → PASS (3.5s); `bin/conduit.bat list`; ikkinchi nusxa exit 2; `--stop` → portlar bo'sh;
- `finally` da dist holati zaxiraga qaytariladi (demo chat joyida qoladi).

VM da qoladigan qism: haqiqiy toza Windows, WebView2 oynasi, Defender/SmartScreen
bilan birinchi ochilish, birinchi foydalanuvchi oqimi (va ixtiyoriy: o'rnatilgan
LLM engine bilan boshqa vazifa). 1.4 bandi shu jadval to'ldirilgach `[x]` bo'ladi.
