# Lokal AI 3D: Meshy'siz matn/rasm -> GLB

Maqsad: tashqi SaaS (Meshy, Tripo, Rodin) API'sisiz, **o'z mashinada** matn yoki rasmdan
3D model yasash va uni Conduit studio ichidan chaqirish. Bu hujjat aniq o'rnatish va
integratsiya shartnomasini beradi; kod `backend/ai3d/` da (`generate.py` wrapper,
`wsl_bridge.py`, `mesh_qc.py`, `postprocess.py`, `remote.py`).

## 1. Halol chegara (avval buni o'qing)

- **GPU shart.** Ochiq text/image-to-3D modellari NVIDIA GPU talab qiladi: amalda
  **>= 12 GB VRAM** (TripoSR/Stable Fast 3D sinfidagi yengillari), sifatli natija uchun
  **24 GB** (TRELLIS, Hunyuan3D-2). GPU yo'q bo'lsa bu yo'l ishlamaydi — zaxira sifatida
  Conduit'ning mavjud parametrik generatori (`model_create`: cube/chair/table/lamp/cup/vase/robot)
  qoladi.
- **Alohida Python muhiti.** Conduit Python **3.14** da ishlaydi; AI 3D modellari odatda
  **3.10/3.11** va o'z CUDA to'plamini talab qiladi. Shuning uchun ular alohida venv'da
  turadi va Conduit ular bilan **subprocess + fayl almashish** orqali gaplashadi (import emas).
- **Litsenziya.** Har model vaznining litsenziyasini o'zingiz tekshiring (ko'pchiligi
  MIT/Apache, ayrimlari faqat tadqiqot uchun). Bu hujjat litsenziya kafolati bermaydi.
- **Versiyalar tekshirilmagan.** Quyida paket nomlari va umumiy tartib berilgan; aniq
  versiyalarni o'rnatish paytida rasmiy repo README'sidan oling (2026-12 holatiga
  o'zgargan bo'lishi mumkin).

## 2. Uch yo'l: qaysi birini tanlash

| Yo'l | Kirish | GPU | Vaqt (taxminiy) | Sifat | Qachon |
|---|---|---|---|---|---|
| **A. TripoSR** | 1 rasm | 8-12 GB | 1-3 s | o'rta (siluet yaxshi, detall kam) | tez prototip |
| **B. Stable Fast 3D** | 1 rasm | 12 GB | ~1-2 s | o'rtadan yaxshi | mahsulot kartochkalari |
| **C. TRELLIS / Hunyuan3D-2** | matn yoki rasm | 16-24 GB | 1-5 daq | yuqori, PBR/tekstura | "studio darajasi" |

