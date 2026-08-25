"""Decision Context Builder assembling personal profile, active goals, constraints, and historical principles."""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..context.persona import PersonaManager
from ..memory.database import DatabaseManager
from .decision_models import DecisionConstraints, DecisionContext

logger = logging.getLogger("raj.decision.context")


class DecisionContextBuilder:
    """Extracts and synthesizes multidimensional personal reality for strategic decision making."""

    def __init__(self, db: Optional[DatabaseManager] = None, persona_path: Optional[Path | str] = None):
        self.db = db
        self.persona_mgr = PersonaManager(persona_path)

    async def build(self, query: str) -> DecisionContext:
        """Construct a personalized DecisionContext for the given question."""
        # 1. User Profile & Preferences
        profile = self.persona_mgr.current
        skills = [
            "Python",
            profile.preferences.primary_language,
            profile.preferences.backend_framework,
            "System Architecture",
            "AI Systems",
        ]
        preferences = [
            f"Database: {profile.preferences.database_preference}",
            f"Testing: {profile.preferences.testing_framework}",
            f"Working Style: {profile.working_style.depth}",
            "Prefers simple, robust architectures over premature complexity",
            "Local-first execution and sovereignty",
            "Fast iteration and immediate feedback loops",
        ]

        # 2. Active Goals
        active_goals: List[Dict[str, Any]] = []
        if self.db and self.db._db:
            try:
                goals_rows = await self.db.list_goals(status="active")
                active_goals = [
                    {
                        "id": g["id"],
                        "title": g["title"],
                        "description": g["description"],
                        "priority": g["priority"],
                    }
                    for g in goals_rows
                ]
            except Exception as e:
                logger.warning(f"Failed to fetch active goals for decision context: {e}")

        if not active_goals:
            active_goals = [
                {"title": "Build Autonomous Personal AI OS (RAJ OS)", "priority": 1},
                {"title": "Rapid Startup Prototyping & High Developer Velocity", "priority": 1},
            ]

        # 3. Constraints (Hardware, Team size, Time, Budget)
        constraints = DecisionConstraints(
            budget_monthly_usd=0.0,
            hardware="MacBook M1 Apple Silicon (ARM64 Metal)",
            team_size=1,
            time_availability_hours_per_week=30,
            cloud_budget_tolerance="low",
        )

        # 4. Historical Principles & Procedural Decisions
        historical_principles: List[str] = []
        if self.db and self.db._db:
            try:
                async with self.db._db.execute(
                    "SELECT content FROM memory_items WHERE category = 'procedural' OR category = 'decision' ORDER BY importance_score DESC LIMIT 5"
                ) as cur:
                    rows = await cur.fetchall()
                    historical_principles = [r["content"] for r in rows]
            except Exception:
                pass

        if not historical_principles:
            historical_principles = [
                "Prefer simple single-binary or container architectures during early startup phases",
                "Avoid operational overhead and infrastructure maintenance before product-market fit",
            ]

        return DecisionContext(
            query=query,
            user_skills=skills,
            user_preferences=preferences,
            active_goals=active_goals,
            constraints=constraints,
            historical_principles=historical_principles,
        )
