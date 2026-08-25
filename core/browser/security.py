"""Browser Security Scanner detecting credentials, private keys, and sensitive data."""

from enum import Enum
import logging
import re
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from ..security.permissions import PermissionRing

logger = logging.getLogger("raj.browser.security")


class BrowserSensitivityLevel(str, Enum):
    SAFE = "SAFE"
    PRIVATE = "PRIVATE"
    SENSITIVE = "SENSITIVE"
    CRITICAL = "CRITICAL"


class BrowserSecurityReport(BaseModel):
    """Security assessment report for scraped or inputted web content."""

    is_sensitive: bool = False
    sensitivity_level: BrowserSensitivityLevel = BrowserSensitivityLevel.SAFE
    detected_patterns: List[str] = Field(default_factory=list)
    recommended_ring: int = 1
    redacted_preview: str = ""
    summary: str = "Content is safe for Ring 1 processing."


class BrowserSecurityScanner:
    """Detects leaked credentials, authorization headers, and confidential tokens in web data."""

    # Regex signatures for sensitive credentials
    PATTERNS: Dict[str, tuple[re.Pattern, BrowserSensitivityLevel]] = {
        "OPENAI_API_KEY": (re.compile(r"sk-[a-zA-Z0-9_-]{20,64}"), BrowserSensitivityLevel.CRITICAL),
        "ANTHROPIC_API_KEY": (re.compile(r"sk-ant-[a-zA-Z0-9_-]{20,64}"), BrowserSensitivityLevel.CRITICAL),
        "GOOGLE_API_KEY": (re.compile(r"AIza[0-9A-Za-z-_]{35}"), BrowserSensitivityLevel.CRITICAL),
        "AWS_KEY_ID": (re.compile(r"AKIA[0-9A-Z]{16}"), BrowserSensitivityLevel.CRITICAL),
        "GITHUB_TOKEN": (re.compile(r"gh[pousr]_[A-Za-z0-9_]{36,255}"), BrowserSensitivityLevel.CRITICAL),
        "PRIVATE_KEY": (re.compile(r"-----BEGIN\s+(?:RSA|OPENSSH|EC|DSA)?\s*PRIVATE\s+KEY-----"), BrowserSensitivityLevel.CRITICAL),
        "PASSWORD_FIELD": (re.compile(r'(?:password|passwd|secret)\s*[:=]\s*["\']?([^"\'\s]{6,})["\']?', re.IGNORECASE), BrowserSensitivityLevel.SENSITIVE),
        "JWT_TOKEN": (re.compile(r"eyJ[a-zA-Z0-9_-]{10,}\.eyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}"), BrowserSensitivityLevel.SENSITIVE),
        "BEARER_AUTH": (re.compile(r"Bearer\s+[a-zA-Z0-9_\-\.]{20,}", re.IGNORECASE), BrowserSensitivityLevel.SENSITIVE),
        "CREDIT_CARD": (re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b"), BrowserSensitivityLevel.SENSITIVE),
        "EMAIL_ADDRESS": (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b"), BrowserSensitivityLevel.PRIVATE),
        "PHONE_NUMBER": (re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"), BrowserSensitivityLevel.PRIVATE),
    }

    LEVEL_TO_RING: Dict[BrowserSensitivityLevel, int] = {
        BrowserSensitivityLevel.SAFE: 1,
        BrowserSensitivityLevel.PRIVATE: 2,
        BrowserSensitivityLevel.SENSITIVE: 3,
        BrowserSensitivityLevel.CRITICAL: 4,
    }

    def scan(self, text: str) -> BrowserSecurityReport:
        """Scan text and return structured security classification."""
        if not text or not text.strip():
            return BrowserSecurityReport()

        detected = []
        highest_level = BrowserSensitivityLevel.SAFE

        for name, (pattern, level) in self.PATTERNS.items():
            if pattern.search(text):
                detected.append(name)
                if self._is_higher_severity(level, highest_level):
                    highest_level = level

        is_sensitive = highest_level != BrowserSensitivityLevel.SAFE
        recommended_ring = self.LEVEL_TO_RING[highest_level]
        redacted = self.redact(text)

        summary = (
            f"Sensitive patterns detected: {', '.join(detected)}. Recommending Ring {recommended_ring}."
            if is_sensitive
            else "Content is safe for Ring 1 processing."
        )

        return BrowserSecurityReport(
            is_sensitive=is_sensitive,
            sensitivity_level=highest_level,
            detected_patterns=detected,
            recommended_ring=recommended_ring,
            redacted_preview=redacted[:300],
            summary=summary,
        )

    def redact(self, text: str) -> str:
        """Redact sensitive patterns from text with mask tokens."""
        if not text:
            return ""

        result = text
        for name, (pattern, _) in self.PATTERNS.items():
            result = pattern.sub(f"[REDACTED_{name}]", result)
        return result

    def _is_higher_severity(self, a: BrowserSensitivityLevel, b: BrowserSensitivityLevel) -> bool:
        order = [
            BrowserSensitivityLevel.SAFE,
            BrowserSensitivityLevel.PRIVATE,
            BrowserSensitivityLevel.SENSITIVE,
            BrowserSensitivityLevel.CRITICAL,
        ]
        return order.index(a) > order.index(b)
