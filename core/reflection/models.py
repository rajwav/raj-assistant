"""Data models and schemas for Self Reflection Engine."""

from enum import Enum
import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ReflectionType(str, Enum):
    IDENTITY = "identity"                  # Who am I / What are my goals / projects
    DECISION_RETROSPECTIVE = "decision"    # Why did you recommend X instead of Y
    STRATEGIC_NEXT_STEPS = "strategic"     # What should I focus on next
    PURPOSE_AND_VISION = "purpose"         # Why am I building RAJ OS


class ReflectionResult(BaseModel):
    """Structured response from the Self Reflection Engine."""

    query: str
    reflection_type: ReflectionType
    direct_answer: str
    insights: List[str] = Field(default_factory=list)
    relevant_goals: List[str] = Field(default_factory=list)
    relevant_principles: List[str] = Field(default_factory=list)
    confidence: float = 0.95
    created_at: float = Field(default_factory=time.time)
