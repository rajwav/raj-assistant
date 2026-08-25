"""Spaced Repetition Review Engine for technical concept retention."""

from datetime import datetime, timedelta, timezone
import logging
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .graph import KnowledgeGraph
from .models import ConceptNode, KnowledgeCategory, SpacedReviewItem

logger = logging.getLogger("raj.knowledge.review")


class SpacedReviewEngine:
    """Schedules, ranks, and records spaced repetition reviews for knowledge concepts."""

    INTERVAL_STAGES = [1, 3, 7, 14, 30, 60, 90]

    def __init__(self, db: DatabaseManager, graph: Optional[KnowledgeGraph] = None):
        self.db = db
        self.graph = graph or KnowledgeGraph(db)

    async def get_due_reviews(self, limit: int = 10) -> List[SpacedReviewItem]:
        """Fetch concepts due for review today."""
        rows = await self.db.get_due_knowledge_reviews(limit=limit)
        items = []
        for r in rows:
            mastery = float(r.get("mastery_level", 0.5))
            status = "mastered" if mastery >= 0.90 else "due_today"
            items.append(SpacedReviewItem(
                concept_id=r["id"],
                name=r["name"],
                category=KnowledgeCategory(r["category"]),
                mastery_level=mastery,
                review_interval_days=int(r.get("review_interval_days", 1)),
                due_status=status,
            ))
        return items

    async def record_review(self, concept_id_or_name: str, recall_quality: float = 1.0) -> Optional[ConceptNode]:
        """
        Record a review turn:
        recall_quality: 0.0 (forgot) to 1.0 (perfect recall).
        Advances interval stage if successful, resets if forgotten.
        """
        concept = await self.graph.get_concept(concept_id_or_name)
        if not concept:
            return None

        # Update interval
        curr_interval = concept.review_interval_days
        if recall_quality >= 0.7:
            # Advance to next interval stage
            next_interval = curr_interval * 2 if curr_interval < 30 else curr_interval + 30
            new_mastery = min(1.0, concept.mastery_level + 0.15)
        else:
            # Reset to 1 day if forgotten
            next_interval = 1
            new_mastery = max(0.2, concept.mastery_level - 0.20)

        next_due = (datetime.now(timezone.utc) + timedelta(days=next_interval)).isoformat()
        await self.db.update_concept_mastery(
            concept_id=concept.id,
            mastery_level=round(new_mastery, 2),
            review_interval_days=next_interval,
            next_review_due=next_due,
        )

        concept.mastery_level = round(new_mastery, 2)
        concept.review_interval_days = next_interval
        concept.next_review_due = next_due
        logger.info(f"Recorded Review for '{concept.name}': Mastery {int(new_mastery*100)}%, Next in {next_interval}d")
        return concept
