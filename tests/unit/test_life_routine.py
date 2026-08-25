"""Unit tests for RAJ OS Phase 6.3.2: Daily Executive Routine Integration & Cognitive Energy Optimizer."""

import pytest
from core.autonomy.bus import AutonomyEventBus
from core.autonomy.events import EventType
from core.knowledge.graph import KnowledgeGraph
from core.life.advisor import LifeAdvisor
from core.life.context import LifeContextEngine
from core.life.energy import CognitiveEnergyOptimizer
from core.life.memory_sync import LifeMemorySync
from core.life.models import (
    BurnoutRisk,
    CircadianPhase,
    DailyContext,
    Decision,
    DecisionImpact,
    DecisionStatus,
    Habit,
    LifeEveningReflection,
    LifeMorningBriefing,
    LifeTask,
    MoodState,
    TaskCategory,
)
from core.life.routine import ExecutiveRoutineEngine
from core.memory.database import DatabaseManager


@pytest.mark.asyncio
async def test_life_context_engine_snapshot(test_db: DatabaseManager):
    """Verify LifeContextEngine aggregates tasks, meetings, habits, context, and goals."""
    date_str = "2026-08-20"

    # Seed daily context
    await test_db.upsert_daily_context(
        context_id="dctx_01",
        date=date_str,
        sleep_hours=7.5,
        energy_rating=8,
        mood="FOCUSED",
        focus_areas=["Deep Learning", "RAJ OS Engine"],
    )

    # Seed tasks
    await test_db.create_life_task(
        task_id="ltask_01",
        title="Implement Memory Mesh",
        category="CAREER",
        status="PENDING",
        priority=5,
        energy_level="HIGH",
        estimated_minutes=60,
    )
    await test_db.create_life_task(
        task_id="ltask_02",
        title="Review PRs",
        category="CAREER",
        status="COMPLETED",
        priority=3,
        estimated_minutes=30,
    )

    # Seed calendar event
    await test_db.create_calendar_event(
        event_id="cal_01",
        title="Team Sync",
        start_time=f"{date_str} 10:00:00",
        end_time=f"{date_str} 11:00:00",
        category="MEETING",
    )

    # Seed habit
    await test_db.create_habit(
        habit_id="habit_01",
        title="Morning Meditation",
        frequency="DAILY",
        target_time_of_day="MORNING",
    )

    engine = LifeContextEngine(db=test_db)
    snapshot = await engine.get_daily_snapshot(date_str)

    assert snapshot.date == date_str
    assert snapshot.daily_context is not None
    assert snapshot.daily_context.sleep_hours == 7.5
    assert len(snapshot.tasks_pending) >= 1
    assert any(t.id == "ltask_01" for t in snapshot.tasks_pending)
    assert len(snapshot.calendar_events) >= 1
    assert snapshot.total_scheduled_minutes == 60
    assert snapshot.total_estimated_task_minutes >= 60
    assert len(snapshot.active_habits) >= 1


def test_cognitive_energy_optimizer_high_capacity():
    """Verify CognitiveEnergyOptimizer scores high energy and provides deep work focus windows."""
    optimizer = CognitiveEnergyOptimizer()

    from core.life.models import DailyLifeSnapshot
    snapshot = DailyLifeSnapshot(
        date="2026-08-20",
        daily_context=DailyContext(
            date="2026-08-20",
            sleep_hours=8.0,
            energy_rating=9,
            mood=MoodState.FOCUSED,
        ),
        total_scheduled_minutes=60,
        total_estimated_task_minutes=120,
    )

    profile = optimizer.evaluate_energy(snapshot, current_hour=9)

    assert profile.energy_score >= 85.0
    assert profile.sleep_score == 100.0
    assert profile.circadian_phase == CircadianPhase.PEAK_MORNING
    assert profile.burnout_risk == BurnoutRisk.LOW
    assert profile.capacity_hours >= 5.0
    assert len(profile.optimal_focus_windows) >= 1
    assert "CAREER" in profile.recommended_task_types


