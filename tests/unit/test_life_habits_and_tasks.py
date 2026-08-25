"""Unit tests for RAJ OS Phase 6.3.3: Habit Formation Engine, Streak Evaluator & Life Task Prioritizer."""

import pytest
from core.knowledge.graph import KnowledgeGraph
from core.life.energy import CognitiveEnergyOptimizer
from core.life.execution_memory import ExecutionPatternLearner
from core.life.habits_engine import HabitFormationEngine
from core.life.models import (
    CircadianPhase,
    DailyContext,
    DailyLifeSnapshot,
    EnergyLevel,
    EnergyProfile,
    Habit,
    HabitFormationStage,
    HabitFrequency,
    HabitTimeOfDay,
    LifeTask,
    MoodState,
    ProductivityInsight,
    ScoredLifeTask,
    StreakStatus,
    TaskCategory,
    TaskStatus,
)
from core.life.priority import LifeTaskPriorityScorer
from core.life.streaks import HabitStreakEvaluator
from core.life.task_engine import LifeTaskEngine
from core.memory.database import DatabaseManager


# =====================================================================
# 1. Life Task Dynamic Prioritizer Tests
# =====================================================================


def test_life_task_priority_scorer_energy_and_goal_match():
    """Verify task priority scorer boosts high-energy tasks in peak morning and goal links."""
    scorer = LifeTaskPriorityScorer()

    high_task = LifeTask(
        title="Write OS Kernel Memory Manager",
        category=TaskCategory.CAREER,
        priority=5,
        energy_level=EnergyLevel.HIGH,
        due_date="2026-08-20",
        parent_goal_id="goal_q3_kernel",
    )

    energy_peak = EnergyProfile(
        date="2026-08-20",
        energy_score=90.0,
        circadian_phase=CircadianPhase.PEAK_MORNING,
    )

    scored: ScoredLifeTask = scorer.score_task(high_task, energy_profile=energy_peak, target_date="2026-08-20")

    # Base (100) * Due Today (1.35) = 135 + Goal (20) + Energy (15+8) = 178
    assert scored.composite_score >= 170.0
    assert scored.urgency_factor == 1.35
    assert scored.goal_alignment_boost == 20.0
    assert scored.energy_match_boost > 0


def test_life_task_priority_scorer_low_energy_afternoon_match():
    """Verify low-energy administrative tasks get boosted during afternoon dip."""
    scorer = LifeTaskPriorityScorer()

    admin_task = LifeTask(
        title="Clean Downloads & Organize Files",
        category=TaskCategory.ADMIN,
        priority=2,
        energy_level=EnergyLevel.LOW,
    )

    energy_dip = EnergyProfile(
        date="2026-08-20",
        energy_score=40.0,
        circadian_phase=CircadianPhase.AFTERNOON_DIP,
    )

    scored: ScoredLifeTask = scorer.score_task(admin_task, energy_profile=energy_dip, target_date="2026-08-20")

    # Base (40) + Energy Boost (15+8)
    assert scored.energy_match_boost >= 20.0
    assert scored.composite_score > 60.0


# =====================================================================
# 2. Life Task Engine Tests
# =====================================================================


@pytest.mark.asyncio
async def test_life_task_engine_prioritized_list_and_schedule(test_db: DatabaseManager):
    """Verify LifeTaskEngine queries DB, ranks tasks, and generates daily execution schedule."""
    await test_db.create_life_task(
        task_id="ltask_te1",
        title="Kernel Memory Architecture",
        category="CAREER",
        priority=5,
        energy_level="HIGH",
        estimated_minutes=90,
    )
    await test_db.create_life_task(
        task_id="ltask_te2",
        title="Quick Status Update",
        category="ADMIN",
        priority=2,
        energy_level="LOW",
        estimated_minutes=30,
    )

    engine = LifeTaskEngine(db=test_db)
    ranked = await engine.get_prioritized_tasks()

    assert len(ranked) >= 2
    assert ranked[0].task.id == "ltask_te1"
    assert ranked[0].priority_rank == 1

    # Suggest Schedule
    snapshot = DailyLifeSnapshot(
        date="2026-08-20",
        tasks_pending=[r.task for r in ranked],
    )
    schedule = await engine.suggest_daily_schedule(snapshot)
    assert len(schedule) >= 2
    assert schedule[0].task.id == "ltask_te1"
    assert "09:00" in schedule[0].time_window

    # Batch Complete
    completed = await engine.batch_complete_tasks(["ltask_te1", "ltask_te2"])
    assert completed == 2


# =====================================================================
# 3. Habit Streak Evaluator Tests
# =====================================================================


