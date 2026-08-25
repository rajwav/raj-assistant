"""Unit tests for Action Proposals, Permission Rings, and Transaction Journal (Milestone 3.0)."""

import pytest
from core.actions.models import ActionProposal, ActionStatus
from core.actions.registry import ActionRegistry
from core.actions.validator import ActionValidator
from core.memory.database import DatabaseManager
from core.security.permissions import PermissionRing
from core.security.policy import SecurityPolicyManager


def test_action_validator_rules():
    validator = ActionValidator()

    # 1. Valid filesystem write
    p1 = ActionProposal(
        intent="Create main entrypoint",
        tool="filesystem.write",
        arguments={"path": "src/main.py", "content": "print('hello')"},
    )
    ok1, msg1 = validator.validate(p1)
    assert ok1 is True

    # 2. Invalid filesystem write (missing path)
    p2 = ActionProposal(
        intent="Create file without path",
        tool="filesystem.write",
        arguments={"content": "data"},
    )
    ok2, msg2 = validator.validate(p2)
    assert ok2 is False
    assert "missing required 'path'" in msg2

    # 3. Blocked restricted OS path
    p3 = ActionProposal(
        intent="Write system file",
        tool="filesystem.write",
        arguments={"path": "/etc/passwd", "content": "malicious"},
    )
    ok3, msg3 = validator.validate(p3)
    assert ok3 is False
    assert "restricted system path" in msg3

    # 4. Blocked dangerous command
    p4 = ActionProposal(
        intent="Delete all files",
        tool="terminal.exec",
        arguments={"command": "rm -rf /"},
    )
    ok4, msg4 = validator.validate(p4)
    assert ok4 is False
    assert "Dangerous command" in msg4


def test_permission_ring_evaluations():
    policy = SecurityPolicyManager()

    # RING_1 Read-only: Auto approved
    p_read = ActionProposal(
        intent="Read settings",
        tool="filesystem.read",
        arguments={"path": "config/settings.yaml"},
    )
    eval_read = policy.evaluate(p_read)
    assert eval_read.ring == PermissionRing.RING_1
    assert eval_read.is_allowed is True
    assert eval_read.requires_user_confirmation is False

    # RING_2 Local modification: Approved with log
    p_write = ActionProposal(
        intent="Write source",
        tool="filesystem.write",
        arguments={"path": "src/app.py", "content": "# code"},
    )
    eval_write = policy.evaluate(p_write)
    assert eval_write.ring == PermissionRing.RING_2
    assert eval_write.is_allowed is True

    # RING_3 Network egress: Requires confirmation
    p_net = ActionProposal(
        intent="Fetch API data",
        tool="network.fetch",
        arguments={"url": "https://api.example.com"},
    )
    eval_net = policy.evaluate(p_net)
    assert eval_net.ring == PermissionRing.RING_3
    assert eval_net.requires_user_confirmation is True

    # RING_4 Root command: Blocked
    p_root = ActionProposal(
        intent="Root command",
        tool="terminal.sudo",
        arguments={"command": "sudo rm -rf /var/log"},
    )
    eval_root = policy.evaluate(p_root)
    assert eval_root.ring == PermissionRing.RING_4
    assert eval_root.is_allowed is False


@pytest.mark.asyncio
async def test_transaction_journal_lifecycle(test_db: DatabaseManager):
    # 0. Record corresponding action proposal first (Foreign Key requirement)
    await test_db.record_action_proposal(
        proposal_id="act_001",
        session_id=None,
        task_id=None,
        agent_name="CognitiveOrchestrator",
        intent="Write main application entrypoint",
        target_tool="filesystem.write",
        arguments={"path": "/workspace/main.py"},
        risk_level="RING_2",
    )

    # 1. Create transaction record
    tx_id = "tx_test_001"
    await test_db.create_transaction(
        transaction_id=tx_id,
        proposal_id="act_001",
        action_type="filesystem.write",
        target_path="/workspace/main.py",
        before_hash="hash_before_123",
        backup_file_path="/workspace/.backup/main.py.bak",
    )

    history = await test_db.get_transaction_history(limit=1)
    assert len(history) >= 1
    assert history[0]["id"] == tx_id
    assert history[0]["target_path"] == "/workspace/main.py"
    assert history[0]["before_hash"] == "hash_before_123"

    # 2. Commit transaction
    await test_db.commit_transaction(tx_id, after_hash="hash_after_456")
    updated_history = await test_db.get_transaction_history(limit=1)
    assert updated_history[0]["after_hash"] == "hash_after_456"
