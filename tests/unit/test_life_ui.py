"""Unit tests for RAJ OS Phase 6.3.5: Life Intelligence CLI & REPL Interface."""

import pytest
from apps.cli.life_ui import (
    print_decisions_dashboard,
    print_habits_dashboard,
    print_life_advice_dashboard,
    print_life_morning_briefing,
    print_life_tasks_dashboard,
    print_retrospective_dashboard,
)
from apps.cli.main import RAJOSApp
from core.knowledge.graph import KnowledgeGraph
from core.life.cli_service import LifeCLIService
from core.life.models import (
    CircadianPhase,
    Decision,
    DecisionImpact,
    DecisionStatus,
    EnergyProfile,
    EventCategory,
    Habit,
    HabitFormationStage,
    HabitTimeOfDay,
    LifeMorningBriefing,
    LifeTask,
    RetrospectiveHorizon,
    RetrospectiveReport,
    ScheduledTaskSlot,
    ScoredLifeTask,
    StreakAnalysis,
    StreakStatus,
    TaskCategory,
    WisdomItem,
    WisdomSourceType,
)
from core.memory.database import DatabaseManager


# =====================================================================
# 1. LifeCLIService Workflow Tests
# =====================================================================


@pytest.mark.asyncio
async def test_life_cli_service_morning_briefing(test_db: DatabaseManager):
    """Verify LifeCLIService generates executive morning briefing."""
    kg = KnowledgeGraph(test_db)
    service = LifeCLIService(db=test_db, kg=kg)

    # Seed task and habit
    await test_db.create_life_task(
        task_id="ltask_cli_1",
        title="Architecture Synthesis",
        priority=4,
        category="CAREER",
    )
    await test_db.create_habit(
        habit_id="hab_cli_1",
        title="Morning Cold Water",
        target_time_of_day="MORNING",
    )

    briefing: LifeMorningBriefing = await service.get_morning_briefing()
    assert briefing is not None
    assert briefing.date is not None
    assert briefing.energy_score >= 0.0
    assert len(briefing.top_tasks) >= 1
    assert len(briefing.habits_due) >= 1


@pytest.mark.asyncio
async def test_life_cli_service_tasks_view(test_db: DatabaseManager):
    """Verify LifeCLIService returns prioritized task list and suggested focus schedule."""
    kg = KnowledgeGraph(test_db)
    service = LifeCLIService(db=test_db, kg=kg)

    await test_db.create_life_task(
        task_id="ltask_cli_2",
        title="Deep Refactoring",
        priority=5,
        category="CAREER",
    )

    tasks_view = await service.get_tasks_view()
    assert "scored_tasks" in tasks_view
    assert "scheduled_slots" in tasks_view
    assert "energy_profile" in tasks_view
    assert len(tasks_view["scored_tasks"]) >= 1


@pytest.mark.asyncio
async def test_life_cli_service_habits_view(test_db: DatabaseManager):
    """Verify LifeCLIService returns streak reports, habit stacking, and defense alerts."""
    kg = KnowledgeGraph(test_db)
    service = LifeCLIService(db=test_db, kg=kg)

    await test_db.create_habit(
        habit_id="hab_cli_stack_1",
        title="Morning Coffee",
        target_time_of_day="MORNING",
    )
    await test_db.create_habit(
        habit_id="hab_cli_stack_2",
        title="Daily Standup Prep",
        target_time_of_day="MORNING",
    )

    habits_view = await service.get_habits_view()
    assert "streak_reports" in habits_view
    assert "stacking_rules" in habits_view
    assert "alerts" in habits_view
    assert len(habits_view["streak_reports"]) >= 2
    assert len(habits_view["stacking_rules"]) >= 1


@pytest.mark.asyncio
async def test_life_cli_service_decisions_and_retro_view(test_db: DatabaseManager):
    """Verify LifeCLIService returns decisions log and retrospective synthesis."""
    kg = KnowledgeGraph(test_db)
    service = LifeCLIService(db=test_db, kg=kg)

    await test_db.create_decision(
        decision_id="dec_cli_1",
        title="Adopt Zero Dependency Architecture",
        context="Evaluate external vs native dependencies",
        chosen_option="Native",
        confidence=0.90,
        status="DECIDED",
        review_date="2026-08-20",
    )

    dec_view = await service.get_decisions_view()
    assert len(dec_view["decisions"]) >= 1
    assert len(dec_view["due_reviews"]) >= 1

    retro_view = await service.get_retrospective_view(horizon=RetrospectiveHorizon.WEEKLY)
    assert "report" in retro_view
    assert "wisdom_items" in retro_view
    assert retro_view["report"].decisions_count >= 1

    advice_view = await service.get_advice_view()
    assert isinstance(advice_view, list)


# =====================================================================
# 2. Rich Presentation Layer Layout Tests
# =====================================================================


