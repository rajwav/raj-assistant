"""Life Intelligence Data Bootstrap Layer for RAJ OS.

Ensures proper database initialization, daily context baseline seeding,
and life engine integrity verification.
"""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from core.life.models import (
    DailyContext,
    Habit,
    HabitTimeOfDay,
    LifeTask,
    MoodState,
    TaskCategory,
)
from core.memory.database import DatabaseManager

logger = logging.getLogger("raj.life.bootstrap")


class LifeBootstrapper:
    """Handles life subsystem bootstrapping, health validation, and default baseline provisioning."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    async def validate_life_schema(self) -> Dict[str, bool]:
        """Verify that all life intelligence SQLite tables exist and are accessible."""
        required_tables = [
            "life_tasks",
            "daily_context",
            "habits",
            "calendar_events",
            "decisions",
            "wisdom_principles",
        ]
        status: Dict[str, bool] = {}

        for table in required_tables:
            try:
                assert self.db._db is not None
                async with self.db._db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (table,),
                ) as cur:
                    row = await cur.fetchone()
                    status[table] = row is not None
            except Exception as e:
                logger.warning(f"Error checking table '{table}': {e}")
                status[table] = False

        return status

    async def ensure_daily_context(self, target_date: Optional[str] = None) -> DailyContext:
        """Ensure a daily context record exists for today, creating an optimal baseline if missing."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        existing = await self.db.get_daily_context(date_str)
        if existing:
            return DailyContext(**existing)

        # Baseline standard context via upsert_daily_context
        ctx_id = f"ctx_{date_str.replace('-', '')}"
        await self.db.upsert_daily_context(
            context_id=ctx_id,
            date=date_str,
            sleep_hours=7.5,
            energy_rating=8,
            mood=MoodState.FOCUSED.value,
            location="Home Office",
            focus_areas=["Core Architecture", "Executive Planning"],
            notes="Default executive baseline generated on system startup.",
        )
        logger.info(f"Initialized daily context baseline for {date_str}")
        raw = await self.db.get_daily_context(date_str)
        if raw:
            return DailyContext(**raw)
        return DailyContext(date=date_str, sleep_hours=7.5, energy_rating=8, mood=MoodState.FOCUSED)

    async def seed_starter_templates(self) -> Dict[str, Any]:
        """Provision standard life workflow templates (habits and anchor focus tasks) if database is empty."""
        active_habits = await self.db.list_habits(active_only=False)
        tasks = await self.db.list_life_tasks()

        created_habits = 0
        created_tasks = 0

        # Starter habit anchors if zero habits exist
        if not active_habits:
            starter_habits = [
                Habit(
                    id="hab_morning_kickoff",
                    title="Executive Morning Briefing & Planning",
                    description="Review daily cognitive energy, priority queue, and time blocks.",
                    target_time_of_day=HabitTimeOfDay.MORNING,
                    frequency="DAILY",
                ),
                Habit(
                    id="hab_deep_work_sprint",
                    title="High Agency Deep Work Sprint",
                    description="Execute uninterrupted deep work block during peak circadian window.",
                    target_time_of_day=HabitTimeOfDay.MORNING,
                    frequency="DAILY",
                ),
                Habit(
                    id="hab_evening_reflection",
                    title="Evening Reflection & Habit Audit",
                    description="Review completed missions, log habit completions, and calibrate energy.",
                    target_time_of_day=HabitTimeOfDay.EVENING,
                    frequency="DAILY",
                ),
            ]
            for h in starter_habits:
                await self.db.create_habit(
                    habit_id=h.id,
                    title=h.title,
                    description=h.description,
                    target_time_of_day=h.target_time_of_day.value,
                    frequency=h.frequency,
                )
                created_habits += 1

        # Starter baseline focus task if zero tasks exist
        if not tasks:
            starter_task = LifeTask(
                id="task_system_synthesis",
                title="Synthesize Strategic Missions & Key Priorities",
                description="Define quarterly focus goals and break down immediate actionable missions in RAJ OS.",
                category=TaskCategory.CAREER,
                priority=4,
                estimated_minutes=45,
            )
            await self.db.create_life_task(
                task_id=starter_task.id,
                title=starter_task.title,
                description=starter_task.description,
                category=starter_task.category.value,
                priority=starter_task.priority,
                estimated_minutes=starter_task.estimated_minutes,
            )
            created_tasks += 1

        return {
            "created_habits": created_habits,
            "created_tasks": created_tasks,
        }

    async def bootstrap(self) -> Dict[str, Any]:
        """Run full bootstrap sequence: schema check and daily context initialization."""
        schema_status = await self.validate_life_schema()
        ctx = await self.ensure_daily_context()
        return {
            "schema_healthy": all(schema_status.values()),
            "schema_details": schema_status,
            "daily_context_date": ctx.date,
        }
