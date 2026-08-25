"""Memory Retrieval Service for RAJ OS (`core/memory/retrieval_service.py`).

Provides intelligent, multi-factor memory recall across SQLite semantic_memory:
- Lexical / Keyword token overlap
- Importance score weighting (permanent / high-importance priority)
- Domain / Category relevance matching
- Recency weighting
- Strict irrelevant memory filtering
- Confidence scoring
"""

from datetime import datetime, timezone
import logging
import math
import re
import time
from typing import Any, Dict, List, Optional, Set, Tuple
from pydantic import BaseModel, Field

from .database import DatabaseManager
from .models import MemoryCategory, StorageType

logger = logging.getLogger("raj.memory.retrieval_service")

# Stopwords to filter out during tokenization
STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "as", "at", "be", "because", "been", "before", "being", "below",
    "between", "both", "but", "by", "could", "did", "do", "does", "doing", "down",
    "during", "each", "few", "for", "from", "further", "had", "has", "have",
    "having", "he", "her", "here", "hers", "herself", "him", "himself", "his",
    "how", "i", "if", "in", "into", "is", "it", "its", "itself", "let", "me",
    "more", "most", "my", "myself", "no", "nor", "not", "of", "off", "on",
    "once", "only", "or", "other", "ought", "our", "ours", "ourselves", "out",
    "over", "own", "same", "she", "should", "so", "some", "such", "than",
    "that", "the", "their", "theirs", "them", "themselves", "then", "there",
    "these", "they", "this", "those", "through", "to", "too", "under", "until",
    "up", "very", "was", "we", "were", "what", "when", "where", "which",
    "while", "who", "whom", "why", "with", "would", "you", "your", "yours",
    "yourself", "yourselves", "next", "can", "will", "shall", "tell", "show"
}

# Category semantic keyword mappings for intent alignment
CATEGORY_INTENT_KEYWORDS: Dict[str, Set[str]] = {
    "identity": {"birthday", "born", "birth", "age", "name", "who", "identity", "student", "role", "bio", "profile", "myself"},
    "goal": {"goal", "goals", "build", "create", "launch", "aim", "target", "vision", "startup", "company", "career", "future", "innosphere", "robotics", "project"},
    "preference": {"prefer", "preference", "style", "like", "love", "favorite", "choice", "use", "stack", "language", "python", "rust", "dark", "light", "format"},
    "project": {"project", "repo", "repository", "codebase", "architecture", "module", "service", "raj", "innosphere", "system"},
    "knowledge": {"know", "learn", "how", "concept", "algorithm", "definition", "technique", "documentation"},
}


class RetrievedMemoryItem(BaseModel):
    """Structured memory retrieved with relevancy and confidence scoring."""

    id: str
    content: str
    category: str = "knowledge"
    storage_type: str = "permanent"
    importance: float = 0.5
    relevance_score: float = 0.0
    confidence_score: float = 0.0
    created_at: str = ""
    matched_keywords: List[str] = Field(default_factory=list)


