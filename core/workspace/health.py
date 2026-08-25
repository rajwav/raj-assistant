"""Workspace Health Assessment Subsystem."""

from pathlib import Path
from typing import List, Optional
from .models import WorkspaceHealth
from .scanner import WorkspaceScanner


class WorkspaceHealthChecker:
    """Evaluates workspace integrity, virtual environment setup, and testing setup."""

    def __init__(self, root_dir: Optional[Path | str] = None):
        self.root_dir = Path(root_dir) if root_dir else Path.cwd()
        self.scanner = WorkspaceScanner(self.root_dir)

    def check(self) -> WorkspaceHealth:
        """Run health diagnostics on the current workspace."""
        root = self.root_dir.resolve()
        profile = self.scanner.scan()

        warnings: List[str] = []
        has_git = (root / ".git").exists() or (root.parent / ".git").exists()
        has_venv = (root / ".venv").exists() or (root / "venv").exists()
        has_tests = (root / "tests").exists() or (root / "test").exists() or any("test" in f for f in profile.entry_points)
        has_config = bool(profile.config_files)

        if not has_git:
            warnings.append("Git repository not initialized in workspace.")
        if not has_venv and profile.primary_language == "Python":
            warnings.append("No active virtual environment (.venv) detected.")
        if not has_tests:
            warnings.append("No automated test suite directory (tests/) found.")
        if not has_config:
            warnings.append("No project configuration file (pyproject.toml/package.json) found.")

        # Compute readiness score
        checks = [has_git, has_venv or profile.primary_language != "Python", has_tests, has_config]
        passed = sum(1 for c in checks if c)
        readiness = round(passed / len(checks), 2)

        return WorkspaceHealth(
            project_name=profile.name,
            has_git=has_git,
            has_venv=has_venv,
            has_tests=has_tests,
            has_type_config=has_config,
            warnings=warnings,
            readiness_score=readiness,
        )
