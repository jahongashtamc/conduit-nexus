# RESUME — keyingi sessiya uchun bitta kirish nuqtasi

Yangi chatni **shu papkada** oching va shunchaki:

```
python resume.py
```

Keyin chiqqan matnni chatga yuboring (yoki `davom et` deb yozing).

## Holat (2026-12-21)

- Repo: `C:\Users\Kapitan\Documents\Проект по умолчанию\conduit`
- HEAD: `8cd0b61`, daraxt toza (faqat 3 ta untracked qoldiq), `main == origin/main`
- Testlar: **1248 passed, 3 skipped** (434.38s, 95); 95-bo'lim: `test_accept_first_run.py` 12 passed
- CI: run `50652686419` (push `8cd0b61`) — 6/6 success; undan oldin 95 `50533781395` success
- Dist: `dist/Conduit Studio/Conduit Studio.exe` — BUILD_INFO git `186ffff`, 2026-12-20T00:42:57+0500, 528.5 MB
- 1-band qabul: lokal poligon `python scripts/accept_first_run.py` → `ok:true`, 37.9s (2026-12-20, task_207eba59 `inst_image` PASS); VM sinovi — `docs/WINDOWS_VM_QABUL.md`
- Deep-plan plagin: `C:\Users\Kapitan\AppData\Local\hermes\skills\claude-code-imports\deep-plan\scripts\gate.py` (nusxa: `C:\Users\Kapitan\.config\opencode\skills\deep-plan`)

## Keyingi ish tartibi (`docs/APP_COMPLETENESS.md`)

1. **Windows `.exe`** — 1.1-1.3 bajarildi (qurish, supervisor, birinchi ishga tushirish, port-band); 1.4 VM sinovi ochiq (`docs/WINDOWS_VM_QABUL.md`).
2. Video yuklash tugmasi -> `workspaces/_inputs/` + promptga yo'l.
3. Operator: LLM planner + "Operator" bo'limi.
4. Statik saytda 3D model embed (401 fallback).
5. Onboarding (engine/token/birinchi vazifa).
6. Studio'da logo yuklash (`POST /api/sites/{slug}/logo`).
7. README/release.

## Bajarish qoidalari

- Avval `.deep-plan/REJA.md` va `.deep-plan/PROGRESS.md` ni o'qing.
- Har qadam: kod -> test -> `gate.py scan`/`verify --json` -> commit -> push -> CI.
- "Tayyor" faqat `{"ok": true}` va CI yashil bo'lganda.
