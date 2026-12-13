# RESUME — keyingi sessiya uchun bitta kirish nuqtasi

Yangi chatni **shu papkada** oching va shunchaki:

```
python resume.py
```

Keyin chiqqan matnni chatga yuboring (yoki `davom et` deb yozing).

## Holat (2026-12-13)

- Repo: `C:\Users\Kapitan\Documents\Проект по умолчанию\conduit`
- HEAD: `5b3d776`, daraxt toza, `main == origin/main`
- Testlar: **788 passed, 1 skipped** (270.54s)
- CI: run `49087763026` — 6/6 job success
- Deep-plan plagin: `C:\Users\Kapitan\.config\opencode\skills\deep-plan` HEAD `9fefb75`

## Keyingi ish tartibi (`docs/APP_COMPLETENESS.md`)

1. **Windows `.exe`** — `pyinstaller "Conduit Studio.spec"` (dist/ yo'q; frontend static export yoki exe ichida serve).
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
