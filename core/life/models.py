"""Data models for RAJ OS Personal Life Intelligence Subsystem."""

from datetime import datetime
from enum import Enum
import time
import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from ..security.permissions import PermissionRing


# =====================================================================
# 1. Life Tasks & Actionable Items
# =====================================================================


class TaskCategory(str, Enum):
    CAREER = "CAREER"
    HEALTH = "HEALTH"
    FINANCE = "FINANCE"
    PERSONAL = "PERSONAL"
    ERRAND = "ERRAND"
    FAMILY = "FAMILY"
    LEARNING = "LEARNING"
    ADMIN = "ADMIN"
    OTHER = "OTHER"


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    DEFERRED = "DEFERRED"


class EnergyLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class LifeTask(BaseModel):
    """Actionable personal or professional life task."""

    id: str = Field(default_factory=lambda: f"ltask_{uuid.uuid4().hex[:8]}")
    title: str
    description: str = ""
    category: TaskCategory = TaskCategory.PERSONAL
    status: TaskStatus = TaskStatus.PENDING
    priority: int = Field(default=3, ge=1, le=5)  # 1 (lowest) to 5 (highest/urgent)
    energy_level: EnergyLevel = EnergyLevel.MEDIUM
    estimated_minutes: int = 30
    due_date: Optional[str] = None
    completed_at: Optional[str] = None
    parent_goal_id: Optional[str] = None
    permission_ring: int = 1
    tags: List[str] = Field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =====================================================================
# 2. Daily Cognitive & Physical Context
# =====================================================================


class MoodState(str, Enum):
    FOCUSED = "FOCUSED"
    OPTIMISTIC = "OPTIMISTIC"
    CALM = "CALM"
    ENERGETIC = "ENERGETIC"
    TIRED = "TIRED"
    STRESSED = "STRESSED"
    DISTRACTED = "DISTRACTED"
    NEUTRAL = "NEUTRAL"


class DailyContext(BaseModel):
    """Daily snapshot of personal energy, sleep, mood, and focus areas."""

    id: str = Field(default_factory=lambda: f"dctx_{uuid.uuid4().hex[:8]}")
    date: str  # Format: YYYY-MM-DD
    sleep_hours: Optional[float] = None
    energy_rating: int = Field(default=7, ge=1, le=10)
    mood: MoodState = MoodState.FOCUSED
    location: str = "Home Office"
    focus_areas: List[str] = Field(default_factory=list)
    notes: str = ""
    permission_ring: int = 1
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =====================================================================
# 3. Habits & Routines
# =====================================================================


class HabitFrequency(str, Enum):
    DAILY = "DAILY"
    WEEKDAYS = "WEEKDAYS"
    WEEKENDS = "WEEKENDS"
    WEEKLY = "WEEKLY"
    CUSTOM = "CUSTOM"


