"""Data models for RAJ OS Workspace Intelligence & Project Understanding Layer."""

import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class WorkspaceProfile(BaseModel):
    """Structured profile describing an active codebase and development environment."""

    name: str
    root_path: str
    primary_language: str = "Unknown"
    languages: List[str] = Field(default_factory=list)
    frameworks: List[str] = Field(default_factory=list)
    databases: List[str] = Field(default_factory=list)
    package_managers: List[str] = Field(default_factory=list)
    total_files: int = 0
    total_directories: int = 0
    entry_points: List[str] = Field(default_factory=list)
    config_files: List[str] = Field(default_factory=list)
    key_directories: List[str] = Field(default_factory=list)
    scanned_at: float = Field(default_factory=time.time)

    def summary(self) -> str:
        fws = ", ".join(self.frameworks) or "None detected"
        dbs = ", ".join(self.databases) or "None detected"
        entries = ", ".join(self.entry_points) or "None"
        return (
            f"Project: {self.name}\n"
            f"Language: {self.primary_language} ({', '.join(self.languages)})\n"
            f"Frameworks: {fws}\n"
            f"Databases: {dbs}\n"
            f"Files: {self.total_files} ({self.total_directories} directories)\n"
            f"Entry Points: {entries}"
        )


class ArchitectureSummary(BaseModel):
    """Architectural blueprint and component flow summary of a project."""

    project_name: str
    layers: List[str] = Field(default_factory=list)
    module_breakdown: Dict[str, str] = Field(default_factory=dict)
    flow_diagram: str = ""
    summary_text: str = ""


class GitStatusInfo(BaseModel):
    """Git repository status and commit tracking."""

    is_git_repo: bool = False
    branch: str = "main"
    latest_commit_hash: str = ""
    latest_commit_message: str = ""
    latest_commit_author: str = ""
    modified_files: List[str] = Field(default_factory=list)
    untracked_files: List[str] = Field(default_factory=list)
    staged_files: List[str] = Field(default_factory=list)
    has_uncommitted_changes: bool = False

    def summary(self) -> str:
        if not self.is_git_repo:
            return "Not a git repository."
        
        changes_count = len(self.modified_files) + len(self.untracked_files) + len(self.staged_files)
        changes_str = f"{changes_count} changes ({len(self.modified_files)} modified, {len(self.untracked_files)} untracked, {len(self.staged_files)} staged)" if changes_count > 0 else "Clean working tree"
        
        return (
            f"Branch: {self.branch}\n"
            f"Changes: {changes_str}\n"
            f"Last commit: {self.latest_commit_hash[:7]} - {self.latest_commit_message} ({self.latest_commit_author})"
        )


class WorkspaceHealth(BaseModel):
    """Health and readiness assessment for development workspace."""

    project_name: str
    has_git: bool = True
    has_venv: bool = True
    has_tests: bool = True
    has_type_config: bool = True
    warnings: List[str] = Field(default_factory=list)
    readiness_score: float = 1.0  # 0.0 to 1.0
