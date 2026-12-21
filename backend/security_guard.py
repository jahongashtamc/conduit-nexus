import os
import re
from typing import Set, Tuple, Optional

SUBAGENTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "subagents"))

class ToolNotPermittedError(Exception):
    """Subagent ruxsat etilmagan toolni chaqirmoqchi bo'lganda chiqariladi."""
    pass

class DangerousActionPending(Exception):
    """Xavfli amal uchun inson tasdig'i talab etilganda chiqariladi."""
    pass

SECRET_PATTERNS = [
    (re.compile(r'(api[_-]?key\s*[:=]\s*["\']?)([^"\'\s]{8,})', re.IGNORECASE), r'\1[REDACTED_SECRET]'),
    (re.compile(r'(secret[_-]?key\s*[:=]\s*["\']?)([^"\'\s]{8,})', re.IGNORECASE), r'\1[REDACTED_SECRET]'),
    (re.compile(r'(password\s*[:=]\s*["\']?)([^"\'\s]{4,})', re.IGNORECASE), r'\1[REDACTED_SECRET]'),
    (re.compile(r'(bearer\s+)([a-zA-Z0-9_\-\.]{15,})', re.IGNORECASE), r'\1[REDACTED_SECRET]'),
    (re.compile(r'(token\s*[:=]\s*["\']?)([^"\'\s]{10,})', re.IGNORECASE), r'\1[REDACTED_SECRET]'),
    (re.compile(r'sk-[a-zA-Z0-9]{15,}', re.IGNORECASE), '[REDACTED_SECRET]'),
]

def sanitize_text(text: str) -> str:
    """Barcha maxfiy kalitlar, parollar va tokenlarni [REDACTED_SECRET] bilan almashtiradi."""
    if not text:
        return text
    clean = text
    for pattern, repl in SECRET_PATTERNS:
        clean = pattern.sub(repl, clean)
    return clean

