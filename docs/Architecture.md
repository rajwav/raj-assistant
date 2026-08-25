# RAJ OS — Personal Intelligence Operating System Architecture

## 1. High-Level System Architecture

```
                                    ┌────────────────────────────────────────────────────────┐
                                    │                     USER INTERACTION                   │
                                    │         CLI Command Center / Daily Briefing / API      │
                                    └───────────────────────────┬────────────────────────────┘
                                                                │
                                                                ▼
                                    ┌────────────────────────────────────────────────────────┐
                                    │                 COGNITIVE ORCHESTRATOR                 │
                                    │    Intent Routing • Executive Planning • Goal Alignment│
                                    └───────┬───────────────────────────────┬────────────────┘
                                            │                               │
                      ┌─────────────────────┘                               └─────────────────────┐
                      ▼                                                                           ▼
       ┌─────────────────────────────┐                                             ┌─────────────────────────────┐
       │     PERSONAL INTELLIGENCE   │                                             │    SYSTEM INTELLIGENCE      │
       │ - Daily Executive Planner   │                                             │ - Workspace Scanner         │
       │ - Goal Alignment Engine     │                                             │ - Architecture Analyzer     │
       │ - Learning & Concept Graph  │                                             │ - Git Intelligence          │
       │ - Decision Engine & Scorer  │                                             │ - Procedural Skill Registry │
       │ - Self-Reflection Engine    │                                             │ - Ambient Background Crons  │
       └──────────────┬──────────────┘                                             └──────────────┬──────────────┘
                      │                                                                           │
                      └─────────────────────┐                               ┌─────────────────────┘
                                            │                               │
                                            ▼                               ▼
                                    ┌────────────────────────────────────────────────────────┐
                                    │                   CONTEXT ASSEMBLER                    │
                                    │   Token Budgeting • Persona • Goals • Active Project   │
                                    └───────────────────────────┬────────────────────────────┘
                                                                │
                                                                ▼
                                    ┌────────────────────────────────────────────────────────┐
                                    │                   COGNITIVE ROUTER                     │
                                    │ Adaptive Model Routing • Metal Apple Silicon Discovery │
                                    │ Local Ollama (3B Fast / 7B Deep) • Cloud Native LLMs   │
                                    └───────┬───────────────────────────────┬────────────────┘
                                            │                               │
                      ┌─────────────────────┘                               └─────────────────────┐
                      ▼                                                                           ▼
       ┌─────────────────────────────┐                                             ┌─────────────────────────────┐
       │     TASK & AGENT RUNNER     │                                             │      SECURITY & CONTROL     │
       │ - DAG Task Planner          │                                             │ - Permission Rings (0 to 4) │
       │ - Subagent Dispatcher       │                                             │ - Action Proposal Validator │
       │ - Tool Execution Gateway    │                                             │ - Subprocess Whitelists     │
       │ - Filesystem & Terminal     │                                             │ - SQLite Undo Journal       │
       └─────────────────────────────┘                                             └─────────────────────────────┘
```

---

## 2. Expanded Core Subsystems Breakdown

```
core/
├── kernel/              # System lifecycle, Event Bus, health probes, background task workers
├── memory/              # SQLite multi-category memory, exponential decay, identity retrieval
├── context/             # Priority token budget manager, persona loader, identity context builder
├── router/              # Adaptive routing optimizer, empirical performance learner, provider adapters
├── orchestrator/        # High-agency intent dispatcher, DAG planner, execution state tracker
├── decision/            # Multi-criteria Personal Fit Scorer, tradeoff matrices, recommendation engine
├── workspace/           # Codebase scanner, layered architecture blueprint, git intelligence, health
├── skills/              # Workflow pattern extractor, trigger matcher, procedural skill registry
├── reflection/          # Identity synthesizer, retrospective reasoning, vision reflection engine
├── planning/            # [PHASE 5] Daily planner, morning briefings, evening reflection, task batcher
├── knowledge/           # [PHASE 5] Concept graph, technical notes indexing, spaced repetition
├── goals/               # [PHASE 5] Multi-horizon goal tracker, milestone DAG, alignment verification
├── agents/              # [PHASE 5] Ephemeral specialized subagents (Researcher, Coach, Auditor)
├── autonomy/            # [PHASE 5] Autonomy event bus, background scheduler, trigger engine, worker
├── browser/             # [PHASE 6] Headless browser automation, DOM parser, research scraper, screenshot
├── documents/           # [PHASE 6] PDF/Docx/JSON multi-format parser, SQLite FTS5 search, semantic chunking
├── voice/               # [PHASE 6] Local Apple Silicon Metal Whisper STT, native TTS, wake-word loop
├── vision/              # [PHASE 6] Screen capture analysis, UI element OCR, visual architecture parser
├── device/              # [PHASE 6] Native macOS notification bridge, clipboard, calendar/reminders sync
└── tools/               # Atomic filesystem tools, sandboxed subprocess terminal, undo journal
```

