"""Web Page Lifecycle Watcher detecting page modifications and publishing autonomy events."""

import difflib
import hashlib
import logging
import time
import uuid
from typing import Any, Dict, List, Optional
from ..autonomy.events import AutonomyEvent, EventPriority, EventType
from ..autonomy.bus import AutonomyEventBus
from ..memory.database import DatabaseManager
from .engine import BrowserEngine
from .models import WebPageContent
from .trust import DomainTrustManager

logger = logging.getLogger("raj.browser.watcher")


class WebPageWatcher:
    """Monitors web page URLs, detects content diffs via SHA256, and dispatches autonomy events."""

    def __init__(
        self,
        engine: BrowserEngine,
        db: Optional[DatabaseManager] = None,
        bus: Optional[AutonomyEventBus] = None,
    ):
        self.engine = engine
        self.db = db
        self.bus = bus
        self._tracked_urls: Dict[str, str] = {}  # url -> latest_sha256

    def watch_url(self, url: str, initial_hash: str = "") -> None:
        """Register a URL for autonomous change tracking."""
        self._tracked_urls[url] = initial_hash
        logger.info(f"Registered URL for change monitoring: {url}")

    def unwatch_url(self, url: str) -> None:
        """Remove URL from monitoring."""
        self._tracked_urls.pop(url, None)

    async def check_url(self, url: str) -> Optional[Dict[str, Any]]:
        """Fetch URL, compare content hash, compute diff, and dispatch event if modified."""
        old_hash = self._tracked_urls.get(url, "")

        # Also check DB for previously recorded hash if not in memory
        if not old_hash and self.db:
            existing = await self.db.get_page_by_url(url)
            if existing:
                old_hash = existing.get("content_hash_sha256", "")
                self._tracked_urls[url] = old_hash

        page: WebPageContent = await self.engine.fetch_page(url)
        if page.is_error:
            logger.warning(f"Watcher failed to fetch {url}: {page.error_message}")
            return None

        new_hash = page.content_hash_sha256

        # Check if content has changed
        if old_hash and old_hash != new_hash:
            logger.info(f"Detected content modification on: {url} ({old_hash[:8]} -> {new_hash[:8]})")
            diff_summary = f"Content updated from hash {old_hash[:8]} to {new_hash[:8]}. Extracted length: {len(page.markdown_text)} chars."
            event_id = f"bchg_{uuid.uuid4().hex[:8]}"
            domain = DomainTrustManager.extract_domain(url)

            # 1. Record event in SQLite
            if self.db:
                try:
                    await self.db.record_browser_change_event(
                        event_id=event_id,
                        url=url,
                        domain=domain,
                        old_hash=old_hash,
                        new_hash=new_hash,
                        diff_summary=diff_summary,
                    )
                except Exception as e:
                    logger.warning(f"Failed to record browser change event in DB: {e}")

            # 2. Publish Autonomy Event
            if self.bus:
                await self.bus.publish(
                    event_type=EventType.BROWSER_PAGE_CHANGED,
                    payload={
                        "url": url,
                        "domain": domain,
                        "title": page.title,
                        "old_hash": old_hash,
                        "new_hash": new_hash,
                        "diff_summary": diff_summary,
                    },
                    source="browser.watcher",
                    priority=EventPriority.NORMAL,
                )

            # 3. Update in-memory tracked hash
            self._tracked_urls[url] = new_hash

            return {
                "url": url,
                "domain": domain,
                "changed": True,
                "old_hash": old_hash,
                "new_hash": new_hash,
                "diff_summary": diff_summary,
            }

        # First observation or unchanged
        self._tracked_urls[url] = new_hash
        return {
            "url": url,
            "domain": page.domain,
            "changed": False,
            "hash": new_hash,
        }

    async def check_all(self) -> List[Dict[str, Any]]:
        """Check all currently monitored URLs for changes."""
        results = []
        for url in list(self._tracked_urls.keys()):
            res = await self.check_url(url)
            if res:
                results.append(res)
        return results