Tavsiya: **A yoki B** bilan boshlang (pipeline ishlashini ko'rish uchun), keyin **C** ga o'ting.
Matn -> 3D uchun faqat **C** variantlari real (A/B faqat rasm oladi; matnni avval rasmga
aylantirish kerak — masalan, rasm generatori yoki mavjud `inst_image`).

## 3. O'rnatish (GPU mashinada)

```bash
# 1) Alohida muhit (Conduit muhitiga TEGMAYDI)
python3.10 -m venv ~/ai3d-venv
source ~/ai3d-venv/bin/activate
pip install --upgrade pip

# 2) CUDA bilan torch (versiya CUDA 12.x uchun; rasmiy jadvaldan tekshiring)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# 3) Model repolarini alohida papkaga klonlash
mkdir -p ~/ai3d && cd ~/ai3d
git clone https://github.com/VAST-AI-Research/TripoSR.git
git clone https://github.com/Stability-AI/stable-fast-3d.git
# TRELLIS / Hunyuan3D-2: rasmiy repo ko'rsatmalari bo'yicha

# 4) Har repo o'z README'sidagi requirements bilan o'rnatiladi
```

Vaznlarni odatda birinchi ishga tushirishda avtomatik yuklaydi yoki repo ko'rsatgan
joyga qo'lda qo'yiladi. Disk: **20-40 GB** bo'sh joy kerak.

Birinchi tekshiruv (TripoSR misolida, rasmiy repo buyrug'i bilan):

```bash
cd ~/ai3d/TripoSR
python run.py example_data/chair.png --output-dir out/
# out/mesh.glb paydo bo'lishi kerak
```

## 4. Conduit bilan ulash shartnomasi

Conduit AI 3D'ni **import qilmaydi**. Integratsiya quyidagi qat'iy shartnoma bo'yicha:

1. **Wrapper skript** (Conduit ichida, `backend/ai3d/generate.py`):
   - kirish: `--backend triposr|sf3d|trellis`, `--image <png> | --prompt <matn>`, `--out <glb>`
   - chiqish: bitta JSON (stdout): `{"success": true, "path": "...", "vertices": N, "triangles": N, "backend": "..."}`;
     xato bo'lsa `{"success": false, "error": "..."}`
   - ishni **ai3d venv python'iga** subprocess bilan uzatadi (`AI3D_PYTHON` env).
2. **Conduit tomoni:** `backend/tools.py` da `model_create` provayder zanjiri:
   `ai3d` (agar `AI3D_BACKEND` berilgan va wrapper ishlasa) -> `model_gen` (parametrik zaxira).
   Ya'ni GPU yo'q mashinada xatti-harakat o'zgarmaydi.
3. **Vaqt chegarasi:** generatsiya 300 s dan oshsa jarayon o'ldiriladi (Conduit timeout uslubi).
4. **Dalil:** natija GLB `inspect_model_file` bilan tekshiriladi (triangles > 0) va studio
   `SitesView`/model ko'rinishida ishlatiladi.

Env o'zgaruvchilari:

| Nom | Ma'nosi |
|---|---|
| `AI3D_BACKEND` | `triposr` / `sf3d` / `trellis`; bo'sh bo'lsa AI 3D o'chirilgan |
| `AI3D_PYTHON` | ai3d venv python yo'li (masalan `~/ai3d-venv/bin/python`) |
| `AI3D_HOME` | modellar joylashgan papka (default `~/ai3d`) |
| `AI3D_TIMEOUT` | sekundlarda chegara (default 300) |

## 5. Sifatni oshirish amallari (arzon va samarali)

1. **Kirish rasmini tozalang:** markazda bitta obyekt, tekis fon, 1024x1024 — natija sezilarli yaxshilanadi.
2. **Ko'p ko'rinish:** InstantMesh/TRELLIS'da 4 tomonlama render bering (old/orqa/yon) — orqa tomon buzilmaydi.
3. **Remesh + decimate:** 50k+ trekulyajni 10-20k ga tushiring (web uchun), keyin normal map bake.
4. **PBR bake:** albedo + roughness + normal alohida; GLB ichida `KHR_materials_*` bilan.
5. **Determinizm:** seed qat'iy belgilanadi (bir brif -> bir xil model).

## 6. Tekshirish ro'yxati (qabul qilish)

- [ ] `python backend/ai3d/generate.py --backend triposr --image test.png --out /tmp/a.glb` JSON qaytaradi.
- [ ] `/tmp/a.glb` 5 MB dan katta emas va `triangles > 1000`.
- [ ] Conduit: `python tools.py model_create robot` GPU yo'q mashinada ham ishlaydi (zaxira).
- [ ] GPU mashinada `AI3D_BACKEND=triposr` bilan `model_create` haqiqiy AI model qaytaradi.
- [ ] Studio'da model ko'rinadi (viewer), sahifa toshmaydi, konsol xatosiz.

## 7. Xarajat va vaqt (taxminiy)

| Bosqich | Vaqt | Izoh |
|---|---|---|
| Venv + torch + repo | 40-90 daq | internet tezligiga bog'liq |
| Vazn yuklash | 10-30 daq | 2-15 GB |
| Wrapper + Conduit ulash | 1-2 soat | shartnoma yuqorida |
| Sifat sozlash | 2-4 soat | ko'p ko'rinish, remesh, bake |

## 8. Nima qilinmaydi (halol)

- GPU'siz "Meshy sifati" bo'lmaydi — faqat parametrik geometriya.
- Matn -> 3D ni bitta kichik model bilan yuqori sifatda qilish real emas; TRELLIS/Hunyuan sinfi kerak.
- Tashqi API (Meshy) bilan solishtirganda: bizda nazorat va litsenziya mustaqilligi bor,
  lekin ularning infratuzilmasi va postprocessing'i yo'q.


## 9. GPU hisobiga ishlash (ijara GPU, remote rejim)

Lokal GPU bo'lmasa ham AI 3D ishlatish mumkin: hisoblash **ijaraga olingan GPU
serverida** bajariladi, Conduit esa faqat vazifa yuboradi va GLB ni oladi.
Bu PC'da GPU talab qilinmaydi (sinov soxta server bilan o'tkaziladi).

### 9.1 Env o'zgaruvchilari

| Nom | Ma'nosi |
|---|---|
| `AI3D_BACKEND` | `remote` — Conduit provayder zanjirini remote rejimga o'tkazadi |
| `AI3D_REMOTE_URL` | GPU ishchisi bazaviy manzili (masalan `https://gpu.example.com`) |
| `AI3D_REMOTE_TOKEN` | Bearer token (ixtiyoriy, lekin ochiq internetda majburiy) |
| `AI3D_REMOTE_BACKEND` | GPU'dagi model: `trellis` (default), `triposr`, `sf3d` |
| `AI3D_GPU_RATE_USD_PER_MIN` | 1 daqiqa GPU narxi, default `0.35` |
| `AI3D_REMOTE_TIMEOUT` | umumiy kutish, default `900` s |
| `AI3D_REMOTE_POLL` | holat so'rovi oralig'i, default `3.0` s |

### 9.2 Server kontrakti (siz yozadigan ishchi)

```
POST /jobs
  body: {"backend": "trellis", "prompt": "...", "image_b64": "..." (ixtiyoriy)}
  resp: {"id": "job-123"}

GET /jobs/job-123
  resp: {"status": "queued|running|done|failed", "url": "/files/job-123.glb", "error": "..." }

GET /files/job-123.glb   -> GLB (birinchi 4 bayt "glTF")
```

Conduit GLB ni yuklab oladi, `glTF` sarlavhasini tekshiradi va natijaga
`gpu_minutes` hamda `cost_usd` ni qo'shadi:

```
gpu_minutes = (tugagan vaqt - boshlangan vaqt) / 60
cost_usd    = gpu_minutes * AI3D_GPU_RATE_USD_PER_MIN
```

Ishchi tomonida navbat, GPU ajratish va konteyner tozalash sizning
mas'uliyatingizda (RunPod/Vast/Lambda kabi provayderlarning o'z API'lari bor).

### 9.3 Xavfsizlik

- `AI3D_REMOTE_TOKEN` ni `.env`da saqlang, repoga qo'shmang.
- Ishchi faqat GLB qaytaradi; Conduit uni **ishonchsiz fayl** deb tekshiradi
  (`glTF` sarlavhasi, hajm chegarasi) va hech qachon bajarib yubormaydi.
- Ochiq endpointda rate-limit va imzo (HMAC) qo'shing — aks holda GPU hisobi
  begona odamga ketadi.

### 9.4 Narx nazorati

`cost_usd` natija bilan qaytadi; Conduit byudjet chegarasi (`resource_settings`)
bilan birga ishlatilsa, qimmat joblar to'xtatiladi. Taxminiy narxlar:

| Model | Daqiqa | Taxminiy $ |
|---|---|---|
| TripoSR (1 rasm) | 0.1-0.3 | 0.03-0.10 |
| Stable Fast 3D | 0.2-0.5 | 0.07-0.18 |
| TRELLIS / Hunyuan3D-2 | 1-5 | 0.35-1.75 |

### 9.5 Halol cheklov

Bu PC'da GPU yo'q — real ijara serveri bilan jonli sinov **o'tkazilmagan**.
Tekshirilgan narsa: kontrakt (soxta HTTP ishchi), narx formulasi va xato
holatlari (`backend/tests/test_ai3d_remote.py`, 4 test). Real provayderda
birinchi ishga tushirishda endpoint va token to'g'riligini o'zingiz tasdiqlaysiz.

## Holatni tekshirish (GPU'siz ham)

3D AI yoqilgan-yo'qligini kod yozmasdan ko'rish:

    python backend/ai3d/generate.py --status

Chiqish (o'lchangan, bu mashinada, 2026-12-16):

    {"backend": "wsl", "any_present": true,
     "backends": {"triposr": {"present": true, "via": "wsl"}, "sf3d": {"present": false}, "trellis": {"present": false}},
     "wsl": {"wsl_exe": "C:\\Windows\\system32\\wsl.EXE", "script_present": true, "python_present": true,
             "gpu": "GPU 0: NVIDIA GeForce GTX 1080 Ti (UUID: ...)"}}

    any_present=false -> lokal AI 3D o'rnatilmagan; `model_create` parametrik modelga tushadi.
    `--no-probe` (yoki `AI3D_STATUS_PROBE=0`) WSL'ga subprocess ochmaydi — tez, faqat konfiguratsiya.
    Masofaviy GPU rejimi uchun: `AI3D_REMOTE_URL` (va kerak bo'lsa `AI3D_REMOTE_TOKEN`).

`python -c "import sys; sys.path.insert(0,'backend/ai3d'); import remote; print(remote.status())"`
`AI3D_REMOTE_URL` sozlanmaganini va narx/timeout qiymatlarini ko'rsatadi.

## 10. WSL2 + TripoSR: Windows'da GPU yo'li (o'lchangan, 2026-12-16)

Windows'da MSVC/CUDA kompilyatori yo'q, shuning uchun TripoSR **WSL2 ichida** ishlatiladi:
Conduit Windows Python'da qoladi, `wsl.exe` orqali Linux venvga buyruq yuboradi va GLB ni
qaytarib oladi (`backend/ai3d/wsl_bridge.py`).

### 10.1 Nima o'rnatilgan (bu mashinada)

| Narsa | Qiymat |
|---|---|
| Distro | WSL2 Ubuntu, Python 3.11.18 (`uv` bilan) |
| Venv | `~/ai3d-venv` — torch **2.1.2+cu121** (`cuda.is_available() == True`) |
| Model | `~/ai3d/TripoSR` (`run.py`), vaznlar HF keshida (~1.6 GB) |
| GPU | NVIDIA GeForce GTX 1080 Ti, 11 GB (WSL ichida `nvidia-smi` ko'rinadi) |
| Qo'shimcha | `trimesh 4.0.5`, `PyMCubes`, `rembg`, `fast_simplification`, `scipy` |
| CUDA kompilyatorisiz | `torchmcubes` o'rniga shim (`PyMCubes` -> torch tensorlar) |

### 10.2 Ishlatish

```bash
# 1 rasm -> 1 GLB (GPU, o'lchandi: 61.06s, 84 160 uchburchak, 1 684 192 B)
python backend/ai3d/generate.py --backend wsl --image C:/rasm/chair.png --out chair.glb

# Conduit tool zanjiri orqali (AI chiqishi mesh_qc.validate dan o'tadi)
AI3D_BACKEND=wsl AI3D_IMAGE=C:/rasm/chair.png python tools.py model_create chair

# Ixtiyoriy GPU regressiya testi (oddiy to'plamda skip)
AI3D_GPU_TEST=1 AI3D_GPU_IMAGE=C:/rasm/chair.png pytest backend/tests/test_ai3d_wsl_gpu.py -q
```

Env o'zgaruvchilari:

| Nom | Ma'nosi |
|---|---|
| `AI3D_BACKEND=wsl` | Conduit provayder zanjirini WSL ko'prigiga o'zgartiradi |
| `AI3D_WSL_DISTRO` | WSL distro nomi (default: birinchi running distro) |
| `AI3D_WSL_PYTHON` | WSL ichidagi python (default `~/ai3d-venv/bin/python`) |
| `AI3D_WSL_SCRIPT` | WSL ichidagi skript (default `~/ai3d/TripoSR/run.py`) |
| `AI3D_WSL_ARGS` | qo'shimcha argumentlar (default `--model-save-format glb` — TripoSR `.obj` yozmasin) |
| `AI3D_WSL_TIMEOUT` | umumiy kutish, sekund (default 600) |
| `AI3D_WSL_BACKEND` | WSL ichidagi mantiqiy backend nomi (default `triposr`) |

### 10.3 Sifat nazorati va LOD

```bash
# Conduit muhitida (torch/trimesh kerak emas): sarlavha, chunklar, bbox, material
python -c "import sys; sys.path.insert(0,'backend'); from ai3d import mesh_qc; print(mesh_qc.validate('chair.glb'))"
```

`mesh_qc.validate()` rad etadi: 200 dan kam uchburchak, 0 vertex, NaN/Inf bbox, nol o'lchamli
geometriya, 80 MB dan katta fayl, uzilgan GLB. `tools.tool_create_model` yaroqsiz AI chiqishini
logga yozib, parametrik modelga qaytadi.

LOD va material (AI venvda, trimesh bor — o'lchandi: 2.7s):

```bash
wsl -- ~/ai3d-venv/bin/python backend/ai3d/postprocess.py --in chair.glb --out clean.glb \
    --lod 0.5 --lod-out chair.half.glb --lod 0.2 --lod-out chair.low.glb
# 0.5 -> 42 080 uchburchak (842 572 B), 0.2 -> 16 830 (337 568 B); material="vertex", watertight=true
```

### 10.4 Saytga embed

`write_site(..., model_path=chair.glb)` (yoki `three_variant == "model"` bo'lganda kutubxonadagi
eng yangi GLB) modelni `assets/models/<nom>.glb` ga nusxalaydi, `data-model` atributini yozadi va
`site.json` ga `model` qo'shadi — statik sayt `/api/models` tokenisiz ham modelni ko'rsatadi
(o'lchandi: statik server 200, `glTF` magic).

### 10.5 Halol cheklovlar

- TripoSR **faqat rasm** oladi (`--prompt` ishlatilmaydi); matn -> 3D uchun TRELLIS sinfi kerak.
- Birinchi ishga tushirish ~12s model yuklash bilan o'tadi; keyingi qadamlar ~20s.
- Sifat: siluet yaxshi, mayda detallar yo'q — 84k uchburchakli xom chiqish; sayt uchun LOD 0.2 ishlatiladi.
- WSL distro o'chirilgan bo'lsa birinchi `wsl.exe` chaqiruvi sekinroq bo'ladi.
