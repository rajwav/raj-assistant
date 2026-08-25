"""Wisdom Memory Sync integrating crystallized heuristics with Semantic Memory and Knowledge Graph."""

from datetime import datetime, timezone
import logging
import uuid
from typing import Any, Dict, List, Optional
from ..knowledge.graph import KnowledgeGraph
from ..memory.database import DatabaseManager
from ..memory.models import MemoryCategory, StorageType
from .models import (
    Decision,
    DecisionQualityEvaluation,
    RetrospectiveReport,
    WisdomItem,
    WisdomSourceType,
)

logger = logging.getLogger("raj.life.wisdom_memory")


class WisdomMemorySync:
    """Crystallizes and stores high-leverage principles, heuristics, and retrospective wisdom."""

    def __init__(self, db: DatabaseManager, kg: Optional[KnowledgeGraph] = None):
        self.db = db
        self.kg = kg or KnowledgeGraph(db)

    async def record_wisdom(
        self,
        principle: str,
        context: str = "",
        source_type: WisdomSourceType = WisdomSourceType.DECISION_REVIEW,
        applicability: Optional[List[str]] = None,
        strength_score: float = 0.85,
    ) -> WisdomItem:
        """Store crystallized wisdom in SQLite wisdom table, semantic memory, and Knowledge Graph."""
        item = WisdomItem(
            principle=principle.strip(),
            context=context,
            source_type=source_type,
            applicability_domains=applicability or ["GENERAL"],
            strength_score=strength_score,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        # 1. Store in SQLite wisdom_principles table
        await self.db.create_wisdom_principle(
            wisdom_id=item.id,
            principle=item.principle,
            context=item.context,
            source_type=item.source_type.value,
            applicability=item.applicability_domains,
            strength_score=item.strength_score,
        )

        # 2. Ingest into Permanent Semantic Memory
        mem_id = f"mem_wis_{uuid.uuid4().hex[:8]}"
        content = f"Crystallized Life Wisdom: [{item.principle}] Context: {item.context} Domains: {', '.join(item.applicability_domains)}"
        try:
            await self.db.add_semantic_memory(
                memory_id=mem_id,
                category=MemoryCategory.IDENTITY.value,
                content=content,
                storage_type=StorageType.PERMANENT.value,
                importance=item.strength_score,
                source_type="wisdom_memory_sync",
                is_explicit=True,
            )
        except Exception as e:
            logger.warning(f"Failed to record wisdom in semantic memory: {e}")

        # 3. Ingest into Knowledge Graph
        try:
            concept_name = item.principle[:40].strip()
            await self.kg.add_concept(
                name=concept_name,
                summary=f"Principle: {item.principle} (Source: {item.source_type.value})",
            )
        except Exception as e:
            logger.debug(f"KG wisdom link note: {e}")

        logger.info(f"Recorded Wisdom [{item.source_type.value}]: '{item.principle}' ({item.id}).")
        return item

    async def sync_decision_review_wisdom(
        self,
        decision: Decision,
        evaluation: DecisionQualityEvaluation,
    ) -> List[WisdomItem]:
        """Extract and persist wisdom items from decision retrospective lessons."""
        items: List[WisdomItem] = []
        for lesson in evaluation.lessons:
            item = await self.record_wisdom(
                principle=lesson,
                context=f"Derived from review of decision '{decision.title}' (Verdict: {evaluation.verdict.value}, Quality: {evaluation.composite_quality_score}%).",
                source_type=WisdomSourceType.DECISION_REVIEW,
                applicability=decision.tags or ["STRATEGY"],
                strength_score=round(evaluation.composite_quality_score / 100.0, 2),
            )
            items.append(item)
        return items

    async def sync_retrospective_wisdom(self, report: RetrospectiveReport) -> List[WisdomItem]:
        """Extract and persist wisdom items from longitudinal retrospective report."""
        items: List[WisdomItem] = []
        for p in report.key_wisdom_principles:
            item = await self.record_wisdom(
                principle=p,
                context=f"Synthesized during {report.horizon.value} Retrospective ({report.start_date} to {report.end_date}).",
                source_type=WisdomSourceType.RETROSPECTIVE,
                applicability=["EXECUTIVE_PLANNING", "DISCIPLINE"],
                strength_score=0.90,
            )
            items.append(item)
        return items

    async def list_wisdom(self, limit: int = 50) -> List[WisdomItem]:
        """Fetch all crystallized wisdom principles from SQLite."""
        raw_list = await self.db.list_wisdom_principles(limit=limit)
        items: List[WisdomItem] = []
        for r in raw_list:
            items.append(
                WisdomItem(
                    id=r["id"],
                    principle=r["principle"],
                    context=r.get("context", ""),
                    source_type=WisdomSourceType(r.get("source_type", "DECISION_REVIEW")),
                    applicability_domains=r.get("applicability", []),
                    strength_score=r.get("strength_score", 0.85),
                    created_at=r.get("created_at"),
                )
            )
        return items