---

## 3. Data Flow & Executive Processing Loop

```
1. USER QUERY OR AMBIENT TRIGGER (e.g. "Plan my day", "Review this module", or 8:00 AM Cron)
         │
         ▼
2. EXECUTIVE INTENT CLASSIFICATION
   ↳ Daily Planning ➔ core/planning/
   ↳ Goal Analysis ➔ core/goals/
   ↳ Knowledge & Learning ➔ core/knowledge/
   ↳ Architecture / Code Action ➔ core/workspace/ & core/orchestrator/
   ↳ Strategic Decision ➔ core/decision/
   ↳ Self Identity / Vision ➔ core/reflection/
         │
         ▼
3. MULTI-SOURCE CONTEXT ASSEMBLY
   ↳ Loads Persona Profile + Active Horizon Goals + Workspace Blueprint + Procedural Skills + Recent Memory
         │
         ▼
4. ADAPTIVE COGNITIVE ROUTING
   ↳ Fast conversational queries ➔ Local Ollama qwen2.5:3b (Metal GPU)
   ↳ Complex synthesis / Private data ➔ Local Ollama qwen2.5:7b (Metal GPU)
   ↳ Heavy multi-file reasoning (if enabled) ➔ Cloud Native Provider (Gemini / Claude)
         │
         ▼
5. ACTION PROPOSAL & PERMISSION RING VERIFICATION
   ↳ Generates ActionProposal with target PermissionRing
   ↳ Checks security rules, path constraints, and command whitelists
         │
         ▼
6. TRANSACTIONAL EXECUTION & JOURNALING
   ↳ Creates pre-modification backup snapshot
   ↳ Executes atomic filesystem write or non-shell terminal command
   ↳ Stores rollback transaction in SQLite
         │
         ▼
7. MEMORY, SKILLS & TELEMETRY SYNCHRONIZATION
   ↳ Updates daily logs, goal progress, procedural skill counters, and model metrics
```

---

## 4. Single-Orchestrator Multi-Agent Intelligence Framework (`core/agents/`)

To preserve the **Single Brain Architecture Invariant**:
- Subagents are **not** independent background entities communicating with each other (`Agent ➔ Agent` is strictly prohibited).
- Subagents are **ephemeral specialized workers** with zero independent authority.
- Subagents **never** have direct tool or terminal access; all actions must route through the central Orchestrator and Permission Ring gateway.

```
                               ┌────────────────────────────────────────────────────────┐
                               │                 COGNITIVE ORCHESTRATOR                 │
                               │               (Single Central Authority)               │
                               └───────┬───────────────────────┬────────────────────────┘
                                       │                       │
                       ┌───────────────┘                       └───────────────┐
                       ▼                                                       ▼
        ┌─────────────────────────────┐                         ┌─────────────────────────────┐
        │       AGENT REGISTRY        │                         │      AGENT DISPATCHER       │
        │ - Agent Metadata & Roles    │                         │ - Dynamic Agent Selection   │
        │ - Capabilities & Rings      │                         │ - Execution & Latency Log   │
        └──────────────┬──────────────┘                         └──────────────┬──────────────┘
                       │                                                       │
                       └───────────────────────┬───────────────────────────────┘
                                               │
                                               ▼
                                ┌─────────────────────────────┐
                                │      SPECIALIZED WORKERS    │
                                │ 🔎 ResearchAgent (Ring 1)    │
                                │ 📚 LearningCoachAgent (Ring 0)│
                                │ 🩺 SystemAuditorAgent (Ring 1)│
                                └──────────────┬──────────────┘
                                               │
                                               ▼ Result
                                ┌─────────────────────────────┐
                                │    ORCHESTRATOR VALIDATOR   │
                                └──────────────┬──────────────┘
                                               │
                                               ▼
                                ┌─────────────────────────────┐
                                │    PERMISSION RING GATEWAY  │
                                │       & TOOL EXECUTOR       │
                                └──────────────┬──────────────┘
                                               │
                                               ▼
                                ┌─────────────────────────────┐
                                │   MEMORY & EXECUTION LOG    │
                                │ - agent_executions (SQLite) │
                                │ - semantic_memory (Sync)    │
                                └─────────────────────────────┘
```

### Agent Model Contract:
- **`Agent` Base Interface**: `id`, `name`, `purpose`, `allowed_capabilities`, `permission_ring`, `status`, `created_at`.
- Methods:
  - `analyze(task, context)`: Assesses feasibility and extracts focus areas.
  - `execute(task, context)`: Runs specialized domain reasoning.
  - `summarize(result)`: Produces structured, actionable output.
  - `shutdown()`: Cleans up ephemeral state.

