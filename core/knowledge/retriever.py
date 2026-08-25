"""Knowledge Retriever searching concept graph, previous notes, and related learning history."""

import logging
import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from ..memory.database import DatabaseManager
from .graph import KnowledgeGraph
from .models import ConceptNode, KnowledgeCategory

logger = logging.getLogger("raj.knowledge.retriever")


class KnowledgeRetrievalResult(BaseModel):
    """Synthesized knowledge retrieved for a query."""

    query: str
    primary_concept: Optional[ConceptNode] = None
    related_concepts: List[str] = Field(default_factory=list)
    key_takeaways: List[str] = Field(default_factory=list)
    learning_context_summary: str = ""
    mastery_level: float = 0.5


class KnowledgeRetriever:
    """Retrieves relevant concepts, graph connections, and learning history for technical inquiries."""

    def __init__(self, db: DatabaseManager, graph: Optional[KnowledgeGraph] = None):
        self.db = db
        self.graph = graph or KnowledgeGraph(db)

    async def retrieve_knowledge(self, query: str) -> KnowledgeRetrievalResult:
        """Find matching concept and related graph neighbors for query."""
        all_concepts = await self.graph.list_all_concepts()
        if not all_concepts:
            return KnowledgeRetrievalResult(query=query, learning_context_summary="No concepts indexed in knowledge graph yet.")

        q_clean = query.lower()
        q_words = set(re.findall(r"\w+", q_clean))

        best_concept: Optional[ConceptNode] = None
        best_match_score = 0

        for c in all_concepts:
            c_words = set(re.findall(r"\w+", f"{c.name} {c.summary}".lower()))
            overlap = len(q_words.intersection(c_words))
            if c.name.lower() in q_clean:
                overlap += 5 # Exact entity match bonus

            if overlap > best_match_score:
                best_match_score = overlap
                best_concept = c

        if not best_concept:
            return KnowledgeRetrievalResult(query=query, learning_context_summary="No direct knowledge graph match found.")

        # Query graph relationships for neighbors
        relations = await self.graph.get_related_concepts(best_concept.name)
        related_names = [r.get("target_name") for r in relations if r.get("target_name") and r.get("target_name") != best_concept.name]

        summary_lines = [
            f"Concept: {best_concept.name} ({best_concept.category.value.upper()})",
            f"Summary: {best_concept.summary}",
            f"Mastery Level: {int(best_concept.mastery_level * 100)}%",
        ]
        if related_names:
            summary_lines.append(f"Connected Graph Concepts: {', '.join(related_names[:5])}")

        return KnowledgeRetrievalResult(
            query=query,
            primary_concept=best_concept,
            related_concepts=related_names,
            key_takeaways=best_concept.key_takeaways,
            learning_context_summary="\n".join(summary_lines),
            mastery_level=best_concept.mastery_level,
        )
