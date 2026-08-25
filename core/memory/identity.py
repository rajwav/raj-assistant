"""Identity Intent Detection and Weighted Identity Memory Retrieval for RAJ OS."""

from enum import Enum
import re
import time
from typing import Any, Dict, List, Optional, Tuple
from pydantic import BaseModel, Field

from .database import DatabaseManager
from .models import MemoryCategory, StorageType


class IdentityIntent(str, Enum):
    IDENTITY_USER = "identity_user"          # "Who am I?", "Tell me about myself", "What do you know about me"
    IDENTITY_SYSTEM = "identity_system"      # "Who are you?", "What are you?", "Explain yourself"
    IDENTITY_QUERY = "identity_user"         # Backward-compatibility alias
    GOALS_QUERY = "goals_query"              # "What are my goals?", "What are my priorities?"
    PROJECTS_QUERY = "projects_query"        # "What am I building?", "What projects am I working on?"
    PREFERENCES_QUERY = "preferences_query"  # "Remember my preferences", "What tech stack do I like?"
    REFLECTION_QUERY = "reflection_query"    # "Why did you recommend X?", "What should I focus on next?"
    GENERIC_QUERY = "generic_query"


class IdentityIntentDetector:
    """Classifies user queries to identify self-identity and memory reflection questions."""

    IDENTITY_USER_PATTERNS = [
        r"\bwho\s+am\s+i\b",
        r"\btell\s+me\s+about\s+myself\b",
        r"\bwhat\s+do\s+you\s+know\s+about\s+me\b",
        r"\bmy\s+identity\b",
        r"\bmy\s+profile\b",
        r"\babout\s+me\b",
    ]

    IDENTITY_SYSTEM_PATTERNS = [
        r"\bwho\s+are\s+you\b",
        r"\bwhat\s+are\s+you\b",
        r"\bexplain\s+yourself\b",
        r"\bwhat\s+is\s+your\s+name\b",
        r"\btell\s+me\s+about\s+yourself\b",
        r"\bwhat\s+is\s+raj\s+os\b",
        r"\bwhat\s+can\s+you\s+do\b",
    ]

    GOALS_PATTERNS = [
        r"\bwhat\s+are\s+my\s+goals\b",
        r"\bmy\s+active\s+goals\b",
        r"\bwhat\s+should\s+i\s+achieve\b",
        r"\bwhat\s+are\s+my\s+priorities\b",
        r"\bmy\s+roadmap\b",
    ]

    PROJECTS_PATTERNS = [
        r"\bwhat\s+am\s+i\s+building\b",
        r"\bwhat\s+projects\s+am\s+i\s+working\s+on\b",
        r"\bmy\s+current\s+projects\b",
        r"\bcurrent\s+project\b",
        r"\bwhat\s+is\s+this\s+project\b",
    ]

    PREFERENCES_PATTERNS = [
        r"\bremember\s+my\s+preferences\b",
        r"\bwhat\s+are\s+my\s+preferences\b",
        r"\bwhat\s+tech\s+stack\s+do\s+i\s+(like|prefer)\b",
        r"\bmy\s+coding\s+style\b",
    ]

    REFLECTION_PATTERNS = [
        r"\bwhy\s+did\s+you\s+recommend\b",
        r"\bwhy\s+am\s+i\s+building\b",
        r"\bwhat\s+should\s+i\s+focus\s+on\s+next\b",
        r"\bwhat\s+is\s+my\s+next\s+step\b",
        r"\bwhy\s+should\s+i\s+use\b",
        r"\bwhy\s+not\b",
    ]

    def detect(self, query: str) -> Tuple[IdentityIntent, float]:
        """Detect if the query is an identity/reflection query with a confidence score."""
        q = query.lower().strip()

        for pat in self.IDENTITY_SYSTEM_PATTERNS:
            if re.search(pat, q):
                return IdentityIntent.IDENTITY_SYSTEM, 0.98

        for pat in self.IDENTITY_USER_PATTERNS:
            if re.search(pat, q):
                return IdentityIntent.IDENTITY_USER, 0.98

        for pat in self.GOALS_PATTERNS:
            if re.search(pat, q):
                return IdentityIntent.GOALS_QUERY, 0.95

        for pat in self.PROJECTS_PATTERNS:
            if re.search(pat, q):
                return IdentityIntent.PROJECTS_QUERY, 0.95

        for pat in self.PREFERENCES_PATTERNS:
            if re.search(pat, q):
                return IdentityIntent.PREFERENCES_QUERY, 0.95

        for pat in self.REFLECTION_PATTERNS:
            if re.search(pat, q):
                return IdentityIntent.REFLECTION_QUERY, 0.92

        # Keyword heuristics
        if "who are you" in q or "what are you" in q or "explain yourself" in q:
            return IdentityIntent.IDENTITY_SYSTEM, 0.95
        if "who am i" in q or "my identity" in q or "about myself" in q:
            return IdentityIntent.IDENTITY_USER, 0.90
        if "my goals" in q:
            return IdentityIntent.GOALS_QUERY, 0.88
        if "what am i building" in q or "my projects" in q:
            return IdentityIntent.PROJECTS_QUERY, 0.88

        return IdentityIntent.GENERIC_QUERY, 0.0


