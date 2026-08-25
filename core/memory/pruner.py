"""Memory Decay & Exponential Pruning Engine for RAJ OS."""

from datetime import datetime, timezone
import math
from typing import Any, Dict, List, Tuple
from .database import DatabaseManager


class MemoryPruner:
    """Manages continuous exponential memory decay and garbage collection."""

    def __init__(self, db: DatabaseManager, default_lambda: float = 0.05):
        self.db = db
        self.decay_lambda = default_lambda  # Daily decay rate

    def compute_retention_score(
        self, initial_importance: float, days_elapsed: float, is_critical: bool = False
    ) -> float:
        """Compute the decayed retention score R = I * exp(-lambda * delta_t)."""
        if is_critical or initial_importance >= 0.90:
            # Critical rules and explicit preferences have minimal decay
            effective_lambda = self.decay_lambda * 0.05
        else:
            effective_lambda = self.decay_lambda

        retention = initial_importance * math.exp(-effective_lambda * max(0.0, days_elapsed))
        return round(retention, 4)

    async def prune_stale_memories(
        self, retention_threshold: float = 0.15, dry_run: bool = False
    ) -> Tuple[int, List[Dict[str, Any]]]:
        """Scan semantic memories, calculate decayed retention, and delete/archive stale items."""
        assert self.db._db is not None

        # Fetch all semantic memory entries
        async with self.db._db.execute(
            "SELECT id, content, importance, created_at FROM semantic_memory"
        ) as cur:
            rows = await cur.fetchall()

        now = datetime.now(timezone.utc)
        to_prune: List[Dict[str, Any]] = []

        for r in rows:
            mem_id = r["id"]
            content = r["content"]
            importance = float(r["importance"] or 0.5)
            created_at_str = str(r["created_at"])

            try:
                # Parse SQLite ISO timestamp
                created_dt = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                if created_dt.tzinfo is None:
                    created_dt = created_dt.replace(tzinfo=timezone.utc)
                days_elapsed = (now - created_dt).total_seconds() / 86400.0
            except Exception:
                days_elapsed = 0.0

            current_retention = self.compute_retention_score(importance, days_elapsed)

            if current_retention < retention_threshold:
                to_prune.append({
                    "id": mem_id,
                    "content": content,
                    "initial_importance": importance,
                    "decayed_retention": current_retention,
                    "days_elapsed": round(days_elapsed, 2),
                })

        # Delete from DB if not dry run
        if not dry_run and to_prune:
            ids = [p["id"] for p in to_prune]
            placeholders = ",".join("?" for _ in ids)
            async with self.db._lock:
                await self.db._db.execute(
                    f"DELETE FROM semantic_memory WHERE id IN ({placeholders})", tuple(ids)
                )
                await self.db._db.commit()

        return len(to_prune), to_prune
