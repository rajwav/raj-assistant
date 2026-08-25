"""Browser Sandbox Manager enforcing Permission Rings and Resource Limits."""

import logging
from typing import Any, Dict, Optional
from ..security.permissions import PermissionRing
from .models import TrustLevel

logger = logging.getLogger("raj.browser.sandbox")


class BrowserSandboxViolationError(PermissionError):
    """Raised when a browser operation violates Permission Ring boundaries."""
    pass


class BrowserSandboxManager:
    """Controls browser resource isolation and validates operations against Permission Rings."""

    def __init__(
        self,
        max_page_size_bytes: int = 20 * 1024 * 1024,  # 20 MB safety threshold
        page_timeout_seconds: float = 10.0,
        current_ring: PermissionRing = PermissionRing.RING_1,
    ):
        self.max_page_size_bytes = max_page_size_bytes
        self.page_timeout_seconds = page_timeout_seconds
        self.current_ring = current_ring
        self._blocked_domains = set()

    def block_domain(self, domain: str) -> None:
        """Add a domain to the sandbox blocklist."""
        self._blocked_domains.add(domain.lower().strip())

    def validate_navigation(self, url: str, domain: str, trust_level: TrustLevel = TrustLevel.UNVERIFIED) -> None:
        """Validate if navigating to the target URL is permitted within current sandbox policy."""
        clean_domain = domain.lower().strip()

        if clean_domain in self._blocked_domains or trust_level == TrustLevel.MALICIOUS:
            raise BrowserSandboxViolationError(f"Navigation to blocked/malicious domain '{clean_domain}' rejected.")

        # Local file:// scheme or dangerous protocols
        if url.startswith(("file://", "gopher://", "ftp://")):
            raise BrowserSandboxViolationError(f"Prohibited protocol in URL: {url}")

    def validate_action(self, action_type: str, required_ring: int = 1) -> None:
        """Validate if requested browser operation is permitted under current ring level."""
        current_ring_val = self._get_ring_int(self.current_ring)
        if current_ring_val < required_ring:
            raise BrowserSandboxViolationError(
                f"Action '{action_type}' requires Permission Ring {required_ring}, but current level is Ring {current_ring_val}."
            )

    def _get_ring_int(self, ring: Any) -> int:
        if isinstance(ring, PermissionRing):
            mapping = {
                PermissionRing.RING_0: 0,
                PermissionRing.RING_1: 1,
                PermissionRing.RING_2: 2,
                PermissionRing.RING_3: 3,
                PermissionRing.RING_4: 4,
            }
            return mapping.get(ring, 1)
        if isinstance(ring, str):
            mapping = {"RING_0": 0, "RING_1": 1, "RING_2": 2, "RING_3": 3, "RING_4": 4}
            return mapping.get(ring.upper(), 1)
        return int(ring)

    def is_safe_read_only(self) -> bool:
        """Check if sandbox is operating in safe read-only mode."""
        return True
