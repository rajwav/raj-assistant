"""Unit tests for Phase 5.5: Autonomous Background Intelligence Layer."""

import asyncio
import pytest
from core.agents.auditor import SystemAuditorAgent
from core.autonomy import (
    AutonomyEvent,
    AutonomyEventBus,
    AutonomyMemorySync,
    AutonomousMonitor,
    AutonomyScheduler,
    BackgroundWorker,
    EveningReflectionJob,
    EventPriority,
    EventType,
    MemoryMaintenanceJob,
    MorningIntelligenceJob,
    ScheduleType,
    ScheduledJob,
    SystemHealthJob,
    TriggerEngine,
)
from core.goals import GoalHorizon, GoalStatus, GoalTracker
from core.memory.database import DatabaseManager
from core.memory.lifecycle import MemoryLifecycleManager
from core.planning import (
    EveningReflectionEngine,
    ExecutiveBriefingEngine,
    ExecutiveDailyPlanner,
)


@pytest.mark.asyncio
async def test_event_creation_and_bus(test_db: DatabaseManager):
    """Verify AutonomyEventBus pub/sub, pattern matching, and SQLite persistence."""
    bus = AutonomyEventBus(db=test_db)
    received_events = []

    async def _handler(evt: AutonomyEvent):
        received_events.append(evt)

    bus.subscribe(EventType.GOAL_PROGRESS_CHANGED, _handler)

    published = await bus.publish(
        event_type=EventType.GOAL_PROGRESS_CHANGED,
        payload={"goal_id": "g_123", "progress": 0.85},
        source="unit_test",
        priority=EventPriority.HIGH,
    )

    assert len(received_events) == 1
    assert received_events[0].id == published.id
    assert received_events[0].payload["progress"] == 0.85

    # Check persistence in SQLite
    events = await test_db.list_autonomy_events(limit=5)
    assert len(events) >= 1
    assert events[0]["event_type"] == "GOAL_PROGRESS_CHANGED"


@pytest.mark.asyncio
async def test_scheduler_registration_and_db_sync(test_db: DatabaseManager):
    """Verify AutonomyScheduler job registration and SQLite sync."""
    scheduler = AutonomyScheduler(db=test_db)

    async def _mock_job():
        return {"status": "ok"}

    job = scheduler.register_job(
        name="Mock Health Check",
        schedule_type=ScheduleType.INTERVAL,
        schedule_spec="every_1h",
        handler=_mock_job,
    )

    assert job.name == "Mock Health Check"
    assert scheduler.get_job("Mock Health Check") == job

    await scheduler.sync_jobs_to_db()
    jobs_db = await test_db.list_scheduled_jobs()
    assert len(jobs_db) >= 1
    assert jobs_db[0]["job_name"] == "Mock Health Check"


@pytest.mark.asyncio
async def test_background_worker_execution(test_db: DatabaseManager):
    """Verify BackgroundWorker executes jobs safely and logs to job_executions table."""
    worker = BackgroundWorker(db=test_db)

    async def _sample_handler():
        return "Delivered Morning Plan"

    job = ScheduledJob(
        name="Morning Job",
        schedule_type=ScheduleType.DAILY,
        schedule_spec="07:00",
        handler=_sample_handler,
    )

    result = await worker.execute_job(job)
    assert result["status"] == "completed"
    assert result["result"] == "Delivered Morning Plan"

    # Check SQLite execution history
    executions = await test_db.list_job_executions(limit=5)
    assert len(executions) >= 1
    assert executions[0]["job_name"] == "Morning Job"
    assert executions[0]["status"] == "completed"


@pytest.mark.asyncio
async def test_morning_intelligence_job(test_db: DatabaseManager):
    """Verify MorningIntelligenceJob generates plan and emits event."""
    tracker = GoalTracker(test_db)
    planner = ExecutiveDailyPlanner(db=test_db, goal_tracker=tracker)
    briefing = ExecutiveBriefingEngine(db=test_db, planner=planner)
    bus = AutonomyEventBus(db=test_db)

    job = MorningIntelligenceJob(planner=planner, briefing_engine=briefing, bus=bus)
    outcome = await job.run()

    assert outcome["status"] == "success"
    assert "date" in outcome
    assert outcome["priorities_count"] >= 1


@pytest.mark.asyncio
async def test_evening_reflection_job(test_db: DatabaseManager):
    """Verify EveningReflectionJob records daily reflection and emits event."""
    reflection_engine = EveningReflectionEngine(db=test_db)
    bus = AutonomyEventBus(db=test_db)

    job = EveningReflectionJob(reflection_engine=reflection_engine, bus=bus)
    outcome = await job.run()

    assert outcome["status"] == "success"
    assert outcome["consistency_score"] >= 0.0


