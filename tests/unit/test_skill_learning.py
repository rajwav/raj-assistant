"""Unit tests for Skill Learning, Matching, Execution, and Memory Integration."""

import pytest
from core.memory.database import DatabaseManager
from core.skills import (
    Skill,
    SkillExecutor,
    SkillExtractor,
    SkillMatcher,
    SkillRegistry,
    WorkflowStep,
)


def test_skill_creation():
    """Test explicit and extracted creation of Skill and WorkflowSteps."""
    extractor = SkillExtractor()
    raw_steps = [
        {"name": "Create directory", "tool": "filesystem.mkdir", "parameters": {"path": "src"}},
        {"name": "Create main", "tool": "filesystem.write", "parameters": {"path": "src/main.py", "content": "print(1)"}},
    ]

    skill = extractor.extract_skill_from_sequence(
        name="CLI Generator",
        description="Scaffold simple CLI script",
        trigger_patterns=["create cli", "new cli"],
        raw_steps=raw_steps,
    )

    assert skill.name == "CLI Generator"
    assert len(skill.workflow_steps) == 2
    assert skill.workflow_steps[0].tool == "filesystem.mkdir"
    assert skill.workflow_steps[1].tool == "filesystem.write"
    assert skill.success_rate == 1.0
    assert "CLI Generator" in skill.procedural_memory_entry


def test_skill_matching():
    """Test SkillMatcher matching user natural language queries to registered skills."""
    matcher = SkillMatcher(confidence_threshold=0.65)
    skills = [
        Skill(
            id="skill_fastapi",
            name="FastAPI Project Bootstrap",
            description="Scaffold FastAPI backend",
            trigger_patterns=["create backend", "fastapi setup", "new backend"],
        ),
        Skill(
            id="skill_pytest",
            name="Pytest Setup",
            description="Setup pytest fixtures",
            trigger_patterns=["setup tests", "add pytest"],
        ),
    ]

    # 1. Exact trigger match
    matched = matcher.match("create backend", skills)
    assert matched is not None
    assert matched[0].id == "skill_fastapi"
    assert matched[1] >= 0.90

    # 2. Semantic/fuzzy sentence match
    matched_fuzzy = matcher.match("Please create a new backend for my app", skills)
    assert matched_fuzzy is not None
    assert matched_fuzzy[0].id == "skill_fastapi"

    # 3. Pytest match
    matched_test = matcher.match("setup tests for this project", skills)
    assert matched_test is not None
    assert matched_test[0].id == "skill_pytest"

    # 4. Unmatched query
    unmatched = matcher.match("What is the capital of France?", skills)
    assert unmatched is None


@pytest.mark.asyncio
async def test_skill_execution(test_db):
    """Test converting Skill to ExecutionPlan and executing dry-run steps."""
    skill = Skill(
        name="Test Runner Workflow",
        description="Run pytest suite safely",
        trigger_patterns=["run test suite"],
        workflow_steps=[
            WorkflowStep(name="Check environment", tool="terminal.exec", parameters={"command": "python -V"}),
            WorkflowStep(name="Run tests", tool="terminal.exec", parameters={"command": "pytest"}),
        ],
    )

    executor = SkillExecutor(tool_executor=None)
    plan = executor.to_execution_plan(skill, "run full test suite")

    assert "Test Runner Workflow" in plan.goal
    assert len(plan.steps) == 2
    assert plan.steps[0].title == "Check environment"
    assert plan.steps[1].title == "Run tests"

    # Dry-run execution
    res = await executor.execute_skill(skill)
    assert res["success"] is True
    assert res["steps_executed"] == 2
    assert skill.usage_count >= 1


@pytest.mark.asyncio
async def test_skill_memory_integration(test_db):
    """Test SkillRegistry persisting skills to SQLite and recording PROCEDURAL memory."""
    registry = SkillRegistry(db=test_db)
    
    custom_skill = Skill(
        id="skill_docker_compose",
        name="Docker Compose Setup",
        description="Setup single VPS docker-compose.yml",
        trigger_patterns=["docker setup", "setup docker"],
        workflow_steps=[
            WorkflowStep(name="Create compose file", tool="filesystem.write", parameters={"path": "docker-compose.yml", "content": "version: '3.8'"}),
        ],
        procedural_memory_entry="Standard deployment: Use docker-compose on a single VPS for MVP stages.",
    )

    registered = await registry.register_skill(custom_skill)
    assert registered.id == "skill_docker_compose"

    # Verify memory item was persisted under semantic_memory
    async with test_db._db.execute("SELECT * FROM semantic_memory WHERE content LIKE '%docker-compose%'") as cur:
        rows = await cur.fetchall()
        assert len(rows) >= 1
        assert "docker-compose" in rows[0]["content"]
