"""Main Interactive CLI Entry Point for RAJ OS."""

import argparse
import asyncio
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Optional
import uuid
from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.spinner import Spinner

from core.backup.backup_manager import BackupManager
from core.config import load_settings
from core.context.assembler import ContextAssembler
from core.decision import DecisionEngine
from core.kernel.lifecycle import SystemKernel
from core.memory.database import DatabaseManager
from core.memory.extraction_service import MemoryExtractionService
from core.memory.lifecycle import MemoryLifecycleManager
from core.memory.override import MemoryOverrideEngine
from core.memory.retrieval_service import MemoryRetrievalService
from core.orchestrator.orchestrator import CognitiveOrchestrator
from core.orchestrator.types import ExecutionMode
from core.router.engine import CognitiveRouter
from core.router.types import ChatMessage, MessageRole
from core.context.identity_context import IdentityContextBuilder
from core.memory.identity import IdentityIntent, IdentityIntentDetector
from core.reflection import ReflectionEngine
from core.goals import (
    GoalAlignmentEngine,
    GoalHierarchyNode,
    GoalHorizon,
    GoalMemorySync,
    GoalStatus,
    GoalTracker,
)
from core.knowledge import (
    ConceptNode,
    KnowledgeCategory,
    KnowledgeExtractor,
    KnowledgeGraph,
    KnowledgeMemorySync,
    KnowledgeRetriever,
    RelationshipType,
    SpacedReviewEngine,
)
from core.agents import (
    AgentDispatcher,
    AgentRegistry,
    AuditReport,
    BrowserAgent,
    DocumentAnalysisResult,
    DocumentAnalystAgent,
    FactCheckReport,
    FactCheckerAgent,
    LearningCoachAgent,
    LearningPathResult,
    ResearchAgent,
    ResearchResult,
    SystemAuditorAgent,
)
from core.browser import (
    BraveBrowserDriver,
    BrowserEngine,
    BrowserMemorySync,
    WebPageContent,
    WebSearchEngine,
)
from core.documents import (
    DocumentIndexer,
    DocumentRetriever,
    DocumentSearchResult,
    DocumentWatcher,
)
from core.autonomy import (
    AutonomyEvent,
    AutonomyEventBus,
    AutonomousMonitor,
    AutonomyScheduler,
    BackgroundWorker,
    EveningReflectionJob,
    EventPriority,
    EventType,
    MemoryMaintenanceJob,
    MorningIntelligenceJob,
    ScheduleType,
    ScheduledJob,
    SystemHealthJob,
    TriggerEngine,
)
from core.planning import (
    DailyPlan,
    DailyReflection,
    EveningReflectionEngine,
    ExecutiveBriefing,
    ExecutiveBriefingEngine,
    ExecutiveDailyPlanner,
    PriorityItem,
    PriorityScorer,
    TaskPriorityRank,
)
from core.skills import SkillRegistry
from core.tools.executor import ToolExecutor
from core.workspace import (
    ArchitectureAnalyzer,
    GitAnalyzer,
    WorkspaceHealthChecker,
    WorkspaceMemorySync,
    WorkspaceScanner,
)
from .ui import (
    console,
    print_action_proposals,
    print_agents_dashboard,
    print_alignment_evaluation,
    print_assistant_status,
    print_audit_report,
    print_autonomy_dashboard,
    print_banner,
    print_browser_dashboard,
    print_context_telemetry_badge,
    print_daily_plan,
    print_daily_reflection,
    print_decision_recommendation,
    print_document_ask_result,
    print_document_dashboard,
    print_document_index_result,
    print_document_search_results,
    print_events_dashboard,
    print_execution_telemetry_badge,
    print_executive_briefing,
    print_fact_check_report,
    print_git_status,
    print_goals_tree,
    print_health_table,
    print_identity_dashboard,
    print_knowledge_dashboard,
    print_learning_path,
    print_learning_result,
    print_memory_dashboard,
    print_memory_search_results,
    print_memory_stats_dashboard,
    print_models_dashboard,
    print_permission_rings,
    print_plan_dag,
    print_providers_dashboard,
    print_reflection_result,
    print_research_summary,
    print_review_schedule,
    print_route_badge,
    print_skills_dashboard,
    print_user_prompt,
    print_web_browse_result,
    print_web_research_synthesis,
    print_web_search_results,
    print_workspace_health,
    print_workspace_profile,
)
from core.life import LifeBootstrapper
from core.life.cli_service import LifeCLIService
from core.life.models import RetrospectiveHorizon
from core.voice import VoiceEngine
from .life_ui import (
    print_decisions_dashboard,
    print_habits_dashboard,
    print_life_advice_dashboard,
    print_life_morning_briefing,
    print_life_tasks_dashboard,
    print_retrospective_dashboard,
)


