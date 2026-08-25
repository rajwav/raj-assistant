"""Cognitive Orchestrator for RAJ OS."""

import logging
from pathlib import Path
import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from ..actions.models import ActionProposal, ActionStatus
from ..actions.registry import ActionRegistry
from ..actions.validator import ActionValidator
from ..memory.database import DatabaseManager
from ..security.audit import SecurityAuditLogger
from ..security.permissions import PermissionRing
from ..security.policy import SecurityPolicyManager
from ..skills.matcher import SkillMatcher
from ..skills.registry import SkillRegistry
from .planner import TaskPlanner
from .state import OrchestratorState
from .types import ExecutionMode, GoalPlan, PlanStep

logger = logging.getLogger("raj.orchestrator")


class OrchestrationResult(BaseModel):
    """The complete result package returned by the Cognitive Orchestrator."""

    mode: ExecutionMode
    goal: str
    plan: Optional[GoalPlan] = None
    task_id: Optional[str] = None
    proposals: List[ActionProposal] = Field(default_factory=list)
    direct_response: Optional[str] = None
    required_capabilities: List[str] = Field(default_factory=list)
    overall_risk: str = "RING_1"
    created_at: float = Field(default_factory=time.time)


class CognitiveOrchestrator:
    """The central intelligence coordinator reasoning about goals and generating safe Action Proposals."""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db
        self.planner = TaskPlanner()
        self.validator = ActionValidator()
        self.security = SecurityPolicyManager()
        self.audit = SecurityAuditLogger()
        self.registry = ActionRegistry(db=db)
        self.skill_registry = SkillRegistry(db=db)
        self.skill_matcher = SkillMatcher()
        self.state = OrchestratorState(session_id=f"orch_{int(time.time())}")

    def classify_intent_mode(self, text: str) -> ExecutionMode:
        """Classify user intent into INFO_ONLY, PLAN_ONLY, or ACTION_PROPOSAL."""
        lower = text.strip().lower()

        # 1. Action Execution Triggers
        is_action = (
            any(kw in lower for kw in [
                "scaffold", "new app", "write file", "edit file", "modify",
                "delete file", "create file", "run command", "install", "execute",
                "git commit", "deploy", "run test", "run tests", "pytest", "run pytest",
                "python", "run python", "test"
            ])
            or ("project" in lower and any(v in lower for v in ["create", "build", "make", "setup", "start", "develop", "init"]))
            or ("app" in lower and any(v in lower for v in ["create", "build", "make", "setup", "develop"]))
            or ("file" in lower and any(v in lower for v in ["create", "write", "generate", "make", "edit", "touch", "add"]))
            or any(ext in lower for ext in [".py", ".ts", ".js", ".html", ".css", ".json", ".rs", ".go"])
        )
        if is_action:
            return ExecutionMode.ACTION_PROPOSAL

        # 2. Planning Triggers
        plan_keywords = ["how should we", "architect", "plan for", "steps to", "strategy for", "design", "how to build", "how to create"]
        if any(kw in lower for kw in plan_keywords):
            return ExecutionMode.PLAN_ONLY

        return ExecutionMode.INFO_ONLY

    async def orchestrate(self, user_query: str) -> OrchestrationResult:
        """Main entry point: analyze intention, create plan, and generate safe Action Proposals."""
        mode = self.classify_intent_mode(user_query)

        if mode == ExecutionMode.INFO_ONLY:
            return OrchestrationResult(
                mode=mode,
                goal=user_query,
                direct_response=f"Conversational request: '{user_query}' requires no external tool actions.",
            )

        # Check for learned skill match
        skills = await self.skill_registry.list_skills()
        matched = self.skill_matcher.match(user_query, skills)
        matched_skill = matched[0] if matched else None

        # 1. Generate Goal Plan
        if matched_skill:
            logger.info(f"Using learned skill workflow for: '{matched_skill.name}'")
            skill_steps = [
                PlanStep(
                    step_id=f"step_{i+1}",
                    title=ws.name,
                    description=ws.description or ws.name,
                    target_tool=ws.tool,
                    ring_level=ws.ring_level,
                    reversible=True,
                )
                for i, ws in enumerate(matched_skill.workflow_steps)
            ]
            plan = GoalPlan(
                goal=f"{matched_skill.name}: {user_query}",
                description=matched_skill.description,
                steps=skill_steps,
                required_capabilities=matched_skill.required_capabilities,
            )
        else:
            plan = self.planner.plan(user_query)

        self.state.set_plan(plan)

        # 2. Register Task in SQLite Database
        task_id = f"task_{plan.plan_id}"
        if self.db and self.db._db:
            try:
                await self.db.create_task(
                    task_id=task_id,
                    title=plan.goal,
                    description=plan.description,
                    status="in_progress",
                    assigned_agent="CognitiveOrchestrator",
                )
            except Exception as e:
                logger.error(f"Failed to record task in database: {e}")

        proposals: List[ActionProposal] = []
        target_file = plan.metadata.get("target_file", "main.py") if plan.metadata else "main.py"
        target_dir = str(Path(target_file).parent) if "/" in target_file else "src"

        for i, step in enumerate(plan.steps):
            if not step.target_tool:
                continue

            # Synthesize ActionProposal arguments based on tool and goal
            args: Dict[str, Any] = {}
            reversible = True

            if matched_skill and i < len(matched_skill.workflow_steps):
                args = dict(matched_skill.workflow_steps[i].parameters)
            elif step.target_tool == "filesystem.mkdir":
                args = {"path": target_dir if target_dir != "." else "src", "create_parents": True}
            elif step.target_tool == "filesystem.write":
                fn_name = "hello_world" if "hello" in plan.goal.lower() else "main"
                file_content = f'"""Generated by RAJ OS for: {plan.goal}"""\n\n\ndef {fn_name}():\n    print("Hello from RAJ OS!")\n\n\nif __name__ == "__main__":\n    {fn_name}()\n'
                args = {"path": target_file, "content": file_content}
            elif step.target_tool == "filesystem.read":
                args = {"path": target_file}
            elif step.target_tool == "terminal.exec":
                if "pytest" in plan.goal.lower():
                    cmd = "pytest tests/unit/test_environment.py"
                elif "python" in plan.goal.lower():
                    cmd = "python -V"
                elif "test" in step.title.lower():
                    cmd = "pytest tests/unit/test_environment.py"
                else:
                    cmd = "ls"
                args = {"command": cmd}
                reversible = False

            # Create proposal linked to task_id
            proposal = ActionProposal(
                plan_id=plan.plan_id,
                task_id=task_id if (self.db and self.db._db) else None,
                step_number=step.step_number,
                intent=step.title,
                tool=step.target_tool,
                arguments=args,
                risk_level=step.risk_level,
                reversible=reversible,
            )

            # Safety Validation
            is_valid, val_msg = self.validator.validate(proposal)
            if not is_valid:
                proposal.status = ActionStatus.REJECTED
                logger.warning(f"Proposal {proposal.id} failed safety validation: {val_msg}")
                continue

            # Permission Ring Security Evaluation
            perm_eval = self.security.evaluate(proposal)
            self.audit.log_evaluation(proposal.id, proposal.tool, perm_eval)
            proposal.risk_level = perm_eval.ring.value
            proposal.requires_user_confirmation = perm_eval.requires_user_confirmation

            if not perm_eval.is_allowed:
                proposal.status = ActionStatus.REJECTED
            else:
                proposal.status = ActionStatus.VALIDATED

            # Register Proposal in memory & SQLite
            await self.registry.register(proposal)
            proposals.append(proposal)

        return OrchestrationResult(
            mode=mode,
            goal=plan.goal,
            plan=plan,
            task_id=task_id,
            proposals=proposals,
            required_capabilities=plan.required_capabilities,
            overall_risk=plan.overall_risk,
        )
