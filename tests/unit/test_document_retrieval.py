"""Unit tests for Phase 6.1.4: Document Retrieval, Indexing Pipeline, and Analyst Agent."""

from pathlib import Path
import pytest
from core.agents import AgentRegistry, DocumentAnalysisResult, DocumentAnalystAgent
from core.documents import (
    DocumentIndexer,
    DocumentMemorySync,
    DocumentRetriever,
    DocumentSearchResult,
)
from core.knowledge.graph import KnowledgeGraph
from core.memory.database import DatabaseManager
from core.memory.lifecycle import MemoryLifecycleManager


@pytest.mark.asyncio
async def test_document_indexing_pipeline(tmp_path: Path, test_db: DatabaseManager):
    """Verify DocumentIndexer parses, chunks, and creates FTS5 indexes."""
    indexer = DocumentIndexer(db=test_db)

    doc_file = tmp_path / "rag_architecture.md"
    doc_file.write_text(
        "# Retrieval Augmented Generation Architecture\n\n"
        "RAG combines vector databases and FTS5 search to inject context into LLMs.\n\n"
        "## Dense vs Sparse Retrieval\n\n"
        "Sparse retrieval relies on BM25 keyword matching while dense uses embedding vectors.\n"
    )

    res = await indexer.index_file(doc_file)
    assert res["status"] == "indexed"
    assert res["total_chunks"] >= 2
    assert res["permission_ring"] == 1

    # Verify SQLite DB tables
    doc_row = await test_db.get_indexed_document(res["document_id"])
    assert doc_row is not None
    assert doc_row["file_name"] == "rag_architecture.md"

    chunks = await test_db.get_document_chunks(res["document_id"])
    assert len(chunks) >= 2


@pytest.mark.asyncio
async def test_duplicate_hash_skipping(tmp_path: Path, test_db: DatabaseManager):
    """Verify DocumentIndexer skips unchanged files on subsequent runs."""
    indexer = DocumentIndexer(db=test_db)

    doc_file = tmp_path / "system_spec.md"
    doc_file.write_text("# Static System Specification\nUnchanged content.")

    res1 = await indexer.index_file(doc_file)
    assert res1["status"] == "indexed"

    res2 = await indexer.index_file(doc_file)
    assert res2["status"] == "skipped"
    assert res2["reason"] == "Hash unchanged"


@pytest.mark.asyncio
async def test_hybrid_document_retrieval(tmp_path: Path, test_db: DatabaseManager):
    """Verify DocumentRetriever applies hybrid scoring formula."""
    indexer = DocumentIndexer(db=test_db)
    retriever = DocumentRetriever(db=test_db)

    f1 = tmp_path / "attention.md"
    f1.write_text(
        "# Multi-Head Self Attention\n\n"
        "The attention mechanism allows neural networks to focus on different positions of sequence.\n\n"
        "Key formula: Attention(Q, K, V) = softmax(Q K^T / sqrt(d_k)) V.\n"
    )
    await indexer.index_file(f1)

    f2 = tmp_path / "database.md"
    f2.write_text(
        "# SQLite Optimization\n\n"
        "WAL mode and pragma settings optimize concurrent SQLite performance.\n"
    )
    await indexer.index_file(f2)

    # Search for attention
    results = await retriever.search("attention mechanism")
    assert len(results) >= 1
    assert results[0].file_name == "attention.md"
    assert results[0].relevance_score > 0.5
    assert "Attention" in results[0].content


@pytest.mark.asyncio
async def test_retrieve_context_token_bounding(tmp_path: Path, test_db: DatabaseManager):
    """Verify retrieve_context builds prompt strings within token constraints."""
    indexer = DocumentIndexer(db=test_db)
    retriever = DocumentRetriever(db=test_db)

    f1 = tmp_path / "briefing.md"
    f1.write_text("# Executive Briefing\nToday priorities: complete Document Intelligence engine.")
    await indexer.index_file(f1)

    ctx = await retriever.retrieve_context("Executive Briefing", max_tokens=200)
    assert "Relevant Indexed Document Context" in ctx
    assert "Executive Briefing" in ctx


@pytest.mark.asyncio
async def test_document_memory_sync_and_kg_linking(tmp_path: Path, test_db: DatabaseManager):
    """Verify DocumentMemorySync extracts concepts, populates KG, and links memory."""
    indexer = DocumentIndexer(db=test_db)

    f1 = tmp_path / "deep_learning.md"
    f1.write_text(
        "# Deep Learning Roadmap\n\n"
        "Mastering Convolutional Networks, Transformers, and Reinforcement Learning.\n"
    )
    res = await indexer.index_file(f1)

    # Verify link in document_memory_links
    links = await test_db.list_document_memory_links(res["document_id"])
    assert len(links) >= 1

    # Verify Knowledge Graph node creation
    graph = KnowledgeGraph(test_db)
    all_concepts = await graph.list_all_concepts()
    assert len(all_concepts) >= 1


@pytest.mark.asyncio
async def test_document_analyst_agent_reasoning(tmp_path: Path, test_db: DatabaseManager):
    """Verify DocumentAnalystAgent executes Q&A queries over indexed documents."""
    indexer = DocumentIndexer(db=test_db)
    retriever = DocumentRetriever(db=test_db)
    agent = DocumentAnalystAgent(retriever=retriever, db=test_db)

    f1 = tmp_path / "transformer_research.md"
    f1.write_text(
        "# Transformer Attention Paper\n\n"
        "Transformer architecture eliminates recurrence and relies entirely on self-attention mechanisms.\n"
    )
    await indexer.index_file(f1)

    result: DocumentAnalysisResult = await agent.execute("What eliminates recurrence in Transformers?")
    assert len(result.documents_consulted) >= 1
    assert "transformer_research.md" in result.documents_consulted
    assert len(result.key_findings) >= 1
    assert "Transformer architecture" in result.direct_answer


@pytest.mark.asyncio
async def test_batch_directory_indexing(tmp_path: Path, test_db: DatabaseManager):
    """Verify DocumentIndexer indexes multiple files across directories."""
    indexer = DocumentIndexer(db=test_db)

    (tmp_path / "doc1.md").write_text("# Doc 1 Content")
    (tmp_path / "doc2.txt").write_text("Doc 2 plain text notes")
    (tmp_path / "data.csv").write_text("col1,col2\nval1,val2\n")

    report = await indexer.index_directory(tmp_path)
    assert report["status"] == "completed"
    assert report["indexed_count"] >= 3

    all_docs = await test_db.list_indexed_documents()
    assert len(all_docs) >= 3
