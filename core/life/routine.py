"""Daily Executive Routine Engine generating Morning Briefings and Evening Reflections."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from ..autonomy.events import AutonomyEvent, EventPriority, EventType
from ..memory.database import DatabaseManager
from .context import LifeContextEngine
from .energy import CognitiveEnergyOptimizer
from .models import (
    DailyLifeSnapshot,
    EnergyLevel,
    Habit,
    LifeEveningReflection,
    LifeMorningBriefing,
    LifeTask,
    TaskStatus,
)

logger = logging.getLogger("raj.life.routine")


class ExecutiveRoutineEngine:
    """Coordinates morning briefing synthesis, evening retrospective reflection, and routine state."""

    def __init__(
        self,
        db: DatabaseManager,
        context_engine: Optional[LifeContextEngine] = None,
        energy_optimizer: Optional[CognitiveEnergyOptimizer] = None,
        event_bus: Optional[Any] = None,
    ):
        self.db = db
        self.context_engine = context_engine or LifeContextEngine(db, event_bus)
        self.energy_optimizer = energy_optimizer or CognitiveEnergyOptimizer()
        self.event_bus = event_bus

    async def generate_morning_briefing(self, target_date: Optional[str] = None) -> LifeMorningBriefing:
        """Synthesize daily executive morning briefing combining context, energy, tasks, and schedule."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # 1. Gather Snapshot & Energy Profile
        snapshot: DailyLifeSnapshot = await self.context_engine.get_daily_snapshot(date_str)
        energy_profile = self.energy_optimizer.evaluate_energy(snapshot)
        snapshot.energy_profile = energy_profile

        # 2. Select Top Priority Tasks (filter pending tasks matching energy capacity)
        pending_sorted = sorted(
            snapshot.tasks_pending,
            key=lambda t: (t.priority, 1 if t.energy_level == EnergyLevel.HIGH else 0),
            reverse=True,
        )
        top_tasks = pending_sorted[:5]

        # 3. Habits Due
        habits_due = [h for h in snapshot.active_habits if h.last_completed_date != date_str]

        # 4. Synthesize Energy & Guidance
        if energy_profile.energy_score >= 80:
            energy_summary = f"High Cognitive Capacity ({energy_profile.energy_score}%). Peak day for complex architectural decisions and deep execution."
        elif energy_profile.energy_score >= 60:
            energy_summary = f"Moderate Cognitive Capacity ({energy_profile.energy_score}%). Balanced focus day. Guard against meeting overload."
        else:
            energy_summary = f"Recovery / Low Capacity ({energy_profile.energy_score}%). Prioritize essential items, administrative tasks, and rest."

        # Strategic Mission
        active_goals = snapshot.strategic_goals
        if active_goals:
            top_goal_title = active_goals[0].get("title", "Strategic Goals")
            mission = f"Advance '{top_goal_title}' while maintaining habit consistency."
        else:
            mission = "Focus on top-ranked life tasks and maintain personal disciplines."

        # Proactive Advice
        advice: List[str] = []
        if energy_profile.fatigue_factors:
            advice.append(f"Notice: {energy_profile.fatigue_factors[0]}.")
        if energy_profile.optimal_focus_windows:
            win = energy_profile.optimal_focus_windows[0]
            advice.append(f"Recommended focus window: {win['time_window']} for {win['focus_type']}.")
        if habits_due:
            advice.append(f"{len(habits_due)} habits scheduled for today's routine.")

        focus_areas = snapshot.daily_context.focus_areas if snapshot.daily_context else ["Core Execution", "Habit Consistency"]

        briefing = LifeMorningBriefing(
            date=date_str,
            greeting="Good morning Raj. Here is your executive life intelligence synthesis.",
            energy_score=energy_profile.energy_score,
            energy_summary=energy_summary,
            focus_areas=focus_areas,
            top_tasks=top_tasks,
            calendar_summary=snapshot.calendar_events,
            habits_due=habits_due,
            strategic_mission=mission,
            proactive_advice=advice,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        # 5. Publish Event to Bus
        if self.event_bus:
            try:
                evt = AutonomyEvent(
                    event_type=EventType.MORNING_BRIEFING_TRIGGERED,
                    payload={
                        "date": date_str,
                        "energy_score": energy_profile.energy_score,
                        "top_tasks_count": len(top_tasks),
                        "events_count": len(snapshot.calendar_events),
                    },
                    source="executive_routine_engine",
                    priority=EventPriority.NORMAL,
                )
                await self.event_bus.publish(evt)
            except Exception as e:
                logger.debug(f"Event publish note: {e}")

        return briefing

    async def record_evening_reflection(
        self,
        completed_task_ids: List[str],
        completed_habit_ids: Optional[List[str]] = None,
        lessons_learned: Optional[List[str]] = None,
        notes: str = "",
        target_date: Optional[str] = None,
    ) -> LifeEveningReflection:
        """Evaluate daily execution consistency, update habit streaks, and persist reflection."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        completed_habit_ids = completed_habit_ids or []
        lessons_learned = lessons_learned or []

        # 1. Update Completed Tasks in Database
        for tid in completed_task_ids:
            try:
                await self.db.complete_life_task(tid)
            except Exception as e:
                logger.debug(f"Task completion update note: {e}")

        # 2. Log Habit Completions & Streaks
        for hid in completed_habit_ids:
            try:
                await self.db.log_habit_completion(hid, date_str)
            except Exception as e:
                logger.debug(f"Habit completion logging note: {e}")

        # 3. Pull Updated Snapshot for Consistency Calculation
        snapshot = await self.context_engine.get_daily_snapshot(date_str)
        tasks_done = len(snapshot.tasks_completed)
        tasks_pending = len(snapshot.tasks_pending)
        total_tasks = tasks_done + tasks_pending

        # Consistency scoring
        task_consistency = (tasks_done / max(1, total_tasks)) if total_tasks > 0 else 1.0
        total_habits = len(snapshot.active_habits)
        habit_consistency = (len(completed_habit_ids) / max(1, total_habits)) if total_habits > 0 else 1.0

        composite_consistency = round((0.6 * task_consistency) + (0.4 * habit_consistency), 2)

        # 4. Expenditure & Recovery Guidance
        expenditure = f"Completed {tasks_done} tasks and {len(completed_habit_ids)} habits. Total execution consistency: {int(composite_consistency * 100)}%."

        if composite_consistency >= 0.8:
            recovery = "Outstanding consistency. Maintain wind-down discipline to recharge for tomorrow."
        elif composite_consistency >= 0.5:
            recovery = "Solid progress today. Review pending items in tomorrow's morning briefing."
        else:
            recovery = "High load day with deferred tasks. Prioritize 8+ hours of restorative sleep."

        reflection = LifeEveningReflection(
            date=date_str,
            consistency_score=composite_consistency,
            tasks_completed_count=tasks_done,
            tasks_pending_count=tasks_pending,
            habits_completed_count=len(completed_habit_ids),
            habits_total_count=total_habits,
            energy_expenditure_summary=expenditure,
            lessons_learned=lessons_learned,
            recovery_recommendation=recovery,
            notes=notes,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        # 5. Update Daily Context with reflection summary
        try:
            await self.db.upsert_daily_context(
                context_id=f"dctx_{date_str.replace('-', '')}",
                date=date_str,
                notes=f"Evening Reflection: Consistency {int(composite_consistency * 100)}%. {notes}".strip(),
            )
        except Exception as e:
            logger.debug(f"Context upsert note: {e}")

        # 6. Publish Event to Bus
        if self.event_bus:
            try:
                evt = AutonomyEvent(
                    event_type=EventType.EVENING_REFLECTION_TRIGGERED,
                    payload={
                        "date": date_str,
                        "consistency_score": composite_consistency,
                        "tasks_completed": tasks_done,
                        "habits_completed": len(completed_habit_ids),
                    },
                    source="executive_routine_engine",
                    priority=EventPriority.NORMAL,
                )
                await self.event_bus.publish(evt)
            except Exception as e:
                logger.debug(f"Event publish note: {e}")

        return reflection
