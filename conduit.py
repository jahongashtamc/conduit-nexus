#!/usr/bin/env python3
"""
Nexus AI CLI - Terminal Interface for Subagent Orchestration
Commands:
  conduit run <subagent> "<vazifa>"  -> Dispatches task and immediately returns task_id
  conduit wait <id...>              -> Waits for one or more tasks to complete
  conduit status <id>               -> Displays detailed status and logs of a task
  conduit list                      -> Lists registered subagents
  conduit tools                     -> Subagents as callable tools (+ token/cost estimate)
  conduit budget                    -> Remaining token/cost budget
  conduit kill-all                  -> Emergency terminates all processes
"""

import sys
import os
import json
import time
import argparse
import shutil
import subprocess
import urllib.request
import urllib.error
from typing import List, Dict, Any

ROOT_DIR = os.environ.get("CONDUIT_ROOT") or os.path.dirname(os.path.abspath(__file__))
API_BASE = os.environ.get("CONDUIT_API") or os.environ.get("CONDUIT_API_URL") or "http://127.0.0.1:8000"
_JSON_MODE = False


def _emit(args, data: dict, human: str = ""):
    """--json berilsa JSON chiqaradi (agent o'qishi uchun), aks holda odam uchun matn."""
    if getattr(args, "json", False):
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(human)

def _api_token() -> str:
    """Token: env, `CONDUIT_API_TOKEN_FILE` yoki loyihadagi `config/api_token`."""
    env_token = os.environ.get("CONDUIT_API_TOKEN", "").strip()
    if env_token:
        return env_token
    explicit = os.environ.get("CONDUIT_API_TOKEN_FILE", "").strip()
    candidates = [explicit] if explicit else []
    candidates.extend((
        os.path.join(ROOT_DIR, "config", "api_token"),
        os.path.join(ROOT_DIR, "..", "config", "api_token"),
    ))
    for candidate in candidates:
        if not candidate:
            continue
        try:
            with open(candidate, "r", encoding="utf-8") as handle:
                token = handle.read().strip()
            if token:
                return token
        except OSError:
            continue
    return ""


def _request(endpoint: str, method: str = "GET", data: dict = None, raise_on_error: bool = True):
    url = f"{API_BASE}{endpoint}"
    req = urllib.request.Request(url, method=method)
    req.add_header("Content-Type", "application/json")
    token = _api_token()
    if token:
        req.add_header("X-Conduit-Token", token)
    
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        
    try:
        with urllib.request.urlopen(req, data=body, timeout=60) as resp:
            content = resp.read().decode("utf-8")
            if content:
                return json.loads(content)
            return {}
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8", errors="ignore")
        detail = err_msg
        try:
            detail = json.loads(err_msg).get("detail", err_msg)
        except Exception:
            pass
        if raise_on_error:
            if _JSON_MODE:
                print(json.dumps({
                    "success": False,
                    "http_status": e.code,
                    "error": str(detail),
                }, ensure_ascii=False))
            else:
                print(f"[NEXUS ERROR {e.code}] {detail}", file=sys.stderr)
            sys.exit(1)
        return {"status": "error", "http_status": e.code, "error": str(detail)}
    except urllib.error.URLError as e:
        if _JSON_MODE:
            print(json.dumps({
                "success": False,
                "error": f"Backendga ulanib bo'lmadi: {e.reason}",
                "api_base": API_BASE,
            }, ensure_ascii=False))
        else:
            print(f"[NEXUS CONNECTION ERROR] Cannot reach backend at {API_BASE}: {e.reason}", file=sys.stderr)
            print("Iltimos, Nexus backend (FastAPI 127.0.0.1:8000) ishlab turganligini tekshiring.", file=sys.stderr)
        sys.exit(1)

def cmd_run(args):
    subagent = args.subagent.lower()
    task_prompt = args.task
    
    payload = {
        "prompt": task_prompt,
        "target_agent": subagent
    }
    
    res = _request("/api/tasks", method="POST", data=payload)
    task_id = res.get("task_id") or (res.get("task") or {}).get("task_id")
    
    if not task_id:
        print("\033[31m[XATO]\033[0m Vazifa yaratilmadi:", res, file=sys.stderr)
        sys.exit(1)
    
    _emit(args, {"ok": True, "task_id": task_id, "subagent": subagent},
          f"\033[32m[YARATILDI]\033[0m Vazifa ID: \033[1;36m{task_id}\033[0m\n"
          f"  Subagent: \033[1m{subagent}\033[0m\n"
          f"  Kuzatish: \033[90mconduit status {task_id}\033[0m\n"
          f"  Kutish:   \033[90mconduit wait {task_id}\033[0m")
    return task_id