def test_life_ui_renderers_execution():
    """Verify Rich UI renderers execute without layout or formatting exceptions."""
    # 1. Morning Briefing Renderer
    task = LifeTask(id="t1", title="Code Review", priority=4, category=TaskCategory.CAREER)
    habit = Habit(id="h1", title="Meditation", target_time_of_day=HabitTimeOfDay.MORNING, current_streak=7)
    energy_prof = EnergyProfile(
        date="2026-08-20",
        energy_score=85.0,
        circadian_phase=CircadianPhase.PEAK_MORNING,
        optimal_focus_windows=[{"time_window": "09:00 - 11:30", "focus_type": "Deep Architecture"}],
    )
    briefing = LifeMorningBriefing(
        date="2026-08-20",
        greeting="Good morning, Commander.",
        energy_score=85.0,
        energy_summary="High cognitive agency with restorative sleep baseline.",
        focus_areas=["Core Architecture", "Subsystem Tests"],
        top_tasks=[task],
        habits_due=[habit],
    )
    print_life_morning_briefing(briefing)

    # 2. Tasks Dashboard Renderer
    scored = ScoredLifeTask(task=task, composite_score=92.5, rank=1)
    slot = ScheduledTaskSlot(task=task, time_window="09:00 - 10:00", focus_type="Deep Architecture")
    print_life_tasks_dashboard(
        scored_tasks=[scored],
        scheduled_slots=[slot],
        energy_profile=energy_prof,
    )

    # 3. Habits Dashboard Renderer
    streak = StreakAnalysis(
        habit_id="h1",
        habit_title="Meditation",
        current_streak=7,
        longest_streak=14,
        total_completions=20,
        status=StreakStatus.COMPLETED_TODAY,
        formation_stage=HabitFormationStage.INITIATION,
        health_score=95.0,
        next_milestone=14,
        days_to_next_milestone=7,
    )
    print_habits_dashboard(
        streak_reports=[streak],
        stacking_rules=[{"cue": "Morning Coffee", "routine": "Meditation"}],
        alerts=["Habit 'Meditation' has a 7-day streak at risk!"],
    )

    # 4. Decisions Dashboard Renderer
    decision = Decision(
        id="dec_01",
        title="Architecture Selection",
        context="Evaluation",
        chosen_option="Subsystems",
        confidence=0.88,
        impact_level=DecisionImpact.HIGH,
        status=DecisionStatus.DECIDED,
    )
    print_decisions_dashboard(decisions=[decision], due_reviews=[decision])

    # 5. Retrospective Dashboard Renderer
    report = RetrospectiveReport(
        horizon=RetrospectiveHorizon.WEEKLY,
        start_date="2026-08-13",
        end_date="2026-08-20",
        decisions_count=5,
        reviewed_decisions_count=3,
        average_decision_quality=84.5,
        tasks_completed_count=12,
        task_completion_rate=0.85,
        habit_consistency_rate=0.90,
        key_wisdom_principles=["Maintain atomic focus windows."],
        strategic_adjustments=["Protect 09:00-11:30 uninterrupted."],
    )
    wisdom = WisdomItem(
        principle="Decouple event buses from disk writes",
        context="System architecture",
        source_type=WisdomSourceType.DECISION_REVIEW,
        applicability_domains=["SYSTEMS"],
        strength_score=0.95,
    )
    print_retrospective_dashboard(report=report, wisdom_items=[wisdom])

    # 6. Advice Dashboard Renderer
    advice = [{
        "severity": "NORMAL",
        "type": "FOCUS_RECOMMENDATION",
        "title": "Optimal Deep Work Window",
        "message": "Focus on high leverage coding.",
        "action": "Silence notifications.",
    }]
    print_life_advice_dashboard(advice)


# =====================================================================
# 3. RAJOSApp CLI & REPL Integration Tests
# =====================================================================


@pytest.mark.asyncio
async def test_rajos_app_handle_life_commands(test_db: DatabaseManager, monkeypatch):
    """Verify RAJOSApp handles all /life and raj life subcommands."""
    app = RAJOSApp(db_path=test_db.db_path)
    await app.startup()

    # Seed baseline records
    await test_db.create_life_task(task_id="ltask_cmd_1", title="Command Test Task", priority=3)
    await test_db.create_habit(habit_id="hab_cmd_1", title="Command Test Habit")
    await test_db.create_decision(decision_id="dec_cmd_1", title="Command Test Decision", context="Testing")

    # Test all subcommands
    await app.handle_life_command("morning")
    await app.handle_life_command("tasks")
    await app.handle_life_command("habits")
    await app.handle_life_command("decisions")
    await app.handle_life_command("review")
    await app.handle_life_command("advice")
    await app.handle_life_command("unknown_cmd")

    await app.shutdown()


def test_build_life_argparser():
    """Verify build_life_argparser parses all subcommands and flags."""
    from apps.cli.main import build_life_argparser

    parser = build_life_argparser()

    # morning
    args = parser.parse_args(["morning"])
    assert args.action == "morning"

    # tasks
    args = parser.parse_args(["tasks"])
    assert args.action == "tasks"

    # habits
    args = parser.parse_args(["habits"])
    assert args.action == "habits"

    # decisions
    args = parser.parse_args(["decisions"])
    assert args.action == "decisions"

    # review with horizon
    args = parser.parse_args(["review", "--horizon", "monthly"])
    assert args.action == "review"
    assert args.horizon == "monthly"

    # advice
    args = parser.parse_args(["advice"])
    assert args.action == "advice"


def test_cli_main_life_dispatch(test_db: DatabaseManager, monkeypatch):
    """Verify main(argv) executes life commands directly without launching REPL loop."""
    from apps.cli.main import main

    # Intercept RAJOSApp init inside main() to use test_db path
    import apps.cli.main as cli_mod
    orig_app_cls = cli_mod.RAJOSApp

    class MockApp(orig_app_cls):
        def __init__(self, db_path=None):
            super().__init__(db_path=test_db.db_path)

    monkeypatch.setattr(cli_mod, "RAJOSApp", MockApp)

    # Test executing life tasks directly
    main(["life", "tasks"])
    main(["life", "morning"])
    main(["life", "habits"])
    main(["life", "decisions"])
    main(["life", "review", "--horizon", "weekly"])
    main(["life", "advice"])

