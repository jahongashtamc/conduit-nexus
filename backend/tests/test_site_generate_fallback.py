"""92.14: sayt generatsiyasi — LLM matn qatlami zaxira engine bilan ishlashi va brend/slug.

Ildiz sabab (DEBUG 92.14):
- `site_copy._run_engine` Windows'da `cmd /c <opencode.CMD>` orqali qo'shtirnoqli
  katta prompt yuborardi: cmd.exe uni buzib "Не удалось найти указанный файл"
  bilan qaytarardi → matn qatlami HAR DOIM yiqilib, sayt shablon bilan chiqardi.
- Faol engine (opencode) kvotasi tugaganda zaxira engine (agy) umuman sinalmasdi.
- Brend talabda yo'q bo'lsa `parse_site_brief` shablon brendini ("Zafar Osh
  Markazi") qaytarardi: kofe so'ragan odam "Zafar Osh Markazi" saytini olardi;
  slug ham shablon brendidan olinib, turli bizneslar bitta papkaga yozilardi.
"""
from __future__ import annotations

import json
import os

import pytest

import site_builder
import site_copy


# ------------------------------------------------------------------ fallback


def test_run_engine_with_fallback_tries_next_engine(monkeypatch):
    cfg = {"active_engine": "opencode", "engines": {"opencode": {}, "agy": {}}}
    from engine import cli_runner

    monkeypatch.setattr(cli_runner, "load_engine_config", lambda: cfg)
    monkeypatch.setattr(cli_runner, "_fallback_candidates", lambda c, a: ["agy"])
    calls = []

    def fake_run(prompt, timeout=None, engine_key=None):
        calls.append(engine_key)
        if engine_key == "opencode":
            raise RuntimeError("Engine xato kodi 1: quota")
        return '{"brand": "Kofe Hikoyasi"}'

    monkeypatch.setattr(site_copy, "_run_engine", fake_run)
    out = site_copy._run_engine_with_fallback("PROMPT")
    assert out == '{"brand": "Kofe Hikoyasi"}'
    assert calls == ["opencode", "agy"]


def test_run_engine_with_fallback_raises_when_all_fail(monkeypatch):
    cfg = {"active_engine": "opencode", "engines": {"opencode": {}}}
    from engine import cli_runner

    monkeypatch.setattr(cli_runner, "load_engine_config", lambda: cfg)
    monkeypatch.setattr(cli_runner, "_fallback_candidates", lambda c, a: [])
    monkeypatch.setattr(site_copy, "_run_engine", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("quota")))
    with pytest.raises(RuntimeError):
        site_copy._run_engine_with_fallback("PROMPT")


def test_generate_copy_uses_fallback_when_no_runner(monkeypatch):
    payload = {
        "brand": "Kofe Hikoyasi", "label": "Kofe", "headline": "Har finjonda yangi ta'm",
        "subhead": "Kundalik yangi qovurilgan kofe.", "primary": "Menyu", "secondary": "Buyurtma",
        "stats": [["10+", "tur"], ["100%", "arabika"], ["5 daq", "tayyor"], ["4.9", "baho"]],
        "features": [["sparkles", "Yangi don", "Har kuni qovuriladi."],
                     ["clock", "Tez", "Besh daqiqada tayyor."],
                     ["leaf", "Tabiiy", "Qo'shimchasiz."]],
        "showcase": [["Espresso", "Kuchli"], ["Latte", "Yumshoq"], ["Mocha", "Shirin"]],
        "quote": {"text": "Mazali kofe", "author": "Ali", "role": "Mehmon"},
        "faq": [["Qayerda?", "Markazda"], ["Yetkazish?", "Bor"], ["To'lov?", "Karta"]],
    }
    monkeypatch.setattr(site_copy, "_run_engine_with_fallback", lambda prompt: json.dumps(payload))
    brief = site_builder.parse_site_brief("kofe uchun sayt yarat, menyu bilan")
    copy = site_copy.generate_copy("kofe uchun sayt yarat, menyu bilan", brief)
    assert copy and copy["brand"] == "Kofe Hikoyasi" and copy["source"] == "llm"


# ------------------------------------------------------------- engine command


