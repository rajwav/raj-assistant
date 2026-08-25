"""Background Cron Scheduler for Autonomous Jobs."""

from datetime import datetime, timezone
from enum import Enum
import logging
import time
import uuid
from typing import Any, Callable, Coroutine, Dict, List, Optional
from pydantic import BaseModel, Field
from ..memory.database import DatabaseManager

logger = logging.getLogger("raj.autonomy.scheduler")


class ScheduleType(str, Enum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    INTERVAL = "INTERVAL"
    EVENT_TRIGGERED = "EVENT_TRIGGERED"


class ScheduledJob(BaseModel):
    """Job specification registered in the autonomy scheduler."""

    id: str = Field(default_factory=lambda: f"job_{uuid.uuid4().hex[:6]}")
    name: str
    schedule_type: ScheduleType
    schedule_spec: str  # e.g., "07:00", "every_6h", "weekly_sun"
    handler: Optional[Any] = None  # Async callable
    last_run: Optional[str] = None
    next_run: Optional[str] = None
    status: str = "ACTIVE"  # "ACTIVE", "PAUSED", "DISABLED"
    interval_seconds: float = 3600.0


class AutonomyScheduler:
    """Non-blocking background scheduler executing periodic and event-based jobs."""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db
        self._jobs: Dict[str, ScheduledJob] = {}
        self.is_running = False

    def register_job(
        self,
        name: str,
        schedule_type: ScheduleType,
        schedule_spec: str,
        handler: Callable[[], Coroutine[Any, Any, Any]],
        interval_seconds: float = 3600.0,
    ) -> ScheduledJob:
        """Register a job in the scheduler."""
        job = ScheduledJob(
            name=name,
            schedule_type=schedule_type,
            schedule_spec=schedule_spec,
            handler=handler,
            interval_seconds=interval_seconds,
        )
        self._jobs[name] = job
        logger.info(f"Registered autonomous job: '{name}' ({schedule_type.value}: {schedule_spec})")
        return job

    def get_job(self, name: str) -> Optional[ScheduledJob]:
        return self._jobs.get(name)

    def list_jobs(self) -> List[ScheduledJob]:
        return list(self._jobs.values())

    async def sync_jobs_to_db(self) -> None:
        """Persist registered jobs to SQLite."""
        if not self.db:
            return
        for job in self._jobs.values():
            try:
                await self.db.upsert_scheduled_job(
                    job_id=job.id,
                    job_name=job.name,
                    schedule=f"{job.schedule_type.value}:{job.schedule_spec}",
                    last_run=job.last_run,
                    next_run=job.next_run,
                    status=job.status,
                )
            except Exception as e:
                logger.warning(f"Failed to persist scheduled job '{job.name}': {e}")
