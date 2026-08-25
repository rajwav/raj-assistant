"""Hierarchical Task Planner for RAJ OS Cognitive Orchestrator."""

import re
from typing import List, Optional
from .types import GoalPlan, PlanStep, StepStatus


def extract_target_file(text: str) -> Optional[str]:
    """Extract target filename from user prompt (e.g. 'hello.py', 'src/main.rs')."""
    # Matches patterns like 'called hello.py', 'named app.py', 'file test.py', or standalone filename.ext
    m = re.search(r"\b(?:called|named|file)\s+([a-zA-Z0-9_\-\.\/]+\.[a-zA-Z0-9]+)\b", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"\b([a-zA-Z0-9_\-]+\.(?:py|js|ts|tsx|jsx|rs|go|html|css|json|yaml|yml|md|sql))\b", text, re.IGNORECASE)
    if m2:
        return m2.group(1).strip()
    return None


class TaskPlanner:
    """Deconstructs user goals into structured, capability-aware PlanSteps."""

    def plan(self, goal: str) -> GoalPlan:
        clean_goal = goal.strip()
        steps: List[PlanStep] = []
        capabilities = set()
        overall_risk = "RING_1"

        lower = clean_goal.lower()
        target_file = extract_target_file(clean_goal)

        # 1. Project / Scaffold Generation Intent
        is_project = (
            any(w in lower for w in ["scaffold", "new app", "setup project", "portfolio website", "fastapi router"])
            or ("project" in lower and any(v in lower for v in ["create", "build", "make", "setup", "start", "develop", "init"]))
            or ("app" in lower and any(v in lower for v in ["create", "build", "make", "setup", "develop"]))
        )

        # 2. Single File Creation / Modification Intent
        is_file_op = (
            target_file is not None
            or any(w in lower for w in ["write file", "edit file", "modify", "refactor", "update code", "create file"])
            or ("file" in lower and any(v in lower for v in ["create", "write", "generate", "make", "edit", "touch", "add"]))
        )

        if is_project and not target_file:
            capabilities.update(["filesystem", "terminal"])
            overall_risk = "RING_2"

            steps.append(
                PlanStep(
                    step_number=1,
                    title="Initialize Project Directory Structure",
                    description=f"Create root workspace directory and package folders for: {clean_goal}",
                    target_tool="filesystem.mkdir",
                    required_capabilities=["filesystem"],
                    risk_level="RING_2",
                )
            )
            steps.append(
                PlanStep(
                    step_number=2,
                    title="Generate Core Application Files & Configurations",
                    description="Write source code files, dependencies (requirements.txt / package.json), and entrypoints",
                    target_tool="filesystem.write",
                    required_capabilities=["filesystem"],
                    risk_level="RING_2",
                )
            )
            steps.append(
                PlanStep(
                    step_number=3,
                    title="Install Dependencies & Setup Virtualenv",
                    description="Execute package manager installation inside project workspace",
                    target_tool="terminal.exec",
                    required_capabilities=["terminal"],
                    risk_level="RING_2",
                )
            )
            steps.append(
                PlanStep(
                    step_number=4,
                    title="Run Test Verification & Lint Suite",
                    description="Verify syntax, unit tests, and runtime initialization",
                    target_tool="terminal.exec",
                    required_capabilities=["terminal"],
                    risk_level="RING_1",
                )
            )

        elif is_file_op:
            capabilities.add("filesystem")
            overall_risk = "RING_2"
            filename = target_file or "main.py"

            steps.append(
                PlanStep(
                    step_number=1,
                    title="Create Target File Directory Structure",
                    description=f"Ensure parent directory exists for {filename}",
                    target_tool="filesystem.mkdir",
                    required_capabilities=["filesystem"],
                    risk_level="RING_2",
                )
            )
            steps.append(
                PlanStep(
                    step_number=2,
                    title=f"Generate and Write File Content ({filename})",
                    description=f"Write source code to {filename}",
                    target_tool="filesystem.write",
                    required_capabilities=["filesystem"],
                    risk_level="RING_2",
                )
            )
            steps.append(
                PlanStep(
                    step_number=3,
                    title=f"Verify File Creation and Syntax ({filename})",
                    description=f"Read and verify {filename} integrity",
                    target_tool="filesystem.read",
                    required_capabilities=["filesystem"],
                    risk_level="RING_1",
                )
            )

        # 3. Terminal Execution / Testing Intent
        elif any(w in lower for w in ["run test", "run pytest", "pytest", "execute command", "build", "run script", "deploy", "run python"]):
            capabilities.add("terminal")
            overall_risk = "RING_2"
            
            cmd = "pytest" if "pytest" in lower else ("python -V" if "python" in lower else "pytest")
            steps.append(
                PlanStep(
                    step_number=1,
                    title=f"Execute Terminal Command ({cmd})",
                    description=f"Run sandboxed command for: {clean_goal}",
                    target_tool="terminal.exec",
                    required_capabilities=["terminal"],
                    risk_level="RING_2",
                )
            )

        # 4. General / Research / Planning Intent
        else:
            steps.append(
                PlanStep(
                    step_number=1,
                    title="Synthesize Architectural Blueprint & Steps",
                    description=f"Formulate comprehensive solution for: {clean_goal}",
                    target_tool=None,
                    required_capabilities=[],
                    risk_level="RING_0",
                )
            )

        return GoalPlan(
            goal=clean_goal,
            description=f"Automated execution plan for: {clean_goal}",
            steps=steps,
            required_capabilities=list(capabilities) or ["reasoning"],
            overall_risk=overall_risk,
            metadata={"target_file": target_file} if target_file else {},
        )
