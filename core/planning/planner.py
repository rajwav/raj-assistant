"""Executive Daily Planner assembling goals, knowledge, and high-impact daily priorities."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from ..goals.tracker import GoalTracker
from ..knowledge.review import SpacedReviewEngine
from ..memory.database import DatabaseManager
from .models import DailyPlan, PriorityItem, TaskPriorityRank
from .priority import PriorityScorer
from .scheduler import DailyScheduleGenerator

logger = logging.getLogger("raj.planning.planner")


class ExecutiveDailyPlanner:
    """Orchestrates daily executive plan generation based on multi-horizon goals and knowledge state."""

    def __init__(
        self,
        db: DatabaseManager,
        goal_tracker: GoalTracker,
        spaced_review: Optional[SpacedReviewEngine] = None,
        scorer: Optional[PriorityScorer] = None,
        scheduler: Optional[DailyScheduleGenerator] = None,
    ):
        self.db = db
        self.goal_tracker = goal_tracker
        self.spaced_review = spaced_review or SpacedReviewEngine(db)
        self.scorer = scorer or PriorityScorer()
        self.scheduler = scheduler or DailyScheduleGenerator()

    async def generate_plan(self, target_date: Optional[str] = None) -> DailyPlan:
        """Generate comprehensive daily plan for today."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # 1. Fetch active goals
        active_goals = await self.goal_tracker.list_goals(status="active")
        in_prog_goals = await self.goal_tracker.list_goals(status="in_progress")
        all_active = active_goals + in_prog_goals

        candidate_items: List[PriorityItem] = []

        # 2. Extract priorities from active goals
        for g in all_active:
            score = self.scorer.score_task(
                title=g.title,
                goal_alignment=0.95 if g.priority >= 8 else 0.75,
                deadline_urgency=0.85 if g.horizon.value in ("daily", "weekly", "monthly") else 0.65,
                knowledge_importance=0.80,
                has_blocker_resolution=len(g.blockers) > 0,
            )
            reason = f"Supports {g.horizon.value.upper()} goal: '{g.title}'"
            candidate_items.append(PriorityItem(
                title=g.title,
                category="goal",
                priority_score=score,
                reason=reason,
                aligned_goal_id=g.id,
                estimated_minutes=120,
            ))

        # Default critical items if fewer goals
        if not candidate_items:
            candidate_items.append(PriorityItem(
                title="Deliver AI/ML Transformer & Foundation Architecture",
                category="goal",
                priority_score=0.95,
                reason="Directly accelerates sovereign AI company vision",
            ))
            candidate_items.append(PriorityItem(
                title="Enhance RAJ OS Memory Intelligence & Context Injection",
                category="project",
                priority_score=0.88,
                reason="Core architectural pillar of autonomous assistant",
            ))

        # Add habitual / health priority
        candidate_items.append(PriorityItem(
            title="Physical Vitality: Gym & Strength Training Block",
            category="health",
            priority_score=0.75,
            reason="Non-negotiable cognitive stamina and mental energy",
        ))

        # 3. Rank items
        ranked_priorities = self.scorer.rank_items(candidate_items)[:3]

        # 4. Deep work schedule blocks
        deep_work_blocks = self.scheduler.generate_blocks(ranked_priorities)

        # 5. Spaced knowledge reviews
        due_reviews = await self.spaced_review.get_due_reviews(limit=5)
        learning_tasks = [f"Review & reinforce: {it.name} ({it.category.value.upper()})" for it in due_reviews]
        if not learning_tasks:
            learning_tasks = [
                "Review: Self-Attention & Multi-Head Projection tensors",
                "Study: Asynchronous Database Connection Pools & WAL concurrency",
            ]

        # 6. Specific project tasks
        project_tasks = [
            "Implement unit tests for Executive Planning layer",
            "Verify SQLite migrations and memory feedback synchronization",
        ]

        # 7. Unaligned distractions to avoid
        avoided_tasks = [
            "Off-roadmap infrastructure distractions (e.g. Kubernetes, Ansible)",
            "Premature UI redesigns before core engine stability",
        ]

        plan = DailyPlan(
            date_str=date_str,
            top_priorities=ranked_priorities,
            deep_work_blocks=deep_work_blocks,
            learning_tasks=learning_tasks,
            project_tasks=project_tasks,
            avoided_tasks=avoided_tasks,
        )

        # Persist to database
        await self.db.create_or_update_daily_plan(
            plan_id=plan.id,
            date_str=plan.date_str,
            top_priorities=[it.model_dump() for it in plan.top_priorities],
            deep_work_blocks=plan.deep_work_blocks,
            learning_tasks=plan.learning_tasks,
            project_tasks=plan.project_tasks,
            avoided_tasks=plan.avoided_tasks,
        )
        logger.info(f"Generated and persisted Daily Plan for {plan.date_str}")
        return plan
