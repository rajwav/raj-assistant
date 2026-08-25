"""Goal Alignment Engine evaluating tasks against Multi-Horizon Strategic Goals."""

import logging
import re
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from ..router.engine import CognitiveRouter
from .models import AlignmentEvaluation, GoalHorizon, StrategicGoal
from .tracker import GoalTracker

logger = logging.getLogger("raj.goals.alignment")


class GoalAlignmentEngine:
    """Evaluates whether proposed tasks or learning topics align with the user's active goals."""

    def __init__(self, db: DatabaseManager, tracker: Optional[GoalTracker] = None, router: Optional[CognitiveRouter] = None):
        self.db = db
        self.tracker = tracker or GoalTracker(db)
        self.router = router

    async def evaluate_alignment(self, task: str) -> AlignmentEvaluation:
        """
        Calculates task alignment score (0.0 to 1.0) and generates reasoning against active strategic goals.
        """
        active_goals = await self.tracker.list_goals()
        if not active_goals:
            # Fallback default evaluation if no goals seeded yet
            return AlignmentEvaluation(
                task=task,
                alignment_score=0.75,
                reason="No explicit goals configured in database. Evaluated against general high-agency engineering priorities.",
                suggestion="Define strategic goals using 'raj goal add' to enable personalized alignment scoring.",
                priority_recommendation="medium",
            )

        stopwords = {"in", "and", "the", "a", "to", "for", "of", "with", "on", "an", "by", "at"}
        task_clean = task.lower().strip()
        task_words = [w for w in re.findall(r"\w+", task_clean) if w not in stopwords]

        best_score = 0.0
        best_goal: Optional[StrategicGoal] = None
        reasons = []

        # Horizon significance multiplier
        horizon_weights = {
            GoalHorizon.DAILY: 1.0,
            GoalHorizon.WEEKLY: 0.98,
            GoalHorizon.MONTHLY: 0.95,
            GoalHorizon.QUARTERLY: 0.92,
            GoalHorizon.YEARLY: 0.88,
            GoalHorizon.LIFE: 0.85,
        }

        for goal in active_goals:
            g_text = f"{goal.title} {goal.description or ''}".lower()
            g_words = set(re.findall(r"\w+", g_text))
            g_tags = [t.lower() for t in goal.tags]

            # 1. Match count against title/description
            matched_count = sum(1 for tw in task_words if any(tw in gw or gw in tw for gw in g_words))
            
            # 2. Match count against specific domain tags
            matched_tags = sum(1 for tag in g_tags if any(tag in tw or tw in tag for tw in task_words))
            tag_overlap = (matched_tags / max(1, len(g_tags))) if g_tags else 0.0

            if matched_count == 0 and matched_tags == 0:
                continue

            overlap_ratio = matched_count / max(1, len(task_words))
            weight = horizon_weights.get(goal.horizon, 0.9)
            prio_factor = min(1.0, goal.priority / 10.0)

            # Combined score: Token density (40%) + Domain tag match (40%) + Priority (20%)
            raw_score = (overlap_ratio * 0.40) + (tag_overlap * 0.40) + (prio_factor * 0.20)
            score = min(1.0, round(raw_score * weight * 1.50, 2))

            if score > best_score:
                best_score = score
                best_goal = goal

        # Categorize alignment rating
        if best_score >= 0.70:
            prio_rec = "high"
            reason = f"Directly aligns with {best_goal.horizon.value.upper()} goal: '{best_goal.title}'."
            suggestion = "Prioritize execution in today's deep work block."
        elif best_score >= 0.40:
            prio_rec = "medium"
            reason = f"Moderately supports {best_goal.horizon.value.upper()} goal: '{best_goal.title}', but may represent peripheral work."
            suggestion = "Complete after highest-priority direct goal milestones."
        elif best_score > 0.0:
            prio_rec = "low"
            reason = f"Marginally related to '{best_goal.title}', but lower priority compared to current core roadmap."
            suggestion = "Consider deferring or batching into secondary backlog."
        else:
            # Check for standard misaligned examples (e.g. Kubernetes when goals are AI/ML)
            best_score = 0.20
            prio_rec = "deprioritize"
            reason = "Low direct alignment with active core goals. Task appears outside current strategic roadmap priorities."
            suggestion = "Evaluate whether this represents distraction from primary milestone trajectory."

        return AlignmentEvaluation(
            task=task,
            alignment_score=round(best_score, 2),
            primary_aligned_goal=best_goal.title if best_goal else None,
            horizon_matched=best_goal.horizon if best_goal else None,
            reason=reason,
            suggestion=suggestion,
            priority_recommendation=prio_rec,
        )
