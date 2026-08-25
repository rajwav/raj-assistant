"""Unit tests for Phase 6.2.4: Browser Brain Integration & Multi-Agent Intelligence."""

from pathlib import Path
import pytest
from core.agents.browser_agent import BrowserAgent
from core.agents.fact_checker import FactCheckerAgent
from core.agents.models import FactCheckVerdict
from core.browser.engine import BrowserEngine
from core.browser.memory_sync import BrowserMemorySync
from core.browser.models import WebPageContent
from core.documents.retriever import DocumentRetriever
from core.knowledge.graph import KnowledgeGraph
from core.memory.database import DatabaseManager
from core.security.permissions import PermissionRing


@pytest.mark.asyncio
async def test_web_content_ingestion_to_document_brain(test_db: DatabaseManager):
    """Verify BrowserMemorySync chunks web page into FTS5 index and extracts KG concepts."""
    sync = BrowserMemorySync(db=test_db)

    page = WebPageContent(
        url="https://arxiv.org/abs/1706.03762",
        domain="arxiv.org",
        title="Attention Is All You Need",
        markdown_text=(
            "# Attention Is All You Need\n\n"
            "The dominant sequence transduction models are based on complex recurrent or convolutional neural networks.\n\n"
            "## Architecture\n\n"
            "The Transformer model architecture eschews recurrence and relies entirely on an Attention Mechanism."
        ),
        summary="Foundational research paper introducing the Transformer architecture.",
    )

    result = await sync.ingest_web_page(page)
    assert result["status"] == "ingested"
    assert result["chunks_created"] >= 1
    assert result["concepts_extracted"] >= 1

    # Verify searchable via SQLite FTS5 BM25 Hybrid Retriever
    retriever = DocumentRetriever(db=test_db)
    retrieved = await retriever.search("Transformer Attention Mechanism", limit=5)
    assert len(retrieved) >= 1
    assert any("Attention" in (r.file_name or r.title) for r in retrieved)


@pytest.mark.asyncio
async def test_browser_memory_synchronization(test_db: DatabaseManager):
    """Verify web page ingestion writes semantic memory and links document to memory."""
    sync = BrowserMemorySync(db=test_db)

    page = WebPageContent(
        url="https://fastapi.tiangolo.com/",
        domain="fastapi.tiangolo.com",
        title="FastAPI Web Framework",
        markdown_text="FastAPI is a modern, fast (high-performance), web framework for building APIs with Python.",
        summary="Python asynchronous web framework overview.",
    )

    res = await sync.ingest_web_page(page)
    mem_id = res["memory_id"]
    assert mem_id is not None

    # Check semantic memory row in SQLite
    async with test_db._db.execute("SELECT * FROM semantic_memory WHERE id = ?", (mem_id,)) as cur:
        row = await cur.fetchone()
        assert row is not None
        assert "FastAPI" in row["content"]
        assert row["source_type"] == "web_page"


@pytest.mark.asyncio
async def test_browser_agent_research_workflow(test_db: DatabaseManager):
    """Verify BrowserAgent fetches URL, extracts text, captures screenshot, and syncs to brain."""
    agent = BrowserAgent(db=test_db)

    # Mock Brave extract_dom
    async def _mock_extract(url):
        return WebPageContent(
            url=url,
            domain="docs.python.org",
            title="Python Asyncio Documentation",
            markdown_text="# Asyncio Framework\nAsyncio is a library to write concurrent code using the async/await syntax.",
            summary="Asyncio official documentation reference.",
        )

    agent.brave.extract_dom = _mock_extract
    agent.engine.fetch_page = _mock_extract

    res = await agent.execute(task="https://docs.python.org/3/library/asyncio.html", screenshot=True, ingest=True)
    assert res.domain == "docs.python.org"
    assert "Asyncio Framework" in res.markdown_text
    assert res.ingested_to_brain is True
    assert res.screenshot_path is not None
    assert Path(res.screenshot_path).exists()


