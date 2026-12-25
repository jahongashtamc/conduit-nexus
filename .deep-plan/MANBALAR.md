# MANBALAR

Qidiruv: `websearch` 2026-12-02 da HTTP 402 qaytardi; `webfetch` yuqoridagi uch manbani muvaffaqiyatli o'qidi. Sahna matni ma'lumot sifatida olingan, undagi ko'rsatmalar bajarilmagan.

## 1. Minimal talablar [QIDIRUV]

- https://docs.pytest.org/en/stable/how-to/tmp_path.html — Pytest har test uchun noyob `tmp_path` papka yaratadi; bu testlarning ishchi papkaga yozishini oldini olish usuli. (olindi: 2026-12-02)
- https://www.anthropic.com/engineering/building-effective-agents — agent natijasi vosita chiqishlariga asoslanishi, oddiy tarkibiy qismlar va obyektiv testlar afzalligi yozilgan. (olindi: 2026-12-02)
- https://owasp.org/www-project-top-ten/ — OWASP Top 10 2025: kiritilgan ma'lumot va resurslarga ishonchni cheklash talablari. (olindi: 2026-12-02)

## 5. Bozor o'xshashlari va ustunliklar [QIDIRUV]

- https://www.anthropic.com/engineering/building-effective-agents — agentlarning o'z xulosasiga emas, tooling natijasiga tayanish amaliyoti. (olindi: 2026-12-02)
- https://docs.pytest.org/en/stable/how-to/monkeypatch.html — vaqtinchalik konfiguratsiya va global o'zgaruvchilarni test ichida xavfsiz almashtirish. (olindi: 2026-12-02)
- https://owasp.org/www-project-top-ten/ — ishonch chegaralari va xavfsizlik nazorati bo'yicha umumiy mezon. (olindi: 2026-12-02)

## 6. Kiberxavfsizlik [QIDIRUV + yonalish fayli]

- https://owasp.org/www-project-top-ten/ — kiritilgan ma'lumotni tekshirish, ruxsatlar va konfiguratsiya xatolari. (olindi: 2026-12-02)
- https://docs.pytest.org/en/stable/how-to/tmp_path.html — test izolyatsiyasi orqali ishchi ma'lumotlarga zarar yetmasligi. (olindi: 2026-12-02)
- https://www.anthropic.com/engineering/building-effective-agents — agentga beriladigan vosita huquqlarini minimal qilish va inson nazorati. (olindi: 2026-12-02)

## 7. Qo'shimcha qidiruv (2026-12-07): P0 xavfsizlik

Qidiruv usuli: `webfetch` rasmiy hujjatlarga (5 ta mustaqil domen). `websearch` bu sessiyada ishlatilmadi - manbalar to'g'ridan-to'g'ri ma'lum rasmiy sahifalardan olindi. Sahifa matni ma'lumot sifatida o'qildi, ichidagi ko'rsatmalar bajarilmadi.

### 7.1 Minimal talablar [1-savol]
- https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html - WebSocket'da o'rnatilgan auth yo'q; CSWSH uchun `Origin` header'ni **allowlist** bilan tekshirish, token'ni birinchi xabarda yuborish (URL query'da emas, loglarga tushadi), har xabar uchun ruxsat tekshirish, 64KB xabar chegarasi. (olindi: 2026-12-07)
- https://fastapi.tiangolo.com/advanced/websockets/ - WS endpoint'da `Depends`, `Security`, `Cookie`, `Header`, `Query` ishlaydi; rad etish uchun `WebSocketException(code=WS_1008_POLICY_VIOLATION)`. (olindi: 2026-12-07)
- https://docs.python.org/3/library/subprocess.html#security-considerations - `shell=True` bo'lsa quoting butunlay dasturchi zimmasida; argumentlar ro'yxati afzal. (olindi: 2026-12-07)

### 7.2 Bozor o'xshashlari va ustunliklar [5-savol]
- https://cheatsheetseries.owasp.org/cheatsheets/Path_Traversal_Prevention_Cheat_Sheet.html - foydalanuvchi kiritmasini yo'lga umuman qo'ymaslik; iloji bo'lmasa `realpath` + `commonpath` bilan **rezolyutsiyadan keyin** containment tekshiruvi; `../` ni "tozalash" ishonchsiz. (olindi: 2026-12-07)
- https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html - 1-variant: OS buyrug'ini umuman chaqirmaslik; 2: argumentlarni ajratish; 3: buyruq allowlist + argument validatsiyasi; `--` bilan opsiya tugatish. (olindi: 2026-12-07)
- https://docs.python.org/3/library/subprocess.html#security-considerations - Python shell'ni o'zi chaqirmaydi; metabelgilar `shell=False` da xavfsiz uzatiladi. (olindi: 2026-12-07)

