"""Unit tests for Cognitive Orchestrator and Planner (Milestone 3.0)."""

import pytest
from core.memory.database import DatabaseManager
from core.orchestrator.orchestrator import CognitiveOrchestrator
from core.orchestrator.planner import TaskPlanner
from core.orchestrator.types import ExecutionMode, StepStatus


def test_orchestrator_intent_modes():
    orchestrator = CognitiveOrchestrator()

    # 1. Info Only
    m1 = orchestrator.classify_intent_mode("What is the capital of France?")
    assert m1 == ExecutionMode.INFO_ONLY

    # 2. Plan Only
    m2 = orchestrator.classify_intent_mode("How should we architect a personal AI operating system?")
    assert m2 == ExecutionMode.PLAN_ONLY

    # 3. Action Proposal
    m3 = orchestrator.classify_intent_mode("Create a Python project for weather prediction")
    assert m3 == ExecutionMode.ACTION_PROPOSAL

    m4 = orchestrator.classify_intent_mode("Write file main.py with FastAPI router")
    assert m4 == ExecutionMode.ACTION_PROPOSAL


def test_planner_goal_hierarchy():
    planner = TaskPlanner()
    plan = planner.plan("Create a Python project for weather prediction")

    assert plan.goal == "Create a Python project for weather prediction"
    assert len(plan.steps) >= 3
    assert "filesystem" in plan.required_capabilities
    assert "terminal" in plan.required_capabilities
    assert plan.overall_risk in ("RING_1", "RING_2")

    # Verify steps
    step_titles = [s.title for s in plan.steps]
    assert any("Project" in t or "Directory" in t for t in step_titles)
    assert any("Files" in t or "Configurations" in t for t in step_titles)


@pytest.mark.asyncio
async def test_orchestrator_full_orchestration(test_db: DatabaseManager):
    orchestrator = CognitiveOrchestrator(db=test_db)
    result = await orchestrator.orchestrate("Create a Python project for weather prediction")

    assert result.mode == ExecutionMode.ACTION_PROPOSAL
    assert result.plan is not None
    assert len(result.proposals) >= 3

    # Check proposals are registered
    for prop in result.proposals:
        assert prop.id is not None
        assert prop.tool is not None
        assert prop.status.value in ("validated", "proposed", "approved")

    # Verify registered in registry
    registered_proposals = await orchestrator.registry.list_proposals()
    assert len(registered_proposals) >= 3
