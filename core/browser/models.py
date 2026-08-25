"""Data models for Autonomous Browser Intelligence Engine."""

from enum import Enum
import time
import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TrustLevel(str, Enum):
    OFFICIAL_DOCS = "OFFICIAL_DOCS"  # E.g. python.org, peps.python.org, pytorch.org
    VERIFIED = "VERIFIED"            # E.g. arxiv.org, github.com, nature.com
    COMMUNITY = "COMMUNITY"          # E.g. stackoverflow.com, reddit.com
    UNVERIFIED = "UNVERIFIED"        # General web pages
    UNTRUSTED = "UNTRUSTED"          # Known low-quality / scraper farms
    MALICIOUS = "MALICIOUS"          # Phishing / malware domains (blocked)


class DomainCategory(str, Enum):
    DOCUMENTATION = "DOCUMENTATION"
    RESEARCH = "RESEARCH"
    CODE_REPOSITORY = "CODE_REPOSITORY"
    COMMUNITY_FORUM = "COMMUNITY_FORUM"
    NEWS = "NEWS"
    UNKNOWN = "UNKNOWN"


class WebPageContent(BaseModel):
    """Clean extracted content from a fetched web page."""

    id: str = Field(default_factory=lambda: f"page_{uuid.uuid4().hex[:8]}")
    url: str
    domain: str
    title: str = ""
    markdown_text: str = ""
    summary: str = ""
    status_code: int = 200
    content_hash_sha256: str = ""
    links: List[str] = Field(default_factory=list)
    trust_level: TrustLevel = TrustLevel.UNVERIFIED
    permission_ring: int = 1
    is_error: bool = False
    error_message: Optional[str] = None
    fetched_at: float = Field(default_factory=time.time)


class SearchResult(BaseModel):
    """Standardized web search result item."""

    rank: int
    title: str
    url: str
    snippet: str
    domain: str = ""
    trust_level: TrustLevel = TrustLevel.UNVERIFIED


class SearchResponse(BaseModel):
    """Aggregated web search results for a given query."""

    query: str
    engine: str = "duckduckgo"
    results: List[SearchResult] = Field(default_factory=list)
    total_results: int = 0
    searched_at: float = Field(default_factory=time.time)


class BrowserSessionInfo(BaseModel):
    """Active or historical browser execution context."""

    id: str = Field(default_factory=lambda: f"bsess_{uuid.uuid4().hex[:8]}")
    session_name: str
    status: str = "ACTIVE"
    total_pages_visited: int = 0
    permission_ring: int = 1
    created_at: float = Field(default_factory=time.time)
    closed_at: Optional[float] = None
