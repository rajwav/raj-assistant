"""Workspace Memory Sync storing project intelligence into SQLite memory."""

import logging
from typing import Optional
from ..memory.database import DatabaseManager
from ..memory.lifecycle import MemoryLifecycleManager
from ..memory.models import MemoryCategory, StorageType
from .models import ArchitectureSummary, GitStatusInfo, WorkspaceProfile
from .scanner import WorkspaceScanner

logger = logging.getLogger("raj.workspace.memory")


class WorkspaceMemorySync:
    """Synchronizes detected workspace profile and architectural knowledge into SQLite memory."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        memory_mgr: Optional[MemoryLifecycleManager] = None,
    ):
        self.db = db
        self.memory_mgr = memory_mgr or (MemoryLifecycleManager(db) if db else None)

    async def sync_workspace(
        self,
        profile: WorkspaceProfile,
        arch: Optional[ArchitectureSummary] = None,
        git_info: Optional[GitStatusInfo] = None,
    ) -> Optional[str]:
        """Store or update workspace knowledge in persistent PROJECT memory."""
        if not self.memory_mgr:
            return None

        # Format concise project memory entry
        fws = ", ".join(profile.frameworks) if profile.frameworks else "standard libraries"
        dbs = f" with {', '.join(profile.databases)} persistence" if profile.databases else ""
        
        content = (
            f"{profile.name} is a {profile.primary_language} project utilizing {fws}{dbs}. "
            f"It contains {profile.total_files} files across {profile.total_directories} modules."
        )

        try:
            item = await self.memory_mgr.create_memory(
                content=content,
                category=MemoryCategory.PROJECT,
                storage_type=StorageType.PERMANENT,
                is_explicit=True,
                source_type="workspace_scanner",
            )
            logger.info(f"Synchronized workspace memory: '{content}'")
            return item.content
        except Exception as e:
            logger.warning(f"Failed to record workspace memory: {e}")
            return None