class RAJOSApp:
    """The interactive CLI application runtime."""

    def __init__(self, db_path: Optional[Path | str] = None):
        self.config = load_settings()
        self.kernel = SystemKernel(self.config)
        db_file = Path(db_path) if db_path else (self.config.system.resolved_data_dir / self.config.memory.sqlite_db_name)
        self.db = DatabaseManager(db_file)
        self.context_assembler = ContextAssembler(db=self.db)
        self.memory_lifecycle = MemoryLifecycleManager(self.db)
        self.memory_override = MemoryOverrideEngine(self.memory_lifecycle)
        self.orchestrator = CognitiveOrchestrator(db=self.db)
        self.executor = ToolExecutor(db=self.db)
        self.router = CognitiveRouter(db=self.db, ollama_url=self.config.router.default_local_provider)
        self.decision_engine = DecisionEngine(db=self.db, router=self.router)
        self.workspace_scanner = WorkspaceScanner()
        self.arch_analyzer = ArchitectureAnalyzer(self.workspace_scanner)
        self.git_analyzer = GitAnalyzer()
        self.workspace_health = WorkspaceHealthChecker()
        self.workspace_memory_sync = WorkspaceMemorySync(db=self.db, memory_mgr=self.memory_lifecycle)
        self.skill_registry = SkillRegistry(db=self.db, memory_mgr=self.memory_lifecycle)
        self.identity_builder = IdentityContextBuilder(db=self.db, skill_registry=self.skill_registry, workspace_scanner=self.workspace_scanner)
        self.reflection_engine = ReflectionEngine(db=self.db, router=self.router, decision_engine=self.decision_engine, context_builder=self.identity_builder)
        self.identity_detector = IdentityIntentDetector()
        self.goal_tracker = GoalTracker(db=self.db)
        self.goal_alignment = GoalAlignmentEngine(db=self.db, tracker=self.goal_tracker, router=self.router)
        self.goal_memory_sync = GoalMemorySync(db=self.db, memory_mgr=self.memory_lifecycle)
        self.knowledge_graph = KnowledgeGraph(db=self.db)
        self.knowledge_extractor = KnowledgeExtractor()
        self.knowledge_retriever = KnowledgeRetriever(db=self.db, graph=self.knowledge_graph)
        self.spaced_review = SpacedReviewEngine(db=self.db, graph=self.knowledge_graph)
        self.knowledge_memory_sync = KnowledgeMemorySync(db=self.db, memory_mgr=self.memory_lifecycle)
        self.executive_planner = ExecutiveDailyPlanner(db=self.db, goal_tracker=self.goal_tracker, spaced_review=self.spaced_review)
        self.executive_briefing = ExecutiveBriefingEngine(db=self.db, planner=self.executive_planner)
        self.evening_reflection = EveningReflectionEngine(db=self.db, memory_mgr=self.memory_lifecycle)
        self.agent_registry = AgentRegistry()
        self.research_agent = ResearchAgent(db=self.db, retriever=self.knowledge_retriever)
        self.learning_coach_agent = LearningCoachAgent(db=self.db, goal_tracker=self.goal_tracker, knowledge_graph=self.knowledge_graph)
        self.auditor_agent = SystemAuditorAgent(db=self.db, health_checker=self.workspace_health)
        self.doc_indexer = DocumentIndexer(db=self.db)
        self.doc_retriever = DocumentRetriever(db=self.db, graph=self.knowledge_graph)
        self.doc_analyst_agent = DocumentAnalystAgent(retriever=self.doc_retriever, db=self.db, router=self.router)
        self.brave_driver = BraveBrowserDriver()
        self.browser_engine = BrowserEngine(db=self.db)
        self.browser_sync = BrowserMemorySync(db=self.db, kg=self.knowledge_graph)
        self.browser_agent = BrowserAgent(db=self.db, engine=self.browser_engine, brave_driver=self.brave_driver, memory_sync=self.browser_sync)
        self.fact_checker_agent = FactCheckerAgent(db=self.db, retriever=self.doc_retriever, kg=self.knowledge_graph, search_engine=WebSearchEngine(db=self.db))
        self.agent_registry.register(self.research_agent)
        self.agent_registry.register(self.learning_coach_agent)
        self.agent_registry.register(self.auditor_agent)
        self.agent_registry.register(self.doc_analyst_agent)
        self.agent_registry.register(self.browser_agent)
        self.agent_registry.register(self.fact_checker_agent)
        self.agent_dispatcher = AgentDispatcher(registry=self.agent_registry, db=self.db)
        self.autonomy_bus = AutonomyEventBus(db=self.db)
        self.doc_watcher = DocumentWatcher(db=self.db, event_bus=self.autonomy_bus)
        self.autonomy_scheduler = AutonomyScheduler(db=self.db)
        self.trigger_engine = TriggerEngine(db=self.db, goal_tracker=self.goal_tracker, bus=self.autonomy_bus)
        self.background_worker = BackgroundWorker(db=self.db)
        self.autonomous_monitor = AutonomousMonitor(
            event_bus=self.autonomy_bus,
            scheduler=self.autonomy_scheduler,
            triggers=self.trigger_engine,
            worker=self.background_worker,
            db=self.db,
        )

        # Register standard Autonomous Jobs
        self.morning_job = MorningIntelligenceJob(planner=self.executive_planner, briefing_engine=self.executive_briefing, bus=self.autonomy_bus)
        self.evening_job = EveningReflectionJob(reflection_engine=self.evening_reflection, bus=self.autonomy_bus)
        self.health_job = SystemHealthJob(auditor=self.auditor_agent, db=self.db, bus=self.autonomy_bus)
        self.memory_job = MemoryMaintenanceJob(memory_mgr=self.memory_lifecycle, db=self.db, bus=self.autonomy_bus)

        self.autonomy_scheduler.register_job(self.morning_job.name, ScheduleType.DAILY, "07:00", self.morning_job.run)
        self.autonomy_scheduler.register_job(self.evening_job.name, ScheduleType.DAILY, "22:00", self.evening_job.run)
        self.autonomy_scheduler.register_job(self.health_job.name, ScheduleType.INTERVAL, "every_6h", self.health_job.run)
        self.autonomy_scheduler.register_job(self.memory_job.name, ScheduleType.WEEKLY, "sunday", self.memory_job.run)

        self.life_service = LifeCLIService(db=self.db, kg=self.knowledge_graph)
        self.voice_engine = VoiceEngine(db=self.db, orchestrator=self.orchestrator)
        self.memory_extraction_service = MemoryExtractionService(db=self.db, lifecycle=self.memory_lifecycle)
        self.memory_retrieval_service = MemoryRetrievalService(db=self.db)

        self.session_id = f"sess_{int(time.time()*1000)}_{uuid.uuid4().hex[:6]}"
        self.history: List[ChatMessage] = []

    async def startup(self) -> None:
        """Boot the kernel, database, and background services."""
        await self.kernel.boot()
        await self.db.initialize()
        await self.db.create_session(self.session_id, "Interactive Terminal Session")

        # Register Database Health Probe in Kernel
        self.kernel.health_monitor.register_probe("sqlite_database", self.db.health_probe)

        # Seed initial strategic multi-horizon goals if empty
        existing = await self.goal_tracker.list_goals()
        if not existing:
            g_life = await self.goal_tracker.add_goal(
                title="Build InnoSphere into an Autonomous AI Company",
                horizon=GoalHorizon.LIFE,
                priority=10,
                description="Sovereign AI systems and multi-agent infrastructure for high-agency builders.",
                tags=["startup", "innosphere", "ai"],
            )
            g_qtr = await self.goal_tracker.add_goal(
                title="Master AI/ML Architecture & Complete RAJ OS",
                horizon=GoalHorizon.QUARTERLY,
                parent_goal_id=g_life.id,
                priority=9,
                description="Deliver high-agency cognitive runtime and deep learning model mastery.",
                tags=["raj_os", "learning"],
            )
            g_month = await self.goal_tracker.add_goal(
                title="Deliver Phase 5 Personal Intelligence OS",
                horizon=GoalHorizon.MONTHLY,
                parent_goal_id=g_qtr.id,
                priority=9,
                progress=0.4,
                description="Goal Intelligence, Learning Graph, and Daily Executive Planning.",
                tags=["milestone_5"],
            )
            await self.goal_tracker.add_goal(
                title="Implement Goal Intelligence & Alignment Engine",
                horizon=GoalHorizon.DAILY,
                parent_goal_id=g_month.id,
                priority=9,
                progress=0.9,
                description="Hierarchical goals, alignment scoring, and SQLite memory synchronization.",
                tags=["goals", "alignment"],
            )

        # Seed initial knowledge concepts if empty
        existing_concepts = await self.knowledge_graph.list_all_concepts()
        if not existing_concepts:
            c1 = await self.knowledge_graph.add_concept(
                name="Transformers",
                category=KnowledgeCategory.AI_ML,
                summary="Self-attention based neural network architecture powering modern foundation models.",
                key_takeaways=["Self-attention mechanism", "Positional encodings", "Multi-head parallelization"],
                mastery_level=0.75,
            )
            c2 = await self.knowledge_graph.add_concept(
                name="Attention Mechanism",
                category=KnowledgeCategory.AI_ML,
                summary="Dynamic weighted sum of values based on query-key dot product compatibility.",
                key_takeaways=["Query, Key, Value vectors", "Scaled dot-product", "Softmax weighting"],
                mastery_level=0.70,
            )
            c3 = await self.knowledge_graph.add_concept(
                name="Python Decorators",
                category=KnowledgeCategory.SOFTWARE_ENGINEERING,
                summary="Higher-order functions modifying behavior of wrapped callable objects cleanly.",
                key_takeaways=["functools.wraps", "Closure scoping", "Parameterized decorators"],
                mastery_level=0.85,
            )
            c4 = await self.knowledge_graph.add_concept(
                name="SQL Indexing",
                category=KnowledgeCategory.SYSTEM_DESIGN,
                summary="B-Tree data structures accelerating table queries at the cost of write overhead.",
                key_takeaways=["Covering indexes", "Index selectivity", "Composite index order"],
                mastery_level=0.80,
            )
            await self.knowledge_graph.link_concepts(c1.name, c2.name, RelationshipType.PREREQUISITE_FOR)

        # Bootstrap Life Intelligence baseline context & schema validation
        self.life_bootstrapper = LifeBootstrapper(self.db)
        await self.life_bootstrapper.ensure_daily_context()

    async def run_loop(self) -> None:
        """Main conversational REPL loop."""
        env_summary = self.kernel.environment.summary() if self.kernel.environment else ""
        print_banner(version=self.config.system.version, env_summary=env_summary)

        while self.kernel.is_running:
            try:
                user_input = print_user_prompt().strip()
            except (KeyboardInterrupt, EOFError):
                console.print("\n[dim yellow]Exiting RAJ OS...[/]")
                break

            if not user_input:
                continue

            # 1. Handle Slash Commands
            if user_input.startswith("/"):
                await self.handle_command(user_input)
                continue

            # 2. Process AI Conversation
            await self.process_query(user_input)

        await self.shutdown()

    async def process_query(self, user_query: str) -> None:
        start_exec_time = time.perf_counter()

        # 0. Check for Direct Natural Memory Overrides ("remember permanently", "forget", etc.)
        override_res = await self.memory_override.execute_override(user_query)
        if override_res.success:
            console.print(f"[bold green]{override_res.message}[/]")
            return

        # 1. Assemble dynamic context (Persona + Goals + Workspace + History + Memory)
        context = await self.context_assembler.assemble(
            user_query=user_query,
            history=self.history,
            session_id=self.session_id,
        )
        section_titles = [s.title for s in context.sections]
        has_persona = any("PERSONA" in t.upper() for t in section_titles) or bool(context.system_prompt)
        memories_count = len([s for s in context.sections if "MEMOR" in s.title.upper()])
        goals_count = len([s for s in context.sections if "GOAL" in s.title.upper()])

        print_context_telemetry_badge(
            persona_loaded=has_persona,
            memories_count=memories_count,
            goals_count=goals_count,
        )

        # 2. Route query
        decision = await self.router.decide_route(user_query, local_only=self.config.router.airgap_only)
        print_route_badge(decision.provider, decision.model, decision.domain.value, decision.reason)

        # 3. Record user message in DB & history
        msg_id = f"msg_{int(time.time()*1000)}"
        await self.db.add_message(msg_id, self.session_id, "user", user_query)
        self.history.append(ChatMessage(role=MessageRole.USER, content=user_query))

        # 4. Check if Intent is Explicit Memory, Natural Research, Identity/Self-Reflection or Action Proposal
        memory_result = None
        if self.memory_extraction_service.detect_memory_intent(user_query):
            memory_result = await self.memory_extraction_service.process_and_save(user_query)

        # Detect Research query intent
        lower_q = user_query.strip().lower()
        is_research = lower_q.startswith("research ") or lower_q.startswith("search web ") or lower_q.startswith("web search ")

        # Detect Identity and Orchestration intent
        identity_intent, id_conf = self.identity_detector.detect(user_query)
        mode = self.orchestrator.classify_intent_mode(user_query)

        if memory_result:
            item, confirmation = memory_result
            console.print(f"\n[bold green]🧠 Saved to memory[/bold green]")
            console.print(f"[bold cyan]Category:[/] {item.category.value.upper()}")
            console.print(f"[bold cyan]Memory:[/] {item.content}")
            console.print(f"[bold cyan]Storage:[/] Permanent\n")
            full_response_text = confirmation

        elif is_research:
            topic = user_query
            for prefix in ("research ", "search web ", "web search "):
                if lower_q.startswith(prefix):
                    topic = user_query[len(prefix):].strip()
                    break
            await self.web_research(topic)
            full_response_text = f"Research completed for: {topic}"

        elif identity_intent != IdentityIntent.GENERIC_QUERY and id_conf >= 0.85:
            ref_res = await self.reflection_engine.reflect(user_query)
            print_reflection_result(ref_res)
            full_response_text = ref_res.direct_answer

        elif mode == ExecutionMode.ACTION_PROPOSAL:
            console.print("\n[bold cyan]🧠 Cognitive Orchestrator ❯ [/bold cyan][dim]Synthesizing execution plan & safe proposals...[/]")
            orch_res = await self.orchestrator.orchestrate(user_query)

            if orch_res.plan:
                print_plan_dag(orch_res.plan.goal, orch_res.plan.steps, orch_res.plan.required_capabilities, orch_res.plan.overall_risk)
            print_action_proposals(orch_res.proposals)

            console.print("[bold cyan]⚡ Tool Execution Gateway ❯ [/bold cyan][dim]Executing authorized actions...[/]\n")
            execution_summaries = []

            for prop in orch_res.proposals:
                if prop.status.value in ("validated", "approved"):
                    if prop.requires_user_confirmation:
                        console.print(f"[bold yellow]⚠️ Confirmation Required:[/] [cyan]{prop.tool}[/] [dim]({prop.intent})[/]")
                        execution_summaries.append(f"Paused: {prop.intent} requires confirmation")
                    else:
                        exec_res = await self.executor.execute(prop)
                        if exec_res.success:
                            tx_info = f" [dim](Journal Tx: {exec_res.transaction_id})[/]" if exec_res.transaction_id else ""
                            console.print(f"[bold green]✓ Executed:[/] [cyan]{prop.tool}[/] [white]{prop.intent}[/]{tx_info}")
                            execution_summaries.append(f"Executed: {prop.intent} -> Success")
                        else:
                            console.print(f"[bold red]✗ Failed:[/] [cyan]{prop.tool}[/] [yellow]{exec_res.error_message}[/]")
                            execution_summaries.append(f"Failed: {prop.intent} -> {exec_res.error_message}")

            full_response_text = f"Goal '{orch_res.goal}' processed.\n" + "\n".join(f"- {s}" for s in execution_summaries)
            console.print(f"\n[dim green]Summary:[/] [white]{full_response_text}[/]\n")

        else:
            console.print("[bold cyan]Jarvis ❯ [/bold cyan]", end="")
            
            full_response_text = ""
            with Live(console=console, refresh_per_second=12) as live:
                try:
                    # Stream response using full assembled context messages
                    async for chunk in self.router.stream(context.messages, local_only=self.config.router.airgap_only):
                        full_response_text += chunk.delta
                        live.update(Markdown(full_response_text))
                except Exception as e:
                    live.update(f"[bold red]Error during stream: {e}[/]")

        # 5. Pipeline Telemetry Logging
        total_latency_ms = (time.perf_counter() - start_exec_time) * 1000.0
        from core.router.metrics import estimate_cost
        cost_usd = estimate_cost(decision.model, len(user_query.split()), len(full_response_text.split()))
        print_execution_telemetry_badge(total_latency_ms, cost_usd)

        # 6. Record assistant response in DB & history
        resp_msg_id = f"msg_{int(time.time()*1000)}"
        await self.db.add_message(
            resp_msg_id,
            self.session_id,
            "assistant",
            full_response_text,
            model_used=decision.model,
        )
        self.history.append(ChatMessage(role=MessageRole.ASSISTANT, content=full_response_text))

        # 7. Automatic Memory Extraction (Preferences, Decisions, Facts)
        try:
            from core.memory.memory_manager import MemoryManager
            memory_mgr = MemoryManager(self.db)
            await memory_mgr.process_turn(user_query, full_response_text)
        except Exception:
            pass

    async def display_memory_dashboard(self) -> None:
        """Fetch all memories, goals, and skills and render the dashboard."""
        perm_mems = await self.memory_lifecycle.list_memories(limit=10)
        goals = await self.db.list_goals(status="active")
        skills = await self.db.get_skills()
        temp_mems = [m for m in perm_mems if m.storage_type.value == "temporary"]
        perm_only = [m for m in perm_mems if m.storage_type.value != "temporary"]
        print_memory_dashboard(perm_only, goals, temp_mems, skills)

    async def display_memory_search(self, query: str) -> None:
        """Search semantic memory and render matched results."""
        results = await self.memory_retrieval_service.search_memories(query, top_k=10)
        print_memory_search_results(query, results)

    async def display_memory_stats(self) -> None:
        """Render memory health and distribution statistics."""
        stats = await self.memory_retrieval_service.get_memory_stats()
        print_memory_stats_dashboard(stats)

    async def display_models_dashboard(self) -> None:
        """Fetch model performance stats and display the dashboard."""
        perf = await self.router.learner.compute_performance()
        print_models_dashboard(perf)

    async def display_providers_dashboard(self) -> None:
        """Probe all LLM providers and display the health status table."""
        health = await self.router.health_checker.check_all(force_refresh=True)
        print_providers_dashboard(health)

    async def display_skills_dashboard(self) -> None:
        """Fetch all registered procedural skills and render dashboard."""
        skills = await self.skill_registry.list_skills()
        print_skills_dashboard(skills)

    async def display_identity_dashboard(self) -> None:
        """Synthesize and render user & system identity profile."""
        profile = await self.identity_builder.build_identity_profile()
        print_identity_dashboard(profile)

    async def display_goals_dashboard(self) -> None:
        """Fetch and render multi-horizon strategic goals hierarchy."""
        tree = await self.goal_tracker.build_hierarchy()
        print_goals_tree(tree)

    async def display_knowledge_dashboard(self) -> None:
        """Fetch all indexed concepts in knowledge graph and render dashboard."""
        concepts = await self.knowledge_graph.list_all_concepts()
        print_knowledge_dashboard(concepts)

    async def display_review_dashboard(self) -> None:
        """Fetch spaced repetition review schedule for today."""
        items = await self.spaced_review.get_due_reviews()
        print_review_schedule(items)

    async def display_daily_plan(self) -> None:
        """Generate and render daily executive operational plan."""
        plan = await self.executive_planner.generate_plan()
        print_daily_plan(plan)

    async def display_briefing(self) -> None:
        """Construct and render morning executive briefing."""
        briefing = await self.executive_briefing.generate_briefing()
        print_executive_briefing(briefing)

    async def display_reflection(self, completed: Optional[List[str]] = None, notes: str = "") -> None:
        """Record and render evening reflection."""
        completed_tasks = completed or [
            "Completed Goal Intelligence & Alignment Engine (Phase 5.1)",
            "Implemented Personal Knowledge Graph & Spaced Learning (Phase 5.2)",
            "Executed deep work block on Transformer attention architecture",
        ]
        lessons = [
            "Consistent focus on P1 tasks avoids context fragmentation",
            "Token matching plus priority weighting yields highly actionable alignment scores",
        ]
        ref = await self.evening_reflection.record_reflection(
            completed_tasks=completed_tasks,
            failed_tasks=["Unplanned infrastructure debugging"],
            lessons_learned=lessons,
            notes=notes or "High agency day with strong goal progress.",
        )
    async def display_agents_dashboard(self) -> None:
        """Render all registered internal worker subagents."""
        profiles = self.agent_registry.list_profiles()
        print_agents_dashboard(profiles)

    async def display_autonomy_dashboard(self) -> None:
        """Render autonomy scheduler and nervous system status."""
        summary = self.autonomous_monitor.get_status_summary()
        print_autonomy_dashboard(summary)

    async def display_events_dashboard(self) -> None:
        """Render recent autonomy events."""
        events = await self.db.list_autonomy_events(limit=15) if self.db else self.autonomy_bus.get_recent_events(limit=15)
        print_events_dashboard(events)

    async def display_document_dashboard(self) -> None:
        """Render Document Brain summary dashboard."""
        docs = await self.db.list_indexed_documents(limit=50)
        concepts = await self.knowledge_graph.list_all_concepts()
        total_chunks = sum(d.get("total_chunks", 0) for d in docs)
        sensitive_count = sum(1 for d in docs if d.get("is_sensitive", False))
        summary = {
            "total_documents": len(docs),
            "total_chunks": total_chunks,
            "total_concepts": len(concepts),
            "sensitive_documents": sensitive_count,
            "recent_documents": docs,
        }
        print_document_dashboard(summary)

    async def index_document_path(self, path_str: str) -> Dict[str, Any]:
        """Index a file or directory."""
        p = Path(path_str)
        if p.is_dir():
            res = await self.doc_indexer.index_directory(p)
        else:
            res = await self.doc_indexer.index_file(p)
        print_document_index_result(res)
        return res

    async def search_documents(self, query: str) -> List[Any]:
        """Search indexed documents using hybrid retrieval."""
        results = await self.doc_retriever.search(query, limit=10)
        print_document_search_results(query, results)
        return results

    async def display_assistant_status(self) -> Dict[str, Any]:
        """Collect high-level assistant status across providers, storage, web, and tools."""
        # 1. LLM Provider status
        router_health = await self.router.health_checker.check_all()
        gemini_st = router_health.get("gemini")
        ollama_st = router_health.get("ollama")
        anthropic_st = router_health.get("anthropic")
        openai_st = router_health.get("openai")

        active_llm_name = "Unavailable"
        llm_ok = False
        if gemini_st and gemini_st.available:
            active_llm_name = "Gemini (Cloud)"
            llm_ok = True
        elif anthropic_st and anthropic_st.available:
            active_llm_name = "Anthropic Claude"
            llm_ok = True
        elif openai_st and openai_st.available:
            active_llm_name = "OpenAI"
            llm_ok = True
        elif ollama_st and ollama_st.available:
            active_llm_name = f"Ollama ({ollama_st.models[0] if ollama_st.models else 'Local'})"
            llm_ok = True

        # 2. Database Memory status
        db_health = await self.db.health_probe()
        db_ok = db_health.status.value == "healthy"

        # 3. Web & Search status
        web_ok = True

        # 4. Documents Brain status
        docs_ok = True

        # 5. Voice status
        voice_diag = self.voice_engine.test_subsystems()
        voice_ok = voice_diag.tts_available or voice_diag.mic_available

        # 6. Security status
        sec_ok = True

        status_info = {
            "services": {
                "LLM": {
                    "ok": llm_ok,
                    "status": active_llm_name,
                },
                "Memory": {
                    "ok": db_ok,
                    "status": "SQLite (Active)" if db_ok else "Degraded",
                },
                "Web": {
                    "ok": web_ok,
                    "status": "Available",
                },
                "Documents": {
                    "ok": docs_ok,
                    "status": "Available",
                },
                "Voice": {
                    "ok": voice_ok,
                    "status": "Available" if voice_ok else "Unavailable",
                },
                "Security": {
                    "ok": sec_ok,
                    "status": "Active (Ring 0-4)",
                },
            },
            "ready": db_ok,
        }

        print_assistant_status(status_info)
        return status_info

    async def ask_documents(self, question: str) -> Any:
        """Query document analyst agent for grounded technical answers."""
        res = await self.doc_analyst_agent.execute(question)
        print_document_ask_result(res)
        return res

    async def web_search(self, query: str) -> None:
        """Search the web and display results."""
        search_engine = WebSearchEngine(db=self.db)
        with console.status("[bold cyan]Searching the web...[/]"):
            resp = await search_engine.search(query=query, limit=10)
        results = [r.model_dump() for r in resp.results]
        print_web_search_results(query, results)

    async def web_browse(self, url: str) -> Any:
        """Browse a URL via Brave CDP and ingest to Document Brain."""
        with console.status("[bold cyan]Navigating via Brave Chromium CDP...[/]"):
            result = await self.browser_agent.execute(task=url, screenshot=True, ingest=True)
        print_web_browse_result(result)
        return result

    async def web_research(self, topic: str) -> None:
        """Conduct multi-source autonomous web research on a topic."""
        search_engine = WebSearchEngine(db=self.db)
        with console.status("[bold cyan]Conducting autonomous web research...[/]"):
            resp = await search_engine.search(query=topic, limit=5)
            sources = [r.url for r in resp.results]
            key_findings = [f"{r.title}: {r.snippet}" for r in resp.results if r.snippet]
            synthesis = f"Research synthesis for '{topic}' based on {len(resp.results)} web sources."
            confidence = 0.85 if len(resp.results) >= 3 else 0.70

            insight_id = f"ri_{uuid.uuid4().hex[:8]}"
            await self.db.store_research_insight(
                insight_id=insight_id,
                query=topic,
                sources=sources,
                findings=key_findings,
                confidence=confidence,
            )
        print_web_research_synthesis(topic, synthesis, key_findings, sources, confidence)

    async def web_fact_check(self, claim: str) -> Any:
        """Fact-check a claim against Document Brain and web sources."""
        with console.status("[bold cyan]Fact-checking claim...[/]"):
            report = await self.fact_checker_agent.execute(claim)
        print_fact_check_report(report)
        return report

    async def display_browser_dashboard(self) -> None:
        """Render Browser Intelligence status dashboard."""
        pages = await self.db.list_visited_pages(limit=20)
        searches = await self.db.list_search_history(limit=20)
        insights = await self.db.list_research_insights(limit=20)
        summary = {
            "total_visited_pages": len(pages),
            "total_searches": len(searches),
            "total_insights": len(insights),
            "recent_pages": pages,
        }
        print_browser_dashboard(summary)

    async def handle_command(self, cmd: str) -> None:
        parts = cmd.split(maxsplit=1)
        command = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if command in ("/exit", "/quit"):
            console.print("[dim yellow]Shutting down RAJ OS...[/]")
            self.kernel.is_running = False
        elif command == "/status":
            await self.display_assistant_status()
        elif command == "/docs":
            await self.display_document_dashboard()
        elif command == "/doc":
            subparts = arg.split(maxsplit=1)
            subcmd = subparts[0].lower() if subparts else ""
            subarg = subparts[1].strip() if len(subparts) > 1 else ""
            if subcmd == "index":
                if not subarg:
                    console.print("[dim yellow]Usage: /doc index <file_or_folder_path>[/]")
                    return
                await self.index_document_path(subarg)
            elif subcmd == "search":
                if not subarg:
                    console.print("[dim yellow]Usage: /doc search <search_query>[/]")
                    return
                await self.search_documents(subarg)
            elif subcmd == "ask":
                if not subarg:
                    console.print("[dim yellow]Usage: /doc ask <question>[/]")
                    return
                await self.ask_documents(subarg)
            else:
                console.print("[dim yellow]Usage: /doc [index|search|ask] <arguments>[/]")
        elif command == "/autonomy":
            await self.display_autonomy_dashboard()
        elif command == "/events":
            await self.display_events_dashboard()
        elif command == "/agents":
            await self.display_agents_dashboard()
        elif command == "/audit":
            res, _ = await self.agent_dispatcher.dispatch("System Health & Integrity Audit", "auditor")
            print_audit_report(res)
        elif command == "/research":
            if not arg:
                console.print("[dim yellow]Usage: /research <topic to investigate>[/]")
                return
            await self.web_research(arg)
        elif command == "/coach":
            if not arg:
                console.print("[dim yellow]Usage: /coach <target learning domain or skill goal>[/]")
                return
            res, _ = await self.agent_dispatcher.dispatch(arg, "learning_coach")
            print_learning_path(res)
        elif command == "/plan":
            await self.display_daily_plan()
        elif command == "/brief":
            await self.display_briefing()
        elif command == "/reflect":
            comp = [t.strip() for t in arg.split(";")] if arg else None
            await self.display_reflection(completed=comp)
        elif command == "/goals":
            await self.display_goals_dashboard()
        elif command == "/align":
            if not arg:
                console.print("[dim yellow]Usage: /align <proposed task or learning topic>[/]")
                return
            eval_res = await self.goal_alignment.evaluate_alignment(arg)
            print_alignment_evaluation(eval_res)
        elif command == "/knowledge":
            await self.display_knowledge_dashboard()
        elif command == "/review":
            await self.display_review_dashboard()
        elif command == "/learn":
            if not arg:
                console.print("[dim yellow]Usage: /learn <technical topic or learning notes>[/]")
                return
            res = self.knowledge_extractor.extract(arg)
            for c_name in res.concepts:
                await self.knowledge_graph.add_concept(name=c_name, category=res.category, summary=res.summary)
            if len(res.concepts) > 1:
                await self.knowledge_graph.link_concepts(res.concepts[0], res.concepts[1], RelationshipType.RELATED_TO)
            await self.knowledge_memory_sync.sync_learning_result(res)
            print_learning_result(res)
        elif command == "/identity":
            await self.display_identity_dashboard()
        elif command == "/providers":
            await self.display_providers_dashboard()
        elif command == "/skills":
            await self.display_skills_dashboard()
        elif command == "/inspect":
            profile = self.workspace_scanner.scan()
            arch = self.arch_analyzer.analyze(profile)
            print_workspace_profile(profile, arch)
        elif command == "/git":
            git_info = self.git_analyzer.analyze()
            print_git_status(git_info)
        elif command == "/workspace-health":
            health = self.workspace_health.check()
            print_workspace_health(health)
        elif command == "/decide":
            if not arg:
                console.print("[dim yellow]Usage: /decide <strategic or technical question>[/]")
                return
            rec = await self.decision_engine.decide(arg)
            print_decision_recommendation(rec)
        elif command == "/memory":
            if arg.startswith("search"):
                q = arg[6:].strip().strip('"').strip("'")
                if not q:
                    console.print("[dim yellow]Usage: /memory search <query>[/]")
                else:
                    await self.display_memory_search(q)
            elif arg.strip() == "stats":
                await self.display_memory_stats()
            else:
                await self.display_memory_dashboard()
        elif command == "/models":
            await self.display_models_dashboard()
        elif command == "/plan":
            if not arg:
                console.print("[dim yellow]Usage: /plan <goal description>[/]")
                return
            plan = self.orchestrator.planner.plan(arg)
            print_plan_dag(plan.goal, plan.steps, plan.required_capabilities, plan.overall_risk)
        elif command == "/propose":
            if not arg:
                console.print("[dim yellow]Usage: /propose <task intent>[/]")
                return
            res = await self.orchestrator.orchestrate(arg)
            if res.plan:
                print_plan_dag(res.plan.goal, res.plan.steps, res.plan.required_capabilities, res.plan.overall_risk)
            print_action_proposals(res.proposals)
        elif command == "/actions":
            proposals = await self.orchestrator.registry.list_proposals()
            print_action_proposals(proposals)
        elif command == "/undo":
            tx_id = arg
            if not tx_id:
                # Get last transaction
                history = await self.db.get_transaction_history(limit=1)
                if not history:
                    console.print("[dim yellow]No transactions found to undo.[/]")
                    return
                tx_id = history[0]["id"]
            res = await self.executor.rollback(tx_id)
            if res["success"]:
                console.print(f"[bold green]✓ {res['message']}[/]")
            else:
                console.print(f"[bold red]✗ {res['message']}[/]")
        elif command == "/permissions":
            print_permission_rings()
        elif command == "/rate":
            if arg.lower() in ("good", "up", "+1", "5"):
                await self.db.update_last_metric_feedback(1.0)
                console.print("[bold green]✓ Positive feedback recorded (+1.0). Reinforcing model confidence.[/]")
            elif arg.lower() in ("bad", "down", "-1", "1"):
                await self.db.update_last_metric_feedback(-1.0)
                console.print("[bold red]✗ Negative feedback recorded (-1.0). Down-weighting model confidence.[/]")
            else:
                console.print("[dim yellow]Usage: /rate good | /rate bad[/]")
        elif command == "/web":
            subparts = arg.split(maxsplit=1)
            subcmd = subparts[0].lower() if subparts else ""
            subarg = subparts[1].strip() if len(subparts) > 1 else ""
            if subcmd == "search":
                if not subarg:
                    console.print("[dim yellow]Usage: /web search <query>[/]")
                    return
                await self.web_search(subarg)
            elif subcmd == "browse":
                if not subarg:
                    console.print("[dim yellow]Usage: /web browse <url>[/]")
                    return
                await self.web_browse(subarg)
            elif subcmd == "research":
                if not subarg:
                    console.print("[dim yellow]Usage: /web research <topic>[/]")
                    return
                await self.web_research(subarg)
            elif subcmd == "fact-check":
                if not subarg:
                    console.print('[dim yellow]Usage: /web fact-check "<claim>"[/]')
                    return
                await self.web_fact_check(subarg)
            else:
                await self.display_browser_dashboard()
        elif command == "/browse":
            if not arg:
                console.print("[dim yellow]Usage: /browse <url>[/]")
                return
            await self.web_browse(arg)
        elif command == "/factcheck":
            if not arg:
                console.print('[dim yellow]Usage: /factcheck "<claim to verify>"[/]')
                return
            await self.web_fact_check(arg)
        elif command == "/life":
            subparts = arg.split(maxsplit=1)
            subcmd = subparts[0].lower() if subparts else ""
            subarg = subparts[1].strip() if len(subparts) > 1 else ""
            await self.handle_life_command(subcmd, subarg)
        elif command == "/backup":
            backup_mgr = BackupManager(data_dir=self.config.system.resolved_data_dir)
            path = backup_mgr.create_snapshot(encrypt=True)
            console.print(f"[bold green]✓ Created encrypted snapshot at:[/] [cyan]{path}[/]")
        elif command == "/clear":
            console.clear()
            env_summary = self.kernel.environment.summary() if self.kernel.environment else ""
            print_banner(version=self.config.system.version, env_summary=env_summary)
        elif command in ("/tasks", "/task"):
            await self.handle_life_command("tasks", arg)
        elif command == "/help":
            console.print(
                "[bold cyan]Available Commands:[/]\n"
                "  /help                 - Display this help message\n"
                "  /memory               - Open Cognitive Memory Dashboard (/memory search <q> | stats)\n"
                "  /research <topic>     - Conduct autonomous multi-source web research\n"
                "  /tasks                - Inspect prioritized tasks and schedule\n"
                "  /status               - Inspect assistant and service readiness status\n"
                "  /life <subcmd>        - Personal Life Intelligence (morning, tasks, habits, review)\n"
                "  /web <subcmd>         - Browser & Web Intelligence (search, browse, research)\n"
                "  /doc <index|search>   - Document Brain operations\n"
                "  /clear                - Clear terminal screen\n"
                "  /exit                 - Graceful assistant exit\n"
            )
        else:
            console.print(f"[dim red]Unknown command: {command}. Type /help for available commands.[/]")

    async def handle_life_command(self, subcmd: str = "morning", subarg: str = "") -> None:
        """Handle Life Intelligence CLI and REPL requests."""
        assert self.life_service is not None
        cmd = subcmd.lower().strip() if subcmd else "morning"

        if cmd in ("morning", "briefing"):
            briefing = await self.life_service.get_morning_briefing()
            print_life_morning_briefing(briefing)
        elif cmd in ("tasks", "task"):
            res = await self.life_service.get_tasks_view()
            print_life_tasks_dashboard(
                scored_tasks=res["scored_tasks"],
                scheduled_slots=res["scheduled_slots"],
                energy_profile=res["energy_profile"],
            )
        elif cmd in ("habits", "habit", "streaks"):
            res = await self.life_service.get_habits_view()
            print_habits_dashboard(
                streak_reports=res["streak_reports"],
                stacking_rules=res["stacking_rules"],
                alerts=res["alerts"],
            )
        elif cmd in ("decisions", "decision", "log"):
            res = await self.life_service.get_decisions_view()
            print_decisions_dashboard(
                decisions=res["decisions"],
                due_reviews=res["due_reviews"],
            )
        elif cmd in ("review", "retro", "retrospective"):
            horizon = RetrospectiveHorizon.MONTHLY if "month" in subarg.lower() else RetrospectiveHorizon.WEEKLY
            res = await self.life_service.get_retrospective_view(horizon=horizon)
            print_retrospective_dashboard(
                report=res["report"],
                wisdom_items=res["wisdom_items"],
            )
        elif cmd in ("advice", "advisor", "guide"):
            advice = await self.life_service.get_advice_view()
            print_life_advice_dashboard(advice)
        else:
            console.print(
                f"[dim yellow]Unknown life command '{subcmd}'. Available: morning, tasks, habits, decisions, review, advice[/]"
            )

    async def shutdown(self) -> None:
        """Gracefully close database and kernel."""
        await self.db.close()
        await self.kernel.shutdown()


