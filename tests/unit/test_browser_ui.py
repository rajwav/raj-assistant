"""Unit tests for Phase 6.2.5: Browser Intelligence UI Layer."""

from io import StringIO
import pytest
from rich.console import Console

from apps.cli.ui import (
    print_browser_dashboard,
    print_fact_check_report,
    print_web_browse_result,
    print_web_research_synthesis,
    print_web_search_results,
)
from core.agents.fact_checker import FactCheckerAgent
from core.agents.models import BrowserTaskResult, FactCheckReport, FactCheckVerdict
from core.browser.search import WebSearchEngine
from core.memory.database import DatabaseManager


def _capture_console():
    """Create a test console that captures output."""
    buf = StringIO()
    return Console(file=buf, force_terminal=True, width=120), buf


# ======================== UI Rendering Tests ========================


def test_web_search_results_rendering():
    """Verify print_web_search_results renders search table without error."""
    import apps.cli.ui as ui_mod
    original = ui_mod.console
    test_console, buf = _capture_console()
    ui_mod.console = test_console
    try:
        results = [
            {"title": "Python Documentation", "domain": "docs.python.org", "snippet": "The official Python documentation.", "trust_level": "VERIFIED", "url": "https://docs.python.org"},
            {"title": "Real Python Tutorials", "domain": "realpython.com", "snippet": "Learn Python with hands-on tutorials.", "trust_level": "TRUSTED", "url": "https://realpython.com"},
        ]
        print_web_search_results("Python asyncio", results)
        rendered = buf.getvalue()
        assert "Python asyncio" in rendered
        assert "Python Documentation" in rendered
        assert "docs.python.org" in rendered
    finally:
        ui_mod.console = original


def test_web_browse_result_rendering():
    """Verify print_web_browse_result renders browse panel without error."""
    import apps.cli.ui as ui_mod
    original = ui_mod.console
    test_console, buf = _capture_console()
    ui_mod.console = test_console
    try:
        result = BrowserTaskResult(
            url="https://fastapi.tiangolo.com/",
            title="FastAPI Web Framework",
            domain="fastapi.tiangolo.com",
            markdown_text="FastAPI is a modern, fast web framework for building APIs.",
            summary="Official FastAPI documentation.",
            outbound_links=[],
            screenshot_path=None,
            ingested_to_brain=True,
            trust_level="VERIFIED",
        )
        print_web_browse_result(result)
        rendered = buf.getvalue()
        assert "fastapi.tiangolo.com" in rendered
        assert "Brave" in rendered
    finally:
        ui_mod.console = original


def test_fact_check_report_rendering():
    """Verify print_fact_check_report renders verdict panel without error."""
    import apps.cli.ui as ui_mod
    original = ui_mod.console
    test_console, buf = _capture_console()
    ui_mod.console = test_console
    try:
        report = FactCheckReport(
            claim="Python is an interpreted language",
            verdict=FactCheckVerdict.VERIFIED,
            confidence=0.92,
            supporting_evidence=["[Local Document: python_docs.md] Python is an interpreted, high-level language."],
            contradicting_evidence=[],
            source_urls=["doc://python_docs.md"],
            reasoning="Corroborated by 1 matching source.",
        )
        print_fact_check_report(report)
        rendered = buf.getvalue()
        assert "VERIFIED" in rendered
        assert "Python is an interpreted language" in rendered
        assert "92%" in rendered
    finally:
        ui_mod.console = original


def test_web_research_synthesis_rendering():
    """Verify print_web_research_synthesis renders research panel without error."""
    import apps.cli.ui as ui_mod
    original = ui_mod.console
    test_console, buf = _capture_console()
    ui_mod.console = test_console
    try:
        print_web_research_synthesis(
            topic="Transformer Architecture",
            synthesis="The Transformer model relies entirely on attention mechanisms.",
            key_findings=[
                "Self-attention replaces recurrence.",
                "Multi-head attention enables parallel processing.",
            ],
            sources=["https://arxiv.org/abs/1706.03762", "https://jalammar.github.io/illustrated-transformer/"],
            confidence=0.90,
        )
        rendered = buf.getvalue()
        assert "Transformer Architecture" in rendered
        assert "90%" in rendered
        assert "arxiv.org" in rendered
    finally:
        ui_mod.console = original


def test_browser_dashboard_rendering():
    """Verify print_browser_dashboard renders dashboard without error."""
    import apps.cli.ui as ui_mod
    original = ui_mod.console
    test_console, buf = _capture_console()
    ui_mod.console = test_console
    try:
        summary = {
            "total_visited_pages": 5,
            "total_searches": 12,
            "total_insights": 3,
            "recent_pages": [
                {"domain": "docs.python.org", "title": "Asyncio Docs", "trust_level": "VERIFIED", "permission_ring": 1, "visited_at": "2026-08-19 12:00:00"},
                {"domain": "arxiv.org", "title": "Attention Paper", "trust_level": "OFFICIAL", "permission_ring": 1, "visited_at": "2026-08-18 09:30:00"},
            ],
        }
        print_browser_dashboard(summary)
        rendered = buf.getvalue()
        assert "Brave Chromium CDP" in rendered
        assert "docs.python.org" in rendered
        assert "12" in rendered
    finally:
        ui_mod.console = original


# ======================== Integration Tests ========================


@pytest.mark.asyncio
async def test_web_search_engine_records_history(test_db: DatabaseManager):
    """Verify WebSearchEngine.search records search history in database."""
    engine = WebSearchEngine(db=test_db)
    await engine.search("Python asyncio tutorial", limit=5)

    history = await test_db.list_search_history(limit=5)
    assert len(history) >= 1
    assert history[0]["query"] == "Python asyncio tutorial"


@pytest.mark.asyncio
async def test_browser_dashboard_data_aggregation(test_db: DatabaseManager):
    """Verify browser dashboard data aggregation from database tables."""
    import uuid

    # Seed visited pages
    await test_db.store_visited_page(
        page_id=f"pg_{uuid.uuid4().hex[:8]}",
        url="https://pytorch.org/tutorials/",
        domain="pytorch.org",
        content_hash_sha256="abc123" * 8 + "abcdef12",
        title="PyTorch Tutorials",
        trust_level="OFFICIAL",
        permission_ring=1,
    )

    # Seed search history
    await test_db.store_search_history(
        history_id=f"srch_{uuid.uuid4().hex[:8]}",
        query="deep learning frameworks 2026",
        engine="duckduckgo",
        results=[{"title": "PyTorch", "url": "https://pytorch.org"}],
    )

    # Seed research insight
    await test_db.store_research_insight(
        insight_id=f"ri_{uuid.uuid4().hex[:8]}",
        query="transformer scaling laws",
        sources=["https://arxiv.org/abs/2001.08361"],
        findings=["Scaling compute, data, and parameters improves performance."],
        confidence=0.88,
    )

    # Verify aggregation
    pages = await test_db.list_visited_pages(limit=20)
    searches = await test_db.list_search_history(limit=20)
    insights = await test_db.list_research_insights(limit=20)

    assert len(pages) >= 1
    assert pages[0]["domain"] == "pytorch.org"
    assert len(searches) >= 1
    assert searches[0]["query"] == "deep learning frameworks 2026"
    assert len(insights) >= 1
    assert insights[0]["query"] == "transformer scaling laws"
