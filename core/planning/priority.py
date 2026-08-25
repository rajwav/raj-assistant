"""Priority Scoring Engine for Executive Daily Planning."""

import logging
from typing import Any, Dict, List, Optional
from ..goals.models import GoalHorizon, StrategicGoal
from .models import PriorityItem, TaskPriorityRank

logger = logging.getLogger("raj.planning.priority")


class PriorityScorer:
    """Computes multidimensional executive priority scores."""

    def score_task(
        self,
        title: str,
        goal_alignment: float = 0.8,
        deadline_urgency: float = 0.7,
        knowledge_importance: float = 0.7,
        has_blocker_resolution: bool = False,
    ) -> float:
        """
        Compute formula:
        Priority = Goal Alignment (40%) + Deadline Urgency (25%) + Knowledge Importance (20%) + Blocker Resolution (15%)
        """
        blocker_factor = 1.0 if has_blocker_resolution else 0.8
        score = (
            (goal_alignment * 0.40)
            + (deadline_urgency * 0.25)
            + (knowledge_importance * 0.20)
            + (blocker_factor * 0.15)
        )
        return min(1.0, round(score, 2))

    def rank_items(self, items: List[PriorityItem]) -> List[PriorityItem]:
        """Sort items descending by priority score and assign P1, P2, P3 ranks."""
        sorted_items = sorted(items, key=lambda x: x.priority_score, reverse=True)
        for i, it in enumerate(sorted_items):
            if i == 0:
                it.rank = TaskPriorityRank.P1_CRITICAL
            elif i == 1:
                it.rank = TaskPriorityRank.P2_IMPORTANT
            else:
                it.rank = TaskPriorityRank.P3_HABITUAL
        return sorted_items