def test_cognitive_energy_optimizer_fatigue_and_burnout():
    """Verify CognitiveEnergyOptimizer identifies burnout risk under heavy meeting and low sleep load."""
    optimizer = CognitiveEnergyOptimizer()

    from core.life.models import DailyLifeSnapshot
    snapshot = DailyLifeSnapshot(
        date="2026-08-20",
        daily_context=DailyContext(
            date="2026-08-20",
            sleep_hours=5.0,
            energy_rating=4,
            mood=MoodState.TIRED,
        ),
        total_scheduled_minutes=330,  # 5.5 hours of meetings
        total_estimated_task_minutes=360, # 6 hours of tasks
    )

    profile = optimizer.evaluate_energy(snapshot, current_hour=14)

    assert profile.energy_score < 50.0
    assert profile.sleep_score <= 55.0
    assert profile.circadian_phase == CircadianPhase.AFTERNOON_DIP
    assert profile.burnout_risk in (BurnoutRisk.HIGH, BurnoutRisk.CRITICAL)
    assert len(profile.fatigue_factors) >= 2


@pytest.mark.asyncio
async def test_executive_routine_morning_briefing(test_db: DatabaseManager):
    """Verify ExecutiveRoutineEngine generates comprehensive morning briefing and publishes event."""
    bus = AutonomyEventBus()
    events_received = []

    async def _on_event(evt):
        events_received.append(evt)

    bus.subscribe(EventType.MORNING_BRIEFING_TRIGGERED, _on_event)

    date_str = "2026-08-20"
    await test_db.upsert_daily_context(
        context_id="dctx_mb",
        date=date_str,
        sleep_hours=8.0,
        energy_rating=9,
        mood="FOCUSED",
        focus_areas=["System Architecture"],
    )
    await test_db.create_life_task(
        task_id="ltask_mb1",
        title="Complete Compiler Pass",
        category="CAREER",
        priority=5,
        energy_level="HIGH",
    )

    routine = ExecutiveRoutineEngine(db=test_db, event_bus=bus)
    briefing: LifeMorningBriefing = await routine.generate_morning_briefing(date_str)

    assert briefing.date == date_str
    assert "Good morning" in briefing.greeting
    assert briefing.energy_score >= 80.0
    assert len(briefing.top_tasks) >= 1
    assert briefing.top_tasks[0].id == "ltask_mb1"
    assert len(briefing.proactive_advice) >= 1

    # Check event published
    assert len(events_received) == 1
    assert events_received[0].event_type == EventType.MORNING_BRIEFING_TRIGGERED


@pytest.mark.asyncio
async def test_executive_routine_evening_reflection(test_db: DatabaseManager):
    """Verify ExecutiveRoutineEngine records evening reflection, updates tasks and habits, and publishes event."""
    bus = AutonomyEventBus()
    events_received = []

    async def _on_event(evt):
        events_received.append(evt)

    bus.subscribe(EventType.EVENING_REFLECTION_TRIGGERED, _on_event)

    date_str = "2026-08-20"
    await test_db.create_life_task(
        task_id="ltask_er1",
        title="Finish Storage Engine",
        status="PENDING",
    )
    await test_db.create_habit(
        habit_id="habit_er1",
        title="Evening Review",
        frequency="DAILY",
    )

    routine = ExecutiveRoutineEngine(db=test_db, event_bus=bus)
    reflection: LifeEveningReflection = await routine.record_evening_reflection(
        completed_task_ids=["ltask_er1"],
        completed_habit_ids=["habit_er1"],
        lessons_learned=["ACID transactions prevent race conditions"],
        notes="High execution velocity today.",
        target_date=date_str,
    )

    assert reflection.date == date_str
    assert reflection.consistency_score == 1.0
    assert reflection.tasks_completed_count >= 1
    assert reflection.habits_completed_count == 1
    assert "ACID transactions" in reflection.lessons_learned[0]

    # Verify task status in DB
    task = await test_db.get_life_task("ltask_er1")
    assert task["status"] == "COMPLETED"

    # Verify habit streak in DB
    habit = await test_db.get_habit("habit_er1")
    assert habit["current_streak"] == 1

    # Verify event published
    assert len(events_received) == 1
    assert events_received[0].event_type == EventType.EVENING_REFLECTION_TRIGGERED


