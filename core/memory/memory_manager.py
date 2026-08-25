"""Unified Cognitive Memory Manager for RAJ OS."""

import json
import logging
import time
from typing import Any, Dict, List, Optional
from .database import DatabaseManager
from .extractor import ExtractedMemory, MemoryCategory, MemoryExtractor
from .pruner import MemoryPruner
from .retriever import MemoryRetriever, RetrievedMemory

logger = logging.getLogger("raj.memory.manager")


class MemoryManager:
    """The central façade managing extraction, storage, retrieval, and pruning of memories."""

    def __init__(self, db: DatabaseManager, decay_lambda: float = 0.05):
        self.db = db
        self.extractor = MemoryExtractor()
        self.retriever = MemoryRetriever(db)
        self.pruner = MemoryPruner(db, default_lambda=decay_lambda)

    async def store_memory(
        self,
        content: str,
        category: str = "fact",
        importance: float = 0.5,
        source_type: str = "manual",
        source_uri: Optional[str] = None,
    ) -> str:
        """Store an individual semantic memory entry in SQLite."""
        mem_id = f"mem_{int(time.time()*1000)}_{abs(hash(content))%10000}"
        assert self.db._db is not None
        async with self.db._lock:
            await self.db._db.execute(
                """
                INSERT INTO semantic_memory (id, content, source_type, source_uri, importance)
                VALUES (?, ?, ?, ?, ?)
                """,
                (mem_id, content, source_type or category, source_uri, importance),
            )
            await self.db._db.commit()
        return mem_id

    async def extract_and_store(
        self, text: str, source_type: str = "conversation"
    ) -> List[ExtractedMemory]:
        """Extract structured memories from text and persist them."""
        extracted = self.extractor.extract_from_text(text, source_type=source_type)
        for m in extracted:
            await self.store_memory(
                content=m.content,
                category=m.category.value,
                importance=m.importance_score,
                source_type=m.source_type,
            )
            # If explicit preference, also sync to user_corrections / preferences
            if m.category == MemoryCategory.PREFERENCE:
                await self.db.record_user_correction(
                    correction_id=f"corr_{int(time.time()*1000)}",
                    session_id=None,
                    original_behavior="Default behavior",
                    user_correction=m.content,
                    category="preference",
                    learned_rule=m.content,
                    confidence=m.importance_score,
                )
        return extracted

    async def process_turn(
        self, user_content: str, assistant_content: str
    ) -> List[ExtractedMemory]:
        """Analyze a full dialogue turn, extract facts/preferences, and persist them."""
        extracted = self.extractor.extract_from_conversation(user_content, assistant_content)
        for m in extracted:
            await self.store_memory(
                content=m.content,
                category=m.category.value,
                importance=m.importance_score,
                source_type=m.source_type,
            )
            if m.category == MemoryCategory.PREFERENCE:
                await self.db.record_user_correction(
                    correction_id=f"corr_{int(time.time()*1000)}",
                    session_id=None,
                    original_behavior="Dialogue turn",
                    user_correction=m.content,
                    category="preference",
                    learned_rule=m.content,
                    confidence=m.importance_score,
                )
        return extracted

    async def retrieve_relevant(
        self, query: str, top_k: int = 5
    ) -> List[RetrievedMemory]:
        """Retrieve relevant semantic memories for context assembly."""
        return await self.retriever.retrieve(query=query, top_k=top_k)

    async def record_episode(
        self,
        session_id: Optional[str],
        goal_summary: str,
        plan_dag: Dict[str, Any],
        actions_taken: List[Dict[str, Any]],
        success: bool,
        importance_score: float = 0.5,
        reflection_notes: str = "",
    ) -> str:
        """Record an episodic action/outcome trajectory in SQLite."""
        episode_id = f"ep_{int(time.time()*1000)}"
        assert self.db._db is not None
        async with self.db._lock:
            await self.db._db.execute(
                """
                INSERT INTO episodes
                (id, session_id, goal_summary, plan_dag, actions_taken, success, importance_score, reflection_notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    episode_id,
                    session_id,
                    goal_summary,
                    json.dumps(plan_dag),
                    json.dumps(actions_taken),
                    success,
                    importance_score,
                    reflection_notes,
                ),
            )
            await self.db._db.commit()
        return episode_id

    async def prune_decayed(self, threshold: float = 0.15) -> int:
        """Run memory decay pruning."""
        count, _ = await self.pruner.prune_stale_memories(retention_threshold=threshold)
        return count
