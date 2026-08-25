"""Safe Filesystem Tool with Atomic Writes, SHA-256 Hashing, and Snapshot Backups."""

from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import tempfile
import time
from typing import Any, Dict, Optional, Tuple


class FilesystemTool:
    """Handles safe, atomic filesystem operations with undo backup tracking."""

    def __init__(self, base_workspace: Optional[Path | str] = None, backup_dir: Optional[Path | str] = None):
        self.workspace = Path(base_workspace or Path.cwd()).resolve()
        self.backup_dir = Path(backup_dir or (self.workspace / ".raj" / "backups")).resolve()
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_path(self, target: str | Path) -> Path:
        """Resolve path safely within or relative to workspace."""
        p = Path(target)
        if not p.is_absolute():
            p = (self.workspace / p).resolve()
        return p

    def compute_sha256(self, file_path: Path) -> Optional[str]:
        """Compute SHA-256 hash of a file if it exists."""
        if not file_path.exists() or not file_path.is_file():
            return None
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(8192):
                h.update(chunk)
        return h.hexdigest()

    def read_file(self, target_path: str | Path) -> Dict[str, Any]:
        """Safely read a file and return content with metadata."""
        resolved = self._resolve_path(target_path)
        if not resolved.exists():
            raise FileNotFoundError(f"File not found: {resolved}")
        if not resolved.is_file():
            raise IsADirectoryError(f"Path is a directory, not a file: {resolved}")

        content = resolved.read_text(encoding="utf-8")
        file_hash = self.compute_sha256(resolved)
        return {
            "path": str(resolved),
            "content": content,
            "size_bytes": len(content.encode("utf-8")),
            "sha256": file_hash,
            "status": "read_success",
        }

    def prepare_write_snapshot(self, target_path: str | Path) -> Tuple[Optional[str], Optional[str]]:
        """
        Before writing: compute current hash and create snapshot copy.
        Returns: (before_hash, backup_file_path)
        """
        resolved = self._resolve_path(target_path)
        if not resolved.exists() or not resolved.is_file():
            return None, None

        before_hash = self.compute_sha256(resolved)
        timestamp = int(time.time() * 1000)
        backup_filename = f"{resolved.name}_{timestamp}_{before_hash[:8]}.bak"
        backup_file_path = self.backup_dir / backup_filename

        # Copy original file to backup dir
        content = resolved.read_bytes()
        backup_file_path.write_bytes(content)

        return before_hash, str(backup_file_path)

    def atomic_write(self, target_path: str | Path, content: str) -> Dict[str, Any]:
        """
        Atomically write content to target_path using temp file + replace.
        Returns: {path, size_bytes, sha256, status}
        """
        resolved = self._resolve_path(target_path)
        resolved.parent.mkdir(parents=True, exist_ok=True)

        # Write to temporary file in the same directory to guarantee same filesystem
        temp_file = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                dir=str(resolved.parent),
                delete=False,
                encoding="utf-8",
                prefix=f".tmp_{resolved.name}_",
            ) as tf:
                tf.write(content)
                temp_file = Path(tf.name)

            # Atomic replace
            os.replace(temp_file, resolved)
        except Exception:
            if temp_file and temp_file.exists():
                temp_file.unlink()
            raise

        after_hash = self.compute_sha256(resolved)
        return {
            "path": str(resolved),
            "size_bytes": len(content.encode("utf-8")),
            "sha256": after_hash,
            "status": "written_success",
        }

    def mkdir(self, dir_path: str | Path, create_parents: bool = True) -> Dict[str, Any]:
        """Create directory safely."""
        resolved = self._resolve_path(dir_path)
        resolved.mkdir(parents=create_parents, exist_ok=True)
        return {
            "path": str(resolved),
            "status": "directory_ready",
        }
