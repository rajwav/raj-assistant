"""Unit tests for Milestone 2.5: Intelligent Memory Lifecycle Engine."""

from datetime import datetime, timedelta, timezone
import pytest
from core.memory.classifier import MemoryClassifier
from core.memory.database import DatabaseManager
from core.memory.lifecycle import MemoryLifecycleManager
from core.memory.models import MemoryCategory, MemoryItem, StorageType
from core.memory.override import MemoryOverrideEngine, OverrideAction


def test_memory_classifier_8_categories():
    classifier = MemoryClassifier()

    # 1. Identity
    c1, s1, conf1 = classifier.classify("My role is Founder and AI Systems Architect.")
    assert c1 == MemoryCategory.IDENTITY
    assert s1 == StorageType.PERMANENT
    assert conf1 >= 0.90

    # 2. Preference
    c2, s2, conf2 = classifier.classify("I prefer strict type annotations and Pydantic v2.")
    assert c2 == MemoryCategory.PREFERENCE
    assert s2 == StorageType.PERMANENT
    assert conf2 >= 0.90

    # 3. Goal
    c3, s3, conf3 = classifier.classify("My goal is to achieve sub-second local automation loops.")
    assert c3 == MemoryCategory.GOAL
    assert s3 == StorageType.PERMANENT

    # 4. Project
    c4, s4, conf4 = classifier.classify("The project repo is RAJ OS autonomous personal computing engine.")
    assert c4 == MemoryCategory.PROJECT
    assert s4 == StorageType.PERMANENT

    # 5. Knowledge
    c5, s5, conf5 = classifier.classify("FastAPI uses Pydantic for request validation.")
    assert c5 == MemoryCategory.KNOWLEDGE
    assert s5 == StorageType.PERMANENT

    # 6. Procedural
    c6, s6, conf6 = classifier.classify("Steps to compile: first run pytest, after that execute make backup.")
    assert c6 == MemoryCategory.PROCEDURAL
    assert s6 == StorageType.PROCEDURAL

    # 7. Temporary
    c7, s7, conf7 = classifier.classify("Just for today, keep the debug logs enabled.")
    assert c7 == MemoryCategory.TEMPORARY
    assert s7 == StorageType.TEMPORARY

    # 8. Ignore
    c8, s8, conf8 = classifier.classify("ok")
    assert c8 == MemoryCategory.IGNORE


def test_expiry_handling():
    now = datetime.now(timezone.utc)

    # 1. Expired item (1 hour in the past)
    past_ts = (now - timedelta(hours=1)).isoformat()
    expired_item = MemoryItem(content="Old token", expires_at=past_ts)
    assert expired_item.is_expired() is True

    # 2. Non-expired item (24 hours in the future)
    future_ts = (now + timedelta(hours=24)).isoformat()
    active_item = MemoryItem(content="Active token", expires_at=future_ts)
    assert active_item.is_expired() is False

    # 3. Permanent item (no expiry)
    perm_item = MemoryItem(content="Permanent rule")
    assert perm_item.is_expired() is False


@pytest.mark.asyncio
async def test_memory_lifecycle_promotion_demotion_reinforce(test_db: DatabaseManager):
    lifecycle = MemoryLifecycleManager(test_db)

    # 1. Create a memory
    item = await lifecycle.create_memory(
        content="We decided to use aiosqlite for database concurrency.",
        category=MemoryCategory.PROJECT,
        storage_type=StorageType.PERMANENT,
    )
    assert item.id is not None
    assert item.importance >= 0.70

    # 2. Promote memory
    promoted = await lifecycle.promote(item.id)
    assert promoted is not None
    assert promoted.importance == 1.0

    # 3. Demote memory
    demoted = await lifecycle.demote(item.id, new_importance=0.35)
    assert demoted is not None
    assert demoted.importance == 0.35

    # 4. Reinforce memory
    reinforced = await lifecycle.reinforce(item.id, boost=0.10)
    assert reinforced is not None
    assert reinforced.importance == 0.45
    assert reinforced.access_count >= 1

    # 5. Delete memory
    deleted = await lifecycle.delete_memory(item.id)
    assert deleted is True
    assert await lifecycle.get_memory_by_id(item.id) is None


@pytest.mark.asyncio
async def test_user_memory_overrides(test_db: DatabaseManager):
    lifecycle = MemoryLifecycleManager(test_db)
    override_engine = MemoryOverrideEngine(lifecycle)

    # 1. Remember permanently
    r1 = await override_engine.execute_override("Remember permanently: Always use snake_case for Python function names")
    assert r1.success is True
    assert r1.action == OverrideAction.REMEMBER_PERMANENT
    assert "Permanently" in r1.message or "permanently" in r1.message

    # 2. Remember temporarily
    r2 = await override_engine.execute_override("Remember temporarily: Staging API key is temp_key_abc123")
    assert r2.success is True
    assert r2.action == OverrideAction.REMEMBER_TEMPORARY
    assert r2.memory_item is not None
    assert r2.memory_item.expires_at is not None

    # 3. Verify retrieval
    mems = await lifecycle.list_memories()
    contents = [m.content for m in mems]
    assert any("snake_case" in c for c in contents)
    assert any("temp_key_abc123" in c for c in contents)

    # 4. Memory shift
    r3 = await override_engine.execute_override("Memory shift: change temp_key_abc123 to prod_key_xyz999")
    assert r3.success is True
    assert r3.action == OverrideAction.UPDATE

    updated_mems = await lifecycle.list_memories()
    updated_contents = [m.content for m in updated_mems]
    assert not any("temp_key_abc123" in c for c in updated_contents)
    assert any("prod_key_xyz999" in c for c in updated_contents)

    # 5. Forget
    r4 = await override_engine.execute_override("Forget this: prod_key_xyz999")
    assert r4.success is True
    assert r4.action == OverrideAction.FORGET

    final_mems = await lifecycle.list_memories()
    final_contents = [m.content for m in final_mems]
    assert not any("prod_key_xyz999" in c for c in final_contents)
