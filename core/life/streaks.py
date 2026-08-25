"""Habit Streak Evaluation, Milestone Projection, and Continuity Intelligence."""

from datetime import datetime, timedelta, timezone
import logging
from typing import Any, Dict, List, Optional
from .models import (
    Habit,
    HabitFormationStage,
    StreakAnalysis,
    StreakStatus,
)

logger = logging.getLogger("raj.life.streaks")

MILESTONES = [7, 14, 21, 30, 50, 66, 100, 180, 365]


class HabitStreakEvaluator:
    """Evaluates streak continuity, formation stages, health scores, and milestone proximity."""

    def evaluate_habit(self, habit: Habit, target_date: Optional[str] = None) -> StreakAnalysis:
        """Perform comprehensive streak intelligence analysis for a single habit."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        today_dt = datetime.strptime(date_str, "%Y-%m-%d")
        yesterday_str = (today_dt - timedelta(days=1)).strftime("%Y-%m-%d")

        last_done = habit.last_completed_date
        current_streak = habit.current_streak

        # 1. Determine Streak Status
        if last_done == date_str:
            status = StreakStatus.COMPLETED_TODAY
        elif last_done == yesterday_str:
            status = StreakStatus.ACTIVE_PENDING
        elif not last_done:
            status = StreakStatus.ACTIVE_PENDING if current_streak == 0 else StreakStatus.AT_RISK
        else:
            # Check gap in days
            try:
                last_dt = datetime.strptime(last_done, "%Y-%m-%d")
                gap_days = (today_dt - last_dt).days
                if gap_days == 1:
                    status = StreakStatus.ACTIVE_PENDING
                elif gap_days == 2:
                    status = StreakStatus.AT_RISK
                else:
                    status = StreakStatus.BROKEN
            except Exception:
                status = StreakStatus.AT_RISK

        # 2. Next Milestone Calculation
        next_m = 7
        for m in MILESTONES:
            if current_streak < m:
                next_m = m
                break
        else:
            next_m = current_streak + 50

        days_to_milestone = max(0, next_m - current_streak)

        if status == StreakStatus.ACTIVE_PENDING and days_to_milestone <= 2 and current_streak > 0:
            status = StreakStatus.MILESTONE_APPROACHING

        # 3. Habit Formation Stage
        if current_streak >= 66:
            stage = HabitFormationStage.AUTOMATED
        elif current_streak >= 22:
            stage = HabitFormationStage.STABILIZATION
        else:
            stage = HabitFormationStage.INITIATION

        # 4. Streak Health Score (0 - 100)
        if habit.longest_streak > 0:
            streak_ratio = current_streak / habit.longest_streak
        else:
            streak_ratio = 1.0 if current_streak > 0 else 0.5

        base_health = min(100.0, (streak_ratio * 60.0) + min(40.0, habit.total_completions * 2.0))
        if status in (StreakStatus.AT_RISK, StreakStatus.BROKEN):
            base_health = max(10.0, base_health * 0.5)

        health_score = round(base_health, 1)

        # 5. Streak Protection Advice
        advice = None
        if status == StreakStatus.MILESTONE_APPROACHING:
            advice = f"⚡ Milestone Alert: You are {days_to_milestone} day{'s' if days_to_milestone > 1 else ''} away from the {next_m}-day milestone on '{habit.title}'."
        elif status == StreakStatus.AT_RISK:
            advice = f"⚠️ Streak at Risk: Complete '{habit.title}' today to protect your {current_streak}-day momentum."
        elif status == StreakStatus.ACTIVE_PENDING:
            advice = f"Target '{habit.title}' during your {habit.target_time_of_day.value.lower()} routine."

        return StreakAnalysis(
            habit_id=habit.id,
            habit_title=habit.title,
            current_streak=current_streak,
            longest_streak=habit.longest_streak,
            total_completions=habit.total_completions,
            status=status,
            formation_stage=stage,
            health_score=health_score,
            next_milestone=next_m,
            days_to_next_milestone=days_to_milestone,
            streak_protection_advice=advice,
        )

    def evaluate_all_habits(
        self,
        habits: List[Habit],
        target_date: Optional[str] = None,
    ) -> List[StreakAnalysis]:
        """Evaluate streak health and milestone proximity across all active habits."""
        return [self.evaluate_habit(h, target_date) for h in habits]
