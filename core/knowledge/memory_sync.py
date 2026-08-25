"""Knowledge Memory Sync persisting concepts and skills to long-term memory."""

import logging
from typing import Optional
from ..memory.database import DatabaseManager
from ..memory.lifecycle import MemoryLifecycleManager
from ..memory.models import MemoryCategory, StorageType
from .models import ConceptNode, LearningExtractionResult

logger = logging.getLogger("raj.knowledge.memory_sync")


class KnowledgeMemorySync:
    """Synchronizes concept nodes and learned skills with SQLite semantic memory."""

    def __init__(self, db: DatabaseManager, memory_mgr: Optional[MemoryLifecycleManager] = None):
        self.db = db
        self.memory_mgr = memory_mgr or MemoryLifecycleManager(db)

    async def sync_concept(self, concept: ConceptNode) -> None:
        """Create or update permanent memory record for a concept."""
        content = (
            f"Knowledge Concept [{concept.category.value.upper()}]: '{concept.name}'. "
            f"Summary: {concept.summary}. Mastery: {int(concept.mastery_level * 100)}%."
        )
        if concept.key_takeaways:
            content += f" Takeaways: {', '.join(concept.key_takeaways)}"

        try:
            await self.memory_mgr.create_memory(
                content=content,
                category=MemoryCategory.KNOWLEDGE,
                storage_type=StorageType.PERMANENT,
                source_type="knowledge_sync",
                is_explicit=True,
            )
            logger.info(f"Synchronized knowledge memory for '{concept.name}'")
        except Exception as e:
            logger.warning(f"Failed to sync knowledge memory: {e}")

    async def sync_learning_result(self, result: LearningExtractionResult) -> None:
        """Sync extraction result containing both knowledge concepts and procedural skills."""
        # 1. Knowledge memory
        k_content = (
            f"Learned Topic [{result.category.value.upper()}]: '{result.topic}'. "
            f"Concepts: {', '.join(result.concepts)}. Summary: {result.summary}."
        )
        await self.memory_mgr.create_memory(
            content=k_content,
            category=MemoryCategory.KNOWLEDGE,
            storage_type=StorageType.PERMANENT,
            source_type="learning_sync",
            is_explicit=True,
        )

        # 2. Mastered skills memory if present
        if result.skills_mastered:
            s_content = f"Acquired Technical Skills: {', '.join(result.skills_mastered)} in {result.topic}."
            await self.memory_mgr.create_memory(
                content=s_content,
                category=MemoryCategory.PROCEDURAL,
                storage_type=StorageType.PERMANENT,
                source_type="skill_sync",
                is_explicit=True,
            )
