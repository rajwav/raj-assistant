"""Dynamic Life Task Prioritization and Multi-Dimensional Scoring Engine."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from .models import (
    CircadianPhase,
    EnergyLevel,
    EnergyProfile,
    LifeTask,
    ScoredLifeTask,
    TaskCategory,
)

logger = logging.getLogger("raj.life.priority")


class LifeTaskPriorityScorer:
    """Computes dynamic priority scores combining impact, urgency, goal alignment, and cognitive match."""

    def score_task(
        self,
        task: LifeTask,
        energy_profile: Optional[EnergyProfile] = None,
        target_date: Optional[str] = None,
    ) -> ScoredLifeTask:
        """Calculate multi-dimensional score for a single task."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # 1. Base Priority Score (1-5 -> 20-100)
        base_score = float(task.priority * 20.0)
        breakdown: Dict[str, float] = {"base_priority": base_score}

        # 2. Due Date & Urgency Multiplier
        urgency_factor = 1.0
        if task.due_date:
            try:
                task_due = task.due_date[:10]
                if task_due < date_str:
                    urgency_factor = 1.5  # Overdue
                elif task_due == date_str:
                    urgency_factor = 1.35  # Due today
                else:
                    # Check if due within 3 days
                    d1 = datetime.strptime(date_str, "%Y-%m-%d")
                    d2 = datetime.strptime(task_due, "%Y-%m-%d")
                    days_diff = (d2 - d1).days
                    if 0 < days_diff <= 3:
                        urgency_factor = 1.15
            except Exception:
                urgency_factor = 1.0

        breakdown["urgency_factor"] = urgency_factor
        score_after_urgency = base_score * urgency_factor

        # 3. Strategic Goal Alignment Boost
        goal_boost = 0.0
        if task.parent_goal_id:
            goal_boost = 20.0
        breakdown["goal_alignment_boost"] = goal_boost

        # 4. Cognitive Energy & Circadian Match
        energy_boost = 0.0
        if energy_profile:
            phase = energy_profile.circadian_phase
            score = energy_profile.energy_score

            if task.energy_level == EnergyLevel.HIGH:
                if phase == CircadianPhase.PEAK_MORNING or score >= 75:
                    energy_boost = 15.0  # Prime time for deep work
                elif phase in (CircadianPhase.AFTERNOON_DIP, CircadianPhase.RECOVERY_WINDDOWN) or score < 45:
                    energy_boost = -20.0  # Guard against cognitive overload
            elif task.energy_level == EnergyLevel.LOW:
                if phase in (CircadianPhase.AFTERNOON_DIP, CircadianPhase.RECOVERY_WINDDOWN) or score < 50:
                    energy_boost = 15.0  # Perfect fit for low energy slot

            # Category synergy with energy
            if score >= 70 and task.category in (TaskCategory.CAREER, TaskCategory.LEARNING, TaskCategory.FINANCE):
                energy_boost += 8.0
            elif score < 50 and task.category in (TaskCategory.ADMIN, TaskCategory.ERRAND, TaskCategory.HEALTH):
                energy_boost += 8.0

        breakdown["energy_match_boost"] = energy_boost

        # 5. Composite Final Score
        composite = round(score_after_urgency + goal_boost + energy_boost, 1)
        composite = max(5.0, composite)

        return ScoredLifeTask(
            task=task,
            composite_score=composite,
            priority_rank=1,
            urgency_factor=urgency_factor,
            goal_alignment_boost=goal_boost,
            energy_match_boost=energy_boost,
            scoring_breakdown=breakdown,
        )

    def prioritize_tasks(
        self,
        tasks: List[LifeTask],
        energy_profile: Optional[EnergyProfile] = None,
        target_date: Optional[str] = None,
    ) -> List[ScoredLifeTask]:
        """Score and rank a collection of life tasks in descending priority order."""
        scored = [self.score_task(t, energy_profile, target_date) for t in tasks]
        scored_sorted = sorted(scored, key=lambda st: st.composite_score, reverse=True)

        # Assign rank 1..N
        for idx, item in enumerate(scored_sorted, start=1):
            item.priority_rank = idx

        return scored_sorted
