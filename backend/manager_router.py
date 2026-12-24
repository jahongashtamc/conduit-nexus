import json
import os
import re
from typing import Tuple

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_SPECIAL_AGENTS = frozenset({
    "brain", "manager", "super_agent", "superagent", "swarm",
    "commander", "auto",
})


def known_agent_ids() -> frozenset:
    """Haqiqiy subagentlar + maxsus rejimlar (katalog bilan bir xil manba).

    Kesh ishlatilmaydi: yangi subagent papkasi qo'shilganda uni darrov ko'rish
    kerak. Papka soni kichik (~20), skan qilish arzon. Eski `lru_cache` tufayli
    ishga tushgandan keyin qo'shilgan `voice` subagenti "noma'lum" bo'lib qolgan.
    """
    ids = set(_SPECIAL_AGENTS)
    subagents_dir = os.path.join(_PROJECT_ROOT, "subagents")
    if not os.path.isdir(subagents_dir):
        return frozenset(ids)
    for name in os.listdir(subagents_dir):
        folder = os.path.join(subagents_dir, name)
        if not os.path.isdir(folder):
            continue
        manifest = os.path.join(folder, "app.json")
        agent_id = name
        if os.path.isfile(manifest):
            try:
                with open(manifest, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                agent_id = str(data.get("id") or data.get("name") or name)
            except (OSError, ValueError) as exc:
                # Noto'g'ri manifest jim yutilmaydi, lekin papka nomi ishlatiladi.
                import logging
                logging.getLogger("nexus.manager_router").warning(
                    "Subagent manifesti o'qilmadi (%s): %s", manifest, exc
                )
        ids.add(agent_id.lower())
    return frozenset(ids)


def validate_agent_id(requested_agent: str = None) -> str:
    """Foydalanuvchi so'ragan agent borligini tasdiqlaydi."""
    if not requested_agent:
        return ""
    agent_id = str(requested_agent).strip().lower()
    if not agent_id or agent_id == "auto":
        return ""
    if agent_id not in known_agent_ids():
        raise ValueError(
            f"Noma'lum subagent: '{requested_agent}'. "
            "Mavjud agentlar: " + ", ".join(sorted(known_agent_ids()))
        )
    return agent_id


def route_task(prompt: str, requested_agent: str = None) -> Tuple[str, str]:
    """
    Manager vazifani tahlil qiladi va tegishli subagentga yo'naltiradi.
    Manager o'zi ish bajarmaydi, faqat delegatsiya qiladi.

    Qaytaradi: (target_agent_id, routing_reason)
    """
    if requested_agent and requested_agent.lower() != "auto":
        return requested_agent.lower(), f"Foydalanuvchi to'g'ridan-to'g'ri '{requested_agent}' subagentini tanladi."

    p_lower = prompt.lower()

    # 92.9: tartib muhim — avval aniq tez yo'llar (instrumentlar), keyin 3D,
    # keyin dizayn/sayt yaratish, keyin brauzer/test kabi umumiy sohalar.
    image_hint = any(k in p_lower for k in [
        "rasm yarat", "rasm chiz", "png yarat", "jpg yarat", "surat yarat",
        "gen_image", "tasvir yarat", "image generate",
    ])
    if image_hint and not any(k in p_lower for k in ["blender", "3d", "render", "video", "figma"]):
        return "inst_image", "Aniq rasm yaratish so'rovi -> inst_image (PIL, tez yo'l)."

    # `inst_blender` faqat aniq primitiv so'ralganda (kub/sfera/shar/silindr/
    # konus/torus + yaratish fe'li). Umumiy "3D model" so'rovi sculptorga ketadi:
    # rol-agenti sifatliroq model quradi, inst_blender esa 0.6s da primitiv chizadi.
    primitives = ("kub", "sfera", "shar", "silindr", "konus", "torus", "piramida", "prizma")
    create_verbs = ("yarat", "chiz", "qil", "tayyorla", "render")
    if any(k in p_lower for k in primitives) and any(k in p_lower for k in create_verbs):
        return "inst_blender", "Aniq primitiv so'rovi (kub/sfera/...) -> inst_blender (headless, tez yo'l)."

    video_hint = any(k in p_lower for k in ["video yig'", "mp4 yarat", "montaj qil", "gif yarat"])
    if video_hint and any(k in p_lower for k in [".mp4", "klip", "kadr"]):
        return "inst_video", "Video/GIF yig'ish so'rovi -> inst_video (FFmpeg, tez yo'l)."

    # Asboblar qidiruvi va tahlili (Tools Engine / DeepSearch + DeepX)
    if any(k in p_lower for k in [
        "asbob top", "asbob qidir", "asboblar top", "tool top", "tool search",
        "find tool", "nomzod top", "uchun asbob", "uchun tool"
    ]):
        return "scout", "Vazifada asboblar tadqiqoti (DeepSearch + DeepX) aniqlandi -> Scout agentiga yo'naltirildi."

    # ---- 97: 5 yangi rol-agent (tor iboralar; mavjud scout/inspector qoidalari buzilmaydi) ----
    if any(k in p_lower for k in [
        "test yoz", "test yarat", "testlar yoz", "test qo'sh", "pytest", "playwright",
        "avtotest", "regressiya testi", "regressiya test", "qa engineer", "unit test",
        "test qoplami",
    ]):
        return "qa_engineer", "Avtomatik test yozish/yuritish so'rovi -> QA Engineer."

    if any(k in p_lower for k in [
        "code review", "kod review", "kodni ko'rib chiq", "kodni ko'rib chiqish",
        "kod auditi", "kodni tekshir", "kod tekshir", "pull request", "pr review",
    ]):
        return "code_reviewer", "Kod auditi so'rovi -> Code Reviewer."

    if any(k in p_lower for k in [
        "ma'lumot tahlili", "ma'lumotlar tahlili", "statistika", "statistik tahlil",
        "pandas", "csv", "excel", "diagramma", "grafik chiz", "analiz qil", "hisob-kitob",
    ]):
        return "data_analyst", "Ma'lumot tahlili so'rovi -> Data Analyst."

    if any(k in p_lower for k in [
        "ci/cd", "deploy", "docker", "kubernetes", "k8s", "nginx", "devops",
        "github actions", "workflow fayli", "workflow yoz", "dockerfile",
    ]):
        return "devops_engineer", "CI/CD va infratuzilma so'rovi -> DevOps Engineer."

    if any(k in p_lower for k in [
        "tadqiqot", "research", "manbalar bilan", "arxiv", "ma'lumot to'pla",
        "web research", "manba havola",
    ]):
        return "web_researcher", "Manbali web tadqiqot so'rovi -> Web Researcher."

    # Ko'p bosqichli vazifalar (qidirish + tekshirish) -> Bosh Agent (Miya + Yurak)
    has_search = any(k in p_lower for k in ["qidir", "search", "google", "yig'ib", "topib"])
    has_test = any(k in p_lower for k in ["tekshir", "audit", "sinov", "verify"])
    if (has_search and has_test) or "miya" in p_lower or "bosh agent" in p_lower:
        return "brain", "Vazifada bir nechta bosqich (qidirish + audit) aniqlandi -> Bosh Agent (Miya + Yurak) ga topshirildi."

    # Studiya API / audit hisoboti -> Sentinel (JSON dalil beradi).
    # Bu blok brauzer qoidasidan OLDIN turadi: "conduit list --json" kabi
    # vazifalar scout'ga tushib, PNG skrinshot talab qilib qolmasin.
    search_intent = any(k in p_lower for k in [
        "qidir", "search", "google", "brauzer", "browser", "sayt", "web", "url",
        "internet", "sahifa",
    ])
    if not search_intent and any(k in p_lower for k in [
        "conduit", "studio api", "budget", "json hisobot", "hisobot yoz",
        "report yoz", "security_scan", "xavfsizlik auditi", "api audit",
    ]):
        return "sentinel", "Vazifada studiya API/audit hisoboti aniqlandi -> Sentinel (JSON dalil)."

    # 92.9: 3D -> Sculptor (rol-agenti: sifatli model + 3 ko'rinishli render).
    three_d = bool(re.search(r"\b3d\b", p_lower)) or any(
        k in p_lower for k in ["3d model", "3d render", "sculpt", "mesh", "blender", "render"]
    )
    if three_d:
        return "sculptor", "3D modellashtirish vazifasi -> Sculptor (3 ko'rinishli render)."

    # 92.9: sayt yaratish / dizayn -> Designer. Brauzer harakatlari (ochib,
    # skrinshot, qidir...) bundan mustasno — ular Scout'ga qoladi.
    browser_intent = any(k in p_lower for k in [
        "ochib", "skrinshot", "screenshot", "qidir", "search", "google", "brauzer",
        "browser", "url", "navigate", "scrape", "tahlil qil", "http",
    ])
    site_words = any(k in p_lower for k in ["sayt", "landing", "veb sayt", "veb-sayt", "web sayt"])
    creation_words = any(k in p_lower for k in [
        "yarat", "qil", "kerak", "qur", "tuz", "boshlash", "dizayn", "tayyorla", "yasab",
    ])
    if site_words and creation_words and not browser_intent:
        return "designer", "Sayt yaratish so'rovi -> Designer (sayt generatori + HTML mockup)."

    design_words = any(k in p_lower for k in ["dizayn", "figma", "mockup", "maket", "design"])
    if not design_words:
        design_words = bool(re.search(r"\b(ui|ux)\b", p_lower))
    if design_words and not browser_intent:
        return "designer", "Dizayn vazifasi -> Designer (HTML/CSS mockup, 12 ustunli grid)."

    # Browser / Web / Search -> Scout
    if browser_intent or any(k in p_lower for k in [
        "brauzer", "browser", "web", "sayt", "url", "qidir", "search", "google",
        "internet", "html", "scrape", "screenshot", "sahifa", "navigate", "http"
    ]):
        return "scout", "Vazifada veb/brauzer harakatlari aniqlandi -> Scout agentiga yo'naltirildi."

    # Test / Audit / Health / Verify -> Inspector
    if any(k in p_lower for k in [
        "test", "audit", "tekshir", "sinov", "inspector", "health", "probe",
        "verify", "pass", "fail", "status", "xato", "diagnostika"
    ]):
        return "inspector", "Vazifada tizim tekshiruvi va sinov talab etildi -> Inspector agentiga yo'naltirildi."

    # After Effects -> Animator
    if any(k in p_lower for k in ["animat", "after effects", "vfx", "motion"]):
        return "animator", "Harakatli grafika vazifasi -> Animator subagenti (Faza 4)."

    # Video Editing -> Editor
    if any(k in p_lower for k in ["davinci", "premiere", "video", "montaj", "clip"]):
        return "editor", "Videomontaj vazifasi -> Editor subagenti (Faza 4)."

    # Photoshop -> Painter
    if any(k in p_lower for k in ["photoshop", "rasm", "tekstura", "paint", "art"]):
        return "painter", "Rastrli grafika vazifasi -> Painter subagenti (Faza 4)."

    # Default fallback to Scout for general research
    return "scout", "Umumiy tahlil va tadqiqot vazifasi -> Standart bo'yicha Scout subagentiga yo'naltirildi."


KNOWN_UNLISTED_APPS = {
    "notion": {
        "id": "notion",
        "name": "Notion",
        "category": "Productivity",
        "official_source": "https://www.notion.so/desktop"
    },
    "unreal": {
        "id": "unreal",
        "name": "Unreal Engine",
        "category": "3D & Game Engine",
        "official_source": "https://www.unrealengine.com"
    },
    "cinema4d": {
        "id": "cinema4d",
        "name": "Cinema 4D",
        "category": "3D & Motion",
        "official_source": "https://www.maxon.net"
    },
    "vscode": {
        "id": "vscode",
        "name": "Visual Studio Code",
        "category": "Development",
        "official_source": "https://code.visualstudio.com"
    },
    "slack": {
        "id": "slack",
        "name": "Slack",
        "category": "Communication",
        "official_source": "https://slack.com"
    },
    "telegram": {
        "id": "telegram",
        "name": "Telegram",
        "category": "Communication",
        "official_source": "https://desktop.telegram.org"
    },
    "godot": {
        "id": "godot",
        "name": "Godot Engine",
        "category": "Game Engine",
        "official_source": "https://godotengine.org"
    }
}

def detect_unlisted_app(prompt: str):
    """Vazifada ro'yxatda yo'q ilova talab qilinganini aniqlaydi."""
    p_lower = prompt.lower()
    for app_id, meta in KNOWN_UNLISTED_APPS.items():
        if app_id in p_lower or meta["name"].lower() in p_lower:
            from apps_manager import get_apps_status
            existing = [a.get("id") for a in get_apps_status()]
            if app_id not in existing:
                return meta
    return None