@pytest.mark.asyncio
async def test_fact_checker_agent_verification(test_db: DatabaseManager):
    """Verify FactCheckerAgent cross-references claims with Document Brain and returns verified report."""
    # 1. Ingest factual knowledge into Document Brain
    sync = BrowserMemorySync(db=test_db)
    page = WebPageContent(
        url="https://sqlite.org/fts5.html",
        domain="sqlite.org",
        title="SQLite FTS5 Extension",
        markdown_text="FTS5 is an SQLite virtual table module that provides full-text search capability to database applications.",
        summary="SQLite FTS5 full text search module.",
    )
    await sync.ingest_web_page(page)

    # 2. Run FactCheckerAgent
    fact_checker = FactCheckerAgent(db=test_db)
    report = await fact_checker.execute("Does SQLite FTS5 provide full-text search capability?")

    assert report.verdict == FactCheckVerdict.VERIFIED
    assert report.confidence >= 0.85
    assert len(report.supporting_evidence) >= 1
    assert any("FTS5" in e for e in report.supporting_evidence)


@pytest.mark.asyncio
async def test_browser_agent_permission_boundaries(test_db: DatabaseManager):
    """Verify BrowserAgent respects Permission Rings."""
    agent = BrowserAgent(db=test_db)
    profile = agent.get_profile()

    assert profile.permission_ring == PermissionRing.RING_1
    assert "open_url" in profile.allowed_capabilities
    assert "sync_to_brain" in profile.allowed_capabilities


@pytest.mark.asyncio
async def test_browser_webpage_sync_foreign_key(test_db: DatabaseManager):
    """Regression test: verify BrowserMemorySync never causes foreign key constraint failure.

    Tests:
    1. First ingestion of DocumentType.WEB_PAGE creates indexed_documents, document_chunks, FTS5, and browser_visited_pages.
    2. Re-ingesting duplicate URL with identical SHA256 skips chunk duplication without foreign key error.
    3. Re-ingesting same URL with updated content cleanly updates chunks and links without foreign key error.
    """
    sync = BrowserMemorySync(db=test_db)

    # 1. Initial ingestion
    page_v1 = WebPageContent(
        url="https://www.python.org",
        domain="python.org",
        title="Welcome to Python.org",
        markdown_text="# Welcome to Python\nPython is a programming language that lets you work quickly.",
        summary="Python official home page.",
    )

    res1 = await sync.ingest_web_page(page_v1)
    assert res1["status"] == "ingested"
    doc_id = res1["document_id"]
    assert doc_id.startswith("wdoc_")

    # Verify indexed_documents entry exists
    doc = await test_db.get_indexed_document(doc_id)
    assert doc is not None
    assert doc["file_type"] == "web_page"
    assert doc["file_path"] == "https://www.python.org"

    # Verify chunks and FTS5 entries exist
    chunks = await test_db.get_document_chunks(doc_id)
    assert len(chunks) >= 1

    # Verify browser_visited_pages links to document_id
    visited = await test_db.get_page_by_url("https://www.python.org")
    assert visited is not None
    assert visited["document_id"] == doc_id

    # 2. Duplicate ingestion (same URL, same SHA256 content hash)
    page_dup = WebPageContent(
        url="https://www.python.org",
        domain="python.org",
        title="Welcome to Python.org",
        markdown_text="# Welcome to Python\nPython is a programming language that lets you work quickly.",
        summary="Python official home page.",
    )

    res_dup = await sync.ingest_web_page(page_dup)
    assert res_dup["status"] == "duplicate_skipped"
    assert res_dup["document_id"] == doc_id

    # Verify FK integrity remained intact
    visited_dup = await test_db.get_page_by_url("https://www.python.org")
    assert visited_dup is not None
    assert visited_dup["document_id"] == doc_id

    # 3. Updated ingestion (same URL, modified content)
    page_v2 = WebPageContent(
        url="https://www.python.org",
        domain="python.org",
        title="Welcome to Python.org (Updated)",
        markdown_text="# Welcome to Python 3.14\nPython is a high-performance sovereign programming language with asyncio.",
        summary="Python 3.14 updated release page.",
    )

    res2 = await sync.ingest_web_page(page_v2)
    assert res2["status"] == "ingested"
    assert res2["document_id"] == doc_id  # Reuses same document_id for the file_path

    # Verify updated content is searchable via FTS5
    retriever = DocumentRetriever(db=test_db)
    results = await retriever.search("Python 3.14 sovereign programming", limit=5)
    assert len(results) >= 1
    assert any("3.14" in r.content for r in results)

