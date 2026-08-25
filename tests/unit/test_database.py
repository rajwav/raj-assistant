"""Unit tests for the SQLite Database Schema and CRUD Operations."""

import pytest
from core.memory.database import DatabaseManager


@pytest.mark.asyncio
async def test_database_lifecycle_and_health(test_db: DatabaseManager):
    health = await test_db.health_probe()
    assert health.status.value == "healthy"
    assert "WAL mode" in health.message


@pytest.mark.asyncio
async def test_goals_and_projects_crud(test_db: DatabaseManager):
    await test_db.create_goal("goal_1", "Build Autonomous AI OS", "Launch RAJ OS", priority=10)
    goals = await test_db.list_goals()
    assert len(goals) == 1
    assert goals[0]["id"] == "goal_1"
    assert goals[0]["priority"] == 10

    await test_db.create_project("proj_1", "Core Kernel", goal_id="goal_1", repo_path="./")


@pytest.mark.asyncio
async def test_session_and_messages(test_db: DatabaseManager):
    await test_db.create_session("sess_1", "Initial System Setup")
    await test_db.add_message(
        msg_id="msg_1",
        session_id="sess_1",
        sender="user",
        content="Initialize Milestone 1",
    )
    await test_db.add_message(
        msg_id="msg_2",
        session_id="sess_1",
        sender="supervisor",
        content="Kernel and Database initialized successfully.",
        model_used="claude-3-7-sonnet",
        tokens_in=150,
        tokens_out=45,
    )

    messages = await test_db.get_recent_messages("sess_1", limit=10)
    assert len(messages) == 2
    assert messages[0]["sender"] == "user"
    assert messages[1]["sender"] == "supervisor"


@pytest.mark.asyncio
async def test_action_proposals(test_db: DatabaseManager):
    await test_db.record_action_proposal(
        proposal_id="prop_1",
        session_id=None,
        task_id=None,
        agent_name="coder_agent",
        intent="Create database file",
        target_tool="fs_write",
        arguments={"path": "core/memory/database.py"},
        risk_level="RING_2_LOCAL_MODIFY",
        status="proposed",
    )


@pytest.mark.asyncio
async def test_user_corrections_and_skills(test_db: DatabaseManager):
    # Feedback Learning
    await test_db.record_user_correction(
        correction_id="corr_1",
        session_id=None,
        original_behavior="Generated verbose print statements",
        user_correction="Use rich logging instead of prints",
        category="coding_style",
        learned_rule="Always use logger instead of raw print() in Python",
    )
    corrections = await test_db.get_active_corrections(category="coding_style")
    assert len(corrections) == 1
    assert corrections[0]["learned_rule"] == "Always use logger instead of raw print() in Python"

    # Procedural Skill Library
    await test_db.save_skill(
        skill_id="skill_scaffold",
        name="Scaffold Microservice",
        description="Scaffolds a FastAPI service with pytest",
        trigger_pattern="create service *",
        recipe_yaml="steps:\n  - generate_fastapi_app\n  - add_tests",
    )
    skills = await test_db.get_skills()
    assert len(skills) == 1
    assert skills[0]["name"] == "Scaffold Microservice"
    assert skills[0]["version"] == 1

    # Update skill -> should increment version
    await test_db.save_skill(
        skill_id="skill_scaffold",
        name="Scaffold Microservice",
        description="Scaffolds a FastAPI service with pytest & dockerfile",
        trigger_pattern="create service *",
        recipe_yaml="steps:\n  - generate_fastapi_app\n  - add_tests\n  - add_dockerfile",
    )
    skills_updated = await test_db.get_skills()
    assert skills_updated[0]["version"] == 2
