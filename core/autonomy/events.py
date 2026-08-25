"""Event definitions and payload models for RAJ OS Autonomy Layer."""

from enum import Enum
import time
import uuid
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class EventType(str, Enum):
    GOAL_PROGRESS_CHANGED = "GOAL_PROGRESS_CHANGED"
    MEMORY_CREATED = "MEMORY_CREATED"
    MEMORY_CONFLICT_FOUND = "MEMORY_CONFLICT_FOUND"
    DAILY_PLAN_CREATED = "DAILY_PLAN_CREATED"
    TASK_COMPLETED = "TASK_COMPLETED"
    SYSTEM_HEALTH_WARNING = "SYSTEM_HEALTH_WARNING"
    PROVIDER_OFFLINE = "PROVIDER_OFFLINE"
    WORKSPACE_CHANGED = "WORKSPACE_CHANGED"
    MORNING_BRIEFING_TRIGGERED = "MORNING_BRIEFING_TRIGGERED"
    EVENING_REFLECTION_TRIGGERED = "EVENING_REFLECTION_TRIGGERED"
    DOCUMENT_CREATED = "DOCUMENT_CREATED"
    DOCUMENT_UPDATED = "DOCUMENT_UPDATED"
    DOCUMENT_DELETED = "DOCUMENT_DELETED"
    DOCUMENT_SECURITY_ALERT = "DOCUMENT_SECURITY_ALERT"
    BROWSER_PAGE_CHANGED = "BROWSER_PAGE_CHANGED"
    BROWSER_SECURITY_ALERT = "BROWSER_SECURITY_ALERT"
    LIFE_CONTEXT_UPDATED = "LIFE_CONTEXT_UPDATED"
    HABIT_COMPLETED = "HABIT_COMPLETED"
    DECISION_RECORDED = "DECISION_RECORDED"
    LIFE_TASK_UPDATED = "LIFE_TASK_UPDATED"



class EventPriority(str, Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    URGENT = "URGENT"


class AutonomyEvent(BaseModel):
    """Immutable event envelope passed through the Autonomy Event Bus."""

    id: str = Field(default_factory=lambda: f"evt_{uuid.uuid4().hex[:8]}")
    event_type: EventType
    timestamp: float = Field(default_factory=time.time)
    payload: Dict[str, Any] = Field(default_factory=dict)
    source: str = "system"
    priority: EventPriority = EventPriority.NORMAL
