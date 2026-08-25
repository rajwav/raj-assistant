"""Unit tests for RAJ OS Memory Recall Intelligence Layer and Retrieval Service (`tests/unit/test_memory_retrieval.py`)."""

import pytest

from core.context.assembler import ContextAssembler
from core.memory.database import DatabaseManager
from core.memory.extraction_service import MemoryExtractionService
from core.memory.lifecycle import MemoryLifecycleManager
from core.memory.models import MemoryCategory, StorageType
from core.memory.retrieval_service import MemoryRetrievalService


@pytest.mark.asyncio
async def test_birthday_recall(test_db: DatabaseManager):
    """Verify that identity and birthday queries recall user's birthday accurately."""
    lifecycle = MemoryLifecycleManager(test_db)
    retrieval = MemoryRetrievalService(test_db)

    # Seed memories directly into SQLite semantic_memory
    await lifecycle.create_memory(
        content="User's birthday is 28/nov/2004 and born in India",
        category=MemoryCategory.IDENTITY,
        storage_type=StorageType.PERMANENT,
        source_type="identity",
        is_explicit=True,
    )
    await lifecycle.create_memory(
        content="User prefers dark mode and minimalist aesthetics",
        category=MemoryCategory.PREFERENCE,
        storage_type=StorageType.PERMANENT,
        source_type="preference",
        is_explicit=True,
    )

    # Recall Query
    results = await retrieval.retrieve_relevant_context("When is my birthday?", top_k=3)

    assert len(results) >= 1
    top_memory = results[0]
    assert "28/nov/2004" in top_memory.content
    assert top_memory.category == "identity"
    assert top_memory.relevance_score > 0.30
    assert top_memory.confidence_score > 0.50

    # Verify context block formatting
    block = retrieval.format_context_block(results)
    assert "RELEVANT USER MEMORIES" in block
    assert "28/nov/2004" in block


@pytest.mark.asyncio
async def test_innosphere_goal_recall(test_db: DatabaseManager):
    """Verify that career/project/learning queries recall user's InnoSphere goal."""
    lifecycle = MemoryLifecycleManager(test_db)
    retrieval = MemoryRetrievalService(test_db)

    await lifecycle.create_memory(
        content="User is building an AI robotics company called InnoSphere",
        category=MemoryCategory.GOAL,
        storage_type=StorageType.PERMANENT,
        source_type="goal",
        is_explicit=True,
    )
    await lifecycle.create_memory(
        content="User is a CSE undergraduate student passionate about artificial intelligence",
        category=MemoryCategory.IDENTITY,
        storage_type=StorageType.PERMANENT,
        source_type="identity",
        is_explicit=True,
    )

    query = "Should I learn Rust or Python next for my company InnoSphere?"
    results = await retrieval.retrieve_relevant_context(query, top_k=3)

    assert len(results) >= 1
    innosphere_match = next((m for m in results if "InnoSphere" in m.content), None)
    assert innosphere_match is not None
    assert innosphere_match.category == "goal"
    assert innosphere_match.importance >= 0.90


@pytest.mark.asyncio
async def test_irrelevant_memory_filtering(test_db: DatabaseManager):
    """Verify irrelevant noise and unrelated memories are strictly filtered out."""
    lifecycle = MemoryLifecycleManager(test_db)
    retrieval = MemoryRetrievalService(test_db)

    # Seed unrelated memories
    await lifecycle.create_memory(
        content="User prefers espresso over cappuccino in the mornings",
        category=MemoryCategory.PREFERENCE,
        storage_type=StorageType.PERMANENT,
        source_type="preference",
        is_explicit=True,
    )
    await lifecycle.create_memory(
        content="Default PostgreSQL port is 5432 on localhost",
        category=MemoryCategory.KNOWLEDGE,
        storage_type=StorageType.TEMPORARY,
        source_type="knowledge",
    )

    # Query completely unrelated to coffee or PostgreSQL
    query = "Explain quantum superposition and Schrödinger's equation"
    results = await retrieval.retrieve_relevant_context(query, top_k=5, min_relevance=0.25)

    # Irrelevant memories must not be returned
    assert len(results) == 0
    assert retrieval.format_context_block(results) == ""