class MemoryRetrievalService:
    """Intelligent semantic recall service for proactive memory context injection."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    def _tokenize(self, text: str) -> Set[str]:
        """Extract normalized alphanumeric tokens, discarding stop words."""
        if not text:
            return set()
        words = re.findall(r"[a-z0-9\_\-]+", text.lower())
        return {w for w in words if len(w) > 1 and w not in STOPWORDS}

    def _compute_lexical_similarity(self, query_tokens: Set[str], text: str) -> Tuple[float, List[str]]:
        """Compute lexical similarity score and list matched keywords."""
        if not query_tokens or not text:
            return 0.0, []

        doc_tokens = self._tokenize(text)
        if not doc_tokens:
            return 0.0, []

        matched = list(query_tokens & doc_tokens)

        # Check for substring matches (e.g. 'innosphere' in 'innosphere ai')
        text_lower = text.lower()
        for qt in query_tokens:
            if qt in text_lower and qt not in matched:
                matched.append(qt)

        if not matched:
            return 0.0, []

        # Overlap coefficient combined with Jaccard
        overlap = len(matched) / max(1, len(query_tokens))
        jaccard = len(matched) / max(1, len(query_tokens | doc_tokens))
        score = (0.7 * overlap) + (0.3 * jaccard)
        return min(1.0, score), matched

    def _compute_category_boost(self, query_tokens: Set[str], category: str) -> float:
        """Compute semantic category relevance boost."""
        cat_lower = category.lower()
        intent_kws = CATEGORY_INTENT_KEYWORDS.get(cat_lower, set())
        if not intent_kws or not query_tokens:
            return 0.0

        matches = query_tokens & intent_kws
        if matches:
            return min(0.30, 0.15 * len(matches))
        return 0.0

    def _compute_recency_score(self, created_at_str: str) -> float:
        """Calculate recency score with gentle half-life decay."""
        if not created_at_str:
            return 1.0
        try:
            created_dt = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
            age_days = max(0.0, (datetime.now(timezone.utc) - created_dt).total_seconds() / 86400.0)
            # 30 day half-life
            return math.exp(-0.023 * age_days)
        except Exception:
            return 1.0

    async def retrieve_relevant_context(
        self,
        query: str,
        top_k: int = 5,
        min_relevance: float = 0.20,
    ) -> List[RetrievedMemoryItem]:
        """Search and rank semantic memories relevant to the query with strict noise filtering."""
        if not query or not query.strip():
            return []

        assert self.db._db is not None
        query_tokens = self._tokenize(query)

        # Fetch candidate memories from SQLite semantic_memory
        sql = "SELECT id, content, source_type, importance, created_at FROM semantic_memory ORDER BY importance DESC, created_at DESC LIMIT 100"
        async with self.db._db.execute(sql) as cur:
            rows = await cur.fetchall()

        candidates: List[RetrievedMemoryItem] = []

        for r in rows:
            mem_id = str(r["id"])
            content = str(r["content"])
            source_type = str(r["source_type"] or "knowledge")
            importance = float(r["importance"] or 0.5)
            created_at = str(r["created_at"] or "")

            lexical_score, matched_kws = self._compute_lexical_similarity(query_tokens, content)
            cat_boost = self._compute_category_boost(query_tokens, source_type)
            recency = self._compute_recency_score(created_at)

            # Strict relevance calculation
            # If no lexical match and no category relevance, do not match irrelevant memories
            if lexical_score == 0.0 and cat_boost == 0.0:
                continue

            # Composite Multi-Factor Scoring
            relevance = (0.55 * lexical_score) + (0.25 * importance) + (0.15 * cat_boost) + (0.05 * recency)
            confidence = min(1.0, (0.60 * lexical_score) + (0.40 * importance))

            if relevance >= min_relevance or (lexical_score > 0.3 and importance >= 0.8):
                candidates.append(
                    RetrievedMemoryItem(
                        id=mem_id,
                        content=content,
                        category=source_type,
                        storage_type="permanent" if importance >= 0.5 else "temporary",
                        importance=round(importance, 2),
                        relevance_score=round(relevance, 3),
                        confidence_score=round(confidence, 3),
                        created_at=created_at,
                        matched_keywords=matched_kws,
                    )
                )

        # Rank by relevance score descending, then importance descending
        candidates.sort(key=lambda m: (m.relevance_score, m.importance), reverse=True)
        return candidates[:top_k]

    async def search_memories(self, query: str, top_k: int = 10) -> List[RetrievedMemoryItem]:
        """Perform search over semantic_memory for CLI/REPL memory search commands."""
        return await self.retrieve_relevant_context(query=query, top_k=top_k, min_relevance=0.10)

    def format_context_block(self, memories: List[RetrievedMemoryItem]) -> str:
        """Format retrieved memories into a high-priority system context prompt."""
        if not memories:
            return ""

        lines = [
            "### RELEVANT USER MEMORIES (PERSONAL CONTEXT)",
            "The following personal memories are retrieved from the user's permanent memory store and must be respected when formulating your answer:",
        ]
        for m in memories:
            cat_label = m.category.upper()
            lines.append(f"- [{cat_label}] {m.content}")

        return "\n".join(lines) + "\n"

    async def get_memory_stats(self) -> Dict[str, Any]:
        """Retrieve aggregated memory health statistics from SQLite."""
        assert self.db._db is not None

        stats: Dict[str, Any] = {
            "total_memories": 0,
            "permanent_count": 0,
            "temporary_count": 0,
            "goals_count": 0,
            "preferences_count": 0,
            "knowledge_count": 0,
            "identity_count": 0,
            "last_updated": "Never",
        }

        async with self.db._db.execute("SELECT COUNT(*), MAX(created_at) FROM semantic_memory") as cur:
            row = await cur.fetchone()
            if row:
                stats["total_memories"] = row[0] or 0
                stats["last_updated"] = str(row[1] or "Never")

        async with self.db._db.execute("SELECT COUNT(*) FROM semantic_memory WHERE importance >= 0.5") as cur:
            row = await cur.fetchone()
            if row:
                stats["permanent_count"] = row[0] or 0
                stats["temporary_count"] = stats["total_memories"] - stats["permanent_count"]

        # Category breakdowns
        async with self.db._db.execute("SELECT source_type, COUNT(*) FROM semantic_memory GROUP BY source_type") as cur:
            rows = await cur.fetchall()
            for r in rows:
                st = (r[0] or "knowledge").lower()
                cnt = r[1] or 0
                if "goal" in st:
                    stats["goals_count"] += cnt
                elif "pref" in st:
                    stats["preferences_count"] += cnt
                elif "ident" in st:
                    stats["identity_count"] += cnt
                else:
                    stats["knowledge_count"] += cnt

        return stats
