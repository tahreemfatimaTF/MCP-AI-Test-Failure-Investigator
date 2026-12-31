"""Offline tests. The MCP server is real (stdio subprocess); only the model is replaced."""
import json
import sys
import tomllib
from pathlib import Path

import pytest
from mcp import Client

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import investigator as inv  # noqa: E402
import mcp_server  # noqa: E402


async def _session():
    async with Client(inv.SERVER) as client:
        names = {t.name for t in (await client.list_tools()).tools}
        bad = [await client.call_tool("get_failure_log", {"log_id": value}) for value in
               ("../../README.md", "/etc/passwd", "C:\\Windows\\win.ini", "checkout_pool_timeout.log", "")]
        return names, bad


def test_server_lists_tools_and_rejects_everything_off_the_allowlist():
    names, bad = inv.run_async(_session())
    assert names == {"list_failure_logs", "get_failure_log", "search_knowledge_base"}
    assert all(r.is_error for r in bad)
    assert all("allowlist" in r.content[0].text for r in bad)


def test_allowlisted_files_are_synthetic_and_inside_data_folder():
    for path in mcp_server.ALLOWED_LOGS.values():
        assert path.resolve().is_relative_to(ROOT / "data" / "logs")
        assert path.read_text(encoding="utf-8").startswith("[SYNTHETIC]")


@pytest.mark.parametrize("log_id,article", [
    ("checkout_pool_timeout", "KB-001"), ("login_stale_element", "KB-002"), ("invoice_timezone", "KB-003")])
def test_evidence_over_mcp_ranks_the_right_article_first(log_id, article):
    evidence = inv.gather_evidence(log_id)
    assert evidence["articles"][0]["id"] == article
    assert [t["tool"] for t in evidence["trace"]] == ["get_failure_log", "search_knowledge_base"]


def test_unrelated_query_matches_nothing():
    assert mcp_server.search_knowledge_base("zebra umbrella")["articles"] == []


def test_investigate_feeds_retrieved_evidence_to_the_model_and_filters_citations():
    seen = {}

    def fake_llm(messages, schema):
        seen["prompt"] = messages[1]["content"]
        return json.dumps({"summary": "s", "recommended_fixes": ["f"], "likely_causes": [
            {"cause": "pool", "confidence": "high", "evidence_refs": ["L6", "KB-001", "KB-999"]}]})

    report = inv.investigate("checkout_pool_timeout", llm=fake_llm)
    assert "QueuePool limit" in seen["prompt"] and "KB-001" in seen["prompt"]
    assert report["analysis"]["likely_causes"][0]["evidence_refs"] == ["L6", "KB-001"]
    assert report["analysis"]["rejected_refs"] == ["KB-999"]


def test_analysis_without_retrieved_evidence_is_refused():
    raw = json.dumps({"summary": "s", "recommended_fixes": ["f"], "likely_causes": [
        {"cause": "guess", "confidence": "low", "evidence_refs": ["KB-999"]}]})
    with pytest.raises(ValueError):
        inv.validate(raw, {"L1": "text"})


def test_dashboard_is_bound_to_localhost():
    config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert config["server"]["address"] == "127.0.0.1"


def test_dashboard_renders_a_report(monkeypatch):
    from streamlit.testing.v1 import AppTest
    raw = json.dumps({"summary": "Pool ran out", "recommended_fixes": ["Close sessions"], "likely_causes": [
        {"cause": "Pool exhausted", "confidence": "high", "evidence_refs": ["L6"]}]})
    real = inv.investigate
    monkeypatch.setattr(inv, "investigate", lambda log_id: real(log_id, llm=lambda m, s: raw))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.sidebar.button[0].click().run()
    assert not app.exception and not app.error
    assert "Pool exhausted" in [t.value for t in app.text]
