"""Safe Background Job Worker with timeout, error isolation, and execution logging."""

import asyncio
import logging
import time
import uuid
from typing import Any, Dict, Optional
from ..memory.database import DatabaseManager
from .scheduler import ScheduledJob

logger = logging.getLogger("raj.autonomy.worker")


class BackgroundWorker:
    """Executes scheduled autonomous jobs safely with error boundaries and telemetry."""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db

    async def execute_job(self, job: ScheduledJob, timeout_seconds: float = 60.0) -> Dict[str, Any]:
        """Execute a scheduled job safely and record execution history."""
        exec_id = f"exec_{uuid.uuid4().hex[:8]}"
        start_time = time.time()
        logger.info(f"Starting execution of autonomous job: '{job.name}'...")

        if not job.handler:
            return {"status": "skipped", "reason": "No handler attached"}

        try:
            # Execute with timeout
            if asyncio.iscoroutinefunction(job.handler):
                result = await asyncio.wait_for(job.handler(), timeout=timeout_seconds)
            else:
                result = job.handler()

            duration_ms = int((time.time() - start_time) * 1000)
            status = "completed"
            result_str = str(result)[:500] if result else "Success"

            job.last_run = time.strftime("%Y-%m-%d %H:%M:%S")

            if self.db:
                await self.db.record_job_execution(
                    exec_id=exec_id,
                    job_name=job.name,
                    status=status,
                    duration_ms=duration_ms,
                    result=result_str,
                )

            logger.info(f"Job '{job.name}' completed in {duration_ms}ms.")
            return {"status": status, "duration_ms": duration_ms, "result": result}

        except asyncio.TimeoutError:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(f"Job '{job.name}' timed out after {timeout_seconds}s.")
            if self.db:
                await self.db.record_job_execution(
                    exec_id=exec_id,
                    job_name=job.name,
                    status="timeout",
                    duration_ms=duration_ms,
                    result=f"Timed out after {timeout_seconds}s",
                )
            return {"status": "timeout", "duration_ms": duration_ms}

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(f"Job '{job.name}' failed with error: {e}", exc_info=True)
            if self.db:
                await self.db.record_job_execution(
                    exec_id=exec_id,
                    job_name=job.name,
                    status="failed",
                    duration_ms=duration_ms,
                    result=str(e),
                )
            return {"status": "failed", "duration_ms": duration_ms, "error": str(e)}
