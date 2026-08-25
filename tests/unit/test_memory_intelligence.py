"""Unit tests for Cognitive Memory Intelligence (Extraction, Storage, Retrieval, Pruning)."""

import pytest
from core.context.assembler import ContextAssembler
from core.memory.database import DatabaseManager
from core.memory.extractor import MemoryCategory, MemoryExtractor
from core.memory.memory_manager import MemoryManager
from core.memory.pruner import MemoryPruner
from core.memory.retriever import MemoryRetriever


def test_memory_extraction_heuristics():
    extractor = MemoryExtractor()

    # 1. Preference
    m1 = extractor.extract_from_text("I prefer using FastAPI and SQLite for backend microservices.")
    assert len(m1) >= 1
    assert m1[0].category == MemoryCategory.PREFERENCE
    assert m1[0].importance_score >= 0.85

    # 2. Decision
    m2 = extractor.extract_from_text("We decided to use asynchronous event bus for inter-agent communication.")
    assert len(m2) >= 1
    assert m2[0].category == MemoryCategory.DECISION
    assert m2[0].importance_score >= 0.80

    # 3. Fact
    m3 = extractor.extract_from_text("Remember that the master deployment port is 8000.")
    assert len(m3) >= 1
    assert m3[0].category == MemoryCategory.FACT

    # 4. Project
    m4 = extractor.extract_from_text("The project is RAJ OS autonomous personal computing engine.")
    assert len(m4) >= 1
    assert m4[0].category == MemoryCategory.PROJECT


@pytest.mark.asyncio
async def test_memory_storage_and_retrieval(test_db: DatabaseManager):
    mgr = MemoryManager(test_db)

    # Store sample memories
    await mgr.store_memory("RAJ OS is an autonomous personal AI operating system", category="fact", importance=0.85)
    await mgr.store_memory("The user prefers strict Python type hints and Pydantic v2", category="preference", importance=0.95)
    await mgr.store_memory("Unrelated cooking recipe for sourdough bread", category="fact", importance=0.40)

    # Query matching memories
    results = await mgr.retrieve_relevant("How should I write Python code for RAJ OS?", top_k=2)

    assert len(results) >= 1
    # Top result should be the type hints / python preference or RAJ OS fact
    contents = [r.content for r in results]
    assert any("Python" in c for c in contents)
    assert not any("sourdough" in c for c in contents)


def test_exponential_decay_retention_scoring(test_db: DatabaseManager):
    pruner = MemoryPruner(test_db, default_lambda=0.1)

    # Day 0: Full retention
    r0 = pruner.compute_retention_score(initial_importance=0.8, days_elapsed=0.0)
    assert r0 == 0.8

    # Day 10: Decayed retention R = 0.8 * exp(-0.1 * 10) = 0.8 * exp(-1) = 0.2943
    r10 = pruner.compute_retention_score(initial_importance=0.8, days_elapsed=10.0)
    assert 0.25 <= r10 <= 0.32

    # Critical preference (importance >= 0.90): minimal decay protection
    r_crit = pruner.compute_retention_score(initial_importance=0.95, days_elapsed=10.0)
    assert r_crit >= 0.90  # Protected from standard decay


@pytest.mark.asyncio
async def test_memory_manager_process_turn_and_context_injection(test_db: DatabaseManager):
    mgr = MemoryManager(test_db)
    assembler = ContextAssembler(db=test_db)

    # Process turn where user shares a preference
    user_msg = "I prefer using rich tables for CLI status output."
    assistant_msg = "Understood. I will always format CLI status using rich tables."

    extracted = await mgr.process_turn(user_msg, assistant_msg)
    assert len(extracted) >= 1
    assert extracted[0].category == MemoryCategory.PREFERENCE

    # Query context assembler with relevant query
    context = await assembler.assemble("Display the system status table")
    assert context.system_prompt != ""
    assert "rich tables" in context.system_prompt
