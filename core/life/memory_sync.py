"""Life Memory Sync integrating Personal Life events with Semantic Memory and Knowledge Graph."""

import logging
import uuid
from typing import Any, Dict, Optional
from ..knowledge.graph import KnowledgeGraph
from ..memory.database import DatabaseManager
from ..memory.models import MemoryCategory, StorageType
from .models import Decision, Habit, LifeEveningReflection, LifeTask

logger = logging.getLogger("raj.life.memory_sync")


class LifeMemorySync:
    """Synchronizes daily life events, strategic decisions, and reflections into permanent memory."""

    def __init__(self, db: DatabaseManager, kg: Optional[KnowledgeGraph] = None):
        self.db = db
        self.kg = kg or KnowledgeGraph(db)

    async def sync_daily_reflection(self, reflection: LifeEveningReflection) -> Optional[str]:
        """Record daily reflection lessons and consistency in Semantic Memory."""
        if not reflection.lessons_learned and reflection.consistency_score < 0.5:
            return None

        memory_id = f"mem_ref_{uuid.uuid4().hex[:8]}"
        lessons_text = "; ".join(reflection.lessons_learned) if reflection.lessons_learned else "Maintained discipline"
        content = (
            f"Daily Life Retrospective ({reflection.date}): Consistency {int(reflection.consistency_score * 100)}%. "
            f"Lessons & Insights: {lessons_text}. {reflection.notes}".strip()
        )

        try:
            await self.db.add_semantic_memory(
                memory_id=memory_id,
                category=MemoryCategory.IDENTITY.value,
                content=content,
                storage_type=StorageType.PERMANENT.value,
                importance=0.80 if reflection.consistency_score >= 0.7 else 0.60,
                source_type="daily_reflection",
                is_explicit=True,
            )
            logger.info(f"Synced daily reflection for {reflection.date} to semantic memory [{memory_id}].")
            return memory_id
        except Exception as e:
            logger.warning(f"Failed to sync daily reflection to memory: {e}")
            return None

    async def sync_decision(self, decision: Decision) -> Optional[str]:
        """Record strategic decision and link to Knowledge Graph."""
        if not decision.chosen_option:
            return None

        memory_id = f"mem_dec_{uuid.uuid4().hex[:8]}"
        content = (
            f"Strategic Decision: '{decision.title}'. Chosen Option: '{decision.chosen_option}'. "
            f"Rationale: {decision.rationale}. Context: {decision.context}"
        )

        try:
            await self.db.add_semantic_memory(
                memory_id=memory_id,
                category=MemoryCategory.KNOWLEDGE.value,
                content=content,
                storage_type=StorageType.PERMANENT.value,
                importance=0.88 if decision.impact_level.value in ("HIGH", "CRITICAL") else 0.75,
                source_type="decision_journal",
                is_explicit=True,
            )

            # Link into Knowledge Graph concept
            try:
                await self.kg.add_concept(
                    name=decision.title[:40],
                    summary=f"Decision: {decision.chosen_option} - {decision.rationale[:200]}",
                )
            except Exception as e:
                logger.debug(f"KG link note: {e}")

            logger.info(f"Synced decision '{decision.title}' to memory [{memory_id}].")
            return memory_id
        except Exception as e:
            logger.warning(f"Failed to sync decision to memory: {e}")
            return None

    async def sync_habit_milestone(self, habit: Habit) -> Optional[str]:
        """Record habit streak milestone in permanent memory."""
        if habit.current_streak not in (7, 14, 21, 30, 50, 100, 365):
            return None

        memory_id = f"mem_hbt_{uuid.uuid4().hex[:8]}"
        content = (
            f"Habit Milestone: Achieved {habit.current_streak}-day streak on '{habit.title}' "
            f"({habit.frequency.value} routine)."
        )

        try:
            await self.db.add_semantic_memory(
                memory_id=memory_id,
                category=MemoryCategory.IDENTITY.value,
                content=content,
                storage_type=StorageType.PERMANENT.value,
                importance=0.85,
                source_type="habit_tracker",
                is_explicit=True,
            )
            logger.info(f"Recorded habit milestone ({habit.current_streak} days) for '{habit.title}'.")
            return memory_id
        except Exception as e:
            logger.warning(f"Failed to sync habit milestone: {e}")
            return None

    async def sync_major_task_completion(self, task: LifeTask) -> Optional[str]:
        """Record high-priority task completion in episodic memory."""
        if task.priority < 4:
            return None

        memory_id = f"mem_tsk_{uuid.uuid4().hex[:8]}"
        content = f"Major Task Completed: '{task.title}' [{task.category.value}] (Priority {task.priority}/5)."

        try:
            await self.db.add_semantic_memory(
                memory_id=memory_id,
                category=MemoryCategory.GOAL.value,
                content=content,
                storage_type=StorageType.PERMANENT.value,
                importance=0.80,
                source_type="life_task",
                is_explicit=True,
            )
            return memory_id
        except Exception as e:
            logger.warning(f"Failed to sync major task completion: {e}")
            return None