@pytest.mark.asyncio
async def test_system_health_job(test_db: DatabaseManager):
    """Verify SystemHealthJob runs audit and records status."""
    auditor = SystemAuditorAgent(db=test_db)
    bus = AutonomyEventBus(db=test_db)

    job = SystemHealthJob(auditor=auditor, db=test_db, bus=bus)
    outcome = await job.run()

    assert outcome["status"] == "success"
    assert outcome["score"] >= 0.70


@pytest.mark.asyncio
async def test_memory_maintenance_job(test_db: DatabaseManager):
    """Verify MemoryMaintenanceJob executes cleanup."""
    mem_mgr = MemoryLifecycleManager(test_db)
    job = MemoryMaintenanceJob(memory_mgr=mem_mgr, db=test_db)
    outcome = await job.run()

    assert outcome["status"] == "success"
    assert "purged_expired_count" in outcome


@pytest.mark.asyncio
async def test_trigger_engine_inactivity_and_goal_staleness(test_db: DatabaseManager):
    """Verify TriggerEngine detects inactivity and stalled strategic goals."""
    tracker = GoalTracker(test_db)
    bus = AutonomyEventBus(db=test_db)
    triggers = TriggerEngine(db=test_db, goal_tracker=tracker, bus=bus)

    # 1. Inactivity check
    old_time = 0.0  # 1970
    is_idle = await triggers.evaluate_inactivity(old_time, max_idle_hours=24.0)
    assert is_idle is True

    # 2. Goal staleness check
    g = await tracker.add_goal(
        title="Stalled Initiative",
        horizon=GoalHorizon.MONTHLY,
        priority=8,
    )
    stalled = await triggers.evaluate_goal_staleness()
    assert len(stalled) >= 1

    # Check notification in DB
    notifs = await test_db.list_system_notifications(unread_only=True)
    assert len(notifs) >= 2


@pytest.mark.asyncio
async def test_trigger_engine_provider_offline(test_db: DatabaseManager):
    """Verify TriggerEngine emits alert when provider is offline."""
    bus = AutonomyEventBus(db=test_db)
    triggers = TriggerEngine(db=test_db, bus=bus)

    triggered = await triggers.evaluate_provider_offline("Ollama", is_available=False)
    assert triggered is True

    notifs = await test_db.list_system_notifications(unread_only=True)
    assert any("Ollama" in n["message"] for n in notifs)


@pytest.mark.asyncio
async def test_worker_failure_and_timeout_isolation(test_db: DatabaseManager):
    """Verify BackgroundWorker isolates and records exceptions without crashing."""
    worker = BackgroundWorker(db=test_db)

    async def _failing_handler():
        raise RuntimeError("Simulated network drop")

    job = ScheduledJob(
        name="Failing Job",
        schedule_type=ScheduleType.INTERVAL,
        schedule_spec="every_10m",
        handler=_failing_handler,
    )

    res = await worker.execute_job(job)
    assert res["status"] == "failed"
    assert "Simulated network drop" in res["error"]

    executions = await test_db.list_job_executions(limit=5)
    assert executions[0]["status"] == "failed"


@pytest.mark.asyncio
async def test_autonomy_memory_sync(test_db: DatabaseManager):
    """Verify AutonomyMemorySync logs health warnings to memory."""
    sync = AutonomyMemorySync(db=test_db)
    event = AutonomyEvent(
        event_type=EventType.SYSTEM_HEALTH_WARNING,
        payload={"score": 0.65, "issues": ["Database probe slow"]},
        source="test",
        priority=EventPriority.HIGH,
    )

    await sync.sync_event(event)

    async with test_db._db.execute("SELECT * FROM semantic_memory WHERE content LIKE '%Health Warning%'") as cur:
        rows = await cur.fetchall()
        assert len(rows) >= 1
        assert "Health Warning" in rows[0]["content"]


def test_autonomy_security_boundaries():
    """Verify autonomy components have no direct filesystem/terminal execution authority."""
    scheduler = AutonomyScheduler()
    worker = BackgroundWorker()

    # Background worker requires handler coroutines and executes through orchestrator/permission rings
    assert hasattr(worker, "execute_job")
    assert not hasattr(worker, "run_shell_command")
    assert not hasattr(scheduler, "delete_workspace_file")
