#!/usr/bin/env python3
"""Creative suite (AE / DaVinci / Premiere / Maya / Photoshop) audit skripti.

Bosqich 8: har bir creative tool uchun Inspector uslubidagi tekshiruvlarni
bajaradi va `evidence/creative_suite/report.json` + `report.md` yozadi.

Tekshiruvlar:
  1. registry yozuvi (assigned_subagent, inspector_passed, adapter/skill mavjud)
  2. adapter self_test() -> PASS
  3. subagent role.md allowlist'ida tool bor
  4. skill fayli mavjud
  5. token manbasi (config/api_token) va engine_state markeri
  6. fallback chizig'i (real app yo'q holda) xatosiz ishlaydi
  7. real app aniqlash holati (informatsion)

Ishlatish:
    python backend/verify_creative_suite.py
"""

from __future__ import annotations

import json
import os
import sys
import time

BACKEND_DIR = os.path.abspath(os.path.dirname(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BACKEND_DIR, ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import tools  # noqa: E402
import app_adapter  # noqa: E402
import security_guard  # noqa: E402

EVIDENCE_DIR = os.path.join(ROOT_DIR, "evidence", "creative_suite")

# tool -> (subagent, app_id, fallback)
CREATIVE_TOOLS = {
    "ae_motion": ("animator", "after_effects", "anim_render"),
    "resolve_timeline": ("editor", "davinci", "video_render"),
    "premiere_cut": ("editor", "premiere", "video_render"),
    "maya_rig": ("sculptor", "maya", "blender_headless_exec"),
    "maya_anim": ("animator", "maya", "blender_headless_exec"),
    "ps_image_edit": ("painter", "photoshop", "gen_image"),
}


def _load_registry() -> dict:
    with open(os.path.join(ROOT_DIR, "tools", "registry.json"), encoding="utf-8") as fh:
        return json.load(fh)


def audit() -> dict:
    registry = _load_registry()
    registered = registry.get("tools", {})
    results = []
    checks_by_tool = {}

    for tool_name, (subagent, app_id, fallback) in CREATIVE_TOOLS.items():
        tool_checks = []

        entry = registered.get(tool_name)
        tool_checks.append({
            "check": "registry_entry",
            "verdict": "PASS" if entry else "FAIL",
            "details": "registry.json yozuvi mavjud" if entry else "registry.json da yo'q",
        })

        if entry:
            tool_checks.append({
                "check": "inspector_passed",
                "verdict": "PASS" if entry.get("inspector_passed") is True and entry.get("status") == "active" else "FAIL",
                "details": f"status={entry.get('status')}, inspector_passed={entry.get('inspector_passed')}",
            })
            tool_checks.append({
                "check": "assigned_subagent",
                "verdict": "PASS" if entry.get("assigned_subagent") == subagent else "FAIL",
                "details": f"registry={entry.get('assigned_subagent')}, kutilgan={subagent}",
            })
            adapter_rel = entry.get("adapter_path", "")
            adapter_abs = os.path.join(ROOT_DIR, adapter_rel)
            tool_checks.append({
                "check": "adapter_file",
                "verdict": "PASS" if os.path.isfile(adapter_abs) else "FAIL",
                "details": adapter_rel,
            })
            skill_abs = os.path.join(ROOT_DIR, entry.get("skill_path", ""))
            tool_checks.append({
                "check": "skill_file",
                "verdict": "PASS" if os.path.isfile(skill_abs) else "FAIL",
                "details": entry.get("skill_path", ""),
            })
        else:
            adapter_abs = os.path.join(ROOT_DIR, "tools", "adapters", f"{tool_name}_adapter.py")

        # 2. Adapter self_test
        try:
            spec = {}
            with open(adapter_abs, encoding="utf-8") as fh:
                src = fh.read()
            exec(compile(src, adapter_abs, "exec"), spec)
            st = spec["self_test"]()
            ok = bool(st.get("success"))
            tool_checks.append({
                "check": "adapter_self_test",
                "verdict": "PASS" if ok else "FAIL",
                "details": st.get("diagnostics", ""),
            })
        except Exception as exc:  # noqa: BLE001
            tool_checks.append({
                "check": "adapter_self_test",
                "verdict": "FAIL",
                "details": f"{type(exc).__name__}: {exc}",
            })

        # 3. role.md allowlist
        allowed = security_guard.get_allowed_tools(subagent)
        tool_checks.append({
            "check": "role_allowlist",
            "verdict": "PASS" if tool_name.lower() in allowed else "FAIL",
            "details": f"{subagent}/role.md: {'bor' if tool_name.lower() in allowed else 'yo`q'}",
        })

        # 6. fallback chizig'i (app yo'q deb majburlab)
        original = app_adapter.check_app_status
        try:
            app_adapter.check_app_status = lambda _app_id: {"installed": False}
            res = tools.tool_creative_base(tool=tool_name, project="audit fallback check")
            ok = (
                isinstance(res, dict)
                and res.get("tool") == fallback
                and res.get("app_used") == "fallback"
                and "success" in res
            )
            tool_checks.append({
                "check": "fallback_chain",
                "verdict": "PASS" if ok else "FAIL",
                "details": f"fallback={res.get('tool')}, app_used={res.get('app_used')}, success={res.get('success')}",
            })
        except Exception as exc:  # noqa: BLE001
            tool_checks.append({
                "check": "fallback_chain",
                "verdict": "FAIL",
                "details": f"{type(exc).__name__}: {exc}",
            })
        finally:
            app_adapter.check_app_status = original

        verdict = "PASS" if all(c["verdict"] == "PASS" for c in tool_checks) else "FAIL"
        checks_by_tool[tool_name] = {"verdict": verdict, "checks": tool_checks}
        results.append((tool_name, verdict))

    # Token/auth model
    token_src = app_adapter.creative_token_source()
    state_path = app_adapter._engine_state_file_path()
    state_marker = None
    try:
        with open(state_path, encoding="utf-8") as fh:
            state_marker = json.load(fh).get("creative_token_borrowed")
    except Exception:  # noqa: BLE001
        state_marker = None

    token_checks = [
        {
            "check": "creative_token_source",
            "verdict": "PASS" if token_src.get("source") == "config/api_token" else "FAIL",
            "details": json.dumps(token_src, ensure_ascii=False),
        },
        {
            "check": "engine_state_marker",
            "verdict": "PASS" if state_marker is True else "FAIL",
            "details": f"creative_token_borrowed={state_marker} ({state_path})",
        },
    ]

    # Real app detection (informational)
    real_apps = {}
    for app_id in {v[1] for v in CREATIVE_TOOLS.values()}:
        st = app_adapter.check_app_status(app_id)
        real_apps[app_id] = {"installed": st.get("installed"), "exe_path": st.get("exe_path")}

    global_verdict = "PASS"
    if any(v == "FAIL" for _, v in results):
        global_verdict = "FAIL"
    if any(c["verdict"] == "FAIL" for c in token_checks):
        global_verdict = "FAIL"

    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "auditor": "verify_creative_suite.py (Inspector-style audit)",
        "verdict": global_verdict,
        "tools": checks_by_tool,
        "token_model": {"verdict": "PASS" if all(c["verdict"] == "PASS" for c in token_checks) else "FAIL", "checks": token_checks},
        "real_app_detection": real_apps,
    }


def write_report(report: dict) -> None:
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    json_path = os.path.join(EVIDENCE_DIR, "report.json")
    md_path = os.path.join(EVIDENCE_DIR, "report.md")
    with open(json_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    lines = [
        "# Creative Suite — Inspector Audit Hisoboti",
        "",
        f"- **Sana:** {report['generated_at']}",
        f"- **Auditor:** {report['auditor']}",
        f"- **Yakuniy verdict:** **{report['verdict']}**",
        "",
        "## Tool tekshiruvlari",
        "",
        "| Tool | Verdict |",
        "|---|---|",
    ]
    for tool_name, info in report["tools"].items():
        lines.append(f"| `{tool_name}` | {info['verdict']} |")
    lines += ["", "## Har bir tool tafsiloti", ""]
    for tool_name, info in report["tools"].items():
        lines.append(f"### `{tool_name}` — {info['verdict']}")
        for c in info["checks"]:
            lines.append(f"- {c['check']}: **{c['verdict']}** — {c['details']}")
        lines.append("")
    lines += ["## Token model", ""]
    for c in report["token_model"]["checks"]:
        lines.append(f"- {c['check']}: **{c['verdict']}** — {c['details']}")
    lines += ["", "## Real ilovalar aniqlanishi (informatsion)", ""]
    for app_id, info in report["real_app_detection"].items():
        lines.append(f"- {app_id}: installed={info['installed']} — {info.get('exe_path')}")
    lines.append("")
    with open(md_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print("Wrote:", json_path)
    print("Wrote:", md_path)


def main() -> int:
    report = audit()
    write_report(report)
    for tool_name, info in report["tools"].items():
        print(f"{tool_name}: {info['verdict']}")
        for c in info["checks"]:
            if c["verdict"] != "PASS":
                print(f"   FAIL {c['check']}: {c['details']}")
    print(f"token_model: {report['token_model']['verdict']}")
    print(f"GLOBAL VERDICT: {report['verdict']}")
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
