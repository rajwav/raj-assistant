"""Hybrid Document Retriever combining FTS5 BM25, Knowledge Graph matching, and document importance."""

import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from ..knowledge.graph import KnowledgeGraph
from ..memory.database import DatabaseManager

logger = logging.getLogger("raj.documents.retriever")


class DocumentSearchResult(BaseModel):
    """A scored document chunk retrieved for a search query."""

    chunk_id: str
    document_id: str
    file_name: str = ""
    title: str = ""
    header_path: str = ""
    content: str
    relevance_score: float = Field(ge=0.0, le=1.0)
    bm25_score: float = 0.0
    knowledge_score: float = 0.0


class DocumentRetriever:
    """Hybrid search engine querying SQLite FTS5 and Knowledge Graph concepts."""

    def __init__(
        self,
        db: DatabaseManager,
        graph: Optional[KnowledgeGraph] = None,
    ):
        self.db = db
        self.graph = graph or KnowledgeGraph(db)

    async def search(self, query: str, limit: int = 10) -> List[DocumentSearchResult]:
        """Execute hybrid search balancing BM25 keywords, graph concepts, and document importance."""
        if not query.strip():
            return []

        # 1. Query SQLite FTS5 BM25 Virtual Table
        fts_rows = await self.db.search_document_chunks_fts(query, limit=limit * 2)
        if not fts_rows:
            return []

        # 2. Extract potential matching concepts from Knowledge Graph
        query_words = [w.lower() for w in query.split() if len(w) > 2]
        known_concepts = set()
        try:
            all_nodes = await self.graph.list_all_concepts()
            for node in all_nodes:
                if any(w in node.name.lower() for w in query_words):
                    known_concepts.add(node.name.lower())
        except Exception:
            pass

        results: List[DocumentSearchResult] = []

        for idx, row in enumerate(fts_rows):
            # Normalize BM25 rank score (in FTS5, lower or negative is often better rank)
            bm25_raw = float(row.get("bm25_rank", 0.0))
            # Position decay score: higher rank index -> higher base match
            bm25_normalized = max(0.1, 1.0 - (idx * 0.08))

            # Knowledge Graph score: boost if chunk or title mentions recognized domain concepts
            content_lower = row["content"].lower()
            kg_matches = sum(1 for c in known_concepts if c in content_lower or c in row.get("title", "").lower())
            kg_score = min(1.0, kg_matches * 0.4)

            # Document importance weight (default 0.7)
            doc_importance = 0.7

            # Hybrid Score formula: 0.60 * FTS5 + 0.25 * KG + 0.15 * Importance
            final_score = round(
                (0.60 * bm25_normalized) + (0.25 * kg_score) + (0.15 * doc_importance),
                3,
            )

            # Fetch file name from document metadata if needed
            doc_meta = await self.db.get_indexed_document(row["document_id"])
            file_name = doc_meta["file_name"] if doc_meta else "document"

            results.append(
                DocumentSearchResult(
                    chunk_id=row["chunk_id"],
                    document_id=row["document_id"],
                    file_name=file_name,
                    title=row.get("title") or file_name,
                    header_path=row.get("header_path", ""),
                    content=row["content"],
                    relevance_score=min(1.0, final_score),
                    bm25_score=bm25_normalized,
                    knowledge_score=kg_score,
                )
            )

        # Sort descending by hybrid relevance score
        results.sort(key=lambda x: x.relevance_score, reverse=True)
        return results[:limit]

    async def retrieve_context(self, query: str, max_tokens: int = 1500) -> str:
        """Assemble relevant document chunks into formatted LLM prompt context."""
        matches = await self.search(query, limit=5)
        if not matches:
            return ""

        context_parts = ["### Relevant Indexed Document Context:"]
        total_tokens = 0

        for m in matches:
            tokens = int(len(m.content) / 4.0)
            if total_tokens + tokens > max_tokens:
                break

            header = f"\n[Source: {m.file_name} | {m.header_path} (Relevance: {int(m.relevance_score*100)}%)]"
            context_parts.append(f"{header}\n{m.content}")
            total_tokens += tokens

        return "\n".join(context_parts)