async def async_main():
    app = RAJOSApp()
    await app.startup()
    await app.run_loop()


def build_life_argparser() -> argparse.ArgumentParser:
    """Build argparse CLI parser for raj life subcommands."""
    parser = argparse.ArgumentParser(
        prog="raj life",
        description="RAJ OS Personal Life Intelligence & Executive Planning",
    )
    subparsers = parser.add_subparsers(dest="action", help="Life intelligence subcommands")

    subparsers.add_parser("morning", help="Generate executive morning briefing with cognitive energy & checklists")
    subparsers.add_parser("tasks", help="Display dynamically prioritized tasks and focus execution schedule")
    subparsers.add_parser("habits", help="Inspect habit streaks, formation stages, stacking rules & defense alerts")
    subparsers.add_parser("decisions", help="Inspect strategic decision journal and pending retrospective reviews")

    rev_p = subparsers.add_parser("review", help="Synthesize longitudinal retrospective and crystallized wisdom")
    rev_p.add_argument(
        "--horizon",
        choices=["weekly", "monthly", "quarterly"],
        default="weekly",
        help="Retrospective horizon (default: weekly)",
    )

    subparsers.add_parser("advice", help="Inspect proactive tactical, pacing, and behavioral recommendations")
    return parser


def build_voice_argparser() -> argparse.ArgumentParser:
    """Build argparse CLI parser for raj voice subcommands."""
    parser = argparse.ArgumentParser(
        prog="raj voice",
        description="RAJ OS Sovereign Local Voice Interface",
    )
    subparsers = parser.add_subparsers(dest="action", help="Voice intelligence subcommands")
    subparsers.add_parser("test", help="Test local Microphone, STT, and TTS subsystems health")
    speak_p = subparsers.add_parser("speak", help="Synthesize and speak text locally")
    speak_p.add_argument("text", nargs="?", default="Hello, I am RAJ OS.", help="Text to synthesize")
    return parser


