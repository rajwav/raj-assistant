"""Automated Capability Validation Test Suite for RAJ OS.

Tests real end-to-end capabilities across:
A) Personal Memory & Identity Retrieval
B) Document Intelligence (Ingestion, Search, Q&A)
C) Browser Intelligence (Search, Page Ingestion, Brain Sync)
D) Life Intelligence (Executive Briefing, Task Prioritization, Habits, Retrospectives)
E) Sovereign Local Voice Interface (Microphone, STT, TTS)
"""

from pathlib import Path
import pytest

from core.context.identity_context import IdentityContextBuilder, IdentityProfile
from core.documents import DocumentIndexer, DocumentRetriever
from core.knowledge.graph import KnowledgeGraph
from core.knowledge.models import RelationshipType
from core.life import (
    DailyContext,
    Decision,
    DecisionImpact,
    Habit,
    HabitFormationStage,
    HabitTimeOfDay,
    LifeBootstrapper,
    LifeTask,
    MoodState,
    RetrospectiveHorizon,
    TaskCategory,
)
from core.life.cli_service import LifeCLIService
from core.memory.database import DatabaseManager
from core.memory.lifecycle import MemoryLifecycleManager
from core.memory.models import MemoryCategory, StorageType
from core.reflection import ReflectionEngine
from core.voice import (
    MicrophoneRecorder,
    SpeechRecognizer,
    SpeechSynthesizer,
    VoiceEngine,
)


# =====================================================================
# Scenario A: Personal Memory & Identity Retrieval
# =====================================================================


@pytest.mark.asyncio
async def test_scenario_a_personal_memory_and_identity(test_db: DatabaseManager):
    """Scenario A: Verify user identity, goals, and project context retrieval on 'Who am I?'."""
    lifecycle = MemoryLifecycleManager(test_db)
    await lifecycle.create_memory(
        content="Raj is an AI Systems Architect building InnoSphere and RAJ OS.",
        category=MemoryCategory.IDENTITY,
        storage_type=StorageType.PERMANENT,
        is_explicit=True,
    )
    await test_db.create_goal(
        goal_id="goal_innosphere",
        title="Build InnoSphere into an Autonomous AI Company",
        description="Autonomous AI agent infrastructure and runtime.",
        priority=10,
    )

    # 1. Identity Profile Synthesis
    builder = IdentityContextBuilder(db=test_db)
    profile: IdentityProfile = await builder.build_identity_profile("Who am I?")

    assert profile.user_name == "Raj"
    assert "AI Systems Architect" in profile.role or "AI Architect" in profile.role
    assert any("InnoSphere" in g for g in profile.active_goals)
    assert any("RAJ OS" in p for p in profile.current_projects)

    # 2. Reflection Engine Context-Aware Response
    reflector = ReflectionEngine(db=test_db, context_builder=builder)
    reflection = await reflector.reflect("Who am I?")

    assert "Raj" in reflection.direct_answer
    assert "AI Systems Architect" in reflection.direct_answer
    assert len(reflection.relevant_goals) >= 1


# =====================================================================
# Scenario B: Document Intelligence (Ingestion, Search, Q&A)
# =====================================================================


@pytest.mark.asyncio
async def test_scenario_b_document_intelligence(test_db: DatabaseManager, tmp_path: Path):
    """Scenario B: Ingest a document, perform FTS5 search, and verify retrieval answer."""
    doc_path = tmp_path / "architecture_spec.md"
    doc_path.write_text(
        "# RAJ OS Architecture Specification\n\n"
        "RAJ OS utilizes a Single Cognitive Orchestrator with 5-tier Permission Rings.\n"
        "Local memory is stored in SQLite WAL mode with FTS5 full-text indexing.\n"
        "The system enforces 100% air-gapped sovereign execution for voice and life data.\n",
        encoding="utf-8",
    )

    # 1. Document Ingestion
    indexer = DocumentIndexer(db=test_db)
    index_res = await indexer.index_file(doc_path)

    assert index_res["status"] == "indexed"
    assert index_res["total_chunks"] >= 1

    # 2. Document Search
    retriever = DocumentRetriever(db=test_db)
    search_results = await retriever.search("Single Cognitive Orchestrator", limit=5)

    assert len(search_results) >= 1
    assert any("Single Cognitive Orchestrator" in r.content or "Single Cognitive Orchestrator" in r.title for r in search_results)


# =====================================================================
# Scenario C: Browser Intelligence & Memory Sync
# =====================================================================


