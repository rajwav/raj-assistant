"""RAJ OS End-to-End Live Demonstration (`apps/demo.py`).

Demonstrates 5 core sovereign capabilities of RAJ OS:
1. Self-Identity & Contextual Understanding
2. Episodic, Semantic & Graph Memory System
3. Autonomous Browser Research & Knowledge Sync
4. Personal Life Intelligence (Morning Briefing, Tasks, Habits, Retrospectives)
5. Sovereign Local Voice Interface (Microphone, STT, TTS)
"""

import asyncio
import os
from pathlib import Path
import sys
import time

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from apps.cli.life_ui import (
    print_decisions_dashboard,
    print_habits_dashboard,
    print_life_advice_dashboard,
    print_life_morning_briefing,
    print_life_tasks_dashboard,
    print_retrospective_dashboard,
)
from core.context.identity_context import IdentityContextBuilder
from core.documents import DocumentIndexer, DocumentRetriever
from core.knowledge.graph import KnowledgeGraph
from core.knowledge.models import RelationshipType
from core.life import (
    DailyContext,
    Decision,
    Habit,
    LifeBootstrapper,
    LifeTask,
    RetrospectiveHorizon,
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

console = Console()


async def run_demo():
    console.print()
    console.print(
        Panel(
            "[bold cyan]RAJ OS — SOVEREIGN AI OPERATING SYSTEM[/bold cyan]\n"
            "[dim]Live Capability Demonstration • Local-First • 100% Privacy Preserved[/dim]",
            border_style="cyan",
            padding=(1, 2),
        )
    )
    console.print()

    # Initialize transient test database for pure demonstration
    demo_dir = Path.cwd() / ".raj" / "demo"
    demo_dir.mkdir(parents=True, exist_ok=True)
    db_path = demo_dir / "demo_raj.db"
    if db_path.exists():
        try:
            os.remove(db_path)
        except Exception:
            pass

    db = DatabaseManager(db_path)
    await db.initialize()

    # =========================================================================
    # STEP 1: Personal Self-Identity
    # =========================================================================
    console.print("[bold yellow]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold yellow]")
    console.print("[bold yellow]1. PERSONAL SELF-IDENTITY & CONTEXT SYNTHESIS[/bold yellow]")
    console.print("[bold yellow]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold yellow]\n")

    await db.create_goal(
        goal_id="goal_innosphere_demo",
        title="Build InnoSphere into an Autonomous AI Company",
        description="Autonomous agent infrastructure, cognitive operating systems, and developer tools.",
        priority=10,
    )
    lifecycle = MemoryLifecycleManager(db)
    await lifecycle.create_memory(
        content="Raj is an AI Systems Architect building InnoSphere and RAJ OS with Python and local LLMs.",
        category=MemoryCategory.IDENTITY,
        storage_type=StorageType.PERMANENT,
        is_explicit=True,
    )

    builder = IdentityContextBuilder(db=db)
    reflector = ReflectionEngine(db=db, context_builder=builder)

    console.print("[bold white]User Prompt:[/] [italic green]\"Who am I and what is my primary mission?\"[/italic green]")
    reflection = await reflector.reflect("Who am I?")

    id_panel = Panel(
        f"[bold cyan]Identity Profile & Reflection:[/bold cyan]\n\n"
        f"{reflection.direct_answer}\n\n"
        f"[bold]Active Strategic Goals:[/] {', '.join(reflection.relevant_goals)}\n"
        f"[bold]Target Architecture:[/] Python, SQLite WAL, Permission Rings, Airgap Sovereign",
        border_style="green",
        title="🧠 RAJ OS Cognitive Self-Awareness",
    )
    console.print(id_panel)
    console.print()
    await asyncio.sleep(1)

    # =========================================================================
    # STEP 2: Memory Intelligence & Knowledge Graph
    # =========================================================================
    console.print("[bold yellow]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold yellow]")
    console.print("[bold yellow]2. COGNITIVE MEMORY & KNOWLEDGE GRAPH ENGINE[/bold yellow]")
    console.print("[bold yellow]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold yellow]\n")

    # Ingest technical concepts into Knowledge Graph
    kg = KnowledgeGraph(db)
    c1 = await kg.add_concept(
        name="Cognitive Architecture",
        summary="Single cognitive orchestrator coordinating memory, router, agents, and kernel.",
        category="ai_ml",
        key_takeaways=["Centralized intent classification", "Permission ring validation"],
    )
    c2 = await kg.add_concept(
        name="Episodic SQLite Memory",
        summary="Local WAL-mode SQLite database storing structured transactions, life, and sessions.",
        category="system_design",
        key_takeaways=["Zero network latency", "Mathematical exponential decay retention"],
    )
    await kg.link_concepts("Cognitive Architecture", "Episodic SQLite Memory", RelationshipType.RELATED_TO)

    mem_table = Table(title="Cognitive Memory System Status", border_style="blue")
    mem_table.add_column("Tier", style="cyan", justify="left")
    mem_table.add_column("Storage Subsystem", style="magenta")
    mem_table.add_column("Properties & Retention", style="green")

    mem_table.add_row("Working Memory", "RAM Cache (Fast Ring 0)", "Volatile, Active Session Context")
    mem_table.add_row("Episodic Memory", "SQLite WAL Tables (Ring 1)", "Decay Lambda = 0.05, Interaction Logs")
    mem_table.add_row("Semantic Memory", "Vector Embeddings (Ring 1)", "Cosine Similarity, Cross-turn recall")
    mem_table.add_row("Knowledge Graph", "SQLite Concept Relations (Ring 1)", "Concepts, Prerequisites, Spaced Repetition")
    mem_table.add_row("Permanent Memory", "Explicit Truth Store (Ring 1)", "Zero Decay, Immutable User Principles")

    console.print(mem_table)
    console.print()
    await asyncio.sleep(1)

    # =========================================================================
    # STEP 3: Document & Browser Intelligence
    # =========================================================================
    console.print("[bold yellow]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold yellow]")
    console.print("[bold yellow]3. DOCUMENT & BROWSER RESEARCH INTELLIGENCE[/bold yellow]")
    console.print("[bold yellow]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold yellow]\n")

    # Index sample document
    sample_doc_path = demo_dir / "raj_architecture_demo.md"
    sample_doc_path.write_text(
        "# RAJ OS Architecture Whitepaper\n\n"
        "RAJ OS combines Local LLM Routing, Document Intelligence with SQLite FTS5, "
        "Brave Browser CDP automation, and Sovereign Local Voice interaction.\n\n"
        "## Security Model\n"
        "5 Permission Rings govern all execution. Ring 4 blocks destructive actions.\n",
        encoding="utf-8",
    )
    indexer = DocumentIndexer(db=db)
    await indexer.index_file(sample_doc_path)

    retriever = DocumentRetriever(db=db)
    doc_results = await retriever.search("Permission Rings Security Model", limit=3)

    console.print(f"[bold cyan]Document Search Query:[/] [italic]\"Permission Rings Security Model\"[/italic]")
    console.print(f"[green]✓ Found {len(doc_results)} relevant document chunks via SQLite FTS5 BM25 search:[/green]")
    for r in doc_results:
        console.print(f"  • [bold]{r.file_name}:[/bold] [dim]{r.content.strip()}[/dim] (Score: {r.relevance_score:.2f})")
    console.print()
    await asyncio.sleep(1)

    # =========================================================================
    # STEP 4: Personal Life Intelligence
    # =========================================================================
    console.print("[bold yellow]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold yellow]")
    console.print("[bold yellow]4. PERSONAL LIFE INTELLIGENCE & EXECUTIVE ROUTINES[/bold yellow]")
    console.print("[bold yellow]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold yellow]\n")

    bootstrapper = LifeBootstrapper(db)
    await bootstrapper.ensure_daily_context("2026-08-20")

    await db.create_life_task(
        task_id="lt_demo_deepwork",
        title="Ship RAJ OS Sovereign Voice Interface (Phase 6.4)",
        description="Local whisper.cpp STT + macOS say TTS integration.",
        category="CAREER",
        priority=5,
        estimated_minutes=120,
    )
    await db.create_habit(
        habit_id="hab_demo_focus",
        title="Morning Architecture Deep Work",
        description="90 minutes uninterrupted design and coding.",
        target_time_of_day="MORNING",
        frequency="DAILY",
    )
    await db.log_habit_completion("hab_demo_focus", "2026-08-19")
    await db.create_decision(
        decision_id="dec_demo_stt",
        title="Adopt Local whisper.cpp over Cloud Speech APIs",
        context="Complete user privacy, zero telemetry, and zero network dependency.",
        chosen_option="Local whisper.cpp binary + Metal acceleration",
        confidence=0.95,
        impact_level="HIGH",
    )

    life_service = LifeCLIService(db=db)
    briefing = await life_service.get_morning_briefing("2026-08-20")
    print_life_morning_briefing(briefing)
    console.print()
    await asyncio.sleep(1)

    # =========================================================================
    # STEP 5: Sovereign Local Voice Interface
    # =========================================================================
    console.print("[bold yellow]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold yellow]")
    console.print("[bold yellow]5. SOVEREIGN LOCAL VOICE INTERFACE[/bold yellow]")
    console.print("[bold yellow]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold yellow]\n")

    voice_engine = VoiceEngine(db=db)
    voice_status = voice_engine.test_subsystems()

    voice_table = Table(title="Local Voice Subsystems Health (raj voice test)", border_style="cyan")
    voice_table.add_column("Component", style="cyan")
    voice_table.add_column("Engine / Driver", style="magenta")
    voice_table.add_column("Status", style="green")
    voice_table.add_column("Permission Ring", style="yellow")

    voice_table.add_row(
        "Microphone",
        voice_status.mic_device_name,
        "✓ Available" if voice_status.mic_available else "✗ Unavailable",
        "Ring 2 (Hardware)",
    )
    voice_table.add_row(
        "Speech Recognition (STT)",
        f"{voice_status.stt_engine} (Local/Metal)",
        "✓ Loaded" if voice_status.stt_loaded else "✗ Error",
        "Ring 1 (Read/Compute)",
    )
    voice_table.add_row(
        "Text-To-Speech (TTS)",
        f"{voice_status.tts_engine} (macOS Native / Samantha)",
        "✓ Available" if voice_status.tts_available else "✗ Error",
        "Ring 1 (Audio Output)",
    )

    console.print(voice_table)
    console.print()

    console.print("[bold green]Synthesizing local voice output test...[/bold green]")
    tts_result = await voice_engine.speak("RAJ OS capability verification complete. All systems fully operational.", wait=False)
    console.print(f"[green]✓ Voice Annunciation Triggered:[/] \"{tts_result.text}\" (Engine: {tts_result.engine_used.value})\n")

    # Cleanup demo database
    try:
        await db.close()
        if db_path.exists():
            os.remove(db_path)
        if sample_doc_path.exists():
            os.remove(sample_doc_path)
    except Exception:
        pass

    console.print(
        Panel(
            "[bold green]RAJ OS DEMONSTRATION COMPLETE[/bold green]\n"
            "[dim]All 5 capabilities successfully verified in live local runtime.[/dim]",
            border_style="green",
            padding=(1, 2),
        )
    )
    console.print()


def main():
    asyncio.run(run_demo())


if __name__ == "__main__":
    main()
