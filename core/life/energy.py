"""Cognitive Energy Scoring, Circadian Rhythm Alignment, and Capacity Optimizer."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from .models import (
    BurnoutRisk,
    CircadianPhase,
    DailyLifeSnapshot,
    EnergyProfile,
    MoodState,
)

logger = logging.getLogger("raj.life.energy")


class CognitiveEnergyOptimizer:
    """Calculates biometric and cognitive capacity scores, fatigue factors, and optimal focus windows."""

    def evaluate_energy(
        self,
        snapshot: DailyLifeSnapshot,
        current_hour: Optional[int] = None,
    ) -> EnergyProfile:
        """Evaluate cognitive energy state and schedule recommendations."""
        ctx = snapshot.daily_context
        now_hour = current_hour if current_hour is not None else datetime.now(timezone.utc).hour

        # 1. Sleep Scoring (Baseline 8 hours = 100)
        sleep_hours = ctx.sleep_hours if (ctx and ctx.sleep_hours is not None) else 7.5
        if sleep_hours >= 8.0:
            sleep_score = 100.0
        elif sleep_hours >= 7.0:
            sleep_score = 88.0 + (sleep_hours - 7.0) * 12.0
        elif sleep_hours >= 6.0:
            sleep_score = 72.0 + (sleep_hours - 6.0) * 16.0
        elif sleep_hours >= 5.0:
            sleep_score = 55.0 + (sleep_hours - 5.0) * 17.0
        else:
            sleep_score = max(20.0, sleep_hours * 10.0)

        # 2. Subjective Energy Rating (1-10 -> 10-100)
        energy_rating = ctx.energy_rating if ctx else 7
        subjective_score = float(energy_rating * 10)

        # 3. Mood State Modifier
        mood = ctx.mood if ctx else MoodState.FOCUSED
        mood_mod = {
            MoodState.ENERGETIC: 8.0,
            MoodState.FOCUSED: 5.0,
            MoodState.OPTIMISTIC: 4.0,
            MoodState.CALM: 2.0,
            MoodState.NEUTRAL: 0.0,
            MoodState.DISTRACTED: -10.0,
            MoodState.STRESSED: -15.0,
            MoodState.TIRED: -20.0,
        }.get(mood, 0.0)

        # 4. Composite Energy Score (45% Sleep, 45% Subjective Energy, 10% Mood Mod)
        base_energy = (0.45 * sleep_score) + (0.45 * subjective_score) + mood_mod
        energy_score = max(10.0, min(100.0, round(base_energy, 1)))

        # 5. Circadian Phase Determination
        if 6 <= now_hour < 12:
            circadian = CircadianPhase.PEAK_MORNING
        elif 12 <= now_hour < 14:
            circadian = CircadianPhase.MIDDAY_STABLE
        elif 14 <= now_hour < 16:
            circadian = CircadianPhase.AFTERNOON_DIP
        elif 16 <= now_hour < 19:
            circadian = CircadianPhase.EVENING_FOCUS
        else:
            circadian = CircadianPhase.RECOVERY_WINDDOWN

        # 6. Fatigue Factors & Burnout Risk Analysis
        fatigue_factors: List[str] = []
        scheduled_hours = snapshot.total_scheduled_minutes / 60.0
        task_load_hours = snapshot.total_estimated_task_minutes / 60.0

        if sleep_hours < 6.5:
            fatigue_factors.append(f"Sub-optimal sleep ({sleep_hours}h vs 8h target)")
        if scheduled_hours >= 4.0:
            fatigue_factors.append(f"High meeting density ({round(scheduled_hours, 1)}h scheduled)")
        if task_load_hours >= 6.0:
            fatigue_factors.append(f"Heavy task backlog ({round(task_load_hours, 1)}h estimated)")
        if mood in (MoodState.STRESSED, MoodState.TIRED):
            fatigue_factors.append(f"Reported mood state: {mood.value}")

        # Burnout Risk Scoring
        if len(fatigue_factors) >= 3 or (scheduled_hours >= 5.0 and sleep_hours < 6.0):
            burnout_risk = BurnoutRisk.CRITICAL
        elif len(fatigue_factors) == 2 or scheduled_hours >= 4.0:
            burnout_risk = BurnoutRisk.HIGH
        elif len(fatigue_factors) == 1:
            burnout_risk = BurnoutRisk.MODERATE
        else:
            burnout_risk = BurnoutRisk.LOW

        # 7. Available High-Cognition Capacity Hours
        if energy_score >= 85:
            capacity_hours = 6.5
        elif energy_score >= 70:
            capacity_hours = 5.0
        elif energy_score >= 50:
            capacity_hours = 3.5
        else:
            capacity_hours = 2.0

        # Adjust capacity for scheduled meetings
        capacity_hours = max(1.0, round(capacity_hours - (scheduled_hours * 0.4), 1))

        # 8. Optimal Focus Windows
        optimal_windows: List[Dict[str, str]] = []
        if energy_score >= 60:
            optimal_windows.append({
                "time_window": "08:30 - 11:30",
                "focus_type": "Peak Deep Work (Architecture, Core Coding, Strategy)",
            })
            optimal_windows.append({
                "time_window": "15:30 - 17:30",
                "focus_type": "Secondary Execution Window (Feature Implementation, Code Reviews)",
            })
        else:
            optimal_windows.append({
                "time_window": "09:30 - 11:30",
                "focus_type": "Gentle Focus Block (Scattered tasks, documentation)",
            })

        optimal_windows.append({
            "time_window": "13:30 - 15:00",
            "focus_type": "Low-Energy Administrative Window (Errands, email, habit routines)",
        })

        # 9. Recommended Task Categories
        if energy_score >= 75:
            recommended_tasks = ["CAREER", "LEARNING", "FINANCE"]
        elif energy_score >= 50:
            recommended_tasks = ["CAREER", "PERSONAL", "ERRAND"]
        else:
            recommended_tasks = ["HEALTH", "ADMIN", "ERRAND"]

        return EnergyProfile(
            date=snapshot.date,
            energy_score=energy_score,
            sleep_score=round(sleep_score, 1),
            circadian_phase=circadian,
            burnout_risk=burnout_risk,
            capacity_hours=capacity_hours,
            optimal_focus_windows=optimal_windows,
            recommended_task_types=recommended_tasks,
            fatigue_factors=fatigue_factors,
        )
