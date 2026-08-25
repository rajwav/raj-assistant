"""Knowledge Graph Manager storing concepts and relationship edges in SQLite."""

from datetime import datetime, timedelta, timezone
import logging
import uuid
from typing import Any, Dict, List, Optional, Tuple
from ..memory.database import DatabaseManager
from .models import ConceptNode, ConceptRelationship, KnowledgeCategory, RelationshipType

logger = logging.getLogger("raj.knowledge.graph")


class KnowledgeGraph:
    """Manages concepts, links, and graph traversals for personal technical knowledge."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    async def add_concept(
        self,
        name: str,
        category: KnowledgeCategory = KnowledgeCategory.GENERAL,
        summary: str = "",
        key_takeaways: Optional[List[str]] = None,
        mastery_level: float = 0.5,
        review_interval_days: int = 1,
        source_uri: Optional[str] = None,
    ) -> ConceptNode:
        """Create or update a concept node."""
        concept = ConceptNode(
            name=name.strip(),
            category=category,
            summary=summary or f"Core concept: {name}",
            key_takeaways=key_takeaways or [],
            mastery_level=mastery_level,
            review_interval_days=review_interval_days,
            source_uri=source_uri,
        )

        # Set initial review due (1 day by default)
        due_ts = (datetime.now(timezone.utc) + timedelta(days=review_interval_days)).isoformat()
        concept.next_review_due = due_ts

        await self.db.create_knowledge_concept(
            concept_id=concept.id,
            name=concept.name,
            category=concept.category.value,
            summary=concept.summary,
            key_takeaways=concept.key_takeaways,
            mastery_level=concept.mastery_level,
            review_interval_days=concept.review_interval_days,
            source_uri=concept.source_uri,
            next_review_due=due_ts,
        )
        logger.info(f"Added Knowledge Concept [{concept.category.value.upper()}]: '{concept.name}'")
        return concept

    async def get_concept(self, name_or_id: str) -> Optional[ConceptNode]:
        """Fetch concept node by name or ID."""
        data = await self.db.get_knowledge_concept(name_or_id)
        if not data:
            return None
        return ConceptNode(
            id=data["id"],
            name=data["name"],
            category=KnowledgeCategory(data["category"]),
            summary=data.get("summary", ""),
            key_takeaways=data.get("key_takeaways", []),
            mastery_level=data.get("mastery_level", 0.5),
            review_interval_days=data.get("review_interval_days", 1),
            last_reviewed_at=data.get("last_reviewed_at"),
            next_review_due=data.get("next_review_due"),
            source_uri=data.get("source_uri"),
        )

    async def link_concepts(
        self,
        source_name_or_id: str,
        target_name_or_id: str,
        relationship_type: RelationshipType = RelationshipType.RELATED_TO,
        weight: float = 1.0,
    ) -> None:
        """Create a relationship edge between two concepts (creating placeholder if not existing)."""
        src = await self.get_concept(source_name_or_id)
        if not src:
            src = await self.add_concept(name=source_name_or_id)

        tgt = await self.get_concept(target_name_or_id)
        if not tgt:
            tgt = await self.add_concept(name=target_name_or_id)

        rel_id = f"rel_{uuid.uuid4().hex[:8]}"
        await self.db.add_knowledge_relationship(
            rel_id=rel_id,
            source_id=src.id,
            target_id=tgt.id,
            relation_type=relationship_type.value,
            weight=weight,
        )
        logger.info(f"Linked Concept '{src.name}' --[{relationship_type.value}]--> '{tgt.name}'")

    async def get_related_concepts(self, concept_id_or_name: str) -> List[Dict[str, Any]]:
        """Fetch all directly connected concepts and relationship types."""
        c = await self.get_concept(concept_id_or_name)
        if not c:
            return []
        return await self.db.get_concept_relationships(c.id)

    async def list_all_concepts(self, category: Optional[KnowledgeCategory] = None) -> List[ConceptNode]:
        """List all concepts with optional category filter."""
        cat_str = category.value if category else None
        rows = await self.db.list_knowledge_concepts(category=cat_str)
        results = []
        for r in rows:
            try:
                results.append(ConceptNode(
                    id=r["id"],
                    name=r["name"],
                    category=KnowledgeCategory(r["category"]),
                    summary=r.get("summary", ""),
                    key_takeaways=r.get("key_takeaways", []),
                    mastery_level=r.get("mastery_level", 0.5),
                    review_interval_days=r.get("review_interval_days", 1),
                    last_reviewed_at=r.get("last_reviewed_at"),
                    next_review_due=r.get("next_review_due"),
                    source_uri=r.get("source_uri"),
                ))
            except Exception as e:
                logger.warning(f"Error parsing concept node: {e}")
        return results
