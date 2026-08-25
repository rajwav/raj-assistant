"""Skill Registry managing persistent procedural skills and memory synchronization."""

import json
import logging
from typing import Dict, List, Optional
import yaml

from ..memory.database import DatabaseManager
from ..memory.lifecycle import MemoryLifecycleManager
from ..memory.models import MemoryCategory, StorageType
from .models import Skill, WorkflowStep

logger = logging.getLogger("raj.skills.registry")


class SkillRegistry:
    """Stores, queries, and synchronizes learned procedural Skills with SQLite."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        memory_mgr: Optional[MemoryLifecycleManager] = None,
    ):
        self.db = db
        self.memory_mgr = memory_mgr or (MemoryLifecycleManager(db) if db else None)
        self._in_memory_skills: Dict[str, Skill] = {}
        self._init_default_skills()

    def _init_default_skills(self) -> None:
        """Seed foundational procedural workflow skills."""
        # 1. FastAPI Project Bootstrap
        fastapi_skill = Skill(
            id="skill_fastapi_bootstrap",
            name="FastAPI Project Bootstrap",
            description="Scaffold a production-grade FastAPI application with AsyncIO, SQLite, and pytest suite.",
            trigger_patterns=[
                "create backend",
                "fastapi setup",
                "new backend",
                "create a new backend",
                "scaffold api",
                "fastapi project",
            ],
            required_capabilities=["filesystem.write", "terminal.exec"],
            workflow_steps=[
                WorkflowStep(
                    name="Create project structure",
                    tool="filesystem.write",
                    parameters={"path": "app/__init__.py", "content": '"""FastAPI App Package."""\n'},
                    description="Initialize application package structure",
                    ring_level=2,
                ),
                WorkflowStep(
                    name="Create FastAPI entry point",
                    tool="filesystem.write",
                    parameters={
                        "path": "app/main.py",
                        "content": 'from fastapi import FastAPI\n\napp = FastAPI(title="FastAPI Service")\n\n@app.get("/health")\ndef health():\n    return {"status": "ok"}\n',
                    },
                    description="Generate FastAPI main.py with health endpoint",
                    ring_level=2,
                ),
                WorkflowStep(
                    name="Create pytest test suite",
                    tool="filesystem.write",
                    parameters={
                        "path": "tests/test_api.py",
                        "content": 'def test_health():\n    assert True\n',
                    },
                    description="Scaffold initial unit test suite",
                    ring_level=2,
                ),
            ],
            success_rate=1.0,
            usage_count=5,
            success_count=5,
            procedural_memory_entry="Raj prefers starting Python backend projects with FastAPI + SQLite + pytest.",
        )
        self._in_memory_skills[fastapi_skill.id] = fastapi_skill

        # 2. Pytest Test Suite Setup
        pytest_skill = Skill(
            id="skill_pytest_setup",
            name="Pytest Test Suite Setup",
            description="Configure pytest fixtures, asyncio test mode, and conftest.py.",
            trigger_patterns=["setup tests", "add pytest", "test suite setup", "configure pytest"],
            required_capabilities=["filesystem.write"],
            workflow_steps=[
                WorkflowStep(
                    name="Create tests package",
                    tool="filesystem.write",
                    parameters={"path": "tests/__init__.py", "content": ""},
                    description="Create tests/__init__.py",
                    ring_level=2,
                ),
                WorkflowStep(
                    name="Create conftest fixtures",
                    tool="filesystem.write",
                    parameters={
                        "path": "tests/conftest.py",
                        "content": 'import pytest\n\n@pytest.fixture\ndef sample_data():\n    return {"test": True}\n',
                    },
                    description="Scaffold pytest conftest fixtures",
                    ring_level=2,
                ),
            ],
            success_rate=1.0,
            usage_count=2,
            success_count=2,
            procedural_memory_entry="Standard testing pattern: pytest with async fixtures and isolated conftest.py.",
        )
        self._in_memory_skills[pytest_skill.id] = pytest_skill

    async def register_skill(self, skill: Skill) -> Skill:
        """Register a new or updated Skill into SQLite and memory."""
        self._in_memory_skills[skill.id] = skill

        # Persist to procedural_skills table if db available
        if self.db and self.db._db:
            try:
                recipe_dict = {
                    "steps": [s.model_dump() for s in skill.workflow_steps],
                    "required_capabilities": skill.required_capabilities,
                }
                recipe_yaml = yaml.dump(recipe_dict)
                await self.db.save_skill(
                    skill_id=skill.id,
                    name=skill.name,
                    description=skill.description,
                    trigger_pattern="|".join(skill.trigger_patterns),
                    recipe_yaml=recipe_yaml,
                )
            except Exception as e:
                logger.warning(f"Failed to persist skill to database: {e}")

        # Store procedural memory entry
        if self.memory_mgr and skill.procedural_memory_entry:
            try:
                await self.memory_mgr.create_memory(
                    content=skill.procedural_memory_entry,
                    category=MemoryCategory.PROCEDURAL,
                    storage_type=StorageType.PERMANENT,
                    is_explicit=True,
                    source_type="skill_registry",
                )
            except Exception as e:
                logger.warning(f"Failed to record procedural memory for skill: {e}")

        return skill

    async def list_skills(self) -> List[Skill]:
        """Return all registered Skills."""
        return list(self._in_memory_skills.values())

    async def get_skill_by_id(self, skill_id: str) -> Optional[Skill]:
        """Fetch a specific skill by ID."""
        return self._in_memory_skills.get(skill_id)