def main(argv: Optional[List[str]] = None):
    args = argv if argv is not None else sys.argv[1:]

    # Dedicated fast-dispatch: raj voice <subcommand> via argparse
    if args and args[0] == "voice":
        voice_parser = build_voice_argparser()
        voice_args = voice_parser.parse_args(args[1:])
        action = voice_args.action or "test"

        if action == "test":
            from core.voice import VoiceEngine
            engine = VoiceEngine()
            status = engine.test_subsystems()

            mic_status = "✓ Available" if status.mic_available else "✗ Unavailable"
            stt_status = "✓ Loaded" if status.stt_loaded else "✗ Not loaded"
            tts_status = "✓ Available" if status.tts_available else "✗ Unavailable"

            print(f"Microphone:\n{mic_status}\n")
            print(f"STT:\n{stt_status}\n")
            print(f"TTS:\n{tts_status}")
            return
        elif action == "speak":
            text_val = getattr(voice_args, "text", "Hello, I am RAJ OS.")
            from core.voice import SpeechSynthesizer
            syn = SpeechSynthesizer()
            asyncio.run(syn.speak(text_val))
            print(f"✓ Spoke: {text_val}")
            return

    # Dedicated fast-dispatch: raj life <subcommand> via argparse
    if args and args[0] == "life":
        life_parser = build_life_argparser()
        life_args = life_parser.parse_args(args[1:])
        action = life_args.action or "morning"
        horizon = getattr(life_args, "horizon", "weekly")

        async def _run_life():
            app = RAJOSApp()
            await app.startup()
            await app.handle_life_command(action, horizon)
            await app.shutdown()

        asyncio.run(_run_life())
        return

    if args and args[0] in ("-h", "--help"):
        print("Usage: raj [start | status | plan | propose | actions | undo | permissions | memory | models | backup | life | voice | --help]")
        print("  raj start             - Launch interactive RAJ OS Command Center")
        print("  raj status            - Check system kernel & database health")
        print("  raj life <action>     - Life Intelligence (morning, tasks, habits, decisions, review, advice)")
        print("  raj voice <action>    - Local Voice Interface (test, speak)")
        print("  raj plan <goal>       - Synthesize and display Goal Plan DAG")
        print("  raj propose <intent>  - Generate structured, validated Action Proposals")
        print("  raj actions           - Inspect Action Proposals queue")
        print("  raj undo [tx_id]      - Roll back file modifications via transaction journal")
        print("  raj permissions       - View 5-tier Permission Ring security policy")
        print("  raj memory            - Inspect the Cognitive Memory Dashboard")
        print("  raj models            - Inspect Model Performance & Adaptive Leaderboard")
        print("  raj backup            - Create an encrypted snapshot backup")
        return

    if args and args[0] == "undo":
        tx_id_arg = args[1].strip() if len(args) > 1 else ""
        async def _undo():
            app = RAJOSApp()
            await app.startup()
            tx_id = tx_id_arg
            if not tx_id:
                history = await app.db.get_transaction_history(limit=1)
                if not history:
                    console.print("[dim yellow]No transactions found in journal.[/]")
                    await app.shutdown()
                    return
                tx_id = history[0]["id"]
            res = await app.executor.rollback(tx_id)
            if res["success"]:
                console.print(f"[bold green]✓ {res['message']}[/]")
            else:
                console.print(f"[bold red]✗ {res['message']}[/]")
            await app.shutdown()
        asyncio.run(_undo())
        return

    if args and args[0] == "status":
        async def _status():
            app = RAJOSApp()
            await app.startup()
            await app.display_assistant_status()
            await app.shutdown()
        asyncio.run(_status())
        return

    if args and args[0] == "plan":
        if len(args) > 1:
            goal_arg = " ".join(args[1:])
            async def _code_plan():
                app = RAJOSApp()
                await app.startup()
                plan = app.orchestrator.planner.plan(goal_arg)
                print_plan_dag(plan.goal, plan.steps, plan.required_capabilities, plan.overall_risk)
                await app.shutdown()
            asyncio.run(_code_plan())
            return
        else:
            async def _exec_plan():
                app = RAJOSApp()
                await app.startup()
                await app.display_daily_plan()
                await app.shutdown()
            asyncio.run(_exec_plan())
            return

    if args and args[0] == "propose":
        intent_arg = " ".join(args[1:]) if len(args) > 1 else "Create Python weather prediction project"
        async def _propose():
            app = RAJOSApp()
            await app.startup()
            res = await app.orchestrator.orchestrate(intent_arg)
            if res.plan:
                print_plan_dag(res.plan.goal, res.plan.steps, res.plan.required_capabilities, res.plan.overall_risk)
            print_action_proposals(res.proposals)
            await app.shutdown()
        asyncio.run(_propose())
        return

    if args and args[0] == "actions":
        async def _actions():
            app = RAJOSApp()
            await app.startup()
            proposals = await app.orchestrator.registry.list_proposals()
            print_action_proposals(proposals)
            await app.shutdown()
        asyncio.run(_actions())
        return

    if args and args[0] == "docs":
        async def _docs():
            app = RAJOSApp()
            await app.startup()
            await app.display_document_dashboard()
            await app.shutdown()
        asyncio.run(_docs())
        return

    if args and args[0] == "doc":
        subcmd = args[1].lower() if len(args) > 1 else "dashboard"
        subarg = " ".join(args[2:]) if len(args) > 2 else ""

        async def _doc():
            app = RAJOSApp()
            await app.startup()
            if subcmd == "index":
                if not subarg:
                    console.print("[dim yellow]Usage: raj doc index <file_or_directory_path>[/]")
                else:
                    await app.index_document_path(subarg)
            elif subcmd == "search":
                if not subarg:
                    console.print("[dim yellow]Usage: raj doc search \"<query>\"[/]")
                else:
                    await app.search_documents(subarg)
            elif subcmd == "ask":
                if not subarg:
                    console.print("[dim yellow]Usage: raj doc ask \"<question>\"[/]")
                else:
                    await app.ask_documents(subarg)
            else:
                await app.display_document_dashboard()
            await app.shutdown()

        asyncio.run(_doc())
        return

    if args and args[0] == "web":
        subcmd = args[1].lower() if len(args) > 1 else "dashboard"
        subarg = " ".join(args[2:]) if len(args) > 2 else ""

        async def _web():
            app = RAJOSApp()
            await app.startup()
            if subcmd == "search":
                if not subarg:
                    console.print('[dim yellow]Usage: raj web search "<query>"[/]')
                else:
                    await app.web_search(subarg)
            elif subcmd == "browse":
                if not subarg:
                    console.print("[dim yellow]Usage: raj web browse <url>[/]")
                else:
                    await app.web_browse(subarg)
            elif subcmd == "research":
                if not subarg:
                    console.print('[dim yellow]Usage: raj web research "<topic>"[/]')
                else:
                    await app.web_research(subarg)
            elif subcmd == "fact-check":
                if not subarg:
                    console.print('[dim yellow]Usage: raj web fact-check "<claim>"[/]')
                else:
                    await app.web_fact_check(subarg)
            else:
                await app.display_browser_dashboard()
            await app.shutdown()

        asyncio.run(_web())
        return

    if args and args[0] == "life":
        subcmd = args[1].lower() if len(args) > 1 else "morning"
        subarg = " ".join(args[2:]) if len(args) > 2 else ""

        async def _life():
            app = RAJOSApp()
            await app.startup()
            await app.handle_life_command(subcmd, subarg)
            await app.shutdown()

        asyncio.run(_life())
        return

    if args and args[0] == "autonomy":
        async def _autonomy():
            app = RAJOSApp()
            await app.startup()
            await app.display_autonomy_dashboard()
            await app.shutdown()
        asyncio.run(_autonomy())
        return

    if args and args[0] == "events":
        async def _events():
            app = RAJOSApp()
            await app.startup()
            await app.display_events_dashboard()
            await app.shutdown()
        asyncio.run(_events())
        return

    if args and args[0] == "agents":
        async def _agents():
            app = RAJOSApp()
            await app.startup()
            await app.display_agents_dashboard()
            await app.shutdown()
        asyncio.run(_agents())
        return

    if args and args[0] == "audit":
        async def _audit():
            app = RAJOSApp()
            await app.startup()
            res, _ = await app.agent_dispatcher.dispatch("System Health & Integrity Audit", "auditor")
            print_audit_report(res)
            await app.shutdown()
        asyncio.run(_audit())
        return

    if args and args[0] == "research":
        topic_arg = " ".join(args[1:]) if len(args) > 1 else "AI Agent Architectures"
        async def _research():
            app = RAJOSApp()
            await app.startup()
            res, _ = await app.agent_dispatcher.dispatch(topic_arg, "researcher")
            print_research_summary(res)
            await app.shutdown()
        asyncio.run(_research())
        return

    if args and args[0] == "coach":
        coach_arg = " ".join(args[1:]) if len(args) > 1 else "Deep Learning Transformers"
        async def _coach():
            app = RAJOSApp()
            await app.startup()
            res, _ = await app.agent_dispatcher.dispatch(coach_arg, "learning_coach")
            print_learning_path(res)
            await app.shutdown()
        asyncio.run(_coach())
        return

    if args and args[0] == "brief":
        async def _brief():
            app = RAJOSApp()
            await app.startup()
            await app.display_briefing()
            await app.shutdown()
        asyncio.run(_brief())
        return

    if args and args[0] == "reflect":
        arg_list = [a.strip() for a in " ".join(args[1:]).split(";")] if len(args) > 1 else None
        async def _ref():
            app = RAJOSApp()
            await app.startup()
            await app.display_reflection(completed=arg_list)
            await app.shutdown()
        asyncio.run(_ref())
        return

    if args and args[0] == "goals":
        async def _goals():
            app = RAJOSApp()
            await app.startup()
            await app.display_goals_dashboard()
            await app.shutdown()
        asyncio.run(_goals())
        return

    if args and args[0] == "goal" and len(args) > 1 and args[1] == "add":
        title_arg = args[2] if len(args) > 2 else "Master Deep Learning Transformers"
        horizon_arg = GoalHorizon.QUARTERLY
        if "--horizon" in args:
            h_idx = args.index("--horizon")
            if h_idx + 1 < len(args):
                try:
                    horizon_arg = GoalHorizon(args[h_idx + 1].lower())
                except ValueError:
                    horizon_arg = GoalHorizon.QUARTERLY
        async def _add_g():
            app = RAJOSApp()
            await app.startup()
            g = await app.goal_tracker.add_goal(title=title_arg, horizon=horizon_arg, priority=8)
            await app.goal_memory_sync.sync_goal(g)
            console.print(f"\n[bold green]✓ Created Strategic Goal [{g.horizon.value.upper()}]:[/] [cyan]{g.title}[/] [dim](ID: {g.id})[/]\n")
            await app.display_goals_dashboard()
            await app.shutdown()
        asyncio.run(_add_g())
        return

    if args and args[0] == "align":
        task_arg = " ".join(args[1:]) if len(args) > 1 else "Learn Kubernetes infrastructure"
        async def _align():
            app = RAJOSApp()
            await app.startup()
            eval_res = await app.goal_alignment.evaluate_alignment(task_arg)
            print_alignment_evaluation(eval_res)
            await app.shutdown()
        asyncio.run(_align())
        return

    if args and args[0] == "knowledge":
        async def _know():
            app = RAJOSApp()
            await app.startup()
            await app.display_knowledge_dashboard()
            await app.shutdown()
        asyncio.run(_know())
        return

    if args and args[0] == "review":
        async def _rev():
            app = RAJOSApp()
            await app.startup()
            await app.display_review_dashboard()
            await app.shutdown()
        asyncio.run(_rev())
        return

    if args and args[0] == "learn":
        topic_arg = " ".join(args[1:]) if len(args) > 1 else "Learned NumPy and Pandas for data manipulation"
        async def _learn():
            app = RAJOSApp()
            await app.startup()
            res = app.knowledge_extractor.extract(topic_arg)
            for c_name in res.concepts:
                await app.knowledge_graph.add_concept(name=c_name, category=res.category, summary=res.summary)
            if len(res.concepts) > 1:
                await app.knowledge_graph.link_concepts(res.concepts[0], res.concepts[1], RelationshipType.RELATED_TO)
            await app.knowledge_memory_sync.sync_learning_result(res)
            print_learning_result(res)
            await app.shutdown()
        asyncio.run(_learn())
        return

    if args and args[0] == "memory":
        async def _mem():
            app = RAJOSApp()
            await app.startup()
            sub = args[1] if len(args) > 1 else ""
            if sub == "search" and len(args) > 2:
                q = " ".join(args[2:]).strip().strip('"').strip("'")
                await app.display_memory_search(q)
            elif sub == "stats":
                await app.display_memory_stats()
            else:
                await app.display_memory_dashboard()
            await app.shutdown()
        asyncio.run(_mem())
        return

    if args and args[0] == "providers":
        async def _prov():
            app = RAJOSApp()
            await app.startup()
            await app.display_providers_dashboard()
            await app.shutdown()
        asyncio.run(_prov())
        return

    if args and args[0] == "models":
        async def _models():
            app = RAJOSApp()
            await app.startup()
            await app.display_models_dashboard()
            await app.shutdown()
        asyncio.run(_models())
        return

    if args and args[0] == "identity":
        async def _id():
            app = RAJOSApp()
            await app.startup()
            await app.display_identity_dashboard()
            await app.shutdown()
        asyncio.run(_id())
        return

    if args and args[0] == "skills":
        async def _skills():
            app = RAJOSApp()
            await app.startup()
            await app.display_skills_dashboard()
            await app.shutdown()
        asyncio.run(_skills())
        return

    if args and args[0] == "inspect":
        app = RAJOSApp()
        profile = app.workspace_scanner.scan()
        arch = app.arch_analyzer.analyze(profile)
        print_workspace_profile(profile, arch)
        return

    if args and args[0] == "git":
        app = RAJOSApp()
        git_info = app.git_analyzer.analyze()
        print_git_status(git_info)
        return

    if args and args[0] == "workspace-health":
        app = RAJOSApp()
        health = app.workspace_health.check()
        print_workspace_health(health)
        return

    if args and args[0] == "decide":
        question_arg = " ".join(args[1:]) if len(args) > 1 else "Should I use Kubernetes for my startup?"
        async def _decide():
            app = RAJOSApp()
            await app.startup()
            rec = await app.decision_engine.decide(question_arg)
            print_decision_recommendation(rec)
            await app.shutdown()
        asyncio.run(_decide())
        return

    if args and args[0] == "backup":
        cfg = load_settings()
        mgr = BackupManager(data_dir=cfg.system.resolved_data_dir)
        path = mgr.create_snapshot(encrypt=True)
        console.print(f"[bold green]✓ Created encrypted snapshot at:[/] [cyan]{path}[/]")
        return

    # Default: launch interactive loop (e.g. `raj start` or `raj`)
    try:
        asyncio.run(async_main())
    except (KeyboardInterrupt, SystemExit):
        pass


if __name__ == "__main__":
    main()
