"""DOCX Document Parser using pure Python standard zipfile and XML element parsing."""

import logging
from pathlib import Path
from typing import List, Optional
import xml.etree.ElementTree as ET
import zipfile
from ..models import DocumentContent, DocumentSection, DocumentType
from .base import BaseDocumentParser

logger = logging.getLogger("raj.documents.docx")

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


class DocxParser(BaseDocumentParser):
    """Safely extracts paragraphs, headings, and tables from Microsoft Word (.docx) files."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == ".docx"

    async def parse(self, file_path: Path) -> DocumentContent:
        err = self.check_size_limit(file_path)
        if err:
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.DOCX,
                title=file_path.stem,
                is_corrupted=True,
                error_message=err,
            )

        try:
            if not zipfile.is_zipfile(file_path):
                return DocumentContent(
                    file_path=str(file_path),
                    file_name=file_path.name,
                    file_type=DocumentType.DOCX,
                    title=file_path.stem,
                    is_corrupted=True,
                    error_message="Invalid DOCX file (not a valid zip package)",
                )

            with zipfile.ZipFile(file_path) as zf:
                if "word/document.xml" not in zf.namelist():
                    return DocumentContent(
                        file_path=str(file_path),
                        file_name=file_path.name,
                        file_type=DocumentType.DOCX,
                        title=file_path.stem,
                        is_corrupted=True,
                        error_message="Missing word/document.xml in DOCX package",
                    )

                xml_content = zf.read("word/document.xml")
                root = ET.fromstring(xml_content)

            sections: List[DocumentSection] = []
            current_header = "Introduction"
            current_level = 1
            current_paragraphs: List[str] = []
            tables_found: List[str] = []

            for child in root.iter():
                # Paragraphs
                if child.tag.endswith("}p"):
                    text = "".join(child.itertext()).strip()
                    if not text:
                        continue

                    # Check if this paragraph is a heading
                    pStyle = child.find(".//w:pStyle", NS)
                    val = pStyle.attrib.get(f"{{{NS['w']}}}val", "") if pStyle is not None else ""

                    if "heading" in val.lower() or "title" in val.lower():
                        # Flush existing section
                        if current_paragraphs:
                            sections.append(
                                DocumentSection(
                                    header=current_header,
                                    level=current_level,
                                    content="\n\n".join(current_paragraphs),
                                    tables=tables_found.copy(),
                                )
                            )
                            current_paragraphs = []
                            tables_found = []

                        current_header = text
                        level_match = "".join(filter(str.isdigit, val))
                        current_level = int(level_match) if level_match else 1
                    else:
                        current_paragraphs.append(text)

                # Tables
                elif child.tag.endswith("}tbl"):
                    table_rows = []
                    for row in child.findall(".//w:tr", NS):
                        row_cells = ["".join(c.itertext()).strip() for c in row.findall(".//w:tc", NS)]
                        if any(row_cells):
                            table_rows.append(" | ".join(row_cells))
                    if table_rows:
                        table_md = "\n".join(table_rows)
                        tables_found.append(table_md)
                        current_paragraphs.append(f"\n[Table Data]\n{table_md}\n")

            # Flush final section
            if current_paragraphs:
                sections.append(
                    DocumentSection(
                        header=current_header,
                        level=current_level,
                        content="\n\n".join(current_paragraphs),
                        tables=tables_found,
                    )
                )

            full_text = "\n\n".join([f"## {s.header}\n{s.content}" for s in sections])
            title = sections[0].header if sections and sections[0].header != "Introduction" else file_path.stem

            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.DOCX,
                title=title,
                sections=sections,
                raw_text=full_text,
                metadata={"total_sections": len(sections)},
            )

        except Exception as e:
            logger.error(f"Error parsing DOCX '{file_path.name}': {e}", exc_info=True)
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.DOCX,
                title=file_path.stem,
                is_corrupted=True,
                error_message=f"DOCX parsing failure: {e}",
            )
