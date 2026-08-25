"""Multi-format parser registry and document parser implementations."""

import logging
from pathlib import Path
from typing import List, Optional
from ..models import DocumentContent, DocumentType
from .base import BaseDocumentParser
from .code_parser import CodeParser
from .csv_parser import CSVParser
from .docx_parser import DocxParser
from .json_parser import JSONParser
from .markdown_parser import MarkdownParser
from .pdf_parser import PDFParser
from .text_parser import TextParser

logger = logging.getLogger("raj.documents.parsers")


class DocumentParserRegistry:
    """Dispatches files to the appropriate safe format parser."""

    def __init__(self):
        self.parsers: List[BaseDocumentParser] = [
            PDFParser(),
            DocxParser(),
            MarkdownParser(),
            TextParser(),
            CSVParser(),
            JSONParser(),
            CodeParser(),
        ]
        self.fallback_text_parser = TextParser()

    def get_parser(self, file_path: Path) -> BaseDocumentParser:
        """Find matching parser by extension."""
        for p in self.parsers:
            if p.supports(file_path):
                return p
        return self.fallback_text_parser

    async def parse_file(self, file_path: Path | str) -> DocumentContent:
        """Safely parse file into structured DocumentContent without crashing."""
        path = Path(file_path)
        if not path.exists():
            return DocumentContent(
                file_path=str(path),
                file_name=path.name,
                file_type=DocumentType.UNKNOWN,
                title=path.stem,
                is_corrupted=True,
                error_message=f"File does not exist: {path}",
            )

        parser = self.get_parser(path)
        return await parser.parse(path)


__all__ = [
    "BaseDocumentParser",
    "CodeParser",
    "CSVParser",
    "DocxParser",
    "DocumentParserRegistry",
    "JSONParser",
    "MarkdownParser",
    "PDFParser",
    "TextParser",
]
