"""Trigger Engine for autonomous rule-based condition detection."""

from datetime import datetime, timezone
import logging
import time
from typing import Any, Dict, List, Optional
from ..goals.models import GoalStatus, StrategicGoal
from ..goals.tracker import GoalTracker
from ..memory.database import DatabaseManager
from .bus import AutonomyEventBus
from .events import EventPriority, EventType

logger = logging.getLogger("raj.autonomy.triggers")


class TriggerEngine:
    """Evaluates state rules and emits events when autonomous action is required."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        goal_tracker: Optional[GoalTracker] = None,
        bus: Optional[AutonomyEventBus] = None,
    ):
        self.db = db
        self.goal_tracker = goal_tracker or (GoalTracker(db) if db else None)
        self.bus = bus

    async def evaluate_inactivity(self, last_activity_timestamp: float, max_idle_hours: float = 72.0) -> bool:
        """Trigger alert if user has been inactive longer than max_idle_hours."""
        idle_hours = (time.time() - last_activity_timestamp) / 3600.0
        if idle_hours >= max_idle_hours:
            msg = f"No AI activity detected in {int(idle_hours)} hours. Ready to resume high-agency execution?"
            logger.info(f"Triggered Inactivity Alert: {msg}")
            if self.db:
                await self.db.create_system_notification(
                    notif_id=f"notif_idle_{int(time.time())}",
                    message=msg,
                    priority="NORMAL",
                )
            return True
        return False

    async def evaluate_goal_staleness(self) -> List[StrategicGoal]:
        """Find active strategic goals that have zero progress and upcoming deadlines."""
        if not self.goal_tracker:
            return []

        stalled_goals = []
        all_goals = await self.goal_tracker.list_goals()
        for g in all_goals:
            if g.status in (GoalStatus.ACTIVE, GoalStatus.IN_PROGRESS) and g.progress == 0.0:
                stalled_goals.append(g)
                if self.bus:
                    await self.bus.publish(
                        event_type=EventType.GOAL_PROGRESS_CHANGED,
                        payload={"goal_id": g.id, "title": g.title, "stalled": True},
                        source="trigger_engine",
                        priority=EventPriority.HIGH,
                    )
                if self.db:
                    await self.db.create_system_notification(
                        notif_id=f"notif_goal_{g.id[:6]}",
                        message=f"Goal '{g.title}' is active but has 0% progress. Consider scheduling a P1 deep work block.",
                        priority="HIGH",
                    )

        return stalled_goals

    async def evaluate_provider_offline(self, provider_name: str, is_available: bool) -> bool:
        """Trigger alert if a critical provider is offline."""
        if not is_available:
            msg = f"Provider '{provider_name}' is offline. Routing will use fallback provider."
            logger.warning(msg)
            if self.bus:
                await self.bus.publish(
                    event_type=EventType.PROVIDER_OFFLINE,
                    payload={"provider": provider_name},
                    source="trigger_engine",
                    priority=EventPriority.URGENT,
                )
            if self.db:
                await self.db.create_system_notification(
                    notif_id=f"notif_prov_{provider_name}_{int(time.time())}",
                    message=msg,
                    priority="HIGH",
                )
            return True
        return False
