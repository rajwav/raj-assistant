"""Encrypted Backup and Disaster Recovery Manager for RAJ OS."""

import io
import logging
import os
from pathlib import Path
import tarfile
import time
from typing import Optional
from .crypto import decrypt_data, encrypt_data, generate_master_key

logger = logging.getLogger("raj.backup")


class BackupManager:
    """Manages creation and restoration of encrypted memory snapshots."""

    def __init__(self, data_dir: Path | str, master_key: Optional[str] = None):
        self.data_dir = Path(data_dir).resolve()
        self.master_key = master_key or os.environ.get("RAJ_MASTER_KEY") or generate_master_key()

    def create_snapshot(self, output_path: Optional[Path | str] = None, encrypt: bool = True) -> Path:
        """Archive the data directory into a compressed (and optionally AES-256 encrypted) snapshot."""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        if output_path is None:
            backup_dir = self.data_dir / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            extension = ".raj_snapshot.enc" if encrypt else ".tar.gz"
            output_path = backup_dir / f"raj_backup_{timestamp}{extension}"
        else:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

        # 1. Create in-memory tar.gz archive excluding backups directory itself
        tar_buffer = io.BytesIO()
        with tarfile.open(fileobj=tar_buffer, mode="w:gz") as tar:
            for item in self.data_dir.iterdir():
                if item.name == "backups":
                    continue
                tar.add(item, arcname=item.name)

        tar_bytes = tar_buffer.getvalue()

        # 2. Encrypt if requested
        if encrypt:
            final_bytes = encrypt_data(tar_bytes, self.master_key)
        else:
            final_bytes = tar_bytes

        output_path.write_bytes(final_bytes)
        logger.info(f"Created snapshot at {output_path} ({len(final_bytes)} bytes)")
        return output_path

    def restore_snapshot(self, snapshot_path: Path | str, target_dir: Optional[Path | str] = None, is_encrypted: bool = True) -> None:
        """Restore an archived snapshot to the target data directory."""
        snapshot_path = Path(snapshot_path)
        if not snapshot_path.exists():
            raise FileNotFoundError(f"Snapshot file not found: {snapshot_path}")

        target_dir = Path(target_dir).resolve() if target_dir else self.data_dir
        target_dir.mkdir(parents=True, exist_ok=True)

        raw_bytes = snapshot_path.read_bytes()

        if is_encrypted:
            tar_bytes = decrypt_data(raw_bytes, self.master_key)
        else:
            tar_bytes = raw_bytes

        tar_buffer = io.BytesIO(tar_bytes)
        with tarfile.open(fileobj=tar_buffer, mode="r:gz") as tar:
            tar.extractall(path=target_dir)

        logger.info(f"Restored snapshot from {snapshot_path} into {target_dir}")
