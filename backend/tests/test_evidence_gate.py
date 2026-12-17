"""Yakuniy PASS dalil darvozasi uchun regressiya testlari.

Bu testlar tuzatishdan OLDIN yiqilardi: agent o'z VERDICT matniga ishonib
PASS olardi, fayl yo'q/eskisi bor bo'lsa ham.
"""
import hashlib
import json
import os
import random
import struct
import time

import pytest
from PIL import Image

import evidence_gate


def _png(path, width=1280, height=720):
    """Deterministik shovqinli rasm: bir xil gradient Linux'da 1 KB'gacha

    siqilib, gate'dagi hajm chegaralaridan (10 000 B) yiqilardi — CI run
    47836481573. Shovqin siqilmaydi, hajm OS/Pillow'ga bog'liq bo'lmaydi.
    """
    rng = random.Random(width * 7919 + height)
    img = Image.frombytes("RGB", (width, height), rng.randbytes(width * height * 3))
    img.save(path, "PNG")
    return path


def test_small_real_image_is_valid(tmp_path):
    """64x64 rasm ham haqiqiy artefakt — 128px chegarasi uni rad etmasligi kerak."""
    path = _png(tmp_path / "small.png", 64, 64)
    result = evidence_gate._validate_image_artifact(str(path))
    assert result["valid"], result["issues"]
    assert result["width"] == 64 and result["height"] == 64


def _glb(path):
    doc = {
        "asset": {"version": "2.0"},
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "materials": [{"name": "metal"}],
        "accessors": [
            {"count": 3, "type": "VEC3", "componentType": 5126},
            {"count": 3, "type": "SCALAR", "componentType": 5123},
        ],
    }
    json_chunk = json.dumps(doc).encode("utf-8")
    # tools.check_goal 1 KB dan kichik modelni rad etadi — haqiqiy GLB ham
    # shundan katta bo'ladi, shuning uchun test faylini shunga mos qilamiz.
    json_chunk += b" " * max(1200 - len(json_chunk), (4 - len(json_chunk) % 4) % 4)
    json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)
    bin_chunk = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0) + struct.pack("<3H", 0, 1, 2)
    bin_chunk += b"\0" * ((4 - len(bin_chunk) % 4) % 4)
    total = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)
    with open(path, "wb") as fh:
        fh.write(b"glTF" + struct.pack("<II", 2, total))
        fh.write(struct.pack("<I", len(json_chunk)) + b"JSON" + json_chunk)
        fh.write(struct.pack("<I", len(bin_chunk)) + b"BIN\0" + bin_chunk)
    return path


@pytest.fixture
def task_ws(tmp_path):
    ws = tmp_path / "sculptor"
    ws.mkdir()
    return ws


def _finalize(ws, claim="PASS", evidence=None, goal="3D model yarat: robot"):
    return evidence_gate.finalize_task("task_gate_01", claim, evidence or {}, goal, str(ws))


def _review_ok(ws, task_id="task_gate_01", score=8.0):
    """92.4: vizual tanqid yozuvi (o'tish balli) — gate buni talab qiladi."""
    dest = ws / "evidence" / task_id
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "visual_review.json").write_text(
        json.dumps({"score": score, "verdict": "accept", "defects": []}), encoding="utf-8"
    )


def test_agent_claim_without_artifacts_is_not_pass(task_ws):
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    result = _finalize(task_ws, evidence={"evidence": "Humanoid robot rendered, GLB 201808 bytes, 60 meshes"})
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "render" in result["evidence"] and "model" in result["evidence"]


def test_text_evidence_does_not_mistake_render_png_for_model(task_ws):
    """Matnda PNG avval, GLB keyin tilga olinishi modelni PNG qilib qo'ymasin."""
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    _review_ok(task_ws)
    _png(task_ws / "render_snapshot.png")
    _png(task_ws / "render_three_quarter.png")
    _glb(task_ws / "birdhouse.glb")
    text = (
        "Render: render_snapshot.png (1920x1080), render_three_quarter.png. "
        "GLB model: birdhouse.glb (2724 triangles, 55 meshes). VERDICT: PASS"
    )
    result = _finalize(task_ws, evidence=text)
    assert result["status"] == "PASS", result
    dest = task_ws / "evidence" / "task_gate_01"
    assert (dest / "model.glb").is_file()
    assert not (dest / "model.png").exists()
    report = json.loads((dest / "report.json").read_text(encoding="utf-8"))
    assert report["artifacts"]["model"]["source"].endswith(".glb")
    assert report["model_validation"]["triangles"] >= 1