@pytest.mark.skipif(os.name != "nt", reason="Windows .cmd shim yo'li")
def test_engine_command_resolves_cmd_shim_to_native_exe(monkeypatch, tmp_path):
    """`.cmd` shim ichidagi .exe topilib, to'g'ridan-to'g'ri chaqirilishi kerak (cmd /c emas)."""
    from engine import cli_runner

    shim_dir = tmp_path / "npm"
    exe_dir = shim_dir / "node_modules" / "@opencode" / "cli" / "bin"
    exe_dir.mkdir(parents=True)
    exe = exe_dir / "opencode.exe"
    exe.write_bytes(b"MZ")
    shim = shim_dir / "opencode.cmd"
    shim.write_text(
        '@ECHO off\r\nSET dp0=%~dp0\r\n"%dp0%\\node_modules\\@opencode\\cli\\bin\\opencode.exe"   %*\r\n',
        encoding="utf-8",
    )
    cfg = {"active_engine": "opencode", "engines": {"opencode": {"binary": "opencode"}}}
    monkeypatch.setattr(cli_runner, "load_engine_config", lambda: cfg)
    monkeypatch.setattr(cli_runner, "resolve_engine",
                        lambda c, k=None: ("opencode", {"model": "opencode/big-pickle"}, "opencode", ""))
    import site_copy as sc

    monkeypatch.setattr("shutil.which", lambda name: str(shim) if name == "opencode" else None)
    cmd = sc._engine_command('katta prompt: "qo\'shtirnoq" va {JSON}')
    assert cmd, "buyruq bo'sh"
    assert cmd[0].lower().endswith("opencode.exe"), cmd[:3]
    assert "cmd" not in os.path.basename(cmd[0]).lower()
    assert cmd[1] == "run" and "--model" in cmd and cmd[-1].startswith("katta prompt")


# --------------------------------------------------------------- brend / slug


def test_prompt_asks_llm_to_name_brand_when_not_explicit():
    brief = {"brand": "Zafar Osh Markazi", "label": "Restoran", "niche": "restaurant",
             "overrides": {"brand": False}}
    prompt = site_copy.build_prompt("kofe uchun sayt yarat, menyu bilan", brief)
    assert "brend nomi yo'q" in prompt
    assert "BREND: Zafar Osh Markazi" not in prompt


def test_prompt_keeps_explicit_brand():
    brief = {"brand": "Kapitan Coffee", "label": "Kafe", "niche": "restaurant",
             "overrides": {"brand": True}}
    prompt = site_copy.build_prompt("Kapitan Coffee uchun sayt", brief)
    assert "BREND: Kapitan Coffee" in prompt


def test_slug_for_uses_goal_words_when_brand_not_explicit():
    assert site_builder.slug_for("kofe uchun sayt yarat, menyu bilan") == "kofe-menyu"
    assert site_builder.slug_for("menga kafe uchun sayt yarat, menyu bilan") == "kafe-menyu"
    assert site_builder.slug_for("Kapitan Coffee uchun sayt") == "kapitan-coffee"


def test_slug_for_falls_back_when_goal_has_only_stopwords():
    # "menga sayt yarat" — mazmunli so'z yo'q: shablon brendidan slug qoladi
    slug = site_builder.slug_for("menga sayt yarat")
    assert slug and isinstance(slug, str) and len(slug) >= 2


# --------------------------------------------------- tools.py token qidiruvi


def test_mirror_to_backend_finds_token_up_the_tree(tmp_path, monkeypatch):
    """Vazifa papkasidagi tools.py nusxasi config/api_token ni yuqoridan topishi kerak."""
    import httpx

    import tools

    root = tmp_path / "proj"
    (root / "config").mkdir(parents=True)
    (root / "config" / "api_token").write_text("secret-token-123", encoding="utf-8")
    deep = root / "workspaces" / "scout" / "tasks" / "task_x"
    deep.mkdir(parents=True)
    fake_tools = deep / "tools.py"
    fake_tools.write_text("# nusxa\n", encoding="utf-8")

    monkeypatch.setattr(tools, "__file__", str(fake_tools))
    monkeypatch.delenv("CONDUIT_API_TOKEN", raising=False)
    captured = {}

    class _Resp:
        pass

    def fake_post(url, json=None, headers=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers or {}
        return _Resp()

    monkeypatch.setattr(httpx, "post", fake_post)
    tools._mirror_to_backend("https://example.com")
    assert captured["url"].endswith("/api/browser/navigate")
    assert captured["headers"].get("X-Conduit-Token") == "secret-token-123"