### Specialized Subagent Roles:
1. **`ResearchAgent` (🔎)**: Read-only exploration and synthesis of technical concepts, web sources, or documentation (Ring 1, No Write access).
2. **`LearningCoachAgent` (📚)**: Personal learning path builder leveraging Knowledge Graph, Goals, Identity, and Review history (Ring 0).
3. **`SystemAuditorAgent` (🩺)**: Comprehensive integrity auditor evaluating SQLite health, memory retention counts, provider health, security rings, and test status (Ring 1).

---

## 5. Autonomous Background Intelligence & Event-Driven OS Layer (`core/autonomy/`)

To transition RAJ OS from a purely reactive assistant to a sovereign ambient system that runs continuously with the user, the **Autonomy Layer** provides a background nervous system:

```
                            ┌────────────────────────────────────────────────────────┐
                            │                    RAJ OS KERNEL                       │
                            └───────────────────────────┬────────────────────────────┘
                                                        │
                                                        ▼
                            ┌────────────────────────────────────────────────────────┐
                            │                  AUTONOMY EVENT BUS                    │
                            │      Decoupled Pub/Sub Event Mesh & Ring Buffer        │
                            └───────┬───────────────────┬───────────────────┬────────┘
                                    │                   │                   │
                    ┌───────────────┘                   │                   └───────────────┐
                    ▼                                   ▼                                   ▼
     ┌─────────────────────────────┐     ┌─────────────────────────────┐     ┌─────────────────────────────┐
     │     BACKGROUND SCHEDULER    │     │       SYSTEM MONITORS       │     │       TRIGGER ENGINE        │
     │ - Morning Briefing (7 AM)   │     │ - Database Health Monitor   │     │ - Goal Stall Detection      │
     │ - Evening Reflection (10 PM)│     │ - Workspace Watcher         │     │ - Productivity Reminders    │
     │ - System Health (Every 6h)  │     │ - Memory Retention Monitor  │     │ - Provider Failover Switch  │
     │ - Weekly Memory Maintenance │     │ - Spaced Review Watcher     │     │                             │
     └──────────────┬──────────────┘     └──────────────┬──────────────┘     └──────────────┬──────────────┘
                    │                                   │                                   │
                    └───────────────────────────────────┼───────────────────────────────────┘
                                                        │
                                                        ▼
                                         ┌─────────────────────────────┐
                                         │      BACKGROUND WORKER      │
                                         │  Safe Retries & Cancellation│
                                         └──────────────┬──────────────┘
                                                        │
                                                        ▼
                                         ┌─────────────────────────────┐
                                         │   COGNITIVE ORCHESTRATOR    │
                                         │  & PERMISSION RING GATEWAY  │
                                         └──────────────┬──────────────┘
                                                        │
                                                        ▼
                                         ┌─────────────────────────────┐
                                         │    SOVEREIGN PERSISTENCE    │
                                         │ - autonomy_events (SQLite)  │
                                         │ - scheduled_jobs (SQLite)   │
                                         │ - job_executions (SQLite)   │
                                         │ - system_notifications      │
                                         └─────────────────────────────┘
```

### Core Autonomous Jobs:
1. **Morning Intelligence Job (7:00 AM)**: Synthesizes daily operational plan, P1–P3 priorities, distractions to avoid, and briefing.
2. **Evening Reflection Job (10:00 PM)**: Analyzes completed vs failed deliverables, calculates consistency scores, and syncs lessons to `semantic_memory`.
3. **System Health Job (Every 6 Hours)**: Runs `SystemAuditorAgent` to verify database health, provider availability, security boundaries, and workspace cleanliness.
4. **Memory Maintenance Job (Weekly)**: Identifies outdated memories, applies exponential decay demotions, and consolidates fragmented notes.

---

## 6. Phase 6: External World Interface & Multimodal Architecture

Phase 6 connects RAJ OS to the external digital world (web, documents, voice, visual screens, and macOS environment) while strictly preserving sovereign privacy, the Single Orchestrator invariant, and Permission Ring governance.