def test_browser_screenshot_url_is_not_treated_as_disk_artifact(task_ws):
    """Brauzer skrinshoti URL bo'ladi; uni 3D render fayli deb tekshirish xato."""
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    _review_ok(task_ws)
    result = _finalize(
        task_ws,
        goal="Saytga kirib skrinshot ol",
        evidence={
            "screenshot": "https://example.com/shot.png",
            "target_url": "https://example.com",
            "evidence": "Skrinshot olindi",
        },
    )
    assert result["status"] != "NEEDS_INSPECTION", result
    assert "render:" not in result["evidence"]


def test_verified_render_and_glb_pass_and_copy_fresh_evidence(task_ws):
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    _review_ok(task_ws)
    render = _png(task_ws / "robot.png")
    view_side = _png(task_ws / "robot_side.png")
    model = _glb(task_ws / "robot.glb")
    result = _finalize(task_ws, evidence={"render": str(render), "views": [str(view_side)],
                                          "model": str(model), "evidence": "robot tayyor"})
    assert result["status"] == "PASS", result
    dest = task_ws / "evidence" / "task_gate_01"
    assert (dest / "render.png").is_file()
    assert (dest / "model.glb").is_file()
    report = json.loads((dest / "report.json").read_text(encoding="utf-8"))
    assert report["verdict"] == "PASS"
    assert len(report["views"]) == 2, report["views"]
    assert report["quality"]["views"] == 2
    assert (dest / "view_1.png").is_file() and (dest / "view_2.png").is_file()
    assert report["artifacts"]["model"]["size"] == os.path.getsize(model)
    assert report["model_validation"]["triangles"] >= 1
    assert hashlib.sha256(model.read_bytes()).hexdigest() == report["artifacts"]["model"]["sha256"]
    assert "sha256" in result["evidence"]


def test_history_artifact_is_rejected_as_current_evidence(task_ws):
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    render = _png(task_ws / "robot.png")
    old = task_ws / "history" / "old_task"
    old.mkdir(parents=True)
    model = _glb(old / "robot.glb")
    result = _finalize(task_ws, evidence={"render": str(render), "model": str(model)})
    assert result["status"] == "NEEDS_INSPECTION"
    assert "history" in result["evidence"]


def test_fixture_hash_is_blacklisted(task_ws):
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    render = _png(task_ws / "robot.png")
    model = _glb(task_ws / "robot.glb")
    fixture_dir = task_ws / "evidence"
    fixture_dir.mkdir(exist_ok=True)
    (fixture_dir / ".fixture_hashes").write_text(
        hashlib.sha256(render.read_bytes()).hexdigest() + "\n", encoding="utf-8"
    )
    result = _finalize(task_ws, evidence={"render": str(render), "model": str(model)})
    assert result["status"] == "NEEDS_INSPECTION"
    assert "fixturasi" in result["evidence"]


def test_stale_artifact_from_before_task_start_is_rejected(task_ws):
    render = _png(task_ws / "old_cube.png")
    stale_ns = time.time_ns() - 30_000_000_000
    os.utime(render, ns=(stale_ns, stale_ns))
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    model = _glb(task_ws / "robot.glb")
    result = _finalize(task_ws, evidence={"render": str(render), "model": str(model)})
    assert result["status"] == "NEEDS_INSPECTION"
    assert "oldin" in result["evidence"]


def test_needs_inspection_never_becomes_pass(task_ws):
    result = _finalize(task_ws, claim="NEEDS_INSPECTION", evidence="qo'shimcha tekshiruv kerak")
    assert result["status"] == "NEEDS_INSPECTION"
    assert result["status"] != "PASS"


