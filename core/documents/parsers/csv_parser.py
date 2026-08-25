"""CSV and Tabular Document Parser."""

import csv
import io
import logging
from pathlib import Path
from typing import List
from ..models import DocumentContent, DocumentSection, DocumentType
from .base import BaseDocumentParser

logger = logging.getLogger("raj.documents.csv")


class CSVParser(BaseDocumentParser):
    """Parses CSV/TSV spreadsheets into structured summaries and Markdown tables."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in (".csv", ".tsv")

    async def parse(self, file_path: Path) -> DocumentContent:
        err = self.check_size_limit(file_path)
        if err:
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.CSV,
                title=file_path.stem,
                is_corrupted=True,
                error_message=err,
            )

        try:
            content = self.read_text_safe(file_path)
            delimiter = "\t" if file_path.suffix.lower() == ".tsv" else ","
            reader = csv.reader(io.StringIO(content), delimiter=delimiter)
            rows = list(reader)

            if not rows:
                return DocumentContent(
                    file_path=str(file_path),
                    file_name=file_path.name,
                    file_type=DocumentType.CSV,
                    title=file_path.stem,
                    sections=[DocumentSection(header="Empty Dataset", level=1, content="Dataset has no records.")],
                    raw_text="",
                )

            headers = rows[0]
            data_rows = rows[1:]
            total_records = len(data_rows)

            # Build markdown table preview (first 25 rows)
            preview_rows = [f"| {' | '.join(headers)} |"]
            preview_rows.append(f"| {' | '.join(['---'] * len(headers))} |")
            for r in data_rows[:25]:
                # Pad/truncate row to match headers
                padded = (r + [""] * len(headers))[: len(headers)]
                preview_rows.append(f"| {' | '.join(padded)} |")

            table_md = "\n".join(preview_rows)
            summary = (
                f"Dataset '{file_path.name}' contains {total_records} records across {len(headers)} columns.\n"
                f"Columns: {', '.join(headers)}\n\n"
                f"### Data Preview (First 25 Records):\n{table_md}"
            )

            sections = [
                DocumentSection(
                    header=f"Dataset Schema & Summary ({file_path.name})",
                    level=1,
                    content=summary,
                    tables=[table_md],
                )
            ]

            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.CSV,
                title=f"Dataset: {file_path.stem}",
                sections=sections,
                raw_text=summary,
                metadata={"total_records": total_records, "columns": headers},
            )

        except Exception as e:
            logger.error(f"Error parsing CSV '{file_path.name}': {e}", exc_info=True)
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.CSV,
                title=file_path.stem,
                is_corrupted=True,
                error_message=f"CSV parsing failure: {e}",
            )
