"""Longitudinal Retrospective Engine synthesizing weekly and monthly reviews."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .models import (
    BehavioralPattern,
    Decision,
    DecisionStatus,
    Habit,
    LifeTask,
    RetrospectiveHorizon,
    RetrospectiveReport,
    TaskStatus,
)
from .patterns import BehavioralPatternDetector

logger = logging.getLogger("raj.life.retrospective")


class RetrospectiveEngine:
    """Generates longitudinal retrospective reports across decisions, execution, habits, and wisdom."""

    def __init__(self, db: DatabaseManager, pattern_detector: Optional[BehavioralPatternDetector] = None):
        self.db = db
        self.pattern_detector = pattern_detector or BehavioralPatternDetector(db)

    async def generate_retrospective(
        self,
        horizon: RetrospectiveHorizon = RetrospectiveHorizon.WEEKLY,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> RetrospectiveReport:
        """Synthesize longitudinal performance, decision quality, and strategic adjustments."""
        now_dt = datetime.now(timezone.utc)
        today_str = end_date or now_dt.strftime("%Y-%m-%d")
        from datetime import timedelta
        days_back = 7 if horizon == RetrospectiveHorizon.WEEKLY else (30 if horizon == RetrospectiveHorizon.MONTHLY else 90)
        start_str = start_date or (now_dt - timedelta(days=days_back)).strftime("%Y-%m-%d")

        # 1. Decision Quality Aggregation
        decisions_raw = await self.db.list_decisions(limit=100)
        decisions = [Decision(**d) for d in decisions_raw]

        total_decisions = len(decisions)
        reviewed_decisions = [d for d in decisions if d.status == DecisionStatus.REVIEWED]
        quality_scores = [d.quality_score for d in reviewed_decisions if d.quality_score is not None]
        avg_quality = round(sum(quality_scores) / len(quality_scores), 1) if quality_scores else 0.0

        # 2. Task Completion Metrics
        tasks_raw = await self.db.list_life_tasks(limit=100)
        tasks = [LifeTask(**t) for t in tasks_raw]
        completed_tasks = [t for t in tasks if t.status == TaskStatus.COMPLETED]
        total_tasks = len(tasks)
        task_completion_rate = round(len(completed_tasks) / max(1, total_tasks), 2)

        # 3. Habit Consistency Metrics
        habits_raw = await self.db.list_habits(active_only=True)
        habits = [Habit(**h) for h in habits_raw]
        active_streaks = [h.current_streak for h in habits]
        avg_streak = (sum(active_streaks) / len(active_streaks)) if active_streaks else 0.0
        habit_consistency_rate = round(min(1.0, avg_streak / 14.0), 2)

        # 4. Behavioral Pattern Detection
        patterns = await self.pattern_detector.detect_patterns()

        # 5. Extract Wisdom Principles
        wisdom: List[str] = []
        for d in reviewed_decisions:
            if d.lessons:
                wisdom.extend(d.lessons)
        if not wisdom:
            wisdom.append("Consistent disciplined execution compounds into significant leverage.")

        # 6. Formulate Strategic Adjustments
        adjustments: List[str] = []
        if task_completion_rate < 0.60:
            adjustments.append("Reduce daily planned task scope by 25% to raise completion velocity.")
        if avg_quality < 70.0 and reviewed_decisions:
            adjustments.append("Institute structured 3-option evaluations before finalizing critical choices.")
        if not adjustments:
            adjustments.append("Maintain existing high-agency rhythm and protect focus blocks.")

        report = RetrospectiveReport(
            horizon=horizon,
            start_date=start_str,
            end_date=today_str,
            decisions_count=total_decisions,
            reviewed_decisions_count=len(reviewed_decisions),
            average_decision_quality=avg_quality,
            tasks_completed_count=len(completed_tasks),
            task_completion_rate=task_completion_rate,
            habit_consistency_rate=habit_consistency_rate,
            dominant_patterns=patterns,
            key_wisdom_principles=wisdom[:5],
            strategic_adjustments=adjustments,
            created_at=now_dt.isoformat(),
        )

        logger.info(
            f"Generated {horizon.value} Retrospective ({start_str} to {today_str}) "
            f"Avg Decision Quality: {avg_quality}%, Task Rate: {int(task_completion_rate * 100)}%."
        )
        return report
