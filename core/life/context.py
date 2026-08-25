"""LifeContext Engine aggregating sleep, tasks, calendar, habits, context, and goals."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from ..autonomy.events import AutonomyEvent, EventPriority, EventType
from ..memory.database import DatabaseManager
from .models import (
    CalendarEvent,
    DailyContext,
    DailyLifeSnapshot,
    Habit,
    LifeTask,
    TaskStatus,
)

logger = logging.getLogger("raj.life.context")


class LifeContextEngine:
    """Aggregates and synthesizes multi-dimensional personal life context."""

    def __init__(self, db: DatabaseManager, event_bus: Optional[Any] = None):
        self.db = db
        self.event_bus = event_bus

    async def get_daily_snapshot(self, target_date: Optional[str] = None) -> DailyLifeSnapshot:
        """Assemble complete daily snapshot across all life domains."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # 1. Fetch Daily Context (Sleep, Energy, Mood, Focus)
        ctx_dict = await self.db.get_daily_context(date_str)
        daily_context = DailyContext(**ctx_dict) if ctx_dict else None

        # 2. Fetch Tasks (Pending and Completed)
        all_tasks_dicts = await self.db.list_life_tasks(limit=100)
        tasks_pending: List[LifeTask] = []
        tasks_completed: List[LifeTask] = []
        total_estimated_task_mins = 0

        for t in all_tasks_dicts:
            task = LifeTask(**t)
            if task.status in (TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.DEFERRED):
                tasks_pending.append(task)
                total_estimated_task_mins += task.estimated_minutes
            elif task.status == TaskStatus.COMPLETED:
                # Include completed tasks (or tasks completed today / target date)
                tasks_completed.append(task)

        # 3. Fetch Calendar Events for Today
        day_start = f"{date_str} 00:00:00"
        day_end = f"{date_str} 23:59:59"
        events_dicts = await self.db.list_calendar_events(start_date=day_start, end_date=day_end, limit=50)
        calendar_events = [CalendarEvent(**e) for e in events_dicts]

        # Calculate scheduled meeting minutes
        total_scheduled_mins = 0
        for ev in calendar_events:
            try:
                # Try parsing format YYYY-MM-DD HH:MM:SS or ISO
                s_fmt = "%Y-%m-%d %H:%M:%S" if " " in ev.start_time else "%Y-%m-%dT%H:%M:%S"
                e_fmt = "%Y-%m-%d %H:%M:%S" if " " in ev.end_time else "%Y-%m-%dT%H:%M:%S"
                s_dt = datetime.strptime(ev.start_time[:19], s_fmt)
                e_dt = datetime.strptime(ev.end_time[:19], e_fmt)
                diff = int((e_dt - s_dt).total_seconds() / 60)
                if diff > 0:
                    total_scheduled_mins += diff
            except Exception:
                total_scheduled_mins += 30  # Default fallback 30 mins

        # 4. Fetch Active Habits
        habits_dicts = await self.db.list_habits(active_only=True)
        active_habits = [Habit(**h) for h in habits_dicts]

        # 5. Fetch Strategic Goals
        all_goals = await self.db.list_strategic_goals()
        strategic_goals = all_goals[:10]

        snapshot = DailyLifeSnapshot(
            date=date_str,
            daily_context=daily_context,
            tasks_pending=tasks_pending,
            tasks_completed=tasks_completed,
            calendar_events=calendar_events,
            active_habits=active_habits,
            strategic_goals=strategic_goals,
            total_scheduled_minutes=total_scheduled_mins,
            total_estimated_task_minutes=total_estimated_task_mins,
        )

        # Emit event if event bus available
        if self.event_bus:
            try:
                evt = AutonomyEvent(
                    event_type=EventType.LIFE_CONTEXT_UPDATED,
                    payload={
                        "date": date_str,
                        "pending_tasks_count": len(tasks_pending),
                        "scheduled_minutes": total_scheduled_mins,
                        "habits_count": len(active_habits),
                    },
                    source="life_context_engine",
                    priority=EventPriority.NORMAL,
                )
                await self.event_bus.publish(evt)
            except Exception as e:
                logger.debug(f"Event publish note: {e}")

        return snapshot
