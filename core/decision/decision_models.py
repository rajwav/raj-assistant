"""Data models and schemas for RAJ OS Personal Decision Intelligence Layer."""

import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DecisionScore(BaseModel):
    """Multi-dimensional scoring model assessing personal fit for a decision."""

    technical_quality: float = Field(default=0.8, ge=0.0, le=1.0)
    cost_efficiency: float = Field(default=0.8, ge=0.0, le=1.0)
    complexity: float = Field(default=0.3, ge=0.0, le=1.0)  # Lower is simpler
    time_required: float = Field(default=0.4, ge=0.0, le=1.0)  # Lower is faster
    goal_alignment: float = Field(default=0.9, ge=0.0, le=1.0)
    constraint_fit: float = Field(default=0.9, ge=0.0, le=1.0)
    personal_fit_score: float = Field(default=0.85, ge=0.0, le=1.0)

    @classmethod
    def calculate(
        cls,
        technical_quality: float,
        cost_efficiency: float,
        complexity: float,
        time_required: float,
        goal_alignment: float,
        constraint_fit: float,
    ) -> "DecisionScore":
        """
        Personal Fit Score = technical_quality + goal_alignment + constraint_fit - unnecessary_complexity
        Normalized into 0.0 to 1.0 range.
        """
        raw_score = (
            (technical_quality * 0.25)
            + (goal_alignment * 0.30)
            + (constraint_fit * 0.25)
            + (cost_efficiency * 0.15)
            - (complexity * 0.20)
            - (time_required * 0.10)
        )
        fit = max(0.0, min(1.0, round(raw_score, 3)))

        return cls(
            technical_quality=round(technical_quality, 2),
            cost_efficiency=round(cost_efficiency, 2),
            complexity=round(complexity, 2),
            time_required=round(time_required, 2),
            goal_alignment=round(goal_alignment, 2),
            constraint_fit=round(constraint_fit, 2),
            personal_fit_score=fit,
        )


class DecisionConstraints(BaseModel):
    """Personal and environmental constraints for decision evaluation."""

    budget_monthly_usd: float = 0.0  # Frugal / bootstrap default
    hardware: str = "MacBook M1 Apple Silicon"
    team_size: int = 1  # Solo developer / small startup
    time_availability_hours_per_week: int = 25
    cloud_budget_tolerance: str = "low"  # low, medium, high


class DecisionContext(BaseModel):
    """Assembled personalized context for decision reasoning."""

    query: str
    user_skills: List[str] = Field(default_factory=list)
    user_preferences: List[str] = Field(default_factory=list)
    active_goals: List[Dict[str, Any]] = Field(default_factory=list)
    constraints: DecisionConstraints = Field(default_factory=DecisionConstraints)
    historical_principles: List[str] = Field(default_factory=list)
    created_at: float = Field(default_factory=time.time)


class DecisionRecommendation(BaseModel):
    """Personalized decision recommendation returned to the user."""

    query: str
    decision: str
    reasoning: str
    tradeoffs: Dict[str, List[str]] = Field(
        default_factory=lambda: {"advantages": [], "disadvantages": []}
    )
    next_action: str
    score: DecisionScore
    procedural_memory_entry: Optional[str] = None
    created_at: float = Field(default_factory=time.time)