class HabitTimeOfDay(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    EVENING = "EVENING"
    ANYTIME = "ANYTIME"


class Habit(BaseModel):
    """Recurring personal habit, routine, or behavioral discipline."""

    id: str = Field(default_factory=lambda: f"habit_{uuid.uuid4().hex[:8]}")
    title: str
    description: str = ""
    frequency: HabitFrequency = HabitFrequency.DAILY
    target_time_of_day: HabitTimeOfDay = HabitTimeOfDay.MORNING
    current_streak: int = 0
    longest_streak: int = 0
    total_completions: int = 0
    last_completed_date: Optional[str] = None  # Format: YYYY-MM-DD
    is_active: bool = True
    permission_ring: int = 1
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =====================================================================
# 4. Calendar Events & Schedule
# =====================================================================


class EventCategory(str, Enum):
    WORK = "WORK"
    MEETING = "MEETING"
    PERSONAL = "PERSONAL"
    FOCUS_BLOCK = "FOCUS_BLOCK"
    REST = "REST"
    HEALTH = "HEALTH"
    LEARNING = "LEARNING"


class EventStatus(str, Enum):
    SCHEDULED = "SCHEDULED"
    CONFIRMED = "CONFIRMED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class CalendarEvent(BaseModel):
    """Scheduled calendar appointment, focus block, or event."""

    id: str = Field(default_factory=lambda: f"cal_{uuid.uuid4().hex[:8]}")
    title: str
    description: str = ""
    start_time: str  # ISO 8601 or YYYY-MM-DD HH:MM
    end_time: str    # ISO 8601 or YYYY-MM-DD HH:MM
    all_day: bool = False
    category: EventCategory = EventCategory.WORK
    location: Optional[str] = None
    status: EventStatus = EventStatus.SCHEDULED
    attendees: List[str] = Field(default_factory=list)
    permission_ring: int = 1
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =====================================================================
# 5. Strategic & Daily Decisions Journal
# =====================================================================


class DecisionImpact(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class DecisionStatus(str, Enum):
    EVALUATING = "EVALUATING"
    DECIDED = "DECIDED"
    EXECUTING = "EXECUTING"
    REVIEWED = "REVIEWED"


class Decision(BaseModel):
    """Explicit decision record with options, rationale, and retrospective outcomes."""

    id: str = Field(default_factory=lambda: f"dec_{uuid.uuid4().hex[:8]}")
    title: str
    context: str
    options: List[str] = Field(default_factory=list)
    chosen_option: Optional[str] = None
    rationale: str = ""
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    impact_level: DecisionImpact = DecisionImpact.MEDIUM
    status: DecisionStatus = DecisionStatus.EVALUATING
    expected_outcome: Optional[str] = None
    actual_outcome: Optional[str] = None
    quality_score: Optional[float] = None
    lessons: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    review_date: Optional[str] = None  # Format: YYYY-MM-DD
    outcome_notes: Optional[str] = None
    permission_ring: int = 1
    created_at: Optional[str] = None
    decided_at: Optional[str] = None
    reviewed_at: Optional[str] = None


# =====================================================================
# 6. Cognitive Energy & Routine Synthesis Models (Phase 6.3.2)
# =====================================================================


class CircadianPhase(str, Enum):
    PEAK_MORNING = "PEAK_MORNING"       # 08:00 - 11:30 High-agency architecture/coding
    MIDDAY_STABLE = "MIDDAY_STABLE"     # 11:30 - 13:30 Meetings & collaborative syncs
    AFTERNOON_DIP = "AFTERNOON_DIP"     # 13:30 - 15:30 Low-cognitive errands/admin
    EVENING_FOCUS = "EVENING_FOCUS"     # 15:30 - 18:30 Deep execution / reviews
    RECOVERY_WINDDOWN = "RECOVERY_WINDDOWN" # 18:30+ Reflection & Rest


class BurnoutRisk(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class EnergyProfile(BaseModel):
    """Cognitive energy assessment and capacity model."""

    date: str
    energy_score: float = Field(default=75.0, ge=0.0, le=100.0)
    sleep_score: float = Field(default=80.0, ge=0.0, le=100.0)
    circadian_phase: CircadianPhase = CircadianPhase.PEAK_MORNING
    burnout_risk: BurnoutRisk = BurnoutRisk.LOW
    capacity_hours: float = 6.0
    optimal_focus_windows: List[Dict[str, str]] = Field(default_factory=list)
    recommended_task_types: List[str] = Field(default_factory=list)
    fatigue_factors: List[str] = Field(default_factory=list)


class DailyLifeSnapshot(BaseModel):
    """Unified daily aggregated life state."""

    date: str
    daily_context: Optional[DailyContext] = None
    tasks_pending: List[LifeTask] = Field(default_factory=list)
    tasks_completed: List[LifeTask] = Field(default_factory=list)
    calendar_events: List[CalendarEvent] = Field(default_factory=list)
    active_habits: List[Habit] = Field(default_factory=list)
    strategic_goals: List[Dict[str, Any]] = Field(default_factory=list)
    energy_profile: Optional[EnergyProfile] = None
    total_scheduled_minutes: int = 0
    total_estimated_task_minutes: int = 0


class LifeMorningBriefing(BaseModel):
    """Morning Executive Briefing synthesized from LifeContext and Cognitive Energy."""

    id: str = Field(default_factory=lambda: f"lmb_{uuid.uuid4().hex[:8]}")
    date: str
    greeting: str
    energy_score: float
    energy_summary: str
    focus_areas: List[str] = Field(default_factory=list)
    top_tasks: List[LifeTask] = Field(default_factory=list)
    calendar_summary: List[CalendarEvent] = Field(default_factory=list)
    habits_due: List[Habit] = Field(default_factory=list)
    strategic_mission: str = ""
    proactive_advice: List[str] = Field(default_factory=list)
    created_at: Optional[str] = None


class LifeEveningReflection(BaseModel):
    """Evening Reflection synthesized from daily execution and habits."""

    id: str = Field(default_factory=lambda: f"ler_{uuid.uuid4().hex[:8]}")
    date: str
    consistency_score: float
    tasks_completed_count: int = 0
    tasks_pending_count: int = 0
    habits_completed_count: int = 0
    habits_total_count: int = 0
    energy_expenditure_summary: str = ""
    lessons_learned: List[str] = Field(default_factory=list)
    recovery_recommendation: str = ""
    notes: str = ""
    created_at: Optional[str] = None


# =====================================================================
# 7. Habit Formation & Task Prioritizer Models (Phase 6.3.3)
# =====================================================================


class ScoredLifeTask(BaseModel):
    """Dynamically prioritized life task with multi-factor scoring breakdown."""

    task: LifeTask
    composite_score: float = Field(default=50.0, ge=0.0, le=200.0)
    priority_rank: int = 1
    urgency_factor: float = 1.0
    goal_alignment_boost: float = 0.0
    energy_match_boost: float = 0.0
    scoring_breakdown: Dict[str, float] = Field(default_factory=dict)


class StreakStatus(str, Enum):
    COMPLETED_TODAY = "COMPLETED_TODAY"
    ACTIVE_PENDING = "ACTIVE_PENDING"
    AT_RISK = "AT_RISK"
    BROKEN = "BROKEN"
    MILESTONE_APPROACHING = "MILESTONE_APPROACHING"


class HabitFormationStage(str, Enum):
    INITIATION = "INITIATION"         # 1 - 21 days: conscious effort required
    STABILIZATION = "STABILIZATION"   # 22 - 66 days: behavioral consolidation
    AUTOMATED = "AUTOMATED"           # 66+ days: permanent identity routine


class StreakAnalysis(BaseModel):
    """Deep analysis of habit streak continuity, formation stage, and health."""

    habit_id: str
    habit_title: str
    current_streak: int
    longest_streak: int
    total_completions: int
    status: StreakStatus
    formation_stage: HabitFormationStage
    health_score: float = Field(default=80.0, ge=0.0, le=100.0)
    next_milestone: int = 7
    days_to_next_milestone: int = 1
    streak_protection_advice: Optional[str] = None


class ScheduledTaskSlot(BaseModel):
    """Allocated time window for prioritized execution."""

    task: LifeTask
    time_window: str
    focus_type: str
    duration_minutes: int = 30


class ProductivityInsight(BaseModel):
    """Learned empirical pattern from historical execution, reflections, and contexts."""

    id: str = Field(default_factory=lambda: f"pins_{uuid.uuid4().hex[:8]}")
    pattern_type: str  # 'PEAK_HOURS', 'SLEEP_CORRELATION', 'HABIT_MOMENTUM', 'CATEGORY_VELOCITY'
    title: str
    observation: str
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    recommended_action: str
    discovered_at: Optional[str] = None


# =====================================================================
# 8. Decision Quality, Behavioral Patterns & Wisdom (Phase 6.3.4)
# =====================================================================


class DecisionVerdict(str, Enum):
    HIGH_QUALITY_SUCCESS = "HIGH_QUALITY_SUCCESS"
    PROCESS_SUCCESS_OUTCOME_FAIL = "PROCESS_SUCCESS_OUTCOME_FAIL"
    OVERCONFIDENT_FAILURE = "OVERCONFIDENT_FAILURE"
    UNDERCONFIDENT_SUCCESS = "UNDERCONFIDENT_SUCCESS"
    MODERATE_QUALITY = "MODERATE_QUALITY"


class DecisionQualityEvaluation(BaseModel):
    """Calculated decision quality analysis separating process rigor from raw outcome."""

    decision_id: str
    process_rigor_score: float = Field(default=80.0, ge=0.0, le=100.0)
    outcome_satisfaction_score: float = Field(default=80.0, ge=0.0, le=100.0)
    calibration_score: float = Field(default=85.0, ge=0.0, le=100.0)
    composite_quality_score: float = Field(default=80.0, ge=0.0, le=100.0)
    verdict: DecisionVerdict = DecisionVerdict.HIGH_QUALITY_SUCCESS
    lessons: List[str] = Field(default_factory=list)


class BehavioralPatternCategory(str, Enum):
    DECISION_BIAS = "DECISION_BIAS"
    ENERGY_CYCLE = "ENERGY_CYCLE"
    HABIT_MOMENTUM = "HABIT_MOMENTUM"
    TASK_PROCRASTINATION = "TASK_PROCRASTINATION"
    GOAL_ALIGNMENT = "GOAL_ALIGNMENT"


class PatternImpact(str, Enum):
    POSITIVE = "POSITIVE"
    NEUTRAL = "NEUTRAL"
    NEGATIVE = "NEGATIVE"


class BehavioralPattern(BaseModel):
    """Identified longitudinal behavioral tendency across decisions, tasks, or habits."""

    id: str = Field(default_factory=lambda: f"pat_{uuid.uuid4().hex[:8]}")
    category: BehavioralPatternCategory = BehavioralPatternCategory.DECISION_BIAS
    title: str
    description: str
    evidence_count: int = 1
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    impact: PatternImpact = PatternImpact.POSITIVE
    recommended_interventions: List[str] = Field(default_factory=list)
    discovered_at: Optional[str] = None


class RetrospectiveHorizon(str, Enum):
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    QUARTERLY = "QUARTERLY"


class RetrospectiveReport(BaseModel):
    """Synthesized longitudinal retrospective covering decisions, tasks, habits, and wisdom."""

    id: str = Field(default_factory=lambda: f"retro_{uuid.uuid4().hex[:8]}")
    horizon: RetrospectiveHorizon = RetrospectiveHorizon.WEEKLY
    start_date: str
    end_date: str
    decisions_count: int = 0
    reviewed_decisions_count: int = 0
    average_decision_quality: float = 0.0
    tasks_completed_count: int = 0
    task_completion_rate: float = 0.0
    habit_consistency_rate: float = 0.0
    dominant_patterns: List[BehavioralPattern] = Field(default_factory=list)
    key_wisdom_principles: List[str] = Field(default_factory=list)
    strategic_adjustments: List[str] = Field(default_factory=list)
    created_at: Optional[str] = None


class WisdomSourceType(str, Enum):
    DECISION_REVIEW = "DECISION_REVIEW"
    RETROSPECTIVE = "RETROSPECTIVE"
    HABIT_INSIGHT = "HABIT_INSIGHT"
    EXECUTION_PATTERN = "EXECUTION_PATTERN"


class WisdomItem(BaseModel):
    """Crystallized heuristic, mental model, or life principle."""

    id: str = Field(default_factory=lambda: f"wis_{uuid.uuid4().hex[:8]}")
    principle: str
    context: str = ""
    source_type: WisdomSourceType = WisdomSourceType.DECISION_REVIEW
    applicability_domains: List[str] = Field(default_factory=list)
    strength_score: float = Field(default=0.85, ge=0.0, le=1.0)
    created_at: Optional[str] = None