def test_path_traversal_evidence_is_rejected(task_ws):
    outside = task_ws.parent / "secret.png"
    _png(outside)
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    model = _glb(task_ws / "robot.glb")
    result = _finalize(task_ws, evidence={"render": str(outside), "model": str(model)})
    assert result["status"] == "NEEDS_INSPECTION"


def test_invalid_task_id_rejected(task_ws):
    with pytest.raises(ValueError):
        evidence_gate.finalize_task("../../bad", "PASS", {}, "3d model", str(task_ws))


def test_scout_text_only_pass_is_rejected(tmp_path):
    """Scout matn-only PASS berolmasin: skrinshot majburiy."""
    ws = tmp_path / "scout"
    ws.mkdir()
    evidence_gate.mark_task_start("task_scout_01", str(ws))
    result = evidence_gate.finalize_task(
        "task_scout_01", "PASS", {"evidence": "DuckDuckGo natijalari topildi"},
        "Qidiruv: OpenCode arxitekturasi", str(ws),
    )
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "skrinshot" in result["evidence"]


def test_scout_screenshot_is_copied_as_evidence(tmp_path):
    ws = tmp_path / "scout"
    ws.mkdir()
    _png(ws / "opencode_search.png")
    evidence_gate.mark_task_start("task_scout_02", str(ws))
    result = evidence_gate.finalize_task(
        "task_scout_02", "PASS",
        {"screenshot": "opencode_search.png", "evidence": "natija topildi"},
        "Qidiruv: OpenCode arxitekturasi", str(ws),
    )
    assert result["status"] == "PASS", result
    assert (ws / "evidence" / "task_scout_02" / "render.png").is_file()


def test_inst_figma_screenshot_is_copied_as_evidence(tmp_path):
    """Figma instrumenti ham vizual natija: preview evidence/ ga nusxalanadi."""
    ws = tmp_path / "inst_figma"
    ws.mkdir()
    _png(ws / "inst_figma_preview.png", 1440, 900)
    evidence_gate.mark_task_start("task_figma_01", str(ws))
    result = evidence_gate.finalize_task(
        "task_figma_01", "PASS",
        {"screenshot": "inst_figma_preview.png", "evidence": "lokal SVG dizayn"},
        "Fintech dashboard 1440x900, sidebar va chart", str(ws),
    )
    assert result["status"] == "PASS", result
    assert (ws / "evidence" / "task_figma_01" / "render.png").is_file()


def test_inst_figma_without_preview_is_not_pass(tmp_path):
    ws = tmp_path / "inst_figma"
    ws.mkdir()
    evidence_gate.mark_task_start("task_figma_02", str(ws))
    result = evidence_gate.finalize_task(
        "task_figma_02", "PASS", {"evidence": "spec yaratildi"},
        "Fintech dashboard 1440x900", str(ws),
    )
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "skrinshot" in result["evidence"]


def _text(path, body):
    path.write_text(body, encoding="utf-8")
    return path


def _gif(path):
    frames = [Image.new("RGB", (360, 240), (i * 25 % 255, 40, 180)) for i in range(8)]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=80, loop=0)
    return path


def test_painter_text_only_pass_is_rejected(tmp_path):
    """Painter matn bilan PASS ololmasin: haqiqiy rasm majburiy."""
    ws = tmp_path / "painter"
    ws.mkdir()
    evidence_gate.mark_task_start("task_painter_01", str(ws))
    result = evidence_gate.finalize_task(
        "task_painter_01", "PASS", {"evidence": "Rangli tekstura tayyor"},
        "Rangli tekstura pattern yarat", str(ws),
    )
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "rasm" in result["evidence"]


def test_painter_image_is_copied_into_evidence(tmp_path):
    ws = tmp_path / "painter"
    ws.mkdir()
    image = _png(ws / "texture.png", 512, 512)
    evidence_gate.mark_task_start("task_painter_02", str(ws))
    result = evidence_gate.finalize_task(
        "task_painter_02", "PASS",
        {"image": str(image), "evidence": "ko'k-yashil tekstura"},
        "Rangli tekstura pattern yarat", str(ws),
    )
    assert result["status"] == "PASS", result
    dest = ws / "evidence" / "task_painter_02"
    assert (dest / "image.png").is_file()


