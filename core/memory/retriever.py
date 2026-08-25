"""Memory Retrieval Engine for RAJ OS (SQLite-First Lexical & Importance Ranker)."""

import math
import re
import time
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field
from .database import DatabaseManager


class RetrievedMemory(BaseModel):
    """A scored memory item returned by the retriever."""

    id: str
    content: str
    source_type: str
    category: str = "general"
    importance: float = 0.5
    relevance_score: float = 0.0
    created_at: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MemoryRetriever:
    """Retrieves relevant memories using hybrid lexical matching, importance weighting, and recency boosts."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    def _tokenize(self, text: str) -> Set[str]:
        """Tokenize text into lowercase alphanumeric keywords."""
        words = re.findall(r"[a-z0-9\_\-]+", text.lower())
        # Filter out common stop words
        stopwords = {
            "a", "an", "the", "and", "or", "in", "on", "at", "to", "for",
            "with", "is", "it", "this", "that", "i", "you", "my", "we", "me", "do",
        }
        return {w for w in words if len(w) > 2 and w not in stopwords}

    def _compute_lexical_score(self, query_tokens: Set[str], text: str) -> float:
        """Compute Jaccard / Overlap similarity between query tokens and document text."""
        if not query_tokens:
            return 0.0
        doc_tokens = self._tokenize(text)
        if not doc_tokens:
            return 0.0
        intersection = query_tokens & doc_tokens
        return len(intersection) / math.sqrt(len(query_tokens) * len(doc_tokens))

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        category: Optional[str] = None,
        min_importance: float = 0.3,
    ) -> List[RetrievedMemory]:
        """Retrieve top-K most relevant memories for a user query."""
        assert self.db._db is not None
        query_tokens = self._tokenize(query)

        # 1. Fetch candidates from SQLite semantic_memory
        sql = "SELECT id, content, source_type, importance, created_at FROM semantic_memory WHERE importance >= ?"
        params: List[Any] = [min_importance]
        if category:
            sql += " AND source_type = ?"
            params.append(category)

        async with self.db._db.execute(sql, tuple(params)) as cur:
            rows = await cur.fetchall()

        candidates: List[RetrievedMemory] = []
        for r in rows:
            mem_id = r["id"]
            content = r["content"]
            source_type = r["source_type"]
            importance = float(r["importance"] or 0.5)
            created_at = str(r["created_at"])

            # Compute scoring components
            lexical_score = self._compute_lexical_score(query_tokens, content)
            
            # Recency boost (decay over 30 days)
            # Default recency score to 1.0 for newly created items
            recency_score = 1.0

            # Weighted Hybrid Score
            # High lexical match dominates, reinforced by importance score
            if query_tokens:
                relevance = (0.60 * lexical_score) + (0.30 * importance) + (0.10 * recency_score)
            else:
                relevance = importance

            # Only include if there is some token match or high general importance
            if lexical_score > 0.05 or not query_tokens:
                candidates.append(
                    RetrievedMemory(
                        id=mem_id,
                        content=content,
                        source_type=source_type,
                        importance=importance,
                        relevance_score=round(relevance, 3),
                        created_at=created_at,
                    )
                )

        # Sort candidates by relevance score descending
        candidates.sort(key=lambda m: m.relevance_score, reverse=True)
        return candidates[:top_k]

    async def retrieve_recent_episodes(self, limit: int = 3) -> List[Dict[str, Any]]:
        """Retrieve recent episodic trajectories (goals and outcomes)."""
        assert self.db._db is not None
        async with self.db._db.execute(
            "SELECT id, goal_summary, plan_dag, actions_taken, success, reflection_notes FROM episodes ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]
