"""Unit tests for Phase 5.4: Single-Orchestrator Multi-Agent Intelligence Layer."""

import pytest
from core.agents import (
    AgentDispatcher,
    AgentMemorySync,
    AgentRegistry,
    AgentStatus,
    AgentType,
    AuditReport,
    LearningCoachAgent,
    LearningPathResult,
    ResearchAgent,
    ResearchResult,
    SystemAuditorAgent,
)
from core.memory.database import DatabaseManager
from core.security.permissions import PermissionRing


def test_agent_creation_and_metadata():
    """Verify BaseAgent initialization and profile metadata."""
    agent = ResearchAgent()
    profile = agent.get_profile()

    assert profile.name == "Research Agent 🔎"
    assert profile.agent_type == AgentType.RESEARCHER
    assert profile.permission_ring == PermissionRing.RING_1
    assert profile.status == AgentStatus.AVAILABLE
    assert "read" in profile.allowed_capabilities


def test_agent_registry():
    """Verify AgentRegistry registration and lookups."""
    registry = AgentRegistry()
    researcher = ResearchAgent()
    coach = LearningCoachAgent()
    auditor = SystemAuditorAgent()

    registry.register(researcher)
    registry.register(coach)
    registry.register(auditor)

    assert registry.get("researcher") == researcher
    assert registry.get("learning_coach") == coach
    assert registry.get("auditor") == auditor
    assert len(registry.list_agents()) == 3
    assert len(registry.list_profiles()) == 3


def test_agent_dispatcher_routing():
    """Verify AgentDispatcher infers appropriate agent from task text."""
    registry = AgentRegistry()
    researcher = ResearchAgent()
    coach = LearningCoachAgent()
    auditor = SystemAuditorAgent()

    registry.register(researcher)
    registry.register(coach)
    registry.register(auditor)

    dispatcher = AgentDispatcher(registry=registry)

    # 1. Audit routing
    a1 = dispatcher.select_agent_for_task("Run a system health audit and check database")
    assert a1.agent_type == AgentType.AUDITOR

    # 2. Coach routing
    a2 = dispatcher.select_agent_for_task("How should I study Transformers and PyTorch?")
    assert a2.agent_type == AgentType.LEARNING_COACH

    # 3. Research routing
    a3 = dispatcher.select_agent_for_task("Research multi-agent cognitive architectures")
    assert a3.agent_type == AgentType.RESEARCHER


@pytest.mark.asyncio
async def test_research_agent_execution_and_summary():
    """Verify ResearchAgent execution generates structured findings and markdown summary."""
    agent = ResearchAgent()
    res = await agent.execute("Transformer Attention Mechanisms")

    assert isinstance(res, ResearchResult)
    assert len(res.sources) >= 1
    assert len(res.key_insights) >= 2
    assert "Transformer Attention Mechanisms" in res.topic

    summary = await agent.summarize(res)
    assert "Research Summary" in summary
    assert "Key Insights" in summary


@pytest.mark.asyncio
async def test_learning_coach_agent_execution():
    """Verify LearningCoachAgent produces structured curriculum stages."""
    agent = LearningCoachAgent()
    res = await agent.execute("Deep Learning Architecture")

    assert isinstance(res, LearningPathResult)
    assert res.estimated_weeks >= 3
    assert len(res.recommended_path) >= 3
    assert len(res.key_milestones) >= 2

    summary = await agent.summarize(res)
    assert "Personalized Learning Roadmap" in summary


@pytest.mark.asyncio
async def test_system_auditor_execution(test_db: DatabaseManager):
    """Verify SystemAuditorAgent audits database, memory, and permissions."""
    agent = SystemAuditorAgent(db=test_db)
    report = await agent.execute("Audit System")

    assert isinstance(report, AuditReport)
    assert report.overall_score >= 0.70
    assert report.database_status == "Healthy"
    assert "Permission Rings" in report.security_status

    summary = await agent.summarize(report)
    assert "SYSTEM AUDIT REPORT" in summary


@pytest.mark.asyncio
async def test_agent_execution_database_logging(test_db: DatabaseManager):
    """Verify AgentDispatcher records execution logs to SQLite agent_executions table."""
    registry = AgentRegistry()
    researcher = ResearchAgent(db=test_db)
    registry.register(researcher)

    dispatcher = AgentDispatcher(registry=registry, db=test_db)
    res, summary = await dispatcher.dispatch("Research Distributed Consensus", "researcher")

    assert res is not None
    assert summary != ""

    # Check database log
    executions = await test_db.list_agent_executions(limit=5)
    assert len(executions) >= 1
    assert executions[0]["agent_name"] == "Research Agent 🔎"
    assert executions[0]["status"] == "completed"
    assert executions[0]["permission_ring"] == "RING_1"


def test_agent_permission_boundaries():
    """Verify subagents have restricted permission rings and cannot write files directly."""
    researcher = ResearchAgent()
    coach = LearningCoachAgent()
    auditor = SystemAuditorAgent()

    # Research Agent is strictly Read-Only (RING_1)
    assert researcher.permission_ring == PermissionRing.RING_1
    assert "write" not in researcher.allowed_capabilities
    assert "terminal_exec" not in researcher.allowed_capabilities

    # Learning Coach operates at RING_0
    assert coach.permission_ring == PermissionRing.RING_0
    assert "write" not in coach.allowed_capabilities

    # System Auditor operates at RING_1
    assert auditor.permission_ring == PermissionRing.RING_1
    assert "write" not in auditor.allowed_capabilities


@pytest.mark.asyncio
async def test_agent_memory_sync(test_db: DatabaseManager):
    """Verify AgentMemorySync creates permanent memory records for agent results."""
    sync = AgentMemorySync(db=test_db)

    # 1. Sync Research Result
    r_res = ResearchResult(
        topic="Sovereign AI Subsystems",
        sources=["RAJ OS Specs"],
        key_insights=["Local execution ensures deterministic control"],
        summary="Deep investigation of local AI subsystems.",
    )
    await sync.sync_result("Research Agent 🔎", "Research Sovereign AI", r_res)

    # Verify memory
    async with test_db._db.execute("SELECT * FROM semantic_memory WHERE content LIKE '%Sovereign AI Subsystems%'") as cur:
        rows = await cur.fetchall()
        assert len(rows) >= 1
        assert "Sovereign AI Subsystems" in rows[0]["content"]
