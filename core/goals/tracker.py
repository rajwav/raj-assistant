"""Goal Tracker for Multi-Horizon Hierarchical Goals."""

import logging
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .models import GoalHierarchyNode, GoalHorizon, GoalStatus, StrategicGoal

logger = logging.getLogger("raj.goals.tracker")


class GoalTracker:
    """Manages creation, hierarchical parent-child relationships, and progress computation for Strategic Goals."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    async def add_goal(
        self,
        title: str,
        horizon: GoalHorizon = GoalHorizon.QUARTERLY,
        description: Optional[str] = None,
        parent_goal_id: Optional[str] = None,
        priority: int = 5,
        progress: float = 0.0,
        status: GoalStatus = GoalStatus.ACTIVE,
        target_date: Optional[str] = None,
        tags: Optional[List[str]] = None,
        blockers: Optional[List[str]] = None,
    ) -> StrategicGoal:
        """Create and persist a new StrategicGoal."""
        goal = StrategicGoal(
            title=title,
            description=description,
            horizon=horizon,
            parent_goal_id=parent_goal_id,
            priority=priority,
            progress=progress,
            status=status,
            target_date=target_date,
            tags=tags or [],
            blockers=blockers or [],
        )

        await self.db.create_strategic_goal(
            goal_id=goal.id,
            title=goal.title,
            description=goal.description,
            horizon=goal.horizon.value,
            parent_goal_id=goal.parent_goal_id,
            priority=goal.priority,
            progress=goal.progress,
            status=goal.status.value,
            blockers=goal.blockers,
            tags=goal.tags,
            target_date=goal.target_date,
        )
        logger.info(f"Created Strategic Goal [{goal.horizon.value.upper()}]: '{goal.title}' (ID: {goal.id})")
        return goal

    async def get_goal(self, goal_id: str) -> Optional[StrategicGoal]:
        """Fetch a specific goal by ID."""
        data = await self.db.get_strategic_goal(goal_id)
        if not data:
            return None
        return StrategicGoal(
            id=data["id"],
            title=data["title"],
            description=data.get("description"),
            horizon=GoalHorizon(data["horizon"]),
            parent_goal_id=data.get("parent_goal_id"),
            priority=data.get("priority", 5),
            progress=data.get("progress", 0.0),
            status=GoalStatus(data.get("status", "active")),
            blockers=data.get("blockers", []),
            tags=data.get("tags", []),
            target_date=data.get("target_date"),
        )

    async def list_goals(
        self,
        horizon: Optional[GoalHorizon] = None,
        status: Optional[GoalStatus] = None,
    ) -> List[StrategicGoal]:
        h_str = horizon.value if hasattr(horizon, "value") else (str(horizon) if horizon else None)
        s_str = status.value if hasattr(status, "value") else (str(status) if status else None)
        rows = await self.db.list_strategic_goals(horizon=h_str, status=s_str)
        goals = []
        for r in rows:
            try:
                goals.append(StrategicGoal(
                    id=r["id"],
                    title=r["title"],
                    description=r.get("description"),
                    horizon=GoalHorizon(r["horizon"]),
                    parent_goal_id=r.get("parent_goal_id"),
                    priority=r.get("priority", 5),
                    progress=r.get("progress", 0.0),
                    status=GoalStatus(r.get("status", "active")),
                    blockers=r.get("blockers", []),
                    tags=r.get("tags", []),
                    target_date=r.get("target_date"),
                ))
            except Exception as e:
                logger.warning(f"Error parsing goal row: {e}")
        return goals

    async def update_progress(
        self,
        goal_id: str,
        progress: float,
        status: Optional[GoalStatus] = None,
        blockers: Optional[List[str]] = None,
    ) -> Optional[StrategicGoal]:
        """Update goal completion progress (0.0 to 1.0) and optionally its status or blockers."""
        progress = max(0.0, min(1.0, progress))
        if status is None:
            status = GoalStatus.COMPLETED if progress >= 1.0 else GoalStatus.IN_PROGRESS

        await self.db.update_strategic_goal_progress(
            goal_id=goal_id,
            progress=progress,
            status=status.value,
            blockers=blockers,
        )

        # Recursively update parent goal progress if parent exists
        goal = await self.get_goal(goal_id)
        if goal and goal.parent_goal_id:
            await self._recompute_parent_progress(goal.parent_goal_id)

        return goal

    async def _recompute_parent_progress(self, parent_id: str) -> None:
        """Recomputes parent goal progress as the average progress of its child goals."""
        all_goals = await self.list_goals()
        children = [g for g in all_goals if g.parent_goal_id == parent_id]
        if not children:
            return

        avg_prog = sum(c.progress for c in children) / len(children)
        parent_status = GoalStatus.COMPLETED if avg_prog >= 1.0 else GoalStatus.IN_PROGRESS
        await self.db.update_strategic_goal_progress(
            goal_id=parent_id,
            progress=round(avg_prog, 2),
            status=parent_status.value,
        )

    async def build_hierarchy(self) -> List[GoalHierarchyNode]:
        """Construct full parent-child hierarchy tree ordered from Life down to Daily."""
        all_goals = await self.list_goals()
        goal_map: Dict[str, GoalHierarchyNode] = {g.id: GoalHierarchyNode(goal=g) for g in all_goals}

        root_nodes: List[GoalHierarchyNode] = []

        for g in all_goals:
            node = goal_map[g.id]
            if g.parent_goal_id and g.parent_goal_id in goal_map:
                goal_map[g.parent_goal_id].children.append(node)
            else:
                root_nodes.append(node)

        # Sort roots by horizon order (Life -> Yearly -> Quarterly -> Monthly -> Weekly -> Daily)
        horizon_order = {
            GoalHorizon.LIFE: 1,
            GoalHorizon.YEARLY: 2,
            GoalHorizon.QUARTERLY: 3,
            GoalHorizon.MONTHLY: 4,
            GoalHorizon.WEEKLY: 5,
            GoalHorizon.DAILY: 6,
        }
        root_nodes.sort(key=lambda n: (horizon_order.get(n.goal.horizon, 99), -n.goal.priority))
        return root_nodes