def test_inst_image_empty_screenshot_uses_copied_image(tmp_path):
    """Bo'sh `screenshot` maydoni haqiqiy rasmni bloklamasin."""
    ws = tmp_path / "inst_image"
    ws.mkdir()
    image = _png(ws / "gen.png", 640, 480)
    evidence_gate.mark_task_start("task_inst_image_01", str(ws))
    result = evidence_gate.finalize_task(
        "task_inst_image_01", "PASS",
        {"image": str(image), "screenshot": "", "evidence": "qizil doira"},
        "640x480 png rasm yarat: qizil doira", str(ws),
    )
    assert result["status"] == "PASS", result
    assert (ws / "evidence" / "task_inst_image_01" / "image.png").is_file()


def test_animator_requires_real_animation(tmp_path):
    ws = tmp_path / "animator"
    ws.mkdir()
    evidence_gate.mark_task_start("task_anim_01", str(ws))
    result = evidence_gate.finalize_task(
        "task_anim_01", "PASS", {"evidence": "Animatsiya tayyor"},
        "Harakatlanuvchi obyekt animatsiyasi", str(ws),
    )
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "GIF/MP4" in result["evidence"]

    evidence_gate.mark_task_start("task_anim_02", str(ws))
    gif = _gif(ws / "animation.gif")
    result = evidence_gate.finalize_task(
        "task_anim_02", "PASS",
        {"animation": str(gif), "evidence": "8 kadrli animatsiya"},
        "Harakatlanuvchi obyekt animatsiyasi", str(ws),
    )
    assert result["status"] == "PASS", result
    assert (ws / "evidence" / "task_anim_02" / "animation.gif").is_file()


def test_notion_filler_is_rejected_and_real_draft_copied(tmp_path):
    ws = tmp_path / "notion"
    ws.mkdir()
    blocks = _text(ws / "blocks.json", '{"blocks": [{"type": "paragraph"}]}')
    filler = _text(ws / "filler.md", "Bu qoralama matni.\n## Bo'lim\n- bir\n- ikki")
    evidence_gate.mark_task_start("task_notion_01", str(ws))
    result = evidence_gate.finalize_task(
        "task_notion_01", "PASS",
        {"draft": str(filler), "blocks": str(blocks), "evidence": "qoralama"},
        "Loyiha rejasi qoralamasi", str(ws),
    )
    assert result["status"] == "NEEDS_INSPECTION", result

    evidence_gate.mark_task_start("task_notion_02", str(ws))
    draft = _text(
        ws / "draft.md",
        "Loyiha rejasi\n\nMaqsad: Conduit subagentlarini sifatli natijalar berishga o'rgatish.\n\n"
        "## Bosqichlar\n1. Dalil darvozasini kuchaytirish.\n2. Natijalarni tekshirish.\n\n"
        "## Keyingi qadam\n- [ ] Testlarni yashil qilish\n- [ ] E2E tekshiruv",
    )
    blocks = _text(ws / "blocks2.json", '{"blocks": [{"type": "paragraph"}]}')
    result = evidence_gate.finalize_task(
        "task_notion_02", "PASS",
        {"draft": str(draft), "blocks": str(blocks), "evidence": "mazmunli qoralama"},
        "Loyiha rejasi qoralamasi", str(ws),
    )
    assert result["status"] == "PASS", result
    assert (ws / "evidence" / "task_notion_02" / "draft.md").is_file()
    assert (ws / "evidence" / "task_notion_02" / "blocks.json").is_file()


def test_sentinel_requires_security_report(tmp_path):
    ws = tmp_path / "sentinel"
    ws.mkdir()
    evidence_gate.mark_task_start("task_sentinel_01", str(ws))
    result = evidence_gate.finalize_task(
        "task_sentinel_01", "PASS", {"evidence": "Skan yakunlandi"},
        "Xavfsizlik skanini o'tkaz", str(ws),
    )
    assert result["status"] == "NEEDS_INSPECTION", result

    evidence_gate.mark_task_start("task_sentinel_02", str(ws))
    report = _text(
        ws / "security_scan_report.json",
        '{"files_scanned": 12, "score": 91, "findings": []}',
    )
    result = evidence_gate.finalize_task(
        "task_sentinel_02", "PASS",
        {"report": str(report), "evidence": "12 fayl skanlandi"},
        "Xavfsizlik skanini o'tkaz", str(ws),
    )
    assert result["status"] == "PASS", result
    copied = ws / "evidence" / "task_sentinel_02" / "security_scan.json"
    assert copied.is_file()
    assert json.loads(copied.read_text(encoding="utf-8"))["files_scanned"] == 12


