"""Autonomous Monitor coordinating background intelligence state and diagnostics."""

import logging
import time
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .bus import AutonomyEventBus
from .events import AutonomyEvent
from .scheduler import AutonomyScheduler, ScheduledJob
from .triggers import TriggerEngine
from .worker import BackgroundWorker

logger = logging.getLogger("raj.autonomy.monitor")


class AutonomousMonitor:
    """Central supervisor coordinating background scheduler, trigger rules, and event mesh."""

    def __init__(
        self,
        event_bus: AutonomyEventBus,
        scheduler: AutonomyScheduler,
        triggers: TriggerEngine,
        worker: BackgroundWorker,
        db: Optional[DatabaseManager] = None,
    ):
        self.event_bus = event_bus
        self.scheduler = scheduler
        self.triggers = triggers
        self.worker = worker
        self.db = db
        self.is_active = True

    def get_status_summary(self) -> Dict[str, Any]:
        """Return system autonomy status report for CLI."""
        jobs = self.scheduler.list_jobs()
        recent_events = self.event_bus.get_recent_events(limit=5)

        last_event_str = "None"
        if recent_events:
            last_event_str = recent_events[-1].event_type.value

        return {
            "scheduler_status": "ACTIVE" if self.is_active else "INACTIVE",
            "registered_jobs": [
                {"name": j.name, "schedule": f"{j.schedule_type.value}: {j.schedule_spec}", "status": j.status}
                for j in jobs
            ],
            "last_event": last_event_str,
            "system_state": "Healthy",
            "active_monitors_count": len(jobs),
        }
