"""Unit tests for Phase 5.2: Personal Knowledge Brain & Learning Intelligence."""

import pytest
from core.knowledge import (
    ConceptNode,
    KnowledgeCategory,
    KnowledgeExtractor,
    KnowledgeGraph,
    KnowledgeMemorySync,
    KnowledgeRetriever,
    RelationshipType,
    SpacedReviewEngine,
)
from core.memory.database import DatabaseManager


@pytest.mark.asyncio
async def test_concept_creation_and_graph_linking(test_db: DatabaseManager):
    """Verify creating concepts and linking relationship edges in SQLite Knowledge Graph."""
    graph = KnowledgeGraph(test_db)

    # 1. Add Concepts
    c1 = await graph.add_concept(
        name="Transformers",
        category=KnowledgeCategory.AI_ML,
        summary="Self-attention neural network architecture.",
        key_takeaways=["Attention is all you need", "Multi-head attention"],
        mastery_level=0.75,
    )
    c2 = await graph.add_concept(
        name="Attention Mechanism",
        category=KnowledgeCategory.AI_ML,
        summary="Dynamic query-key dot product weights.",
        mastery_level=0.70,
    )

    assert c1.id.startswith("concept_")
    assert c1.name == "Transformers"
    assert c1.category == KnowledgeCategory.AI_ML

    # 2. Link concepts
    await graph.link_concepts(c1.name, c2.name, RelationshipType.PREREQUISITE_FOR)

    # 3. Retrieve relationships
    rel_c1 = await graph.get_related_concepts(c1.name)
    assert len(rel_c1) >= 1
    assert any(r.get("target_name") == "Attention Mechanism" for r in rel_c1)


def test_knowledge_extraction():
    """Verify KnowledgeExtractor parses learning statements into structured concepts and skills."""
    extractor = KnowledgeExtractor()

    # Statement 1: NumPy & Pandas
    r1 = extractor.extract("Remember I completed NumPy and Pandas for data manipulation")
    assert r1.category == KnowledgeCategory.DATA_ANALYSIS
    assert "NumPy" in r1.concepts
    assert "Pandas" in r1.concepts
    assert any("Data Analysis" in s for s in r1.skills_mastered)

    # Statement 2: Transformers in PyTorch
    r2 = extractor.extract("Learned Transformers and Attention Mechanism in PyTorch")
    assert r2.category == KnowledgeCategory.AI_ML
    assert "Transformers" in r2.concepts
    assert "Attention Mechanism" in r2.concepts
    assert "Deep Learning" in r2.related_to


@pytest.mark.asyncio
async def test_knowledge_retriever_query(test_db: DatabaseManager):
    """Verify KnowledgeRetriever returns matching concepts, neighbors, and context."""
    graph = KnowledgeGraph(test_db)
    await graph.add_concept(
        name="Transformers",
        category=KnowledgeCategory.AI_ML,
        summary="Self-attention based foundation models.",
        mastery_level=0.80,
    )
    await graph.add_concept(
        name="Attention Mechanism",
        category=KnowledgeCategory.AI_ML,
        summary="Scaled dot-product attention.",
    )
    await graph.link_concepts("Transformers", "Attention Mechanism", RelationshipType.RELATED_TO)

    retriever = KnowledgeRetriever(db=test_db, graph=graph)
    res = await retriever.retrieve_knowledge("Explain transformers architecture")

    assert res.primary_concept is not None
    assert res.primary_concept.name == "Transformers"
    assert "Attention Mechanism" in res.related_concepts
    assert "Self-attention" in res.learning_context_summary


@pytest.mark.asyncio
async def test_spaced_repetition_review_engine(test_db: DatabaseManager):
    """Verify SpacedReviewEngine interval progression and recall recording."""
    graph = KnowledgeGraph(test_db)
    c = await graph.add_concept(
        name="SQL Indexing",
        category=KnowledgeCategory.SYSTEM_DESIGN,
        mastery_level=0.60,
        review_interval_days=1,
    )

    engine = SpacedReviewEngine(db=test_db, graph=graph)

    # 1. Perfect Recall -> Interval Doubled (1d -> 2d), Mastery Increased
    updated = await engine.record_review(c.name, recall_quality=1.0)
    assert updated is not None
    assert updated.review_interval_days == 2
    assert updated.mastery_level >= 0.70

    # 2. Reset if recall failed
    forgotten = await engine.record_review(c.name, recall_quality=0.2)
    assert forgotten is not None
    assert forgotten.review_interval_days == 1


@pytest.mark.asyncio
async def test_knowledge_memory_sync(test_db: DatabaseManager):
    """Verify KnowledgeMemorySync creates permanent memory records for concepts and skills."""
    extractor = KnowledgeExtractor()
    sync = KnowledgeMemorySync(db=test_db)

    res = extractor.extract("Remember I completed NumPy and Pandas for data manipulation")
    await sync.sync_learning_result(res)

    # Verify SQLite semantic memory stored
    async with test_db._db.execute("SELECT * FROM semantic_memory WHERE source_type IN ('knowledge_sync', 'learning_sync', 'knowledge', 'procedural')") as cur:
        rows = await cur.fetchall()
        assert len(rows) >= 1
        contents = " ".join(r["content"] for r in rows)
        assert "NumPy" in contents or "Data Analysis" in contents
