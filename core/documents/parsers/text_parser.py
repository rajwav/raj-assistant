"""Plain Text & Notes Parser."""

import logging
from pathlib import Path
from typing import List
from ..models import DocumentContent, DocumentSection, DocumentType
from .base import BaseDocumentParser

logger = logging.getLogger("raj.documents.text")


class TextParser(BaseDocumentParser):
    """Parses plain text notes, logs, and unstructured text files."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in (".txt", ".log", ".rst", ".org", ".note")

    async def parse(self, file_path: Path) -> DocumentContent:
        err = self.check_size_limit(file_path)
        if err:
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.TEXT,
                title=file_path.stem,
                is_corrupted=True,
                error_message=err,
            )

        try:
            content = self.read_text_safe(file_path)
            paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]

            sections: List[DocumentSection] = []
            if not paragraphs:
                sections.append(DocumentSection(header="Note Content", level=1, content=""))
            else:
                for idx, p in enumerate(paragraphs, start=1):
                    # Use first sentence or up to 60 chars as section header
                    first_line = p.splitlines()[0][:60]
                    sections.append(
                        DocumentSection(
                            header=first_line if len(paragraphs) > 1 else "Note Content",
                            level=1,
                            content=p,
                        )
                    )

            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.NOTE if file_path.suffix.lower() == ".note" else DocumentType.TEXT,
                title=file_path.stem,
                sections=sections,
                raw_text=content,
                metadata={"total_paragraphs": len(paragraphs)},
            )

        except Exception as e:
            logger.error(f"Error parsing Text '{file_path.name}': {e}", exc_info=True)
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.TEXT,
                title=file_path.stem,
                is_corrupted=True,
                error_message=f"Text parsing failure: {e}",
            )
