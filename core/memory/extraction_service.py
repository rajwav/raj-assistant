"""Memory Extraction Service for natural language explicit memory commands in RAJ OS (`core/memory/extraction_service.py`).

Detects intent:
- 'remember' (e.g., 'remember my birthday is 28/nov/2004', 'remember that...')
- 'save this' (e.g., 'save this: I prefer FastAPI')
- 'don't forget' / 'dont forget' (e.g., 'don't forget my goal is to launch InnoSphere')
- 'my goal is' (e.g., 'my goal is to build an autonomous company')
- 'i prefer' / 'my preference is' (e.g., 'I prefer Python and SQLite')

Extracts structured MemoryItem with Category, Content, Importance, StorageType (PERMANENT)
and persists directly to semantic_memory and SQLite memory tables.
"""

import logging
import re
import time
from typing import Any, Dict, Optional, Tuple

from .database import DatabaseManager
from .lifecycle import MemoryLifecycleManager
from .models import MemoryCategory, MemoryItem, StorageType

logger = logging.getLogger("raj.memory.extraction_service")

# Explicit Intent Trigger Regex Patterns
MEMORY_TRIGGER_PATTERNS = [
    re.compile(r"^(?:please\s+)?remember\b(?:\s*:\s*|\s+that\s+|\s+)", re.IGNORECASE),
    re.compile(r"^(?:please\s+)?save\s+(?:this\s+to\s+memory|to\s+memory|this)\b(?:\s*:\s*|\s+)", re.IGNORECASE),
    re.compile(r"^(?:please\s+)?(?:don't|dont)\s+forget\b(?:\s*that\s+|\s*:\s*|\s+)", re.IGNORECASE),
    re.compile(r"^(?:note\s+that\s+|keep\s+in\s+mind\s+that\s+|store\s+this\b(?:\s*:\s*|\s+))", re.IGNORECASE),
]

GOAL_PATTERNS = [
    re.compile(r"\b(?:my\s+goal\s+is\s+to|my\s+goal\s+is|i\s+want\s+to\s+build|aiming\s+to\s+build|target\s+is\s+to)\s+([^.!?\n]+)", re.IGNORECASE),
]

PREFERENCE_PATTERNS = [
    re.compile(r"\b(?:i\s+prefer|my\s+preference\s+is|i\s+always\s+use|always\s+use|i\s+like\s+to\s+use)\s+([^.!?\n]+)", re.IGNORECASE),
    re.compile(r"\b(?:do\s+not\s+use|don't\s+use|never\s+use|avoid\s+using)\s+([^.!?\n]+)", re.IGNORECASE),
]

IDENTITY_PATTERNS = [
    re.compile(r"\b(?:my\s+birthday\s+is|i\s+was\s+born\s+on|my\s+name\s+is|i\s+am\s+an?\s+|my\s+role\s+is)\s+([^.!?\n]+)", re.IGNORECASE),
]


class MemoryExtractionService:
    """Service for identifying explicit memory commands and persisting permanent memories."""

    def __init__(self, db: Optional[DatabaseManager] = None, lifecycle: Optional[MemoryLifecycleManager] = None):
        self.db = db
        self.lifecycle = lifecycle or (MemoryLifecycleManager(db) if db else None)

    def detect_memory_intent(self, text: str) -> bool:
        """Check if user message contains explicit intent to record a memory."""
        if not text or not text.strip():
            return False

        trimmed = text.strip()

        # 1. Check direct command prefixes
        for pat in MEMORY_TRIGGER_PATTERNS:
            if pat.search(trimmed):
                return True

        # 2. Check standalone goal, preference, or identity declarations
        lowered = trimmed.lower()
        if lowered.startswith("my goal is") or lowered.startswith("i prefer") or lowered.startswith("my preference is"):
            return True
        if lowered.startswith("my birthday is") or lowered.startswith("i was born on"):
            return True

        return False

    def extract_memory(self, text: str) -> Optional[MemoryItem]:
        """Parse natural language command into a structured MemoryItem."""
        if not self.detect_memory_intent(text):
            return None

        trimmed = text.strip()
        cleaned_content = trimmed

        # Strip trigger prefix
        for pat in MEMORY_TRIGGER_PATTERNS:
            match = pat.search(cleaned_content)
            if match:
                cleaned_content = cleaned_content[match.end():].strip()
                break

        if not cleaned_content:
            return None

        # Clean trailing punctuation if any
        cleaned_content = cleaned_content.rstrip("!.")

        # Determine Category
        category = MemoryCategory.KNOWLEDGE
        lowered = cleaned_content.lower()

        if any(kw in lowered for kw in ["birthday", "born on", "my name is", "i am an", "i am a", "my bio", "my age"]):
            category = MemoryCategory.IDENTITY
        elif any(kw in lowered for kw in ["goal", "want to build", "aiming to", "mission is", "target is", "building"]):
            category = MemoryCategory.GOAL
        elif any(kw in lowered for kw in ["prefer", "preference", "always use", "never use", "don't use", "dark mode", "light mode"]):
            category = MemoryCategory.PREFERENCE
        elif any(kw in lowered for kw in ["project", "repository", "repo", "codebase", "stack"]):
            category = MemoryCategory.PROJECT

        # Format clean capitalized content statement
        final_content = cleaned_content[0].upper() + cleaned_content[1:] if len(cleaned_content) > 1 else cleaned_content.upper()

        return MemoryItem(
            content=final_content,
            category=category,
            storage_type=StorageType.PERMANENT,
            confidence=1.0,
            importance=0.95,
            source_type="explicit_user",
            metadata={"raw_prompt": text, "extracted_at": time.time()},
        )

    async def process_and_save(self, text: str) -> Optional[Tuple[MemoryItem, str]]:
        """Extract memory from user message, save to database, and return item with user confirmation."""
        item = self.extract_memory(text)
        if not item:
            return None

        if self.lifecycle:
            await self.lifecycle.create_memory(
                content=item.content,
                category=item.category,
                storage_type=StorageType.PERMANENT,
                source_type="explicit_user",
                is_explicit=True,
            )
        elif self.db:
            mem_mgr = MemoryLifecycleManager(self.db)
            await mem_mgr.create_memory(
                content=item.content,
                category=item.category,
                storage_type=StorageType.PERMANENT,
                source_type="explicit_user",
                is_explicit=True,
            )

        # If it is an explicit goal, record goal in goal tracker
        if item.category == MemoryCategory.GOAL and self.db:
            try:
                goal_id = f"goal_{int(time.time()*1000)}"
                await self.db.create_goal(
                    goal_id=goal_id,
                    title=item.content,
                    description=f"Explicitly requested by user: {text}",
                    priority=9,
                )
            except Exception as e:
                logger.debug(f"Goal creation sync: {e}")

        # If preference, record in user corrections / preferences
        if item.category == MemoryCategory.PREFERENCE and self.db:
            try:
                await self.db.record_user_correction(
                    correction_id=f"corr_{int(time.time()*1000)}",
                    session_id=None,
                    original_behavior="Default behavior",
                    user_correction=item.content,
                    category="preference",
                    learned_rule=item.content,
                    confidence=0.95,
                )
            except Exception as e:
                logger.debug(f"Preference sync: {e}")

        confirmation_msg = f"Saved to permanent memory: \"{item.content}\" ({item.category.value.upper()})"
        return item, confirmation_msg
