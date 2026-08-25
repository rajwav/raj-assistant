"""Unit tests for RAJ OS Memory Extraction Service and Explicit Memory Intent Handling."""

import pytest

from core.memory.database import DatabaseManager
from core.memory.extraction_service import MemoryExtractionService
from core.memory.lifecycle import MemoryLifecycleManager
from core.memory.models import MemoryCategory, StorageType
from apps.cli.main import RAJOSApp


def test_memory_intent_detection():
    """Verify MemoryExtractionService correctly detects explicit memory commands."""
    service = MemoryExtractionService()

    # 1. 'remember' trigger
    assert service.detect_memory_intent("remember my birthday is 28/nov/2004") is True
    assert service.detect_memory_intent("remember that I want to build InnoSphere") is True
    assert service.detect_memory_intent("please remember: always use SQLite WAL mode") is True

    # 2. 'save this' trigger
    assert service.detect_memory_intent("save this: I prefer FastAPI over Flask") is True
    assert service.detect_memory_intent("save to memory: my primary IDE is VS Code") is True

    # 3. 'don't forget' trigger
    assert service.detect_memory_intent("don't forget that my goal is to launch RAJ OS") is True
    assert service.detect_memory_intent("dont forget my anniversary is on June 15") is True

    # 4. 'my goal is' / 'I prefer'
    assert service.detect_memory_intent("my goal is to build an autonomous AI operating system") is True
    assert service.detect_memory_intent("I prefer dark mode in terminal UI") is True

    # 5. Non-memory generic prompts
    assert service.detect_memory_intent("What is the weather today in Tokyo?") is False
    assert service.detect_memory_intent("Write a python script to parse CSV") is False


def test_extract_remember_birthday():
    """Verify birthday command extraction and IDENTITY category assignment."""
    service = MemoryExtractionService()
    item = service.extract_memory("remember my birthday is 28/nov/2004")

    assert item is not None
    assert "birthday is 28/nov/2004" in item.content.lower()
    assert item.category == MemoryCategory.IDENTITY
    assert item.storage_type == StorageType.PERMANENT
    assert item.importance >= 0.90


def test_extract_remember_goal():
    """Verify goal command extraction and GOAL category assignment."""
    service = MemoryExtractionService()
    item = service.extract_memory("remember I want to build InnoSphere into an AI company")

    assert item is not None
    assert "InnoSphere" in item.content
    assert item.category == MemoryCategory.GOAL
    assert item.storage_type == StorageType.PERMANENT
    assert item.importance >= 0.90


def test_extract_remember_preference():
    """Verify preference command extraction and PREFERENCE category assignment."""
    service = MemoryExtractionService()
    item = service.extract_memory("save this: I prefer Python, FastAPI, and SQLite")

    assert item is not None
    assert "FastAPI" in item.content
    assert item.category == MemoryCategory.PREFERENCE
    assert item.storage_type == StorageType.PERMANENT
    assert item.importance >= 0.90


@pytest.mark.asyncio
async def test_process_and_save_end_to_end(test_db: DatabaseManager):
    """Verify process_and_save persists permanent memories and returns confirmation."""
    lifecycle = MemoryLifecycleManager(test_db)
    service = MemoryExtractionService(db=test_db, lifecycle=lifecycle)

    # 1. Remember Birthday
    res1 = await service.process_and_save("remember my birthday is 28/nov/2004")
    assert res1 is not None
    item1, confirm1 = res1
    assert "Saved to permanent memory" in confirm1
    assert item1.category == MemoryCategory.IDENTITY

    # 2. Remember Goal
    res2 = await service.process_and_save("don't forget that my goal is to launch InnoSphere")
    assert res2 is not None
    item2, confirm2 = res2
    assert "Saved to permanent memory" in confirm2
    assert item2.category == MemoryCategory.GOAL

    # 3. Remember Preference
    res3 = await service.process_and_save("save this: I prefer dark mode and clean architecture")
    assert res3 is not None
    item3, confirm3 = res3
    assert "Saved to permanent memory" in confirm3
    assert item3.category == MemoryCategory.PREFERENCE

    # Verify SQLite database storage
    stored_memories = await lifecycle.list_memories(limit=10)
    assert len(stored_memories) >= 3
    contents = [m.content.lower() for m in stored_memories]
    assert any("28/nov/2004" in c for c in contents)
    assert any("innosphere" in c for c in contents)
    assert any("dark mode" in c for c in contents)


@pytest.mark.asyncio
async def test_rajos_app_handle_input_memory_interception(test_db: DatabaseManager):
    """Verify RAJOSApp.process_query intercepts explicit memory commands before LLM streaming."""
    app = RAJOSApp(db_path=test_db.db_path)
    await app.startup()

    await app.process_query("remember my birthday is 28/nov/2004")

    # Verify memory is saved in DB
    memories = await app.memory_lifecycle.list_memories(limit=5)
    assert len(memories) >= 1
    assert any("28/nov/2004" in m.content for m in memories)

    await app.shutdown()
