"""Data models for Multi-Horizon Strategic Goals and Alignment in RAJ OS."""

from datetime import datetime, timezone
from enum import Enum
import time
import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class GoalHorizon(str, Enum):
    LIFE = "life"              # Multi-year founder vision (e.g. "Build InnoSphere into an AI company")
    YEARLY = "yearly"          # Annual target (e.g. "Achieve AI/ML mastery and launch initial MVP")
    QUARTERLY = "quarterly"    # 90-day milestone (e.g. "Complete Deep Learning & Transformers roadmap")
    MONTHLY = "monthly"        # 30-day focus (e.g. "Finish Deep Learning core module")
    WEEKLY = "weekly"          # 7-day sprint (e.g. "Implement Attention layer in PyTorch")
    DAILY = "daily"            # 24-hour tactical focus (e.g. "Study transformers 1 hour")


class GoalStatus(str, Enum):
    ACTIVE = "active"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PAUSED = "paused"
    ABANDONED = "abandoned"


class StrategicGoal(BaseModel):
    """A strategic objective anchored across a time horizon."""

    id: str = Field(default_factory=lambda: f"goal_{uuid.uuid4().hex[:8]}")
    title: str
    description: Optional[str] = None
    horizon: GoalHorizon = GoalHorizon.QUARTERLY
    parent_goal_id: Optional[str] = None
    priority: int = Field(default=5, ge=1, le=10)
    progress: float = Field(default=0.0, ge=0.0, le=1.0)
    status: GoalStatus = GoalStatus.ACTIVE
    blockers: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    target_date: Optional[str] = None
    created_at: float = Field(default_factory=time.time)
    updated_at: float = Field(default_factory=time.time)


class GoalHierarchyNode(BaseModel):
    """Tree node representing a goal and its recursive sub-goals."""

    goal: StrategicGoal
    children: List["GoalHierarchyNode"] = Field(default_factory=list)


class AlignmentEvaluation(BaseModel):
    """Evaluation result of whether a proposed action/task aligns with active goals."""

    task: str
    alignment_score: float = Field(ge=0.0, le=1.0) # 0.0 to 1.0 (0% to 100%)
    primary_aligned_goal: Optional[str] = None
    horizon_matched: Optional[GoalHorizon] = None
    reason: str
    suggestion: Optional[str] = None
    priority_recommendation: str = "medium" # 'high', 'medium', 'low', 'deprioritize'
    evaluated_at: float = Field(default_factory=time.time)
