"""End-to-end integration test for autonomous file creation and rollback."""

from pathlib import Path
import pytest
from apps.cli.main import RAJOSApp
from core.actions.models import ActionStatus
from core.orchestrator.types import ExecutionMode
from core.security.permissions import PermissionRing


@pytest.mark.asyncio
async def test_full_autonomous_file_creation_and_undo_flow(tmp_path: Path):
    """
    Scenario: "Create a file called test_raj.py with a hello world function"
    Validates complete pipeline from User Input -> Context -> Router -> Orchestrator -> Planner -> Proposals -> Permissions -> ToolExecutor -> File on Disk -> Journal -> Undo.
    """
    db_path = tmp_path / "test_e2e.db"
    app = RAJOSApp(db_path=db_path)
    # Configure workspace to temp directory for test isolation
    app.executor.fs_tool.workspace = tmp_path
    app.executor.fs_tool.backup_dir = tmp_path / ".raj" / "backups"
    app.executor.fs_tool.backup_dir.mkdir(parents=True, exist_ok=True)

    await app.startup()

    command = "Create a file called test_raj.py with a hello world function"
    target_file = tmp_path / "test_raj.py"

    # Ensure file does not exist before start
    if target_file.exists():
        target_file.unlink()

    # 1. Execute through the actual app query processor
    await app.process_query(command)

    # 2. Verify physical file creation on disk
    assert target_file.exists(), "test_raj.py was not created on disk!"

    # 3. Verify file content
    content = target_file.read_text(encoding="utf-8")
    assert "def hello_world():" in content or "def main():" in content
    assert "Hello from RAJ OS!" in content

    # 4. Verify SQLite tasks and action_proposals tables
    async with app.db._db.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT 1") as cur:
        task_row = await cur.fetchone()
        assert task_row is not None
        assert "test_raj.py" in task_row["title"]

    async with app.db._db.execute(
        "SELECT * FROM action_proposals WHERE task_id = ?", (task_row["id"],)
    ) as cur:
        proposals = await cur.fetchall()
        assert len(proposals) >= 1
        write_props = [p for p in proposals if p["target_tool"] == "filesystem.write"]
        assert len(write_props) == 1
        assert write_props[0]["risk_level"] == PermissionRing.RING_2.value

    # 5. Verify transaction journal
    history = await app.db.get_transaction_history(limit=5)
    assert len(history) >= 1
    write_tx = next((tx for tx in history if "test_raj.py" in tx["target_path"]), None)
    assert write_tx is not None
    assert write_tx["after_hash"] is not None

    # 6. Test Rollback via Undo
    rollback_res = await app.executor.rollback(write_tx["id"])
    assert rollback_res["success"] is True

    # 7. Confirm file is deleted/restored after rollback of new file
    assert not target_file.exists(), "test_raj.py should be removed after undoing its initial creation!"

    await app.shutdown()
