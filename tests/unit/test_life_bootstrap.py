"""Unit tests for RAJ OS Life Intelligence Bootstrap, Health Validation, and Empty States."""

import pytest
from core.life.bootstrap import LifeBootstrapper
from core.life.cli_service import LifeCLIService
from core.life.models import (
    LifeMorningBriefing,
    MoodState,
    RetrospectiveHorizon,
    RetrospectiveReport,
)
from core.memory.database import DatabaseManager
from apps.cli.life_ui import (
    print_decisions_dashboard,
    print_habits_dashboard,
    print_life_advice_dashboard,
    print_life_morning_briefing,
    print_life_tasks_dashboard,
    print_retrospective_dashboard,
)
from apps.cli.main import RAJOSApp, main


@pytest.mark.asyncio
async def test_life_bootstrapper_schema_validation(test_db: DatabaseManager):
    """Verify LifeBootstrapper detects all required life intelligence SQLite tables."""
    bootstrapper = LifeBootstrapper(test_db)
    schema_status = await bootstrapper.validate_life_schema()

    assert schema_status["life_tasks"] is True
    assert schema_status["daily_context"] is True
    assert schema_status["habits"] is True
    assert schema_status["calendar_events"] is True
    assert schema_status["decisions"] is True
    assert schema_status["wisdom_principles"] is True
    assert all(schema_status.values()) is True


@pytest.mark.asyncio
async def test_life_bootstrapper_ensure_daily_context(test_db: DatabaseManager):
    """Verify LifeBootstrapper provisions standard baseline daily context when missing."""
    bootstrapper = LifeBootstrapper(test_db)

    # 1. First ensure creates baseline
    ctx = await bootstrapper.ensure_daily_context("2026-08-20")
    assert ctx.date == "2026-08-20"
    assert ctx.sleep_hours == 7.5
    assert ctx.energy_rating >= 7
    assert ctx.mood in (MoodState.FOCUSED, "FOCUSED")

    # 2. Subsequent ensure fetches existing without overwriting
    ctx2 = await bootstrapper.ensure_daily_context("2026-08-20")
    assert ctx2.date == ctx.date
    assert ctx2.sleep_hours == ctx.sleep_hours


@pytest.mark.asyncio
async def test_life_bootstrapper_seed_starter_templates(test_db: DatabaseManager):
    """Verify LifeBootstrapper seeds starter habit and task templates on clean database."""
    bootstrapper = LifeBootstrapper(test_db)

    res = await bootstrapper.seed_starter_templates()
    assert res["created_habits"] >= 3
    assert res["created_tasks"] >= 1

    # Verify subsequent seed is idempotent (does not duplicate)
    res2 = await bootstrapper.seed_starter_templates()
    assert res2["created_habits"] == 0
    assert res2["created_tasks"] == 0


@pytest.mark.asyncio
async def test_life_bootstrapper_full_sequence(test_db: DatabaseManager):
    """Verify full bootstrap sequence returns healthy schema status."""
    bootstrapper = LifeBootstrapper(test_db)
    res = await bootstrapper.bootstrap()

    assert res["schema_healthy"] is True
    assert "daily_context_date" in res


@pytest.mark.asyncio
async def test_life_cli_service_zero_data_handling(test_db: DatabaseManager):
    """Verify LifeCLIService returns valid non-crashing payloads on empty database."""
    service = LifeCLIService(db=test_db)

    # 1. Morning briefing with zero user data
    briefing = await service.get_morning_briefing()
    assert briefing.date is not None
    assert briefing.energy_score >= 0.0
    print_life_morning_briefing(briefing)

    # 2. Tasks view with zero tasks
    tasks_view = await service.get_tasks_view()
    assert isinstance(tasks_view["scored_tasks"], list)
    assert len(tasks_view["scored_tasks"]) == 0
    print_life_tasks_dashboard(
        scored_tasks=tasks_view["scored_tasks"],
        scheduled_slots=tasks_view["scheduled_slots"],
        energy_profile=tasks_view["energy_profile"],
    )

    # 3. Habits view with zero habits
    habits_view = await service.get_habits_view()
    assert isinstance(habits_view["streak_reports"], list)
    print_habits_dashboard(
        streak_reports=habits_view["streak_reports"],
        stacking_rules=habits_view["stacking_rules"],
        alerts=habits_view["alerts"],
    )

    # 4. Decisions view with zero decisions
    decisions_view = await service.get_decisions_view()
    assert isinstance(decisions_view["decisions"], list)
    print_decisions_dashboard(
        decisions=decisions_view["decisions"],
        due_reviews=decisions_view["due_reviews"],
    )

    # 5. Retrospective view with zero data
    retro_view = await service.get_retrospective_view(horizon=RetrospectiveHorizon.WEEKLY)
    assert isinstance(retro_view["report"], RetrospectiveReport)
    print_retrospective_dashboard(
        report=retro_view["report"],
        wisdom_items=retro_view["wisdom_items"],
    )

    # 6. Advice view with zero data
    advice_view = await service.get_advice_view()
    assert isinstance(advice_view, list)
    print_life_advice_dashboard(advice_view)


@pytest.mark.asyncio
async def test_rajos_app_life_commands_zero_data(test_db: DatabaseManager):
    """Verify RAJOSApp handles all /life commands on clean empty database without errors."""
    app = RAJOSApp(db_path=test_db.db_path)
    await app.startup()

    # Verify every subcommand executes cleanly
    for cmd in ["morning", "tasks", "habits", "decisions", "review", "advice"]:
        await app.handle_life_command(cmd)

    await app.shutdown()


def test_cli_main_life_commands_zero_data(test_db: DatabaseManager, monkeypatch):
    """Verify CLI main direct dispatch for all life commands on empty database."""
    import apps.cli.main as cli_mod
    orig_app_cls = cli_mod.RAJOSApp

    class MockApp(orig_app_cls):
        def __init__(self, db_path=None):
            super().__init__(db_path=test_db.db_path)

    monkeypatch.setattr(cli_mod, "RAJOSApp", MockApp)

    # Execute every CLI life command directly
    main(["life", "morning"])
    main(["life", "tasks"])
    main(["life", "habits"])
    main(["life", "decisions"])
    main(["life", "review"])
    main(["life", "advice"])
