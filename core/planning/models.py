"""Data models for Executive Daily Planning, Prioritization, and Reflection."""

from datetime import datetime, timezone
from enum import Enum
import time
import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TaskPriorityRank(str, Enum):
    P1_CRITICAL = "P1" # Top mission-critical priority
    P2_IMPORTANT = "P2" # Secondary milestone enabler
    P3_HABITUAL = "P3" # Personal development / health / routine


class PriorityItem(BaseModel):
    """A prioritized task item for daily execution."""

    id: str = Field(default_factory=lambda: f"task_{uuid.uuid4().hex[:6]}")
    title: str
    rank: TaskPriorityRank = TaskPriorityRank.P1_CRITICAL
    category: str = "project" # 'goal', 'learning', 'project', 'health'
    priority_score: float = 0.90 # 0.0 to 1.0
    reason: str = ""
    aligned_goal_id: Optional[str] = None
    estimated_minutes: int = 90
    time_block: Optional[str] = "09:00 - 11:30"
    is_completed: bool = False


class DailyPlan(BaseModel):
    """An executive daily operational plan."""

    id: str = Field(default_factory=lambda: f"plan_{uuid.uuid4().hex[:8]}")
    date_str: str # 'YYYY-MM-DD'
    top_priorities: List[PriorityItem] = Field(default_factory=list)
    deep_work_blocks: List[str] = Field(default_factory=list)
    learning_tasks: List[str] = Field(default_factory=list)
    project_tasks: List[str] = Field(default_factory=list)
    avoided_tasks: List[str] = Field(default_factory=list)
    created_at: float = Field(default_factory=time.time)


class DailyReflection(BaseModel):
    """Evening reflection capturing execution, blockers, lessons, and consistency."""

    id: str = Field(default_factory=lambda: f"ref_{uuid.uuid4().hex[:8]}")
    date_str: str
    plan_id: Optional[str] = None
    completed_tasks: List[str] = Field(default_factory=list)
    failed_or_deferred_tasks: List[str] = Field(default_factory=list)
    lessons_learned: List[str] = Field(default_factory=list)
    blockers: List[str] = Field(default_factory=list)
    consistency_score: float = 1.0 # 0.0 to 1.0
    reflection_notes: str = ""
    created_at: float = Field(default_factory=time.time)


class ExecutiveBriefing(BaseModel):
    """Morning Executive Briefing briefing the user on the day's strategic trajectory."""

    date_str: str
    greeting: str
    mission_statement: str
    top_priorities: List[PriorityItem] = Field(default_factory=list)
    deep_work_blocks: List[str] = Field(default_factory=list)
    avoid_list: List[str] = Field(default_factory=list)
    consistency_streak: int = 1