class WeightedIdentityMemoryRetriever:
    """Retrieves and ranks identity-relevant memories from SQLite with weighted scoring."""

    IDENTITY_KEYWORDS = {
        "user", "raj", "goal", "project", "preference", "skill", "principle",
        "innosphere", "mission", "vision", "startup", "architecture", "python",
        "fastapi", "sqlite", "autonomous", "learning"
    }

    def __init__(self, db: DatabaseManager):
        self.db = db

    async def retrieve_identity_memories(self, query: str = "Who am I?", limit: int = 10) -> List[Dict[str, Any]]:
        """
        Calculates weighted identity relevance:
        Relevance Score = (0.50 * keyword_match) + (0.30 * importance_score) + (0.20 * recency_score)
        """
        if not self.db or not self.db._db:
            return []

        # Extract search terms from query + identity dictionary
        q_words = set(re.findall(r"\w+", query.lower()))
        target_keywords = q_words.union(self.IDENTITY_KEYWORDS)

        query_sql = """
            SELECT id, content, source_type, importance, created_at
            FROM semantic_memory
            ORDER BY created_at DESC
            LIMIT 50
        """

        memories = []
        now = time.time()

        async with self.db._db.execute(query_sql) as cur:
            rows = await cur.fetchall()
            for r in rows:
                content = (r["content"] or "").lower()
                importance = float(r["importance"] or 1.0)
                source_type = str(r["source_type"] or "conversation")
                try:
                    created_at = float(r["created_at"]) if isinstance(r["created_at"], (int, float)) else now
                except Exception:
                    created_at = now

                # 1. Keyword overlap
                content_words = set(re.findall(r"\w+", content))
                overlap = len(target_keywords.intersection(content_words))
                keyword_score = min(1.0, overlap / 3.0)

                # Bonus for permanent source_type or profile/procedural
                if source_type in ("permanent", "preference", "user", "project", "skill_registry"):
                    importance = max(importance, 1.5)

                norm_importance = min(1.0, importance / 2.0)

                # 2. Recency score (decay over 30 days)
                age_days = (now - created_at) / 86400.0
                recency_score = max(0.2, 1.0 - (age_days / 30.0))

                # Weighted Relevance Calculation
                relevance = (0.50 * keyword_score) + (0.30 * norm_importance) + (0.20 * recency_score)

                memories.append({
                    "id": r["id"],
                    "source_type": source_type,
                    "content": r["content"],
                    "importance_score": importance,
                    "relevance_score": round(relevance, 3),
                    "created_at": created_at,
                })

        # Sort by relevance score descending
        memories.sort(key=lambda x: x["relevance_score"], reverse=True)
        return memories[:limit]
