"""Unit tests for Phase 6.1.5: Document Intelligence CLI & REPL User Interface."""

from pathlib import Path
import pytest
from apps.cli.main import RAJOSApp
from apps.cli.ui import (
    print_document_ask_result,
    print_document_dashboard,
    print_document_index_result,
    print_document_search_results,
)
from core.agents.models import DocumentAnalysisResult
from core.documents.retriever import DocumentSearchResult
from core.memory.database import DatabaseManager


@pytest.fixture
def test_app(tmp_path: Path):
    """Create a standalone RAJOSApp instance with an isolated database."""
    db_file = tmp_path / "test_cli_raj.db"
    app = RAJOSApp(db_path=db_file)
    return app


@pytest.mark.asyncio
async def test_cli_index_file_and_directory(test_app: RAJOSApp, tmp_path: Path):
    """Verify CLI indexing methods for single files and directories."""
    await test_app.startup()

    # 1. Index Single File
    f1 = tmp_path / "research_paper.md"
    f1.write_text("# Deep Learning Transformers\nAttention mechanisms provide parallel sequence processing.")

    res_file = await test_app.index_document_path(str(f1))
    assert res_file["status"] == "indexed"
    assert res_file["file_name"] == "research_paper.md"
    assert res_file["total_chunks"] >= 1

    # 2. Index Directory
    sub_dir = tmp_path / "notes"
    sub_dir.mkdir()
    (sub_dir / "note1.txt").write_text("Note 1: Memory optimization in SQLite.")
    (sub_dir / "note2.csv").write_text("key,value\nmodel,gemini\n")

    res_dir = await test_app.index_document_path(str(sub_dir))
    assert res_dir["status"] == "completed"
    assert res_dir["indexed_count"] == 2

    await test_app.shutdown()


@pytest.mark.asyncio
async def test_cli_search_documents(test_app: RAJOSApp, tmp_path: Path):
    """Verify CLI search_documents queries hybrid index and returns ranked results."""
    await test_app.startup()

    f1 = tmp_path / "ai_agents.md"
    f1.write_text("# Multi-Agent Architecture\nSpecialized worker subagents coordinated by a single brain orchestrator.")
    await test_app.index_document_path(str(f1))

    results = await test_app.search_documents("worker subagents")
    assert len(results) >= 1
    assert results[0].file_name == "ai_agents.md"
    assert results[0].relevance_score > 0.5

    await test_app.shutdown()


@pytest.mark.asyncio
async def test_cli_ask_documents(test_app: RAJOSApp, tmp_path: Path):
    """Verify CLI ask_documents delegates to DocumentAnalystAgent and formats synthesis."""
    await test_app.startup()

    f1 = tmp_path / "consensus.md"
    f1.write_text("# Distributed Consensus\nRaft achieves consensus via leader election and log replication.")
    await test_app.index_document_path(str(f1))

    res: DocumentAnalysisResult = await test_app.ask_documents("How does Raft achieve consensus?")
    assert len(res.documents_consulted) >= 1
    assert "consensus.md" in res.documents_consulted
    assert "Raft" in res.direct_answer

    await test_app.shutdown()


@pytest.mark.asyncio
async def test_cli_display_document_dashboard(test_app: RAJOSApp, tmp_path: Path):
    """Verify Document Brain dashboard renders catalog metrics cleanly without errors."""
    await test_app.startup()

    f1 = tmp_path / "doc1.md"
    f1.write_text("# Overview\nRAJ OS Document Brain dashboard test.")
    await test_app.index_document_path(str(f1))

    # Should execute without throwing any exception
    await test_app.display_document_dashboard()

    await test_app.shutdown()


@pytest.mark.asyncio
async def test_repl_document_commands(test_app: RAJOSApp, tmp_path: Path):
    """Verify REPL slash commands: /doc index, /doc search, /doc ask, and /docs."""
    await test_app.startup()

    f1 = tmp_path / "sovereign_ai.md"
    f1.write_text("# Sovereign AI\nLocal execution guarantees privacy and independence from cloud monopolies.")

    # 1. /doc index
    await test_app.handle_command(f"/doc index {str(f1)}")

    # 2. /doc search
    await test_app.handle_command("/doc search sovereign")

    # 3. /doc ask
    await test_app.handle_command("/doc ask What is sovereign AI?")

    # 4. /docs
    await test_app.handle_command("/docs")

    await test_app.shutdown()


def test_ui_rendering_helpers():
    """Verify Rich UI renderers format objects without runtime errors."""
    # Test index result render
    print_document_index_result({
        "status": "indexed",
        "file_name": "test.md",
        "total_chunks": 4,
        "sensitivity": "SAFE",
        "permission_ring": 1,
    })

    # Test search result render
    sample_res = [
        DocumentSearchResult(
            chunk_id="chk_1",
            document_id="doc_1",
            file_name="test.md",
            title="Overview",
            header_path="Section 1",
            content="Sample chunk content for UI verification.",
            relevance_score=0.92,
        )
    ]
    print_document_search_results("test query", sample_res)

    # Test ask result render
    sample_analysis = DocumentAnalysisResult(
        query="Explain RAJ OS",
        documents_consulted=["architecture.md"],
        key_findings=["Single orchestrator model."],
        synthesis="Synthesized result.",
        direct_answer="RAJ OS is a personal AI OS.",
        relevance_score=0.95,
    )
    print_document_ask_result(sample_analysis)

    # Test dashboard render
    print_document_dashboard({
        "total_documents": 1,
        "total_chunks": 4,
        "total_concepts": 2,
        "sensitive_documents": 0,
        "recent_documents": [{
            "file_name": "test.md",
            "file_type": "markdown",
            "total_chunks": 4,
            "permission_ring": 1,
            "is_sensitive": False,
            "indexed_at": "2026-08-20 00:00:00",
        }],
    })
