"""Evening Reflection Engine recording daily outcomes, consistency score, and lessons learned."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from ..memory.lifecycle import MemoryLifecycleManager
from ..memory.models import MemoryCategory, StorageType
from .models import DailyReflection

logger = logging.getLogger("raj.planning.reflection")


class EveningReflectionEngine:
    """Evaluates daily execution consistency, captures retrospectives, and syncs memory."""

    def __init__(self, db: DatabaseManager, memory_mgr: Optional[MemoryLifecycleManager] = None):
        self.db = db
        self.memory_mgr = memory_mgr or MemoryLifecycleManager(db)

    async def record_reflection(
        self,
        completed_tasks: List[str],
        failed_tasks: Optional[List[str]] = None,
        lessons_learned: Optional[List[str]] = None,
        blockers: Optional[List[str]] = None,
        notes: str = "",
        target_date: Optional[str] = None,
    ) -> DailyReflection:
        """Calculate consistency, persist reflection, and record lessons to long-term memory."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        failed_tasks = failed_tasks or []
        lessons_learned = lessons_learned or []
        blockers = blockers or []

        # 1. Compute Consistency Score
        total_tasks = len(completed_tasks) + len(failed_tasks)
        consistency = (len(completed_tasks) / max(1, total_tasks)) if total_tasks > 0 else 1.0
        consistency = round(consistency, 2)

        # 2. Find matching daily plan if any
        plan = await self.db.get_daily_plan(date_str)
        plan_id = plan["id"] if plan else None

        reflection = DailyReflection(
            date_str=date_str,
            plan_id=plan_id,
            completed_tasks=completed_tasks,
            failed_or_deferred_tasks=failed_tasks,
            lessons_learned=lessons_learned,
            blockers=blockers,
            consistency_score=consistency,
            reflection_notes=notes,
        )

        # 3. Store to SQLite database
        await self.db.create_daily_reflection(
            reflection_id=reflection.id,
            date_str=reflection.date_str,
            plan_id=reflection.plan_id,
            completed_tasks=reflection.completed_tasks,
            failed_tasks=reflection.failed_or_deferred_tasks,
            lessons_learned=reflection.lessons_learned,
            blockers=reflection.blockers,
            consistency_score=reflection.consistency_score,
            notes=reflection.reflection_notes,
        )

        # 4. Sync lessons and reflections to semantic memory
        if lessons_learned:
            mem_content = f"Daily Retrospective [{date_str}] Lessons: {'; '.join(lessons_learned)}. Consistency: {int(consistency*100)}%."
            await self.memory_mgr.create_memory(
                content=mem_content,
                category=MemoryCategory.KNOWLEDGE,
                storage_type=StorageType.PERMANENT,
                source_type="daily_reflection",
                is_explicit=True,
            )

        logger.info(f"Recorded Daily Reflection for {date_str} (Consistency: {int(consistency*100)}%)")
        return reflection
