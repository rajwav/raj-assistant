"""User Persona schema and manager for RAJ OS."""

from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml
from pydantic import BaseModel, Field


class WorkingStyle(BaseModel):
    bias_for_action: bool = True
    depth: str = "rigorous_architectural"
    communication_density: str = "high"
    prefers_code_over_explanations: bool = True


class UserPreferences(BaseModel):
    primary_language: str = "Python"
    backend_framework: str = "FastAPI"
    database_preference: str = "SQLite_first"
    testing_framework: str = "pytest"
    git_conventions: str = "conventional_commits"
    custom_rules: List[str] = Field(default_factory=list)


class UserProfile(BaseModel):
    name: str = "Raj"
    role: str = "AI Systems Architect & Founder"
    working_style: WorkingStyle = Field(default_factory=WorkingStyle)
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    active_priorities: List[str] = Field(default_factory=list)


UserPersona = UserProfile


class PersonaDocument(BaseModel):
    user: UserProfile = Field(default_factory=UserProfile)


class PersonaManager:
    """Manages loading, validation, and global access to the User Persona."""

    def __init__(self, config_path: Optional[Path | str] = None):
        self.config_path = Path(config_path) if config_path else None
        self._persona: Optional[UserProfile] = None

    def load(self, path: Optional[Path | str] = None) -> UserProfile:
        target_path = Path(path) if path else self.config_path
        if target_path and target_path.exists():
            with open(target_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
                doc = PersonaDocument(**data)
                self._persona = doc.user
                return self._persona

        # Default fallback
        self._persona = UserProfile()
        return self._persona

    @property
    def current(self) -> UserProfile:
        if self._persona is None:
            return self.load()
        return self._persona

    def to_system_prompt_snippet(self) -> str:
        p = self.current
        priorities_str = "\n".join([f"- {pr}" for pr in p.active_priorities]) or "- Autonomous computing excellence"
        return (
            f"### USER PERSONA & PROFILE\n"
            f"- User Name: {p.name}\n"
            f"- Role: {p.role}\n"
            f"- Working Style: Bias for Action={p.working_style.bias_for_action}, "
            f"Depth={p.working_style.depth}, Density={p.working_style.communication_density}, "
            f"Code-First={p.working_style.prefers_code_over_explanations}\n"
            f"- Tech Stack Preferences: Language={p.preferences.primary_language}, "
            f"Framework={p.preferences.backend_framework}, DB={p.preferences.database_preference}, "
            f"Tests={p.preferences.testing_framework}, Git={p.preferences.git_conventions}\n"
            f"- Active Priorities:\n{priorities_str}\n"
        )
