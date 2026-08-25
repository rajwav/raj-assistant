"""Memory Lifecycle Manager for RAJ OS."""

from datetime import datetime, timedelta, timezone
import json
import logging
import time
from typing import Any, Dict, List, Optional
from .classifier import MemoryClassifier
from .database import DatabaseManager
from .models import MemoryCategory, MemoryItem, StorageType
from .scoring import ImportanceScoringEngine

logger = logging.getLogger("raj.memory.lifecycle")


class MemoryLifecycleManager:
    """Manages the full lifecycle of MemoryItems: Creation, Promotion, Demotion, Expiry, Pruning."""

    def __init__(self, db: DatabaseManager):
        self.db = db
        self.classifier = MemoryClassifier()
        self.scorer = ImportanceScoringEngine()

    async def create_memory(
        self,
        content: str,
        category: Optional[MemoryCategory] = None,
        storage_type: Optional[StorageType] = None,
        expires_in_seconds: Optional[int] = None,
        source_type: str = "conversation",
        is_explicit: bool = False,
    ) -> MemoryItem:
        """Classify, score, and persist a new MemoryItem."""
        # 1. Classify if category not provided
        if category is None or storage_type is None:
            c, s, conf = self.classifier.classify(content)
            category = category or c
            storage_type = storage_type or s
            confidence = conf
        else:
            confidence = 1.0

        if category == MemoryCategory.IGNORE:
            logger.debug(f"Ignoring ephemeral filler: '{content}'")
            return MemoryItem(content=content, category=MemoryCategory.IGNORE, storage_type=StorageType.TEMPORARY)

        # 2. Compute initial importance score
        importance = self.scorer.calculate_initial_score(
            category=category,
            confidence=confidence,
            source_type=source_type,
            is_explicit=is_explicit,
        )

        # 3. Calculate expiry timestamp if applicable
        expires_at = None
        if expires_in_seconds is not None:
            expires_at = (datetime.now(timezone.utc) + timedelta(seconds=expires_in_seconds)).isoformat()
            storage_type = StorageType.TEMPORARY
        elif storage_type == StorageType.TEMPORARY:
            # Default 24-hour expiry for temporary items
            expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()

        item = MemoryItem(
            content=content,
            category=category,
            storage_type=storage_type,
            confidence=confidence,
            importance=importance,
            source_type=source_type,
            expires_at=expires_at,
        )

        # 4. Persist to SQLite
        assert self.db._db is not None
        async with self.db._lock:
            await self.db._db.execute(
                """
                INSERT INTO semantic_memory 
                (id, content, source_type, importance, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (item.id, item.content, item.category.value, item.importance, item.created_at),
            )
            await self.db._db.commit()

        logger.info(f"Created {storage_type.value} memory [{category.value}]: '{content[:40]}...' (Score: {importance})")
        return item

    async def promote(self, memory_id: str) -> Optional[MemoryItem]:
        """Promote a memory to PERMANENT status with decay immunity."""
        assert self.db._db is not None
        async with self.db._lock:
            await self.db._db.execute(
                "UPDATE semantic_memory SET importance = 1.0 WHERE id = ?", (memory_id,)
            )
            await self.db._db.commit()
        logger.info(f"Promoted memory {memory_id} to PERMANENT status.")
        return await self.get_memory_by_id(memory_id)

    async def demote(self, memory_id: str, new_importance: float = 0.3) -> Optional[MemoryItem]:
        """Demote a memory to TEMPORARY/lower priority status."""
        assert self.db._db is not None
        async with self.db._lock:
            await self.db._db.execute(
                "UPDATE semantic_memory SET importance = ? WHERE id = ?", (new_importance, memory_id)
            )
            await self.db._db.commit()
        logger.info(f"Demoted memory {memory_id} to lower importance ({new_importance}).")
        return await self.get_memory_by_id(memory_id)

    async def reinforce(self, memory_id: str, boost: float = 0.05) -> Optional[MemoryItem]:
        """Reinforce memory item upon retrieval or access."""
        item = await self.get_memory_by_id(memory_id)
        if not item:
            return None
        updated_item = self.scorer.reinforce(item, boost=boost)
        assert self.db._db is not None
        async with self.db._lock:
            await self.db._db.execute(
                "UPDATE semantic_memory SET importance = ? WHERE id = ?",
                (updated_item.importance, memory_id),
            )
            await self.db._db.commit()
        return updated_item

    async def delete_memory(self, memory_id: str) -> bool:
        """Permanently delete a memory record."""
        assert self.db._db is not None
        async with self.db._lock:
            cur = await self.db._db.execute("DELETE FROM semantic_memory WHERE id = ?", (memory_id,))
            await self.db._db.commit()
            return cur.rowcount > 0

    async def forget_matching(self, keyword_or_phrase: str) -> int:
        """Find and delete memories containing the keyword or phrase."""
        assert self.db._db is not None
        async with self.db._lock:
            cur = await self.db._db.execute(
                "DELETE FROM semantic_memory WHERE content LIKE ?", (f"%{keyword_or_phrase}%",)
            )
            # Also clean matching user corrections
            await self.db._db.execute(
                "DELETE FROM user_corrections WHERE learned_rule LIKE ? OR user_correction LIKE ?",
                (f"%{keyword_or_phrase}%", f"%{keyword_or_phrase}%"),
            )
            await self.db._db.commit()
            return cur.rowcount

    async def cleanup_expired(self) -> int:
        """Purge temporary memories with low importance (<0.2) or expired retention."""
        assert self.db._db is not None
        async with self.db._lock:
            cur = await self.db._db.execute(
                "DELETE FROM semantic_memory WHERE source_type = 'temporary' AND importance < 0.2"
            )
            await self.db._db.commit()
            logger.info(f"Purged {cur.rowcount} expired/low-importance temporary memories.")
            return cur.rowcount

    async def get_memory_by_id(self, memory_id: str) -> Optional[MemoryItem]:
        assert self.db._db is not None
        async with self.db._db.execute(
            "SELECT id, content, source_type, importance, created_at FROM semantic_memory WHERE id = ?",
            (memory_id,),
        ) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            return MemoryItem(
                id=row["id"],
                content=row["content"],
                category=MemoryCategory(row["source_type"]) if row["source_type"] in MemoryCategory._value2member_map_ else MemoryCategory.KNOWLEDGE,
                importance=float(row["importance"] or 0.5),
                created_at=str(row["created_at"]),
            )

    async def list_memories(self, category: Optional[str] = None, limit: int = 50) -> List[MemoryItem]:
        assert self.db._db is not None
        sql = "SELECT id, content, source_type, importance, created_at FROM semantic_memory"
        params: List[Any] = []
        if category:
            sql += " WHERE source_type = ?"
            params.append(category)
        sql += " ORDER BY importance DESC, created_at DESC LIMIT ?"
        params.append(limit)

        async with self.db._db.execute(sql, tuple(params)) as cur:
            rows = await cur.fetchall()
            items = []
            for r in rows:
                imp = float(r["importance"] or 0.5)
                st_type = StorageType.TEMPORARY if imp < 0.50 else StorageType.PERMANENT
                cat = MemoryCategory(r["source_type"]) if r["source_type"] in MemoryCategory._value2member_map_ else MemoryCategory.KNOWLEDGE
                items.append(
                    MemoryItem(
                        id=r["id"],
                        content=r["content"],
                        category=cat,
                        storage_type=st_type,
                        importance=imp,
                        created_at=str(r["created_at"]),
                    )
                )
            return items

    async def get_memory_summary(self) -> Dict[str, Any]:
        """Aggregate statistical summary of current memory store."""
        assert self.db._db is not None
        async with self.db._db.execute("SELECT COUNT(*), AVG(importance) FROM semantic_memory") as cur:
            total_count, avg_importance = await cur.fetchone() or (0, 0.0)

        async with self.db._db.execute(
            "SELECT source_type, COUNT(*) FROM semantic_memory GROUP BY source_type"
        ) as cur:
            breakdown = {row[0]: row[1] for row in await cur.fetchall()}

        return {
            "total_semantic_memories": total_count,
            "average_importance": round(avg_importance or 0.0, 2),
            "category_breakdown": breakdown,
        }