def cmd_wait(args):
    task_ids: List[str] = args.task_ids
    if not task_ids:
        print("[XATO] Kamida bitta task_id ko'rsatilishi kerak.", file=sys.stderr)
        sys.exit(1)
        
    print(f"\033[33m[KUTILMOQDA]\033[0m {len(task_ids)} ta vazifa kuzatilmoqda: {', '.join(task_ids)}")
    start_time = time.time()
    
    completed_tasks: Dict[str, Dict[str, Any]] = {}
    missing = set()
    last_step: Dict[str, str] = {}
    last_beat = 0.0

    while len(completed_tasks) < len(task_ids):
        for tid in task_ids:
            if tid in completed_tasks or tid in missing:
                continue
            resp = _request(f"/api/tasks/{tid}", raise_on_error=False)
            if resp.get("status") == "error":
                # The task does not exist: stop watching it instead of looping
                # until the global timeout.
                missing.add(tid)
                print(f"  \033[31m[YO'Q]\033[0m {tid}", file=sys.stderr)
                continue
            task_data = resp.get("task", resp) if isinstance(resp, dict) else {}
            status = task_data.get("status", "working")
            step = task_data.get("current_step", "planner")

            # Show progress so a 2-minute planner phase never looks frozen.
            if last_step.get(tid) != step:
                last_step[tid] = step
                elapsed = round(time.time() - start_time, 1)
                print(f"  \033[90m...\033[0m {tid} bosqich: {step} ({elapsed}s)")
            
            if status in ("PASS", "FAIL", "BLOCKED", "NEEDS_INSPECTION"):
                completed_tasks[tid] = task_data
                total_dur = task_data.get("total_duration")
                if not isinstance(total_dur, (int, float)):
                    total_dur = round(time.time() - start_time, 2)
                
                status_color = "\033[32m" if status == "PASS" else "\033[31m" if status == "FAIL" else "\033[33m"
                status_icon = {"PASS": "[PASS]", "FAIL": "[FAIL]", "BLOCKED": "[BLOCKED]"}.get(
                    status, "[TEKSHIRUV]"
                )
                print(f"  {status_color}{status_icon}\033[0m {tid} ({task_data.get('target_agent')}) | {total_dur}s")
                if task_data.get("evidence"):
                    print(f"     Dalil: {task_data.get('evidence')[:100]}")

        if len(missing) == len(task_ids):
            print("\n\033[31m[XATO]\033[0m Hech qanday vazifa topilmadi.", file=sys.stderr)
            sys.exit(1)

        if len(completed_tasks) < len(task_ids):
            time.sleep(1.0)
            # Heartbeat every 15s so the operator knows it is still alive.
            if time.time() - last_beat > 15:
                last_beat = time.time()
                pending = [t for t in task_ids if t not in completed_tasks and t not in missing]
                if pending:
                    print(f"  \033[90m[KUTILMOQDA] {round(time.time() - start_time)}s ... {', '.join(pending)}\033[0m")
            if time.time() - start_time > 600:
                print("\n\033[31m[TIMEOUT]\033[0m 600s kutish vaqti tugadi.", file=sys.stderr)
                sys.exit(1)
                
    print("\n" + "="*60)
    print("\033[1;36mYAKUNIY XULOSA (Barcha vazifalar yakunlandi):\033[0m")
    all_passed = True
    for tid, t in completed_tasks.items():
        st = t.get("status")
        ag = t.get("target_agent", "")
        ev = t.get("evidence", "Dalil yo'q")
        color = "\033[32m" if st == "PASS" else "\033[31m"
        print(f"  {color}{st:<8}\033[0m {tid:<16} [{ag:<10}] {ev[:50]}")
        if st != "PASS":
            all_passed = False
    print("="*60)
    
    if all_passed:
        sys.exit(0)
    else:
        sys.exit(1)

