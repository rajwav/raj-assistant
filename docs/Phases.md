# RAJ OS — Phased Development Roadmap

This document defines the roadmap for RAJ OS, tracking completed foundation milestones and future expansion tiers as RAJ OS transforms into a sovereign **Personal Intelligence Operating System (PIOS)**.

---

## Completed Phases (v0.1.0 Stable)

### Phase 1: Foundation (Milestones 1.0 – 2.0) ✅
- **System Kernel**: Asynchronous kernel boot lifecycle, health monitoring, and in-process Pub/Sub Event Bus.
- **SQLite Sovereign Memory Engine**: 9 relational tables, WAL mode, foreign key constraints, and session tracking.
- **Multi-Category Memory Lifecycle**: 8 memory categories, 4 storage types, exponential retention decay, and user overrides.
- **Context Engineering**: Priority Token Budget Manager, User Persona Loader (`UserProfile`), and dynamic context assembly.
- **Cognitive Router**: Intent classifier, local Ollama daemon client, native Google Gemini client, and Anthropic Claude adapter.

### Phase 2: Autonomous Brain (Milestones 2.1 – 2.6) ✅
- **Cognitive Orchestrator**: Intent classification (`INFO_ONLY`, `PLAN_ONLY`, `ACTION_PROPOSAL`), DAG `GoalPlan` generator.
- **Model Performance Learning**: Adaptive routing optimizer computing empirical latency, cost, and user satisfaction moving averages.
- **Permission Rings**: 5-tier security ring model (Ring 0 to Ring 4), argument validation, and audit logging.

### Phase 3: Safe Execution & Tooling (Milestones 3.0 – 3.2) ✅
- **Filesystem Tools**: Atomic file writing, directory creation, safe file reading, and pre-modification snapshot creation.
- **Sandboxed Terminal Execution**: Non-shell subprocess execution with 30s timeout and strict command whitelisting.
- **Transaction Undo Journal**: SQLite-backed rollback engine supporting instant 1-command file restoration.

### Phase 4: Personal Intelligence, Workspace & Skills (Milestones 3.2.5 – 3.6) ✅
- **Provider Synchronization & Hardware Detection**: 4-step Ollama discovery protocol, ARM64 Apple Silicon Homebrew path resolution, and Metal GPU acceleration detection.
- **Local Model Routing Tier**: Fast tasks (`qwen2.5:3b`) vs Complex/Coding tasks (`qwen2.5:7b`).
- **Personal Decision Intelligence**: Multi-dimensional Personal Fit Score evaluating technical quality, goal alignment, and constraints fit.
- **Workspace Intelligence**: Automated directory scanner, framework/database discovery, layered architecture analyzer, git intelligence, and workspace health monitoring.
- **Skill Learning & Workflow Memory**: Multi-step pattern extractor, semantic trigger matcher, procedural skill registry, and SQLite memory sync.
- **Self Identity & Reflection**: Identity intent detector, weighted memory retriever, identity context builder, and self reflection engine.

---

## Active Phase: Phase 5 — Personal Intelligence Operating System (v0.2.0) 🎯

Transforming RAJ OS from a coding assistant into a complete sovereign Personal Intelligence OS.

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                           PHASE 5 MILESTONE EXECUTION PLAN                              │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                         │
│  Milestone 5.1: Multi-Horizon Strategic Goals & Alignment Engine [core/goals/] ✅        │
│  ↳ Goal breakdown trees, milestone tracking, daily alignment scorer, blocker diagnosis │
│                                                                                         │
│  Milestone 5.2: Accelerated Learning & Concept Knowledge Graph [core/knowledge/] ✅     │
│  ↳ Technical notes ingestion, concept graph, spaced repetition prompts, topic extractor│
│                                                                                         │
│  Milestone 5.3: Daily Executive Routine & Ambient Planner [core/planning/] ✅           │
│  ↳ Morning briefing engine, daily task batching, schedule alignment, evening reflection│
│                                                                                         │
│  Milestone 5.4: Single-Orchestrator Multi-Agent Intelligence Layer [core/agents/] ✅    │
│  ↳ Ephemeral task workers (ResearchAgent, LearningCoachAgent, SystemAuditorAgent)       │
│  ↳ AgentRegistry, AgentDispatcher, execution logging to agent_executions table          │
│                                                                                         │
│  Milestone 5.5: Autonomous Background Intelligence Layer [core/autonomy/] ✅            │
│  ↳ AutonomyEventBus, BackgroundScheduler, AutonomousJobs, TriggerEngine, Worker       │
│  ↳ Persistence: autonomy_events, scheduled_jobs, job_executions, system_notifications  │
│                                                                                         │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Active Phase: Phase 6 — External World Interface & Multimodal Evolution (v0.3.0) 🎯