@pytest.mark.asyncio
async def test_ranking_by_importance(test_db: DatabaseManager):
    """Verify high-importance explicit memories rank ahead of generic low-importance facts."""
    retrieval = MemoryRetrievalService(test_db)

    # Insert low-importance generic fact
    await test_db.add_semantic_memory(
        memory_id="mem_generic_fact",
        content="Python is a widely used general-purpose programming language",
        source_type="knowledge",
        importance=0.35,
    )

    # Insert high-importance user preference
    await test_db.add_semantic_memory(
        memory_id="mem_user_pref",
        content="User explicitly prefers Python, FastAPI, and SQLite for backend architectures",
        source_type="preference",
        importance=0.95,
    )

    query = "What backend programming language and framework should we use for our backend?"
    results = await retrieval.retrieve_relevant_context(query, top_k=5)

    assert len(results) >= 2
    assert results[0].id == "mem_user_pref"
    assert results[0].importance == 0.95
    assert results[0].relevance_score > results[1].relevance_score


@pytest.mark.asyncio
async def test_chat_pipeline_context_injection(test_db: DatabaseManager):
    """Verify ContextAssembler injects retrieved memories into system prompt before LLM invocation."""
    lifecycle = MemoryLifecycleManager(test_db)
    extractor = MemoryExtractionService(db=test_db, lifecycle=lifecycle)

    # Seed via MemoryExtractionService natural language
    await extractor.process_and_save("remember my birthday is 28/nov/2004")
    await extractor.process_and_save("remember I want to build InnoSphere into an autonomous robotics company")
    await extractor.process_and_save("save this: I prefer FastAPI and clean architectural separation")

    assembler = ContextAssembler(db=test_db)

    # Turn 1: InnoSphere query
    context1 = await assembler.assemble(user_query="What are the next architectural steps for InnoSphere?")
    assert "RELEVANT USER MEMORIES" in context1.system_prompt
    assert "InnoSphere" in context1.system_prompt

    # Turn 2: Birthday query
    context2 = await assembler.assemble(user_query="Remind me what year I was born and my birthday")
    assert "RELEVANT USER MEMORIES" in context2.system_prompt
    assert "28/nov/2004" in context2.system_prompt


@pytest.mark.asyncio
async def test_memory_stats_and_search_dashboard(test_db: DatabaseManager):
    """Verify get_memory_stats and search_memories methods return complete metrics."""
    lifecycle = MemoryLifecycleManager(test_db)
    retrieval = MemoryRetrievalService(test_db)

    await lifecycle.create_memory("User wants to build InnoSphere AI robotics", category=MemoryCategory.GOAL, storage_type=StorageType.PERMANENT, source_type="goal", is_explicit=True)
    await lifecycle.create_memory("User prefers dark mode in terminal UI", category=MemoryCategory.PREFERENCE, storage_type=StorageType.PERMANENT, source_type="preference", is_explicit=True)
    await lifecycle.create_memory("User birthday is 28/nov/2004", category=MemoryCategory.IDENTITY, storage_type=StorageType.PERMANENT, source_type="identity", is_explicit=True)

    # Stats
    stats = await retrieval.get_memory_stats()
    assert stats["total_memories"] >= 3
    assert stats["permanent_count"] >= 3
    assert stats["goals_count"] >= 1
    assert stats["preferences_count"] >= 1
    assert stats["identity_count"] >= 1

    # Search
    search_res = await retrieval.search_memories("InnoSphere robotics", top_k=5)
    assert len(search_res) >= 1
    assert "InnoSphere" in search_res[0].content
