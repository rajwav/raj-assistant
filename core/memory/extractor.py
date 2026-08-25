"""Cognitive Memory Extraction Engine for RAJ OS.

Analyzes conversations and text to extract:
- User Preferences & Working Style
- Architectural & Tactical Decisions
- Core Facts & Knowledge
- Project Information & Constraints
Assigns initial Importance Scores (0.0 to 1.0).
"""

from enum import Enum
import re
import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MemoryCategory(str, Enum):
    PREFERENCE = "preference"
    DECISION = "decision"
    FACT = "fact"
    PROJECT = "project"
    GENERAL = "general"


class ExtractedMemory(BaseModel):
    category: MemoryCategory
    content: str
    importance_score: float = 0.5
    source_type: str = "conversation"
    metadata: Dict[str, Any] = Field(default_factory=dict)


# Extraction Pattern Heuristics
PREFERENCE_PATTERNS = [
    re.compile(r"\b(?:i prefer|i like|i love|my preference is|i want you to always|always use)\s+([^.!?\n]+)", re.IGNORECASE),
    re.compile(r"\b(?:do not use|don't use|never use|avoid using)\s+([^.!?\n]+)", re.IGNORECASE),
    re.compile(r"\b(?:my style is|my working style is)\s+([^.!?\n]+)", re.IGNORECASE),
]

DECISION_PATTERNS = [
    re.compile(r"\b(?:we decided to|decided to|let's choose|we chose|let's go with|decision is to)\s+([^.!?\n]+)", re.IGNORECASE),
    re.compile(r"\b(?:architectural decision|design decision|chosen stack is)\s*[:=]?\s*([^.!?\n]+)", re.IGNORECASE),
]

FACT_PATTERNS = [
    re.compile(r"\b(?:remember that|note that|the fact is|keep in mind that)\s+([^.!?\n]+)", re.IGNORECASE),
    re.compile(r"\b(?:i am a|i am an|my name is|my role is)\s+([^.!?\n]+)", re.IGNORECASE),
]

PROJECT_PATTERNS = [
    re.compile(r"\b(?:the project is|the project repo is|building a project called)\s+([^.!?\n]+)", re.IGNORECASE),
    re.compile(r"\b(?:project goal is|milestone target is)\s+([^.!?\n]+)", re.IGNORECASE),
]


class MemoryExtractor:
    """Extracts structured memories and computes importance scores."""

    def extract_from_text(self, text: str, source_type: str = "conversation") -> List[ExtractedMemory]:
        memories: List[ExtractedMemory] = []
        if not text:
            return memories

        # 1. Preferences
        for pat in PREFERENCE_PATTERNS:
            for match in pat.finditer(text):
                extracted = match.group(0).strip()
                if len(extracted) > 10:
                    memories.append(
                        ExtractedMemory(
                            category=MemoryCategory.PREFERENCE,
                            content=extracted,
                            importance_score=0.90,  # Explicit preferences have high importance
                            source_type=source_type,
                            metadata={"matched_pattern": pat.pattern},
                        )
                    )

        # 2. Decisions
        for pat in DECISION_PATTERNS:
            for match in pat.finditer(text):
                extracted = match.group(0).strip()
                if len(extracted) > 10:
                    memories.append(
                        ExtractedMemory(
                            category=MemoryCategory.DECISION,
                            content=extracted,
                            importance_score=0.85,  # Decisions have high retention
                            source_type=source_type,
                            metadata={"matched_pattern": pat.pattern},
                        )
                    )

        # 3. Facts
        for pat in FACT_PATTERNS:
            for match in pat.finditer(text):
                extracted = match.group(0).strip()
                if len(extracted) > 8:
                    memories.append(
                        ExtractedMemory(
                            category=MemoryCategory.FACT,
                            content=extracted,
                            importance_score=0.80,
                            source_type=source_type,
                        )
                    )

        # 4. Project Information
        for pat in PROJECT_PATTERNS:
            for match in pat.finditer(text):
                extracted = match.group(0).strip()
                if len(extracted) > 10:
                    memories.append(
                        ExtractedMemory(
                            category=MemoryCategory.PROJECT,
                            content=extracted,
                            importance_score=0.80,
                            source_type=source_type,
                        )
                    )

        return self._deduplicate_memories(memories)

    def _deduplicate_memories(self, memories: List[ExtractedMemory]) -> List[ExtractedMemory]:
        seen = set()
        deduped = []
        for m in memories:
            clean = m.content.lower().strip()
            if clean not in seen:
                seen.add(clean)
                deduped.append(m)
        return deduped

    def extract_from_conversation(
        self, user_content: str, assistant_content: str
    ) -> List[ExtractedMemory]:
        """Extract memories from a user-assistant dialogue turn."""
        user_memories = self.extract_from_text(user_content, source_type="user_message")
        assistant_memories = self.extract_from_text(assistant_content, source_type="assistant_response")
        return self._deduplicate_memories(user_memories + assistant_memories)
