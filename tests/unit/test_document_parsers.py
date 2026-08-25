"""Unit tests for Phase 6.1.2: Multi-Format Document Understanding & Chunker."""

import io
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile
import zlib
import pytest
from core.documents import (
    CodeParser,
    CSVParser,
    DocxParser,
    DocumentContent,
    DocumentParserRegistry,
    DocumentType,
    JSONParser,
    MarkdownParser,
    PDFParser,
    ProcessedChunk,
    RecursiveSemanticChunker,
    TextParser,
)


@pytest.mark.asyncio
async def test_markdown_parser_hierarchy_and_code(tmp_path: Path):
    """Verify MarkdownParser extracts headings, code blocks, and tables."""
    md_file = tmp_path / "spec.md"
    md_file.write_text(
        "# Transformer Attention Architecture\n\n"
        "Introduction to self-attention.\n\n"
        "## Scaled Dot-Product Attention\n\n"
        "Formula computes query key dot products.\n\n"
        "```python\ndef attention(q, k, v):\n    return softmax(q @ k.T) @ v\n```\n\n"
        "| Matrix | Dimension |\n| --- | --- |\n| Q | d_k |\n| K | d_k |\n"
    )

    parser = MarkdownParser()
    assert parser.supports(md_file) is True

    doc = await parser.parse(md_file)
    assert doc.is_corrupted is False
    assert doc.file_type == DocumentType.MARKDOWN
    assert doc.title == "Transformer Attention Architecture"
    assert len(doc.sections) >= 2

    # Check code block extraction
    sec2 = doc.sections[1]
    assert "Scaled Dot-Product Attention" in sec2.header
    assert len(sec2.code_blocks) >= 1
    assert "def attention" in sec2.code_blocks[0]
    assert len(sec2.tables) >= 1


@pytest.mark.asyncio
async def test_pdf_parser_stream_extraction(tmp_path: Path):
    """Verify PDFParser extracts text streams from valid PDF structure."""
    pdf_file = tmp_path / "paper.pdf"
    # Construct minimal synthetic uncompressed PDF
    stream_content = b"BT /F1 12 Tf (Deep Learning & Sovereign Computing) Tj ET"
    pdf_bytes = (
        b"%PDF-1.4\n1 0 obj\n<< /Length 50 >>\nstream\n"
        + stream_content
        + b"\nendstream\nendobj\ntrailer\n<< >>\n%%EOF"
    )
    pdf_file.write_bytes(pdf_bytes)

    parser = PDFParser()
    assert parser.supports(pdf_file) is True

    doc = await parser.parse(pdf_file)
    assert doc.is_corrupted is False
    assert doc.file_type == DocumentType.PDF
    assert "Deep Learning" in doc.raw_text


@pytest.mark.asyncio
async def test_pdf_parser_corrupted_or_encrypted_handling(tmp_path: Path):
    """Verify PDFParser handles corrupted binaries and encrypted flags gracefully."""
    bad_file = tmp_path / "corrupted.pdf"
    bad_file.write_bytes(b"NOT_A_REAL_PDF_HEADER_JUST_RANDOM_BYTES")

    parser = PDFParser()
    doc = await parser.parse(bad_file)
    assert doc.is_corrupted is True
    assert "Invalid PDF signature" in doc.error_message

    enc_file = tmp_path / "encrypted.pdf"
    enc_file.write_bytes(b"%PDF-1.5\n<< /Encrypt 2 0 R >>\n%%EOF")
    doc_enc = await parser.parse(enc_file)
    assert doc_enc.metadata.get("encrypted") is True


@pytest.mark.asyncio
async def test_docx_parser_paragraphs_and_tables(tmp_path: Path):
    """Verify DocxParser parses Word archives using standard zipfile & XML."""
    docx_file = tmp_path / "report.docx"

    # Create synthetic docx zip package
    xml_doc = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body>'
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>System Architecture Review</w:t></w:r></w:p>'
        '<w:p><w:r><w:t>This document reviews RAJ OS Phase 6.</w:t></w:r></w:p>'
        '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Milestone</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Status</w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
        '</w:body></w:document>'
    )

    with zipfile.ZipFile(docx_file, "w") as zf:
        zf.writestr("word/document.xml", xml_doc)

    parser = DocxParser()
    assert parser.supports(docx_file) is True

    doc = await parser.parse(docx_file)
    assert doc.is_corrupted is False
    assert doc.file_type == DocumentType.DOCX
    assert doc.title == "System Architecture Review"
    assert "This document reviews RAJ OS Phase 6." in doc.raw_text
    assert "[Table Data]" in doc.raw_text


