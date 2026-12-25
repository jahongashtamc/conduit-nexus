# RUXSAT

## 1. ruxsat: nima -> nega -> berilmasa nima qilaman

- ruxsat: internet (web qidiruv + Openverse/Wikimedia rasmlari) -> deepsearch manbalari va tirik sayt generatsiyasi foto qatlami -> internet bo'lmasa "QIDIRUV YO'Q" deb yozaman, `CONDUIT_SITE_IMAGES=code` bilan oflayn sayt yasayman.
- ruxsat: terminal + `.venv/Scripts/python.exe -m pytest` (lokal) -> regressiya va tirik E2E -> yugurmasdan "tayyor" demayman, natijani "tekshirilmadi" deb yozaman.
- ruxsat: scratch (`$LOCALAPPDATA/hermes/cache/scratch`) ga yozish va o'chirish -> E2E sayt/rasm repo ichiga tushmasin -> aks holda pytest `tmp_path` ishlataman.
- ruxsat: `.deep-plan/*`, `.agents/PROJECT.md` ga yozish -> sikl hujjatlari -> yozmasam `gate.py verify` yopiq qoladi.
- ruxsat yo'q: deploy, paket o'rnatish, API kalit, ma'lumot o'chirish -> bu sikl bularning hech birini talab qilmaydi -> kerak bo'lsa to'xtab Operator'dan so'rayman.
