"""Unit tests for RAJ OS Phase 6.3.1: Personal Life Intelligence Storage Foundation."""

import pytest
from core.life.models import (
    CalendarEvent,
    DailyContext,
    Decision,
    DecisionImpact,
    DecisionStatus,
    EnergyLevel,
    EventCategory,
    EventStatus,
    Habit,
    HabitFrequency,
    HabitTimeOfDay,
    LifeTask,
    MoodState,
    TaskCategory,
    TaskStatus,
)
from core.memory.database import DatabaseManager
from core.security.permissions import PermissionRing


# =====================================================================
# 1. Model Validation Tests
# =====================================================================


def test_life_task_model():
    """Verify LifeTask data model serialization and defaults."""
    task = LifeTask(
        title="Complete Quarterly Financial Review",
        category=TaskCategory.FINANCE,
        priority=5,
        energy_level=EnergyLevel.HIGH,
        tags=["finance", "q3"],
    )
    assert task.id.startswith("ltask_")
    assert task.status == TaskStatus.PENDING
    assert task.priority == 5
    assert task.permission_ring == 1
    assert "finance" in task.tags


def test_daily_context_model():
    """Verify DailyContext data model."""
    ctx = DailyContext(
        date="2026-08-20",
        sleep_hours=7.5,
        energy_rating=8,
        mood=MoodState.FOCUSED,
        focus_areas=["Deep Learning", "RAJ OS Storage"],
    )
    assert ctx.id.startswith("dctx_")
    assert ctx.date == "2026-08-20"
    assert ctx.sleep_hours == 7.5
    assert ctx.energy_rating == 8
    assert ctx.permission_ring == 1


def test_habit_model():
    """Verify Habit data model."""
    habit = Habit(
        title="Morning Meditation",
        frequency=HabitFrequency.DAILY,
        target_time_of_day=HabitTimeOfDay.MORNING,
    )
    assert habit.id.startswith("habit_")
    assert habit.current_streak == 0
    assert habit.is_active is True
    assert habit.permission_ring == 1


def test_calendar_event_model():
    """Verify CalendarEvent data model."""
    event = CalendarEvent(
        title="Architecture Review Meeting",
        start_time="2026-08-20T10:00:00",
        end_time="2026-08-20T11:00:00",
        category=EventCategory.MEETING,
        attendees=["team@example.com"],
    )
    assert event.id.startswith("cal_")
    assert event.category == EventCategory.MEETING
    assert event.status == EventStatus.SCHEDULED


def test_decision_model():
    """Verify Decision data model."""
    dec = Decision(
        title="Adopt SQLite FTS5 for Document Brain",
        context="Need high-performance sovereign offline search without external dependencies.",
        options=["SQLite FTS5", "External Elasticsearch", "ChromaDB"],
        chosen_option="SQLite FTS5",
        rationale="Zero network dependency and single-file ACID persistence.",
        impact_level=DecisionImpact.HIGH,
        status=DecisionStatus.DECIDED,
    )
    assert dec.id.startswith("dec_")
    assert dec.confidence == 0.85
    assert dec.impact_level == DecisionImpact.HIGH
    assert len(dec.options) == 3


# =====================================================================
# 2. Database CRUD & Schema Integration Tests
# =====================================================================


