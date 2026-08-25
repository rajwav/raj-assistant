"""Data models and schemas for RAJ OS Skill Learning & Workflow Memory Engine."""

import time
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, Field


class WorkflowStep(BaseModel):
    """An individual atomic step inside a learned skill workflow."""

    id: str = Field(default_factory=lambda: f"step_{uuid.uuid4().hex[:6]}")
    name: str
    tool: str  # e.g. "filesystem.write", "terminal.exec", "workspace.scan"
    parameters: Dict[str, Any] = Field(default_factory=dict)
    description: str = ""
    ring_level: int = 2


class Skill(BaseModel):
    """Learned reusable workflow pattern."""

    id: str = Field(default_factory=lambda: f"skill_{uuid.uuid4().hex[:6]}")
    name: str
    description: str
    trigger_patterns: List[str] = Field(default_factory=list)
    required_capabilities: List[str] = Field(default_factory=list)
    workflow_steps: List[WorkflowStep] = Field(default_factory=list)
    success_rate: float = 1.0
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    procedural_memory_entry: Optional[str] = None
    created_at: float = Field(default_factory=time.time)
    updated_at: float = Field(default_factory=time.time)

    def record_execution(self, success: bool = True) -> None:
        """Update metrics after executing a skill workflow."""
        self.usage_count += 1
        if success:
            self.success_count += 1
        else:
            self.failure_count += 1
        
        self.success_rate = round(self.success_count / self.usage_count, 2)
        self.updated_at = time.time()
