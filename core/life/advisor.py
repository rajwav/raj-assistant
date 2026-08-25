"""Life Advisor providing proactive cognitive, habit, decision, and behavioral guidance."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .context import LifeContextEngine
from .energy import CognitiveEnergyOptimizer
from .models import BurnoutRisk, DailyLifeSnapshot, EnergyProfile
from .patterns import BehavioralPatternDetector

logger = logging.getLogger("raj.life.advisor")


class LifeAdvisor:
    """Provides proactive tactical advice, pacing guidance, behavioral warnings, and evidence-based wisdom."""

    def __init__(
        self,
        db: DatabaseManager,
        context_engine: Optional[LifeContextEngine] = None,
        energy_optimizer: Optional[CognitiveEnergyOptimizer] = None,
        pattern_detector: Optional[BehavioralPatternDetector] = None,
    ):
        self.db = db
        self.context_engine = context_engine or LifeContextEngine(db)
        self.energy_optimizer = energy_optimizer or CognitiveEnergyOptimizer()
        self.pattern_detector = pattern_detector or BehavioralPatternDetector(db)

    async def generate_advice(self, target_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """Generate structured proactive guidance entries for today."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        snapshot: DailyLifeSnapshot = await self.context_engine.get_daily_snapshot(date_str)
        energy: EnergyProfile = self.energy_optimizer.evaluate_energy(snapshot)

        recommendations: List[Dict[str, Any]] = []

        # 1. Burnout & Meeting Fatigue Check
        if energy.burnout_risk in (BurnoutRisk.HIGH, BurnoutRisk.CRITICAL):
            recommendations.append({
                "type": "BURNOUT_WARNING",
                "severity": "HIGH",
                "title": "Meeting & Schedule Fatigue Warning",
                "message": f"Detected high schedule density ({round(snapshot.total_scheduled_minutes/60, 1)}h) combined with fatigue factors: {', '.join(energy.fatigue_factors)}.",
                "action": "Block 60 minutes of uninterrupted recovery time and defer non-urgent administrative tasks.",
            })

        # 2. Optimal Focus Window Guidance
        if energy.optimal_focus_windows:
            primary_win = energy.optimal_focus_windows[0]
            recommendations.append({
                "type": "FOCUS_RECOMMENDATION",
                "severity": "NORMAL",
                "title": f"Optimal Deep Work Window: {primary_win['time_window']}",
                "message": f"Your cognitive energy is projected at {energy.energy_score}%. Target {primary_win['focus_type']}.",
                "action": "Silence notifications and execute top-priority tasks during this window.",
            })

        # 3. Habit Protection & Streak Warning
        pending_habits = [h for h in snapshot.active_habits if h.last_completed_date != date_str]
        high_streak_habits = [h for h in pending_habits if h.current_streak >= 3]
        if high_streak_habits:
            for h in high_streak_habits:
                recommendations.append({
                    "type": "HABIT_STREAK_PROTECTION",
                    "severity": "NORMAL",
                    "title": f"Protect {h.current_streak}-Day Streak: {h.title}",
                    "message": f"Habit '{h.title}' ({h.target_time_of_day.value}) is pending for today.",
                    "action": f"Schedule 10 minutes to complete '{h.title}' before evening.",
                })

        # 4. Decision Retrospective Reviews Due
        decisions = await self.db.list_decisions(limit=20)
        due_decisions = [
            d for d in decisions
            if d.get("review_date") and d.get("review_date") <= date_str and d.get("status") != "REVIEWED"
        ]
        for d in due_decisions:
            recommendations.append({
                "type": "DECISION_REVIEW_DUE",
                "severity": "NORMAL",
                "title": f"Decision Review Due: {d['title']}",
                "message": f"Decision evaluated option '{d.get('chosen_option')}' is due for retrospective review.",
                "action": "Record outcome observations and update decision status to REVIEWED.",
            })

        # 5. Longitudinal Behavioral Patterns & Evidence-Based Interventions
        patterns = await self.pattern_detector.detect_patterns()
        for p in patterns:
            recommendations.append({
                "type": f"BEHAVIORAL_PATTERN_{p.category.value}",
                "severity": "HIGH" if p.impact.value == "NEGATIVE" else "NORMAL",
                "title": f"Pattern Identified: {p.title}",
                "message": p.description,
                "action": p.recommended_interventions[0] if p.recommended_interventions else "Review pattern metrics.",
            })

        # 6. Strategic Alignment Check
        if snapshot.strategic_goals and snapshot.tasks_pending:
            linked_tasks = [t for t in snapshot.tasks_pending if t.parent_goal_id is not None]
            if not linked_tasks:
                recommendations.append({
                    "type": "ALIGNMENT_GAP",
                    "severity": "LOW",
                    "title": "Strategic Goal Alignment Gap",
                    "message": "None of your current pending life tasks are explicitly linked to strategic goals.",
                    "action": "Link your top career and learning tasks to quarterly goals in RAJ OS.",
                })

        return recommendations
