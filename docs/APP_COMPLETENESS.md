# Ilovani to'liq holatga keltirish: qabul ro'yxati

Maqsad: "studio" — ishlaydigan mahsulot, demo emas. Har band o'lchanadigan mezon bilan.

## 1. Tarqatish (eng katta bo'shliq)
- [x] `Conduit Studio.spec` asosida PyInstaller bilan `dist/Conduit Studio/Conduit Studio.exe` qurish. — 93/94b: build 120.7s, BUILD_INFO git `186ffff`, dist 528.5 MB.
- [x] Exe ichida backend + frontend statik build + `serve.py` supervisor bo'lishi. — 94b: `serve.py` (917 q) exe kirish nuqtasi; `--check` `backend:true, frontend:true, proxy:true` 11.0s.
- [x] Birinchi ishga tushirish: token yaratish, `config/` papkasi, port bandligini tekshirish. — 95.2: `scripts/accept_first_run.py` toza profil (token_created:true) + port-band guardlari (backend/frontend blocked xatolari, begona jarayon `--stop` dan omon).
- [ ] Toza Windows VM'da o'rnatib ko'rish (setup → ishga tushirish → vazifa bajarish). — qo'llanma: `docs/WINDOWS_VM_QABUL.md` (lokal poligon 95.2/95.3 bilan qoplangan, VM sinovi Operator tomonidan).
- Mezon: exe ochiladi, :8000 va :3000 ko'tariladi, bitta vazifa PASS bo'ladi. — lokal: `accept_first_run.py` `ok:true` 37.9s (task_207eba59 `inst_image` PASS); VM: 1.4.

## 2. Video yuklash (83 qoldig'i)
- [ ] `SitesView`/`Workspace`da "Video yuklash" tugmasi → `workspaces/_inputs/`.
- [ ] Yuklangan fayl yo'li vazifa promptiga avtomatik qo'shiladi.
- Mezon: yuklangan klip bilan `editor` vazifasi PASS.

## 3. Operator (85 qoldig'i)
- [ ] `operator_agent.run` ga LLM planner ulash (screenshot → JSON amal).
- [ ] UI: "Operator" bo'limi — maqsad yozish, "Boshlash/To'xtatish", qadam jurnali.
- Mezon: "Saytlar bo'limiga o'tib yangi sayt yarat" maqsadi bilan 10 qadamda bajariladi.

## 4. Sayt modeli (58.7 qoldig'i)
- [ ] Statik sayt uchun modelni build vaqtida `assets/models/` ga embed qilish.
- Mezon: publish qilingan saytda 3D model ko'rinadi (401 fallback yo'q).

## 5. Birinchi ishga tushirish (onboarding)
- [ ] Agent/engine tanlash, token holati, "Birinchi vazifa" tugmasi.
- [ ] Xato bo'lsa aniq sabab (engine yo'q, token yo'q, port band).
- Mezon: yangi foydalanuvchi 2 daqiqada birinchi PASS vazifani oladi.

## 6. Sifat darvozasi
- [x] `pytest` 786+ yashil, `tsc` 0, lint toza, build OK, CI 6/6. — 94b: 1236 passed/3 skipped (420.48s); CI 50532836939 6/6; 95: yangi testlar bilan qayta o'lchangan.
- [x] `gate.py verify --json` → `{"ok": true}`.
- Mezon: har release oldidan shu 4 tekshiruv.

## 7. Hujjat
- [x] README: o'rnatish, ishlatish, cheklovlar (GPU, LLM kvota, statik sayt). — README.md: Quickstart, O'rnatish, cheklovlar.
- [x] `docs/AI_3D_LOKAL.md`, `docs/SESSION_DIAGNOSIS.md` allaqachon bor.

## Tartib
1 → 2 → 3 → 4 → 5 → 6 → 7. Birinchi ko'rinadigan natija: **exe** (1-band), chunki "ilova" so'zi shuni talab qiladi.
