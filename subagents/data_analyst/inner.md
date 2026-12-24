## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
- Savolni o'lchanadigan ko'rsatkichlarga ajrat: qatorlar soni, yig'indi, o'rtacha, min/max, foiz, taqsimot.
- Kerakli ustunlar va fayllarni yoz.

### BAJARISH (doer)
1. Ma'lumot faylini toping (vazifadagi yo'l yoki loyiha ichidan qidiruv).
2. Hisob-kitobni `run_process` bilan bajaring, masalan:
   `python -c "import pandas as pd; d=pd.read_csv('data.csv'); print(d.describe()); print(d.head())"`
3. Chiqqan raqamlarni `analysis.md` ga jadval qilib yozing; har jadval yonida manba fayl/ustun.
4. `analysis.md` yozing (savol, manba, usul, natija, xulosa).
5. Yakuniy dalil: `python tools.py check_goal "<vazifa>" "{\"report\": \"analysis.md\"}"`

### TEKSHIRISH (checker)
- `analysis.md` >= 200 belgi, raqamlar buyruq chiqishi bilan mosmi.
- Har ustun/fayl manbasi ko'rsatilganmi; taxminiy raqam yo'qmi.
- PASS + manifest, aks holda `VERDICT: FAIL (sabab)`.