def test_sentinel_report_prose_with_critical_is_not_failure(tmp_path):
    """Skanerlash topilmalari ('critical', 'error') vazifa xatosi emas.

    Sentinel agentining matni tabiiy ravishda topilmalarni sanaydi. Valid
    hisobot fayli mavjud bo'lsa, matndagi so'zlar emas, hisobot hal qilishi kerak.
    """
    ws = tmp_path / "sentinel"
    ws.mkdir()
    evidence_gate.mark_task_start("task_sentinel_03", str(ws))
    report = _text(
        ws / "security_scan_report.json",
        '{"files_scanned": 225, "score": 91, '
        '"findings": [{"severity": "critical", "message": "error: third-party"}]}',
    )
    prose = (
        "root: {\"critical\": 190, \"high\": 2}\n"
        "error: missing actual joplin markdown importer menu [critical] clones/rea\n"
        f"Artifact: {report}\nVERDICT: PASS"
    )
    result = evidence_gate.finalize_task(
        "task_sentinel_03", "PASS", prose,
        "Loyiha ildizini xavfsizlik skaneridan o'tkaz", str(ws),
    )
    assert result["status"] == "PASS", result
    assert (ws / "evidence" / "task_sentinel_03" / "security_scan.json").is_file()


def test_inspector_nested_capture_is_found_and_copied(tmp_path):
    ws = tmp_path / "inspector"
    capture_dir = ws / ".agent-studio" / "captures"
    capture_dir.mkdir(parents=True)
    evidence_gate.mark_task_start("task_inspector_01", str(ws))
    capture = _png(capture_dir / "screenshot_123.png", 1280, 720)
    report = ws / "inspector_report.md"
    report.write_text(
        "# Inspector hisoboti\n\n"
        "Tekshiruv: backend /api/health 200, frontend 3000 200, konsol xatosi yo'q.\n"
        "Skrinshot: 1280x720, sahifa sarlavhasi to'g'ri, asosiy bo'limlar yuklandi.\n"
        "Topilma: kritik xato yo'q; kichik vizual siljishlar qayd etildi.\n"
        "Keyingi qadam: vizual regressiya testini davom ettirish.",
        encoding="utf-8",
    )
    result = evidence_gate.finalize_task(
        "task_inspector_01", "PASS",
        {"report": str(report), "evidence": f"UI skrinshot {capture.name}"},
        "Frontend UI tekshiruvi", str(ws),
    )
    assert result["status"] == "PASS", result
    assert (ws / "evidence" / "task_inspector_01" / "render.png").is_file()
    assert (ws / "evidence" / "task_inspector_01" / "report.md").is_file()


def test_super_agent_alias_requires_real_report(tmp_path):
    """Kernel `super_agent` nomli workspace beradi; gate uni `superagent`
    deb bilishi shart, aks holda hisobotsiz bo'sh PASS o'tib ketadi."""
    ws = tmp_path / "super_agent"
    ws.mkdir()
    evidence_gate.mark_task_start("task_super_01", str(ws))
    empty = evidence_gate.finalize_task(
        "task_super_01", "PASS", {"evidence": "2 bosqich bajarildi"},
        "Salom dunyo MVP", str(ws),
    )
    assert empty["status"] == "NEEDS_INSPECTION", empty
    report = ws / "mission_report_task_super_01.md"
    report.write_text(
        "# Missiya hisoboti\n\n## Bosqichlar\n\n"
        "1. Scout — veb tahlil, haqiqiy skrinshot olindi (1280x720, sha256 hisoblandi).\n"
        "2. Inspector — sifat auditi o'tdi, dalil tasdiqlandi.\n"
        "3. Painter — yakuniy rasm 640x480, ranglar va o'lcham tekshirildi.\n"
        "4. Sentinel — 0 critical, 2 advisory topilma qayd etildi.\n\n"
        "Yakun: barcha bosqichlar haqiqiy fayl dalillari bilan tasdiqlandi.",
        encoding="utf-8",
    )
    ok = evidence_gate.finalize_task(
        "task_super_01", "PASS",
        {"report": str(report), "evidence": "2 bosqich bajarildi"},
        "Salom dunyo MVP", str(ws),
    )
    assert ok["status"] == "PASS", ok
    assert (ws / "evidence" / "task_super_01" / "report.md").is_file()


