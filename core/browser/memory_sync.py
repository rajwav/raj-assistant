import hashlib
import logging
import time
import uuid
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from ..memory.models import MemoryCategory, StorageType
from .models import WebPageContent

logger = logging.getLogger("raj.browser.memory_sync")


class BrowserMemorySync:
    """Synchronizes scraped web content into the unified personal intelligence memory mesh."""

    def __init__(
        self,
        db: DatabaseManager,
        kg: Optional[Any] = None,
        chunker: Optional[Any] = None,
    ):
        self.db = db
        if kg is None:
            from ..knowledge.graph import KnowledgeGraph
            self.kg = KnowledgeGraph(db)
        else:
            self.kg = kg

        if chunker is None:
            from ..documents.processing.chunker import RecursiveSemanticChunker
            self.chunker = RecursiveSemanticChunker(target_chunk_tokens=400, overlap_tokens=50)
        else:
            self.chunker = chunker

    async def ingest_web_page(self, page: WebPageContent) -> Dict[str, Any]:
        """Ingest a WebPageContent object into Document Brain, Knowledge Graph, and Semantic Memory."""
        from ..documents.models import DocumentContent, DocumentSection, DocumentType

        if not page.markdown_text or page.is_error:
            logger.warning(f"Skipping ingestion for empty/error web page: {page.url}")
            return {"status": "skipped", "reason": "empty_or_error"}

        doc_id = f"wdoc_{uuid.uuid4().hex[:8]}"
        content_hash = page.content_hash_sha256 or hashlib.sha256(page.markdown_text.encode("utf-8")).hexdigest()
        file_name = page.title or page.domain or "Web Document"

        # Check existing document by URL path for incremental sync / duplicate prevention
        existing_doc = await self.db.get_indexed_document_by_path(page.url)

        if existing_doc and existing_doc.get("file_hash_sha256") == content_hash:
            doc_id = existing_doc["id"]
            logger.debug(f"Web page '{page.url}' hash unchanged ({content_hash[:8]}). Recording visit and skipping re-indexing.")
            await self.db.store_visited_page(
                page_id=page.id,
                url=page.url,
                domain=page.domain,
                content_hash_sha256=content_hash,
                document_id=doc_id,
                title=page.title,
                summary=page.summary or page.markdown_text[:300],
                trust_level=page.trust_level.value,
                permission_ring=1,
            )
            return {
                "status": "duplicate_skipped",
                "document_id": doc_id,
                "url": page.url,
                "title": page.title,
                "chunks_created": existing_doc.get("total_chunks", 0),
                "concepts_extracted": 0,
                "memory_id": None,
            }

        # Reuse existing doc_id if updating page, otherwise generate a new doc_id
        doc_id = existing_doc["id"] if existing_doc else f"wdoc_{uuid.uuid4().hex[:8]}"

        doc_content = DocumentContent(
            file_path=page.url,
            file_name=file_name,
            file_type=DocumentType.WEB_PAGE,
            title=page.title,
            sections=[
                DocumentSection(
                    header=page.title or "Overview",
                    level=1,
                    content=page.markdown_text,
                )
            ],
            raw_text=page.markdown_text,
            token_count=len(page.markdown_text.split()),
        )
        chunks = self.chunker.chunk_document(doc_content, document_id=doc_id)
        raw_bytes = len(page.markdown_text.encode("utf-8"))

        # 1. Register in indexed_documents table FIRST (guarantees PK exists for foreign keys)
        await self.db.upsert_indexed_document(
            doc_id=doc_id,
            file_path=page.url,
            file_name=file_name,
            file_type=DocumentType.WEB_PAGE.value,
            file_size_bytes=raw_bytes,
            file_hash_sha256=content_hash,
            total_chunks=len(chunks),
            title=page.title,
            summary=page.summary or page.markdown_text[:300],
            is_sensitive=False,
            permission_ring=1,
        )

        # 2. Store chunks in SQLite & FTS5 full text search index
        chunk_dicts = [
            {
                "id": c.id,
                "chunk_index": i,
                "header_path": c.header_path,
                "content": c.content,
                "token_count": c.token_count,
            }
            for i, c in enumerate(chunks)
        ]
        await self.db.insert_document_chunks(doc_id, file_name, chunk_dicts)

        # 3. Link visited page record to indexed document ID (FK guaranteed valid)
        await self.db.store_visited_page(
            page_id=page.id,
            url=page.url,
            domain=page.domain,
            content_hash_sha256=content_hash,
            document_id=doc_id,
            title=page.title,
            summary=page.summary,
            trust_level=page.trust_level.value,
            permission_ring=1,
        )

        # 4. Extract domain knowledge concepts into Knowledge Graph
        concepts_extracted = 0
        technical_terms = self._extract_key_concepts(page.markdown_text, page.title)
        for term in technical_terms:
            try:
                await self.kg.add_concept(
                    name=term,
                    summary=f"Concept extracted from web resource '{page.title}' ({page.domain}).",
                )
                concepts_extracted += 1
            except Exception as e:
                logger.debug(f"Concept addition note: {e}")

        # 5. Store summary memory in semantic_memory
        memory_id = f"mem_{uuid.uuid4().hex[:8]}"
        summary_content = f"Web Research ({page.title} - {page.domain}): {page.summary}"
        await self.db.add_semantic_memory(
            memory_id=memory_id,
            category=MemoryCategory.KNOWLEDGE.value,
            content=summary_content,
            storage_type=StorageType.PERMANENT.value,
            importance=0.75,
            source_type="web_page",
            is_explicit=True,
        )

        # 6. Create Document to Semantic Memory Link
        await self.db.link_document_memory(
            link_id=f"dml_{uuid.uuid4().hex[:8]}",
            document_id=doc_id,
            memory_id=memory_id,
            concept=page.title or page.domain,
            importance=0.85,
        )

        logger.info(
            f"Successfully synced web page '{page.title}' to Document Brain ({len(chunks)} chunks, {concepts_extracted} concepts)."
        )

        return {
            "status": "ingested",
            "document_id": doc_id,
            "url": page.url,
            "title": page.title,
            "chunks_created": len(chunks),
            "concepts_extracted": concepts_extracted,
            "memory_id": memory_id,
        }

    def _extract_key_concepts(self, text: str, title: str) -> List[str]:
        """Heuristically extract high-value technical entities."""
        concepts = set()
        if title and len(title) > 3:
            concepts.add(title.strip()[:40])

        import re
        # Match capitalized technical multi-word terms (e.g., 'Attention Mechanism', 'DevTools Protocol')
        matches = re.findall(r"\b([A-Z][a-zA-Z0-9]+(?:\s+[A-Z][a-zA-Z0-9]+))\b", text)
        for m in matches[:5]:
            if len(m) > 4 and len(m) < 35:
                concepts.add(m)

        return list(concepts)[:4]
