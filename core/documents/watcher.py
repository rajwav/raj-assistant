"""Document Lifecycle Watcher with SHA256 change detection and Event Bus integration."""

import asyncio
import hashlib
import logging
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Set
from ..autonomy.bus import AutonomyEventBus
from ..autonomy.events import EventPriority, EventType
from ..memory.database import DatabaseManager

logger = logging.getLogger("raj.documents.watcher")

WATCHABLE_EXTENSIONS = {
    ".pdf", ".docx", ".md", ".markdown", ".txt", ".rst",
    ".csv", ".tsv", ".json", ".yaml", ".yml",
    ".py", ".ts", ".js", ".rs", ".go", ".cpp", ".c", ".h",
}


class FileChangeSet:
    def __init__(self):
        self.created: List[Path] = []
        self.updated: List[Path] = []
        self.deleted: List[str] = []

    @property
    def has_changes(self) -> bool:
        return bool(self.created or self.updated or self.deleted)


class DocumentWatcher:
    """Monitors directories for document lifecycle events and publishes to Autonomy Event Bus."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        event_bus: Optional[AutonomyEventBus] = None,
    ):
        self.db = db
        self.event_bus = event_bus
        # In-memory file state: file_path -> (sha256, mtime)
        self._file_state: Dict[str, str] = {}
        self._watched_paths: Set[Path] = set()

    def register_watch_path(self, path: Path | str) -> None:
        """Register a directory path to be monitored."""
        p = Path(path).resolve()
        if p.exists() and p.is_dir():
            self._watched_paths.add(p)
            logger.info(f"Registered document watch path: {p}")

    def unregister_watch_path(self, path: Path | str) -> None:
        """Unregister a monitored directory path."""
        p = Path(path).resolve()
        self._watched_paths.discard(p)

    def scan_changes(self) -> FileChangeSet:
        """Scan all watched directories, comparing SHA256 hashes to detect changes."""
        changes = FileChangeSet()
        current_seen: Set[str] = set()

        for watch_dir in self._watched_paths:
            if not watch_dir.exists():
                continue

            for file_path in watch_dir.rglob("*"):
                if not file_path.is_file():
                    continue
                if file_path.suffix.lower() not in WATCHABLE_EXTENSIONS:
                    continue

                # Skip hidden files or git directories
                if any(part.startswith(".") for part in file_path.parts):
                    continue

                path_str = str(file_path.resolve())
                current_seen.add(path_str)

                try:
                    current_hash = self._compute_sha256(file_path)
                except Exception as e:
                    logger.debug(f"Could not compute hash for {file_path}: {e}")
                    continue

                if path_str not in self._file_state:
                    # New file
                    self._file_state[path_str] = current_hash
                    changes.created.append(file_path)
                elif self._file_state[path_str] != current_hash:
                    # Modified file
                    self._file_state[path_str] = current_hash
                    changes.updated.append(file_path)

        # Check for deleted files
        for old_path in list(self._file_state.keys()):
            if old_path not in current_seen:
                # Check if it was in one of our watched directories
                if any(Path(old_path).is_relative_to(w) for w in self._watched_paths):
                    del self._file_state[old_path]
                    changes.deleted.append(old_path)

        return changes

    async def scan_and_publish_events(self) -> FileChangeSet:
        """Scan files and publish lifecycle events to the Autonomy Event Bus."""
        changes = self.scan_changes()

        if not changes.has_changes:
            return changes

        # Publish created events
        for p in changes.created:
            if self.event_bus:
                await self.event_bus.publish(
                    event_type=EventType.DOCUMENT_CREATED,
                    payload={"file_path": str(p), "file_name": p.name, "size": p.stat().st_size},
                    source="document_watcher",
                    priority=EventPriority.NORMAL,
                )

        # Publish updated events
        for p in changes.updated:
            if self.event_bus:
                await self.event_bus.publish(
                    event_type=EventType.DOCUMENT_UPDATED,
                    payload={"file_path": str(p), "file_name": p.name, "size": p.stat().st_size},
                    source="document_watcher",
                    priority=EventPriority.NORMAL,
                )

        # Publish deleted events
        for deleted_path in changes.deleted:
            if self.event_bus:
                await self.event_bus.publish(
                    event_type=EventType.DOCUMENT_DELETED,
                    payload={"file_path": deleted_path, "file_name": Path(deleted_path).name},
                    source="document_watcher",
                    priority=EventPriority.NORMAL,
                )

        # Update watcher stats in DB
        if self.db:
            for w in self._watched_paths:
                try:
                    await self.db.update_document_watcher_scan(str(w), len(self._file_state))
                except Exception as e:
                    logger.warning(f"Failed to update watcher scan in DB: {e}")

        logger.info(
            f"Document Watcher: {len(changes.created)} created, {len(changes.updated)} updated, {len(changes.deleted)} deleted."
        )
        return changes

    def _compute_sha256(self, file_path: Path) -> str:
        """Compute SHA256 hash of a file."""
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()
