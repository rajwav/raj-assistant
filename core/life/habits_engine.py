"""Habit Formation Engine managing routines, habit stacking, and streak defense."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .memory_sync import LifeMemorySync
from .models import (
    Habit,
    HabitTimeOfDay,
    StreakAnalysis,
    StreakStatus,
)
from .streaks import HabitStreakEvaluator

logger = logging.getLogger("raj.life.habits_engine")


class HabitFormationEngine:
    """Orchestrates habit routines, streak defense, habit stacking cues, and milestone tracking."""

    def __init__(
        self,
        db: DatabaseManager,
        streak_evaluator: Optional[HabitStreakEvaluator] = None,
        memory_sync: Optional[LifeMemorySync] = None,
    ):
        self.db = db
        self.streak_evaluator = streak_evaluator or HabitStreakEvaluator()
        self.memory_sync = memory_sync or LifeMemorySync(db)

    async def get_active_habits(self) -> List[Habit]:
        """Fetch all active habits from SQLite."""
        raw_habits = await self.db.list_habits(active_only=True)
        return [Habit(**h) for h in raw_habits]

    async def get_streak_report(self, target_date: Optional[str] = None) -> List[StreakAnalysis]:
        """Generate comprehensive streak and milestone intelligence for all active habits."""
        habits = await self.get_active_habits()
        return self.streak_evaluator.evaluate_all_habits(habits, target_date=target_date)

    async def get_protection_alerts(self, target_date: Optional[str] = None) -> List[str]:
        """Extract urgent streak protection alerts and milestone approaching notifications."""
        report = await self.get_streak_report(target_date=target_date)
        alerts: List[str] = []
        for item in report:
            if item.status in (StreakStatus.AT_RISK, StreakStatus.MILESTONE_APPROACHING) and item.streak_protection_advice:
                alerts.append(item.streak_protection_advice)
        return alerts

    async def log_habit_completion(self, habit_id: str, target_date: Optional[str] = None) -> bool:
        """Log habit completion, update streak, and sync milestone to permanent memory if unlocked."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        success = await self.db.log_habit_completion(habit_id, date_str)
        if not success:
            return False

        # Check if milestone unlocked
        raw = await self.db.get_habit(habit_id)
        if raw:
            habit = Habit(**raw)
            if habit.current_streak in (7, 14, 21, 30, 50, 66, 100, 365):
                await self.memory_sync.sync_habit_milestone(habit)

        return True

    def suggest_habit_stacking(self, habits: List[Habit]) -> List[Dict[str, str]]:
        """Generate cue-routine-reward habit stacking suggestions grouped by time of day."""
        stacks: List[Dict[str, str]] = []
        by_time: Dict[str, List[Habit]] = {}
        for h in habits:
            tod = h.target_time_of_day.value
            by_time.setdefault(tod, []).append(h)

        for tod, group in by_time.items():
            if len(group) >= 2:
                for i in range(len(group) - 1):
                    anchor = group[i]
                    stacked = group[i + 1]
                    stacks.append({
                        "time_of_day": tod,
                        "stack_rule": f"Immediately after completing '{anchor.title}', execute '{stacked.title}'.",
                        "cue": anchor.title,
                        "routine": stacked.title,
                    })

        return stacks
