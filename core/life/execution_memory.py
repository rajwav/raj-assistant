"""Execution Pattern Learner discovering productivity trends and empirical insights."""

from datetime import datetime, timezone
import logging
import uuid
from typing import Any, Dict, List, Optional
from ..knowledge.graph import KnowledgeGraph
from ..memory.database import DatabaseManager
from ..memory.models import MemoryCategory, StorageType
from .models import (
    DailyContext,
    LifeTask,
    ProductivityInsight,
    TaskCategory,
    TaskStatus,
)

logger = logging.getLogger("raj.life.execution_memory")


class ExecutionPatternLearner:
    """Analyzes historical life execution, identifies productivity patterns, and syncs insights to permanent memory."""

    def __init__(self, db: DatabaseManager, kg: Optional[KnowledgeGraph] = None):
        self.db = db
        self.kg = kg or KnowledgeGraph(db)

    async def analyze_productivity_patterns(self) -> List[ProductivityInsight]:
        """Examine daily contexts, task completions, and habit histories to extract actionable insights."""
        insights: List[ProductivityInsight] = []

        # 1. Sleep vs Energy & Consistency Correlation
        contexts_dicts = await self.db.list_daily_contexts(limit=60)
        contexts = [DailyContext(**c) for c in contexts_dicts]

        if len(contexts) >= 3:
            good_sleep = [c for c in contexts if c.sleep_hours and c.sleep_hours >= 7.5]
            poor_sleep = [c for c in contexts if c.sleep_hours and c.sleep_hours < 6.5]

            avg_energy_good = sum(c.energy_rating for c in good_sleep) / len(good_sleep) if good_sleep else 0.0
            avg_energy_poor = sum(c.energy_rating for c in poor_sleep) / len(poor_sleep) if poor_sleep else 0.0

            if good_sleep and poor_sleep and (avg_energy_good - avg_energy_poor) >= 1.5:
                insights.append(
                    ProductivityInsight(
                        pattern_type="SLEEP_CORRELATION",
                        title="Sleep Multiplier on Daily Energy",
                        observation=f"Days with >=7.5h sleep average {round(avg_energy_good, 1)}/10 energy vs {round(avg_energy_poor, 1)}/10 on <6.5h sleep.",
                        confidence=0.90,
                        recommended_action="Protect 7.5h to 8.0h sleep window before critical architecture/coding days.",
                        discovered_at=datetime.now(timezone.utc).isoformat(),
                    )
                )

        # 2. Task Completion Velocity by Category
        all_tasks_dicts = await self.db.list_life_tasks(limit=100)
        tasks = [LifeTask(**t) for t in all_tasks_dicts]

        if len(tasks) >= 5:
            cat_counts: Dict[str, int] = {}
            cat_completed: Dict[str, int] = {}
            for t in tasks:
                c = t.category.value
                cat_counts[c] = cat_counts.get(c, 0) + 1
                if t.status == TaskStatus.COMPLETED:
                    cat_completed[c] = cat_completed.get(c, 0) + 1

            best_cat = None
            best_rate = 0.0
            for c, total in cat_counts.items():
                if total >= 2:
                    rate = cat_completed.get(c, 0) / total
                    if rate > best_rate:
                        best_rate = rate
                        best_cat = c

            if best_cat and best_rate >= 0.6:
                insights.append(
                    ProductivityInsight(
                        pattern_type="CATEGORY_VELOCITY",
                        title=f"High Execution Velocity in {best_cat}",
                        observation=f"Task completion rate in category '{best_cat}' is {int(best_rate * 100)}% across {cat_counts[best_cat]} tasks.",
                        confidence=0.85,
                        recommended_action=f"Leverage momentum in {best_cat} to tackle complex multi-step objectives.",
                        discovered_at=datetime.now(timezone.utc).isoformat(),
                    )
                )

        # 3. Habit Momentum Baseline
        habits_dicts = await self.db.list_habits(active_only=True)
        if habits_dicts:
            total_active = len(habits_dicts)
            avg_streak = sum(h.get("current_streak", 0) for h in habits_dicts) / total_active
            if avg_streak >= 5.0:
                insights.append(
                    ProductivityInsight(
                        pattern_type="HABIT_MOMENTUM",
                        title="Strong Habit Discipline Momentum",
                        observation=f"Active habits maintain an average continuous streak of {round(avg_streak, 1)} days across {total_active} routines.",
                        confidence=0.92,
                        recommended_action="Introduce new habit stacking rules while momentum remains strong.",
                        discovered_at=datetime.now(timezone.utc).isoformat(),
                    )
                )

        return insights

    async def sync_insights_to_memory(self, insights: List[ProductivityInsight]) -> List[str]:
        """Persist learned productivity insights into Semantic Memory and Knowledge Graph."""
        synced_ids: List[str] = []
        for item in insights:
            mem_id = f"mem_pins_{uuid.uuid4().hex[:8]}"
            content = f"Productivity Insight: [{item.title}] - {item.observation} Recommendation: {item.recommended_action}"

            try:
                await self.db.add_semantic_memory(
                    memory_id=mem_id,
                    category=MemoryCategory.IDENTITY.value,
                    content=content,
                    storage_type=StorageType.PERMANENT.value,
                    importance=item.confidence,
                    source_type="execution_pattern_learner",
                    is_explicit=True,
                )

                # Link concept in Knowledge Graph
                try:
                    await self.kg.add_concept(
                        name=item.title[:40],
                        summary=f"Productivity Rule: {item.observation}",
                    )
                except Exception as e:
                    logger.debug(f"KG link note: {e}")

                synced_ids.append(mem_id)
                logger.info(f"Learned & synced productivity insight '{item.title}' [{mem_id}].")
            except Exception as e:
                logger.warning(f"Failed to sync productivity insight: {e}")

        return synced_ids
