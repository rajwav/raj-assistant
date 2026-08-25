"""Unit tests for RAJ OS Phase 6.3.4: Decision Journaling & Retrospective Insight Engine."""

import pytest
from core.knowledge.graph import KnowledgeGraph
from core.life.advisor import LifeAdvisor
from core.life.decisions import DecisionEngine
from core.life.models import (
    BehavioralPatternCategory,
    Decision,
    DecisionImpact,
    DecisionQualityEvaluation,
    DecisionStatus,
    DecisionVerdict,
    PatternImpact,
    RetrospectiveHorizon,
    RetrospectiveReport,
    WisdomItem,
    WisdomSourceType,
)
from core.life.patterns import BehavioralPatternDetector
from core.life.retrospective import RetrospectiveEngine
from core.life.wisdom_memory import WisdomMemorySync
from core.memory.database import DatabaseManager


# =====================================================================
# 1. Decision Capture & Quality Evaluation Tests
# =====================================================================


@pytest.mark.asyncio
async def test_decision_capture_and_quality_evaluation(test_db: DatabaseManager):
    """Verify decision capture workflow and multidimensional quality scoring."""
    engine = DecisionEngine(db=test_db)

    # 1. Capture Decision
    decision: Decision = await engine.capture_decision(
        title="Migrate Vector Index to Native HNSW",
        context="Evaluation of vector search performance and zero-dependency offline latency.",
        options=["SQLite-VSS", "Custom Native HNSW in Python/C", "External Qdrant Instance"],
        chosen_option="Custom Native HNSW in Python/C",
        rationale="Guarantees pure in-process execution with zero external daemon dependencies.",
        confidence=0.90,
        impact_level=DecisionImpact.HIGH,
        expected_outcome="Sub-5ms nearest-neighbor retrieval with zero network hops.",
        review_date="2026-08-20",
        tags=["vector_search", "hnsw", "architecture"],
        decision_id="dec_hnsw_01",
    )

    assert decision.id == "dec_hnsw_01"
    assert decision.status == DecisionStatus.DECIDED
    assert len(decision.options) == 3
    assert decision.confidence == 0.90

    # 2. Evaluate Decision Quality (High process rigor + high outcome)
    evaluation: DecisionQualityEvaluation = engine.calculate_decision_quality(
        decision=decision,
        outcome_satisfaction=95.0,
        lessons=["In-process native indexes simplify distribution and elimination of daemon state."],
    )

    assert evaluation.process_rigor_score == 100.0
    assert evaluation.outcome_satisfaction_score == 95.0
    assert evaluation.composite_quality_score >= 90.0
    assert evaluation.verdict == DecisionVerdict.HIGH_QUALITY_SUCCESS

    # 3. Record Outcome Review in SQLite
    reviewed_eval = await engine.review_decision_outcome(
        decision_id="dec_hnsw_01",
        actual_outcome="Achieved 3.2ms average vector query latency in benchmarks.",
        outcome_satisfaction=95.0,
        lessons=["In-process native indexes eliminate daemon lifecycle complexity."],
        outcome_notes="Benchmarked on 10,000 document chunk embeddings.",
    )

    assert reviewed_eval is not None
    assert reviewed_eval.composite_quality_score >= 90.0

    # Verify DB state
    db_dec = await test_db.get_decision("dec_hnsw_01")
    assert db_dec["status"] == "REVIEWED"
    assert db_dec["actual_outcome"] == "Achieved 3.2ms average vector query latency in benchmarks."
    assert db_dec["quality_score"] is not None


@pytest.mark.asyncio
async def test_decision_due_review_detection(test_db: DatabaseManager):
    """Verify DecisionEngine detects decisions due for retrospective review."""
    engine = DecisionEngine(db=test_db)

    # Capture 1 decision due today and 1 due in future
    await engine.capture_decision(
        title="Due Decision",
        context="Testing review trigger",
        chosen_option="Option A",
        review_date="2026-08-20",
        decision_id="dec_due_today",
    )
    await engine.capture_decision(
        title="Future Decision",
        context="Testing future review",
        chosen_option="Option B",
        review_date="2026-09-30",
        decision_id="dec_future",
    )

    due_list = await engine.get_due_decision_reviews(target_date="2026-08-20")
    assert len(due_list) >= 1
    assert any(d.id == "dec_due_today" for d in due_list)
    assert not any(d.id == "dec_future" for d in due_list)


# =====================================================================
# 2. Behavioral Pattern Detector Tests
# =====================================================================


