"""Behavioral Pattern Detection identifying longitudinal tendencies across decisions, tasks, and habits."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .models import (
    BehavioralPattern,
    BehavioralPatternCategory,
    Decision,
    DecisionStatus,
    Habit,
    LifeTask,
    PatternImpact,
    TaskStatus,
)

logger = logging.getLogger("raj.life.patterns")


class BehavioralPatternDetector:
    """Mines longitudinal data across life domains to identify cognitive biases and behavioral patterns."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    async def detect_patterns(self) -> List[BehavioralPattern]:
        """Run pattern detection suite across decisions, tasks, habits, and daily contexts."""
        patterns: List[BehavioralPattern] = []

        # 1. Decision Quality & Calibration Biases
        decisions_raw = await self.db.list_decisions(limit=100)
        decisions = [Decision(**d) for d in decisions_raw]

        # Overconfidence Check
        reviewed = [d for d in decisions if d.status == DecisionStatus.REVIEWED]
        if len(reviewed) >= 2:
            overconfident = [
                d for d in reviewed
                if d.confidence >= 0.85 and (d.quality_score or 0) < 50.0
            ]
            if len(overconfident) >= 1:
                patterns.append(
                    BehavioralPattern(
                        category=BehavioralPatternCategory.DECISION_BIAS,
                        title="Decision Overconfidence Bias",
                        description=f"Identified {len(overconfident)} high-confidence decisions (>=85%) that produced below-expected outcomes upon review.",
                        evidence_count=len(overconfident),
                        confidence=0.88,
                        impact=PatternImpact.NEGATIVE,
                        recommended_interventions=[
                            "Conduct explicit premortem analysis before finalizing high-impact choices.",
                            "Apply confidence calibration down-weighting (-10%) on novel strategic initiatives.",
                        ],
                        discovered_at=datetime.now(timezone.utc).isoformat(),
                    )
                )

            # Single-Option Bias Check
            single_option = [d for d in decisions if len(d.options) <= 1]
            if len(single_option) >= 2:
                patterns.append(
                    BehavioralPattern(
                        category=BehavioralPatternCategory.DECISION_BIAS,
                        title="Single-Option Decision Bias",
                        description=f"{len(single_option)} decisions were recorded without evaluating at least 2 distinct alternatives.",
                        evidence_count=len(single_option),
                        confidence=0.85,
                        impact=PatternImpact.NEGATIVE,
                        recommended_interventions=[
                            "Enforce a mandatory 3-option rule (e.g. Option A, Option B, Null/Status Quo) before deciding.",
                        ],
                        discovered_at=datetime.now(timezone.utc).isoformat(),
                    )
                )

        # 2. Task Procrastination & Priority Inversion
        tasks_raw = await self.db.list_life_tasks(limit=100)
        tasks = [LifeTask(**t) for t in tasks_raw]

        pending_urgent = [
            t for t in tasks
            if t.status == TaskStatus.PENDING and t.priority >= 4 and t.due_date
        ]
        overdue_urgent = []
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        for t in pending_urgent:
            if t.due_date and t.due_date[:10] < today_str:
                overdue_urgent.append(t)

        if len(overdue_urgent) >= 2:
            patterns.append(
                BehavioralPattern(
                    category=BehavioralPatternCategory.TASK_PROCRASTINATION,
                    title="High-Priority Task Deferral",
                    description=f"{len(overdue_urgent)} priority 4/5 tasks are past their target due date.",
                    evidence_count=len(overdue_urgent),
                    confidence=0.90,
                    impact=PatternImpact.NEGATIVE,
                    recommended_interventions=[
                        "Schedule first 90 minutes of tomorrow morning as an uninterrupted focus sprint on the most overdue item.",
                        "Deconstruct overdue tasks into sub-30-minute atomic action steps.",
                    ],
                    discovered_at=datetime.now(timezone.utc).isoformat(),
                )
            )

        # 3. Goal Alignment Discipline
        if len(tasks) >= 5:
            unaligned = [t for t in tasks if not t.parent_goal_id and t.status == TaskStatus.PENDING]
            unaligned_ratio = len(unaligned) / len(tasks)
            if unaligned_ratio >= 0.70:
                patterns.append(
                    BehavioralPattern(
                        category=BehavioralPatternCategory.GOAL_ALIGNMENT,
                        title="Tactical Drift from Strategic Goals",
                        description=f"{int(unaligned_ratio * 100)}% of active life tasks are unlinked from quarterly strategic goals.",
                        evidence_count=len(unaligned),
                        confidence=0.82,
                        impact=PatternImpact.NEUTRAL,
                        recommended_interventions=[
                            "Review pending tasks against quarterly goals and prune low-impact items.",
                        ],
                        discovered_at=datetime.now(timezone.utc).isoformat(),
                    )
                )

        # 4. Habit Momentum Stability
        habits_raw = await self.db.list_habits(active_only=True)
        habits = [Habit(**h) for h in habits_raw]
        high_streaks = [h for h in habits if h.current_streak >= 14]
        if len(high_streaks) >= 2:
            patterns.append(
                BehavioralPattern(
                    category=BehavioralPatternCategory.HABIT_MOMENTUM,
                    title="High Habit Discipline Consolidation",
                    description=f"{len(high_streaks)} active habits have maintained >=14 day continuous streaks.",
                    evidence_count=len(high_streaks),
                    confidence=0.95,
                    impact=PatternImpact.POSITIVE,
                    recommended_interventions=[
                        "Maintain current routine structure. Consider adding a high-leverage learning habit.",
                    ],
                    discovered_at=datetime.now(timezone.utc).isoformat(),
                )
            )

        return patterns
