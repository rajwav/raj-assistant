"""JSON & YAML Document Parser."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List
import yaml
from ..models import DocumentContent, DocumentSection, DocumentType
from .base import BaseDocumentParser

logger = logging.getLogger("raj.documents.json")


class JSONParser(BaseDocumentParser):
    """Parses JSON and YAML configuration, API schemas, and datasets."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in (".json", ".jsonl", ".yaml", ".yml")

    async def parse(self, file_path: Path) -> DocumentContent:
        err = self.check_size_limit(file_path)
        if err:
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.JSON,
                title=file_path.stem,
                is_corrupted=True,
                error_message=err,
            )

        try:
            content = self.read_text_safe(file_path)
            suffix = file_path.suffix.lower()
            sections: List[DocumentSection] = []

            if suffix in (".yaml", ".yml"):
                parsed = yaml.safe_load(content)
            elif suffix == ".jsonl":
                parsed = [json.loads(line) for line in content.splitlines() if line.strip()]
            else:
                parsed = json.loads(content)

            # Analyze Structure
            if isinstance(parsed, dict):
                top_keys = list(parsed.keys())
                formatted = json.dumps(parsed, indent=2)[:3000]
                summary = (
                    f"JSON Object containing {len(top_keys)} top-level fields: {', '.join(map(str, top_keys[:10]))}\n\n"
                    f"```json\n{formatted}\n```"
                )
                sections.append(
                    DocumentSection(
                        header=f"Structure: {file_path.name}",
                        level=1,
                        content=summary,
                        code_blocks=[formatted],
                    )
                )
            elif isinstance(parsed, list):
                total_items = len(parsed)
                sample = parsed[:5]
                sample_str = json.dumps(sample, indent=2)
                summary = (
                    f"JSON Array containing {total_items} items.\n\n"
                    f"### Sample Preview (First 5 items):\n```json\n{sample_str}\n```"
                )
                sections.append(
                    DocumentSection(
                        header=f"Array: {file_path.name} ({total_items} items)",
                        level=1,
                        content=summary,
                        code_blocks=[sample_str],
                    )
                )
            else:
                summary = str(parsed)
                sections.append(DocumentSection(header="Scalar Value", level=1, content=summary))

            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.JSON,
                title=f"Data: {file_path.stem}",
                sections=sections,
                raw_text=content,
                metadata={"type": type(parsed).__name__},
            )

        except Exception as e:
            logger.error(f"Error parsing JSON/YAML '{file_path.name}': {e}", exc_info=True)
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.JSON,
                title=file_path.stem,
                is_corrupted=True,
                error_message=f"JSON/YAML parsing failure: {e}",
            )
