"""Brave Browser Chromium CDP Integration with Dedicated Isolated Profile."""

import asyncio
import logging
import os
from pathlib import Path
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
import uuid
from typing import Any, Dict, List, Optional
from ...security.permissions import PermissionRing
from ..extractor import ContentExtractor
from ..models import WebPageContent
from ..sandbox import BrowserSandboxManager, BrowserSandboxViolationError
from ..trust import DomainTrustManager

logger = logging.getLogger("raj.browser.brave")

KNOWN_BRAVE_PATHS = [
    Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"),
    Path("/Applications/Brave Browser Nightly.app/Contents/MacOS/Brave Browser Nightly"),
    Path("/Applications/Brave Browser Beta.app/Contents/MacOS/Brave Browser Beta"),
    Path(os.path.expanduser("~/Applications/Brave Browser.app/Contents/MacOS/Brave Browser")),
    Path("/usr/bin/brave-browser"),
    Path("/usr/bin/brave"),
    Path("/usr/local/bin/brave-browser"),
]


class BraveBrowserDriver:
    """Manages dedicated isolated Brave Chromium instance via Chrome DevTools Protocol & CLI."""

    def __init__(
        self,
        profile_dir: Optional[Path | str] = None,
        custom_binary: Optional[Path | str] = None,
        sandbox: Optional[BrowserSandboxManager] = None,
        extractor: Optional[ContentExtractor] = None,
    ):
        default_profile = Path.home() / ".gemini" / "antigravity" / "artifacts" / "brave_profile"
        self.profile_dir = Path(profile_dir) if profile_dir else default_profile
        try:
            self.profile_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            logger.debug(f"Profile dir mkdir note: {e}")
        self.custom_binary = Path(custom_binary) if custom_binary else None
        self.sandbox = sandbox or BrowserSandboxManager(current_ring=PermissionRing.RING_1)
        self.extractor = extractor or ContentExtractor()
        self.binary_path = self._discover_brave_binary()

    def _discover_brave_binary(self) -> Optional[Path]:
        """Auto-detect Brave Browser executable."""
        if self.custom_binary and self.custom_binary.exists():
            return self.custom_binary

        for candidate in KNOWN_BRAVE_PATHS:
            if candidate.exists():
                logger.info(f"Discovered Brave Browser at: {candidate}")
                return candidate

        # Check system PATH
        which_path = shutil.which("brave-browser") or shutil.which("brave")
        if which_path:
            return Path(which_path)

        logger.info("Brave binary not found in standard paths; fallback execution engine active.")
        return None

    @property
    def is_available(self) -> bool:
        """Check if Brave Chromium binary is available on the host machine."""
        return bool(self.binary_path and self.binary_path.exists())

    async def open_url(self, url: str) -> str:
        """Open URL in headless Brave instance with isolated profile and return raw HTML."""
        domain = DomainTrustManager.extract_domain(url)
        self.sandbox.validate_navigation(url, domain)
        self.sandbox.validate_action("open_url", required_ring=1)

        if not self.is_available:
            return await self._fallback_fetch_html(url)

        # Execute headless chromium dump-dom
        args = [
            str(self.binary_path),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={self.profile_dir}",
            "--dump-dom",
            url,
        ]

        loop = asyncio.get_event_loop()
        try:
            raw_html = await loop.run_in_executor(None, lambda: self._run_process(args, timeout=12.0))
            return raw_html
        except Exception as e:
            logger.warning(f"Brave headless execution failed ({e}); falling back to async HTTP.")
            return await self._fallback_fetch_html(url)

    async def extract_dom(self, url: str) -> WebPageContent:
        """Fetch URL via Brave and extract clean Markdown and structural metadata."""
        domain = DomainTrustManager.extract_domain(url)
        raw_html = await self.open_url(url)
        markdown_text, title, links = self.extractor.extract(raw_html, base_url=url)

        return WebPageContent(
            url=url,
            domain=domain,
            title=title,
            markdown_text=markdown_text,
            summary=markdown_text[:300].replace("\n", " ").strip(),
            links=links,
            permission_ring=1,
        )

    async def capture_screenshot(
        self,
        url: str,
        target_path: Path | str,
        is_full_page: bool = False,
        width: int = 1280,
        height: int = 800,
    ) -> Path:
        """Capture screenshot using Brave Chromium headless screenshot renderer."""
        self.sandbox.validate_action("capture_screenshot", required_ring=2)
        out_path = Path(target_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        if not self.is_available:
            # Fallback mock screenshot generator
            from ..capture import ScreenshotCaptureEngine
            engine = ScreenshotCaptureEngine(output_dir=out_path.parent)
            res = await engine._render_screenshot(url, width, height, is_full_page)
            shutil.copy(res["file_path"], str(out_path))
            return out_path

        args = [
            str(self.binary_path),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={self.profile_dir}",
            f"--window-size={width},{height}",
            f"--screenshot={out_path}",
            url,
        ]

        loop = asyncio.get_event_loop()
        try:
            await loop.run_in_executor(None, lambda: self._run_process(args, timeout=15.0))
            return out_path
        except Exception as e:
            logger.warning(f"Brave screenshot capture failed ({e}); using image fallback.")
            from ..capture import ScreenshotCaptureEngine
            engine = ScreenshotCaptureEngine(output_dir=out_path.parent)
            res = await engine._render_screenshot(url, width, height, is_full_page)
            shutil.copy(res["file_path"], str(out_path))
            return out_path

    def _run_process(self, args: List[str], timeout: float) -> str:
        """Synchronously execute Brave subprocess with strict timeout."""
        proc = subprocess.run(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
        )
        return proc.stdout

    async def _fallback_fetch_html(self, url: str) -> str:
        """Fallback HTTP GET request if Brave binary is unavailable."""
        from ..decoder import get_accept_encoding_header

        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Encoding": get_accept_encoding_header(),
            "Accept-Language": "en-US,en;q=0.9",
        }
        loop = asyncio.get_event_loop()
        req = urllib.request.Request(url, headers=headers)
        return await loop.run_in_executor(None, lambda: self._read_url(req, timeout=10.0))

    def _read_url(self, req: urllib.request.Request, timeout: float) -> str:
        from ..decoder import safe_decode_text

        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw_bytes = response.read()
            content_type = response.headers.get("Content-Type") if hasattr(response, "headers") else response.info().get("Content-Type")
            content_encoding = response.headers.get("Content-Encoding") if hasattr(response, "headers") else response.info().get("Content-Encoding")
            return safe_decode_text(raw_bytes, content_type=content_type, content_encoding=content_encoding)
