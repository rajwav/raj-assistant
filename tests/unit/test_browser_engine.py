"""Unit tests for Phase 6.2.2: Browser Intelligence Engine Implementation."""

import pytest
from core.browser import (
    BrowserEngine,
    BrowserSandboxManager,
    BrowserSandboxViolationError,
    ContentExtractor,
    DomainCategory,
    DomainTrustManager,
    SearchResult,
    TrustLevel,
    WebPageContent,
    WebSearchEngine,
)
from core.memory.database import DatabaseManager
from core.security.permissions import PermissionRing


def test_browser_sandbox_validation():
    """Verify sandbox isolates resources, enforces Permission Rings, and blocks malicious URLs."""
    sandbox = BrowserSandboxManager(current_ring=PermissionRing.RING_1)

    # 1. Valid navigation
    sandbox.validate_navigation("https://docs.python.org/3/", "docs.python.org")

    # 2. Blocked / Malicious domain
    sandbox.block_domain("phishing-site.com")
    with pytest.raises(BrowserSandboxViolationError):
        sandbox.validate_navigation("https://phishing-site.com/login", "phishing-site.com")

    with pytest.raises(BrowserSandboxViolationError):
        sandbox.validate_navigation("https://bad.com", "bad.com", trust_level=TrustLevel.MALICIOUS)

    # 3. Disallowed scheme
    with pytest.raises(BrowserSandboxViolationError):
        sandbox.validate_navigation("file:///etc/passwd", "localhost")

    # 4. Ring permission boundary check (e.g. form submission requires Ring 4)
    with pytest.raises(BrowserSandboxViolationError):
        sandbox.validate_action("submit_form", required_ring=4)


@pytest.mark.asyncio
async def test_domain_trust_manager_evaluation(test_db: DatabaseManager):
    """Verify DomainTrustManager identifies official docs, research archives, and custom overrides."""
    trust_mgr = DomainTrustManager(db=test_db)

    # 1. Known official doc
    level1, cat1 = await trust_mgr.evaluate_trust("https://docs.python.org/3/library/asyncio.html")
    assert level1 == TrustLevel.OFFICIAL_DOCS
    assert cat1 == DomainCategory.DOCUMENTATION

    # 2. Known research site
    level2, cat2 = await trust_mgr.evaluate_trust("https://arxiv.org/abs/1706.03762")
    assert level2 == TrustLevel.VERIFIED
    assert cat2 == DomainCategory.RESEARCH

    # 3. Register custom domain trust
    await trust_mgr.register_trust("deepmind.google", TrustLevel.OFFICIAL_DOCS, DomainCategory.RESEARCH, "Google DeepMind")
    level3, cat3 = await trust_mgr.evaluate_trust("https://deepmind.google/research")
    assert level3 == TrustLevel.OFFICIAL_DOCS
    assert cat3 == DomainCategory.RESEARCH


def test_content_extractor_html_to_markdown():
    """Verify ContentExtractor strips noise and formats clean semantic Markdown."""
    extractor = ContentExtractor()

    sample_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Python AsyncIO Tutorial</title>
        <meta property="og:title" content="AsyncIO in Depth">
        <script src="tracker.js"></script>
        <style>.ad { color: red; }</style>
    </head>
    <body>
        <nav><a href="/home">Home</a></nav>
        <main>
            <h1>Introduction to AsyncIO</h1>
            <p>AsyncIO is a library to write <strong>concurrent</strong> code using <em>async/await</em>.</p>
            <h2>Code Example</h2>
            <pre><code>async def main():\n    print('Hello World')</code></pre>
            <ul>
                <li>Event Loop</li>
                <li>Tasks</li>
            </ul>
            <a href="https://docs.python.org/3/library/asyncio.html">Official Manual</a>
        </main>
        <footer><p>Copyright 2026</p></footer>
    </body>
    </html>
    """

    markdown, title, links = extractor.extract(sample_html, base_url="https://example.com/tutorial")

    assert title == "AsyncIO in Depth"
    assert "# Introduction to AsyncIO" in markdown
    assert "## Code Example" in markdown
    assert "```" in markdown
    assert "async def main():" in markdown
    assert "**concurrent**" in markdown
    assert "*async/await*" in markdown
    assert "- Event Loop" in markdown
    assert "tracker.js" not in markdown
    assert "Copyright 2026" not in markdown
    assert "https://docs.python.org/3/library/asyncio.html" in links


def test_web_search_engine_parsing():
    """Verify WebSearchEngine correctly parses DuckDuckGo result snippets into SearchResults."""
    engine = WebSearchEngine()

    sample_ddg_html = """
    <div class="result__body">
        <h2><a class="result__url" href="https://docs.python.org/3/whatsnew/3.12.html">Python 3.12 Release Notes</a></h2>
        <a class="result__snippet">Overview of new features and improvements in Python 3.12.</a>
    </div>
    <div class="result__body">
        <h2><a class="result__url" href="https://peps.python.org/pep-0703/">PEP 703: Making the GIL Optional</a></h2>
        <a class="result__snippet">Free-threaded CPython design proposal.</a>
    </div>
    """

    results = engine.parse_search_html(sample_ddg_html, limit=5)
    assert len(results) == 2
    assert results[0].title == "Python 3.12 Release Notes"
    assert results[0].url == "https://docs.python.org/3/whatsnew/3.12.html"
    assert results[0].domain == "docs.python.org"
    assert "Overview of new features" in results[0].snippet


@pytest.mark.asyncio
async def test_browser_engine_session_and_page_fetch(test_db: DatabaseManager):
    """Verify BrowserEngine session lifecycle and page fetching."""
    engine = BrowserEngine(db=test_db)

    # 1. Create Session
    session = await engine.create_session("AI Research Session")
    assert session.status == "ACTIVE"

    # 2. Fetch Page (with deterministic mock response)
    async def _mock_get(url):
        html_doc = "<html><head><title>Transformer Paper</title></head><body><h1>Attention Is All You Need</h1><p>Self-attention mechanism.</p></body></html>"
        return html_doc, 200, None

    engine._http_get = _mock_get

    page: WebPageContent = await engine.fetch_page("https://arxiv.org/abs/1706.03762", session_id=session.id)
    assert page.is_error is False
    assert page.title == "Transformer Paper"
    assert page.domain == "arxiv.org"
    assert page.trust_level == TrustLevel.VERIFIED
    assert "# Attention Is All You Need" in page.markdown_text

    # 3. Check DB persistence
    saved_page = await test_db.get_page_by_url("https://arxiv.org/abs/1706.03762")
    assert saved_page is not None
    assert saved_page["title"] == "Transformer Paper"

    # 4. Close Session
    await engine.close_session(session.id)
    closed_session = await test_db.get_browser_session(session.id)
    assert closed_session["status"] == "CLOSED"