@pytest.mark.asyncio
async def test_life_task_crud(test_db: DatabaseManager):
    """Verify create, get, update, complete, list, and delete operations for Life Tasks."""
    task_id = "ltask_test01"

    # 1. Create Task
    await test_db.create_life_task(
        task_id=task_id,
        title="Implement Life Intelligence Storage",
        description="Build models and SQLite tables for Phase 6.3.1",
        category="CAREER",
        status="PENDING",
        priority=4,
        energy_level="HIGH",
        estimated_minutes=45,
        due_date="2026-08-20",
        tags=["core", "storage", "life"],
    )

    # 2. Get Task
    task = await test_db.get_life_task(task_id)
    assert task is not None
    assert task["title"] == "Implement Life Intelligence Storage"
    assert task["category"] == "CAREER"
    assert task["priority"] == 4
    assert task["tags"] == ["core", "storage", "life"]

    # 3. Update Task
    updated = await test_db.update_life_task(
        task_id=task_id,
        priority=5,
        description="Updated description with unit tests",
    )
    assert updated is True

    task = await test_db.get_life_task(task_id)
    assert task["priority"] == 5
    assert task["description"] == "Updated description with unit tests"

    # 4. Complete Task
    completed = await test_db.complete_life_task(task_id)
    assert completed is True

    task = await test_db.get_life_task(task_id)
    assert task["status"] == "COMPLETED"
    assert task["completed_at"] is not None

    # 5. List Tasks with filter
    tasks = await test_db.list_life_tasks(status="COMPLETED", category="CAREER")
    assert len(tasks) >= 1
    assert any(t["id"] == task_id for t in tasks)

    # 6. Delete Task
    deleted = await test_db.delete_life_task(task_id)
    assert deleted is True
    assert await test_db.get_life_task(task_id) is None


@pytest.mark.asyncio
async def test_daily_context_crud(test_db: DatabaseManager):
    """Verify upsert, retrieval, and listing for DailyContext."""
    ctx_id = "dctx_20260820"
    date_str = "2026-08-20"

    # 1. Initial Upsert
    await test_db.upsert_daily_context(
        context_id=ctx_id,
        date=date_str,
        sleep_hours=8.0,
        energy_rating=9,
        mood="ENERGETIC",
        location="Home Office",
        focus_areas=["Life Intelligence", "Storage Models"],
        notes="High cognitive clarity today.",
    )

    # 2. Get by Date
    ctx = await test_db.get_daily_context(date_str)
    assert ctx is not None
    assert ctx["sleep_hours"] == 8.0
    assert ctx["energy_rating"] == 9
    assert ctx["mood"] == "ENERGETIC"
    assert ctx["focus_areas"] == ["Life Intelligence", "Storage Models"]

    # 3. Conflict Upsert (Update on duplicate date)
    await test_db.upsert_daily_context(
        context_id=ctx_id,
        date=date_str,
        sleep_hours=7.5,
        energy_rating=8,
        mood="FOCUSED",
        notes="Evening update: finished all storage CRUD.",
    )

    ctx_updated = await test_db.get_daily_context(date_str)
    assert ctx_updated["sleep_hours"] == 7.5
    assert ctx_updated["mood"] == "FOCUSED"
    assert "Evening update" in ctx_updated["notes"]

    # 4. List Contexts
    contexts = await test_db.list_daily_contexts(limit=10)
    assert len(contexts) >= 1
    assert contexts[0]["date"] == date_str


@pytest.mark.asyncio
async def test_habit_crud_and_streak_logging(test_db: DatabaseManager):
    """Verify habit creation, streak tracking, active listing, and deletion."""
    habit_id = "habit_code_review"

    # 1. Create Habit
    await test_db.create_habit(
        habit_id=habit_id,
        title="Daily Code Architecture Review",
        description="Inspect codebase invariants every morning",
        frequency="DAILY",
        target_time_of_day="MORNING",
    )

    habit = await test_db.get_habit(habit_id)
    assert habit is not None
    assert habit["current_streak"] == 0
    assert habit["total_completions"] == 0

    # 2. Log Completion Day 1
    logged1 = await test_db.log_habit_completion(habit_id, "2026-08-19")
    assert logged1 is True

    habit = await test_db.get_habit(habit_id)
    assert habit["current_streak"] == 1
    assert habit["longest_streak"] == 1
    assert habit["total_completions"] == 1
    assert habit["last_completed_date"] == "2026-08-19"

    # 3. Duplicate Log on Same Day (Idempotency check)
    logged_dup = await test_db.log_habit_completion(habit_id, "2026-08-19")
    assert logged_dup is True
    habit = await test_db.get_habit(habit_id)
    assert habit["current_streak"] == 1  # Did not double-increment

    # 4. Log Completion Day 2
    logged2 = await test_db.log_habit_completion(habit_id, "2026-08-20")
    assert logged2 is True

    habit = await test_db.get_habit(habit_id)
    assert habit["current_streak"] == 2
    assert habit["longest_streak"] == 2
    assert habit["total_completions"] == 2

    # 5. List Habits
    habits = await test_db.list_habits(active_only=True)
    assert len(habits) >= 1
    assert any(h["id"] == habit_id for h in habits)

    # 6. Delete Habit
    deleted = await test_db.delete_habit(habit_id)
    assert deleted is True
    assert await test_db.get_habit(habit_id) is None


