"""Unit tests for Phase 5.1: Multi-Horizon Goal Intelligence & Alignment Engine."""

import pytest
from core.goals import (
    GoalAlignmentEngine,
    GoalHorizon,
    GoalMemorySync,
    GoalStatus,
    GoalTracker,
    StrategicGoal,
)
from core.memory.database import DatabaseManager


@pytest.mark.asyncio
async def test_goal_creation_and_retrieval(test_db: DatabaseManager):
    """Verify creating and retrieving multi-horizon strategic goals."""
    tracker = GoalTracker(test_db)

    # 1. Add Life Goal
    g_life = await tracker.add_goal(
        title="Build InnoSphere into a Sovereign AI Company",
        horizon=GoalHorizon.LIFE,
        priority=10,
        description="Autonomous personal intelligence platforms.",
        tags=["startup", "innosphere"],
    )
    assert g_life.id.startswith("goal_")
    assert g_life.horizon == GoalHorizon.LIFE
    assert g_life.priority == 10

    # 2. Retrieve by ID
    fetched = await tracker.get_goal(g_life.id)
    assert fetched is not None
    assert fetched.title == "Build InnoSphere into a Sovereign AI Company"
    assert fetched.tags == ["startup", "innosphere"]


@pytest.mark.asyncio
async def test_goal_hierarchy(test_db: DatabaseManager):
    """Verify parent-child hierarchy building from Life down to Daily."""
    tracker = GoalTracker(test_db)

    # 1. Life Goal
    g_life = await tracker.add_goal(
        title="Founder Vision: Autonomous Intelligence",
        horizon=GoalHorizon.LIFE,
        priority=10,
    )

    # 2. Quarterly Goal
    g_qtr = await tracker.add_goal(
        title="Complete Deep Learning & Transformers Mastery",
        horizon=GoalHorizon.QUARTERLY,
        parent_goal_id=g_life.id,
        priority=9,
    )

    # 3. Daily Goal
    g_daily = await tracker.add_goal(
        title="Study Transformer Attention Mechanisms",
        horizon=GoalHorizon.DAILY,
        parent_goal_id=g_qtr.id,
        priority=8,
    )

    # Build Tree
    hierarchy = await tracker.build_hierarchy()
    assert len(hierarchy) >= 1

    # Find root
    root = next(n for n in hierarchy if n.goal.id == g_life.id)
    assert root.goal.horizon == GoalHorizon.LIFE
    assert len(root.children) == 1
    assert root.children[0].goal.id == g_qtr.id
    assert len(root.children[0].children) == 1
    assert root.children[0].children[0].goal.id == g_daily.id


@pytest.mark.asyncio
async def test_goal_progress_tracking(test_db: DatabaseManager):
    """Verify progress calculation, status transition, and parent rollup."""
    tracker = GoalTracker(test_db)

    # 1. Parent Goal
    parent = await tracker.add_goal(
        title="Quarterly Milestone",
        horizon=GoalHorizon.QUARTERLY,
        priority=9,
    )

    # 2. Child 1 & 2
    c1 = await tracker.add_goal(
        title="Sub-module 1",
        horizon=GoalHorizon.MONTHLY,
        parent_goal_id=parent.id,
    )
    c2 = await tracker.add_goal(
        title="Sub-module 2",
        horizon=GoalHorizon.MONTHLY,
        parent_goal_id=parent.id,
    )

    # Update child progress
    await tracker.update_progress(c1.id, progress=1.0)
    await tracker.update_progress(c2.id, progress=0.5)

    # Parent average should be (1.0 + 0.5) / 2 = 0.75
    updated_parent = await tracker.get_goal(parent.id)
    assert updated_parent is not None
    assert updated_parent.progress == 0.75
    assert updated_parent.status == GoalStatus.IN_PROGRESS


@pytest.mark.asyncio
async def test_alignment_scoring(test_db: DatabaseManager):
    """Verify GoalAlignmentEngine computes alignment scores and actionable reasons."""
    tracker = GoalTracker(test_db)

    # Seed AI/ML goal
    await tracker.add_goal(
        title="Master Deep Learning and PyTorch Architecture",
        horizon=GoalHorizon.QUARTERLY,
        priority=9,
        tags=["ai", "pytorch", "transformers"],
    )

    engine = GoalAlignmentEngine(db=test_db, tracker=tracker)

    # 1. Aligned task
    res_aligned = await engine.evaluate_alignment("Implement Transformer Self-Attention in PyTorch")
    assert res_aligned.alignment_score >= 0.70
    assert res_aligned.priority_recommendation == "high"
    assert "PyTorch" in res_aligned.primary_aligned_goal

    # 2. Off-roadmap task
    res_off = await engine.evaluate_alignment("Learn Kubernetes cluster administration")
    assert res_off.alignment_score <= 0.40
    assert res_off.priority_recommendation in ("low", "deprioritize")


@pytest.mark.asyncio
async def test_goal_memory_synchronization(test_db: DatabaseManager):
    """Verify GoalMemorySync creates permanent memory records upon goal changes."""
    tracker = GoalTracker(test_db)
    sync = GoalMemorySync(db=test_db)

    goal = await tracker.add_goal(
        title="Launch RAJ OS Goal Intelligence",
        horizon=GoalHorizon.MONTHLY,
        priority=10,
        description="Core milestone of Phase 5.",
    )

    await sync.sync_goal(goal)

    # Verify memory was stored
    async with test_db._db.execute("SELECT * FROM semantic_memory WHERE source_type = 'goal'") as cur:
        rows = await cur.fetchall()
        assert len(rows) >= 1
        assert "Launch RAJ OS Goal Intelligence" in rows[0]["content"]