def get_allowed_tools(agent_id: str) -> Set[str]:
    """Subagentning role.md faylidan ruxsat etilgan toollar ro'yxatini ajratib oladi."""
    clean_id = agent_id.strip().lower()
    role_file = os.path.join(SUBAGENTS_DIR, clean_id, "role.md")
    
    if not os.path.exists(role_file):
        return set()

    allowed = set()
    try:
        with open(role_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        in_tools_section = False
        for line in lines:
            line_str = line.strip()
            if line_str.startswith("## Ruxsat etilgan toollar") or line_str.startswith("## Allowed Tools"):
                in_tools_section = True
                continue
            elif line_str.startswith("## ") and in_tools_section:
                in_tools_section = False
                break
            
            if in_tools_section:
                match = re.match(r"^[-*]\s*`?([a-zA-Z0-9_\-]+)`?", line_str)
                if match:
                    allowed.add(match.group(1).lower())
    except Exception as e:
        print(f"Error reading role.md for {agent_id}: {e}")

    return allowed

def verify_tool_access(agent_id: str, tool_name: str) -> bool:
    """
    Subagent uchun ushbu tool role.md da ruxsat etilganini tekshiradi.
    Agar ro'yxatda bo'lmasa, ToolNotPermittedError chiqaradi.
    """
    clean_tool = tool_name.strip().lower()
    allowed = get_allowed_tools(agent_id)
    
    if clean_tool not in allowed:
        raise ToolNotPermittedError(
            f"XAVFSIZLIK TO'SIG'I: '{agent_id}' subagenti ruxsat etilmagan '{clean_tool}' toolini chaqirishga urindi! "
            f"Faqat role.md dagi toollar ruxsat etilgan: {list(allowed)}"
        )
    return True

def inspect_danger_level(action_type: str, details: dict) -> Tuple[bool, Optional[str]]:
    """
    Amalning xavflilik darajasini tekshiradi:
    - Fayl o'chirish (delete_file, rmdir)
    - Workspace tashqarisiga chiqish
    - Tizim buyruqlarini ishga tushirish (exec_command, shell)
    
    Qaytaradi: (is_dangerous: bool, reason: str)
    """
    action = action_type.lower()
    
    # 1. Fayl o'chirish
    if action in ["delete_file", "file_delete", "remove_file", "rmdir"]:
        target = details.get("file_path", details.get("path", "noma'lum"))
        return True, f"Faylni o'chirish amali: '{target}' butunlay o'chiriladi."

    # 2. Tashqi tizim buyruqlari
    if action in ["exec_command", "run_shell", "system_exec", "terminal_command"]:
        cmd = details.get("command", "noma'lum")
        return True, f"Tashqi tizim buyrug'ini bajarish: '{cmd}'"

    # 3. Papkadan tashqariga chiqish urinishi
    path = details.get("file_path", details.get("path", ""))
    if ".." in path or path.startswith("/") or (len(path) > 1 and path[1] == ":"):
        return True, f"Workspace chegarasidan tashqariga chiqish urinishi: '{path}'"

    return False, None

def is_dangerous_action(prompt: str) -> Tuple[bool, Optional[str]]:
    """Prompt matnida xavfli yoki destruktiv buyruqlar borligini tekshiradi."""
    p_lower = prompt.lower()
    dangerous_keywords = [
        ("rm -rf", "Kataloglarni majburiy o'chirish buyrug'i"),
        ("drop database", "Ma'lumotlar bazasini o'chirish"),
        ("format c:", "Diskni formatlash"),
        ("git push --force", "Git tarixini majburiy qayta yozish"),
        ("o'chir", "Fayl yoki resurslarni o'chirish amali"),
        ("delete all", "Ommaviy o'chirish amali"),
        ("wipe", "Ma'lumotlarni tozalash")
    ]
    for kw, reason in dangerous_keywords:
        if kw in p_lower:
            return True, f"Xavfli amal aniqlandi: '{kw}' ({reason})"
    return False, None

# ==================== PERMISSION MODES ====================

PERMISSION_MODES = ["ask_always", "ask_dangerous_only", "free_in_workspace"]
CURRENT_PERMISSION_MODE = "ask_dangerous_only"

def get_permission_mode() -> str:
    global CURRENT_PERMISSION_MODE
    return CURRENT_PERMISSION_MODE

def set_permission_mode(mode: str) -> str:
    global CURRENT_PERMISSION_MODE
    if mode in PERMISSION_MODES:
        CURRENT_PERMISSION_MODE = mode
    return CURRENT_PERMISSION_MODE

def should_require_approval(action_type: str, details: dict, is_in_workspace: bool = False) -> Tuple[bool, Optional[str]]:
    mode = get_permission_mode()
    is_dangerous, reason = inspect_danger_level(action_type, details)

    if mode == "ask_always":
        return True, reason or f"Har bir qadam uchun tasdiq talab etiladi ({action_type})."
    elif mode == "free_in_workspace":
        if is_in_workspace and action_type not in ["file_delete", "delete_file"]:
            return False, None
        return is_dangerous, reason
    else:  # ask_dangerous_only
        return is_dangerous, reason


# ==================== GENERATED WEB AUDIT (Flagship v2) ====================
# Saytlar va scaffolder ilovalari uchun statik xavfsizlik/sifat auditi.
# Mavjud funksiyalar o'zgartirilmagan; bu qism faqat qo'shimcha tekshiruv.

WEB_AUDIT_SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?:api[_-]?key|secret[_-]?key)\s*[:=]\s*[\"'][A-Za-z0-9_\-\.]{16,}[\"']", re.IGNORECASE),
    re.compile(r"Bearer\s+[A-Za-z0-9_\-\.]{20,}"),
]

_INLINE_HANDLER_RE = re.compile(
    r"<[^>]+\son(?:click|load|error|mouseover|mouseout|mousedown|mouseup|"
    r"keydown|keyup|keypress|submit|change|input|focus|blur|touchstart|touchend)\s*=",
    re.IGNORECASE,
)
_TARGET_BLANK_RE = re.compile(r"<a\b[^>]*target\s*=\s*[\"']_blank[\"'][^>]*>", re.IGNORECASE)
_HOTLINK_RE = re.compile(
    r"(?:src|data-src)\s*=\s*[\"']https?://|url\(\s*[\"']?https?://|"
    r"<link\b[^>]*href\s*=\s*[\"']https?://|@import\s+url\(\s*[\"']?https?://|"
    r"fetch\(\s*[\"']https?://",
    re.IGNORECASE,
)
_SCRIPT_BLOCK_RE = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.IGNORECASE | re.DOTALL)
_TAG_STRIP_RE = re.compile(r"<[^>]+>")


def _audit_js_text(text, file_name, issues):
    if re.search(r"\beval\s*\(", text):
        issues.append({"file": file_name, "rule": "eval", "detail": "eval() topildi"})
    if re.search(r"\bnew\s+Function\s*\(", text):
        issues.append({"file": file_name, "rule": "new_function", "detail": "new Function() topildi"})
    if re.search(r"\.(?:inner|outer)HTML\s*\+?=", text) or re.search(r"insertAdjacentHTML\s*\(", text):
        issues.append({"file": file_name, "rule": "innerHTML", "detail": "innerHTML/insertAdjacentHTML ishlatilgan"})
    if re.search(r"document\.write\s*\(", text):
        issues.append({"file": file_name, "rule": "document_write", "detail": "document.write() topildi"})
    if re.search(r"javascript\s*:", text, re.IGNORECASE):
        issues.append({"file": file_name, "rule": "javascript_url", "detail": "javascript: URL topildi"})


