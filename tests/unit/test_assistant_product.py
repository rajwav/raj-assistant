"""End-to-End Productization & User Scenario Verification for RAJ Assistant v1.0."""

from pathlib import Path
import pytest

from apps.cli.main import RAJOSApp
from core.memory.database import DatabaseManager
from core.memory.models import MemoryCategory, StorageType
from core.router.types import ChatMessage, MessageRole


@pytest.mark.asyncio
async def test_assistant_startup_and_status(test_db: DatabaseManager):
    """Verify assistant starts up cleanly and status dashboard reports all subsystem health."""
    app = RAJOSApp(db_path=test_db.db_path)
    await app.startup()

    status_info = await app.display_assistant_status()
    assert status_info is not None
    assert "services" in status_info
    assert "LLM" in status_info["services"]
    assert "Memory" in status_info["services"]
    assert "Web" in status_info["services"]
    assert "Documents" in status_info["services"]
    assert "Voice" in status_info["services"]
    assert "Security" in status_info["services"]
    assert status_info["ready"] is True
    assert status_info["services"]["Memory"]["ok"] is True

    await app.shutdown()


@pytest.mark.asyncio
async def test_assistant_explicit_memory_persistence(test_db: DatabaseManager):
    """Verify explicit memory commands persist permanently and return visible confirmation."""
    app = RAJOSApp(db_path=test_db.db_path)
    await app.startup()

    # 1. Save Goal
    await app.process_query("remember that I want to build InnoSphere")
    # 2. Save Birthday
    await app.process_query("remember my birthday is 28/11/2004")
    # 3. Save Preference
    await app.process_query("save this: I prefer clean Python architecture and SQLite")

    # Verify directly in SQLite semantic_memory
    memories = await app.memory_lifecycle.list_memories(limit=10)
    contents = [m.content for m in memories]

    assert any("InnoSphere" in c for c in contents)
    assert any("28/11/2004" in c for c in contents)
    assert any("clean Python architecture" in c for c in contents)

    # Verify storage type is PERMANENT
    for m in memories:
        assert m.storage_type == StorageType.PERMANENT

    await app.shutdown()


@pytest.mark.asyncio
async def test_assistant_memory_recall(test_db: DatabaseManager):
    """Verify stored user memories are retrieved and injected into conversation context."""
    app = RAJOSApp(db_path=test_db.db_path)
    await app.startup()

    await app.process_query("remember that I want to build InnoSphere AI robotics")
    await app.process_query("remember my birthday is 28/11/2004")

    # Search memory via retrieval service
    results = await app.memory_retrieval_service.retrieve_relevant_context("What company am I building?", top_k=3)
    assert len(results) >= 1
    assert any("InnoSphere" in r.content for r in results)

    # Context assembler injection verification
    context = await app.context_assembler.assemble(
        user_query="What company am I building?",
        session_id=app.session_id,
    )
    assert "InnoSphere" in context.system_prompt
    assert "RELEVANT USER MEMORIES" in context.system_prompt

    await app.shutdown()


@pytest.mark.asyncio
async def test_assistant_natural_web_research(test_db: DatabaseManager):
    """Verify natural language research commands route to WebSearchEngine without falling through."""
    app = RAJOSApp(db_path=test_db.db_path)
    await app.startup()

    # Process natural research query
    await app.process_query("research the latest humanoid robotics developments")

    # Verify search history recorded in SQLite
    insights = await app.db.list_research_insights(limit=5)
    assert len(insights) >= 1
    assert "humanoid robotics" in insights[0]["query"].lower()
    sources_list = insights[0].get("sources_json") or insights[0].get("sources") or []
    assert len(sources_list) > 0

    await app.shutdown()


@pytest.mark.asyncio
async def test_assistant_provider_fallback_honesty(test_db: DatabaseManager):
    """Verify router handles unavailable providers honestly without fake responses."""
    app = RAJOSApp(db_path=test_db.db_path)
    await app.startup()

    # Query router with mock provider fallback
    messages = [ChatMessage(role=MessageRole.USER, content="Explain quantum computing")]
    resp = await app.router.generate(messages)

    assert resp is not None
    assert resp.content is not None
    # Verify response does not contain generic mock placeholder
    assert "Acknowledged. Processing request" not in resp.content

    await app.shutdown()


@pytest.mark.asyncio
async def test_assistant_destructive_action_protection(test_db: DatabaseManager):
    """Verify destructive actions require confirmation and obey security permission rings."""
    app = RAJOSApp(db_path=test_db.db_path)
    await app.startup()

    # Test proposal for destructive command
    orch_res = await app.orchestrator.orchestrate("delete file config/settings.yaml")
    assert orch_res is not None

    for prop in orch_res.proposals:
        if "delete" in prop.intent.lower() or "rm" in prop.intent.lower():
            assert prop.requires_user_confirmation is True or prop.permission_ring >= 3

    await app.shutdown()