```
                                    ┌────────────────────────────────────────────────────────┐
                                    │                 COGNITIVE ORCHESTRATOR                 │
                                    │          (Single Sovereign Decision Authority)         │
                                    └───────┬───────────────────────┬────────────────────────┘
                                            │                       │
                            ┌───────────────┘                       └───────────────┐
                            ▼                                                       ▼
             ┌─────────────────────────────┐                         ┌─────────────────────────────┐
             │    ACTION PROPOSAL ENGINE   │                         │   PERMISSION RING GATEWAY   │
             │ - Generates Multimodal Action│                        │ - Ring 1: Read-Only Web/Docs│
             │ - Identifies Safety Tier    │                         │ - Ring 2: Local Audio/Vision│
             │ - Enforces Human Approval   │                         │ - Ring 3: Form Fill/Device  │
             └──────────────┬──────────────┘                         └──────────────┬──────────────┘
                            │                                                       │
                            └───────────────────────┬───────────────────────────────┘
                                                    │
                                                    ▼
    ┌───────────────────────────────────────────────────────────────────────────────────────────────┐
    │                                MULTIMODAL EXECUTION DRIVERS                                   │
    ├───────────────────┬───────────────────┬───────────────────┬───────────────────┬───────────────┤
    │  🌐 BROWSER       │  📄 DOCUMENTS     │  🎤 VOICE         │  👁️ VISION        │  💻 DEVICE    │
    │  [core/browser/]  │ [core/documents/] │  [core/voice/]    │  [core/vision/]   │ [core/device/]│
    ├───────────────────┼───────────────────┼───────────────────┼───────────────────┼───────────────┤
    │ - Headless Driver │ - Multi-Format    │ - Local Whisper   │ - Multi-Screen    │ - macOS Bridge│
    │ - DOM Extractor   │   PDF/Docx/JSON   │   Metal STT       │   Capture         │ - Clipboard   │
    │ - Research Scraper│ - FTS5 SQLite     │ - Local TTS       │ - UI OCR Parser   │ - Calendar    │
    │ - Screenshot Catch│ - Semantic Chunker│ - Wake Word Loop  │ - Diagram Parser  │ - Reminders   │
    └───────────────────┴───────────────────┴───────────────────┴───────────────────┴───────────────┘
                                                    │
                                                    ▼
                                    ┌─────────────────────────────┐
                                    │    SOVEREIGN PERSISTENCE    │
                                    │ - web_sessions (SQLite)     │
                                    │ - indexed_documents (FTS5)  │
                                    │ - voice_transcripts (SQLite)│
                                    │ - screen_captures (Disk)    │
                                    │ - device_actions (SQLite)   │
                                    └─────────────────────────────┘
```

### Multimodal Permission Ring Boundaries:
| Ring Level | Subsystem Action | Risk Level | Human Approval |
| :--- | :--- | :--- | :--- |
| **Ring 1 (Safe Read)** | Web scraping, PDF parsing, document search, screen OCR analysis | Low | Automatic |
| **Ring 2 (Local Interaction)**| Voice transcription, local audio TTS playback, taking screen capture snapshot | Low | Automatic |
| **Ring 3 (Sensitive External)**| Submitting web form inputs, clicking interactive elements, copying clipboard, reading macOS calendar | Medium | Explicit Prompt |
| **Ring 4 (Critical Device)** | Authenticating web accounts, making external HTTP POST mutations, modifying system settings | High | Interactive Confirmation |

---

---

## 7. Milestone 6.1: Personal Document Intelligence Brain (`core/documents/`)

The Document Intelligence Brain allows RAJ OS to ingest, parse, chunk, index, and query personal files, research papers, and technical specifications locally using SQLite FTS5 full-text indexing, hybrid dense embeddings, sensitive data detection, and the Knowledge Graph.

```
                                  ┌────────────────────────────────────────────────────────┐
                                  │                 COGNITIVE ORCHESTRATOR                 │
                                  │           (Single Sovereign Execution Control)         │
                                  └───────────────────────────┬────────────────────────────┘
                                                              │
                                                              ▼
                                  ┌────────────────────────────────────────────────────────┐
                                  │              DOCUMENT INTELLIGENCE PIPELINE            │
                                  ├────────────────────────────────────────────────────────┤
                                  │ 1. LIFECYCLE WATCHER & HASH DETECTOR                   │
                                  │    ↳ Auto-detects additions, modifications & deletions │
                                  │ 2. SENSITIVE DOCUMENT DETECTOR                         │
                                  │    ↳ API keys, credentials, financial PII detection    │
                                  │ 3. FORMAT DETECTOR & MULTI-PARSER                      │
                                  │    ↳ PDF • DOCX • Markdown • CSV • JSON • Code • Notes │
                                  │ 4. RECURSIVE SEMANTIC CHUNKER                          │
                                  │    ↳ Section-aware headers + 500-token sliding window  │
                                  │ 5. CONCEPT & ENTITY EXTRACTOR                          │
                                  │    ↳ Extracts technical entities ➔ Knowledge Graph     │
                                  │ 6. HYBRID SEARCH INDEXER                               │
                                  │    ↳ SQLite FTS5 BM25 + Future Dense Embedding Vectors │
                                  └───────────────────────────┬────────────────────────────┘
                                                              │
                                                              ▼
                                  ┌────────────────────────────────────────────────────────┐
                                  │                 SOVEREIGN STORAGE TIER                 │
                                  │ - `indexed_documents`: Document metadata, hash & rings │
                                  │ - `document_chunks`: Structured text segments          │
                                  │ - `document_chunks_fts`: Virtual FTS5 Full-Text table  │
                                  │ - `document_embeddings`: Vector representations        │
                                  │ - `knowledge_concepts`: Connected domain concepts      │
                                  │ - `semantic_memory`: Synchronized document insights    │
                                  └────────────────────────────────────────────────────────┘
```

