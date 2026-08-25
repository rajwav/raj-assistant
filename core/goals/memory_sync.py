"""Goal Memory Sync linking strategic goals with SQLite cognitive memory."""

import logging
from typing import Optional
from ..memory.database import DatabaseManager
from ..memory.lifecycle import MemoryLifecycleManager
from ..memory.models import MemoryCategory, StorageType
from .models import StrategicGoal

logger = logging.getLogger("raj.goals.memory_sync")


class GoalMemorySync:
    """Synchronizes strategic goals with the long-term SQLite semantic memory store."""

    def __init__(self, db: DatabaseManager, memory_mgr: Optional[MemoryLifecycleManager] = None):
        self.db = db
        self.memory_mgr = memory_mgr or MemoryLifecycleManager(db)

    async def sync_goal(self, goal: StrategicGoal) -> None:
        """Create or update a permanent memory record for a strategic goal."""
        content = (
            f"Strategic Goal [{goal.horizon.value.upper()}]: '{goal.title}'. "
            f"Priority: {goal.priority}/10. Status: {goal.status.value.upper()}. "
            f"Progress: {int(goal.progress * 100)}%."
        )
        if goal.description:
            content += f" Details: {goal.description}"
        if goal.blockers:
            content += f" Current Blockers: {', '.join(goal.blockers)}"

        try:
            await self.memory_mgr.create_memory(
                content=content,
                category=MemoryCategory.GOAL,
                storage_type=StorageType.PERMANENT,
                source_type="goal_sync",
                is_explicit=True,
            )
            logger.info(f"Synchronized goal memory: '{goal.title}' ({int(goal.progress * 100)}%)")
        except Exception as e:
            logger.warning(f"Failed to sync goal memory: {e}")
