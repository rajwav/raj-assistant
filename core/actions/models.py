"""Action Proposal Data Models for RAJ OS."""

from enum import Enum
import time
import uuid
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class ActionStatus(str, Enum):
    PROPOSED = "proposed"
    VALIDATED = "validated"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


def generate_action_id() -> str:
    return f"act_{int(time.time()*1000)}_{uuid.uuid4().hex[:6]}"


class ActionProposal(BaseModel):
    """Structured action proposal protocol generated before any tool execution."""

    id: str = Field(default_factory=generate_action_id)
    plan_id: Optional[str] = None
    task_id: Optional[str] = None
    step_number: Optional[int] = None
    intent: str
    tool: str  # e.g., 'filesystem.write', 'filesystem.read', 'terminal.exec'
    arguments: Dict[str, Any] = Field(default_factory=dict)
    risk_level: str = "RING_2"  # 'RING_0', 'RING_1', 'RING_2', 'RING_3', 'RING_4'
    reversible: bool = True
    status: ActionStatus = ActionStatus.PROPOSED
    requires_user_confirmation: bool = False
    rollback_data: Dict[str, Any] = Field(default_factory=dict)
    created_at: float = Field(default_factory=time.time)
    executed_at: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
