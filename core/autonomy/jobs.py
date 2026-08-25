"""Autonomous background job definitions for RAJ OS."""

import logging
from typing import Any, Dict, Optional
from ..agents.auditor import SystemAuditorAgent
from ..memory.database import DatabaseManager
from ..memory.lifecycle import MemoryLifecycleManager
from ..planning.briefing import ExecutiveBriefingEngine
from ..planning.planner import ExecutiveDailyPlanner
from ..planning.reflection import EveningReflectionEngine
from .bus import AutonomyEventBus
from .events import EventPriority, EventType

logger = logging.getLogger("raj.autonomy.jobs")


class MorningIntelligenceJob:
    """Autonomous job running at 7 AM: generates operational plan and morning briefing."""

    def __init__(
        self,
        planner: ExecutiveDailyPlanner,
        briefing_engine: ExecutiveBriefingEngine,
        bus: Optional[AutonomyEventBus] = None,
    ):
        self.name = "Morning Intelligence & Briefing"
        self.planner = planner
        self.briefing_engine = briefing_engine
        self.bus = bus

    async def run(self) -> Dict[str, Any]:
        logger.info("Executing Autonomous Morning Intelligence Job...")
        plan = await self.planner.generate_plan()
        briefing = await self.briefing_engine.generate_briefing()

        if self.bus:
            await self.bus.publish(
                event_type=EventType.MORNING_BRIEFING_TRIGGERED,
                payload={
                    "date": plan.date_str,
                    "top_priorities": [p.title for p in plan.top_priorities],
                    "streak": briefing.consistency_streak,
                },
                source="morning_job",
                priority=EventPriority.HIGH,
            )

        return {
            "status": "success",
            "date": plan.date_str,
            "priorities_count": len(plan.top_priorities),
            "streak": briefing.consistency_streak,
        }


class EveningReflectionJob:
    """Autonomous job running at 10 PM: audits daily progress and consistency."""

    def __init__(
        self,
        reflection_engine: EveningReflectionEngine,
        bus: Optional[AutonomyEventBus] = None,
    ):
        self.name = "Evening Reflection & Progress Audit"
        self.reflection_engine = reflection_engine
        self.bus = bus

    async def run(self) -> Dict[str, Any]:
        logger.info("Executing Autonomous Evening Reflection Job...")
        reflection = await self.reflection_engine.record_reflection(
            completed_tasks=["Completed scheduled daily engineering milestones"],
            notes="Autonomous evening reflection audit generated.",
        )

        if self.bus:
            await self.bus.publish(
                event_type=EventType.EVENING_REFLECTION_TRIGGERED,
                payload={
                    "date": reflection.date_str,
                    "consistency_score": reflection.consistency_score,
                    "completed_count": len(reflection.completed_tasks),
                },
                source="evening_job",
                priority=EventPriority.NORMAL,
            )

        return {
            "status": "success",
            "date": reflection.date_str,
            "consistency_score": reflection.consistency_score,
        }


class SystemHealthJob:
    """Autonomous job running every 6 hours: system integrity check."""

    def __init__(
        self,
        auditor: SystemAuditorAgent,
        db: Optional[DatabaseManager] = None,
        bus: Optional[AutonomyEventBus] = None,
    ):
        self.name = "System Health & Integrity Audit"
        self.auditor = auditor
        self.db = db
        self.bus = bus

    async def run(self) -> Dict[str, Any]:
        logger.info("Executing Autonomous System Health Job...")
        report = await self.auditor.execute("System Health Audit")

        if report.overall_score < 0.85:
            if self.bus:
                await self.bus.publish(
                    event_type=EventType.SYSTEM_HEALTH_WARNING,
                    payload={"score": report.overall_score, "issues": report.issues},
                    source="system_health_job",
                    priority=EventPriority.HIGH,
                )
            if self.db:
                await self.db.create_system_notification(
                    notif_id=f"notif_health_{int(report.overall_score*100)}",
                    message=f"System health degraded to {int(report.overall_score*100)}%: {'; '.join(report.issues)}",
                    priority="HIGH",
                )

        return {
            "status": "success",
            "score": report.overall_score,
            "issues_count": len(report.issues),
        }


class MemoryMaintenanceJob:
    """Autonomous weekly job: decay cleanup and memory pruning."""

    def __init__(
        self,
        memory_mgr: MemoryLifecycleManager,
        db: Optional[DatabaseManager] = None,
        bus: Optional[AutonomyEventBus] = None,
    ):
        self.name = "Memory Maintenance & Optimization"
        self.memory_mgr = memory_mgr
        self.db = db
        self.bus = bus

    async def run(self) -> Dict[str, Any]:
        logger.info("Executing Autonomous Memory Maintenance Job...")
        purged = await self.memory_mgr.cleanup_expired()

        return {
            "status": "success",
            "purged_expired_count": purged,
        }
