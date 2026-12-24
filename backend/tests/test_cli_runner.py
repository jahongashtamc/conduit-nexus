import sys
import os
import json
import shutil
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from main import app
from engine import cli_runner
import tools

client = TestClient(app)

def test_engine_config_and_status():
    status = cli_runner.get_engine_status()
    assert "active_engine" in status
    assert "claude_code" in status["engines"]
    assert "agy" in status["engines"]
    # Claude code faqat o'rnatilgan bo'lsa mavjud — CI'da u yo'q, shuning uchun
    # shartli skip (xato bilan o'lish traceback'da ochiq DB connection'ni
    # ushlab qoladi va keyingi testlarga "database is locked" beradi).
    if shutil.which("claude") is None:
        pytest.skip("claude CLI o'rnatilmagan muhit (CI)")
    assert status["engines"]["claude_code"]["available"] is True

def _node_tools_available() -> bool:
    """tools.py node skriptlari ishlashi uchun kerakli muhim shartlar."""
    if shutil.which("node") is None:
        return False
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.isdir(os.path.join(backend_dir, "node_modules"))

def test_tools_py_direct_screenshot():
    if not _node_tools_available():
        pytest.skip("node/tools muhiti mavjud emas (CI)")
    plugin_lib = os.path.expanduser(r"~/.gemini/config/plugins/agent-studio-plugin/lib")
    if not os.path.isdir(plugin_lib):
        # tools.tool_screenshot: python yo'li `agent_studio` modulini, node
        # fallback'i esa shu plagin lib ini talab qiladi — plagin bo'lmasa
        # (CI) ikkala yo'l ham ishlamaydi.
        pytest.skip("agent-studio plagini lib yo'q — screenshot node fallback ishlamaydi")
    # Use target site (never localhost:3000 Conduit itself)
    res = tools.tool_screenshot("https://www.google.com")
    assert res.get("success") is True
    assert "screenshot_path" in res
    assert os.path.exists(res["screenshot_path"])

def test_tools_py_direct_check_goal(tmp_path):
    """check_goal dalilsiz PASS bermasligi + haqiqiy fayl bilan PASS berishi."""
    # tool_check_goal ichida node skript (PNG tekshiruv) ishlatiladi —
    # node_modules yo'q muhitda (CI) butun test skip qilinadi.
    if not _node_tools_available():
        pytest.skip("node/tools muhiti mavjud emas (CI)")
    # 1) Mavjud bo'lmagan fayl = PASS bo'lmasligi SHART (dalilsiz PASS qoidasi)
    missing = tools.tool_check_goal("Verify system", '{"screenshot": "test.png", "logs": "clean"}')
    assert missing.get("success") is True
    assert missing.get("verdict") == "FAIL", "Mavjud bo'lmagan dalil PASS bo'lmasligi kerak"

    # 2) Haqiqiy skrinshot fayli bilan PASS
    shot = tmp_path / "evidence.png"
    shot.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 4096)
    evidence = os.path.join(str(tmp_path), "evidence.png").replace("\\", "/")
    res = tools.tool_check_goal("Verify system", '{"screenshot": "%s", "logs": "clean"}' % evidence)
    assert res.get("success") is True
    assert res.get("verdict") == "PASS", res

def test_engine_selection_api():
    """Engine selection must round-trip without destroying the real config."""
    res = client.get("/api/engine/status")
    assert res.status_code == 200
    data = res.json()
    # Faol dvigatel agents.json'dagi istalgan kalit bo'lishi mumkin
    # (universal ro'yxat: agy, opencode, crush, claude_code, codex_cli, ...).
    assert data["active_engine"] in data.get("engines", {}), (
        f"faol dvigatel '{data['active_engine']}' agents.json'da yo'q"
    )

    # Remember what the machine is actually configured to use, switch it, then
    # put it back: this endpoint writes config/engine.json for real, and leaving
    # it on claude_code silently broke every later subagent run on this box.
    original = data["active_engine"]
    other = "agy" if original == "claude_code" else "claude_code"
    try:
        res_select = client.post("/api/engine/select", json={"engine": other})
        assert res_select.status_code == 200
        assert res_select.json()["active_engine"] == other
    finally:
        client.post("/api/engine/select", json={"engine": original})

    assert cli_runner.load_engine_config().get("active_engine") == original


def test_engine_selection_creates_missing_engine_json(tmp_path, monkeypatch):
    """dist o'rnatmada config/engine.json yo'q — tanlash 500 emas, faylni yaratadi.

    Ildiz sabab (o'lchandi): `POST /api/engine/select` xom faylni `open()` qilardi;
    dist'da config/engine.json staged emas edi -> FileNotFoundError -> 500
    (dist/Conduit Studio/logs/backend.log, 2026-12-19 21:41).
    """
    target = tmp_path / "config" / "engine.json"
    monkeypatch.setattr(cli_runner, "CONFIG_FILE", str(target))
    res = client.post("/api/engine/select", json={"engine": "agy"})
    assert res.status_code == 200, res.text
    assert res.json()["active_engine"] == "agy"
    assert target.is_file(), "config/engine.json yaratilmadi"
    written = json.loads(target.read_text(encoding="utf-8"))
    assert written["active_engine"] == "agy"
    # Birlashgan konfiguratsiya (agents.json) yozilgan — ro'yxat bo'sh qolmaydi.
    assert "opencode" in written["engines"] and "agy" in written["engines"]

    # Noma'lum dvigatel endi ham 404 (jim 200 emas).
    bad = client.post("/api/engine/select", json={"engine": "yoq_bunday_dvigatel"})
    assert bad.status_code == 404

def test_unauthorized_tool_rejection():
    # Test that security_guard blocks unauthorized tools
    import security_guard
    allowed = security_guard.get_allowed_tools("scout")
    assert "screenshot" in allowed
    assert "interact_web" in allowed
    
    # Unauthorized tool should raise ToolNotPermittedError
    with pytest.raises(security_guard.ToolNotPermittedError):
        security_guard.verify_tool_access("scout", "unauthorized_secret_bypass")