def cmd_watch(args):
    """Vazifani JONLI kuzatish: qadam o'zgarishlari va yangi loglar real vaqtda.
    PASS/FAIL/BLOCKED bo'lganda chiqib ketadi (exit code: PASS=0, qolganlari 1)."""
    task_id = args.task_id
    print(f"\033[36m[KUZATISH]\033[0m {task_id} jonli kuzatilmoqda (Ctrl+C bilan to'xtatish)\n")
    last_step = ""
    last_log_count = 0
    start = time.time()
    final_status = None
    while time.time() - start < 1800:
        resp = _request(f"/api/tasks/{task_id}", raise_on_error=False)
        if resp.get("status") == "error":
            print("\033[31m[XATO]\033[0m Vazifa topilmadi.", file=sys.stderr)
            sys.exit(1)
        task_data = resp.get("task", resp) if isinstance(resp, dict) else {}
        logs = resp.get("logs", []) if isinstance(resp, dict) else []

        step = task_data.get("current_step", "")
        status = task_data.get("status", "working")
        if step != last_step:
            elapsed = round(time.time() - start, 1)
            out = (task_data.get("output") or "")[:120].replace("\n", " ")
            print(f"  \033[90m[{elapsed:>7}s]\033[0m \033[1m{step}\033[0m {status}  {out}")
            last_step = step
        # Yangi loglarni chiqaramiz
        if len(logs) > last_log_count:
            for entry in logs[last_log_count:]:
                ts = (entry.get("timestamp") or "").split("T")[-1][:8]
                level = entry.get("level", "INFO")
                color = "\033[31m" if level == "ERROR" else "\033[33m" if level in ("WARN", "WARNING") else "\033[90m"
                print(f"    {color}[{ts} {level}]\033[0m {(entry.get('message') or '')[:140]}")
            last_log_count = len(logs)

        if status in ("PASS", "FAIL", "BLOCKED", "NEEDS_INSPECTION"):
            final_status = status
            break
        time.sleep(1.0)

    if final_status is None:
        print("\n\033[31m[TIMEOUT]\033[0m 1800s kuzatish tugadi.", file=sys.stderr)
        sys.exit(1)
    color = "\033[32m" if final_status == "PASS" else "\033[31m" if final_status == "FAIL" else "\033[33m"
    print(f"\n  {color}[{final_status}]\033[0m {task_id}")
    if task_data.get("evidence"):
        print(f"  Dalil: {task_data['evidence'][:200]}")
    if getattr(args, "json", False):
        print(json.dumps({"task_id": task_id, "status": final_status, "evidence": task_data.get("evidence")}, ensure_ascii=False))
    sys.exit(0 if final_status == "PASS" else 1)


