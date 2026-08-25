"""Project Architecture Analyzer generating layered architecture summaries."""

from pathlib import Path
from typing import Dict, List, Optional
from .models import ArchitectureSummary, WorkspaceProfile
from .scanner import WorkspaceScanner


class ArchitectureAnalyzer:
    """Analyzes workspace directory structure and dependencies to synthesize architecture models."""

    def __init__(self, scanner: Optional[WorkspaceScanner] = None):
        self.scanner = scanner or WorkspaceScanner()

    def analyze(self, profile: Optional[WorkspaceProfile] = None) -> ArchitectureSummary:
        """Construct layered architecture blueprint."""
        if profile is None:
            profile = self.scanner.scan()

        layers: List[str] = []
        module_breakdown: Dict[str, str] = {}

        # 1. Identify Architectural Layers based on present directories
        key_dirs = set(profile.key_directories)

        if "apps" in key_dirs or "src/cli" in key_dirs or any("cli" in ep for ep in profile.entry_points):
            layers.append("CLI / Interface Layer (apps/cli)")
            module_breakdown["Interface Layer"] = "User interaction, REPL commands, Rich UI dashboards, terminal rendering"

        if "core" in key_dirs or "src" in key_dirs:
            layers.append("Core Cognitive Engine (core/)")
            module_breakdown["Kernel & Lifecycle"] = "System boot, event bus, health monitoring (core/kernel)"
            module_breakdown["Context Engineering"] = "Dynamic token budgets, persona loader, episodic memory injection (core/context)"
            module_breakdown["Cognitive Router"] = "Adaptive LLM model selection, vendor health gating (core/router)"
            module_breakdown["Orchestrator & Planner"] = "Goal decomposition, DAG planning, action proposals (core/orchestrator)"
            module_breakdown["Decision Intelligence"] = "Personalized reality-aligned strategic recommendations (core/decision)"

        if "memory" in key_dirs or any("memory" in d for d in key_dirs) or (Path(profile.root_path) / "core" / "memory").exists():
            layers.append("Memory & Persistence Layer (core/memory)")
            module_breakdown["Memory Engine"] = "SQLite persistence, exponential decay scoring, procedural skill library"

        if "tools" in key_dirs or (Path(profile.root_path) / "core" / "tools").exists():
            layers.append("Sandboxed Execution Layer (core/tools)")
            module_breakdown["Execution Tools"] = "Ring 2 atomic filesystem writes, sandboxed terminal execution, transaction rollback journal"

        if "tests" in key_dirs:
            module_breakdown["Verification Suite"] = "Unit and integration test suites with pytest"

        # Fallback default layering if custom
        if not layers:
            layers = [
                "Entrypoint Layer",
                "Business Logic / Modules",
                "Data & Storage Layer",
            ]

        # Construct Flow Diagram
        flow_lines = ["\n".join([f"  {layer}" + ("\n    ↓" if i < len(layers) - 1 else "") for i, layer in enumerate(layers)])]
        flow_diagram = "\n".join(flow_lines)

        summary_text = (
            f"Project: {profile.name}\n"
            f"Primary Language: {profile.primary_language}\n"
            f"Frameworks: {', '.join(profile.frameworks) or 'None'}\n\n"
            f"Architectural Flow:\n{flow_diagram}"
        )

        return ArchitectureSummary(
            project_name=profile.name,
            layers=layers,
            module_breakdown=module_breakdown,
            flow_diagram=flow_diagram,
            summary_text=summary_text,
        )
