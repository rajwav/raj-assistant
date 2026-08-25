"""Identity Context Builder synthesizing persona, goals, skills, workspace, and principles."""

import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from ..context.persona import PersonaManager
from ..memory.database import DatabaseManager
from ..memory.identity import WeightedIdentityMemoryRetriever
from ..skills.registry import SkillRegistry
from ..workspace.scanner import WorkspaceScanner

logger = logging.getLogger("raj.context.identity")


class IdentityProfile(BaseModel):
    """Structured representation of the user and system identity."""

    user_name: str = "Raj"
    role: str = "AI Systems Architect & Founder"
    mission: str = "Build autonomous AI systems & launch InnoSphere"
    active_goals: List[str] = Field(default_factory=list)
    current_projects: List[str] = Field(default_factory=list)
    technical_preferences: Dict[str, Any] = Field(default_factory=dict)
    skills: List[str] = Field(default_factory=list)
    principles: List[str] = Field(default_factory=list)
    retrieved_memories: List[str] = Field(default_factory=list)


class IdentityContextBuilder:
    """Synthesizes comprehensive user and system identity from SQLite databases and active layers."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        persona_mgr: Optional[PersonaManager] = None,
        skill_registry: Optional[SkillRegistry] = None,
        workspace_scanner: Optional[WorkspaceScanner] = None,
    ):
        self.db = db
        self.persona_mgr = persona_mgr or PersonaManager()
        self.skill_registry = skill_registry or SkillRegistry(db=db)
        self.workspace_scanner = workspace_scanner or WorkspaceScanner()
        self.retriever = WeightedIdentityMemoryRetriever(db) if db else None

    async def build_identity_profile(self, query: str = "Who am I?") -> IdentityProfile:
        """Assemble complete structured IdentityProfile from all knowledge sources."""
        user_p = self.persona_mgr.current

        # 1. Fetch Active Goals from Database
        active_goals = []
        if self.db and self.db._db:
            try:
                goals = await self.db.list_goals(status="active")
                active_goals = [f"{g['title']} (Priority: {g['priority']})" for g in goals[:5]]
            except Exception as e:
                logger.warning(f"Error fetching goals: {e}")

        if not active_goals:
            active_goals = [
                "Build autonomous AI systems (Priority: 10)",
                "Launch InnoSphere startup (Priority: 9)",
                "Master AI/ML system architecture (Priority: 8)",
            ]

        # 2. Fetch Workspace Project info
        current_projects = []
        try:
            profile = self.workspace_scanner.scan()
            fws = ", ".join(profile.frameworks) if profile.frameworks else "Python"
            current_projects.append(f"{profile.name} ({profile.primary_language}, {fws})")
        except Exception:
            current_projects.append("RAJ OS (Personal AI Operating System)")

        # 3. Fetch Procedural Skills
        skills_list = []
        try:
            skills = await self.skill_registry.list_skills()
            skills_list = [s.name for s in skills]
        except Exception:
            skills_list = ["FastAPI Project Bootstrap", "Pytest Suite Setup"]

        # 4. Fetch Principles & Learned Rules
        principles = [
            "Prefer simple, modular, scalable architectures during early startup stages",
            "Bias for Action: Deliver functional code over endless debate",
            "Local-first privacy: Protect sensitive credentials and internal memory",
        ]
        if self.db and self.db._db:
            try:
                corrections = await self.db.get_recent_user_corrections(limit=5)
                for c in corrections:
                    if c.get("learned_rule"):
                        principles.append(c["learned_rule"])
            except Exception:
                pass
                pass

        # 5. Retrieve Weighted Identity Memories
        retrieved_memories = []
        if self.retriever:
            try:
                mems = await self.retriever.retrieve_identity_memories(query=query, limit=5)
                retrieved_memories = [m["content"] for m in mems]
            except Exception as e:
                logger.warning(f"Error retrieving identity memories: {e}")

        tech_prefs = {
            "primary_language": getattr(user_p.preferences, "primary_language", "Python"),
            "backend_framework": getattr(user_p.preferences, "backend_framework", "FastAPI"),
            "database": getattr(user_p.preferences, "database_preference", "SQLite"),
            "testing": getattr(user_p.preferences, "testing_framework", "pytest"),
        }

        return IdentityProfile(
            user_name=user_p.name,
            role=user_p.role,
            mission="Build autonomous AI systems & launch InnoSphere startup",
            active_goals=active_goals,
            current_projects=current_projects,
            technical_preferences=tech_prefs,
            skills=skills_list,
            principles=principles,
            retrieved_memories=retrieved_memories,
        )

    async def build_identity_context_string(self, query: str = "Who am I?") -> str:
        """Render markdown identity context block for injection or direct answering."""
        prof = await self.build_identity_profile(query)

        goals_block = "\n".join([f"- {g}" for g in prof.active_goals])
        projects_block = "\n".join([f"- {p}" for p in prof.current_projects])
        skills_block = ", ".join(prof.skills) if prof.skills else "Python, FastAPI, System Architecture"
        principles_block = "\n".join([f"- {p}" for p in prof.principles])

        return (
            f"### RAJ PROFILE & IDENTITY CONTEXT\n"
            f"- User Name: {prof.user_name}\n"
            f"- Role: {prof.role}\n"
            f"- Mission: {prof.mission}\n\n"
            f"Active Strategic Goals:\n{goals_block}\n\n"
            f"Current Active Projects:\n{projects_block}\n\n"
            f"Technical Preferences:\n"
            f"- Language: {prof.technical_preferences.get('primary_language', 'Python')}\n"
            f"- Framework: {prof.technical_preferences.get('backend_framework', 'FastAPI')}\n"
            f"- Database: {prof.technical_preferences.get('database', 'SQLite')}\n"
            f"- Testing: {prof.technical_preferences.get('testing', 'pytest')}\n\n"
            f"Registered Procedural Skills:\n- {skills_block}\n\n"
            f"Core Principles:\n{principles_block}\n"
        )