@pytest.mark.asyncio
async def test_calendar_event_crud(test_db: DatabaseManager):
    """Verify calendar event creation, update, range query, and deletion."""
    event_id = "cal_sprint_plan"

    # 1. Create Event
    await test_db.create_calendar_event(
        event_id=event_id,
        title="Sprint Planning v0.3.0",
        start_time="2026-08-20 14:00:00",
        end_time="2026-08-20 15:30:00",
        category="WORK",
        location="Virtual Meeting",
        attendees=["raj@example.com", "assistant@example.com"],
    )

    # 2. Get Event
    event = await test_db.get_calendar_event(event_id)
    assert event is not None
    assert event["title"] == "Sprint Planning v0.3.0"
    assert event["category"] == "WORK"
    assert len(event["attendees"]) == 2

    # 3. Update Event
    updated = await test_db.update_calendar_event(
        event_id=event_id,
        title="Sprint Planning v0.3.0 (Extended)",
        end_time="2026-08-20 16:00:00",
        status="CONFIRMED",
    )
    assert updated is True

    event = await test_db.get_calendar_event(event_id)
    assert event["title"] == "Sprint Planning v0.3.0 (Extended)"
    assert event["status"] == "CONFIRMED"

    # 4. List Events with Date Filter
    events = await test_db.list_calendar_events(start_date="2026-08-20 00:00:00")
    assert len(events) >= 1
    assert any(e["id"] == event_id for e in events)

    # 5. Delete Event
    deleted = await test_db.delete_calendar_event(event_id)
    assert deleted is True
    assert await test_db.get_calendar_event(event_id) is None


@pytest.mark.asyncio
async def test_decision_journal_crud(test_db: DatabaseManager):
    """Verify decisions journal creation, evaluation, decision recording, and deletion."""
    dec_id = "dec_arch_choice"

    # 1. Create Decision Record in EVALUATING state
    await test_db.create_decision(
        decision_id=dec_id,
        title="Choose LLM Router Architecture",
        context="Need local-first low-latency routing with cloud fallback.",
        options=["Rule-Based Intent Classifier", "Full Fine-Tuned Local Router", "Cloud Orchestrator Only"],
        impact_level="HIGH",
        status="EVALUATING",
    )

    dec = await test_db.get_decision(dec_id)
    assert dec is not None
    assert dec["status"] == "EVALUATING"
    assert len(dec["options"]) == 3
    assert dec["chosen_option"] is None

    # 2. Update to DECIDED with rationale
    updated = await test_db.update_decision(
        decision_id=dec_id,
        chosen_option="Rule-Based Intent Classifier",
        rationale="Zero latency, deterministic precision, offline-capable.",
        status="DECIDED",
        outcome_notes="Benchmarked sub-millisecond execution.",
    )
    assert updated is True

    dec = await test_db.get_decision(dec_id)
    assert dec["status"] == "DECIDED"
    assert dec["chosen_option"] == "Rule-Based Intent Classifier"
    assert dec["decided_at"] is not None

    # 3. List Decisions
    decisions = await test_db.list_decisions(status="DECIDED")
    assert len(decisions) >= 1
    assert any(d["id"] == dec_id for d in decisions)

    # 4. Delete Decision
    deleted = await test_db.delete_decision(dec_id)
    assert deleted is True
    assert await test_db.get_decision(dec_id) is None