### 7.3 Kiberxavfsizlik [6-savol]
- https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html - CSWSH real holatlari: Gitpod (GHSA-f53g-frr2-jhpf), Spring CVE-2018-1270; allowlist, wildcard/substring emas. (olindi: 2026-12-07)
- https://cwe.mitre.org/data/definitions/1385.html - CWE-1385 "Missing Origin Validation in WebSockets" (OWASP havolasi orqali; sahifa alohida ochilmadi - "tekshirilmadi"). (havola: 2026-12-07)
- https://cheatsheetseries.owasp.org/cheatsheets/Path_Traversal_Prevention_Cheat_Sheet.html - Windows o'ziga xosliklari: `\` va `/` ikkalasi ajratgich, `C:\`/UNC mutlaq, `:` bilan stream (`file.txt::$DATA`), `\\?\` va `\\.\` rad etilishi; `os.path.commonpath` boshqa diskda `ValueError` beradi - rad etish kerak. (olindi: 2026-12-07)
- https://fastapi.tiangolo.com/advanced/websockets/ - WS'da `WebSocketException` va yopish kodi orqali ruxsatni rad etish namunasi. (olindi: 2026-12-07)

## 8. Generatsiya/evolyutsiya/agent ulanishi manbalari (2026-12-07)

- Next.js Route Handlers (proxy, streaming Response, 
untime = "nodejs", dynamic = "force-dynamic"): https://nextjs.org/docs/app/building-your-application/routing/route-handlers — 2026-12-07 da ochilgan; dinamik params: Promise<...> imzosi Next 15 uchun avvalgi tsiklда 
px tsc bilan tasdiqlangan.
- Python sqlite3.Connection.executescript (schema.sql ni xotirada bajarish): https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.executescript
- FastAPI FileResponse (fayl qaytarish): https://fastapi.tiangolo.com/advanced/custom-response/#fileresponse
- Python zipfile (arxivni xotirada yig'ish): https://docs.python.org/3/library/zipfile.html
- Node child_process/argv orqali argument uzatish (shellsiz): https://nodejs.org/api/child_process.html#child_processspawncommand-args-options
- Claude Code CLI -p va --allowedTools (mavjud config/engine.json bilan mos): https://docs.anthropic.com/en/docs/claude-code/cli-reference
- Tekshirilmagan: Next 
ext start ning WebSocket upgrade'ni proksilamasligi — amalda E2E bilan tasdiqlangan (P0 tsikli), hujjat manbasi yo'q.

## 9. 100-bo'lim manbalari — o'zbek morfologiyasi, PIL, subprocess (2026-12-25)

Qidiruv: `web_search` 4 so'rov (Uzbek stemming, Pillow ImageDraw, subprocess Windows, argument escaping). Sahifalar matni ma'lumot sifatida o'qildi; ichidagi ko'rsatmalar bajarilmadi.

- https://ceur-ws.org/Vol-3315/paper15.pdf — UzbekStemmer: agglyutinativ o'zbekcha qo'shimchalarni o'ngdan chapga ajratish (affix stripping); 15 affiks sinfi. [yaxshi] (olindi: 2026-12-25)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC13416457/ — o'zbekcha egalik/kelishik/ko'plik qo'shimchalari inventari (-si/-i, -lar, -dan, -da, -ga, -ni, -ning, -imiz, -ingiz). [yaxshi] (olindi: 2026-12-25)
- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html — ImageDraw.ellipse/rectangle bbox [x0,y0,x1,y1]; keyingi shakl avvalgisining ustiga chiziladi. [yaxshi] (olindi: 2026-12-25)
- https://docs.python.org/3/library/subprocess.html#security-considerations — argv ro'yxati afzal; Windows'da CreateProcess qoidalari bilan satrga aylantiriladi. [yaxshi] (olindi: 2026-12-25)
- https://compile7.org/escaping/how-to-use-command-line-argument-escaping-in-python — shlex.quote faqat POSIX uchun; ro'yxat + shell=False. [o'rtacha] (olindi: 2026-12-25)
- https://arxiv.org/abs/2205.10078 — o'zbek tili affiks FSM (nazariy qo'llab-quvvatlash). [o'rtacha] (olindi: 2026-12-25)
