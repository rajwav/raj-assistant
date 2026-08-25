"""Source Code Parser with AST & regex symbol extraction."""

import ast
import logging
from pathlib import Path
import re
from typing import List, Optional
from ..models import DocumentContent, DocumentSection, DocumentType
from .base import BaseDocumentParser

logger = logging.getLogger("raj.documents.code")

CODE_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".rs", ".go",
    ".cpp", ".c", ".h", ".hpp", ".java", ".sh", ".sql",
    ".html", ".css", ".swift", ".kt", ".rb",
}


class CodeParser(BaseDocumentParser):
    """Parses source code files, extracting functions, classes, and structure."""

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in CODE_EXTENSIONS

    async def parse(self, file_path: Path) -> DocumentContent:
        err = self.check_size_limit(file_path)
        if err:
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.CODE,
                title=file_path.name,
                is_corrupted=True,
                error_message=err,
            )

        try:
            content = self.read_text_safe(file_path)
            suffix = file_path.suffix.lower()
            sections: List[DocumentSection] = []

            # Python AST parsing for detailed function/class breakdown
            if suffix == ".py":
                sections = self._parse_python_ast(content, file_path.name)

            # Fallback regex symbol extraction for all other languages or invalid python
            if not sections:
                sections = self._parse_generic_code(content, file_path.name, suffix)

            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.CODE,
                title=f"Code: {file_path.name}",
                sections=sections,
                raw_text=content,
                metadata={"language": suffix.lstrip(".")},
            )

        except Exception as e:
            logger.error(f"Error parsing code file '{file_path.name}': {e}", exc_info=True)
            return DocumentContent(
                file_path=str(file_path),
                file_name=file_path.name,
                file_type=DocumentType.CODE,
                title=file_path.name,
                is_corrupted=True,
                error_message=f"Code parsing failure: {e}",
            )

    def _parse_python_ast(self, content: str, file_name: str) -> List[DocumentSection]:
        sections: List[DocumentSection] = []
        try:
            tree = ast.parse(content)
            module_doc = ast.get_docstring(tree) or ""
            if module_doc:
                sections.append(
                    DocumentSection(
                        header=f"Module Overview: {file_name}",
                        level=1,
                        content=module_doc,
                    )
                )

            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    class_doc = ast.get_docstring(node) or ""
                    methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                    methods_str = f"Methods: {', '.join(methods)}" if methods else "No methods."
                    body_snippet = ast.get_source_segment(content, node) or ""
                    sections.append(
                        DocumentSection(
                            header=f"Class {node.name}",
                            level=2,
                            content=f"Docstring: {class_doc}\n{methods_str}\n\n```python\n{body_snippet[:1500]}\n```",
                            code_blocks=[body_snippet],
                        )
                    )
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    fn_doc = ast.get_docstring(node) or ""
                    body_snippet = ast.get_source_segment(content, node) or ""
                    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
                    sections.append(
                        DocumentSection(
                            header=f"Function {prefix} {node.name}()",
                            level=2,
                            content=f"Docstring: {fn_doc}\n\n```python\n{body_snippet[:1500]}\n```",
                            code_blocks=[body_snippet],
                        )
                    )
        except Exception:
            pass
        return sections

    def _parse_generic_code(self, content: str, file_name: str, suffix: str) -> List[DocumentSection]:
        sections = []
        # Chunk code into logical ~80-line blocks
        lines = content.splitlines()
        chunk_size = 80
        lang = suffix.lstrip(".")

        for i in range(0, len(lines), chunk_size):
            block_lines = lines[i : i + chunk_size]
            start_line = i + 1
            end_line = min(i + chunk_size, len(lines))
            block_code = "\n".join(block_lines)

            sections.append(
                DocumentSection(
                    header=f"{file_name} (Lines {start_line}-{end_line})",
                    level=1,
                    content=f"```{lang}\n{block_code}\n```",
                    code_blocks=[block_code],
                )
            )

        return sections
