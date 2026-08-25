"""Skill Executor executing learned multi-step workflow routines."""

import logging
from typing import Any, Dict, List, Optional
import uuid

from ..actions.models import ActionProposal
from ..security.permissions import PermissionRing
from ..orchestrator.types import ExecutionPlan, PlanStep
from ..tools.executor import ToolExecutor
from .models import Skill, WorkflowStep

logger = logging.getLogger("raj.skills.executor")


class SkillExecutor:
    """Executes learned Skill workflows using the Permission-Ring validated ToolExecutor."""

    def __init__(self, tool_executor: Optional[ToolExecutor] = None):
        self.tool_executor = tool_executor

    def to_execution_plan(self, skill: Skill, target_goal: str) -> ExecutionPlan:
        """Convert a Skill's workflow steps into a validated Orchestrator ExecutionPlan."""
        plan_steps: List[PlanStep] = []

        for i, ws in enumerate(skill.workflow_steps):
            step = PlanStep(
                step_number=i + 1,
                title=ws.name,
                description=ws.description or ws.name,
                target_tool=ws.tool,
                required_capabilities=[ws.tool.split(".")[0]] if "." in ws.tool else [ws.tool],
                risk_level=f"RING_{ws.ring_level}",
            )
            plan_steps.append(step)

        return ExecutionPlan(
            goal=f"Execute Skill: {skill.name} — {target_goal}",
            steps=plan_steps,
            required_capabilities=skill.required_capabilities,
            overall_risk="MEDIUM" if any(ws.ring_level >= 2 for ws in skill.workflow_steps) else "LOW",
        )

    async def execute_skill(self, skill: Skill, custom_params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Directly execute workflow steps through ToolExecutor with permission validation."""
        results: List[Dict[str, Any]] = []
        overall_success = True

        for step in skill.workflow_steps:
            params = dict(step.parameters)
            if custom_params:
                params.update(custom_params)

            proposal = ActionProposal(
                id=f"act_{uuid.uuid4().hex[:6]}",
                intent=step.description or step.name,
                tool=step.tool,
                arguments=params,
                risk_level=f"RING_{step.ring_level}" if isinstance(step.ring_level, int) else str(step.ring_level),
                reversible=True if "write" in step.tool else False,
            )

            if self.tool_executor:
                try:
                    res = await self.tool_executor.execute_proposal(proposal)
                    results.append({"step": step.name, "success": res.success, "output": res.output, "error": res.error})
                    if not res.success:
                        overall_success = False
                        break
                except Exception as e:
                    results.append({"step": step.name, "success": False, "error": str(e)})
                    overall_success = False
                    break
            else:
                results.append({"step": step.name, "success": True, "output": "Plan created successfully (Dry Run)"})

        skill.record_execution(success=overall_success)
        return {
            "skill_name": skill.name,
            "success": overall_success,
            "steps_executed": len(results),
            "step_results": results,
            "updated_success_rate": skill.success_rate,
            "usage_count": skill.usage_count,
        }
