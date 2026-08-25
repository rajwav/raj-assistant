"""Unit tests for the Encrypted Backup and Disaster Recovery Engine."""

from pathlib import Path
import pytest
from core.backup.backup_manager import BackupManager
from core.backup.crypto import decrypt_data, encrypt_data, generate_master_key


def test_aes_gcm_encryption_roundtrip():
    key = generate_master_key()
    original_data = b"RAJ OS Secure Cognitive Memory Snapshot - Top Secret"

    encrypted = encrypt_data(original_data, key)
    assert encrypted != original_data

    decrypted = decrypt_data(encrypted, key)
    assert decrypted == original_data


def test_backup_and_restore_snapshot(temp_data_dir: Path, tmp_path: Path):
    key = generate_master_key()

    # Create dummy database and files in temp_data_dir
    (temp_data_dir / "raj_memory.db").write_text("DUMMY_DATABASE_CONTENT")
    (temp_data_dir / "settings.yaml").write_text("system:\n  name: Test")

    # Create encrypted snapshot
    backup_mgr = BackupManager(data_dir=temp_data_dir, master_key=key)
    snapshot_path = backup_mgr.create_snapshot(encrypt=True)

    assert snapshot_path.exists()
    assert snapshot_path.stat().st_size > 0

    # Restore to a new location
    restore_target = tmp_path / "restored_raj"
    backup_mgr.restore_snapshot(snapshot_path, target_dir=restore_target, is_encrypted=True)

    assert (restore_target / "raj_memory.db").exists()
    assert (restore_target / "raj_memory.db").read_text() == "DUMMY_DATABASE_CONTENT"
    assert (restore_target / "settings.yaml").exists()
    assert "name: Test" in (restore_target / "settings.yaml").read_text()
