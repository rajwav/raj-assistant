"""Unit tests for Personal Decision Intelligence Layer."""

import pytest
from core.decision import (
    DecisionConstraints,
    DecisionContext,
    DecisionContextBuilder,
    DecisionEngine,
    DecisionRecommendation,
    DecisionScore,
    DecisionScorer,
)
from core.memory.database import DatabaseManager


@pytest.mark.asyncio
async def test_decision_context_creation(test_db):
    """Test creation of DecisionContext with profile, active goals, constraints, and principles."""
    # Seed a goal in test_db
    await test_db.create_goal(
        goal_id="goal_startup_1",
        title="Launch Autonomous AI Startup",
        description="Ship sovereign personal OS",
        priority=1,
    )

    builder = DecisionContextBuilder(db=test_db)
    context = await builder.build("Should I adopt Kubernetes or single VPS for MVP?")

    assert context.query == "Should I adopt Kubernetes or single VPS for MVP?"
    assert len(context.user_skills) > 0
    assert len(context.active_goals) >= 1
    assert any(g["title"] == "Launch Autonomous AI Startup" for g in context.active_goals)
    assert context.constraints.team_size == 1
    assert "Apple Silicon" in context.constraints.hardware
    assert len(context.historical_principles) > 0


def test_goal_alignment_scoring():
    """Test multi-dimensional DecisionScore calculation and goal alignment weighting."""
    score_high = DecisionScore.calculate(
        technical_quality=0.85,
        cost_efficiency=0.95,
        complexity=0.20,
        time_required=0.20,
        goal_alignment=0.95,
        constraint_fit=0.95,
    )
    assert score_high.personal_fit_score >= 0.70
    assert score_high.goal_alignment == 0.95

    score_low = DecisionScore.calculate(
        technical_quality=0.90,
        cost_efficiency=0.20,
        complexity=0.90,
        time_required=0.85,
        goal_alignment=0.30,
        constraint_fit=0.25,
    )
    assert score_low.personal_fit_score < score_high.personal_fit_score


def test_constraint_awareness():
    """Test DecisionScorer evaluates constraint fit against solo developer and budget."""
    scorer = DecisionScorer()

    context_k8s = DecisionContext(
        query="Should I use Kubernetes for my startup?",
        user_skills=["Python"],
        constraints=DecisionConstraints(team_size=1, budget_monthly_usd=0.0),
    )
    score_k8s = scorer.score(context_k8s)
    # Heavy infrastructure must have lower personal fit score for solo bootstrap
    assert score_k8s.complexity >= 0.80
    assert score_k8s.constraint_fit <= 0.40

    context_simple = DecisionContext(
        query="Should I use Docker Compose on a single VPS for my startup?",
        user_skills=["Python"],
        constraints=DecisionConstraints(team_size=1, budget_monthly_usd=0.0),
    )
    score_simple = scorer.score(context_simple)
    assert score_simple.personal_fit_score > score_k8s.personal_fit_score
    assert score_simple.constraint_fit >= 0.80


@pytest.mark.asyncio
async def test_personalized_recommendation(test_db):
    """Test end-to-end DecisionEngine recommendation synthesis and procedural memory recording."""
    engine = DecisionEngine(db=test_db)
    rec = await engine.decide("Should I use Kubernetes for my startup?")

    assert isinstance(rec, DecisionRecommendation)
    assert "Kubernetes" in rec.decision or "VPS" in rec.decision
    assert "solo developer" in rec.reasoning or "overhead" in rec.reasoning
    assert len(rec.tradeoffs["advantages"]) > 0
    assert len(rec.tradeoffs["disadvantages"]) > 0
    assert len(rec.next_action) > 0
    assert rec.procedural_memory_entry is not None

    # Verify that procedural memory item was persisted in SQLite
    async with test_db._db.execute(
        "SELECT * FROM semantic_memory WHERE source_type = 'procedural' OR content LIKE '%startup%' OR content LIKE '%Kubernetes%'"
    ) as cur:
        rows = await cur.fetchall()
        assert len(rows) >= 1
        assert "startup" in rows[0]["content"].lower() or "kubernetes" in rows[0]["content"].lower() or "docker" in rows[0]["content"].lower()
