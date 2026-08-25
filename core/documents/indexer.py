"""Document Indexing Pipeline coordinating parsing, security, chunking, FTS5, and memory sync."""

import hashlib
import logging
from pathlib import Path
import time
import uuid
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .memory_sync import DocumentMemorySync
from .models import DocumentContent, ProcessedChunk
from .parsers import DocumentParserRegistry
from .processing.chunker import RecursiveSemanticChunker
from .security import DocumentSecurityScanner, SensitivityLevel

logger = logging.getLogger("raj.documents.indexer")


class DocumentIndexer:
    """Orchestrates end-to-end ingestion, security scanning, chunking, and FTS5 indexing."""

    def __init__(
        self,
        db: DatabaseManager,
        parser_registry: Optional[DocumentParserRegistry] = None,
        chunker: Optional[RecursiveSemanticChunker] = None,
        security_scanner: Optional[DocumentSecurityScanner] = None,
        memory_sync: Optional[DocumentMemorySync] = None,
    ):
        self.db = db
        self.parser_registry = parser_registry or DocumentParserRegistry()
        self.chunker = chunker or RecursiveSemanticChunker()
        self.security_scanner = security_scanner or DocumentSecurityScanner(db)
        self.memory_sync = memory_sync or DocumentMemorySync(db)

    async def index_file(self, file_path: Path | str, force: bool = False) -> Dict[str, Any]:
        """Ingest and index a single document file with incremental change detection."""
        path = Path(file_path).resolve()
        if not path.exists() or not path.is_file():
            return {"status": "error", "error": f"File does not exist: {path}"}

        file_hash = self._compute_sha256(path)
        existing = await self.db.get_indexed_document_by_path(str(path))

        # Incremental check: skip if SHA256 is unchanged
        if existing and existing.get("file_hash_sha256") == file_hash and not force:
            logger.debug(f"Document '{path.name}' hash unchanged. Skipping re-indexing.")
            return {
                "status": "skipped",
                "document_id": existing["id"],
                "file_name": path.name,
                "total_chunks": existing["total_chunks"],
                "reason": "Hash unchanged",
            }

        doc_id = existing["id"] if existing else f"doc_{uuid.uuid4().hex[:8]}"

        # 1. Parse File
        parsed_doc: DocumentContent = await self.parser_registry.parse_file(path)
        if parsed_doc.is_corrupted:
            logger.warning(f"Corrupted or invalid document '{path.name}': {parsed_doc.error_message}")
            return {"status": "corrupted", "error": parsed_doc.error_message}

        # 2. Security Scan
        sec_report = await self.security_scanner.scan_and_record(
            text=parsed_doc.raw_text,
            file_path=str(path),
            document_id=doc_id,
        )

        is_sensitive = sec_report.sensitivity_level in (SensitivityLevel.SENSITIVE, SensitivityLevel.CRITICAL)
        permission_ring = sec_report.recommended_permission_ring

        # 3. Generate Semantic Chunks
        chunks = self.chunker.chunk_document(parsed_doc, document_id=doc_id)
        total_chunks = len(chunks)

        # 4. Persist to SQLite & FTS5
        await self.db.upsert_indexed_document(
            doc_id=doc_id,
            file_path=str(path),
            file_name=path.name,
            file_type=parsed_doc.file_type.value,
            file_size_bytes=path.stat().st_size,
            file_hash_sha256=file_hash,
            total_chunks=total_chunks,
            title=parsed_doc.title,
            summary=parsed_doc.raw_text[:300],
            is_sensitive=is_sensitive,
            permission_ring=permission_ring,
        )

        chunks_data = [
            {
                "id": c.id,
                "chunk_index": c.chunk_index,
                "header_path": c.header_path,
                "content": c.content,
                "token_count": c.token_count,
            }
            for c in chunks
        ]
        await self.db.insert_document_chunks(
            document_id=doc_id,
            doc_title=parsed_doc.title,
            chunks=chunks_data,
        )

        # 5. Sync Knowledge Graph & Long-Term Memory
        await self.memory_sync.sync_document(parsed_doc, document_id=doc_id)

        logger.info(f"Indexed document '{path.name}' ({total_chunks} chunks, Ring {permission_ring}).")
        return {
            "status": "indexed",
            "document_id": doc_id,
            "file_name": path.name,
            "title": parsed_doc.title,
            "total_chunks": total_chunks,
            "sensitivity": sec_report.sensitivity_level.value,
            "permission_ring": permission_ring,
        }

    async def index_directory(self, dir_path: Path | str, recursive: bool = True) -> Dict[str, Any]:
        """Batch index an entire directory."""
        p = Path(dir_path).resolve()
        if not p.exists() or not p.is_dir():
            return {"status": "error", "error": f"Directory does not exist: {p}"}

        pattern = "**/*" if recursive else "*"
        indexed_count = 0
        skipped_count = 0
        errors = []

        for f in p.glob(pattern):
            if f.is_file() and not f.name.startswith("."):
                res = await self.index_file(f)
                if res.get("status") == "indexed":
                    indexed_count += 1
                elif res.get("status") == "skipped":
                    skipped_count += 1
                elif res.get("status") in ("error", "corrupted"):
                    errors.append({"file": f.name, "error": res.get("error")})

        return {
            "status": "completed",
            "directory": str(p),
            "indexed_count": indexed_count,
            "skipped_count": skipped_count,
            "errors": errors,
        }

    def _compute_sha256(self, file_path: Path) -> str:
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()