def cmd_status(args):
    task_id = args.task_id
    resp = _request(f"/api/tasks/{task_id}")
    task_data = resp.get("task", resp) if isinstance(resp, dict) else {}
    logs = resp.get("logs", [])

    if getattr(args, "json", False):
        # Agent va skriptlar uchun qulaylik: asosiy maydonlar yuqori darajada
        # ham qaytariladi; to'liq task ichi 'task' ichida saqlanadi.
        payload = {
            "task_id": task_data.get("task_id", task_id),
            "status": task_data.get("status", "unknown"),
            "evidence": task_data.get("evidence"),
            "screenshot_url": task_data.get("screenshot_url"),
            "total_duration": task_data.get("total_duration"),
            "task": task_data,
            "logs": logs[-10:],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    st = task_data.get("status", "unknown")
    color = "\033[32m" if st == "PASS" else "\033[31m" if st == "FAIL" else "\033[33m"
    
    print(f"\n\033[1mVAZIFA:\033[0m {task_data.get('task_id')} | Holat: {color}{st}\033[0m | Subagent: \033[1m{task_data.get('target_agent')}\033[0m")
    print(f"Topshiriq: \"{task_data.get('prompt')}\"")
    print(f"Bosqich:   {task_data.get('current_step')} | Umumiy vaqt: {task_data.get('total_duration', 0)}s")
    if task_data.get("evidence"):
        print(f"Dalil:     {task_data.get('evidence')}")
    if task_data.get("screenshot_url"):
        print(f"Skrinshot: {task_data.get('screenshot_url')}")
        
    durations = task_data.get("step_durations", {})
    if durations:
        print(f"Qadamlar:  Planner={durations.get('planner', 0)}s, Doer={durations.get('doer', 0)}s, Checker={durations.get('checker', 0)}s")
        
    if logs:
        print(f"\n\033[90mSo'nggi loglar ({len(logs)} ta):\033[0m")
        for l in logs[-5:]:
            ts = (l.get('timestamp') or '').split('T')[-1][:8]
            print(f"  \033[90m{ts}\033[0m [{l.get('level')}] {l.get('message')}")
    print()

def cmd_list(args):
    payload = _request("/api/subagents")
    # The API returns {"subagents": [...]} (older builds returned a bare list),
    # so unwrap defensively before iterating.
    if isinstance(payload, dict):
        subagents = payload.get("subagents") or payload.get("agents") or []
    elif isinstance(payload, list):
        subagents = payload
    else:
        subagents = []

    if getattr(args, "json", False):
        print(json.dumps({"subagents": subagents}, ensure_ascii=False, indent=2))
        return
    print("\n\033[1;36mNEXUS RO'YXATGA OLINGAN SUBAGENTLAR:\033[0m")
    if not subagents:
        print("\033[33mHech qanday subagent topilmadi\033[0m")
        print()
        return
    print(f"{'Nomi':<15} {'Holati':<10} {'Turi':<12} {'Tavsifi':<40}")
    print("-" * 80)
    for ag in subagents:
        name = ag.get("name") or ag.get("id", "")
        status = ag.get("status", "unknown")
        atype = ag.get("type") or "role"
        desc = ag.get("role_desc_uz") or ag.get("role_desc_en") or ""
        color = "\033[32m" if status == "active" else "\033[90m"
        print(f"{name:<15} {color}{status:<10}\033[0m {atype:<12} {desc[:40]:<40}")
    print()

def cmd_tools(args):
    """Subagentlarni asosiy agentga bog'langan tool'lar sifatida ko'rsatadi."""
    catalog = _request("/api/tools/catalog")
    if getattr(args, "json", False):
        print(json.dumps(catalog, ensure_ascii=False, indent=2))
        return
    budget = catalog.get("budget") or {}
    print("\n\033[1;36mNEXUS — AGENTGA BOG'LANGAN TOOLLAR\033[0m")
    print(f"Katalog v{catalog.get('version')} · tavsiflar: {catalog.get('total_description_tokens')} token "
          f"(chegara {catalog.get('description_limit_tokens')})")
    print(f"{'Tool':<28} {'Token':>7} {'Narx($)':>10}  Tavsif")
    print("-" * 96)
    for t in catalog.get("tools", []):
        print(f"{t.get('name',''):<28} {t.get('context_tokens',0):>7} {t.get('estimated_cost_usd',0):>10.6f}  "
              f"{t.get('description','')[:44]}")
    if budget.get("available"):
        print(f"\nByudjet: {budget.get('used_tokens')}/{budget.get('max_tokens')} token, "
              f"${budget.get('used_cost_usd')}/${budget.get('max_budget_usd')} · "
              f"qolgan: {budget.get('remaining_tokens')} token / ${budget.get('remaining_cost_usd')}")
    print("\nChaqiruv: " + catalog.get("call_contract", ["conduit run <subagent> \"<task>\""])[2])
    print()

def cmd_budget(args):
    """Qolgan token va narx byudjetini ko'rsatadi."""
    res = _request("/api/resources")
    if getattr(args, "json", False):
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    used = int(res.get("total_tokens") or 0)
    mx = int(res.get("max_tokens") or 0)
    cost = float(res.get("total_cost_usd") or 0)
    max_cost = float(res.get("max_budget_usd") or 0)
    print(f"\n\033[1;36mNEXUS BYUDJET\033[0m")
    print(f"  Token: {used}/{mx} (qolgan {max(0, mx-used)})")
    print(f"  Narx:  ${cost:.6f}/${max_cost:.6f} (qolgan ${max(0.0, max_cost-cost):.6f})")
    print(f"  Holat: {'BLOKLANGAN — ' + str(res.get('block_reason')) if res.get('is_blocked') else 'OK'}")
    print()

def cmd_kill_all(args):
    res = _request("/api/kill-all", method="POST")
    _emit(args, {"ok": True, "message": res.get("message", "Barcha jarayonlar to'xtatildi.")},
          "\033[31m[HAMMASINI TO'XTATISH]\033[0m " + res.get("message", "Barcha jarayonlar to'xtatildi."))


def cmd_result(args):
    """Vazija natijasi: holat + dalil + shu agentning yangi artefaktlari."""
    task_id = args.task_id
    resp = _request(f"/api/tasks/{task_id}")
    task_data = resp.get("task", resp) if isinstance(resp, dict) else {}
    agent = (task_data.get("target_agent") or "").lower()
    created = task_data.get("created_at") or ""

    artifacts = []
    try:
        all_items = _request("/api/artifacts?limit=200")
        if isinstance(all_items, dict):
            all_items = all_items.get("artifacts") or all_items.get("items") or []
        # Vazifa yaratilganidan keyin yaratilgan shu agent fayllari
        import datetime
        try:
            t0 = datetime.datetime.fromisoformat(created.replace("Z", "+00:00")).timestamp()
        except Exception:
            t0 = 0
        for it in all_items:
            if agent and it.get("agent", "").lower() != agent:
                continue
            if t0 and it.get("modified", 0) < t0 - 5:
                continue
            artifacts.append(it)
    except SystemExit:
        pass

    out = {
        "task_id": task_id,
        "status": task_data.get("status"),
        "target_agent": agent,
        "evidence": task_data.get("evidence"),
        "screenshot_url": task_data.get("screenshot_url"),
        "artifacts": [
            {"path": a.get("path"), "agent": a.get("agent"), "bytes": a.get("bytes"), "kind": a.get("kind")}
            for a in artifacts[:20]
        ],
    }
    if getattr(args, "json", False):
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return

    color = "\033[32m" if task_data.get("status") == "PASS" else "\033[31m" if task_data.get("status") == "FAIL" else "\033[33m"
    print(f"\n\033[1mNATIJA:\033[0m {task_id} | Holat: {color}{task_data.get('status')}\033[0m | Agent: \033[1m{agent}\033[0m")
    if task_data.get("evidence"):
        print(f"Dalil: {task_data['evidence']}")
    if task_data.get("screenshot_url"):
        print(f"Skrinshot: {task_data['screenshot_url']}")
    if artifacts:
        print(f"\nArtefaktlar ({len(artifacts)} ta, eng yangilari):")
        for a in artifacts[:10]:
            print(f"  \033[36m{a.get('path')}\033[0m ({a.get('bytes', 0)} bayt, {a.get('kind')})")
    else:
        print("\033[90mArtefakt topilmadi.\033[0m")
    print()


def cmd_screenshot(args):
    """Brauzer oynasining joriy kadrini faylga saqlaydi."""
    import urllib.error
    out_path = os.path.abspath(args.out or "conduit_screenshot.jpg")
    url = f"{API_BASE}/api/browser/frame"
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            data = resp.read()
    except urllib.error.HTTPError as e:
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "error": f"Brauzer ochilmagan (HTTP {e.code})"}))
        else:
            print("\033[31m[XATO]\033[0m Brauzer oynasi ochilmagan. Avval 'conduit browser <url>' yoki scout vazifasini ishga tushiring.", file=sys.stderr)
        sys.exit(1)
    with open(out_path, "wb") as f:
        f.write(data)
    _emit(args, {"ok": True, "file": out_path, "bytes": len(data)},
          f"\033[32m[SAQLANDI]\033[0m {out_path} ({len(data)} bayt)")


