"""Unit tests for Milestone 3.6: Self Identity, Memory Retrieval & Reflection Layer."""

import pytest
from core.context.identity_context import IdentityContextBuilder, IdentityProfile
from core.memory.database import DatabaseManager
from core.memory.identity import (
    IdentityIntent,
    IdentityIntentDetector,
    WeightedIdentityMemoryRetriever,
)
from core.reflection import ReflectionEngine, ReflectionType


def test_identity_detection():
    """Verify IdentityIntentDetector classifies self-identity and reflection queries."""
    detector = IdentityIntentDetector()

    # 1. Who am I? (User Identity)
    i1, c1 = detector.detect("Who am I?")
    assert i1 in (IdentityIntent.IDENTITY_USER, IdentityIntent.IDENTITY_QUERY)
    assert c1 >= 0.90

    # 1b. Who are you? (System Identity)
    isys, csys = detector.detect("Who are you?")
    assert isys == IdentityIntent.IDENTITY_SYSTEM
    assert csys >= 0.90

    # 1c. Explain yourself (System Identity)
    isys2, csys2 = detector.detect("Explain yourself and what is RAJ OS")
    assert isys2 == IdentityIntent.IDENTITY_SYSTEM
    assert csys2 >= 0.90

    # 2. What are my goals?
    i2, c2 = detector.detect("What are my goals?")
    assert i2 == IdentityIntent.GOALS_QUERY
    assert c2 >= 0.88

    # 3. What am I building?
    i3, c3 = detector.detect("What am I building right now?")
    assert i3 == IdentityIntent.PROJECTS_QUERY
    assert c3 >= 0.88

    # 4. Remember my preferences
    i4, c4 = detector.detect("Remember my preferences for Python and SQLite")
    assert i4 == IdentityIntent.PREFERENCES_QUERY
    assert c4 >= 0.90

    # 5. Why did you recommend...
    i5, c5 = detector.detect("Why did you recommend Docker instead of Kubernetes?")
    assert i5 == IdentityIntent.REFLECTION_QUERY
    assert c5 >= 0.90

    # 6. Generic task
    i6, c6 = detector.detect("Build a fibonacci calculator")
    assert i6 == IdentityIntent.GENERIC_QUERY
    assert c6 == 0.0


@pytest.mark.asyncio
async def test_memory_retrieval(test_db: DatabaseManager):
    """Verify WeightedIdentityMemoryRetriever ranks identity memories using weighted scoring."""
    from core.memory.lifecycle import MemoryLifecycleManager
    from core.memory.models import MemoryCategory, StorageType

    lifecycle = MemoryLifecycleManager(test_db)
    await lifecycle.create_memory(
        content="Raj is building InnoSphere and loves autonomous AI systems with Python and FastAPI.",
        category=MemoryCategory.IDENTITY,
        storage_type=StorageType.PERMANENT,
        is_explicit=True,
    )
    await lifecycle.create_memory(
        content="The weather today in San Francisco is sunny and 68 degrees.",
        category=MemoryCategory.TEMPORARY,
        storage_type=StorageType.TEMPORARY,
    )

    retriever = WeightedIdentityMemoryRetriever(db=test_db)
    results = await retriever.retrieve_identity_memories("Who am I?", limit=5)

    assert len(results) >= 1
    top = results[0]
    assert "InnoSphere" in top["content"] or "Raj" in top["content"]
    assert top["relevance_score"] > 0.40


@pytest.mark.asyncio
async def test_identity_context_generation(test_db: DatabaseManager):
    """Verify IdentityContextBuilder synthesizes profile, goals, workspace, and principles."""
    await test_db.create_goal("goal_ai_os", "Launch RAJ OS Self Identity Core", "Personal AI OS", priority=10)
    
    builder = IdentityContextBuilder(db=test_db)
    profile: IdentityProfile = await builder.build_identity_profile("Who am I?")

    assert profile.user_name == "Raj"
    assert "AI Systems Architect" in profile.role
    assert len(profile.active_goals) >= 1
    assert any("Launch RAJ OS Self Identity Core" in g for g in profile.active_goals)
    assert any("RAJ OS" in p for p in profile.current_projects)
    assert profile.technical_preferences.get("primary_language") == "Python"

    # Context String check
    ctx_str = await builder.build_identity_context_string("Who am I?")
    assert "### RAJ PROFILE & IDENTITY CONTEXT" in ctx_str
    assert "Raj" in ctx_str
    assert "Active Strategic Goals" in ctx_str


@pytest.mark.asyncio
async def test_personal_answer_generation(test_db: DatabaseManager):
    """Verify ReflectionEngine produces personalized reflection answers without generic fallback."""
    await test_db.create_goal("goal_innosphere", "Build InnoSphere Startup", "Founder mission", priority=10)

    engine = ReflectionEngine(db=test_db)

    # 1. Answer "Who am I?"
    r1 = await engine.reflect("Who am I?")
    assert r1.reflection_type == ReflectionType.IDENTITY
    assert "Raj" in r1.direct_answer
    assert "AI Systems Architect" in r1.direct_answer
    assert len(r1.relevant_goals) >= 1

    # 2. Answer "What are my goals?"
    r2 = await engine.reflect("What are my goals?")
    assert r2.reflection_type == ReflectionType.IDENTITY
    assert "Build InnoSphere Startup" in r2.direct_answer

    # 3. Answer "Why did you recommend Docker instead of Kubernetes?"
    r3 = await engine.reflect("Why did you recommend Docker instead of Kubernetes?")
    assert r3.reflection_type == ReflectionType.DECISION_RETROSPECTIVE
    assert "Docker" in r3.direct_answer
    assert "Kubernetes" in r3.direct_answer
    assert "velocity" in r3.direct_answer.lower() or "complexity" in r3.direct_answer.lower()

    # 4. Answer "What should I focus on next?"
    r4 = await engine.reflect("What should I focus on next?")
    assert r4.reflection_type == ReflectionType.STRATEGIC_NEXT_STEPS
    assert "focus" in r4.direct_answer.lower()

    # 5. Answer "Who are you?" (System Identity)
    r5 = await engine.reflect("Who are you?")
    assert r5.reflection_type == ReflectionType.IDENTITY
    assert "RAJ OS" in r5.direct_answer
    assert "Personal Intelligence Operating System" in r5.direct_answer
    assert "You are Raj" not in r5.direct_answer
