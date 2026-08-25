"""Document Memory Synchronization and Knowledge Graph Linking."""

import logging
import uuid
from typing import List, Optional
from ..knowledge.extractor import KnowledgeExtractor
from ..knowledge.graph import KnowledgeGraph
from ..knowledge.models import KnowledgeCategory
from ..memory.database import DatabaseManager
from ..memory.lifecycle import MemoryLifecycleManager
from ..memory.models import MemoryCategory, StorageType
from .models import DocumentContent

logger = logging.getLogger("raj.documents.memory_sync")


class DocumentMemorySync:
    """Synchronizes document concepts with Knowledge Graph and Semantic Memory."""

    def __init__(
        self,
        db: DatabaseManager,
        memory_mgr: Optional[MemoryLifecycleManager] = None,
        graph: Optional[KnowledgeGraph] = None,
        extractor: Optional[KnowledgeExtractor] = None,
    ):
        self.db = db
        self.memory_mgr = memory_mgr or MemoryLifecycleManager(db)
        self.graph = graph or KnowledgeGraph(db)
        self.extractor = extractor or KnowledgeExtractor()

    async def sync_document(self, doc: DocumentContent, document_id: str) -> None:
        """Extract concepts from document and persist to Knowledge Graph and Memory."""
        if not doc.raw_text or doc.is_corrupted:
            return

        try:
            # 1. Extract domain concepts & topics
            result = self.extractor.extract(doc.raw_text)

            # 2. Add concepts to Knowledge Graph
            for c_name in result.concepts:
                await self.graph.add_concept(
                    name=c_name,
                    category=result.category,
                    summary=f"Concept extracted from document '{doc.file_name}'",
                )

            # 3. Create long-term memory entry for the document
            sec_headers = [s.header for s in doc.sections[:5]]
            summary_content = (
                f"Document Ingested [{doc.file_name}]: {doc.title}. "
                f"Type: {doc.file_type.value}. Sections: {', '.join(sec_headers)}. "
                f"Concepts: {', '.join(result.concepts[:6])}."
            )

            mem = await self.memory_mgr.create_memory(
                content=summary_content,
                category=MemoryCategory.KNOWLEDGE,
                storage_type=StorageType.PERMANENT,
                source_type="document_indexer",
                is_explicit=False,
            )

            # 4. Link Document to Memory in document_memory_links
            for c_name in result.concepts[:5]:
                link_id = f"dml_{uuid.uuid4().hex[:8]}"
                await self.db.link_document_memory(
                    link_id=link_id,
                    document_id=document_id,
                    memory_id=mem.id,
                    concept=c_name,
                    importance=0.85,
                )

            logger.info(
                f"Synced document '{doc.file_name}' to Memory & Knowledge Graph ({len(result.concepts)} concepts linked)."
            )

        except Exception as e:
            logger.error(f"Error syncing document '{doc.file_name}' to memory: {e}", exc_info=True)
