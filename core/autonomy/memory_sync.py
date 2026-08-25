"""Memory synchronization for Autonomous Events and Scheduled Job Outcomes."""

import logging
from typing import Any, Optional
from ..memory.database import DatabaseManager
from ..memory.lifecycle import MemoryLifecycleManager
from ..memory.models import MemoryCategory, StorageType
from .events import AutonomyEvent, EventType

logger = logging.getLogger("raj.autonomy.memory_sync")


class AutonomyMemorySync:
    """Synchronizes critical autonomous events and job outcomes with memory."""

    def __init__(self, db: DatabaseManager, memory_mgr: Optional[MemoryLifecycleManager] = None):
        self.db = db
        self.memory_mgr = memory_mgr or MemoryLifecycleManager(db)

    async def sync_event(self, event: AutonomyEvent) -> None:
        """Persist high priority autonomy events into semantic memory."""
        try:
            if event.event_type == EventType.SYSTEM_HEALTH_WARNING:
                content = f"Autonomy Event [Health Warning]: Score {event.payload.get('score')}. Issues: {'; '.join(event.payload.get('issues', []))}"
                await self.memory_mgr.create_memory(
                    content=content,
                    category=MemoryCategory.PROJECT,
                    storage_type=StorageType.PERMANENT,
                    source_type="autonomy_event",
                    is_explicit=False,
                )
            elif event.event_type == EventType.MORNING_BRIEFING_TRIGGERED:
                content = f"Autonomous Briefing [{event.payload.get('date')}]: Priorities: {'; '.join(event.payload.get('top_priorities', []))}"
                await self.memory_mgr.create_memory(
                    content=content,
                    category=MemoryCategory.GOAL,
                    storage_type=StorageType.TEMPORARY,
                    source_type="autonomy_briefing",
                    is_explicit=False,
                )
        except Exception as e:
            logger.warning(f"Failed to sync autonomy event memory: {e}")
