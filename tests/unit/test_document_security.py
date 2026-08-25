"""Unit tests for Phase 6.1.3: Document Security Scanner & Lifecycle Watcher."""

from pathlib import Path
import pytest
from core.autonomy.bus import AutonomyEventBus
from core.autonomy.events import AutonomyEvent, EventType
from core.documents import (
    DocumentSecurityReport,
    DocumentSecurityScanner,
    DocumentWatcher,
    SecurityPatternType,
    SensitivityLevel,
)
from core.memory.database import DatabaseManager


def test_security_scanner_api_key_detection():
    """Verify DocumentSecurityScanner detects API keys and assigns Ring 3 / Ring 4."""
    scanner = DocumentSecurityScanner()

    sample_doc = (
        "# Configuration File\n"
        + "OPENAI_API_KEY=" + "sk-" + "testdummyopenaiapikey1234567890\n"
        + "AWS_ACCESS_KEY_ID=" + "AKIA" + "IOSFODNN7EXAMPLE\n"
        + "STRIPE_KEY=" + "sk_live_" + "000000000000000000000000\n"
    )

    report = scanner.scan_text(sample_doc, file_path="config.env")
    assert report.sensitivity_level == SensitivityLevel.CRITICAL
    assert report.recommended_permission_ring == 4
    assert report.is_safe_to_index is False
    assert len(report.detected_patterns) >= 3

    types = [p.pattern_type for p in report.detected_patterns]
    assert SecurityPatternType.API_KEY in types


def test_security_scanner_private_key_and_password():
    """Verify DocumentSecurityScanner detects RSA private keys and hardcoded passwords."""
    scanner = DocumentSecurityScanner()

    sample_doc = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "MIIEowIBAAKCAQEA0Y...\n"
        "-----END RSA PRIVATE KEY-----\n"
        "db_password = 'SuperSecretPassword123!'\n"
    )

    report = scanner.scan_text(sample_doc, file_path="id_rsa")
    assert report.sensitivity_level == SensitivityLevel.CRITICAL
    assert any(p.pattern_type == SecurityPatternType.PRIVATE_KEY for p in report.detected_patterns)
    assert any(p.pattern_type == SecurityPatternType.PASSWORD for p in report.detected_patterns)


def test_security_scanner_safe_document():
    """Verify clean documentation returns SAFE and Ring 1."""
    scanner = DocumentSecurityScanner()

    safe_doc = (
        "# Attention Mechanism\n"
        "Self-attention computes dot products between query and key vectors.\n"
        "```python\ndef softmax(x):\n    return np.exp(x) / np.sum(np.exp(x))\n```\n"
    )

    report = scanner.scan_text(safe_doc, file_path="attention.md")
    assert report.sensitivity_level == SensitivityLevel.SAFE
    assert report.recommended_permission_ring == 1
    assert report.is_safe_to_index is True
    assert len(report.detected_patterns) == 0


def test_security_scanner_redaction():
    """Verify raw secrets are masked in redacted preview."""
    scanner = DocumentSecurityScanner()

    raw_text = "Here is my secret token: sk-1234567890abcdefghijklmnopqrstuvwxyz and password='secret123'"
    report = scanner.scan_text(raw_text, file_path="notes.txt")

    assert "sk-1234567890abcdefghijklmnopqrstuvwxyz" not in report.redacted_preview
    assert "[REDACTED_API_KEY]" in report.redacted_preview
    assert "[REDACTED_PASSWORD]" in report.redacted_preview


@pytest.mark.asyncio
async def test_security_scanner_db_recording(test_db: DatabaseManager):
    """Verify security reports are persisted to SQLite database."""
    scanner = DocumentSecurityScanner(db=test_db)

    raw_text = "contact me at developer@raj-os.org or call 555-123-4567"
    report = await scanner.scan_and_record(raw_text, file_path="contact.md")

    assert report.sensitivity_level == SensitivityLevel.PRIVATE
    assert report.recommended_permission_ring == 2

    # Check persistence in database
    db_report = await test_db.get_document_security_report("contact.md")
    assert db_report is not None
    assert db_report["sensitivity_level"] == "PRIVATE"
    assert db_report["permission_ring"] == 2


def test_document_watcher_file_creation_and_update(tmp_path: Path):
    """Verify DocumentWatcher detects new files and SHA256 modifications."""
    watcher = DocumentWatcher()
    watcher.register_watch_path(tmp_path)

    # 1. Initial scan with 1 file
    f1 = tmp_path / "notes.md"
    f1.write_text("# Note 1")

    changes1 = watcher.scan_changes()
    assert len(changes1.created) == 1
    assert changes1.created[0] == f1
    assert len(changes1.updated) == 0

    # 2. Re-scan without changes
    changes2 = watcher.scan_changes()
    assert changes2.has_changes is False

    # 3. Modify existing file
    f1.write_text("# Note 1 (Updated content with new ideas)")
    changes3 = watcher.scan_changes()
    assert len(changes3.updated) == 1
    assert changes3.updated[0] == f1
    assert len(changes3.created) == 0


def test_document_watcher_file_deletion(tmp_path: Path):
    """Verify DocumentWatcher detects deleted files."""
    watcher = DocumentWatcher()
    watcher.register_watch_path(tmp_path)

    f1 = tmp_path / "temp.txt"
    f1.write_text("temporary content")
    watcher.scan_changes()

    # Delete file
    f1.unlink()
    changes = watcher.scan_changes()
    assert len(changes.deleted) == 1
    assert str(f1.resolve()) in changes.deleted


@pytest.mark.asyncio
async def test_document_watcher_event_publishing(tmp_path: Path, test_db: DatabaseManager):
    """Verify DocumentWatcher dispatches lifecycle events through AutonomyEventBus."""
    bus = AutonomyEventBus(db=test_db)
    watcher = DocumentWatcher(db=test_db, event_bus=bus)
    watcher.register_watch_path(tmp_path)

    received_events = []

    async def _on_created(evt: AutonomyEvent):
        received_events.append(evt)

    bus.subscribe(EventType.DOCUMENT_CREATED, _on_created)

    f1 = tmp_path / "research.pdf"
    f1.write_text("PDF content simulation")

    changes = await watcher.scan_and_publish_events()
    assert len(changes.created) == 1
    assert len(received_events) == 1
    assert received_events[0].payload["file_name"] == "research.pdf"
