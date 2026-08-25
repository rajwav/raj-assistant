"""Unit tests for Milestone 3.2 Sandboxed Terminal Execution Layer."""

from pathlib import Path
import pytest
from core.actions.models import ActionProposal, ActionStatus
from core.memory.database import DatabaseManager
from core.tools.executor import ToolExecutor
from core.tools.terminal import SandboxedTerminal, TerminalSecurityError


@pytest.mark.asyncio
async def test_python_command_works(tmp_path: Path):
    terminal = SandboxedTerminal(workspace=tmp_path)
    res = await terminal.execute("python -V")
    assert res["status"] == "success"
    assert res["exit_code"] == 0
    assert "Python" in (res["stdout"] + res["stderr"])


@pytest.mark.asyncio
async def test_pytest_execution_works():
    terminal = SandboxedTerminal()
    res = await terminal.execute("pytest tests/unit/test_environment.py")
    assert res["status"] == "success"
    assert res["exit_code"] == 0
    assert "passed" in res["stdout"]


@pytest.mark.asyncio
async def test_timeout_handling(tmp_path: Path):
    terminal = SandboxedTerminal(workspace=tmp_path, default_timeout=1.0)
    # Execute python command with sleep exceeding timeout
    res = await terminal.execute(["python", "-c", "import time\ntime.sleep(5)"], timeout=1.0)
    assert res["status"] == "timeout"
    assert res["timed_out"] is True
    assert res["exit_code"] == -1
    assert "timed out" in res["stderr"].lower()


def test_blocked_commands_rejected():
    terminal = SandboxedTerminal()

    # 1. sudo is blocked
    with pytest.raises(TerminalSecurityError, match="not in the approved sandbox whitelist"):
        terminal.validate_command("sudo rm -rf /")

    # 2. rm is blocked
    with pytest.raises(TerminalSecurityError, match="not in the approved sandbox whitelist"):
        terminal.validate_command("rm -f somefile.py")

    # 3. pipes & redirects are blocked
    with pytest.raises(TerminalSecurityError, match="forbidden character"):
        terminal.validate_command("echo hello | cat")

    with pytest.raises(TerminalSecurityError, match="forbidden character"):
        terminal.validate_command("echo hello > file.txt")

    # 4. command chaining is blocked
    with pytest.raises(TerminalSecurityError, match="forbidden character"):
        terminal.validate_command("echo 1 && echo 2")

    with pytest.raises(TerminalSecurityError, match="forbidden character"):
        terminal.validate_command("ls; whoami")


def test_path_traversal_rejected():
    terminal = SandboxedTerminal()

    # 1. Directory traversal ../
    with pytest.raises(TerminalSecurityError):
        terminal.validate_command("cat ../../../etc/passwd")

    with pytest.raises(TerminalSecurityError):
        terminal.validate_command("python ../secret.py")


@pytest.mark.asyncio
async def test_transaction_journal_records_execution(test_db: DatabaseManager):
    executor = ToolExecutor(db=test_db)
    proposal = ActionProposal(
        intent="Inspect python version",
        tool="terminal.exec",
        arguments={"command": "python -V"},
        risk_level="RING_2",
    )

    result = await executor.execute(proposal)
    assert result.success is True
    assert result.transaction_id is not None
    assert result.data["exit_code"] == 0

    # Verify recorded in SQLite transaction journal
    history = await test_db.get_transaction_history(limit=1)
    assert len(history) >= 1
    assert history[0]["id"] == result.transaction_id
    assert history[0]["action_type"] == "terminal.exec"
    assert history[0]["target_path"] == "python -V"
    assert "exit_code:0" in history[0]["after_hash"]

    # Verify rollback fails gracefully for terminal commands
    rb = await executor.rollback(result.transaction_id)
    assert rb["success"] is False
    assert "audit-only" in rb["message"]