@pytest.mark.asyncio
async def test_docx_parser_corrupted_archive(tmp_path: Path):
    """Verify DocxParser handles invalid zip archives without crashing."""
    corrupted_docx = tmp_path / "broken.docx"
    corrupted_docx.write_bytes(b"garbage_non_zip_data")

    parser = DocxParser()
    doc = await parser.parse(corrupted_docx)
    assert doc.is_corrupted is True
    assert "not a valid zip package" in doc.error_message


@pytest.mark.asyncio
async def test_text_parser_paragraphs(tmp_path: Path):
    """Verify TextParser structures plain notes."""
    txt_file = tmp_path / "journal.txt"
    txt_file.write_text(
        "First reflection paragraph discussing sovereign AI architecture.\n\n"
        "Second reflection paragraph on executive daily planning efficiency."
    )

    parser = TextParser()
    assert parser.supports(txt_file) is True

    doc = await parser.parse(txt_file)
    assert doc.is_corrupted is False
    assert len(doc.sections) == 2


@pytest.mark.asyncio
async def test_csv_parser_columns_and_preview(tmp_path: Path):
    """Verify CSVParser generates markdown tables and schema summaries."""
    csv_file = tmp_path / "metrics.csv"
    csv_file.write_text("model,latency_ms,cost_per_1k\nqwen2.5:3b,120,0.0\nqwen2.5:7b,280,0.0\n")

    parser = CSVParser()
    assert parser.supports(csv_file) is True

    doc = await parser.parse(csv_file)
    assert doc.is_corrupted is False
    assert doc.metadata["total_records"] == 2
    assert "Columns: model, latency_ms, cost_per_1k" in doc.raw_text


@pytest.mark.asyncio
async def test_json_and_yaml_parser(tmp_path: Path):
    """Verify JSONParser formats JSON and YAML structures."""
    json_file = tmp_path / "config.json"
    json_file.write_text('{"app": "RAJ OS", "version": "0.3.0", "active_phase": 6.1}')

    parser = JSONParser()
    assert parser.supports(json_file) is True

    doc = await parser.parse(json_file)
    assert doc.is_corrupted is False
    assert "active_phase" in doc.raw_text


@pytest.mark.asyncio
async def test_code_parser_python_ast(tmp_path: Path):
    """Verify CodeParser extracts classes, methods, and functions via AST."""
    py_file = tmp_path / "neural_net.py"
    py_file.write_text(
        '"""Neural Network Module for Deep Learning."""\n\n'
        'class TransformerLayer:\n'
        '    """Attention Transformer Layer."""\n'
        '    def forward(self, x):\n'
        '        return x\n\n'
        'def compute_loss(y_true, y_pred):\n'
        '    """Computes cross-entropy loss."""\n'
        '    return 0.0\n'
    )

    parser = CodeParser()
    assert parser.supports(py_file) is True

    doc = await parser.parse(py_file)
    assert doc.is_corrupted is False
    assert doc.file_type == DocumentType.CODE
    assert any("Class TransformerLayer" in s.header for s in doc.sections)
    assert any("Function def compute_loss" in s.header for s in doc.sections)


@pytest.mark.asyncio
async def test_document_parser_registry(tmp_path: Path):
    """Verify DocumentParserRegistry routes different file extensions automatically."""
    registry = DocumentParserRegistry()

    f_md = tmp_path / "doc.md"
    f_md.write_text("# Test Document")
    doc_md = await registry.parse_file(f_md)
    assert doc_md.file_type == DocumentType.MARKDOWN

    f_py = tmp_path / "script.py"
    f_py.write_text("print('hello')")
    doc_py = await registry.parse_file(f_py)
    assert doc_py.file_type == DocumentType.CODE


def test_recursive_semantic_chunker():
    """Verify RecursiveSemanticChunker respects token boundaries and preserves headers."""
    chunker = RecursiveSemanticChunker(target_chunk_tokens=50, overlap_tokens=10)

    # Long text with multiple paragraphs and code block
    long_text = (
        "Paragraph one discussing the fundamental mechanics of attention in modern deep learning models.\n\n"
        "Paragraph two continuing the explanation of self-attention mechanisms and query-key matrix multiplication.\n\n"
        "```python\ndef self_attention(q, k, v):\n    return softmax(q @ k.T) @ v\n```\n\n"
        "Paragraph three wrapping up the section with performance considerations and scaling."
    )

    doc = DocumentContent(
        file_path="/tmp/attention.md",
        file_name="attention.md",
        file_type=DocumentType.MARKDOWN,
        title="Attention Mechanism",
        raw_text=long_text,
    )

    chunks = chunker.chunk_document(doc, document_id="doc_123")
    assert len(chunks) >= 2
    for c in chunks:
        assert c.document_id == "doc_123"
        assert c.token_count > 0
        assert "Attention Mechanism" in c.header_path
