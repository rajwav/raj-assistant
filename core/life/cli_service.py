"""Life Intelligence CLI and REPL Service orchestrating queries and actions for the UI layer."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from ..knowledge.graph import KnowledgeGraph
from ..memory.database import DatabaseManager
from .advisor import LifeAdvisor
from .context import LifeContextEngine
from .decisions import DecisionEngine
from .energy import CognitiveEnergyOptimizer
from .habits_engine import HabitFormationEngine
from .models import (
    DailyLifeSnapshot,
    Decision,
    EnergyProfile,
    Habit,
    LifeMorningBriefing,
    LifeTask,
    RetrospectiveHorizon,
    RetrospectiveReport,
    ScheduledTaskSlot,
    ScoredLifeTask,
    StreakAnalysis,
    WisdomItem,
)
from .patterns import BehavioralPatternDetector
from .priority import LifeTaskPriorityScorer
from .retrospective import RetrospectiveEngine
from .routine import ExecutiveRoutineEngine
from .streaks import HabitStreakEvaluator
from .task_engine import LifeTaskEngine
from .wisdom_memory import WisdomMemorySync

logger = logging.getLogger("raj.life.cli_service")


class LifeCLIService:
    """High-level facade providing formatted views and execution actions for CLI and REPL interfaces."""

    def __init__(
        self,
        db: DatabaseManager,
        kg: Optional[KnowledgeGraph] = None,
        context_engine: Optional[LifeContextEngine] = None,
        energy_optimizer: Optional[CognitiveEnergyOptimizer] = None,
        routine_engine: Optional[ExecutiveRoutineEngine] = None,
        task_engine: Optional[LifeTaskEngine] = None,
        habits_engine: Optional[HabitFormationEngine] = None,
        decision_engine: Optional[DecisionEngine] = None,
        retro_engine: Optional[RetrospectiveEngine] = None,
        advisor: Optional[LifeAdvisor] = None,
        wisdom_sync: Optional[WisdomMemorySync] = None,
    ):
        self.db = db
        self.kg = kg or KnowledgeGraph(db)
        self.context_engine = context_engine or LifeContextEngine(db)
        self.energy_optimizer = energy_optimizer or CognitiveEnergyOptimizer()
        self.routine_engine = routine_engine or ExecutiveRoutineEngine(
            db=db,
            context_engine=self.context_engine,
            energy_optimizer=self.energy_optimizer,
        )
        self.priority_scorer = LifeTaskPriorityScorer()
        self.task_engine = task_engine or LifeTaskEngine(db=db, scorer=self.priority_scorer)
        self.streak_evaluator = HabitStreakEvaluator()
        self.habits_engine = habits_engine or HabitFormationEngine(db=db, streak_evaluator=self.streak_evaluator)
        self.decision_engine = decision_engine or DecisionEngine(db=db)
        self.pattern_detector = BehavioralPatternDetector(db=db)
        self.retro_engine = retro_engine or RetrospectiveEngine(db=db, pattern_detector=self.pattern_detector)
        self.advisor = advisor or LifeAdvisor(
            db=db,
            context_engine=self.context_engine,
            energy_optimizer=self.energy_optimizer,
            pattern_detector=self.pattern_detector,
        )
        self.wisdom_sync = wisdom_sync or WisdomMemorySync(db=db, kg=self.kg)

    async def get_morning_briefing(self, target_date: Optional[str] = None) -> LifeMorningBriefing:
        """Generate or retrieve the morning executive briefing."""
        return await self.routine_engine.generate_morning_briefing(target_date=target_date)

    async def get_tasks_view(self, target_date: Optional[str] = None) -> Dict[str, Any]:
        """Fetch prioritized task list and suggested focus schedule slots."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        snapshot: DailyLifeSnapshot = await self.context_engine.get_daily_snapshot(date_str)
        energy: EnergyProfile = self.energy_optimizer.evaluate_energy(snapshot)

        scored_tasks: List[ScoredLifeTask] = await self.task_engine.get_prioritized_tasks(energy_profile=energy)
        scheduled_slots: List[ScheduledTaskSlot] = await self.task_engine.suggest_daily_schedule(
            snapshot=snapshot,
            energy_profile=energy,
        )

        return {
            "snapshot": snapshot,
            "energy_profile": energy,
            "scored_tasks": scored_tasks,
            "scheduled_slots": scheduled_slots,
        }

    async def get_habits_view(self, target_date: Optional[str] = None) -> Dict[str, Any]:
        """Fetch habit streaks, continuity stages, cue-routine stacking, and defense alerts."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        habits_raw = await self.db.list_habits(active_only=True)
        habits = [Habit(**h) for h in habits_raw]

        streak_reports: List[StreakAnalysis] = [
            self.streak_evaluator.evaluate_habit(h, date_str) for h in habits
        ]
        stacking_rules = self.habits_engine.suggest_habit_stacking(habits)
        alerts = await self.habits_engine.get_protection_alerts(target_date=date_str)

        return {
            "habits": habits,
            "streak_reports": streak_reports,
            "stacking_rules": stacking_rules,
            "alerts": alerts,
        }

    async def get_decisions_view(self, target_date: Optional[str] = None) -> Dict[str, Any]:
        """Fetch decision log, evaluating items, and retrospective reviews due."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        decisions_raw = await self.db.list_decisions(limit=50)
        decisions = [Decision(**d) for d in decisions_raw]
        due_reviews = await self.decision_engine.get_due_decision_reviews(date_str)

        return {
            "decisions": decisions,
            "due_reviews": due_reviews,
        }

    async def get_retrospective_view(
        self,
        horizon: RetrospectiveHorizon = RetrospectiveHorizon.WEEKLY,
    ) -> Dict[str, Any]:
        """Synthesize longitudinal performance and retrieve crystallized wisdom principles."""
        report: RetrospectiveReport = await self.retro_engine.generate_retrospective(horizon=horizon)
        wisdom_items: List[WisdomItem] = await self.wisdom_sync.list_wisdom(limit=20)

        return {
            "report": report,
            "wisdom_items": wisdom_items,
        }

    async def get_advice_view(self, target_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """Generate proactive cognitive, schedule, habit, and behavioral recommendations."""
        return await self.advisor.generate_advice(target_date=target_date)
