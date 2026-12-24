"""Creative suite (AE / DaVinci / Premiere / Maya / Photoshop) subagent-tool integration testlari.

Uch equivod: registry ro'yxati, adapter self-test, role.md allowlist, UCTI fallback chizgani,
engine token borligini tekshiradi. Real ilovalar o'rnatilmagan — faqat fallback (Blender/FFmpeg/PIL)
ishlanadi.
"""

import json
import os
import sys
from pathlib import Path

import pytest

# Konduit backend katalogi sys.pathga.
TESTS_DIR = os.path.abspath(os.path.dirname(__file__))
BACKEND_DIR = os.path.abspath(os.path.join(TESTS_DIR, ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)
ROOT_DIR = os.path.abspath(os.path.join(BACKEND_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import tools  # noqa: E402
import app_adapter  # noqa: E402

REGISTRY_PATH = os.path.join(ROOT_DIR, "tools", "registry.json")
SUBAGENTS_DIR = os.path.join(ROOT_DIR, "subagents")
SKILLS_DIR = os.path.join(ROOT_DIR, "skills")


# ---------------------------------------------------------------------------
# Yordamchi
# ---------------------------------------------------------------------------
def load_registry() -> dict:
    with open(REGISTRY_PATH, encoding="utf-8") as f:
        return json.load(f)


REGISTRY = load_registry()
TOOLS = REGISTRY["tools"]

CREATIVE_TOOLS = {
    "ae_motion": ("animator", "ae", "anim_render"),
    "resolve_timeline": ("editor", "davinci", "video_render"),
    "premiere_cut": ("editor", "premiere", "video_render"),
    "maya_rig": ("sculptor", "maya", "blender_headless_exec"),
    "maya_anim": ("animator", "maya", "blender_headless_exec"),
    "ps_image_edit": ("painter", "ps", "gen_image"),
}


# ---------------------------------------------------------------------------
# 1. Registry
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("tool_name", sorted(CREATIVE_TOOLS))
def test_registry_entry_exists(tool_name):
    assert tool_name in TOOLS, f"{tool_name} ro'yxatda mavjud emas"

@pytest.mark.parametrize("tool_name", sorted(CREATIVE_TOOLS))
def test_registry_entry_fields(tool_name):
    entry = TOOLS[tool_name]
    expected_subagent, expected_app, expected_fallback = CREATIVE_TOOLS[tool_name]
    assert entry["assigned_subagent"] == expected_subagent
    assert entry["status"] == "active"
    assert entry["inspector_passed"] is True
    assert entry["adapter_path"] == f"tools/adapters/{tool_name}_adapter.py"
    assert entry["skill_path"].startswith(f"skills/{tool_name}/SKILL.md")
    assert entry["inspector_evidence"]["verdict"] == "PASS"
    checks = entry["inspector_evidence"]["tests"]
    check_names = {c["check"] for c in checks}
    assert {"license_compliance", "file_integrity", "adapter_self_test", "commands_schema"} <= check_names


# ---------------------------------------------------------------------------
# 2. Adapter files exist + self_test passes
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("tool_name", sorted(CREATIVE_TOOLS))
def test_adapter_file_exists(tool_name):
    adapter_path = os.path.join(ROOT_DIR, TOOLS[tool_name]["adapter_path"])
    assert os.path.isfile(adapter_path), adapter_path


@pytest.mark.parametrize("tool_name", sorted(CREATIVE_TOOLS))
def test_adapter_self_test(tool_name):
    adapter_path = os.path.join(ROOT_DIR, TOOLS[tool_name]["adapter_path"])
    spec = {}
    exec(compile(open(adapter_path, encoding="utf-8").read(), adapter_path, "exec"), spec)
    assert spec["TOOL_NAME"] == tool_name
    result = spec["self_test"]()
    assert result["success"] is True


# ---------------------------------------------------------------------------
# 3. role.md allowlist
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("tool_name", sorted(CREATIVE_TOOLS))
def test_role_allowlist(tool_name):
    expected_subagent, _, _ = CREATIVE_TOOLS[tool_name]
    role_path = os.path.join(SUBAGENTS_DIR, expected_subagent, "role.md")
    with open(role_path, encoding="utf-8") as f:
        text = f.read()
    assert tool_name in text, f"{tool_name} {expected_subagent}/role.md da mavjud emas"


# ---------------------------------------------------------------------------
# 4. Skill files exist
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("tool_name", sorted(CREATIVE_TOOLS))
def test_skill_file_exists(tool_name):
    skill_path = os.path.join(ROOT_DIR, TOOLS[tool_name]["skill_path"])
    assert os.path.isfile(skill_path), skill_path


# ---------------------------------------------------------------------------
# 5. UCTI mapping in TOOL_SPECS / main aliases
# ---------------------------------------------------------------------------
def test_tool_specs_creative_tool():
    names = {spec[0] for spec in tools.TOOL_SPECS}
    aliases = {a for spec in tools.TOOL_SPECS for a in spec[1]}
    assert "creative_tool" in names
    assert "creative" in aliases
    assert "ucti" in aliases


# ---------------------------------------------------------------------------
# 6. Fallback chain (real app mavjud emas) — TypeError/ModuleNotFoundError bo'lmasligi kerak
# ---------------------------------------------------------------------------
FALLBACK_OF = {
    "ae_motion": "anim_render",
    "resolve_timeline": "video_render",
    "premiere_cut": "video_render",
    "maya_rig": "blender_headless_exec",
    "maya_anim": "blender_headless_exec",
    "ps_image_edit": "gen_image",
}


@pytest.mark.parametrize("tool_name", sorted(CREATIVE_TOOLS))
def test_creative_base_fallback_no_crash(tool_name, monkeypatch, tmp_path):
    monkeypatch.setattr(app_adapter, "check_app_status", lambda app_id: {"installed": False})
    monkeypatch.setenv("CONDUIT_AGENT", CREATIVE_TOOLS[tool_name][0])
    out = tmp_path / f"{tool_name}_out"

    # Fallback chaqirilishi (real app yo'q). Natija validation xatosi bo'lishi mumkin,
    # ammo ModuleNotFoundError / TypeError bo'lmasin.
    result = tools.tool_creative_base(tool=tool_name, project="test project", output=str(out))
    assert result["success"] is not None
    assert result["tool"] == FALLBACK_OF[tool_name]
    assert result["app_used"] == "fallback"


# ---------------------------------------------------------------------------
# 7. Engine token borrow marker
# ---------------------------------------------------------------------------
def test_creative_token_source_shape():
    src = app_adapter.creative_token_source()
    assert src["source"] == "config/api_token"
    assert isinstance(src["api_token_available"], bool)
    assert src["app_auth_required"] is False


def test_engine_state_has_marker(tmp_path, monkeypatch):
    state_file = tmp_path / "engine_state.json"
    state_file.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(app_adapter, "_engine_state_file_path", lambda: str(state_file))
    res = app_adapter.mark_creative_token_borrowed("animator", "ae_motion")
    assert res["success"] is True
    raw = json.loads(state_file.read_text(encoding="utf-8"))
    assert raw["creative_token_borrowed"] is True
    assert raw["creative_token_borrowed_by"] == "animator"
    assert raw["creative_token_borrowed_tool"] == "ae_motion"
    assert raw["creative_token_source"] == "config/api_token"


# ---------------------------------------------------------------------------
# 8. CLI error format (bu xatolarni oldindan kutilgan, ModuleNotFoundError emas)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("tool_name", sorted(CREATIVE_TOOLS))
def test_cli_creative_tool_runs(tool_name, tmp_path):
    import subprocess
    out = tmp_path / f"{tool_name}_cli_out"
    res = subprocess.run(
        [sys.executable, os.path.join(ROOT_DIR, "backend", "tools.py"), "creative_tool",
         tool_name, "test project", str(out)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
    )
    data = json.loads(res.stdout)
    assert data["success"] is not None
    assert data["tool"] == FALLBACK_OF[tool_name]
    assert data["app_used"] in ("real", "fallback")
