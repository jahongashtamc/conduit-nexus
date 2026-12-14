import os
import json
import logging
import re

import security

LOGGER = logging.getLogger("nexus.subagent_creator")

SUBAGENTS_ROOT = os.environ.get("CONDUIT_SUBAGENTS_ROOT") or os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "subagents")
)
AGENT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")

def create_dynamic_subagent(
    agent_id: str,
    app_name: str,
    category: str = "Productivity",
    role_description: str = ""
) -> bool:
    """
    Vazifa talab qilgan yangi subagent papkasi va fayllarini mavjud shablon asosida yaratadi:
    - subagents/<nom>/app.json
    - subagents/<nom>/role.md
    - subagents/<nom>/inner.md (planner/doer/checker bo'limlari)
    - workspaces/<nom>/
    """
    clean_id = agent_id.strip().lower()
    if not AGENT_ID_RE.match(clean_id):
        LOGGER.warning("Subagent id rad etildi: %r", agent_id)
        return False
    try:
        target_dir = security.safe_join(SUBAGENTS_ROOT, clean_id)
    except ValueError as exc:
        LOGGER.warning("Subagent yo'li rad etildi (%s): %s", clean_id, exc)
        return False
    os.makedirs(target_dir, exist_ok=True)
    
    # 1. app.json
    app_meta = {
        "id": clean_id,
        "name": app_name,
        "display_name_uz": f"{app_name} (Avto)",
        "display_name_en": f"{app_name} (Auto)",
        "role_desc_uz": role_description or f"{app_name} bilan bog'liq vazifalarni avtomatlashtirish",
        "role_desc_en": f"Automated tasks and workflows for {app_name}",
        "target_app": app_name,
        "status": "active",
        "icon": "Box",
        "version": "1.0.0"
    }
    with open(os.path.join(target_dir, "app.json"), "w", encoding="utf-8") as f:
        json.dump(app_meta, f, indent=2)

    # 2. role.md — never overwrite an existing agent's real tool list with the
    # generic template; that silently stripped roles like slack of their
    # dedicated tools (slack_api) after a dynamic re-registration.
    role_path = os.path.join(target_dir, "role.md")
    if os.path.exists(role_path):
        with open(role_path, "r", encoding="utf-8") as f:
            existing = f.read()
        if "## Ruxsat etilgan toollar" in existing:
            return True  # real role already configured — leave it alone
    role_content = f"""# Subagent: {app_name}

## Holat
Faol (Dinamik qo'shilgan)

## Vazifasi
{app_name} ilovasi bilan integratsiya va topshiriqlarni xavfsiz bajarish.

## Ruxsat etilgan toollar
- `screenshot`
- `interact_web`
- `run_process`
- `get_logs`
- `check_goal`
"""
    with open(os.path.join(target_dir, "role.md"), "w", encoding="utf-8") as f:
        f.write(role_content)

    # 3. inner.md — uchta ko'rsatma bitta faylda (51 fayl o'rniga 17).
    inner_content = (
        "## Ichki bosqich ko'rsatmalari (inner.md)\n"
        f"### REJA (planner)\n{app_name} vazifalari ketma-ketligini rejalashtirish.\n\n"
        f"### BAJARISH (doer)\n{app_name} amallarini tools.py orqali bajarish.\n\n"
        f"### TEKSHIRISH (checker)\n{app_name} yakuniy dalili va natijalarini tekshirish.\n"
    )
    with open(os.path.join(target_dir, "inner.md"), "w", encoding="utf-8") as f:
        f.write(inner_content)

    # 4. Workspace yaratish
    from workspace_manager import get_agent_workspace
    get_agent_workspace(clean_id)

    # 5. Apps.json ga kiritish
    from apps_manager import add_app_to_registry
    add_app_to_registry(clean_id, app_name, category)

    # 6. Memoryga yozish
    try:
        import memory_manager
        memory_manager.append_decision(
            f"Yangi ilova va subagent qo'shildi: {app_name} ({clean_id}) - foydalanuvchi tasdig'i bilan."
        )
    except Exception as exc:
        LOGGER.warning(
            "Subagent yaratildi, lekin xotiraga yozilmadi (%s): %s: %s",
            clean_id, type(exc).__name__, exc,
        )

    return True
