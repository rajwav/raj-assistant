"""Data models for Knowledge Graph, Concept Nodes, and Spaced Learning in RAJ OS."""

from datetime import datetime, timezone
from enum import Enum
import time
import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class KnowledgeCategory(str, Enum):
    AI_ML = "ai_ml"
    SYSTEM_DESIGN = "system_design"
    SOFTWARE_ENGINEERING = "software_engineering"
    DATA_ANALYSIS = "data_analysis"
    ALGORITHMS = "algorithms"
    FOUNDER_STARTUP = "founder_startup"
    GENERAL = "general"


class RelationshipType(str, Enum):
    RELATED_TO = "related_to"
    PREREQUISITE_FOR = "prerequisite_for"
    SUBTOPIC_OF = "subtopic_of"
    APPLIED_IN = "applied_in"


class ConceptNode(BaseModel):
    """A unit of learned technical or domain knowledge in the knowledge graph."""

    id: str = Field(default_factory=lambda: f"concept_{uuid.uuid4().hex[:8]}")
    name: str
    category: KnowledgeCategory = KnowledgeCategory.GENERAL
    summary: str
    key_takeaways: List[str] = Field(default_factory=list)
    mastery_level: float = Field(default=0.5, ge=0.0, le=1.0)
    review_interval_days: int = 1
    last_reviewed_at: Optional[str] = None
    next_review_due: Optional[str] = None
    source_uri: Optional[str] = None
    created_at: float = Field(default_factory=time.time)
    updated_at: float = Field(default_factory=time.time)


class ConceptRelationship(BaseModel):
    """A directional or semantic edge between two concepts in the knowledge graph."""

    id: str = Field(default_factory=lambda: f"rel_{uuid.uuid4().hex[:8]}")
    source_concept_id: str
    target_concept_id: str
    relationship_type: RelationshipType = RelationshipType.RELATED_TO
    weight: float = 1.0
    created_at: float = Field(default_factory=time.time)


class LearningExtractionResult(BaseModel):
    """Extracted knowledge structure from user learning notes or text."""

    topic: str
    category: KnowledgeCategory
    summary: str
    concepts: List[str] = Field(default_factory=list)
    skills_mastered: List[str] = Field(default_factory=list)
    related_to: List[str] = Field(default_factory=list)
    confidence: float = 0.95


class SpacedReviewItem(BaseModel):
    """An item scheduled for today's revision session."""

    concept_id: str
    name: str
    category: KnowledgeCategory
    mastery_level: float
    review_interval_days: int
    due_status: str = "due_today" # 'due_today', 'overdue', 'mastered'
