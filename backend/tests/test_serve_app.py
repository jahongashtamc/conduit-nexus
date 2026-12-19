"""`serve.py` (paketlangan ilova supervayzeri) uchun regressiya testlari.

Muhim: `serve` nomi `backend/serve.py` bilan to'qnashadi, shuning uchun modul
fayl yo'li bo'yicha yuklanadi — sys.path tartibiga bog'liq bo'lmasin.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVE_PATH = ROOT / "serve.py"


def _load_serve():
    spec = importlib.util.spec_from_file_location("nexus_serve_under_test", SERVE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"serve.py yuklanmadi: {SERVE_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


serve = _load_serve()


# --------------------------------------------------------------------------- #
# yo'llar
# --------------------------------------------------------------------------- #
def test_app_root_frozen_uses_exe_folder(tmp_path):
    """Frozen build'da config/ va workspaces/ exe yonida bo'ladi, _internal ichida emas."""
    exe = tmp_path / "Conduit Studio" / "Conduit Studio.exe"
    exe.parent.mkdir()
    exe.write_text("", encoding="utf-8")
    assert serve.resolve_app_root(True, str(exe), "e'tiborsiz") == str(exe.parent)


def test_app_root_source_uses_script_folder(tmp_path):
    script = tmp_path / "repo" / "serve.py"
    script.parent.mkdir()
    script.write_text("", encoding="utf-8")
    assert serve.resolve_app_root(False, sys.executable, str(script)) == str(script.parent)


def test_resource_root_prefers_meipass_only_when_frozen():
    assert serve.resolve_resource_root(True, "/tmp/_MEI123", "/apps/studio") == "/tmp/_MEI123"
    assert serve.resolve_resource_root(False, "", "/repo") == "/repo"


def test_token_path_env_override_wins(tmp_path):
    path = serve.token_file_path(str(tmp_path), {"CONDUIT_API_TOKEN_FILE": str(tmp_path / "custom")})
    assert path == str(tmp_path / "custom")


def test_token_path_default_is_config_dir(tmp_path):
    assert serve.token_file_path(str(tmp_path), {}) == os.path.join(str(tmp_path), "config", "api_token")


# --------------------------------------------------------------------------- #
# birinchi ishga tushirish
# --------------------------------------------------------------------------- #
def test_ensure_token_creates_32_byte_hex_token(tmp_path):
    token_file = tmp_path / "config" / "api_token"
    assert serve.ensure_token(str(token_file)) is True
    raw = token_file.read_text(encoding="utf-8")
    assert raw.endswith("\n")
    token = raw.strip()
    assert len(token) == 64 and all(ch in "0123456789abcdef" for ch in token)


def test_ensure_token_never_overwrites_existing(tmp_path):
    token_file = tmp_path / "api_token"
    token_file.write_text("existing\n", encoding="utf-8")
    assert serve.ensure_token(str(token_file)) is False
    assert token_file.read_text(encoding="utf-8") == "existing\n"


def test_ensure_token_replaces_empty_file(tmp_path):
    token_file = tmp_path / "api_token"
    token_file.write_text("", encoding="utf-8")
    assert serve.ensure_token(str(token_file)) is True
    assert len(token_file.read_text(encoding="utf-8").strip()) == 64


def test_ensure_token_leaves_no_temp_files(tmp_path):
    token_file = tmp_path / "config" / "api_token"
    serve.ensure_token(str(token_file))
    leftovers = [p.name for p in token_file.parent.iterdir() if p.name != "api_token"]
    assert leftovers == []


def test_ensure_layout_creates_dirs_and_token(tmp_path, monkeypatch):
    monkeypatch.delenv("CONDUIT_API_TOKEN_FILE", raising=False)
    layout = serve.ensure_layout(str(tmp_path))
    for key in ("config", "logs", "workspaces"):
        assert os.path.isdir(layout[key])
    assert layout["token_created"] is True
    assert os.path.isfile(layout["token"])


def test_ensure_layout_is_idempotent(tmp_path, monkeypatch):
    monkeypatch.delenv("CONDUIT_API_TOKEN_FILE", raising=False)
    serve.ensure_layout(str(tmp_path))
    second = serve.ensure_layout(str(tmp_path))
    assert second["token_created"] is False


# --------------------------------------------------------------------------- #
# portlar
# --------------------------------------------------------------------------- #
def test_classify_port_free(monkeypatch):
    monkeypatch.setattr(serve, "port_open", lambda *a, **k: False)
    assert serve.classify_port(8000, lambda: True) == "free"


def test_classify_port_ready(monkeypatch):
    monkeypatch.setattr(serve, "port_open", lambda *a, **k: True)
    assert serve.classify_port(8000, lambda: True) == "ready"


def test_classify_port_blocked_means_foreign_program(monkeypatch):
    """Port band, lekin health javob bermaydi — bu begona dastur, aniq xato."""
    monkeypatch.setattr(serve, "port_open", lambda *a, **k: True)
    assert serve.classify_port(8000, lambda: False) == "blocked"


def test_backend_ready_requires_marker(monkeypatch):
    monkeypatch.setattr(serve, "port_open", lambda *a, **k: True)
    monkeypatch.setattr(serve, "http_get", lambda *a, **k: (200, '{"service": "Conduit API"}'))
    assert serve.backend_ready() is True
    monkeypatch.setattr(serve, "http_get", lambda *a, **k: (200, '{"service": "boshqa"}'))
    assert serve.backend_ready() is False
    monkeypatch.setattr(serve, "http_get", lambda *a, **k: (401, ""))
    assert serve.backend_ready() is False


def test_frontend_ready_accepts_redirect(monkeypatch):
    monkeypatch.setattr(serve, "port_open", lambda *a, **k: True)
    monkeypatch.setattr(serve, "http_get", lambda *a, **k: (307, ""))
    assert serve.frontend_ready() is True
    monkeypatch.setattr(serve, "http_get", lambda *a, **k: (500, ""))
    assert serve.frontend_ready() is False


def test_proxy_ready_requires_backend_marker(monkeypatch):
    monkeypatch.setattr(serve, "http_get", lambda *a, **k: (200, '{"service": "Conduit API"}'))
    assert serve.proxy_ready() is True
    monkeypatch.setattr(serve, "http_get", lambda *a, **k: (502, ""))
    assert serve.proxy_ready() is False


# --------------------------------------------------------------------------- #
# buyruqlar
# --------------------------------------------------------------------------- #
def test_frontend_command_prefers_bundled_server_js():
    command = serve.frontend_command("/dist/node/node.exe", "/dist/frontend")
    # server.js papkada yo'q — `.next` ham yo'q — shuning uchun None
    assert command is None


def test_frontend_command_uses_standalone_server(tmp_path):
    frontend = tmp_path / "frontend"
    frontend.mkdir()
    (frontend / "server.js").write_text("// next", encoding="utf-8")
    command = serve.frontend_command("/dist/node/node.exe", str(frontend))
    assert command == ["/dist/node/node.exe", "server.js"]


def test_frontend_command_dev_mode_uses_next_dev():
    command = serve.frontend_command("/node", "/frontend", dev=True)
    assert command is not None
    assert command[1:] == ["next", "dev", "-p", str(serve.FRONTEND_PORT)]


def test_frontend_command_without_build_is_none(tmp_path, monkeypatch):
    monkeypatch.setattr(serve.shutil, "which", lambda name: None)
    assert serve.frontend_command(None, str(tmp_path)) is None


def test_service_env_strips_python_path_and_sets_token(monkeypatch, tmp_path):
    monkeypatch.setenv("PYTHONPATH", "/leaked/site-packages")
    monkeypatch.setenv("CONDUIT_API_TOKEN_FILE", str(tmp_path / "token"))
    env = serve.service_env()
    assert "PYTHONPATH" not in env
    assert env["CONDUIT_API_TOKEN_FILE"] == str(tmp_path / "token")
    assert env["CONDUIT_API"] == serve.BACKEND_URL


def test_resolve_node_prefers_bundled(tmp_path):
    bundled = tmp_path / "node"
    bundled.mkdir()
    exe_name = "node.exe" if os.name == "nt" else "node"
    (bundled / exe_name).write_text("", encoding="utf-8")
    assert serve.resolve_node(str(tmp_path)) == str(bundled / exe_name)


# --------------------------------------------------------------------------- #
# rejimlar
# --------------------------------------------------------------------------- #
def test_print_config_outputs_json(capsys):
    assert serve.main(["--print-config"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["backend_port"] == serve.BACKEND_PORT
    assert payload["version"] == serve.VERSION
    for key in ("app_root", "frontend_dir", "token_file"):
        assert payload[key]


def test_version_mode(capsys):
    assert serve.main(["--version"]) == 0
    assert capsys.readouterr().out.strip() == serve.VERSION


def test_check_fails_when_backend_missing(tmp_path, monkeypatch, capsys):
    """Backend papkasi yo'q bo'lsa --check halol 1 qaytaradi (soxta PASS yo'q)."""
    monkeypatch.setattr(serve, "BACKEND_DIR", str(tmp_path / "yoq"))
    monkeypatch.setattr(serve, "ensure_layout", lambda: {"token_created": False})
    assert serve.run_check() == 1
    payload = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert payload["ok"] is False and "error" in payload


def test_check_fails_on_foreign_port(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(serve, "BACKEND_DIR", str(tmp_path))
    monkeypatch.setattr(serve, "ensure_layout", lambda: {"token_created": False})
    monkeypatch.setattr(serve, "classify_port", lambda port, ready: "blocked")
    assert serve.run_check() == 1
    payload = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert payload["ok"] is False


# --------------------------------------------------------------------------- #
# tarqatish shartnomasi (build fayllari)
# --------------------------------------------------------------------------- #
def test_next_config_has_standalone_output():
    config = (ROOT / "frontend" / "next.config.js").read_text(encoding="utf-8")
    assert "output: 'standalone'" in config


def test_build_script_exists_and_stages_node():
    script = (ROOT / "scripts" / "build_app.py").read_text(encoding="utf-8")
    assert "stage_node" in script and "server.js" in script
    assert "--check" in script  # smoke test haqiqiy exe'ni ishga tushiradi


def test_build_script_stages_engine_config():
    """dist'da config/engine.json + empty_mcp.json bo'lishi shart.

    Usiz packaged ilovada `POST /api/engine/select` 500 bo'lgan va opencode
    `fallback_models` zanjiri hamda claude `--mcp-config` fayli yo'q edi.
    """
    script = (ROOT / "scripts" / "build_app.py").read_text(encoding="utf-8")
    assert "CONFIG_STAGE_FILES" in script
    assert '"engine.json"' in script and '"empty_mcp.json"' in script
    # Maxfiy api_token dist'ga ko'chirilmaydi (har o'rnatma o'zi yaratadi).
    assert "api_token" not in script.split("CONFIG_STAGE_FILES", 1)[1].split("\n", 1)[0]


def test_build_script_stages_cli_shim():
    """dist/bin/conduit(.bat) -> `Conduit Studio.exe --cli` (terminal `conduit list`)."""
    script = (ROOT / "scripts" / "build_app.py").read_text(encoding="utf-8")
    assert "def stage_cli" in script and "stage_cli()" in script
    assert "conduit.bat" in script and "--cli" in script


def test_spec_bundles_winpty_binaries_and_cli_module():
    """Frozen PTY uchun winpty exe'lari va `--cli` uchun conduit moduli PYZ'da."""
    spec = (ROOT / "Conduit Studio.spec").read_text(encoding="utf-8")
    assert 'collect_data_files("winpty")' in spec
    assert "datas=WINPTY_DATAS" in spec
    assert '"conduit"' in spec
    assert "SPECPATH" in spec.split("pathex=[", 1)[1].split("]", 1)[0]


def test_serve_cli_mode_dispatches_to_conduit(monkeypatch, tmp_path):
    """`serve.main(["--cli", ...])` conduit.main() ga uzatadi va argv'ni tiklaydi."""
    monkeypatch.syspath_prepend(str(ROOT))
    monkeypatch.setenv("CONDUIT_ROOT", str(tmp_path))
    import conduit

    seen: list[list[str]] = []
    monkeypatch.setattr(conduit, "main", lambda: seen.append(list(sys.argv)))
    before = list(sys.argv)
    rc = serve.main(["--cli", "list", "--json"])
    assert rc == 0
    assert seen == [["conduit", "list", "--json"]]
    assert sys.argv == before
    assert conduit.ROOT_DIR == str(tmp_path)


def test_conduit_cli_root_can_be_overridden(tmp_path, monkeypatch):
    """Frozen rejimda conduit.py ildizi `CONDUIT_ROOT` orqali beriladi (api_token topilsin)."""
    monkeypatch.setenv("CONDUIT_ROOT", str(tmp_path))
    spec_obj = importlib.util.spec_from_file_location("conduit_root_probe", ROOT / "conduit.py")
    if spec_obj is None or spec_obj.loader is None:
        raise RuntimeError("conduit.py yuklanmadi")
    module = importlib.util.module_from_spec(spec_obj)
    spec_obj.loader.exec_module(module)
    assert module.ROOT_DIR == str(tmp_path)


def test_spec_collects_backend_entrypoint():
    spec = (ROOT / "Conduit Studio.spec").read_text(encoding="utf-8")
    assert '"main"' in spec
    assert "pathex=[BACKEND_DIR, SPECPATH]" in spec  # SPECPATH: conduit.py (--cli) uchun
    assert 'name="Conduit Studio"' in spec


# --------------------------------------------------------------------------- #
# --stop xavfsizligi (faqat o'z jarayonlari)
# --------------------------------------------------------------------------- #
class _FakeConn:
    def __init__(self, port, pid):
        self.status = "LISTEN"
        self.pid = pid
        self.laddr = type("Addr", (), {"port": port})()
        self.raddr = None


def _fake_psutil(monkeypatch, connections, cmdlines):
    import types

    killed: list[int] = []
    process_by_pid = {}

    class _Process:
        def __init__(self, pid):
            self.pid = pid

        def cmdline(self):
            return cmdlines[self.pid]

        def kill(self):
            killed.append(self.pid)

    class _Error(Exception):
        pass

    module = types.SimpleNamespace(
        CONN_LISTEN="LISTEN",
        Error=_Error,
        net_connections=lambda kind=None: connections,
        Process=lambda pid: process_by_pid.setdefault(pid, _Process(pid)),
        # Supervisor o'ldirish yo'li `process_iter` ni ham chaqiradi — fake'da bo'sh.
        process_iter=lambda attrs=None: [],
    )
    monkeypatch.setitem(sys.modules, "psutil", module)
    return killed


def test_stop_kills_only_our_backend_and_frontend(monkeypatch):
    connections = [
        _FakeConn(serve.BACKEND_PORT, 111),
        _FakeConn(serve.FRONTEND_PORT, 222),
        _FakeConn(serve.BACKEND_PORT, 333),  # bizniki emas
    ]
    cmdlines = {
        111: ["Conduit Studio.exe", "--backend"],
        222: ["node", "server.js"],
        333: ["nginx.exe"],
    }
    killed = _fake_psutil(monkeypatch, connections, cmdlines)
    assert serve.kill_own_processes() == 0
    assert sorted(killed) == [111, 222]


def test_stop_leaves_foreign_process_alone(monkeypatch):
    connections = [_FakeConn(serve.BACKEND_PORT, 999)]
    killed = _fake_psutil(monkeypatch, connections, {999: ["postgres.exe", "-D", "data"]})
    serve.kill_own_processes()
    assert killed == []


def test_stop_ignores_other_ports(monkeypatch):
    connections = [_FakeConn(1433, 555)]
    killed = _fake_psutil(monkeypatch, connections, {555: ["sqlservr.exe"]})
    serve.kill_own_processes()
    assert killed == []


# --------------------------------------------------------------------------- #
# A4: bitta instansiya qoidasi
# --------------------------------------------------------------------------- #

def test_run_app_refuses_when_instance_lock_busy(monkeypatch):
    """Ikkinchi nusxa portlarni ko'tarmasdan, exit=2 bilan chiqadi."""
    serve = _load_serve()
    monkeypatch.setattr(serve, "acquire_instance_lock", lambda app_dir=None: False)
    assert serve.run_app() == 2


def test_instance_lock_is_exclusive_across_processes(tmp_path):
    """Qulf boshqa jarayonni to'sadi; bo'shatilgach o'sha jarayon kira oladi."""
    import subprocess

    serve = _load_serve()
    serve.release_instance_lock()
    assert serve.acquire_instance_lock(str(tmp_path)) is True
    try:
        probe = (
            "import importlib.util, sys\n"
            f"spec = importlib.util.spec_from_file_location('s', r'{SERVE_PATH}')\n"
            "module = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(module)\n"
            f"sys.exit(3 if not module.acquire_instance_lock(r'{tmp_path}') else 0)\n"
        )
        blocked = subprocess.run([sys.executable, "-c", probe], capture_output=True, timeout=120)
        assert blocked.returncode == 3, blocked.stderr.decode("utf-8", "replace")[-400:]
    finally:
        serve.release_instance_lock()

    freed = subprocess.run([sys.executable, "-c", probe], capture_output=True, timeout=120)
    assert freed.returncode == 0, freed.stderr.decode("utf-8", "replace")[-400:]


# --------------------------------------------------------------------------- #
# 92.14: begona token bilan "ready" backend/frontendni qabul qilmaslik
# --------------------------------------------------------------------------- #
def test_backend_accepts_our_token_sends_header(monkeypatch, tmp_path):
    token_file = tmp_path / "api_token"
    token_file.write_text("tok-123\n", encoding="utf-8")
    monkeypatch.setattr(serve, "token_file_path", lambda *a, **k: str(token_file))
    seen = {}

    def fake_get(url, timeout=2.5, headers=None):
        seen["url"] = url
        seen["headers"] = headers or {}
        return (200, '{"subagents": []}')

    monkeypatch.setattr(serve, "http_get", fake_get)
    assert serve.backend_accepts_our_token() is True
    assert seen["url"].endswith("/api/subagents")
    assert seen["headers"].get("x-conduit-token") == "tok-123"


def test_backend_accepts_our_token_false_on_401(monkeypatch, tmp_path):
    token_file = tmp_path / "api_token"
    token_file.write_text("tok-123", encoding="utf-8")
    monkeypatch.setattr(serve, "token_file_path", lambda *a, **k: str(token_file))
    monkeypatch.setattr(serve, "http_get", lambda *a, **k: (401, ""))
    assert serve.backend_accepts_our_token() is False


def test_start_backend_refuses_foreign_token_reuse(monkeypatch):
    """Portdagi Nexus backend tokeni boshqa bo'lsa — reuse qilmaydi, aniq xato beradi."""
    monkeypatch.setattr(serve, "classify_port", lambda *a, **k: "ready")
    monkeypatch.setattr(serve, "backend_accepts_our_token", lambda: False)
    logs = []
    monkeypatch.setattr(serve, "log", lambda message: logs.append(message))
    assert serve.start_backend() is False
    assert any("tokeni boshqa" in item for item in logs)


def test_start_backend_reuses_same_token_backend(monkeypatch):
    monkeypatch.setattr(serve, "classify_port", lambda *a, **k: "ready")
    monkeypatch.setattr(serve, "backend_accepts_our_token", lambda: True)
    logs = []
    monkeypatch.setattr(serve, "log", lambda message: logs.append(message))
    assert serve.start_backend() is True
    assert any("allaqachon ishlayapti" in item for item in logs)


def test_start_frontend_refuses_dead_proxy_reuse(monkeypatch):
    monkeypatch.setattr(serve, "classify_port", lambda *a, **k: "ready")
    monkeypatch.setattr(serve, "proxy_ready", lambda: False)
    logs = []
    monkeypatch.setattr(serve, "log", lambda message: logs.append(message))
    assert serve.start_frontend() is False
    assert any("proksisi" in item for item in logs)