### Architectural Upgrades in Phase 6.1:
1. **`DocumentAnalystAgent` Integration (`core/agents/document_analyst.py`)**:
   - Ephemeral subagent specialized in multi-document synthesis, comparative analysis, literature summaries, and Q&A (Permission Ring 1).
2. **Hybrid Retrieval & Future Embedding Layer**:
   - Primary: SQLite FTS5 with BM25 keyword matching and Porter stemming.
   - Secondary: Pluggable vector embedding interface (e.g. `nomic-embed-text` / `bge-small` via local Ollama / Apple Silicon Metal) for dense semantic cosine similarity.
3. **Document Lifecycle Watcher (`core/documents/watcher.py`)**:
   - File system observer that computes SHA-256 hashes and mtimes, automatically triggering incremental re-indexing or chunk pruning on file changes.
4. **Sensitive Document Detection (`core/documents/security.py`)**:
   - Regex and entropy-based credential/PII detector identifying API keys, private tokens, passwords, and banking records.
   - Automatically tags sensitive documents with **Ring 3 / Ring 4** constraints and enables optional redaction before context injection.

---

## 8. Milestone 6.2: Autonomous Browser Intelligence Layer (`core/browser/`)

The Browser Intelligence Layer transforms RAJ OS into an external world research assistant, enabling autonomous web search, Brave Browser Chromium CDP control, DOM extraction, HTML-to-Markdown conversion, screenshot capturing, document brain ingestion, and factual claim verification while preserving permission rings and sovereign local SQLite memory.

```
                                  ┌────────────────────────────────────────────────────────┐
                                  │                 COGNITIVE ORCHESTRATOR                 │
                                  │           (Single Sovereign Execution Control)         │
                                  └───────────────────────────┬────────────────────────────┘
                                                              │
                                                              ▼
                                  ┌────────────────────────────────────────────────────────┐
                                  │         AUTONOMOUS BROWSER INTELLIGENCE ENGINE         │
                                  ├────────────────────────────────────────────────────────┤
                                  │ 1. BRAVE CHROMIUM CDP DRIVER [core/browser/brave/]     │
                                  │    ↳ Dedicated RAJ OS profile • Chrome DevTools Protocol│
                                  │    ↳ Isolated sandbox: zero access to personal profile │
                                  │ 2. DOM & ARTICLE CONTENT EXTRACTOR                     │
                                  │    ↳ HTML-to-Markdown, noise removal, metadata parser  │
                                  │ 3. MULTI-ENGINE WEB SEARCH AGGREGATOR                  │
                                  │    ↳ DuckDuckGo / SearXNG search result ranking        │
                                  │ 4. SCREENSHOT & VIEWPORT CAPTURE ENGINE                │
                                  │    ↳ High-resolution full-page & viewport image render │
                                  │ 5. PERMISSION RING SECURITY & DOMAIN FILTER            │
                                  │    ↳ Ring 1 (Read) vs Ring 2 (Shot) vs Ring 3 (Click)  │
                                  │ 6. BROWSER MEMORY SYNC [core/browser/memory_sync.py]   │
                                  │    ↳ Web -> Document Brain -> Knowledge Graph -> Memory│
                                  └───────────────────────────┬────────────────────────────┘
                                                              │
                                                              ▼
                                  ┌────────────────────────────────────────────────────────┐
                                  │                 SOVEREIGN STORAGE TIER                 │
                                  │ - `browser_sessions`: Active and historical sessions   │
                                  │ - `browser_visited_pages`: Extracted text, DOM, hashes │
                                  │ - `browser_search_history`: Search queries and URLs    │
                                  │ - `browser_research_insights`: Synthesized web findings│
                                  │ - `browser_change_events`: URL diffs and timestamps    │
                                  │ - `document_chunks_fts`: Integrated FTS5 hybrid search │
                                  │ - `knowledge_concepts`: Connected domain graph nodes   │
                                  └────────────────────────────────────────────────────────┘
```

### Multi-Agent Browser Subsystem:
1. **`BrowserAgent` (`core/agents/browser_agent.py`)**: Ephemeral worker navigating target URLs, extracting article content, and taking screenshots via Brave CDP (Permission Ring 1 & 2).
2. **`ResearchAgent` (`core/agents/researcher.py`)**: Hybrid research subagent combining local Document Brain searches with live web searches.
3. **`FactCheckerAgent` (`core/agents/fact_checker.py`)**: Subagent cross-referencing technical claims against local documents and external web sources to verify factual accuracy (`VERIFIED`, `CONTRADICTED`, `UNVERIFIED`).

### Brave Browser Integration (`core/browser/brave/`):
- Launches Brave binary with `--headless=new`, `--user-data-dir=~/.raj_os/brave_profile`, `--remote-debugging-port=9222`.
- Communicates via Chrome DevTools Protocol (CDP) WebSocket JSON-RPC over loopback.
- Strictly isolated sandbox preventing contamination of or access to personal user browser sessions.

