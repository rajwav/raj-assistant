"""Unit tests for Milestone 2.6: Model Performance Learning & Adaptive Routing."""

import pytest
from core.memory.database import DatabaseManager
from core.router.classifier import TaskDomain
from core.router.engine import CognitiveRouter
from core.router.learner import ModelPerformanceLearner
from core.router.metrics import estimate_cost
from core.router.optimizer import AdaptiveRoutingOptimizer
from core.router.types import ChatMessage, MessageRole


def test_cost_estimator():
    # Claude Sonnet
    c1 = estimate_cost("claude-3-7-sonnet-latest", tokens_in=1000, tokens_out=500)
    assert c1 > 0.005

    # Local Ollama is Free
    c2 = estimate_cost("qwen2.5:7b-instruct", tokens_in=2000, tokens_out=1000)
    assert c2 == 0.0


@pytest.mark.asyncio
async def test_model_metrics_storage(test_db: DatabaseManager):
    await test_db.record_model_metric(
        request_id="req_101",
        model_name="claude-3-7-sonnet-latest",
        task_category="coding",
        latency_ms=1250.0,
        tokens_in=350,
        tokens_out=120,
        cost_usd=0.0028,
        success=True,
        fallback_triggered=False,
    )

    metrics = await test_db.get_model_metrics(task_category="coding")
    assert len(metrics) >= 1
    assert metrics[0]["model_name"] == "claude-3-7-sonnet-latest"
    assert metrics[0]["latency_ms"] == 1250
    assert metrics[0]["success"] == 1


@pytest.mark.asyncio
async def test_performance_calculation(test_db: DatabaseManager):
    learner = ModelPerformanceLearner(test_db)

    # Record 3 metrics for claude in coding: 2 successes, 1 failure
    await test_db.record_model_metric("r1", "claude-3-7-sonnet-latest", "coding", 2000, 100, 100, 0.001, True)
    await test_db.record_model_metric("r2", "claude-3-7-sonnet-latest", "coding", 3000, 100, 100, 0.001, True)
    await test_db.record_model_metric("r3", "claude-3-7-sonnet-latest", "coding", 1000, 100, 100, 0.001, False)

    stats = await learner.get_stats_for_model(domain="coding", model_name="claude-3-7-sonnet-latest")
    assert stats.sample_count == 3
    assert stats.success_count == 2
    assert stats.success_rate == pytest.approx(0.667, 0.01)
    assert stats.average_latency_ms == 2000.0


@pytest.mark.asyncio
async def test_adaptive_routing(test_db: DatabaseManager):
    learner = ModelPerformanceLearner(test_db)
    optimizer = AdaptiveRoutingOptimizer(learner)

    # 1. Rank candidates for Coding domain
    coding_ranks = await optimizer.rank_candidates(TaskDomain.CODING)
    assert len(coding_ranks) >= 2
    best_coding_model, best_coding_provider, score, _ = coding_ranks[0]
    assert "claude" in best_coding_model.lower() or "qwen" in best_coding_model.lower()

    # 2. Rank candidates for Research domain
    research_ranks = await optimizer.rank_candidates(TaskDomain.RESEARCH)
    best_research_model, _, _, _ = research_ranks[0]
    assert "gemini" in best_research_model.lower()

    # 3. Select optimal route for Private domain
    private_decision = await optimizer.select_optimal_route(TaskDomain.PRIVATE_DATA, "Personal data intent")
    assert private_decision.provider == "ollama"
    assert "qwen" in private_decision.model


@pytest.mark.asyncio
async def test_feedback_learning(test_db: DatabaseManager):
    # Record metric
    await test_db.record_model_metric("r_feed", "gemini-2.0-flash", "general_chat", 300, 50, 50, 0.0001, True)

    # Submit positive feedback (+1.0)
    updated = await test_db.update_last_metric_feedback(1.0)
    assert updated is True

    # Check updated metric
    metrics = await test_db.get_model_metrics(task_category="general_chat")
    assert metrics[0]["user_feedback"] == 1.0


@pytest.mark.asyncio
async def test_router_engine_end_to_end_telemetry(test_db: DatabaseManager):
    router = CognitiveRouter(db=test_db)
    messages = [ChatMessage(role=MessageRole.USER, content="Build a React dashboard")]

    # Generate completion
    resp = await router.generate(messages)
    assert resp.content != ""

    # Telemetry should be automatically saved in test_db
    metrics = await test_db.get_model_metrics(task_category="coding")
    assert len(metrics) >= 1
    assert metrics[0]["latency_ms"] >= 0