@pytest.mark.asyncio
async def test_scenario_c_browser_intelligence_and_sync(test_db: DatabaseManager):
    """Scenario C: Verify browser search ingestion, webpage storage, and memory sync."""
    kg = KnowledgeGraph(test_db)
    lifecycle = MemoryLifecycleManager(test_db)

    # Ingest search findings
    query = "latest AI agent architecture"
    findings = [
        "Multi-agent cognitive orchestrators use DAG plan hierarchies for task decomposition.",
        "Local-first memory models combine episodic SQLite storage with semantic vector search.",
    ]
    urls = ["https://arxiv.org/abs/2308.08155", "https://local-ai.org/architecture"]

    await test_db.store_research_insight(
        insight_id="insight_demo_1",
        query=query,
        sources=urls,
        findings=findings,
        confidence=0.95,
    )

    # Ingest web page visit record
    doc_id = "doc_web_demo_1"
    await test_db.upsert_indexed_document(
        doc_id=doc_id,
        file_path="https://local-ai.org/architecture",
        file_name="local-ai-architecture",
        file_type="WEB_PAGE",
        file_size_bytes=2048,
        file_hash_sha256="hash_web_12345",
        total_chunks=1,
        title="Local AI Architecture Overview",
        summary="Local-first AI architecture overview.",
    )
    await test_db.store_visited_page(
        page_id="bvp_demo_1",
        url="https://local-ai.org/architecture",
        domain="local-ai.org",
        content_hash_sha256="hash_web_12345",
        title="Local AI Architecture Overview",
        summary="Local-first AI architecture overview.",
        document_id=doc_id,
    )

    # Sync to Knowledge Graph and Permanent Memory
    c1 = await kg.add_concept(name="Agent Architecture", summary="Multi-agent cognitive orchestrators", category="ai_ml")
    c2 = await kg.add_concept(name="Memory Hierarchy", summary="Episodic SQLite and semantic vector store", category="system_design")
    await kg.link_concepts("Agent Architecture", "Memory Hierarchy", RelationshipType.RELATED_TO)

    await lifecycle.create_memory(
        content=f"Web Research on '{query}': {findings[0]}",
        category=MemoryCategory.KNOWLEDGE,
        storage_type=StorageType.PERMANENT,
    )

    # Verify storage
    insights = await test_db.list_research_insights(limit=5)
    assert len(insights) >= 1
    assert insights[0]["query"] == query

    graph_nodes = await kg.list_all_concepts()
    assert len(graph_nodes) >= 2


# =====================================================================
# Scenario D: Life Intelligence (Morning, Tasks, Habits, Review)
# =====================================================================


@pytest.mark.asyncio
async def test_scenario_d_life_intelligence(test_db: DatabaseManager):
    """Scenario D: Verify executive morning briefing, task prioritizer, habits, and review."""
    bootstrapper = LifeBootstrapper(test_db)
    await bootstrapper.ensure_daily_context("2026-08-20")

    # Seed life entities
    await test_db.create_life_task(
        task_id="lt_demo_1",
        title="Implement Core Voice Recognition Engine",
        description="Local whisper.cpp Metal acceleration.",
        category="CAREER",
        priority=4,
        estimated_minutes=90,
    )
    await test_db.create_habit(
        habit_id="hab_demo_1",
        title="Morning Architecture Deep Work",
        description="90-minute uninterrupted focus window.",
        target_time_of_day="MORNING",
        frequency="DAILY",
    )
    await test_db.log_habit_completion("hab_demo_1", "2026-08-19")
    await test_db.create_decision(
        decision_id="dec_demo_1",
        title="Use Local whisper.cpp instead of Cloud STT API",
        context="Privacy and zero-latency voice interaction requirements.",
        chosen_option="Local whisper.cpp",
        confidence=0.95,
        impact_level="HIGH",
    )

    service = LifeCLIService(db=test_db)

    # 1. Morning Briefing
    briefing = await service.get_morning_briefing("2026-08-20")
    assert briefing is not None
    assert briefing.energy_score >= 70.0
    assert len(briefing.top_tasks) >= 1
    assert len(briefing.habits_due) >= 1

    # 2. Prioritized Tasks View
    tasks_view = await service.get_tasks_view("2026-08-20")
    assert len(tasks_view["scored_tasks"]) >= 1
    top_scored = tasks_view["scored_tasks"][0]
    assert top_scored.task.title == "Implement Core Voice Recognition Engine"
    assert top_scored.composite_score > 50.0
    assert len(tasks_view["scheduled_slots"]) >= 1

    # 3. Habits Dashboard View
    habits_view = await service.get_habits_view("2026-08-20")
    assert len(habits_view["habits"]) >= 1
    assert len(habits_view["streak_reports"]) >= 1
    sr = habits_view["streak_reports"][0]
    assert sr.habit_title == "Morning Architecture Deep Work"

    # 4. Retrospective Review View
    retro_view = await service.get_retrospective_view(horizon=RetrospectiveHorizon.WEEKLY)
    assert retro_view["report"] is not None
    assert retro_view["report"].decisions_count >= 1


# =====================================================================
# Scenario E: Sovereign Local Voice Interface (Mic, STT, TTS)
# =====================================================================


@pytest.mark.asyncio
async def test_scenario_e_voice_interface(tmp_path: Path):
    """Scenario E: Verify Microphone, SpeechRecognizer (STT), SpeechSynthesizer (TTS), and VoiceEngine."""
    mic = MicrophoneRecorder()
    stt = SpeechRecognizer()
    tts = SpeechSynthesizer()
    engine = VoiceEngine(recorder=mic, stt=stt, tts=tts)

    # 1. Subsystems Diagnostic
    status = engine.test_subsystems()
    assert status.mic_available is True
    assert status.stt_loaded is True
    assert status.tts_available is True
    assert status.system_ready is True

    # 2. Record & Transcribe
    wav_path = await mic.record_to_wav(duration_seconds=0.1, output_path=tmp_path / "voice_demo.wav")
    assert wav_path.exists()

    transcription = await stt.transcribe(wav_path)
    assert transcription is not None
    assert isinstance(transcription.text, str)

    # 3. Speech Synthesis
    tts_result = await tts.speak("RAJ OS capability validation test passed.", wait=True)
    assert tts_result.success is True
    assert "RAJ OS" in tts_result.text
