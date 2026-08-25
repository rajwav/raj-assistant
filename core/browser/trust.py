"""Domain Trust & Authority Manager for Browser Intelligence."""

import logging
from typing import Dict, List, Optional
from urllib.parse import urlparse
from ..memory.database import DatabaseManager
from .models import DomainCategory, TrustLevel

logger = logging.getLogger("raj.browser.trust")

DEFAULT_KNOWN_DOMAINS: Dict[str, tuple[TrustLevel, DomainCategory, str]] = {
    # Official Technical Documentation
    "docs.python.org": (TrustLevel.OFFICIAL_DOCS, DomainCategory.DOCUMENTATION, "Official Python Language Documentation"),
    "peps.python.org": (TrustLevel.OFFICIAL_DOCS, DomainCategory.DOCUMENTATION, "Python Enhancement Proposals"),
    "pytorch.org": (TrustLevel.OFFICIAL_DOCS, DomainCategory.DOCUMENTATION, "PyTorch Deep Learning Documentation"),
    "fastapi.tiangolo.com": (TrustLevel.OFFICIAL_DOCS, DomainCategory.DOCUMENTATION, "FastAPI Framework Documentation"),
    "docs.pytest.org": (TrustLevel.OFFICIAL_DOCS, DomainCategory.DOCUMENTATION, "Pytest Testing Framework Documentation"),
    "sqlite.org": (TrustLevel.OFFICIAL_DOCS, DomainCategory.DOCUMENTATION, "Official SQLite Database Documentation"),
    "developer.apple.com": (TrustLevel.OFFICIAL_DOCS, DomainCategory.DOCUMENTATION, "Apple Developer Documentation"),

    # Scientific Research & Code Repositories
    "arxiv.org": (TrustLevel.VERIFIED, DomainCategory.RESEARCH, "Cornell University Open Scientific Research Repository"),
    "github.com": (TrustLevel.VERIFIED, DomainCategory.CODE_REPOSITORY, "Open Source Code Repository"),
    "huggingface.co": (TrustLevel.VERIFIED, DomainCategory.RESEARCH, "AI Models and Datasets Hub"),
    "en.wikipedia.org": (TrustLevel.VERIFIED, DomainCategory.DOCUMENTATION, "Wikipedia Free Encyclopedia"),
    "nature.com": (TrustLevel.VERIFIED, DomainCategory.RESEARCH, "Nature Scientific Journal"),

    # Developer Community
    "stackoverflow.com": (TrustLevel.COMMUNITY, DomainCategory.COMMUNITY_FORUM, "Stack Overflow Technical Q&A"),
    "news.ycombinator.com": (TrustLevel.COMMUNITY, DomainCategory.COMMUNITY_FORUM, "Hacker News Developer Community"),
    "reddit.com": (TrustLevel.COMMUNITY, DomainCategory.COMMUNITY_FORUM, "Reddit Community Discussions"),
}


class DomainTrustManager:
    """Classifies and verifies web domains according to trust standards."""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db
        self._memory_cache: Dict[str, tuple[TrustLevel, DomainCategory, str]] = dict(DEFAULT_KNOWN_DOMAINS)

    @staticmethod
    def extract_domain(url: str) -> str:
        """Extract clean hostname/domain from URL."""
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        parsed = urlparse(url)
        netloc = parsed.netloc.lower().split(":")[0]
        # Remove common 'www.' prefix
        if netloc.startswith("www."):
            netloc = netloc[4:]
        return netloc or "unknown"

    async def evaluate_trust(self, url_or_domain: str) -> tuple[TrustLevel, DomainCategory]:
        """Determine the trust level and category for a given URL or domain."""
        domain = self.extract_domain(url_or_domain)

        # 1. Check DB for custom / user override
        if self.db:
            try:
                db_record = await self.db.get_domain_trust(domain)
                if db_record:
                    level = TrustLevel(db_record.get("trust_level", "UNVERIFIED"))
                    cat = DomainCategory(db_record.get("category", "UNKNOWN"))
                    return level, cat
            except Exception as e:
                logger.debug(f"DB lookup failed for domain {domain}: {e}")

        # 2. Check in-memory catalog
        if domain in self._memory_cache:
            level, cat, _ = self._memory_cache[domain]
            return level, cat

        # Check suffix matching (e.g. subdomains of known domains)
        for known_domain, (level, cat, _) in self._memory_cache.items():
            if domain.endswith("." + known_domain):
                return level, cat

        return TrustLevel.UNVERIFIED, DomainCategory.UNKNOWN

    async def register_trust(
        self,
        domain: str,
        trust_level: TrustLevel,
        category: DomainCategory = DomainCategory.UNKNOWN,
        notes: str = "",
    ) -> None:
        """Register or override domain trust classification."""
        clean_domain = self.extract_domain(domain)
        self._memory_cache[clean_domain] = (trust_level, category, notes)
        if self.db:
            try:
                await self.db.upsert_domain_trust(
                    domain=clean_domain,
                    trust_level=trust_level.value,
                    category=category.value,
                    notes=notes,
                )
            except Exception as e:
                logger.warning(f"Failed to persist domain trust for {clean_domain}: {e}")
