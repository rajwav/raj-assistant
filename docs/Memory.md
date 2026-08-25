# RAJ OS Development Memory

## Current Version

**RAJ OS v0.1.0**


## Completed Milestones

### 1. Foundation Layer
- Kernel
- SQLite memory
- Router

### 2. Autonomous Brain
- Cognitive Orchestrator
- Task Planner
- Action Proposal System
- Permission Rings

### 3. Execution Layer
- Filesystem tools
- Terminal sandbox
- Undo journal

### 4. Intelligence Layer
- Provider health
- Ollama local models
- Gemini integration
- Adaptive routing

### 5. Personal Intelligence & Executive Assistant (Phase 5 Complete) ✅
- Goal Intelligence & Strategic Alignment (`core/goals/`)
- Concept Knowledge Brain & Spaced Repetition (`core/knowledge/`)
- Executive Daily Planner & Morning Briefings (`core/planning/`)
- Single-Orchestrator Multi-Agent Delegation (`core/agents/`)
- Autonomous Background Intelligence Layer (`core/autonomy/`)


## Current Architecture Decisions

- Local-first sovereign AI architecture
- Single Intelligent Brain / Central Orchestrator invariant
- Ephemeral worker subagents bounded by Permission Rings
- Decoupled in-process Autonomy Event Mesh & Scheduler
- SQLite as unified persistent memory with WAL mode
- Human-safe automation with instant 1-command rollback


## Current Local Models

### Ollama:

- **`qwen2.5:3b`**
  - **Purpose**: Fast responses, lightweight tasks, low-latency conversational queries.
- **`qwen2.5:7b`**
  - **Purpose**: Deep reasoning, architectural synthesis, coding tasks, and private data handling.


## Current Hardware

- **Machine**: Apple Silicon Mac (M-Series ARM64)
- **Acceleration**: Metal GPU acceleration enabled (Local inference)


## Test Status

- **257/257 Unit, Integration & Capability Tests Passing**


## Active Milestone

### Natural Language Memory Recall Intelligence Layer (Completed ✅)
- Service: `MemoryRetrievalService` (`core/memory/retrieval_service.py`).
- Recall Pipeline: Multi-factor ranking combining lexical/token overlap, explicit importance score, category semantic alignment, and recency decay.
- Context Injection: Automatically retrieves and injects high-priority personal context into the system prompt prior to every normal LLM turn.
- Noise Filtering: Strictly excludes unrelated memories and noise.
- CLI & REPL Commands:
  - `/memory search "<query>"` & `raj memory search "<query>"`: Scored memory search with category, confidence, and keyword badges.
  - `/memory stats` & `raj memory stats`: Aggregated memory breakdown by storage type and category.

### Natural Language Memory Extraction & Intent Pipeline (Completed ✅)
- Service: `MemoryExtractionService` (`core/memory/extraction_service.py`).
- Natural Language Triggers: `remember`, `save this`, `don't forget`, `my goal is`, `I prefer`.
- Categorization: Automatic detection of `IDENTITY`, `GOAL`, `PREFERENCE`, `PROJECT`, and `KNOWLEDGE` memories.
- Persistence: Permanent storage in `semantic_memory` and SQLite tables with instant user confirmation.

### Phase 6: External World Interface Evolution (v0.3.0)
- **Milestone 6.1**: Personal Document Intelligence Brain (`core/documents/` - Completed ✅)
  - Subsystems: Multi-format parsers (PDF, DOCX, MD, CSV, JSON, Code), Semantic Chunker, SQLite FTS5 search, Hybrid Embeddings.
  - Subagent: `DocumentAnalystAgent` (`core/agents/document_analyst.py`).
  - Security & Watcher: Sensitive data detector (`core/documents/security.py`) & Lifecycle watcher (`core/documents/watcher.py`).
  - CLI & REPL: `raj doc index/search/ask`, `raj docs`, `/doc`, `/docs`.
- **Milestone 6.2**: Autonomous Browser Intelligence (`core/browser/` - Completed ✅)
  - **Milestone 6.2.1**: Browser Intelligence Storage Foundation (Completed ✅)
  - **Milestone 6.2.2**: Browser Engine, DOM Extractor & Web Search Aggregator (Completed ✅)
  - **Milestone 6.2.3**: Screenshot Capture, Web Security & Lifecycle Watcher (Completed ✅)
  - **Milestone 6.2.4**: Brave Browser CDP & Browser Brain Integration (Completed ✅)
    - Subsystem: `core/browser/brave/` (`BraveBrowserDriver` with isolated sandbox profile & CDP control).
    - Pipeline: `BrowserMemorySync` (Web $\rightarrow$ Document Brain FTS5 $\rightarrow$ Knowledge Graph $\rightarrow$ Semantic Memory).
    - Agents: `BrowserAgent` (`core/agents/browser_agent.py`), `FactCheckerAgent` (`core/agents/fact_checker.py`).
  - **Milestone 6.2.5**: Browser CLI & REPL UI (Completed ✅)
    - CLI: `raj web search/browse/research/fact-check`, `raj web sessions`
    - REPL: `/web`, `/browse`, `/factcheck`
    - Rich Dashboards: Search table, browse panel, research synthesis, fact check report, browser overview.
- **Milestone 6.3**: Personal Life Intelligence Subsystem (`core/life/` - Completed ✅)
  - **Milestone 6.3.1**: Personal Life Storage Foundation (Completed ✅)
  - **Milestone 6.3.2**: Daily Executive Routine Integration & Cognitive Energy Optimizer (Completed ✅)
  - **Milestone 6.3.3**: Habit Formation Engine, Streak Evaluator & Life Task Prioritizer (Completed ✅)
  - **Milestone 6.3.4**: Decisions Journaling & Retrospective Insight Engine (Completed ✅)
  - **Milestone 6.3.5**: Life Intelligence CLI & REPL UI Layer (Completed ✅)
- **Milestone 6.4**: Sovereign Local Voice Interface (`core/voice/` - Active 🎯)
  - **Milestone 6.4.1**: Local Voice Interface Foundation (Completed ✅)
    - Subsystem: `core/voice/` (`models.py`, `microphone.py`, `speech_to_text.py`, `text_to_speech.py`, `voice_engine.py`, `__init__.py`).
    - Engines: `MicrophoneRecorder` (Ring 2), `SpeechRecognizer` (`whisper.cpp` / `faster-whisper`), `SpeechSynthesizer` (macOS `say` / `pyttsx3`), `VoiceEngine` (Voice $\rightarrow$ STT $\rightarrow$ Brain $\rightarrow$ Response $\rightarrow$ TTS).
    - Security: Permission Ring 2 for microphone, Ring 1 confirmation for command execution, Ring 4 interception for destructive commands.
    - CLI: `raj voice test`, `raj voice speak "<text>"`.
  - **Milestone 6.4.2**: Real-time Audio Streamer, Voice Activity Detector (VAD) & Wake-Word Listener (Next 🎯)
  - **Milestone 6.4.3**: Hands-free Conversational Execution Loop & REPL Audio Mode
- **Milestone 6.5**: Vision & Screen Understanding (`core/vision/`)
- **Milestone 6.6**: Native Device & macOS Control Bridge (`core/device/`)

