"""End-to-end integration test for the full reasoning and action proposal pipeline."""

import pytest
from core.actions.models import ActionStatus
from core.memory.database import DatabaseManager
from core.orchestrator.orchestrator import CognitiveOrchestrator
from core.orchestrator.types import ExecutionMode
from core.security.permissions import PermissionRing


@pytest.mark.asyncio
async def test_end_to_end_reasoning_pipeline(test_db: DatabaseManager):
    """
    Scenario: User requests "Create a Python file called hello.py"
    Traces: User Input -> Intent Classification -> Orchestrator -> Planner -> Action Proposals -> Permissions -> SQLite
    """
    query = "Create a Python file called hello.py"
    orchestrator = CognitiveOrchestrator(db=test_db)

    # 1. Intent Classification
    mode = orchestrator.classify_intent_mode(query)
    assert mode == ExecutionMode.ACTION_PROPOSAL

    # 2. Planning & Orchestration
    result = await orchestrator.orchestrate(query)
    assert result.mode == ExecutionMode.ACTION_PROPOSAL
    assert result.plan is not None
    assert len(result.plan.steps) == 3
    assert result.task_id is not None

    # Step verification
    step_titles = [s.title for s in result.plan.steps]
    assert any("Directory" in t for t in step_titles)
    assert any("Generate and Write" in t for t in step_titles)
    assert any("Verify" in t for t in step_titles)

    # 3. Action Proposal Generation & Security
    assert len(result.proposals) == 3

    # Find the write proposal
    write_props = [p for p in result.proposals if p.tool == "filesystem.write"]
    assert len(write_props) == 1
    write_prop = write_props[0]

    assert write_prop.id.startswith("act_")
    assert write_prop.arguments["path"] == "hello.py"
    assert "print(" in write_prop.arguments["content"]
    assert write_prop.risk_level == PermissionRing.RING_2.value
    assert write_prop.status == ActionStatus.VALIDATED
    assert write_prop.reversible is True

    # 4. SQLite Database Persistence Verification

    # A. Check tasks table
    task_row = await test_db.get_task(result.task_id)
    assert task_row is not None
    assert task_row["id"] == result.task_id
    assert task_row["title"] == query
    assert task_row["assigned_agent"] == "CognitiveOrchestrator"

    # B. Check action_proposals table
    async with test_db._db.execute(
        "SELECT * FROM action_proposals WHERE task_id = ?", (result.task_id,)
    ) as cur:
        db_proposals = await cur.fetchall()
        assert len(db_proposals) == 3
        db_tools = [p["target_tool"] for p in db_proposals]
        assert "filesystem.write" in db_tools
        assert "filesystem.read" in db_tools

    # C. Check transaction journal integration
    tx_id = f"tx_journal_{write_prop.id}"
    await test_db.create_transaction(
        transaction_id=tx_id,
        proposal_id=write_prop.id,
        action_type=write_prop.tool,
        target_path=write_prop.arguments["path"],
        before_hash=None,
        backup_file_path=None,
    )
    await test_db.commit_transaction(tx_id, after_hash="sha256_mock_hash_abc")

    tx_history = await test_db.get_transaction_history(limit=5)
    assert len(tx_history) >= 1
    assert tx_history[0]["id"] == tx_id
    assert tx_history[0]["target_path"] == "hello.py"
    assert tx_history[0]["after_hash"] == "sha256_mock_hash_abc"
