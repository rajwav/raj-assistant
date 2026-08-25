"""Orchestrator state management and execution tracking."""

import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from .types import ExecutionMode, GoalPlan, PlanStep, StepStatus


class OrchestratorState(BaseModel):
    """Tracks the live runtime state of the central Cognitive Orchestrator."""

    session_id: str
    active_plan: Optional[GoalPlan] = None
    current_step_index: int = 0
    execution_mode: ExecutionMode = ExecutionMode.INFO_ONLY
    capabilities_available: List[str] = Field(
        default_factory=lambda: ["filesystem", "terminal", "sqlite", "git"]
    )
    last_action_id: Optional[str] = None
    history_records: List[Dict[str, Any]] = Field(default_factory=list)
    updated_at: float = Field(default_factory=time.time)

    def set_plan(self, plan: GoalPlan) -> None:
        self.active_plan = plan
        self.current_step_index = 0
        self.execution_mode = ExecutionMode.ACTION_PROPOSAL if plan.steps else ExecutionMode.PLAN_ONLY
        self.updated_at = time.time()

    def advance_step(self) -> Optional[PlanStep]:
        if not self.active_plan or self.current_step_index >= len(self.active_plan.steps):
            return None
        current = self.active_plan.steps[self.current_step_index]
        current.status = StepStatus.COMPLETED
        self.current_step_index += 1
        self.updated_at = time.time()
        if self.current_step_index < len(self.active_plan.steps):
            next_step = self.active_plan.steps[self.current_step_index]
            next_step.status = StepStatus.IN_PROGRESS
            return next_step
        return None

    def clear(self) -> None:
        self.active_plan = None
        self.current_step_index = 0
        self.execution_mode = ExecutionMode.INFO_ONLY
        self.updated_at = time.time()
