"""Unit tests for Phase 6.2.1: Browser Intelligence Storage Foundation."""

from pathlib import Path
import pytest
from core.memory.database import DatabaseManager


@pytest.mark.asyncio
async def test_browser_session_lifecycle(test_db: DatabaseManager):
    """Verify browser session creation, retrieval, and closure."""
    session_id = "bsess_101"
    await test_db.create_browser_session(
        session_id=session_id,
        session_name="Research Session on AI Transformers",
        permission_ring=1,
    )

    # Fetch active session
    session = await test_db.get_browser_session(session_id)
    assert session is not None
    assert session["session_name"] == "Research Session on AI Transformers"
    assert session["status"] == "ACTIVE"
    assert session["permission_ring"] == 1
    assert session["closed_at"] is None

    # Close session
    await test_db.close_browser_session(session_id, status="CLOSED")
    closed_session = await test_db.get_browser_session(session_id)
    assert closed_session is not None
    assert closed_session["status"] == "CLOSED"
    assert closed_session["closed_at"] is not None


@pytest.mark.asyncio
async def test_store_visited_page_and_retrieval(test_db: DatabaseManager):
    """Verify visited page storage and query by URL."""
    session_id = "bsess_102"
    await test_db.create_browser_session(session_id, "Documentation Session")

    page_id = "page_001"
    url = "https://docs.python.org/3/library/asyncio.html"
    content_hash = "a1b2c3d4e5f67890abcdef1234567890abcdef12"

    await test_db.store_visited_page(
        page_id=page_id,
        session_id=session_id,
        url=url,
        domain="docs.python.org",
        title="AsyncIO — Asynchronous I/O",
        content_hash_sha256=content_hash,
        summary="Documentation on Python asyncio event loop and coroutines.",
        trust_level="OFFICIAL_DOCS",
        permission_ring=1,
    )

    # Query by URL
    page = await test_db.get_page_by_url(url)
    assert page is not None
    assert page["domain"] == "docs.python.org"
    assert page["title"] == "AsyncIO — Asynchronous I/O"
    assert page["trust_level"] == "OFFICIAL_DOCS"

    # Verify session total pages visited incremented
    session = await test_db.get_browser_session(session_id)
    assert session["total_pages_visited"] == 1


@pytest.mark.asyncio
async def test_duplicate_page_hash_detection(test_db: DatabaseManager):
    """Verify detecting previously cached pages via content SHA256 hash."""
    content_hash = "99887766554433221100aabbccddeeff00112233"
    await test_db.store_visited_page(
        page_id="page_002",
        url="https://arxiv.org/abs/1706.03762",
        domain="arxiv.org",
        title="Attention Is All You Need",
        content_hash_sha256=content_hash,
        summary="Original Transformer paper introducing multi-head self-attention.",
        trust_level="VERIFIED",
    )

    cached_page = await test_db.get_page_by_hash(content_hash)
    assert cached_page is not None
    assert cached_page["title"] == "Attention Is All You Need"
    assert cached_page["domain"] == "arxiv.org"


@pytest.mark.asyncio
async def test_search_history_storage(test_db: DatabaseManager):
    """Verify web search history and structured JSON result records."""
    history_id = "srch_501"
    query = "Python 3.13 free-threaded nogil performance"
    results = [
        {"rank": 1, "title": "PEP 703: Making the GIL Optional", "url": "https://peps.python.org/pep-0703/", "snippet": "Free-threaded CPython build."},
        {"rank": 2, "title": "Python 3.13 Release Notes", "url": "https://docs.python.org/3.13/whatsnew/3.13.html", "snippet": "Experimental free-threading support."},
    ]

    await test_db.store_search_history(
        history_id=history_id,
        query=query,
        engine="duckduckgo",
        results=results,
    )

    history = await test_db.list_search_history(limit=10)
    assert len(history) >= 1
    top = history[0]
    assert top["query"] == query
    assert top["engine"] == "duckduckgo"
    assert len(top["results_json"]) == 2
    assert top["results_json"][0]["title"] == "PEP 703: Making the GIL Optional"


@pytest.mark.asyncio
async def test_research_insights_storage(test_db: DatabaseManager):
    """Verify synthesized multi-source web research insights persistence."""
    insight_id = "ins_801"
    query = "State of State Space Models in 2026"
    sources = [
        "https://arxiv.org/abs/2312.00752",
        "https://github.com/state-spaces/mamba",
    ]
    findings = [
        "Mamba-2 introduces State Space Duality connecting SSMs with structured masked attention.",
        "Linear time complexity enables long context processing on edge hardware.",
    ]
    synthesis = "SSMs have matured into production architectures complementing Transformers in hybrid models."

    await test_db.store_research_insight(
        insight_id=insight_id,
        query=query,
        sources=sources,
        findings=findings,
        confidence=0.94,
    )

    insights = await test_db.list_research_insights(limit=10)
    assert len(insights) >= 1
    latest = insights[0]
    assert latest["query"] == query
    assert len(latest["sources_json"]) == 2
    assert len(latest["findings_json"]) == 2
    assert latest["confidence"] == 0.94
