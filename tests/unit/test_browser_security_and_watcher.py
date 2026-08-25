"""Unit tests for Phase 6.2.3: Screenshot Capture, Browser Security Scanner, and Web Page Watcher."""

from pathlib import Path
import pytest
from core.autonomy.bus import AutonomyEventBus
from core.autonomy.events import EventType
from core.browser import (
    BrowserEngine,
    BrowserSandboxManager,
    BrowserSecurityReport,
    BrowserSecurityScanner,
    BrowserSensitivityLevel,
    ScreenshotCaptureEngine,
    WebPageContent,
    WebPageWatcher,
)
from core.memory.database import DatabaseManager
from core.router.engine import CognitiveRouter
from core.router.providers.base import BaseLLMProvider
from core.router.types import ChatMessage, LLMResponse, MessageRole
from core.security.permissions import PermissionRing


@pytest.mark.asyncio
async def test_screenshot_capture_viewport_and_full_page(tmp_path: Path):
    """Verify ScreenshotCaptureEngine renders image artifacts and metadata under Ring 2."""
    capture_engine = ScreenshotCaptureEngine(output_dir=tmp_path)

    # 1. Viewport capture
    meta_vp = await capture_engine.capture_viewport("https://docs.python.org/3/")
    assert meta_vp["resolution"] == "1280x800"
    assert meta_vp["is_full_page"] is False
    assert meta_vp["permission_ring"] == 2
    assert Path(meta_vp["file_path"]).exists()
    assert meta_vp["size_bytes"] > 0

    # 2. Full-page capture
    meta_fp = await capture_engine.capture_full_page("https://arxiv.org/abs/1706.03762")
    assert meta_fp["resolution"] == "1280x2400"
    assert meta_fp["is_full_page"] is True
    assert Path(meta_fp["file_path"]).exists()


def test_browser_security_scanner_credentials():
    """Verify BrowserSecurityScanner detects API keys, passwords, and private tokens."""
    scanner = BrowserSecurityScanner()

    # 1. Critical OpenAI key
    sample_key = "Set your key: export OPENAI_API_KEY=" + "sk-" + "abcdef1234567890abcdef1234567890"
    rep1: BrowserSecurityReport = scanner.scan(sample_key)
    assert rep1.is_sensitive is True
    assert rep1.sensitivity_level == BrowserSensitivityLevel.CRITICAL
    assert rep1.recommended_ring == 4
    assert "OPENAI_API_KEY" in rep1.detected_patterns
    assert "[REDACTED_OPENAI_API_KEY]" in rep1.redacted_preview
    assert "sk-" not in rep1.redacted_preview

    # 2. Sensitive Password / JWT
    sample_jwt = '{"token": "' + "Bearer " + 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozS6-mG"}'
    rep2: BrowserSecurityReport = scanner.scan(sample_jwt)
    assert rep2.is_sensitive is True
    assert rep2.recommended_ring >= 3
    assert "JWT_TOKEN" in rep2.detected_patterns or "BEARER_AUTH" in rep2.detected_patterns


def test_browser_security_scanner_safe_content():
    """Verify clean technical text passes with SAFE / Ring 1 classification."""
    scanner = BrowserSecurityScanner()
    clean_text = "# Transformer Architecture\nSelf-attention replaces recurrence with parallel processing."
    report = scanner.scan(clean_text)
    assert report.is_sensitive is False
    assert report.sensitivity_level == BrowserSensitivityLevel.SAFE
    assert report.recommended_ring == 1
    assert len(report.detected_patterns) == 0


@pytest.mark.asyncio
async def test_web_page_watcher_change_detection_and_events(test_db: DatabaseManager):
    """Verify WebPageWatcher tracks page modifications, computes diffs, and publishes autonomy events."""
    event_bus = AutonomyEventBus()
    received_events = []

    async def _on_page_changed(event):
        received_events.append(event)

    event_bus.subscribe(EventType.BROWSER_PAGE_CHANGED, _on_page_changed)

    engine = BrowserEngine(db=test_db)
    watcher = WebPageWatcher(engine=engine, db=test_db, bus=event_bus)

    url = "https://example.com/status"

    # Step 1: Initial Page Fetch (Hash 1)
    async def _mock_fetch_v1(u):
        return WebPageContent(
            url=u,
            domain="example.com",
            title="System Status",
            markdown_text="Status: All systems operational.",
            content_hash_sha256="hash_v1_000000000000000000000000000000",
        )

    engine.fetch_page = _mock_fetch_v1
    res1 = await watcher.check_url(url)
    assert res1["changed"] is False

    # Step 2: Content Modified (Hash 2)
    async def _mock_fetch_v2(u):
        return WebPageContent(
            url=u,
            domain="example.com",
            title="System Status",
            markdown_text="Status: Minor outage in US-East.",
            content_hash_sha256="hash_v2_111111111111111111111111111111",
        )

    engine.fetch_page = _mock_fetch_v2
    res2 = await watcher.check_url(url)
    assert res2["changed"] is True
    assert res2["old_hash"] == "hash_v1_000000000000000000000000000000"
    assert res2["new_hash"] == "hash_v2_111111111111111111111111111111"

    # Verify event dispatched
    assert len(received_events) == 1
    assert received_events[0].event_type == EventType.BROWSER_PAGE_CHANGED
    assert received_events[0].payload["url"] == url

    # Verify recorded in SQLite DB
    db_events = await test_db.list_browser_change_events(limit=10)
    assert len(db_events) >= 1
    assert db_events[0]["url"] == url
    assert db_events[0]["new_hash"] == "hash_v2_111111111111111111111111111111"


@pytest.mark.asyncio
async def test_router_graceful_fallback_from_failed_cloud(test_db: DatabaseManager):
    """Verify that when Cloud provider fails with 404 or exception, router cascades to Ollama/Mock without crashing."""
    router = CognitiveRouter(db=test_db)

    class FailingCloudProvider(BaseLLMProvider):
        @property
        def name(self) -> str:
            return "cloud"

        async def is_available(self) -> bool:
            return True

        async def generate(self, messages, model, temperature=0.7, max_tokens=None):
            raise ConnectionError("404 Client Error: Not Found for endpoint /models/gemini-2.0-flash")

        async def stream(self, messages, model, temperature=0.7, max_tokens=None):
            raise ConnectionError("404 Client Error: Not Found for endpoint /models/gemini-2.0-flash")
            yield  # unreachable generator

    router.register_provider("cloud", FailingCloudProvider())

    # Execute completion -> should gracefully fallback to Mock/Ollama without raising exception
    messages = [ChatMessage(role=MessageRole.USER, content="Explain quantum computing.")]
    resp = await router.generate(messages)
    assert resp is not None
    assert resp.content != ""
