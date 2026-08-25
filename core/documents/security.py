"""Document Security Scanner and Credential Redaction Engine."""

from enum import Enum
import logging
from pathlib import Path
import re
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple
from pydantic import BaseModel, Field
from ..memory.database import DatabaseManager

logger = logging.getLogger("raj.documents.security")


class SensitivityLevel(str, Enum):
    SAFE = "SAFE"            # Ring 1: Public documentation, tutorials, open code
    PRIVATE = "PRIVATE"      # Ring 2: Personal notes, internal projects, emails, phone numbers
    SENSITIVE = "SENSITIVE"  # Ring 3: Configuration files, DB credentials, test API keys
    CRITICAL = "CRITICAL"    # Ring 4: Production secrets, private keys, financial credentials


class SecurityPatternType(str, Enum):
    PRIVATE_KEY = "PRIVATE_KEY"
    API_KEY = "API_KEY"
    PASSWORD = "PASSWORD"
    JWT_TOKEN = "JWT_TOKEN"
    BEARER_TOKEN = "BEARER_TOKEN"
    FINANCIAL = "FINANCIAL"
    EMAIL = "EMAIL"
    PHONE = "PHONE"


class DetectedPattern(BaseModel):
    pattern_type: SecurityPatternType
    description: str
    match_count: int
    severity: SensitivityLevel


class DocumentSecurityReport(BaseModel):
    """Sanitized security report without leaking raw secret tokens."""

    id: str = Field(default_factory=lambda: f"sec_{uuid.uuid4().hex[:8]}")
    file_path: str
    sensitivity_level: SensitivityLevel = SensitivityLevel.SAFE
    detected_patterns: List[DetectedPattern] = Field(default_factory=list)
    recommended_permission_ring: int = 1
    redacted_preview: str = ""
    is_safe_to_index: bool = True
    scanned_at: float = Field(default_factory=time.time)