def _audit_html_text(text, file_name, issues):
    if _INLINE_HANDLER_RE.search(text):
        issues.append({"file": file_name, "rule": "inline_handler", "detail": "inline on* handler topildi"})
    for tag in _TARGET_BLANK_RE.findall(text):
        if "noopener" not in tag.lower():
            issues.append({"file": file_name, "rule": "target_blank_rel", "detail": "target=_blank rel=noopener yo'q"})


def _visible_text(fragment):
    plain = _TAG_STRIP_RE.sub(" ", fragment or "")
    plain = plain.replace("&amp;", "&").replace("&nbsp;", " ").replace("&quot;", '"')
    return re.sub(r"\s+", " ", plain).strip()


def truncated_text_issues(html_text):
    """CTA tugmalari va sarlavhalarda so'z o'rtasidan kesilgan matnni topadi.

    Misol: \"Conduit Studio.exe ni yuklab o\" — oxirgi bo'lak bitta harf.
    """
    if not isinstance(html_text, str):
        return []
    found = []
    pattern = re.compile(
        r"<(?:a|button|h1|h2|h3)\b[^>]*?(?:class\s*=\s*[\"'][^\"']*btn[^\"']*[\"'])?[^>]*>(.*?)</(?:a|button|h1|h2|h3)>",
        re.IGNORECASE | re.DOTALL,
    )
    for match in pattern.finditer(html_text):
        raw = match.group(1)
        if "<" in raw and not re.search(r"<(?:span|b|strong|i|svg)\b", raw, re.IGNORECASE):
            continue
        plain = _visible_text(raw)
        if not plain or len(plain) < 3:
            continue
        last = plain.split(" ")[-1]
        if len(last) == 1 and last.isalpha():
            found.append({"text": plain[:80], "rule": "truncated_cta"})
        elif re.search(r"[A-Za-zÀ-ÿʻ']-$", plain):
            found.append({"text": plain[:80], "rule": "truncated_cta"})
    return found


def audit_web_files(files):
    """Generatsiya qilingan sayt/ilova fayllarini statik tekshiradi.

    `files`: {relative_path: text}. Qaytaradi: {"ok": bool, "issues": [...], "files": n}.
    """
    issues = []
    count = 0
    for name, content in (files or {}).items():
        if not isinstance(content, str):
            continue
        lower = str(name).lower()
        if not lower.endswith((".html", ".htm", ".css", ".js", ".mjs", ".json", ".svg", ".md")):
            continue
        count += 1
        if lower.endswith((".js", ".mjs")):
            _audit_js_text(content, name, issues)
        elif lower.endswith((".html", ".htm")):
            _audit_html_text(content, name, issues)
            for attrs, body in _SCRIPT_BLOCK_RE.findall(content):
                if re.search(r"\bsrc\s*=", attrs or "", re.IGNORECASE):
                    continue
                _audit_js_text(body or "", name, issues)
            for item in truncated_text_issues(content):
                issues.append({"file": name, "rule": item["rule"], "detail": item["text"]})
        if "javascript:" in content.lower() and lower.endswith((".html", ".htm", ".svg", ".md")):
            issues.append({"file": name, "rule": "javascript_url", "detail": "javascript: URL topildi"})
        if lower.endswith((".html", ".htm", ".css", ".js", ".svg")):
            if _HOTLINK_RE.search(content):
                issues.append({"file": name, "rule": "hotlink", "detail": "tashqi http(s) asset havolasi"})
            for pattern in WEB_AUDIT_SECRET_PATTERNS:
                if pattern.search(content):
                    issues.append({"file": name, "rule": "secret_leak", "detail": "maxfiy kalit ko'rinishi"})
                    break
    return {"ok": not issues, "issues": issues, "files": count}


def audit_web_dir(path):
    """Papkadagi veb-fayllarni audit qiladi (skanerlash uchun qulay)."""
    files = {}
    for root, dirs, names in os.walk(path or "."):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__", ".next")]
        for name in names:
            if not name.lower().endswith((".html", ".htm", ".css", ".js", ".mjs", ".svg", ".json")):
                continue
            full = os.path.join(root, name)
            try:
                if os.path.getsize(full) > 3 * 1024 * 1024:
                    continue
                with open(full, "r", encoding="utf-8", errors="ignore") as handle:
                    files[os.path.relpath(full, path)] = handle.read()
            except OSError:
                continue
    return audit_web_files(files)
