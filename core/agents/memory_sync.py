"""Memory Sync persisting agent findings and trajectories to long-term memory."""

import logging
from typing import Any, Optional
from ..memory.database import DatabaseManager
from ..memory.lifecycle import MemoryLifecycleManager
from ..memory.models import MemoryCategory, StorageType
from .models import AuditReport, LearningPathResult, ResearchResult

logger = logging.getLogger("raj.agents.memory_sync")


class AgentMemorySync:
    """Synchronizes subagent outcomes with SQLite semantic memory."""

    def __init__(self, db: DatabaseManager, memory_mgr: Optional[MemoryLifecycleManager] = None):
        self.db = db
        self.memory_mgr = memory_mgr or MemoryLifecycleManager(db)

    async def sync_result(self, agent_name: str, task: str, result: Any) -> None:
        """Persist structured agent output into long-term memory."""
        try:
            if isinstance(result, ResearchResult):
                content = f"Research Synthesis [{result.topic}]: {result.summary[:200]}... Key: {'; '.join(result.key_insights[:2])}"
                await self.memory_mgr.create_memory(
                    content=content,
                    category=MemoryCategory.KNOWLEDGE,
                    storage_type=StorageType.PERMANENT,
                    source_type="research_agent",
                    is_explicit=True,
                )
            elif isinstance(result, LearningPathResult):
                content = f"Learning Path [{result.goal}]: {result.estimated_weeks} weeks. Milestones: {'; '.join(result.key_milestones[:2])}"
                await self.memory_mgr.create_memory(
                    content=content,
                    category=MemoryCategory.GOAL,
                    storage_type=StorageType.PERMANENT,
                    source_type="learning_coach",
                    is_explicit=True,
                )
            elif isinstance(result, AuditReport):
                content = f"System Audit: Health Score {int(result.overall_score*100)}%. DB: {result.database_status}."
                await self.memory_mgr.create_memory(
                    content=content,
                    category=MemoryCategory.PROJECT,
                    storage_type=StorageType.PERMANENT,
                    source_type="system_auditor",
                    is_explicit=True,
                )
        except Exception as e:
            logger.warning(f"Failed to sync agent memory for {agent_name}: {e}")
