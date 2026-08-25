"""Executive Briefing Generator synthesizing daily priorities and strategic guidance."""

import logging
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .models import DailyPlan, ExecutiveBriefing
from .planner import ExecutiveDailyPlanner

logger = logging.getLogger("raj.planning.briefing")


class ExecutiveBriefingEngine:
    """Produces the Morning Executive Briefing."""

    def __init__(self, db: DatabaseManager, planner: ExecutiveDailyPlanner):
        self.db = db
        self.planner = planner

    async def generate_briefing(self) -> ExecutiveBriefing:
        """Construct executive briefing for today."""
        plan = await self.planner.generate_plan()

        # Calculate streak from reflections
        reflections = await self.db.list_recent_reflections(limit=7)
        streak = sum(1 for r in reflections if r.get("consistency_score", 0) >= 0.7) or 1

        greeting = "Good morning Raj."
        mission = f"Focus execution on top high-agency milestones. Maintain your {streak}-day strategic streak."

        return ExecutiveBriefing(
            date_str=plan.date_str,
            greeting=greeting,
            mission_statement=mission,
            top_priorities=plan.top_priorities,
            deep_work_blocks=plan.deep_work_blocks,
            avoid_list=plan.avoided_tasks,
            consistency_streak=streak,
        )
