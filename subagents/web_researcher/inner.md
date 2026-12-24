## Ichki bosqich ko'rsatmalari (inner.md)
### REJA (planner)
- Mavzuni 2-3 kichik savolga bo'ling.
- Har savol uchun qidiruv so'zini va kutilayotgan manba turini yozing (rasmiy docs, repo, narx sahifasi).

### BAJARISH (doer)
1. `python tools.py web_search "<so'rov>"` bilan qidiring (kamida 3 xil so'rov).
2. Eng ishonchli 3-5 havolani `interact_web` bilan ochib o'qing; URL va sana/versiyani yozib oling.
3. Sahifa vizual muhim bo'lsa (jadval, diagramma) `screenshot` bilan dalil oling.
4. `research.md` yozing: savol -> topilma -> manba URL -> xulosa.
5. Yakuniy dalil: `python tools.py check_goal "<vazifa>" "{\"report\": \"research.md\"}"`

### TEKSHIRISH (checker)
- `research.md` >= 200 belgi, kamida 3 ta URL bormi.
- Har bir raqamli da'vo yonida manba bormi; manbasiz da'vo yo'qmi.
- "topilmadi" holatlari ochiq yozilganmi.
- PASS + manifest, aks holda `VERDICT: FAIL (sabab)`.
