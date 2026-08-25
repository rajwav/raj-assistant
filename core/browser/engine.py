"""Browser Engine managing web page fetching, sandbox isolation, and DOM extraction."""

import asyncio
import hashlib
import logging
import urllib.parse
import urllib.request
import uuid
from typing import Dict, List, Optional
from ..memory.database import DatabaseManager
from ..security.permissions import PermissionRing
from .extractor import ContentExtractor
from .models import BrowserSessionInfo, TrustLevel, WebPageContent
from .sandbox import BrowserSandboxManager, BrowserSandboxViolationError
from .trust import DomainTrustManager

logger = logging.getLogger("raj.browser.engine")


class BrowserEngine:
    """Core safe web fetcher and browser session coordinator."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        sandbox: Optional[BrowserSandboxManager] = None,
        extractor: Optional[ContentExtractor] = None,
        trust_manager: Optional[DomainTrustManager] = None,
    ):
        self.db = db
        self.sandbox = sandbox or BrowserSandboxManager()
        self.extractor = extractor or ContentExtractor()
        self.trust_manager = trust_manager or DomainTrustManager(db)
        self._active_sessions: Dict[str, BrowserSessionInfo] = {}

    async def create_session(self, session_name: str = "Research Session") -> BrowserSessionInfo:
        """Initialize a new browser research session."""
        session = BrowserSessionInfo(
            session_name=session_name,
            permission_ring=self.sandbox._get_ring_int(self.sandbox.current_ring),
        )
        self._active_sessions[session.id] = session

        if self.db:
            try:
                await self.db.create_browser_session(
                    session_id=session.id,
                    session_name=session.session_name,
                    permission_ring=session.permission_ring,
                )
            except Exception as e:
                logger.warning(f"Failed to persist browser session in DB: {e}")

        logger.info(f"Created Browser Session [{session.id}]: '{session_name}'")
        return session

    async def close_session(self, session_id: str) -> None:
        """Close an active browser session."""
        if session_id in self._active_sessions:
            self._active_sessions[session_id].status = "CLOSED"

        if self.db:
            try:
                await self.db.close_browser_session(session_id, status="CLOSED")
            except Exception as e:
                logger.warning(f"Failed to close browser session in DB: {e}")

    async def fetch_page(self, url: str, session_id: Optional[str] = None) -> WebPageContent:
        """Fetch a web page, extract Markdown content, and persist to database."""
        domain = DomainTrustManager.extract_domain(url)
        trust_level, _ = await self.trust_manager.evaluate_trust(url)

        # 1. Sandbox Validation (Ring 1 Read Only, domain blocklist)
        try:
            self.sandbox.validate_navigation(url, domain, trust_level)
            self.sandbox.validate_action("fetch_page", required_ring=1)
        except BrowserSandboxViolationError as e:
            logger.warning(f"Sandbox blocked request to {url}: {e}")
            return WebPageContent(
                url=url,
                domain=domain,
                title="Blocked Page",
                is_error=True,
                error_message=str(e),
                trust_level=trust_level,
            )

        # 2. Fetch HTML content
        raw_html, status_code, err = await self._http_get(url)
        if err:
            logger.warning(f"HTTP GET failed for {url}: {err}")
            return WebPageContent(
                url=url,
                domain=domain,
                title="Fetch Error",
                status_code=status_code,
                is_error=True,
                error_message=err,
                trust_level=trust_level,
            )

        # 3. Clean & Extract Markdown
        markdown_text, title, links = self.extractor.extract(raw_html, base_url=url)
        content_hash = hashlib.sha256(markdown_text.encode("utf-8")).hexdigest()
        summary = markdown_text[:300].replace("\n", " ").strip()

        page = WebPageContent(
            url=url,
            domain=domain,
            title=title,
            markdown_text=markdown_text,
            summary=summary,
            status_code=status_code,
            content_hash_sha256=content_hash,
            links=links,
            trust_level=trust_level,
            permission_ring=1,
        )

        # 4. Update session stats
        if session_id and session_id in self._active_sessions:
            self._active_sessions[session_id].total_pages_visited += 1

        # 5. Persist to SQLite
        if self.db:
            try:
                await self.db.store_visited_page(
                    page_id=page.id,
                    session_id=session_id,
                    url=url,
                    domain=domain,
                    title=title,
                    content_hash_sha256=content_hash,
                    summary=summary,
                    trust_level=trust_level.value,
                    permission_ring=1,
                )
            except Exception as e:
                logger.warning(f"Failed to record visited page in DB: {e}")

        logger.info(f"Fetched web page '{title}' [{domain}] ({len(markdown_text)} chars).")
        return page

    async def _http_get(self, url: str) -> tuple[str, int, Optional[str]]:
        """Perform asynchronous HTTP GET with timeout guard."""
        from .decoder import get_accept_encoding_header

        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Encoding": get_accept_encoding_header(),
            "Accept-Language": "en-US,en;q=0.9",
        }

        loop = asyncio.get_event_loop()
        try:
            req = urllib.request.Request(url, headers=headers)
            timeout = self.sandbox.page_timeout_seconds
            raw_data = await loop.run_in_executor(None, lambda: self._fetch_raw(req, timeout))
            return raw_data, 200, None
        except Exception as e:
            return "", 500, str(e)

    def _fetch_raw(self, req: urllib.request.Request, timeout: float) -> str:
        from .decoder import safe_decode_text

        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw_bytes = response.read()
            content_type = response.headers.get("Content-Type") if hasattr(response, "headers") else response.info().get("Content-Type")
            content_encoding = response.headers.get("Content-Encoding") if hasattr(response, "headers") else response.info().get("Content-Encoding")
            return safe_decode_text(raw_bytes, content_type=content_type, content_encoding=content_encoding)

