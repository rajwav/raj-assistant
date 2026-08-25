"""Memory Classifier for RAJ OS Cognitive Memory Engine."""

import re
from typing import Tuple
from .models import MemoryCategory, StorageType

# Pattern heuristics for categorization
IDENTITY_PATTERNS = [
    re.compile(r"\b(?:my name is|i am a|i am an|my role is|i work as|who i am)\b", re.IGNORECASE),
    re.compile(r"\b(?:i live in|my timezone is|my title is)\b", re.IGNORECASE),
]

PREFERENCE_PATTERNS = [
    re.compile(r"\b(?:i prefer|i like|my preference is|always use|never use|avoid using|my style)\b", re.IGNORECASE),
    re.compile(r"\b(?:i want you to always|format as|use strict)\b", re.IGNORECASE),
]

GOAL_PATTERNS = [
    re.compile(r"\b(?:my goal is|active goal|we aim to|milestone target|objective is|target is)\b", re.IGNORECASE),
    re.compile(r"\b(?:long-term vision|launch by|ship by|achieve)\b", re.IGNORECASE),
]

PROJECT_PATTERNS = [
    re.compile(r"\b(?:the project is|project repo|codebase is|architecture of|repository)\b", re.IGNORECASE),
    re.compile(r"\b(?:microservice|backend service|frontend app|raj os architecture)\b", re.IGNORECASE),
]

PROCEDURAL_PATTERNS = [
    re.compile(r"\b(?:how to|steps to|workflow recipe|runbook|procedure|instructions for)\b", re.IGNORECASE),
    re.compile(r"\b(?:first do|then run|after that execute)\b", re.IGNORECASE),
]

TEMPORARY_PATTERNS = [
    re.compile(r"\b(?:for now|today only|this afternoon|temporarily|just for today|in this session)\b", re.IGNORECASE),
    re.compile(r"\b(?:remind me in|expires in|until tomorrow)\b", re.IGNORECASE),
]

IGNORE_PATTERNS = [
    re.compile(r"^(?:ok|okay|thanks|thank you|cool|yes|no|got it|sure|yep|bye|hello|hi)$", re.IGNORECASE),
    re.compile(r"^\s*$", re.IGNORECASE),
]


class MemoryClassifier:
    """Classifies memory content into one of 8 memory categories with storage type."""

    def classify(self, text: str) -> Tuple[MemoryCategory, StorageType, float]:
        """Returns (Category, StorageType, Confidence)."""
        clean_text = text.strip()

        # 1. Check Ignore (Noise / Filler)
        if any(pat.match(clean_text) for pat in IGNORE_PATTERNS) or len(clean_text) < 4:
            return MemoryCategory.IGNORE, StorageType.TEMPORARY, 0.95

        # 2. Check Identity
        if any(pat.search(clean_text) for pat in IDENTITY_PATTERNS):
            return MemoryCategory.IDENTITY, StorageType.PERMANENT, 0.95

        # 3. Check Preferences
        if any(pat.search(clean_text) for pat in PREFERENCE_PATTERNS):
            return MemoryCategory.PREFERENCE, StorageType.PERMANENT, 0.92

        # 4. Check Goals
        if any(pat.search(clean_text) for pat in GOAL_PATTERNS):
            return MemoryCategory.GOAL, StorageType.PERMANENT, 0.90

        # 5. Check Temporary context
        if any(pat.search(clean_text) for pat in TEMPORARY_PATTERNS):
            return MemoryCategory.TEMPORARY, StorageType.TEMPORARY, 0.88

        # 6. Check Procedural / Skills
        if any(pat.search(clean_text) for pat in PROCEDURAL_PATTERNS):
            return MemoryCategory.PROCEDURAL, StorageType.PROCEDURAL, 0.85

        # 7. Check Project specifics
        if any(pat.search(clean_text) for pat in PROJECT_PATTERNS):
            return MemoryCategory.PROJECT, StorageType.PERMANENT, 0.85

        # 8. Default Knowledge / Facts
        return MemoryCategory.KNOWLEDGE, StorageType.PERMANENT, 0.75
