"""Test muhiti sozlamalari.

Conduit kodi asyncio-ga asoslangan: `engine/deepsearch.py` `asyncio.gather`
ishlatadi, `engine/cli_runner.py` `asyncio.create_subprocess_exec` chaqiradi.
anyio standart bo'yicha backend plaginini tanlaydi va trio ham o'rnatilgan
bo'lsa trio'da ham ishlatadi - trio'da asyncio.gather mavjud emas, shu sabab
testlar "coroutine was never awaited" bilan yiqilardi.

Production kodi o'zgartirilmaydi; test muhiti asyncio bilan qotiriladi.
"""

import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Testlar ishlab chiqarish bazasi/workspace'iga yozmasligi uchun muhit
# testlar yig'ilishidan oldin ajratiladi (database moduli shu vaqtda o'qiladi).
_RUNTIME_ROOT = pathlib.Path(tempfile.mkdtemp(prefix="conduit_tests_"))
os.environ.setdefault("CONDUIT_DB_PATH", str(_RUNTIME_ROOT / "conduit.db"))
os.environ.setdefault("CONDUIT_RESEARCH_ROOT", str(_RUNTIME_ROOT / "research_root"))
# Repo-guard (A1): sayt ombori ham repo ichida bo'lmasin — `tool_build_site` nusxasi va
# `site_store` default ildizi shu yerga yozilsin, aks holda testlar `static/sites/zafar-osh-markazi/`
# ni qayta yozib guard'ni qizartiradi (o'lchangan: site.json `created_at` yangilanardi).
_SITES_ROOT = _RUNTIME_ROOT / "sites"
_SITES_ROOT.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("CONDUIT_SITES_ROOT", str(_SITES_ROOT))
# Registr fayllari ham repo ichida yozilmasin: testlar `apps.json` va
# `subagents/<id>/app.json` ni qayta yozadi (repo-guard A1 tripi). Nusxalar vaqtinchalik
# ildizga ko'chiriladi, env orqali modullar shu yo'lni ko'radi.
_DATA_ROOT = _RUNTIME_ROOT / "registry"
shutil.copytree(pathlib.Path(__file__).resolve().parents[2] / "subagents", _DATA_ROOT / "subagents")
shutil.copy2(pathlib.Path(__file__).resolve().parents[2] / "apps.json", _DATA_ROOT / "apps.json")
os.environ.setdefault("CONDUIT_APPS_JSON", str(_DATA_ROOT / "apps.json"))
os.environ.setdefault("CONDUIT_SUBAGENTS_ROOT", str(_DATA_ROOT / "subagents"))

# --------------------------------------------------------------------------- #
# A1 (wave 88): repo-guard — testlar repo fayllarini o'zgartirmasligi shart.
# O'lchangan hodisa: `backend/static/sites/zafar-osh-markazi/*` test yugurishida
# ikki marta qayta yozilgan edi. Endi sessiya oxirida farq bo'lsa exit=1.
# --------------------------------------------------------------------------- #
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_REPO_SNAPSHOT: list[str] | None = None

# Guard qo'shimcha tekshiradigan papkalar: git stat-keshiga ishonmasdan, mazmun
# bo'yicha digest olinadi. Jonli backend (masalan `serve.py`) test paytida saytni
# qayta yozsa ham ushlanadi.
_GUARD_DIRS = ("backend/static/sites",)


def _tree_digest(relative_dirs: tuple[str, ...] = _GUARD_DIRS) -> list[str]:
    rows: list[str] = []
    for rel in relative_dirs:
        base = _REPO_ROOT / rel
        if not base.is_dir():
            continue
        digest = hashlib.sha1()
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            digest.update(str(path.relative_to(_REPO_ROOT)).replace("\\", "/").encode("utf-8"))
            try:
                digest.update(path.read_bytes())
            except OSError:
                digest.update(b"<unreadable>")
        rows.append(f"tree:{rel}:{digest.hexdigest()}")
    return rows


