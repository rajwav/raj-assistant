"""Data models for Multi-Format Document Understanding in RAJ OS."""

from enum import Enum
import time
import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    MARKDOWN = "markdown"
    TEXT = "text"
    CSV = "csv"
    JSON = "json"
    CODE = "code"
    NOTE = "note"
    WEB_PAGE = "web_page"
    UNKNOWN = "unknown"


class DocumentSection(BaseModel):
    """A distinct semantic section of a parsed document (e.g. Markdown heading or PDF page)."""

    header: str = "General"
    level: int = 1
    content: str
    page: Optional[int] = None
    code_blocks: List[str] = Field(default_factory=list)
    tables: List[str] = Field(default_factory=list)


class DocumentContent(BaseModel):
    """Structured, sanitized extraction output from any document format."""

    file_path: str
    file_name: str
    file_type: DocumentType
    title: str
    sections: List[DocumentSection] = Field(default_factory=list)
    raw_text: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)
    is_corrupted: bool = False
    error_message: Optional[str] = None
    parsed_at: float = Field(default_factory=time.time)


class ProcessedChunk(BaseModel):
    """A semantic text chunk with metadata for FTS5 indexing and retrieval."""

    id: str = Field(default_factory=lambda: f"chk_{uuid.uuid4().hex[:8]}")
    document_id: str
    chunk_index: int
    header_path: str = ""
    page: Optional[int] = None
    content: str
    token_count: int = 0
    metadata: Dict[str, Any] = Field(default_factory=dict)
