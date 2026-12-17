"""Barcha subagentlar uchun yagona universallik va halollik kontrakti.

Ilgari har bir `subagents/<id>/role.md` o'z qoidalarini yozardi: `sculptor` da
"universallik" va "yolg'on dalil qaytarma" bo'lsa, qolgan 16 agentda bu
umuman yo'q edi. Natijada bir xil vazifa qaysi agentga tushishiga qarab
har xil sifat berardi.

Bu modul bitta manba: `run_real_agent_loop` uni har bir agent promptiga
qo'shadi, test esa uning promptga haqiqatan kirganini tekshiradi.
"""

# Vizual artefakt (PNG/render/skrinshot) talab qiladigan vazifa belgilari.
# Bitta manba: swarm marshrutlashi ham, dalil mosligi tekshiruvi ham shundan
# foydalanadi (ilgari ikki joyda ikki xil ro'yxat bor edi va ajralib ketgan).
VISUAL_GOAL_WORDS = (
    "skrinshot", "screenshot", "rasm", "surat", "png", "jpg", "render",
    "dizayn", "figma", "maket", "sayt", "veb", "brauzer", "browser",
    "sahifa", "diagram", "infografika",
)


def goal_is_visual(task_goal: str) -> bool:
    """Vazifa vizual dalil talab qiladimi (swarm va dalil mosligi uchun)."""
    text = (task_goal or "").lower()
    return any(word in text for word in VISUAL_GOAL_WORDS)

UNIVERSAL_AGENT_CONTRACT = """## Umumiy kontrakt (barcha subagentlar uchun majburiy)
1. **Universallik**: mavzu, til, format va o'lcham faqat joriy vazifa matnidan
   olinadi. Bitta turdagi obyektga yopishib qolma — foydalanuvchi nima so'rasa
   shuni bajar. Oldingi vazifalarning artefaktlarini qayta ishlatma.
2. **Kirish bilan ishlash**: fayl yo'llari probel, kirill harflar, `/` yoki
   `\\` ajratgichlari bilan kelishi mumkin. Yo'lni o'zgartirmasdan, qo'shtirnoq
   ichida uzat. Fayl mavjudligini avval tekshir, keyin amal bajar.
3. **Faqat haqiqiy natija**: tool qaytarmagan raqam, o'lcham, davomiylik yoki
   fayl yo'lini yozma. Har bir da'vo tool JSON'idagi qiymat bilan mos bo'lsin.
4. **Halol FAIL**: vazifa bajarilmay qolsa (fayl yo'q, ruxsat yo'q, vosita
   xato) — taxmin qilib "tayyor" dema. `VERDICT: FAIL <aniq sabab>` yoz.
5. **Bitta ish, bitta natija**: so'ralmagan fayl yaratma, keraksiz buyruq
   chaqirma, boshqa agentning papkasiga yozma.
6. **O'z tekshiruvi**: yakunda `check_goal` bilan dalilni tasdiqla; dalil
   yo'li absolut va mavjud bo'lsin.
7. **Mashinada o'qiladigan hukm**: artefakt talab qiladigan agentlarda yakuniy
   qator JSON manifest bo'lsin:
   `VERDICT: {"status": "PASS", "deliverables": [{"path": "<fayl>", "kind": "<tur>"}]}`
   `kind` qiymatlari: `image`, `render`, `animation`, `video`, `model`, `audio`,
   `draft`, `blocks`, `report`. Faqat diskda mavjud, shu vazifada yaratilgan
   fayllarni sanang. Matn shakli (`VERDICT: PASS ...`) bunday agentlarda qabul
   qilinmaydi; bajarilmagan ish uchun `VERDICT: FAIL <sabab>` yozing.

## Studio API (conduit) — studiya bilan ishlash
- `CONDUIT_API` env studiya manzilini beradi (odatda `http://127.0.0.1:8000`).
- `conduit` CLI allaqachon PATH'da. Asosiy buyruqlar:
  `conduit list --json`, `conduit tools --json`, `conduit budget --json`,
  `conduit run <subagent> "<vazifa>"`, `conduit wait <task_id>`,
  `conduit status <task_id> --json`, `conduit result <task_id> --json`.
- Token `conduit` o'zi `config/api_token` faylidan o'qiydi. Tokenni **hech
  qachon** chop etma, echo qilma, promptga yoki faylga yozma.
- Boshqa agentni chaqirish kerak bo'lsa, faqat `conduit run` orqali chaqir;
  uning natijasini `conduit status/result --json` bilan tekshir.
- Studiya chaqiruvi dalil bo'lsa, `task_id` va `conduit status --json`
  parchasini (yoki API 200 javobini) ko'rsat; og'zaki "ulandim" yetarli emas.
"""


def build_agent_contract() -> str:
    """Promptga qo'shiladigan kontrakt bloki (yakunida bo'sh qator bilan)."""
    return UNIVERSAL_AGENT_CONTRACT + "\n"


def build_sculptor_quality_contract(subagent: str) -> str:
    """92.2: sculptor promptiga qo'shiladigan 3D geometriya sifati shartnomasi.

    Matn bitta manbada — `blender_standards.QUALITY_CONTRACT` (wrapper shu
    standart bilan ishlaydi). Boshqa subagentlarga bo'sh satr qaytadi.
    """
    if subagent != "sculptor":
        return ""
    try:
        from blender_standards import QUALITY_CONTRACT
    except ImportError:
        return ""
    return "## 3D geometriya sifati (majburiy)\n" + QUALITY_CONTRACT + "\n"