def test_audit_summary_classifies_without_rewriting():
    """Audit faqat hisobot beradi: tekshirilgan, eski hodisa va noma'lum yozuvlar."""
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "scripts" / "audit_evidence.py"
    spec = importlib.util.spec_from_file_location("audit_evidence_test", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    report = module.summarize([
        {"task_id": "task_ok", "evidence": "PASS: dalil mustaqil tekshirildi", "created_at": "x"},
        {"task_id": "task_c444c18b", "evidence": "PASS: 201808 B", "created_at": "x"},
        {"task_id": "task_old", "evidence": "PASS: matn", "created_at": "x"},
    ])
    assert (report["total"], report["verified"], report["unverified"]) == (3, 1, 2)
    assert report["incident"] is True
    kinds = {item["task_id"]: item["kind"] for item in report["tasks"]}
    assert kinds["task_ok"] == "verified"
    assert kinds["task_c444c18b"] == "incident"
    assert kinds["task_old"] == "unverified"


def test_manifest_combined_paths_are_split(tmp_path):
    """Agent ikki faylni bitta satrda yozsa ("draft.md + blocks.json"),
    ikkalasi ham tekshirilishi shart — notion bench 2026-12-08 shuni ko'rsatdi."""
    ws = tmp_path / "notion"
    task_dir = ws / "tasks" / "task_notion_03"
    task_dir.mkdir(parents=True)
    _text(task_dir / "draft.md", "# Reja\n\n" + "Qadam. " * 40)
    _text(task_dir / "blocks.json", '{"blocks": [{"type": "paragraph"}]}')
    evidence_gate.mark_task_start("task_notion_03", str(ws))
    manifest = 'VERDICT: {"status": "PASS", "deliverables": [{"path": "draft.md + blocks.json"}]}'
    result = evidence_gate.finalize_task(
        "task_notion_03", "PASS",
        {"draft": str(task_dir / "draft.md"), "blocks": str(task_dir / "blocks.json"), "evidence": manifest},
        "Loyiha rejasi qoralamasi", str(ws),
    )
    assert result["status"] == "PASS", result

def test_render_word_alone_is_not_a_3d_task():
    """`render`/`report` so'zi 3D vazifa degani emas (48-bo'lim regressiyasi)."""
    assert evidence_gate._is_3d("Landing sahifa tayyorla, natijani render/report bilan yakunla", None) is False
    assert evidence_gate._is_3d("sayt uchun render qil", "") is False


def test_real_3d_markers_still_require_model():
    assert evidence_gate._is_3d("3D model yarat: robot", None) is True
    assert evidence_gate._is_3d("Blenderda uy modeli, GLB eksport", None) is True

def test_absolute_workspace_root_artifacts_are_accepted(task_ws):
    """Blender fayllarni workspace ILDIZIGA yozadi (tasks/<id>/ emas).

    Bench'da sculptor aynan shunday qildi: cube_preview.glb + render_snapshot.png
    `workspaces/sculptor/` da bor edi, lekin gate ularni "topilmadi" deb rad etdi
    (2026-12-09, DEBUG.md 50-bo'lim).
    """
    _png(task_ws / "render_snapshot.png")
    _png(task_ws / "render_side.png")
    _glb(task_ws / "cube_preview.glb")
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    _review_ok(task_ws)
    evidence = {
        "render": str(task_ws / "render_snapshot.png"),
        "views": [str(task_ws / "render_side.png")],
        "model": str(task_ws / "cube_preview.glb"),
    }
    result = _finalize(task_ws, evidence=evidence)
    assert result["status"] == "PASS", result