def _git_fingerprint() -> list[str]:
    """Repo holatining barmoq izi: status + numstat + muhim papkalar digesti.

    Har bo'lim har doim kamida bitta qator beradi: toza daraxtda `<clean>` sentinel, git
    xatosida esa `error:git:<buyruq>:<rc>` (jim o'chib qolmasligi uchun). Sentinel faqat
    muvaffaqiyatli buyruqdan keyin qo'shiladi — git umuman ishlamasa, buni soxta "toza"
    ko'rinishga aylantirmaymiz.
    """
    rows: list[str] = []
    for args in (["status", "--porcelain"], ["diff", "--numstat"]):
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=str(_REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
        except (OSError, subprocess.SubprocessError):
            rows.append(f"error:git:{args[0]}:unavailable")
            break
        if result.returncode != 0:
            rows.append(f"error:git:{args[0]}:{result.returncode}")
            break
        entries = [line for line in result.stdout.splitlines() if line.strip()]
        if entries:
            rows.extend(f"{args[0]}:{args[1]}:{line}" for line in entries)
        else:
            rows.append(f"{args[0]}:{args[1]}:<clean>")
    rows.extend(_tree_digest())
    return sorted(rows)


def _snapshot_diff(before: list[str], after: list[str]) -> list[str]:
    """Sessiya davomida paydo bo'lgan yangi o'zgarishlar."""
    return sorted(set(after) - set(before))


def pytest_sessionstart(session):  # noqa: ARG001 - hook imzosi
    global _REPO_SNAPSHOT
    _REPO_SNAPSHOT = _git_fingerprint()


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001 - hook imzosi
    if _REPO_SNAPSHOT is None:
        return
    added = _snapshot_diff(_REPO_SNAPSHOT, _git_fingerprint())
    if not added:
        return
    print("\n[repo-guard] Testlar repo fayllarini o'zgartirdi (ruxsat etilmagan):")
    for line in added[:20]:
        print(f"   {line}")
    print("[repo-guard] Sababni topib, conftest izolyatsiyasini tuzating.")
    session.exitstatus = 1

# API token testlarda qat'iy belgilanadi: `security.load_token()` env'ni
# birinchi o'qiydi, shuning uchun `main` import qilinishidan oldin qo'yilishi
# shart. Live backend subprocess ham shu env'ni meros oladi.
TEST_API_TOKEN = "conduit-test-token-0123456789"
os.environ["CONDUIT_API_TOKEN"] = TEST_API_TOKEN
# 62-bo'lim: testlarda tashqi LLM chaqirilmaydi (tez va deterministik).
os.environ.setdefault("CONDUIT_SITE_COPY", "0")
# 64-bo'lim: testlarda tarmoqqa chiqmaymiz - kod SVG rasmlari ishlatiladi.
os.environ.setdefault("CONDUIT_SITE_IMAGES", "code")
os.environ.setdefault("CONDUIT_TESTING", "1")


def _install_auth_shims() -> None:
    """Test mijozlariga tokenni avtomatik qo'shadi.

    Ishlab chiqarish protokoli o'zgarmaydi: HTTP'da `X-Conduit-Token`
    sarlavhasi, WS'da birinchi `{"type": "auth"}` xabari. 17 ta test fayli
    `TestClient(app)` ni modul darajasida yaratadi; ularni birma-bir
    o'zgartirish o'rniga shim qo'llanadi. Auth'ni tekshiradigan testlar
    `authenticate=False` yoki bo'sh sarlavha bilan shimni chetlab o'tadi.
    """
    from fastapi.testclient import TestClient as FastAPITestClient
    from starlette.testclient import TestClient as StarletteTestClient

    if getattr(FastAPITestClient, "_conduit_auth_shim", False):
        # Modul ikki nom bilan import qilinsa (tests.conftest + conftest),
        # shim ikkinchi marta o'ralib, cheksiz rekursiya bergan edi.
        return

    original_init = StarletteTestClient.__init__

    def init_with_token(self, *args, **kwargs):
        headers = dict(kwargs.pop("headers", {}) or {})
        headers.setdefault("X-Conduit-Token", TEST_API_TOKEN)
        original_init(self, *args, headers=headers, **kwargs)

    StarletteTestClient.__init__ = init_with_token

    original_ws_connect = FastAPITestClient.websocket_connect

    class AuthedWebSocket:
        def __init__(self, context) -> None:
            self._context = context

        def __enter__(self):
            ws = self._context.__enter__()
            ws.send_json({"type": "auth", "token": TEST_API_TOKEN})
            ack = ws.receive_json()
            if ack.get("type") != "auth_ok":
                raise AssertionError(f"WS auth_ok kutilgan edi, olindi: {ack!r}")
            return ws

        def __exit__(self, *exc_info):
            return self._context.__exit__(*exc_info)

    def ws_connect(self, *args, **kwargs):
        authenticate = kwargs.pop("authenticate", True)
        context = original_ws_connect(self, *args, **kwargs)
        return AuthedWebSocket(context) if authenticate else context

    FastAPITestClient.websocket_connect = ws_connect
    FastAPITestClient._conduit_auth_shim = True


_install_auth_shims()


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


# YAGONA izolyatsiya: barcha yoziladigan ildizlar vaqtinchalik papkaga
# ko'chiriladi. Eski `restore_generated_data_files` fayllarni "asliga"
# qaytarardi — bu foydalanuvchi o'zgartirishlarini jim yo'q qilardi.
@pytest.fixture(scope="session", autouse=True)
def isolated_runtime():
    import app_adapter
    import database
    import memory_manager
    import site_store
    import user_memory
    import workspace_manager

    root = _RUNTIME_ROOT
    workspaces = root / "workspaces"
    screenshots = root / "screenshots"
    memory_dir = root / "memory"
    research_root = root / "research_root"
    inputs_dir = workspaces / "_inputs"
    sites_root = root / "sites"
    for path in (workspaces, screenshots, memory_dir, research_root, inputs_dir, sites_root):
        path.mkdir(parents=True, exist_ok=True)

    # API testlari loyiha xotirasining boshlang'ich mazmuniga tayanadi.
    # Uni nusxalaymiz: o'qish real seed'ni ko'radi, yozish esa faqat temp'ga tushadi.
    project_memory = pathlib.Path(__file__).resolve().parents[2] / "memory"
    if project_memory.is_dir():
        for item in project_memory.iterdir():
            if item.is_file():
                shutil.copy2(item, memory_dir / item.name)

    saved = {
        "db": database.DB_PATH,
        "db_env": os.environ.get("CONDUIT_DB_PATH"),
        "research_env": os.environ.get("CONDUIT_RESEARCH_ROOT"),
        "task_env": os.environ.get("CONDUIT_TASK_STARTED_AT"),
        "app_ws": app_adapter.WORKSPACES_ROOT,
        "app_shots": app_adapter.STATIC_SCREENSHOTS,
        "mgr_ws": workspace_manager.WORKSPACES_ROOT,
        "mgr_inputs": workspace_manager.INPUTS_ROOT,
        "site_root": site_store.default_root,
        "memory_dir": memory_manager.MEMORY_DIR,
        "user_db": user_memory.DB_PATH,
    }
    database.DB_PATH = str(root / "conduit.db")
    os.environ["CONDUIT_DB_PATH"] = database.DB_PATH
    os.environ["CONDUIT_RESEARCH_ROOT"] = str(research_root)
    os.environ["CONDUIT_TASK_STARTED_AT"] = str(time.time())
    app_adapter.WORKSPACES_ROOT = str(workspaces)
    app_adapter.STATIC_SCREENSHOTS = str(screenshots)
    workspace_manager.WORKSPACES_ROOT = str(workspaces)
    workspace_manager.INPUTS_ROOT = str(inputs_dir)
    # Testlar hech qachon repo `backend/static/sites` ga yozmasligi shart
    # (o'lchangan: bir test haqiqiy saytni qayta generatsiya qilgan).
    setattr(site_store, "default_root", lambda: str(sites_root))
    memory_manager.MEMORY_DIR = str(memory_dir)
    user_memory.DB_PATH = str(root / "user_memory.db")
    database.init_db()
    try:
        yield root
    finally:
        for key, value in saved.items():
            if key in ("db", "app_ws", "app_shots", "mgr_ws", "mgr_inputs", "site_root", "memory_dir", "user_db"):
                target = {
                    "db": "DB_PATH", "app_ws": "WORKSPACES_ROOT",
                    "app_shots": "STATIC_SCREENSHOTS", "mgr_ws": "WORKSPACES_ROOT",
                    "mgr_inputs": "INPUTS_ROOT", "site_root": "default_root",
                    "memory_dir": "MEMORY_DIR", "user_db": "DB_PATH",
                }[key]
                module = {
                    "db": database, "app_ws": app_adapter, "app_shots": app_adapter,
                    "mgr_ws": workspace_manager, "mgr_inputs": workspace_manager,
                    "site_root": site_store,
                    "memory_dir": memory_manager,
                    "user_db": user_memory,
                }[key]
                setattr(module, target, value)
            else:
                env_key = {
                    "db_env": "CONDUIT_DB_PATH", "research_env": "CONDUIT_RESEARCH_ROOT",
                    "task_env": "CONDUIT_TASK_STARTED_AT",
                }[key]
                if value is None:
                    os.environ.pop(env_key, None)
                else:
                    os.environ[env_key] = value
        shutil.rmtree(root, ignore_errors=True)


# Byudjet testlari resurs jadvaliga yozadi. Haqiqiy ish jarayonida yig'ilgan
# tokenlar keyingi testlarda "limit tugadi" deb noto'g'ri bloklashi mumkin.
# Har bir testdan oldin/so'ng jadvallarni tiklaymiz — testlar mustaqil bo'ladi.
@pytest.fixture(scope="session")
def resource_state_backup(isolated_runtime):
    import database

    database.init_db()
    con = database.get_connection()
    ledger = con.execute("SELECT * FROM resource_ledger").fetchall()
    settings = con.execute("SELECT * FROM resource_settings").fetchall()
    con.close()
    yield ledger, settings
    con = database.get_connection()
    con.execute("DELETE FROM resource_ledger")
    con.executemany("INSERT INTO resource_ledger VALUES (?,?,?,?,?,?,?,?,?)", ledger)
    con.execute("DELETE FROM resource_settings")
    con.executemany("INSERT INTO resource_settings VALUES (?,?,?,?,?)", settings)
    con.commit()
    con.close()


def _reset_resource_state():
    import database

    con = database.get_connection()
    con.execute("DELETE FROM resource_ledger")
    con.execute("DELETE FROM resource_settings")
    con.execute(
        "INSERT INTO resource_settings (id, max_budget_usd, max_tokens, is_blocked, block_reason) "
        "VALUES (1, 10.0, 500000, 0, NULL)"
    )
    con.commit()
    con.close()


@pytest.fixture(autouse=True)
def isolate_resource_state(resource_state_backup):
    _reset_resource_state()
    yield
    _reset_resource_state()


class LiveBackend(str):
    """Test-server manzili (oddiy `str`) + uning baza fayli (`db_path`).

    `str` bo'lgani uchun `env["CONDUIT_API"] = live_backend` kabi mavjud
    ishlatishlar o'zgarmaydi; `db_path` esa serverning O'Z bazasini ko'rsatadi,
    shuning uchun test qatorni to'g'ri bazaga yozib, CLI orqali o'qiy oladi.
    """

    db_path: str

    def __new__(cls, api_base: str, db_path: str) -> "LiveBackend":
        obj = super().__new__(cls, api_base)
        obj.db_path = db_path
        return obj


@pytest.fixture(scope="module")
def live_backend(tmp_path_factory):
    """CLI testlari uchun haqiqiy backend'ni BO'SH portda ko'taradi.

    `conduit.py status/list` HTTP orqali ishlaydi. Avval bu testlar tirik
    serverga tayanardi: CI'da hech kim uni ko'tarmagani uchun "Connection
    refused" bilan yiqilardi, lokalda esa tasodifan ochiq studiya serveriga
    ulanardi — natija muhitga bog'liq edi. Endi test o'zi toza server
    ko'taradi (tasodifiy bo'sh portda, 8000'dagi studiyaga tegmaydi) va
    oxirida o'chiradi.

    Server ALOHIDA baza faylida ishlaydi (`db_path`), shuning uchun u test
    jarayoni bilan bir xil SQLite fayliga yozmaydi.

    Scope ATAYLAB `module`: sessiya bo'yi tirik uvicorn keyingi testlarga
    ta'sir qilmaydi (CI'da 24 ta ketma-ket `database is locked` ERROR
    kuzatilgan — run 45984826851). Faqat shu fixture'ni ishlatadigan modul
    ichida yashaydi va modul tugashi bilan o'chadi.
    """
    import socket
    import subprocess
    import sys
    import time
    import urllib.error
    import urllib.request

    backend_dir = pathlib.Path(__file__).resolve().parents[1]

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    api_base = f"http://127.0.0.1:{port}"

    def _healthy() -> bool:
        try:
            with urllib.request.urlopen(f"{api_base}/api/health", timeout=1.5) as resp:
                return resp.status == 200
        except (urllib.error.URLError, OSError):
            return False

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(backend_dir) + os.pathsep + env.get("PYTHONPATH", "")
    # Test-server ALOHIDA baza faylida ishlaydi. Avval test jarayoni va
    # uvicorn bir xil SQLite fayliga (conduit.db, WAL) yozardi: Windows'da bu
    # `database is locked` beradi va keyingi 24 ta test ERROR bo'lib yiqiladi
    # (o'lchangan: CI run 45984826851, 24% da F + 24 E). `--lifespan off`
    # ham saqlanadi: startup hook tirik vazifalarni BLOCKED qilmasligi kerak.
    server_db = str(tmp_path_factory.mktemp("live_server") / f"conduit_test_{port}.db")
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(server_db + suffix)
        except OSError:
            pass
    env["CONDUIT_DB_PATH"] = server_db
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn", "main:app",
            "--host", "127.0.0.1", "--port", str(port), "--lifespan", "off",
        ],
        cwd=str(backend_dir),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.time() + 60
        while time.time() < deadline:
            if proc.poll() is not None:
                pytest.skip(f"backend ko'tarilmadi (exit {proc.returncode})")
            if _healthy():
                break
            time.sleep(0.4)
        else:
            pytest.skip("backend 60 soniyada javob bermadi")
        yield LiveBackend(api_base, server_db)
    finally:
        # Avval serverni to'xtatamiz, keyin uning baza faylini o'chiramiz —
        # teskari tartibda Windows faylni ochiq ushlab qoladi.
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(server_db + suffix)
            except OSError:
                pass