# Compiled Security Detection Regular Expressions
REGEX_PATTERNS: List[Tuple[SecurityPatternType, str, SensitivityLevel, re.Pattern]] = [
    (
        SecurityPatternType.PRIVATE_KEY,
        "Cryptographic Private Key Header",
        SensitivityLevel.CRITICAL,
        re.compile(r"-----BEGIN (?:[A-Z0-9_-]+ )?PRIVATE KEY-----", re.MULTILINE),
    ),
    (
        SecurityPatternType.API_KEY,
        "OpenAI Secret Key",
        SensitivityLevel.CRITICAL,
        re.compile(r"sk-[a-zA-Z0-9-_]{20,}", re.MULTILINE),
    ),
    (
        SecurityPatternType.API_KEY,
        "Anthropic API Key",
        SensitivityLevel.CRITICAL,
        re.compile(r"sk-ant-[a-zA-Z0-9-_]{20,}", re.MULTILINE),
    ),
    (
        SecurityPatternType.API_KEY,
        "AWS Access Key ID",
        SensitivityLevel.CRITICAL,
        re.compile(r"\b(AKIA[0-9A-Z]{16})\b", re.MULTILINE),
    ),
    (
        SecurityPatternType.API_KEY,
        "Stripe Secret / Restricted Key",
        SensitivityLevel.CRITICAL,
        re.compile(r"\b(?:sk_live|rk_live)_[0-9a-zA-Z]{24,}\b", re.MULTILINE),
    ),
    (
        SecurityPatternType.API_KEY,
        "Google AI / Cloud API Key",
        SensitivityLevel.SENSITIVE,
        re.compile(r"\bAIza[0-9A-Za-z-_]{35}\b", re.MULTILINE),
    ),
    (
        SecurityPatternType.JWT_TOKEN,
        "JSON Web Token (JWT)",
        SensitivityLevel.SENSITIVE,
        re.compile(r"\beyJ[A-Za-z0-9-_]{10,}\.eyJ[A-Za-z0-9-_]{10,}\.[A-Za-z0-9-_]{10,}\b", re.MULTILINE),
    ),
    (
        SecurityPatternType.PASSWORD,
        "Hardcoded Password / Secret assignment",
        SensitivityLevel.SENSITIVE,
        re.compile(r"""(?i)(?:password|passwd|secret_key|api_secret)\s*[:=]\s*['"][^'"\s]{4,}['"]""", re.MULTILINE),
    ),
    (
        SecurityPatternType.FINANCIAL,
        "Payment Card Number / Financial ID",
        SensitivityLevel.CRITICAL,
        re.compile(r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b", re.MULTILINE),
    ),
    (
        SecurityPatternType.EMAIL,
        "Email Address",
        SensitivityLevel.PRIVATE,
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", re.MULTILINE),
    ),
    (
        SecurityPatternType.PHONE,
        "Phone Number Pattern",
        SensitivityLevel.PRIVATE,
        re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", re.MULTILINE),
    ),
]


class DocumentSecurityScanner:
    """Scans documents for credentials and PII, enforcing Permission Rings."""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db

    def scan_text(self, text: str, file_path: str = "unknown") -> DocumentSecurityReport:
        """Scan raw document text for sensitive tokens and produce a security report."""
        if not text:
            return DocumentSecurityReport(file_path=file_path)

        detected: List[DetectedPattern] = []
        max_severity = SensitivityLevel.SAFE
        redacted_text = text

        for pat_type, desc, severity, regex in REGEX_PATTERNS:
            matches = list(regex.finditer(text))
            if matches:
                count = len(matches)
                detected.append(
                    DetectedPattern(
                        pattern_type=pat_type,
                        description=desc,
                        match_count=count,
                        severity=severity,
                    )
                )
                # Escalate severity if higher
                if self._severity_rank(severity) > self._severity_rank(max_severity):
                    max_severity = severity

                # Redact raw secret matches in preview
                redacted_text = regex.sub(f"[REDACTED_{pat_type.value}]", redacted_text)

        # Map severity to permission ring
        ring = self._map_ring(max_severity)
        is_safe = max_severity != SensitivityLevel.CRITICAL

        report = DocumentSecurityReport(
            file_path=file_path,
            sensitivity_level=max_severity,
            detected_patterns=detected,
            recommended_permission_ring=ring,
            redacted_preview=redacted_text[:1000],
            is_safe_to_index=is_safe,
        )

        logger.debug(
            f"Security scan for '{Path(file_path).name}': {max_severity.value} (Ring {ring}, {len(detected)} patterns)"
        )
        return report

    async def scan_and_record(
        self,
        text: str,
        file_path: str,
        document_id: Optional[str] = None,
    ) -> DocumentSecurityReport:
        """Scan text and persist security report to database."""
        report = self.scan_text(text, file_path)
        if self.db:
            try:
                patterns_dict = [p.model_dump() for p in report.detected_patterns]
                await self.db.upsert_document_security_report(
                    report_id=report.id,
                    file_path=file_path,
                    sensitivity_level=report.sensitivity_level.value,
                    detected_patterns=patterns_dict,
                    permission_ring=report.recommended_permission_ring,
                    redacted_preview=report.redacted_preview,
                    document_id=document_id,
                )
            except Exception as e:
                logger.warning(f"Failed to record security report in DB: {e}")
        return report

    def _severity_rank(self, level: SensitivityLevel) -> int:
        ranks = {
            SensitivityLevel.SAFE: 1,
            SensitivityLevel.PRIVATE: 2,
            SensitivityLevel.SENSITIVE: 3,
            SensitivityLevel.CRITICAL: 4,
        }
        return ranks.get(level, 1)

    def _map_ring(self, level: SensitivityLevel) -> int:
        rings = {
            SensitivityLevel.SAFE: 1,
            SensitivityLevel.PRIVATE: 2,
            SensitivityLevel.SENSITIVE: 3,
            SensitivityLevel.CRITICAL: 4,
        }
        return rings.get(level, 1)