@pytest.mark.asyncio
async def test_life_advisor_recommendations(test_db: DatabaseManager):
    """Verify LifeAdvisor generates proactive warnings, streak protection, and decision reviews."""
    date_str = "2026-08-20"

    # 1. Setup pending habit with streak
    await test_db.create_habit(
        habit_id="habit_adv",
        title="Deep Reading",
        frequency="DAILY",
    )
    # Log 3 days to build streak
    await test_db.log_habit_completion("habit_adv", "2026-08-17")
    await test_db.log_habit_completion("habit_adv", "2026-08-18")
    await test_db.log_habit_completion("habit_adv", "2026-08-19")

    # 2. Setup decision due for review
    await test_db.create_decision(
        decision_id="dec_adv",
        title="Select Vector Backend",
        context="Evaluation of vector indexes",
        chosen_option="SQLite-VSS",
        status="DECIDED",
        review_date="2026-08-20",
    )

    advisor = LifeAdvisor(db=test_db)
    advice = await advisor.generate_advice(date_str)

    assert len(advice) >= 2
    types = [a["type"] for a in advice]
    assert "HABIT_STREAK_PROTECTION" in types
    assert "DECISION_REVIEW_DUE" in types


@pytest.mark.asyncio
async def test_life_memory_sync_integration(test_db: DatabaseManager):
    """Verify LifeMemorySync records reflections, decisions, and milestones into permanent memory."""
    kg = KnowledgeGraph(test_db)
    sync = LifeMemorySync(db=test_db, kg=kg)

    # 1. Sync Reflection
    reflection = LifeEveningReflection(
        date="2026-08-20",
        consistency_score=0.90,
        lessons_learned=["Consistency compounds exponentially over 90-day cycles"],
        notes="Strong focus session.",
    )
    ref_mem_id = await sync.sync_daily_reflection(reflection)
    assert ref_mem_id is not None

    async with test_db._db.execute("SELECT * FROM semantic_memory WHERE id = ?", (ref_mem_id,)) as cur:
        row = await cur.fetchone()
        assert row is not None
        assert "90-day cycles" in row["content"]
        assert row["source_type"] == "daily_reflection"

    # 2. Sync Decision & Knowledge Graph Concept
    decision = Decision(
        title="Adopt Pure Async SQLite Engine",
        context="Need non-blocking local storage",
        options=["aiosqlite", "sync sqlite3"],
        chosen_option="aiosqlite with connection lock",
        rationale="Eliminates blocking GIL latency during heavy IO",
        impact_level=DecisionImpact.HIGH,
        status=DecisionStatus.DECIDED,
    )
    dec_mem_id = await sync.sync_decision(decision)
    assert dec_mem_id is not None

    # Verify KG concept created
    concept = await kg.get_concept("Adopt Pure Async SQLite Engine"[:40])
    assert concept is not None
    assert "aiosqlite" in concept.summary

    # 3. Sync Habit Milestone (e.g. 7-day streak)
    habit = Habit(
        title="Morning Cold Shower",
        current_streak=7,
    )
    hbt_mem_id = await sync.sync_habit_milestone(habit)
    assert hbt_mem_id is not None

    # 4. Sync Major Task Completion
    task = LifeTask(
        title="Ship Phase 6.3.2 Subsystem",
        category=TaskCategory.CAREER,
        priority=5,
    )
    tsk_mem_id = await sync.sync_major_task_completion(task)
    assert tsk_mem_id is not None
