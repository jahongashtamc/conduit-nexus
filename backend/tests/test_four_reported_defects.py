import asyncio
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import database
import report_generator
from engine import cli_runner, deepx, kernel


def test_swarm_stage_timeout_returns_honest_fail(monkeypatch):
    async def stuck(**kwargs):
        await asyncio.sleep(2)
        return {"status": "PASS", "evidence": "kechikkan PASS"}

    monkeypatch.setattr(kernel, "_swarm_stage_timeout", lambda agent=None: 0.05)
    monkeypatch.setattr(cli_runner, "run_agent_loop", stuck)

    started = time.monotonic()
    result = asyncio.run(kernel.ConduitKernel()._run_stage_attempt(
        "test_timeout_task", "inspector", "audit", 1
    ))
    elapsed = time.monotonic() - started

    assert result["status"] == "FAIL"
    assert "tugamadi" in result["evidence"]
    assert elapsed < 1.5, f"bosqich vaqt chegidan oshib ketdi: {elapsed:.2f}s"


def test_default_swarm_stage_timeout_allows_slow_scout(monkeypatch):
    monkeypatch.delenv("NEXUS_SWARM_STAGE_TIMEOUT", raising=False)
    assert kernel._swarm_stage_timeout() >= 600.0


def test_health_mission_skips_slow_scout():
    stages = kernel.ConduitKernel()._decompose_mission_into_stages(
        "Loyiha holatini tekshir: backend va frontend sog'ligini ko'rib chiq"
    )
    agents = [stage["agent"] for stage in stages]
    # Sog'liq/audit vazifasi vizual emas: vizual dalil talab qiladigan
    # inspector o'rniga JSON dalil beradigan sentinel ishlaydi.
    assert agents == ["sentinel"], agents


def test_web_mission_keeps_scout():
    stages = kernel.ConduitKernel()._decompose_mission_into_stages(
        "example.com saytini ochib skrinshot ol"
    )
    agents = [stage["agent"] for stage in stages]
    assert "scout" in agents, agents


def test_deepsearch_mode_and_query_relevance():
    assert kernel.KernelMode.DEEPSEARCH.value == "deepsearch"
    score = kernel.ConduitKernel._candidate_relevance
    good = score("React query", {"name": "react-query", "repo": "tanstack/query", "description": "React data fetching"})
    bad = score("React query", {"name": "@improbable-eng/grpc-web", "repo": "improbable-eng/grpc-web", "description": "gRPC web client", "stars": 9000})
    assert good > bad, (good, bad)


def test_deepsearch_report_is_written(tmp_path, monkeypatch):
    original = deepx.DeepXAnalyzer

    class TmpAnalyzer(original):
        def __init__(self):
            super().__init__(str(tmp_path))

    monkeypatch.setattr(deepx, "DeepXAnalyzer", TmpAnalyzer)
    citations = [{
        "source_title": "react-query",
        "source_uri": "https://github.com/TanStack/query",
        "relevance_score": 0.9,
    }]
    path = kernel.ConduitKernel._write_deepsearch_report("React query", citations)
    assert os.path.isfile(path), path
    content = open(path, encoding="utf-8").read()
    assert "React query" in content
    assert "react-query" in content


def test_report_finds_existing_task_by_string_id():
    task_id = "test_report_four_" + str(int(time.time() * 1000))
    database.create_task(task_id, "Hisobot testi", "Vazifa matni", "scout")
    try:
        md = report_generator.generate_task_markdown_report(task_id)
        assert "topilmadi" not in md.lower()
        assert task_id in md
        assert "Vazifa matni" in md
    finally:
        database.purge_test_tasks((task_id,))
