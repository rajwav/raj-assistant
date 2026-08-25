"""Unit tests for Milestone 3.1 Filesystem Execution Layer, Transaction Journal, and Rollback."""

import os
from pathlib import Path
import pytest
from core.actions.models import ActionProposal, ActionStatus
from core.memory.database import DatabaseManager
from core.tools.executor import ToolExecutor
from tools.filesystem import FilesystemTool


def test_filesystem_read_execution(tmp_path: Path):
    fs = FilesystemTool(base_workspace=tmp_path)
    test_file = tmp_path / "sample.txt"
    test_file.write_text("Hello RAJ OS filesystem!", encoding="utf-8")

    res = fs.read_file("sample.txt")
    assert res["status"] == "read_success"
    assert res["content"] == "Hello RAJ OS filesystem!"
    assert res["size_bytes"] == len("Hello RAJ OS filesystem!".encode("utf-8"))
    assert res["sha256"] is not None


def test_filesystem_atomic_write(tmp_path: Path):
    fs = FilesystemTool(base_workspace=tmp_path)
    target = tmp_path / "sub" / "output.py"

    res = fs.atomic_write("sub/output.py", "print('atomic write')\n")
    assert res["status"] == "written_success"
    assert target.exists()
    assert target.read_text(encoding="utf-8") == "print('atomic write')\n"
    assert res["sha256"] is not None


def test_transaction_snapshot(tmp_path: Path):
    backup_dir = tmp_path / ".raj" / "backups"
    fs = FilesystemTool(base_workspace=tmp_path, backup_dir=backup_dir)

    target = tmp_path / "config.yaml"
    target.write_text("version: 1.0\n", encoding="utf-8")

    # Snapshot existing file
    before_hash, backup_path = fs.prepare_write_snapshot("config.yaml")
    assert before_hash is not None
    assert backup_path is not None
    assert Path(backup_path).exists()
    assert Path(backup_path).read_text(encoding="utf-8") == "version: 1.0\n"

    # Write new content
    fs.atomic_write("config.yaml", "version: 2.0\n")
    assert target.read_text(encoding="utf-8") == "version: 2.0\n"


@pytest.mark.asyncio
async def test_rollback_restore(tmp_path: Path, test_db: DatabaseManager):
    executor = ToolExecutor(db=test_db, workspace_dir=tmp_path)
    target = tmp_path / "app.py"
    target.write_text("# Initial Version 1.0\n", encoding="utf-8")

    # 1. Proposal to modify file
    proposal = ActionProposal(
        intent="Update app.py to v2",
        tool="filesystem.write",
        arguments={"path": str(target), "content": "# Updated Version 2.0\n"},
    )
    exec_res = await executor.execute(proposal)
    assert exec_res.success is True
    assert target.read_text(encoding="utf-8") == "# Updated Version 2.0\n"
    assert exec_res.transaction_id is not None

    # 2. Rollback transaction
    rollback_res = await executor.rollback(exec_res.transaction_id)
    assert rollback_res["success"] is True

    # 3. Verify original file content is restored
    assert target.read_text(encoding="utf-8") == "# Initial Version 1.0\n"


@pytest.mark.asyncio
async def test_permission_blocking(tmp_path: Path, test_db: DatabaseManager):
    executor = ToolExecutor(db=test_db, workspace_dir=tmp_path)

    # 1. Test RING_4 Root/Destructive command is BLOCKED
    root_proposal = ActionProposal(
        intent="Delete root files",
        tool="terminal.sudo",
        arguments={"command": "sudo rm -rf /etc"},
    )
    res_root = await executor.execute(root_proposal)
    assert res_root.success is False
    assert "Blocked by Permission Ring Policy" in res_root.error_message or "failed" in res_root.error_message.lower()

    # 2. Test Restricted path write is BLOCKED
    etc_proposal = ActionProposal(
        intent="Write to /etc",
        tool="filesystem.write",
        arguments={"path": "/etc/passwd", "content": "bad"},
    )
    res_etc = await executor.execute(etc_proposal)
    assert res_etc.success is False
    assert "restricted" in res_etc.error_message.lower() or "validation failed" in res_etc.error_message.lower()
