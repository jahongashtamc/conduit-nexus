# Conduit Uchinchi Tomon Asboblari (THIRD-PARTY NOTICES)

> **2026-11-21 qayta tekshiruv:** `tools/vendor/` repoda yo'q, `127.0.0.1:8991` hech qanday servis emas.
> Quyidagi eski yozuvlar faqat niyat/credit saqlash uchun qoldirilgan; hech biri "mavjud" deb da'vo qilinmaydi.
> `tools.lock.json` litsenziya va kredit ma'lumotlari saqlanadi. Haqiqatan ishlatiladigan paketlar
> `backend/requirements.txt` va `frontend/package.json` da qayd etilgan.

Ushbu hujjat Conduit studiyasi ichiga olingan tashqi ochiq kodli asboblar, MCP serverlar,
kutubxonalar va ularning mualliflik litsenziyalari to'g'risidagi rasmiy reyestrdir.

> **Holat izohi (2026-11-12 tekshiruvi).** Quyidagi `tools/vendor/` yozuvlari Conduit
> repozitoriyasida **mavjud emas** — `tools/vendor/` papkasi repoda umuman yo'q.
> Har bir yozuvning haqiqiy holati "Holat" ustunida ko'rsatilgan. Bu reyestr niyatni
> (qaysi asbob qayerdan olinishi kerakligini) qayd etadi, mavjudlikni da'vo qilmaydi.

## Repozitoriya ichida haqiqatan mavjud

| Asbob | Manba | Litsenziya | Fayllar | Holat |
|---|---|---|---|---|
| **Conduit Studio** (asosiy kod) | ushbu repo | belgilanmagan | `backend/`, `frontend/`, `subagents/` | Mavjud |
| **HDRI** `studio_small_03_1k.hdr` | Poly Haven — https://polyhaven.com/a/studio_small_03 | CC0 | `backend/assets/hdri/studio_small_03_1k.hdr` (1 686 299 B, sha256 `30933d55e45f0795daf49f3cbefbe0e5ebcb821ee04fb0a2818c02ffc3938817`) | Mavjud (92.1, 3D studiya yorug'ligi) |
| **Shriftlar** (7 oila, WOFF2) | Google Fonts — https://fonts.google.com (manba: https://github.com/google/fonts) | SIL OFL 1.1 (`*.OFL.txt` har bir fayl yonida) | `backend/assets/fonts/*.woff2` (jami 266 132 B, latin subset, variable 400–700) | Mavjud (92.7, saytlarning mahalliy tipografiyasi) |

Shrift fayllari (92.7):

| Fayl | Hajm | sha256 |
|---|---|---|
| `bricolage-grotesque.woff2` | 41 248 B | `183c5d98c55eca732194a0ed8ffa9c41621d573e6ffc95a0117953c9f981ced4` |
| `inter.woff2` | 48 368 B | `7607354f1c7c3affaa83d5efbc70b35528d5f4a9d2976f5537c21a5ffc9caa90` |
| `outfit.woff2` | 32 292 B | `6c18d579fd87c3776be068b762cbc83fde3acb543d49eabd3ade842eb987e887` |
| `playfair-display.woff2` | 38 404 B | `e0c764a8e9e1cce92163c55bac4b2ad6cd4cf8c696ce2289ab5c41565e65b7e2` |
| `plus-jakarta-sans.woff2` | 27 348 B | `153fc85b70298beeb1d61a5f723331649e7f23bb77302a66e61cb3e2fbdb5e79` |
| `sora.woff2` | 25 284 B | `811e11966d29f3a01fcb19b087b61ac067d380665a55aebb7fcdf2cda95e4a93` |
| `space-grotesk.woff2` | 22 288 B | `0640890476fc1198ab4de571fb658de443c4d85b66466ec09534a8737ab1ce9d` |

Conduit ichida ishlatiladigan tashqi **Python/Node paketlar** alohida fayllarda qayd etiladi:
`backend/requirements.txt` (FastAPI, uvicorn, pydantic, psutil, pillow, httpx) va
`frontend/package.json` (Next.js, React, Tailwind, GSAP, xterm, zustand). Ularning litsenziyalari
o'z paketlarida (npm/PyPI) saqlanadi; kod repozitoriyga ko'chirilmagan.

## `tools/` katalogi (repozitoriyada mavjud)

`tools/` ichida vendor kod emas, faqat **Conduit'ning o'z adapterlari** bor:

| Fayl | Vazifasi |
|---|---|
| `tools/adapters/blender_script_runner_adapter.py` | Blender skript yurgizish adapteri |
| `tools/adapters/gpl_restricted_tool_adapter.py` | GPL-cheklangan asbob adapteri |
| `tools/adapters/resolve_timeline_automator_adapter.py` | DaVinci Resolve timeline adapteri |
| `tools/registry.json` | Asboblar reyestri |
| `tools/candidates.json` | Nomzod asboblar ro'yxati |

## `tools.lock.json` dagi yozuvlar — haqiqiy holat

| Yozuv | E'lon qilingan manba | Haqiqiy holat |
|---|---|---|
| `resolve_cli_automator` | `github.com/post-tools/resolve-tools` (MIT) | ❌ **Repoda yo'q.** `tools/vendor/resolve_cli_automator/` papkasi mavjud emas. Repozitoriyadan tashqarida (`~/.gemini/antigravity/scratch/conduit/tools/vendor/`) faqat `LICENSE` va `conduit_tool.json` stub bor — bajariluvchi kod yo'q. |
| `blender_studio_assets` | `http://127.0.0.1:8991/heavy/asset_pack.bin` (MIT, 1.25 GB) | ❌ **Mavjud emas.** Manba URL — localhost manzil, u hech qanday servis emas (ulanish rad etiladi). Papka bo'sh, 1.25 GB fayl yo'q. `sha256` hech qachon haqiqiy faylga mos kelmagan. |

### Nima uchun bu yozuvlar noto'g'ri

1. **`installed_path` repozitoriyadan tashqariga ishora qiladi.** Conduit ko'chirilganda
   (masalan boshqa kompyuterga klonlanganda) bu yo'llar mavjud bo'lmaydi. Vendor kod
   repozitoriya ichida (`tools/vendor/`) turishi kerak.
2. **`127.0.0.1:8991` manba emas.** Litsenziya va kredit saqlanishi uchun manba haqiqiy,
   ochiq, tekshiriladigan URL bo'lishi shart.
3. **`sha256` tasdiqlanmagan.** Hash mavjud bo'lmagan fayl uchun yozilgan, ya'ni
   yaxlitlik tekshiruvi o'tkazilmagan.

### Qachon to'g'rilanadi

Vendor asbob haqiqatan olinganda:
1. Kod `tools/vendor/<asbob>/` ichiga, asl `LICENSE` fayli bilan qo'yiladi.
2. `tools.lock.json` dagi `url` haqiqiy ochiq manbaga, `sha256` esa real fayl hashiga almashtiriladi.
3. Shu jadvalga aniq commit/versiya va olingan sana yoziladi.

Shu paytgacha `tools.lock.json` dagi yuqoridagi ikki yozuvni **tasdiqlangan deb hisoblash mumkin emas**.