def cmd_browser(args):
    """Brauzer oynasini berilgan URL'ga yo'naltiradi."""
    res = _request("/api/browser/navigate", method="POST", data={"url": args.url})
    ok = bool(res.get("success"))
    _emit(args, {"ok": ok, "url": args.url, "state": res.get("state")},
          ("\033[32m[BRAUZER]\033[0m " if ok else "\033[31m[XATO]\033[0m ") + args.url)
    if not ok:
        sys.exit(1)

def cmd_doctor(args):
    """Tizim salomatligini bir buyruqda tekshirish."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend"))
    import doctor
    checks, all_ok = doctor.run_doctor(verbose=True)
    sys.exit(0 if all_ok else 1)

DEMO_TASKS = {
    "scout":     "Open https://example.com and take a screenshot",
    "sculptor":  "Blender'da oddiy 3d kub modelini yarat va render ol",
    "designer":  "Login sahifasi uchun dizayn spec yarat: 1440x900, ko'k va oq ranglar (token bo'lmasa local)",
    "animator":  "Oddiy keyframe animatsiya yarat",
    "editor":    "3 soniyalik intro video klip yarat",
    "painter":   "Rangli tekstura pattern yarat",
    "inspector": "Tizim salomatligini tekshir (health probe)",
    "sentinel":  "Loyiha ildizini xavfsizlik skaneridan o'tkaz (security_scan) va topilmalarni tasdiqla",
    "notion":    "Notion uchun \"Sprint rejasi\" hujjat qoralamasini yarat (token bo'lmasa lokal qoralama)",
    "slack":     "Slack uchun #general kanaliga loyiha holati xabarini tayyorla (token bo'lmasa lokal qoralama)",
    "superagent":"Oddiy MVP: salom dunyo veb-sahifasi yarat",
    "code_reviewer": "`backend/agent_rubric.py` faylini kod auditi qilib chiq: xatolar, xavfsizlik va uslub; review.md yoz",
    "web_researcher": "FastAPI ning so'nggi versiyasi va chiqish sanasi haqida manbalar bilan web tadqiqot qil; research.md yoz",
    "data_analyst": "Olti oylik daromad: 120, 135, 128, 160, 175, 190 (ming so'm). O'rtacha va o'sish sur'atini hisoblab analysis.md yoz",
    "devops_engineer": "`.github/workflows/ci.yml` ni CI/CD auditi qilib chiq: xatolar va tavsiyalar; devops_report.md yoz",
    "qa_engineer": "`backend/tests/test_agent_rubric.py` uchun bitta yangi regressiya testi yozib ishga tushir; qa_report.md yoz",
    # Instrument agentlari: LLM'siz, demosi bir necha sekundda tugaydi.
    "inst_image":   "640x480 png rasm yarat: qizil doira",
    "inst_blender": "Blender'da sfera render qil (preview)",
    "inst_figma":   "Figmada login sahifasi uchun dizayn spec tayyorla: 1440x900, ko'k va oq ranglar",
    "inst_web":     "https://example.com sahifasini ochib tekshir",
    "voice":        "Salom, bu Conduit ovoz sinovi",
}

# Demosi tashqi resurs talab qiladigan agentlar (kirish klipi yo'q / token yo'q):
# ular uchun demo ataylab berilmaydi — soxta PASS o'rniga halol FAIL chiqadi.
# Demosi ishlashi uchun token/sozlama talab qiladigan agentlar. Sozlanmagan
# bo'lsa demo baribir ishlaydi, lekin halol FAIL qaytaradi (soxta PASS yo'q).
DEMO_NEEDS_CONFIG = {
    "notion": "NOTION_TOKEN",
    "slack": "SLACK_BOT_TOKEN",
    "designer": "FIGMA_TOKEN",
}

DEMO_TASKS_WITHOUT_EXTERNAL_DEMO = {
    "inst_video": "kirish video klipi kerak (foydalanuvchi faylini talab qiladi)",
}

def _prepare_editor_demo_clips() -> List[str]:
    """Editor demosi uchun ikkita qisqa klip tayyorlaydi.

    Editor klip yaratmaydi, montaj qiladi. Avval demo promptida kirish klipi
    yo'q edi va har safar "only 1 of 2 required clips" bilan FAIL bo'lardi.
    """
    clip_dir = os.path.join(ROOT_DIR, "workspaces", "editor", "demo_clips")
    os.makedirs(clip_dir, exist_ok=True)
    clips = []
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return []
    for name, color in (("clip_red.mp4", "0xB91C1C"), ("clip_blue.mp4", "0x1D4ED8")):
        path = os.path.join(clip_dir, name)
        if not (os.path.isfile(path) and os.path.getsize(path) > 1000):
            subprocess.run(
                [ffmpeg, "-y", "-f", "lavfi", "-i",
                 f"color=c={color}:s=640x360:d=2:r=24",
                 "-pix_fmt", "yuv420p", path],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60,
            )
        if os.path.isfile(path) and os.path.getsize(path) > 1000:
            clips.append(path)
    return clips


def cmd_demo(args):
    """Bir agentga tayyor demo vazifa beradi va natijani kutadi."""
    agent = (args.agent or "scout").lower()
    if agent == "figma":
        agent = "inst_figma"
    if agent not in DEMO_TASKS:
        reason = DEMO_TASKS_WITHOUT_EXTERNAL_DEMO.get(agent)
        suffix = f" ({reason})" if reason else ""
        print(
            f"\033[31m[XATO]\033[0m '{agent}' demo yo'q{suffix}. "
            f"Mavjudlar: {', '.join(DEMO_TASKS)}",
            file=sys.stderr,
        )
        sys.exit(1)
    needed = DEMO_NEEDS_CONFIG.get(agent)
    if needed:
        print(
            f"[33m[ESLATMA][0m bu demo {needed} bilan to'liq ishlaydi; "
            "sozlanmagan bo'lsa lokal qoralama/spec yaratiladi (synced: false).",
        )
    if agent == "editor":
        clips = _prepare_editor_demo_clips()
        if len(clips) < 2:
            print("\033[31m[XATO]\033[0m Editor demosi uchun 2 ta klip tayyorlanmadi (ffmpeg tekshiring).", file=sys.stderr)
            sys.exit(1)
        prompt = (
            f"Ikkita tayyor klipni fade bilan montaj qil: \"{clips[0]}\" va \"{clips[1]}\". "
            "Har klipdan 1.5 soniya ol, natija: montage.mp4 (joriy vazifa papkasiga saqla)"
        )
    else:
        prompt = DEMO_TASKS[agent]
    print(f"\033[36m[DEMO]\033[0m {agent}: {prompt}")
    res = _request("/api/tasks", method="POST", data={"prompt": prompt, "target_agent": agent})
    tid = res.get("task_id")
    if not tid:
        print("\033[31m[XATO]\033[0m Vazifa yaratilmadi.", file=sys.stderr)
        sys.exit(1)
    print(f"\033[32m[YARATILDI]\033[0m {tid} — kutilmoqda...")

    # Wait inline (reuse cmd_wait logic via direct polling).
    import time as _t
    start = _t.time()
    last_step = ""
    while _t.time() - start < 600:
        _t.sleep(4)
        resp = _request(f"/api/tasks/{tid}", raise_on_error=False)
        if resp.get("status") == "error":
            print("\033[31m[XATO]\033[0m Vazifa yo'qolgan.", file=sys.stderr)
            sys.exit(1)
        t = resp.get("task", resp) if isinstance(resp, dict) else {}
        step = t.get("current_step", "")
        if step != last_step:
            last_step = step
            print(f"  \033[90mbosqich: {step} ({round(_t.time()-start)}s)\033[0m")
        if t.get("status") in ("PASS", "FAIL", "BLOCKED", "NEEDS_INSPECTION"):
            color = "\033[32m" if t["status"] == "PASS" else "\033[31m" if t["status"] == "FAIL" else "\033[33m"
            print(f"  {color}[{t['status']}][0m {round(_t.time()-start)}s")
            if t.get("evidence"):
                print(f"     Dalil: {t['evidence'][:120]}")
            sys.exit(0 if t["status"] == "PASS" else 1)
    print("\033[31m[TIMEOUT]\033[0m 600s.", file=sys.stderr)
    sys.exit(1)

def cmd_video(args):
    """Bitta maqsad -> N sahna (3D render) -> montaj. Avtonom video."""
    goal = " ".join(args.goal).strip()
    if not goal:
        print("[31m[XATO][0m Maqsad bo'sh: conduit video \"qizil mashina\"", file=sys.stderr)
        sys.exit(1)
    payload = {
        "goal": goal,
        "scenes": args.scenes,
        "seconds": args.seconds,
        "music": args.music or "",
        "transition": args.transition,
        "transition_seconds": args.transition_seconds,
    }
    print(f"[36m[VIDEO][0m {goal} | sahnalar={args.scenes} | {args.seconds}s | o'tish={args.transition}")
    res = _request("/api/video", method="POST", data=payload)
    pid = res.get("pipeline_id")
    if not pid:
        print("[31m[XATO][0m Zanjir yaratilmadi.", file=sys.stderr)
        sys.exit(1)
    print(f"[32m[ZANJIR][0m {pid} — {len(res.get('steps', []))} qadam kutilmoqda...")

    import time as _t
    start = _t.time()
    last = None
    while _t.time() - start < 1800:
        _t.sleep(5)
        pipe = _request(f"/api/pipeline/{pid}", raise_on_error=False)
        status = pipe.get("status", "")
        step = pipe.get("current_step", 0)
        if (status, step) != last:
            last = (status, step)
            print(f"  [90mqadam {step + 1}/{len(pipe.get('steps', []))} — {status} "
                  f"({round(_t.time() - start)}s)[0m")
        if status in ("completed", "failed") or str(status).startswith(("stopped_at", "error_at")):
            task_ids = pipe.get("task_ids") or []
            final = _request(f"/api/tasks/{task_ids[-1]}", raise_on_error=False).get("task", {}) if task_ids else {}
            ok = status == "completed" and (final.get("status") or "").upper() == "PASS"
            colour = "[32m" if ok else "[31m"
            print(f"  {colour}[{status.upper()}][0m {round(_t.time() - start)}s")
            if final.get("evidence"):
                print(f"     Dalil: {str(final['evidence'])[:160]}")
            sys.exit(0 if ok else 1)
    print("[31m[TIMEOUT][0m 1800s.", file=sys.stderr)
    sys.exit(1)


def main():

    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = argparse.ArgumentParser(
        prog="conduit",
        description="Conduit AI CLI Orchestrator - Terminal Interface for Subagent Operations"
    )
    subparsers = parser.add_subparsers(dest="command", help="Conduit buyruqlari")
    
    # run
    p_run = subparsers.add_parser("run", help="Subagentga vazifa berish va darrov task_id qaytarish")
    p_run.add_argument("subagent", help="Ijrochi subagent nomi (scout, sculptor, inspector, painter, animator, editor, designer)")
    p_run.add_argument("task", help="Vazifa matni (prompt)")
    p_run.set_defaults(func=cmd_run)
    
    # wait
    p_wait = subparsers.add_parser("wait", help="Bir yoki bir nechta vazifa tugashini kutish")
    p_wait.add_argument("task_ids", nargs="+", help="Kutiladigan vazifa ID lari (masalan: task_1 task_2)")
    p_wait.set_defaults(func=cmd_wait)
    
    # watch
    p_watch = subparsers.add_parser("watch", help="Vazifani jonli kuzatish (qadamlar + loglar real vaqtda)")
    p_watch.add_argument("task_id", help="Kuzatiladigan vazifa ID raqami")
    p_watch.set_defaults(func=cmd_watch)

    # status
    p_status = subparsers.add_parser("status", help="Vazifa holati va dalilini tekshirish")
    p_status.add_argument("task_id", help="Vazifa ID raqami")
    p_status.set_defaults(func=cmd_status)
    
    # list
    p_list = subparsers.add_parser("list", help="Mavjud subagentlar ro'yxatini ko'rish")
    p_list.set_defaults(func=cmd_list)
    
    # tools
    p_tools = subparsers.add_parser("tools", help="Subagentlar — agentga bog'langan chaqiriladigan tool'lar")
    p_tools.set_defaults(func=cmd_tools)

    # budget
    p_budget = subparsers.add_parser("budget", help="Qolgan token/narx byudjeti")
    p_budget.set_defaults(func=cmd_budget)

    # kill-all
    p_kill = subparsers.add_parser("kill-all", help="Barcha ishlayotgan subagent jarayonlarini to'xtatish")
    p_kill.set_defaults(func=cmd_kill_all)

    p_doc = subparsers.add_parser("doctor", help="Tizim salomatligini tekshirish (MVP tayyorlik)")
    p_doc.set_defaults(func=cmd_doctor)

    p_demo = subparsers.add_parser("demo", help="Agentga tayyor demo vazifa berish va natijani ko'rish")
    p_demo.add_argument("agent", nargs="?", default="scout", help="Agent nomi (scout, painter, editor...)")
    p_demo.set_defaults(func=cmd_demo)

    # video: bitta maqsad -> N sahna 3D render -> montaj (avtonom)
    p_video = subparsers.add_parser("video", help="Bitta maqsaddan ko'p sahnali video yasash (3D render + montaj)")
    p_video.add_argument("goal", nargs="+", help="Video mazmuni, masalan: qizil sport mashina")
    p_video.add_argument("--scenes", type=int, default=3, help="Sahnalar soni (1-5)")
    p_video.add_argument("--seconds", type=float, default=2.0, help="Har klip davomiyligi (sekund)")
    p_video.add_argument("--music", default="", help="Musiqa fayli yo'li (ixtiyoriy)")
    p_video.add_argument("--transition", default="fade", help="O'tish turi: fade, dissolve, wipeleft...")
    p_video.add_argument("--transition-seconds", type=float, default=0.5, dest="transition_seconds")
    p_video.set_defaults(func=cmd_video)

    # result
    p_res = subparsers.add_parser("result", help="Vazifa natijasi: dalil + chiqqan artefakt fayllar yo'li")
    p_res.add_argument("task_id", help="Vazifa ID raqami")
    p_res.set_defaults(func=cmd_result)

    # screenshot
    p_shot = subparsers.add_parser("screenshot", help="Brauzer oynasi kadrini faylga saqlash")
    p_shot.add_argument("out", nargs="?", default=None, help="Saqlanadigan fayl yo'li (default: conduit_screenshot.jpg)")
    p_shot.set_defaults(func=cmd_screenshot)

    # browser
    p_br = subparsers.add_parser("browser", help="Brauzer oynasini URL'ga yo'naltirish")
    p_br.add_argument("url", help="Ochiladigan URL (masalan: https://example.com)")
    p_br.set_defaults(func=cmd_browser)

    parser.add_argument("--json", action="store_true", help="Chiqishni JSON qilib berish (agentlar uchun)")

    # --json istalgan pozitsiyada ishlashi uchun (conduit list --json ham,
    # conduit --json list ham) avval argv'dan ajratib olamiz.
    raw_argv = sys.argv[1:]
    json_flag = "--json" in raw_argv
    raw_argv = [a for a in raw_argv if a != "--json"]

    args = parser.parse_args(raw_argv)
    args.json = json_flag
    global _JSON_MODE
    _JSON_MODE = json_flag
    if not args.command:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
