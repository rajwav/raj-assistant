"""Unit tests for Phase 5.3: Executive Planning & Daily Intelligence Layer."""

import pytest
from core.goals import GoalHorizon, GoalTracker
from core.memory.database import DatabaseManager
from core.planning import (
    DailyPlan,
    DailyReflection,
    EveningReflectionEngine,
    ExecutiveBriefingEngine,
    ExecutiveDailyPlanner,
    PriorityItem,
    PriorityScorer,
    TaskPriorityRank,
)


def test_priority_scorer_calculation():
    """Verify multidimensional PriorityScorer formula."""
    scorer = PriorityScorer()

    # High alignment + high urgency task
    score_p1 = scorer.score_task(
        title="Complete Transformer Architecture",
        goal_alignment=0.95,
        deadline_urgency=0.90,
        knowledge_importance=0.85,
        has_blocker_resolution=True,
    )
    assert score_p1 >= 0.90

    # Low alignment task
    score_low = scorer.score_task(
        title="Explore unrelated framework",
        goal_alignment=0.20,
        deadline_urgency=0.30,
        knowledge_importance=0.30,
        has_blocker_resolution=False,
    )
    assert score_low <= 0.40

    # Ranking
    items = [
        PriorityItem(title="Low task", priority_score=score_low),
        PriorityItem(title="P1 task", priority_score=score_p1),
    ]
    ranked = scorer.rank_items(items)
    assert ranked[0].rank == TaskPriorityRank.P1_CRITICAL
    assert ranked[0].title == "P1 task"


@pytest.mark.asyncio
async def test_executive_daily_plan_generation(test_db: DatabaseManager):
    """Verify ExecutiveDailyPlanner generates top priorities, deep work blocks, and avoids distractions."""
    tracker = GoalTracker(test_db)
    await tracker.add_goal(
        title="Deliver Autonomous Intelligence Subsystem",
        horizon=GoalHorizon.MONTHLY,
        priority=10,
    )

    planner = ExecutiveDailyPlanner(db=test_db, goal_tracker=tracker)
    plan = await planner.generate_plan(target_date="2026-08-20")

    assert plan.date_str == "2026-08-20"
    assert len(plan.top_priorities) >= 2
    assert len(plan.deep_work_blocks) >= 2
    assert len(plan.avoided_tasks) >= 1
    assert any("Autonomous Intelligence" in p.title for p in plan.top_priorities)


@pytest.mark.asyncio
async def test_executive_briefing_synthesis(test_db: DatabaseManager):
    """Verify ExecutiveBriefingEngine constructs briefing with greeting, mission, and priorities."""
    tracker = GoalTracker(test_db)
    await tracker.add_goal(
        title="Complete RAJ OS Milestone 5.3",
        horizon=GoalHorizon.DAILY,
        priority=9,
    )

    planner = ExecutiveDailyPlanner(db=test_db, goal_tracker=tracker)
    briefing_engine = ExecutiveBriefingEngine(db=test_db, planner=planner)

    briefing = await briefing_engine.generate_briefing()
    assert briefing.greeting == "Good morning Raj."
    assert len(briefing.top_priorities) >= 1
    assert briefing.consistency_streak >= 1


@pytest.mark.asyncio
async def test_evening_reflection_and_consistency(test_db: DatabaseManager):
    """Verify EveningReflectionEngine computes consistency score and persists lessons."""
    reflection_engine = EveningReflectionEngine(db=test_db)

    ref = await reflection_engine.record_reflection(
        completed_tasks=["Task A", "Task B", "Task C"],
        failed_tasks=["Task D"],
        lessons_learned=["Prioritize deep work in morning"],
        target_date="2026-08-20",
    )

    # Consistency = 3 completed / (3 + 1) = 0.75
    assert ref.consistency_score == 0.75
    assert len(ref.completed_tasks) == 3
    assert len(ref.failed_or_deferred_tasks) == 1

    # Verify retrieval
    stored = await test_db.get_daily_reflection("2026-08-20")
    assert stored is not None
    assert stored["consistency_score"] == 0.75


@pytest.mark.asyncio
async def test_daily_plan_persistence_and_retrieval(test_db: DatabaseManager):
    """Verify SQLite persistence and roundtrip retrieval of DailyPlan."""
    tracker = GoalTracker(test_db)
    planner = ExecutiveDailyPlanner(db=test_db, goal_tracker=tracker)

    plan = await planner.generate_plan(target_date="2026-08-21")
    stored = await test_db.get_daily_plan("2026-08-21")

    assert stored is not None
    assert stored["date_str"] == "2026-08-21"
    assert len(stored["top_priorities"]) == len(plan.top_priorities)
