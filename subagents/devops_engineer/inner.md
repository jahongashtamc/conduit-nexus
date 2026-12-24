## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
- Qaysi infratuzilma fayllari borligini aniqlang: `.github/workflows/*.yml`, `Dockerfile`,
  `docker-compose.yml`, `scripts/`, `deploy/`.
- Tekshiruv ro'yxati: sintaksis, versiyalar, sekretlar, portlar, keshlash, ruxsatlar.

### BAJARISH (doer)
1. Fayllarni o'qing va muhim qatorlarni `fayl:qator` bilan belgilang.
2. Xavfsiz (o'zgartirmaydigan) tekshiruvlar:
   `python -c "import yaml,glob;[yaml.safe_load(open(f)) for f in glob.glob('.github/workflows/*.yml')]"`
   yoki `docker compose config -q` (docker mavjud bo'lsa).
3. `devops_report.md`ni yozing: fayllar, muammolar, tayyor YAML/CLI parchasi, qadamlar.
4. Yakuniy dalil: `python tools.py check_goal "<vazifa>" "{\"report\": \"devops_report.md\"}"`

### TEKSHIRISH (checker)
- `devops_report.md` >= 200 belgi, har muammo `fayl:qator` bilanmi.
- Hech qanday deploy/o'zgartirish bajarilmagani hisobotda yozilganmi.
- PASS + manifest, aks holda `VERDICT: FAIL (sabab)`.
