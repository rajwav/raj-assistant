"""Integration test for Workspace Memory synchronization and Context Assembler injection."""

import pytest
from core.context.assembler import ContextAssembler
from core.memory.database import DatabaseManager
from core.workspace import (
    ArchitectureAnalyzer,
    WorkspaceMemorySync,
    WorkspaceScanner,
)


@pytest.mark.asyncio
async def test_workspace_memory_storage_and_context_injection(test_db):
    """Verify WorkspaceMemorySync stores project memory and ContextAssembler injects workspace info."""
    scanner = WorkspaceScanner()
    profile = scanner.scan()
    arch = ArchitectureAnalyzer(scanner).analyze(profile)

    # 1. Sync Workspace into SQLite Memory
    sync_engine = WorkspaceMemorySync(db=test_db)
    synced_content = await sync_engine.sync_workspace(profile, arch=arch)

    assert synced_content is not None
    assert "RAJ OS" in synced_content
    assert "Python" in synced_content

    # 2. Verify persistence in semantic_memory table under PROJECT category
    async with test_db._db.execute("SELECT * FROM semantic_memory WHERE source_type = 'project'") as cur:
        rows = await cur.fetchall()
        assert len(rows) >= 1
        assert "RAJ OS" in rows[0]["content"]

    # 3. Verify Context Assembler injects Workspace Context
    assembler = ContextAssembler(db=test_db)
    ctx = await assembler.assemble("How should I refactor the memory subsystem?")

    assert ctx.system_prompt is not None
    assert "ACTIVE WORKSPACE CONTEXT" in ctx.system_prompt
    assert "RAJ OS" in ctx.system_prompt
    assert "Python" in ctx.system_prompt