def test_habit_streak_evaluator_milestone_and_stages():
    """Verify streak evaluator detects approaching milestones, stages, and health scores."""
    evaluator = HabitStreakEvaluator()

    # 1. 6-day streak approaching 7-day milestone
    habit_6d = Habit(
        title="Daily Meditation",
        current_streak=6,
        longest_streak=6,
        total_completions=6,
        last_completed_date="2026-08-19",
    )
    analysis_6d = evaluator.evaluate_habit(habit_6d, target_date="2026-08-20")

    assert analysis_6d.status == StreakStatus.MILESTONE_APPROACHING
    assert analysis_6d.next_milestone == 7
    assert analysis_6d.days_to_next_milestone == 1
    assert analysis_6d.formation_stage == HabitFormationStage.INITIATION
    assert "Milestone Alert" in (analysis_6d.streak_protection_advice or "")

    # 2. 30-day streak in Stabilization stage
    habit_30d = Habit(
        title="Morning Architecture Review",
        current_streak=30,
        longest_streak=30,
        total_completions=30,
        last_completed_date="2026-08-20",
    )
    analysis_30d = evaluator.evaluate_habit(habit_30d, target_date="2026-08-20")

    assert analysis_30d.status == StreakStatus.COMPLETED_TODAY
    assert analysis_30d.formation_stage == HabitFormationStage.STABILIZATION
    assert analysis_30d.health_score >= 90.0

    # 3. 70-day streak in Automated stage
    habit_70d = Habit(
        title="Zero-Distraction Deep Coding",
        current_streak=70,
        longest_streak=70,
        total_completions=70,
        last_completed_date="2026-08-20",
    )
    analysis_70d = evaluator.evaluate_habit(habit_70d, target_date="2026-08-20")
    assert analysis_70d.formation_stage == HabitFormationStage.AUTOMATED


# =====================================================================
# 4. Habit Formation Engine & Habit Stacking Tests
# =====================================================================


@pytest.mark.asyncio
async def test_habit_formation_engine_stacking_and_alerts(test_db: DatabaseManager):
    """Verify HabitFormationEngine creates cue-routine stacking rules and protection alerts."""
    await test_db.create_habit(
        habit_id="habit_stk1",
        title="Morning Coffee & Water",
        frequency="DAILY",
        target_time_of_day="MORNING",
    )
    await test_db.create_habit(
        habit_id="habit_stk2",
        title="15-Minute Technical Reading",
        frequency="DAILY",
        target_time_of_day="MORNING",
    )

    engine = HabitFormationEngine(db=test_db)
    habits = await engine.get_active_habits()
    assert len(habits) >= 2

    # Suggest Stacking
    stacks = engine.suggest_habit_stacking(habits)
    assert len(stacks) >= 1
    assert "Morning Coffee & Water" in stacks[0]["cue"]
    assert "15-Minute Technical Reading" in stacks[0]["routine"]

    # Log completion to milestone (e.g. 7-day)
    # Manually update streak in DB to 6, then log 7th
    async with test_db._lock:
        await test_db._db.execute(
            "UPDATE habits SET current_streak = 6, longest_streak = 6, last_completed_date = '2026-08-19' WHERE id = 'habit_stk1'"
        )
        await test_db._db.commit()

    success = await engine.log_habit_completion("habit_stk1", target_date="2026-08-20")
    assert success is True

    habit_updated = await test_db.get_habit("habit_stk1")
    assert habit_updated["current_streak"] == 7

    # Verify milestone synced to permanent semantic memory
    async with test_db._db.execute(
        "SELECT * FROM semantic_memory WHERE content LIKE '%7-day streak%' AND content LIKE '%Morning Coffee & Water%'"
    ) as cur:
        row = await cur.fetchone()
        assert row is not None


# =====================================================================
# 5. Execution Pattern Learner Tests
# =====================================================================


@pytest.mark.asyncio
async def test_execution_pattern_learner_insights_and_memory_sync(test_db: DatabaseManager):
    """Verify ExecutionPatternLearner extracts sleep and category velocity insights and syncs to memory."""
    kg = KnowledgeGraph(test_db)
    learner = ExecutionPatternLearner(db=test_db, kg=kg)

    # Seed 4 daily contexts with clear sleep/energy correlation
    await test_db.upsert_daily_context("dctx_01", "2026-08-17", sleep_hours=8.0, energy_rating=9)
    await test_db.upsert_daily_context("dctx_02", "2026-08-18", sleep_hours=8.5, energy_rating=9)
    await test_db.upsert_daily_context("dctx_03", "2026-08-19", sleep_hours=5.5, energy_rating=4)
    await test_db.upsert_daily_context("dctx_04", "2026-08-20", sleep_hours=5.0, energy_rating=3)

    # Seed tasks with high completion rate in CAREER
    for i in range(4):
        await test_db.create_life_task(
            task_id=f"ltask_lp_{i}",
            title=f"Career Project Milestone {i}",
            category="CAREER",
            status="COMPLETED" if i < 3 else "PENDING",
        )

    # Seed 2 active habits with high streak
    await test_db.create_habit("habit_lp1", "Daily Run", is_active=True)
    await test_db.create_habit("habit_lp2", "Code Review", is_active=True)
    async with test_db._lock:
        await test_db._db.execute("UPDATE habits SET current_streak = 10")
        await test_db._db.commit()

    insights = await learner.analyze_productivity_patterns()
    assert len(insights) >= 2

    types = [i.pattern_type for i in insights]
    assert "SLEEP_CORRELATION" in types
    assert "HABIT_MOMENTUM" in types

    # Sync to permanent memory
    synced_ids = await learner.sync_insights_to_memory(insights)
    assert len(synced_ids) >= 2

    # Verify Knowledge Graph concept was created
    concept = await kg.get_concept("Sleep Multiplier on Daily Energy"[:40])
    assert concept is not None
    assert "Sleep Multiplier" in concept.name