### 8.5 Browser UI Layer (Phase 6.2.5)

The Browser Intelligence system is exposed through both CLI and REPL interfaces:

**CLI Commands:**
- `raj web search "<query>"` — Search the web via DuckDuckGo aggregator with domain trust scoring
- `raj web browse <url>` — Navigate URL via Brave Chromium CDP, extract DOM, capture screenshot, ingest to Document Brain
- `raj web research "<topic>"` — Conduct autonomous multi-source research with synthesis and insight persistence
- `raj web fact-check "<claim>"` — Verify factual claims against Document Brain and live web sources
- `raj web` / `raj web sessions` — Display browser intelligence dashboard and recent visited pages

**REPL Commands:**
- `/web [search|browse|research|fact-check]` — Browser Intelligence command group
- `/browse <url>` — Quick browse shortcut
- `/factcheck "<claim>"` — Quick fact verification shortcut

**Rich Terminal Dashboards:**
- Browser Intelligence Dashboard (visited pages, search history, research insights)
- Web Search Results Table (title, domain, trust badge, snippet)
- Browse Result Panel (URL, domain, engine, brain ingestion status, summary)
- Research Synthesis Panel (topic, confidence, key findings, sources)
- Fact Check Report Panel (claim, verdict badge, confidence, evidence, sources)

---

## 9. Milestone 6.3: Personal Life Intelligence Subsystem (`core/life/`)

The Personal Life Intelligence subsystem provides structured personal executive operating capability for RAJ OS, tracking life tasks, daily physical/cognitive context, habit streaks, calendar schedule, and strategic decisions within unified local SQLite memory.

```
                                  ┌────────────────────────────────────────────────────────┐
                                  │                 COGNITIVE ORCHESTRATOR                 │
                                  └───────────────────────────┬────────────────────────────┘
                                                              │
                                                              ▼
                                  ┌────────────────────────────────────────────────────────┐
                                  │         PERSONAL LIFE INTELLIGENCE SUBSYSTEM           │
                                  ├────────────────────────────────────────────────────────┤
                                  │ 1. LIFE TASKS ENGINE (`life_tasks`)                    │
                                  │    ↳ Categories: Career, Health, Finance, Errand, etc. │
                                  │    ↳ Energy level, priority (1-5), estimated minutes   │
                                  │ 2. DAILY CONTEXT LOGS (`daily_context`)                │
                                  │    ↳ Sleep hours, 1-10 energy rating, mood, focus areas│
                                  │ 3. HABIT & DISCIPLINE TRACKER (`habits`)               │
                                  │    ↳ Daily/weekly frequency, streaks, completion history│
                                  │ 4. CALENDAR & FOCUS BLOCKS (`calendar_events`)         │
                                  │    ↳ Scheduled appointments, focus time, attendees     │
                                  │ 5. DECISIONS & OUTCOMES JOURNAL (`decisions`)          │
                                  │    ↳ Options evaluation, rationale, confidence, reviews│
                                  └───────────────────────────┬────────────────────────────┘
                                                              │
                                                              ▼
                                  ┌────────────────────────────────────────────────────────┐
                                  │                 SOVEREIGN STORAGE TIER                 │
                                  │ - `life_tasks`: Actionable tasks and due dates         │
                                  │ - `daily_context`: Daily physical & cognitive snapshots│
                                  │ - `habits`: Behavioral routines and active streaks     │
                                  │ - `calendar_events`: Scheduled appointments & focus    │
                                  │ - `decisions`: Strategic choices, outcomes & reviews   │
                                  └────────────────────────────────────────────────────────┘
```

### 9.1 Daily Executive Routine & Cognitive Energy (Phase 6.3.2)

1. **`LifeContextEngine` (`core/life/context.py`)**:
   - Aggregates daily sleep, mood, energy ratings, pending/completed tasks, calendar meetings, and active habit routines into unified `DailyLifeSnapshot`.
   - Computes scheduled meeting minutes, total estimated task minutes, and daily density metrics.
