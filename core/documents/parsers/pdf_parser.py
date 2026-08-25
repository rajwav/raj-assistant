"""PDF Document Parser with resilient multi-layer extraction and corruption handling."""

import logging
from pathlib import Path
import re
from typing import List, Optional
import zlib
from ..models import DocumentContent, DocumentSection, DocumentType
from .base import BaseDocumentParser

logger = logging.getLogger("raj.documents.pdf")


class PDFParser(BaseDocumentParser):
    """Safely extracts text and pages from PDF documents."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == ".pdf"

    async def parse(self, file_path: Path) -> DocumentContent:
        err = self.check_size_limit(file_path)
        if err:
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.PDF,
                title=file_path.stem,
                is_corrupted=True,
                error_message=err,
            )

        try:
            raw_bytes = file_path.read_bytes()
            if not raw_bytes.startswith(b"%PDF"):
                return DocumentContent(
                    file_path=str(file_path),
                    file_name=file_path.name,
                    file_type=DocumentType.PDF,
                    title=file_path.stem,
                    is_corrupted=True,
                    error_message="Invalid PDF signature (file corrupted or non-PDF binary)",
                )

            # Check for encryption
            if b"/Encrypt" in raw_bytes:
                return DocumentContent(
                    file_path=str(file_path),
                    file_name=file_path.name,
                    file_type=DocumentType.PDF,
                    title=file_path.stem,
                    is_corrupted=False,
                    metadata={"encrypted": True},
                    error_message="PDF is password-encrypted; content protected",
                )

            # Extract text streams
            pages_text = self._extract_pdf_streams(raw_bytes)
            if not pages_text:
                pages_text = [""]

            sections: List[DocumentSection] = []
            full_text_list = []

            for idx, p_text in enumerate(pages_text, start=1):
                clean = p_text.strip()
                if clean:
                    sections.append(
                        DocumentSection(
                            header=f"Page {idx}",
                            level=1,
                            content=clean,
                            page=idx,
                        )
                    )
                    full_text_list.append(clean)

            full_text = "\n\n".join(full_text_list)
            title = self._infer_pdf_title(full_text, file_path.stem)

            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.PDF,
                title=title,
                sections=sections,
                raw_text=full_text,
                metadata={"total_pages": len(pages_text)},
            )

        except Exception as e:
            logger.error(f"Error parsing PDF '{file_path.name}': {e}", exc_info=True)
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.PDF,
                title=file_path.stem,
                is_corrupted=True,
                error_message=f"PDF parsing failure: {e}",
            )

    def _extract_pdf_streams(self, raw_bytes: bytearray | bytes) -> List[str]:
        """Extract text from decompressed PDF FlateDecode streams."""
        text_chunks = []
        # Pattern finding stream objects
        stream_matches = re.finditer(b"stream[\r\n]+(.*?)[\r\n]+endstream", raw_bytes, re.DOTALL)

        for match in stream_matches:
            stream_data = match.group(1)
            try:
                decompressed = zlib.decompress(stream_data)
            except Exception:
                decompressed = stream_data  # Uncompressed stream

            # Extract strings inside text objects (BT ... ET)
            extracted = self._parse_pdf_text_tokens(decompressed)
            if extracted:
                text_chunks.append(extracted)

        # If no streams yielded text, fallback to extracting parenthesized strings directly
        if not text_chunks:
            direct_strings = re.findall(rb"\(([^)]+)\)", raw_bytes)
            if direct_strings:
                text_chunks.append(" ".join(s.decode("utf-8", errors="ignore") for s in direct_strings))

        return text_chunks

    def _parse_pdf_text_tokens(self, decompressed: bytes) -> str:
        """Parse text tokens in decompressed PDF content stream."""
        lines = []
        # Find strings in parentheses: (Hello World) Tj or [(Hello) -10 (World)] TJ
        matches = re.findall(rb"\(([^)]*)\)", decompressed)
        for m in matches:
            decoded = m.decode("utf-8", errors="ignore")
            # Filter control noise
            cleaned = "".join(c for c in decoded if c.isprintable() or c in "\n\t ")
            if len(cleaned.strip()) > 1:
                lines.append(cleaned.strip())
        return " ".join(lines)

    def _infer_pdf_title(self, full_text: str, fallback: str) -> str:
        if not full_text:
            return fallback
        lines = [l.strip() for l in full_text.splitlines() if l.strip()]
        if lines:
            first = lines[0]
            if len(first) < 100:
                return first
        return fallback
