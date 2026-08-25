"""Skill Extractor analyzing action sequences and repeated workflows."""

from collections import Counter
import logging
from typing import Any, Dict, List, Optional
from .models import Skill, WorkflowStep

logger = logging.getLogger("raj.skills.extractor")


class SkillExtractor:
    """Detects recurring multi-step action patterns and extracts them as reusable Skills."""

    def __init__(self, repeat_threshold: int = 3):
        self.repeat_threshold = repeat_threshold
        self._action_history: List[List[Dict[str, Any]]] = []

    def record_workflow_execution(self, steps: List[Dict[str, Any]]) -> None:
        """Record a completed workflow sequence for pattern analysis."""
        if steps:
            self._action_history.append(steps)

    def extract_skill_from_sequence(
        self,
        name: str,
        description: str,
        trigger_patterns: List[str],
        raw_steps: List[Dict[str, Any]],
        required_capabilities: Optional[List[str]] = None,
    ) -> Skill:
        """Explicitly convert an action sequence into a validated Skill object."""
        workflow_steps: List[WorkflowStep] = []

        for i, s in enumerate(raw_steps):
            step = WorkflowStep(
                name=s.get("name", f"Step {i+1}"),
                tool=s.get("tool", "filesystem.write"),
                parameters=s.get("parameters", {}),
                description=s.get("description", ""),
                ring_level=s.get("ring_level", 2),
            )
            workflow_steps.append(step)

        req_caps = required_capabilities or ["filesystem.write", "terminal.exec"]
        memory_entry = f"Procedural workflow for '{name}': {description}"

        return Skill(
            name=name,
            description=description,
            trigger_patterns=trigger_patterns,
            required_capabilities=req_caps,
            workflow_steps=workflow_steps,
            success_rate=1.0,
            usage_count=1,
            success_count=1,
            procedural_memory_entry=memory_entry,
        )

    def detect_repeated_patterns(self) -> List[Dict[str, Any]]:
        """Identify workflow sequences that have occurred >= repeat_threshold times."""
        sequence_signatures = []
        for seq in self._action_history:
            sig = tuple((step.get("tool", ""), step.get("name", "")) for step in seq)
            sequence_signatures.append(sig)

        counts = Counter(sequence_signatures)
        repeated = []
        for sig, count in counts.items():
            if count >= self.repeat_threshold:
                repeated.append({
                    "signature": sig,
                    "count": count,
                    "suggestion": f"Workflow with {len(sig)} steps occurred {count} times. Create as reusable skill?",
                })
        return repeated