@pytest.mark.asyncio
async def test_behavioral_pattern_detector_overconfidence_and_procrastination(test_db: DatabaseManager):
    """Verify BehavioralPatternDetector identifies overconfidence and task deferral."""
    engine = DecisionEngine(db=test_db)
    detector = BehavioralPatternDetector(db=test_db)

    # Seed 2 overconfident decisions reviewed with poor outcome
    d1 = await engine.capture_decision(
        title="Overoptimistic Timeline",
        context="Planned 1-day refactor",
        options=["Fast Refactor", "Careful Phase"],
        chosen_option="Fast Refactor",
        confidence=0.95,
        decision_id="dec_over_1",
    )
    await engine.review_decision_outcome(
        decision_id="dec_over_1",
        actual_outcome="Took 5 days due to unforeseen edge cases.",
        outcome_satisfaction=30.0,
    )

    d2 = await engine.capture_decision(
        title="Underestimated Dependency",
        context="Chose experimental library",
        options=["Experimental Lib", "Stable Stdlib"],
        chosen_option="Experimental Lib",
        confidence=0.90,
        decision_id="dec_over_2",
    )
    await engine.review_decision_outcome(
        decision_id="dec_over_2",
        actual_outcome="Library had breaking API bugs.",
        outcome_satisfaction=25.0,
    )

    # Seed 2 overdue priority 5 tasks
    await test_db.create_life_task(
        task_id="ltask_overdue_1",
        title="Critical Security Audit",
        priority=5,
        status="PENDING",
        due_date="2026-08-15",
    )
    await test_db.create_life_task(
        task_id="ltask_overdue_2",
        title="Database Migration Script",
        priority=4,
        status="PENDING",
        due_date="2026-08-16",
    )

    patterns = await detector.detect_patterns()
    assert len(patterns) >= 2

    categories = [p.category for p in patterns]
    assert BehavioralPatternCategory.DECISION_BIAS in categories
    assert BehavioralPatternCategory.TASK_PROCRASTINATION in categories


# =====================================================================
# 3. Longitudinal Retrospective Engine Tests
# =====================================================================


@pytest.mark.asyncio
async def test_retrospective_engine_weekly_and_monthly_report(test_db: DatabaseManager):
    """Verify RetrospectiveEngine synthesizes metrics, decision quality, and strategic adjustments."""
    retro_engine = RetrospectiveEngine(db=test_db)

    # Seed reviewed decisions
    dec_engine = DecisionEngine(db=test_db)
    await dec_engine.capture_decision(
        title="Sprint Architecture Selection",
        context="Modular architecture choice",
        options=["Monolith", "Subsystems"],
        chosen_option="Subsystems",
        decision_id="dec_retro_1",
    )
    await dec_engine.review_decision_outcome(
        decision_id="dec_retro_1",
        actual_outcome="Clean subsystem boundaries achieved.",
        outcome_satisfaction=88.0,
        lessons=["Explicit interfaces prevent cyclic subsystem dependencies."],
    )

    report: RetrospectiveReport = await retro_engine.generate_retrospective(
        horizon=RetrospectiveHorizon.WEEKLY,
        start_date="2026-08-13",
        end_date="2026-08-20",
    )

    assert report.horizon == RetrospectiveHorizon.WEEKLY
    assert report.decisions_count >= 1
    assert report.reviewed_decisions_count >= 1
    assert report.average_decision_quality >= 70.0
    assert len(report.key_wisdom_principles) >= 1
    assert len(report.strategic_adjustments) >= 1


# =====================================================================
# 4. Wisdom Memory Sync Tests
# =====================================================================


@pytest.mark.asyncio
async def test_wisdom_memory_sync_and_knowledge_graph(test_db: DatabaseManager):
    """Verify WisdomMemorySync stores principles in SQLite, Semantic Memory, and Knowledge Graph."""
    kg = KnowledgeGraph(test_db)
    wisdom_sync = WisdomMemorySync(db=test_db, kg=kg)

    principle_text = "Decouple in-memory event buses from blocking disk writes"

    # 1. Record Wisdom Item
    item: WisdomItem = await wisdom_sync.record_wisdom(
        principle=principle_text,
        context="Prevent event loop latency during high-frequency telemetry",
        source_type=WisdomSourceType.DECISION_REVIEW,
        applicability=["SYSTEMS_ARCHITECTURE", "CONCURRENCY"],
        strength_score=0.92,
    )

    assert item.id.startswith("wis_")
    assert item.principle.startswith("Decouple in-memory")

    # 2. Verify in SQLite wisdom_principles table
    principles_list = await wisdom_sync.list_wisdom(limit=10)
    assert len(principles_list) >= 1
    assert any(w.id == item.id for w in principles_list)

    # 3. Verify in Semantic Memory
    async with test_db._db.execute("SELECT * FROM semantic_memory WHERE source_type = 'wisdom_memory_sync'") as cur:
        row = await cur.fetchone()
        assert row is not None
        assert "Decouple in-memory event buses" in row["content"]

    # 4. Verify in Knowledge Graph
    concept = await kg.get_concept(principle_text[:40].strip())
    assert concept is not None
    assert "Principle:" in concept.summary


# =====================================================================
# 5. Upgraded LifeAdvisor Evidence-Based Guidance Tests
# =====================================================================


@pytest.mark.asyncio
async def test_life_advisor_evidence_based_guidance(test_db: DatabaseManager):
    """Verify LifeAdvisor includes behavioral pattern alerts and decision review reminders."""
    dec_engine = DecisionEngine(db=test_db)
    await dec_engine.capture_decision(
        title="Pending Decision Review",
        context="Testing advisor trigger",
        chosen_option="Approach A",
        review_date="2026-08-20",
        decision_id="dec_adv_due",
    )

    advisor = LifeAdvisor(db=test_db)
    advice = await advisor.generate_advice(target_date="2026-08-20")

    types = [a["type"] for a in advice]
    assert "DECISION_REVIEW_DUE" in types
