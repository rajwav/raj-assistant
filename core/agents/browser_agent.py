"""Browser Agent specialized in navigating URLs, extracting web content, and taking screenshots."""

import logging
import time
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from ..security.permissions import PermissionRing
from .base import BaseAgent
from .models import AgentProfile, AgentType, BrowserTaskResult

logger = logging.getLogger("raj.agents.browser")


class BrowserAgent(BaseAgent):
    """Ephemeral subagent specialized in web browsing, content extraction, and browser research."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        engine: Optional[Any] = None,
        brave_driver: Optional[Any] = None,
        memory_sync: Optional[Any] = None,
        capture_engine: Optional[Any] = None,
    ):
        super().__init__(
            name="browser_agent",
            agent_type=AgentType.BROWSER,
            purpose="Autonomous web navigation, DOM extraction, research scraping, and screenshot capture.",
            allowed_capabilities=["open_url", "extract_dom", "web_search", "capture_screenshot", "sync_to_brain"],
            permission_ring=PermissionRing.RING_1,
        )
        self.db = db

        if engine is None:
            from ..browser.engine import BrowserEngine
            self.engine = BrowserEngine(db=db)
        else:
            self.engine = engine

        if brave_driver is None:
            from ..browser.brave.driver import BraveBrowserDriver
            self.brave = BraveBrowserDriver()
        else:
            self.brave = brave_driver

        if memory_sync is None:
            if db:
                from ..browser.memory_sync import BrowserMemorySync
                self.memory_sync = BrowserMemorySync(db=db)
            else:
                self.memory_sync = None
        else:
            self.memory_sync = memory_sync

        if capture_engine is None:
            from ..browser.capture import ScreenshotCaptureEngine
            self.capture_engine = ScreenshotCaptureEngine()
        else:
            self.capture_engine = capture_engine

    async def analyze(self, task: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Assess task complexity, target URL, and screenshot / sync options."""
        return {
            "task_type": "browser_research",
            "target": task,
            "requires_network": True,
            "permission_ring": self.permission_ring.name,
        }

    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None, **kwargs: Any) -> BrowserTaskResult:
        """Execute a browsing task: browse target URL, extract Markdown, capture screenshot, and sync to brain."""
        start_time = time.perf_counter()
        target_url = kwargs.get("url") or (context.get("url") if context else None) or task.strip()
        take_screenshot = kwargs.get("screenshot", False) or (context.get("screenshot", False) if context else False)
        ingest_to_brain = kwargs.get("ingest", True) if "ingest" in kwargs else (context.get("ingest", True) if context else True)

        # 1. Fetch & Extract page
        if self.brave.is_available:
            logger.info(f"Navigating via Brave Browser Chromium CDP: {target_url}")
            page = await self.brave.extract_dom(target_url)
        else:
            logger.info(f"Navigating via BrowserEngine HTTP: {target_url}")
            page = await self.engine.fetch_page(target_url)

        # 2. Capture screenshot if requested
        screenshot_path = None
        if take_screenshot:
            try:
                shot_res = await self.capture_engine.capture_viewport(target_url)
                screenshot_path = shot_res.get("file_path")
            except Exception as e:
                logger.warning(f"Failed to capture screenshot during browsing: {e}")

        # 3. Ingest into Document Brain & Knowledge Graph if enabled
        ingested = False
        if ingest_to_brain and self.memory_sync and page.markdown_text:
            try:
                await self.memory_sync.ingest_web_page(page)
                ingested = True
            except Exception as e:
                logger.warning(f"Failed to sync web page to brain: {e}")

        return BrowserTaskResult(
            url=target_url,
            title=page.title,
            domain=page.domain,
            markdown_text=page.markdown_text,
            summary=page.summary,
            outbound_links=page.links,
            screenshot_path=screenshot_path,
            ingested_to_brain=ingested,
            trust_level=page.trust_level.value,
        )

    async def summarize(self, result: BrowserTaskResult) -> str:
        """Render markdown summary of browsing result."""
        return (
            f"### Web Page Extracted: {result.title or result.domain}\n"
            f"- **URL**: {result.url}\n"
            f"- **Domain**: {result.domain} (Trust: {result.trust_level})\n"
            f"- **Content Length**: {len(result.markdown_text)} chars\n"
            f"- **Ingested to Brain**: {'✅ Yes' if result.ingested_to_brain else '❌ No'}\n\n"
            f"> {result.summary}"
        )
