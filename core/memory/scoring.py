"""Importance Scoring Engine for RAJ OS Memory Items."""

from typing import Optional
from .models import MemoryCategory, MemoryItem


CATEGORY_BASE_WEIGHTS = {
    MemoryCategory.IDENTITY: 0.95,
    MemoryCategory.PREFERENCE: 0.90,
    MemoryCategory.GOAL: 0.88,
    MemoryCategory.PROCEDURAL: 0.85,
    MemoryCategory.PROJECT: 0.80,
    MemoryCategory.KNOWLEDGE: 0.70,
    MemoryCategory.TEMPORARY: 0.40,
    MemoryCategory.IGNORE: 0.05,
}

SOURCE_RELIABILITY = {
    "explicit_user": 1.0,
    "user_override": 1.0,
    "conversation": 0.85,
    "observed": 0.70,
    "manual": 0.90,
}


class ImportanceScoringEngine:
    """Calculates multidimensional importance scores and handles reinforcement."""

    def calculate_initial_score(
        self,
        category: MemoryCategory,
        confidence: float = 1.0,
        source_type: str = "conversation",
        is_explicit: bool = False,
    ) -> float:
        """Calculate initial importance score based on category, source, and confidence."""
        if is_explicit or source_type in ("explicit_user", "user_override"):
            return 1.0

        base_weight = CATEGORY_BASE_WEIGHTS.get(category, 0.50)
        source_weight = SOURCE_RELIABILITY.get(source_type, 0.80)

        # Formula: Base * (0.6 + 0.2 * Source + 0.2 * Confidence)
        score = base_weight * (0.60 + 0.20 * source_weight + 0.20 * confidence)
        return round(min(1.0, max(0.0, score)), 3)

    def reinforce(self, item: MemoryItem, boost: float = 0.05) -> MemoryItem:
        """Reinforce memory upon access or user confirmation."""
        item.access_count += 1
        # Increase importance up to 1.0
        new_importance = min(1.0, item.importance + boost)
        item.importance = round(new_importance, 3)
        return item
