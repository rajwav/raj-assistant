"""Markdown Document Parser preserving heading hierarchies, code blocks, and tables."""

import logging
from pathlib import Path
import re
from typing import List
from ..models import DocumentContent, DocumentSection, DocumentType
from .base import BaseDocumentParser

logger = logging.getLogger("raj.documents.markdown")


class MarkdownParser(BaseDocumentParser):
    """Parses Markdown notes, technical documentation, and architecture specs."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in (".md", ".markdown")

    async def parse(self, file_path: Path) -> DocumentContent:
        err = self.check_size_limit(file_path)
        if err:
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.MARKDOWN,
                title=file_path.stem,
                is_corrupted=True,
                error_message=err,
            )

        try:
            content = self.read_text_safe(file_path)
            lines = content.splitlines()

            sections: List[DocumentSection] = []
            current_header = file_path.stem
            current_level = 1
            current_lines: List[str] = []
            current_code_blocks: List[str] = []
            current_tables: List[str] = []

            in_code_block = False
            code_buffer: List[str] = []
            in_table = False
            table_buffer: List[str] = []

            for line in lines:
                # Code blocks detection
                if line.strip().startswith("```"):
                    if in_code_block:
                        code_buffer.append(line)
                        block_str = "\n".join(code_buffer)
                        current_code_blocks.append(block_str)
                        current_lines.append(block_str)
                        code_buffer = []
                        in_code_block = False
                    else:
                        in_code_block = True
                        code_buffer = [line]
                    continue

                if in_code_block:
                    code_buffer.append(line)
                    continue

                # Table detection
                if line.strip().startswith("|") and line.strip().endswith("|"):
                    in_table = True
                    table_buffer.append(line)
                    continue
                elif in_table:
                    in_table = False
                    if table_buffer:
                        tbl_str = "\n".join(table_buffer)
                        current_tables.append(tbl_str)
                        current_lines.append(tbl_str)
                        table_buffer = []

                # Heading detection (e.g. # Title, ## Subheading)
                heading_match = re.match(r"^(#{1,6})\s+(.*)$", line)
                if heading_match:
                    hashes, header_title = heading_match.groups()
                    # Flush current section
                    if current_lines:
                        sections.append(
                            DocumentSection(
                                header=current_header,
                                level=current_level,
                                content="\n".join(current_lines).strip(),
                                code_blocks=current_code_blocks.copy(),
                                tables=current_tables.copy(),
                            )
                        )
                        current_lines = []
                        current_code_blocks = []
                        current_tables = []

                    current_header = header_title.strip()
                    current_level = len(hashes)
                else:
                    current_lines.append(line)

            # Flush final section
            if in_table and table_buffer:
                tbl_str = "\n".join(table_buffer)
                current_tables.append(tbl_str)
                current_lines.append(tbl_str)

            if current_lines or not sections:
                sections.append(
                    DocumentSection(
                        header=current_header,
                        level=current_level,
                        content="\n".join(current_lines).strip(),
                        code_blocks=current_code_blocks,
                        tables=current_tables,
                    )
                )

            # Title extraction: first H1 or first section header or stem
            title = sections[0].header if sections and sections[0].header != file_path.stem else file_path.stem

            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.MARKDOWN,
                title=title,
                sections=sections,
                raw_text=content,
                metadata={"total_sections": len(sections)},
            )

        except Exception as e:
            logger.error(f"Error parsing Markdown '{file_path.name}': {e}", exc_info=True)
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.MARKDOWN,
                title=file_path.stem,
                is_corrupted=True,
                error_message=f"Markdown parsing failure: {e}",
            )
