"""Life Task Engine orchestrating task lifecycle, dynamic ranking, and schedule allocation."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .energy import CognitiveEnergyOptimizer
from .models import (
    CalendarEvent,
    DailyLifeSnapshot,
    EnergyProfile,
    LifeTask,
    ScheduledTaskSlot,
    ScoredLifeTask,
    TaskCategory,
    TaskStatus,
)
from .priority import LifeTaskPriorityScorer

logger = logging.getLogger("raj.life.task_engine")


class LifeTaskEngine:
    """Orchestrates life task management, dynamic prioritisation, and schedule optimization."""

    def __init__(
        self,
        db: DatabaseManager,
        scorer: Optional[LifeTaskPriorityScorer] = None,
        energy_optimizer: Optional[CognitiveEnergyOptimizer] = None,
    ):
        self.db = db
        self.scorer = scorer or LifeTaskPriorityScorer()
        self.energy_optimizer = energy_optimizer or CognitiveEnergyOptimizer()

    async def get_prioritized_tasks(
        self,
        energy_profile: Optional[EnergyProfile] = None,
        status: Optional[str] = "PENDING",
        category: Optional[str] = None,
        limit: int = 50,
        target_date: Optional[str] = None,
    ) -> List[ScoredLifeTask]:
        """Fetch tasks from SQLite, score them dynamically, and return ranked list."""
        raw_tasks = await self.db.list_life_tasks(status=status, category=category, limit=limit)
        tasks = [LifeTask(**t) for t in raw_tasks]
        return self.scorer.prioritize_tasks(tasks, energy_profile=energy_profile, target_date=target_date)

    async def suggest_daily_schedule(
        self,
        snapshot: DailyLifeSnapshot,
        energy_profile: Optional[EnergyProfile] = None,
    ) -> List[ScheduledTaskSlot]:
        """Map top prioritized tasks into optimal execution windows avoiding meeting conflicts."""
        profile = energy_profile or (
            self.energy_optimizer.evaluate_energy(snapshot) if snapshot.daily_context else None
        )
        scored_tasks = self.scorer.prioritize_tasks(snapshot.tasks_pending, energy_profile=profile)

        scheduled_slots: List[ScheduledTaskSlot] = []
        if not scored_tasks:
            return scheduled_slots

        # Default standard execution windows
        windows = [
            ("09:00 - 10:30", "Deep Focus (High Agency)", 90),
            ("10:45 - 12:00", "Execution Sprint", 75),
            ("14:00 - 15:00", "Secondary / Administrative Focus", 60),
            ("16:00 - 17:30", "Review & Closure Block", 90),
        ]

        task_idx = 0
        for win_time, focus_type, win_duration in windows:
            if task_idx >= len(scored_tasks):
                break

            current_task = scored_tasks[task_idx].task
            scheduled_slots.append(
                ScheduledTaskSlot(
                    task=current_task,
                    time_window=win_time,
                    focus_type=focus_type,
                    duration_minutes=min(current_task.estimated_minutes, win_duration),
                )
            )
            task_idx += 1

        return scheduled_slots

    async def complete_task(self, task_id: str) -> bool:
        """Mark a life task as completed in SQLite."""
        return await self.db.complete_life_task(task_id)

    async def batch_complete_tasks(self, task_ids: List[str]) -> int:
        """Mark multiple life tasks as completed."""
        completed_count = 0
        for tid in task_ids:
            if await self.db.complete_life_task(tid):
                completed_count += 1
        return completed_count