Connecting RAJ OS to the external digital world via browser, multi-format documents, voice, vision, and native macOS device control.

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                           PHASE 6 MILESTONE EXECUTION PLAN                              │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                         │
│  Milestone 6.1: Personal Document Intelligence Brain [core/documents/] ✅ COMPLETED     │
│  ↳ Multi-format parser (PDF, DOCX, MD, CSV, JSON, Code, Notes) & recursive chunker     │
│  ↳ SQLite FTS5 BM25 search, hybrid embedding layer, DocumentAnalystAgent subagent       │
│  ↳ Document lifecycle watcher & sensitive data credential / PII detection               │
│  ↳ Full CLI & REPL integration (`raj doc index/search/ask`, `raj docs`)                │
│                                                                                         │
│  Milestone 6.2: Autonomous Browser Intelligence Engine [core/browser/] ✅ COMPLETED     │
│  ↳ 6.2.1: Browser Intelligence storage layer (browser_sessions, visited_pages, searches) │
│  ↳ 6.2.2: Safe BrowserEngine, ContentExtractor, WebSearchEngine, DomainTrustManager      │
│  ↳ 6.2.3: ScreenshotCaptureEngine, BrowserSecurityScanner, WebPageWatcher (diffs & bus)  │
│  ↳ 6.2.4: Brave Browser Chromium CDP driver & BrowserMemorySync (Web->FTS5->KG->Memory)  │
│  ↳ 6.2.5: Browser UI Layer (`raj web search/browse/research/fact-check`, REPL `/web`)   │
│                                                                                         │
│  Milestone 6.3: Personal Life Intelligence Subsystem [core/life/] ✅ COMPLETED            │
│  ↳ 6.3.1: Life Storage Foundation (life_tasks, daily_context, habits, calendar, decisions) ✅│
│  ↳ 6.3.2: Daily Executive Routine Integration & Cognitive Energy Optimizer ✅             │
│  ↳ 6.3.3: Habit Formation Engine, Streak Evaluator & Life Task Prioritizer ✅             │
│  ↳ 6.3.4: Decisions Journaling & Retrospective Insight Engine ✅                           │
│  ↳ 6.3.5: Life Intelligence CLI & REPL User Interface Layer (`raj life ...`) ✅            │
│                                                                                         │
│  Milestone 6.3.6: Natural Memory Extraction & Recall Intelligence Layer ✅ COMPLETED     │
│  ↳ MemoryExtractionService: Natural language trigger parsing (`remember`, `save this`, etc) │
│  ↳ MemoryRetrievalService: Hybrid lexical, importance, category & recency recall          │
│  ↳ Automatic proactive context injection before LLM conversation turns                  │
│  ↳ Memory search and stats commands (`/memory search`, `/memory stats`)                  │
│                                                                                         │
│  Milestone 6.4: Sovereign Local Voice Interface [core/voice/] 🎯 ACTIVE                  │
│  ↳ 6.4.1: Local Voice Interface Foundation (STT whisper.cpp/faster-whisper, macOS say) ✅ │
│  ↳ 6.4.2: Real-time Audio Streamer, Voice Activity Detector (VAD) & Wake-Word Listener    │
│  ↳ 6.4.3: Hands-free Conversational Execution Loop & REPL Audio Mode                      │
│                                                                                         │
│  Milestone 6.5: Vision & Screen Understanding Layer [core/vision/]                      │
│  ↳ Active multi-screen capture, UI element OCR, visual architecture diagram parser     │
│  ↳ Screenshot-to-code synthesis and visual debugging assistance                         │
│                                                                                         │
│  Milestone 6.6: Native Device & macOS Control Bridge [core/device/]                     │
│  ↳ Native macOS notifications, clipboard manager, Calendar/Reminders synchronization    │
│  ↳ Permission-ring governed OS automation                                               │
│                                                                                         │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Future Phases

### Phase 7: Sovereign Autonomous Company Assistant (Milestones 7.0+) 🚀
- **Strategic Startup & Research Assistant**: Autonomous market research, competitor landscape analysis, and financial runway modeling.
- **Business Operations Workflows**: Automated invoice tracking, metrics monitoring, and stakeholder progress reports.
- **Proactive Continuous Copilot**: 24/7 background intelligence running locally on Apple Silicon.