2. **`CognitiveEnergyOptimizer` (`core/life/energy.py`)**:
   - Biometric scoring evaluating sleep quantity (8h target), subjective energy rating (1-10), and mood state.
   - Determines real-time `CircadianPhase` (`PEAK_MORNING`, `MIDDAY_STABLE`, `AFTERNOON_DIP`, `EVENING_FOCUS`, `RECOVERY_WINDDOWN`).
   - Identifies `BurnoutRisk` (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`) and outputs optimal deep-work focus windows.
3. **`ExecutiveRoutineEngine` (`core/life/routine.py`)**:
   - **Morning Briefing Generator**: Synthesizes energy scores, top priority life tasks, scheduled appointments, and daily habit checklists. Emits `MORNING_BRIEFING_TRIGGERED`.
   - **Evening Reflection Generator**: Evaluates task completions and updates habit streaks (`log_habit_completion`), calculates composite consistency score, and persists retrospective to `daily_context`. Emits `EVENING_REFLECTION_TRIGGERED`.
4. **`LifeAdvisor` (`core/life/advisor.py`)**:
   - Proactive tactical advice: Burnout warnings, streak protection reminders, decision retrospective review notifications, and strategic goal alignment gaps.
5. **`LifeMemorySync` (`core/life/memory_sync.py`)**:
   - Ingests daily reflections into `semantic_memory`, records strategic decisions with automatic Knowledge Graph concept links, and logs habit milestones (7, 14, 30+ day streaks).

### 9.2 Habit Formation Engine, Streak Evaluator & Life Task Prioritizer (Phase 6.3.3)

1. **`LifeTaskPriorityScorer` (`core/life/priority.py`)**:
   - Multi-dimensional scoring formula: Base priority ($20-100$) $\times$ Urgency multiplier (Overdue $1.5\times$, Due Today $1.35\times$, Soon $1.15\times$) $+$ Goal alignment boost ($+20.0$) $+$ Energy/Circadian match ($+15.0$ high energy in peak morning, $+15.0$ low energy in afternoon dip, $-20.0$ penalty for high energy during low energy fatigue).
   - Generates `ScoredLifeTask` with granular component breakdowns.
2. **`LifeTaskEngine` (`core/life/task_engine.py`)**:
   - Manages task querying, dynamic priority ranking, and schedule slotting (`ScheduledTaskSlot`) mapped to available focus windows without meeting conflicts.
3. **`HabitStreakEvaluator` (`core/life/streaks.py`)**:
   - Evaluates streak continuity, formation stages (`INITIATION` 1-21d, `STABILIZATION` 22-66d, `AUTOMATED` 66+d), streak health scores ($0-100$), and approaching milestones ($7, 14, 21, 30, 50, 66, 100, 365$ days).
4. **`HabitFormationEngine` (`core/life/habits_engine.py`)**:
   - Manages time-of-day habit routines (`MORNING`, `AFTERNOON`, `EVENING`, `ANYTIME`), cue-routine habit stacking suggestions, streak defense alerts, and automatic permanent memory milestone synchronization.
5. **`ExecutionPatternLearner` (`core/life/execution_memory.py`)**:
   - Analyzes longitudinal life execution history: Discovering empirical correlations between sleep duration and subjective energy/consistency, category task completion velocities, and habit discipline momentum. Automatically persists learned patterns to permanent semantic memory and Knowledge Graph concepts.

### 9.3 Decision Journaling & Retrospective Insight Engine (Phase 6.3.4)

1. **`DecisionEngine` (`core/life/decisions.py`)**:
   - Structured decision capture capturing options, rationale, confidence ($0.0-1.0$), impact level, expected outcomes, tags, and review dates.
   - Retrospective review workflow evaluating actual outcomes, process rigor ($0-100$), outcome satisfaction ($0-100$), and confidence calibration to calculate composite `DecisionQualityEvaluation` and `DecisionVerdict`.
2. **`BehavioralPatternDetector` (`core/life/patterns.py`)**:
   - Mines longitudinal execution history to identify cognitive biases (`DECISION_BIAS` overconfidence / single-option), task procrastination (`TASK_PROCRASTINATION` overdue high-priority tasks), habit momentum consolidation, and strategic goal drift.
3. **`RetrospectiveEngine` (`core/life/retrospective.py`)**:
   - Synthesizes weekly, monthly, and quarterly reports (`RetrospectiveReport`) aggregating decision quality scores, task completion rates, habit consistency, dominant behavioral patterns, key wisdom principles, and strategic adjustments.
4. **`WisdomMemorySync` (`core/life/wisdom_memory.py`)**:
   - Ingests crystallized heuristics and retrospective lessons into dedicated SQLite `wisdom_principles` table, permanent semantic memory (`StorageType.PERMANENT`), and Knowledge Graph concept nodes.
5. **Upgraded `LifeAdvisor` (`core/life/advisor.py`)**:
   - Provides evidence-based proactive guidance incorporating behavioral pattern interventions and overdue decision review notifications.

### 9.4 Life Intelligence CLI & REPL Interface Layer (Phase 6.3.5)

1. **`LifeCLIService` (`core/life/cli_service.py`)**:
   - High-level orchestration facade aggregating morning briefings, dynamically prioritized task schedules, habit streak intelligence, decision evaluations, retrospective summaries, and proactive guidance for the UI layer.
2. **`apps/cli/life_ui.py` Presentation Module**:
   - Rich terminal UI components: `print_life_morning_briefing`, `print_life_tasks_dashboard`, `print_habits_dashboard`, `print_decisions_dashboard`, `print_retrospective_dashboard`, and `print_life_advice_dashboard`.
3. **CLI & REPL Integration**:
   - CLI Subcommands: `raj life morning`, `raj life tasks`, `raj life habits`, `raj life decisions`, `raj life review`, `raj life advice`.
   - REPL Slash Commands: `/life morning`, `/life tasks`, `/life habits`, `/life decisions`, `/life review`, `/life advice`.

### 9.5 Life Intelligence Data Bootstrapping & Health Validation Layer

1. **`LifeBootstrapper` (`core/life/bootstrap.py`)**:
   - Schema health verification ensuring all 6 Life intelligence SQLite tables (`life_tasks`, `daily_context`, `habits`, `calendar_events`, `decisions`, `wisdom_principles`) exist and are active.
   - Standard daily context baseline provisioning (`ensure_daily_context`) on system initialization.
   - Idempotent starter templates provisioning for habit anchors and strategic focus tasks on fresh installations.
   - Robust empty-state messaging throughout `apps/cli/life_ui.py` providing actionable prompts for zero-data environments.

---

## 10. Sovereign Local Voice Interface Subsystem (`core/voice/`) (Phase 6.4)

### 10.1 Voice Interface Foundation (Phase 6.4.1)

1. **Architecture & Local-First Philosophy**:
   - Strictly 100% sovereign and air-gapped local execution without transmitting raw audio or synthesized transcripts to third-party cloud APIs.
   - Pipeline flow:
     $$\text{Microphone Capture} \longrightarrow \text{Local STT} \longrightarrow \text{Cognitive Orchestrator / Brain} \longrightarrow \text{Response} \longrightarrow \text{Local TTS}$$

2. **Core Components**:
   - **`MicrophoneRecorder` (`core/voice/microphone.py`)**:
     - Local 16-bit PCM WAV audio capture via `sounddevice` and macOS CoreAudio drivers.
     - Security ring assignment: `PermissionRing.RING_2` for hardware microphone access.
   - **`SpeechRecognizer` (`core/voice/speech_to_text.py`)**:
     - Multi-engine local Speech-To-Text transcriber.
     - Primary: `whisper.cpp` (Metal and AVX accelerated binary with GGML quantization).
     - Fallback: `faster-whisper` (CTranslate2 local engine).
     - Graceful mock fallback for offline automated CI and testing.
   - **`SpeechSynthesizer` (`core/voice/text_to_speech.py`)**:
     - Local Text-To-Speech engine.
     - Primary (macOS): Native system `/usr/bin/say` with selectable voice profiles (`Samantha`, `Daniel`, `Alex`).
     - Fallback: `pyttsx3` offline speech synthesizer.
   - **`VoiceEngine` (`core/voice/voice_engine.py`)**:
     - Full conversational voice pipeline coordinator.
     - Security policy: Evaluates command intent against `PermissionRing.RING_1` execution checks. Destructive commands (`delete`, `rm`, `drop`, `wipe`, `destroy`) trigger `PermissionRing.RING_4` blocks and require explicit confirmation.
   - **CLI & Diagnostic Interface**:
     - Subcommand: `raj voice test` (validates Microphone, STT, and TTS subsystems health).
     - Subcommand: `raj voice speak "<text>"` (immediate speech synthesis).

---

## 11. Natural Memory Extraction & Recall Intelligence Layer (`core/memory/`)

### 11.1 Natural Language Memory Extraction (`core/memory/extraction_service.py`)
1. **`MemoryExtractionService`**:
   - Conversational Intent Detection: Identifies explicit memory commands (`remember`, `save this`, `don't forget`, `my goal is`, `I prefer`, etc.).
   - Entity & Category Categorization: Parses statements into `IDENTITY`, `GOAL`, `PREFERENCE`, `PROJECT`, and `KNOWLEDGE` categories.
   - Storage Envelopes: Assigned `StorageType.PERMANENT` and `importance: 0.95` to protect from lifecycle decay.
   - SQLite Persistence: Inserts records into `semantic_memory` and coordinates with `GoalMemorySync` and user corrections.

### 11.2 Memory Recall & Context Injection (`core/memory/retrieval_service.py`)
1. **`MemoryRetrievalService`**:
   - Hybrid Multi-Factor Recall:
     55863\text{Relevance Score} = 0.55 \cdot \text{Lexical} + 0.25 \cdot \text{Importance} + 0.15 \cdot \text{Category Boost} + 0.05 \cdot \text{Recency}55863
   - Strict Filtering: Excludes memories with zero lexical match and zero category association, preventing context pollution.
   - Context Injection (`core/context/assembler.py`): Injects retrieved personal memories into the system prompt prior to every normal LLM turn.
   - CLI & REPL Commands:
     - `/memory search "<query>"` / `raj memory search "<query>"`: Scored memory search.
     - `/memory stats` / `raj memory stats`: Aggregated memory breakdown and health metrics.
