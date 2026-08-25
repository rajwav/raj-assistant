# RAJ OS — Product Requirements Document (PRD)

## 1. Product Overview

- **Product Name**: RAJ OS (Personal Intelligence Operating System / PIOS)
- **Status**: Phase 5 Architecture Evolution (Core Engine v0.1.0 Stable $\rightarrow$ v0.2.0 Personal Intelligence OS)
- **Primary Paradigm**: Local-First, Sovereign Cognitive Computing, Single-User High Agency

---

## 2. Vision & Philosophy

RAJ OS is not merely a developer coding assistant; it is a **sovereign Personal Intelligence Operating System (PIOS)**. It acts as an autonomous cognitive copilot and executive brain managing:

1. **Strategic Goals & Roadmaps**: Tracking multi-horizon goals (startups, physical health, skill acquisition, financial independence) and aligning daily actions with long-term priorities.
2. **Accelerated Learning & Knowledge Synthesis**: Continuous concept extraction, spaced repetition, literature analysis, and procedural skill generation.
3. **Multi-Project Management**: Unified understanding across all codebases, repositories, ventures (e.g., InnoSphere), and personal initiatives.
4. **Knowledge & Long-Term Memory**: Structured SQLite graph of personal principles, factual knowledge, user preferences, and episodic history with exponential decay retention.
5. **Personal Decision Intelligence**: Multi-criteria fit scoring balancing technical quality, founder velocity, mental bandwidth, and capital efficiency.
6. **Ambient Daily Planning & Executive Routine**: Morning briefings, proactive daily prioritization, task batching, and evening reflection.
7. **Autonomous Automation & System Tooling**: Sandboxed terminal tasks, filesystem automation, undo journals, and background monitors.
8. **Specialized Multi-Agent Subsystems**: Single-orchestrator coordinator deploying isolated subagents (e.g., Research Agent, Code Reviewer Agent, Daily Briefing Agent) under strict permission rings.

---

## 3. Problem Statement

Modern individuals and technical founders juggle fractured tools: task managers (Todoist/Notion), notes (Obsidian), conversational LLMs (ChatGPT/Claude), IDE copilots (Cursor), and terminal scripts. 

These disconnected tools suffer from:
1. **Context Fragmentation**: Notes do not talk to the terminal; the coding assistant doesn't know active business goals; task managers lack reasoning capabilities.
2. **Zero Executive Synthesis**: No system connects today's 30-minute terminal task to a 6-month startup launch goal.
3. **No Sovereign Long-Term Memory**: Cloud assistants reset state between sessions, leak personal thoughts to remote servers, and offer zero persistent procedural memory.
4. **Lack of Transactional Safety**: AI agents either operate in read-only mode or run unconstrained with risky root permissions.

---

## 4. Target User Profile

- **Primary User**: **Raj** — AI Systems Architect, Founder & Developer building autonomous AI systems and InnoSphere.
- **Characteristics**: Fast executor, high bias for action, deep technical standards, founder-mode operator, prefers local-first sovereignty over cloud dependencies.
- **Future Users**: Technical entrepreneurs, solo founders, deep-tech researchers, and engineering leaders needing a unified personal cognitive operating system.

---

## 5. Core Feature Matrix

### Tier 1: System Foundation & Safety (v0.1.0 Active)
- **Cognitive Memory Engine**: 8-category memory classification, exponential decay, user overrides, and SQLite storage.
- **Adaptive Cognitive Router**: Local Ollama (Metal GPU, 3B fast / 7B complex) + Cloud Native providers with empirical performance learning.
- **Security & Sandboxed Execution**: 5 Permission Rings, transactional undo journal, atomic filesystem writers, non-shell terminal sandbox with 30s timeout.

### Tier 2: Personal Intelligence & Workspace (v0.1.0 Active)
- **Workspace Intelligence**: Codebase scanner, framework/database discovery, layered architecture analyzer, git analyzer.
- **Skill Learning Engine**: Workflow pattern extraction, trigger matching, and procedural memory sync.
- **Personal Decision Intelligence**: Personal Fit Score formula calculating technical quality, goal alignment, and constraints fit.
- **Self Identity & Reflection**: Identity intent detection, weighted memory retrieval, structured identity context builder.

### Tier 3: Personal Intelligence OS (v0.2.0 Active)
- **Daily Executive Planning (`core/planning/`)**: Morning briefing generator, priority scheduler, task batching, and evening reflection recorder.
- **Continuous Knowledge & Learning (`core/knowledge/`)**: Concept graph, topic extraction, spaced review prompts, and technical notes summarizer.
- **Multi-Goal Alignment (`core/goals/`)**: Milestone hierarchy, goal progress scoring, blocker diagnosis, and alignment checker.
- **Multi-Agent Task Delegation (`core/agents/`)**: Specialized ephemeral subagents (Researcher, Learning Coach, System Auditor) orchestrated by the single Cognitive Orchestrator under Permission Rings.
- **Autonomous Background Intelligence (`core/autonomy/`)**: Safe event-driven operating layer, background scheduler, morning/evening/health jobs, trigger engine, and SQLite notifications.

### Tier 4: Phase 6 Evolution (v0.3.0 External World Interface & Multimodal OS)
- **Personal Document Intelligence Brain (`core/documents/` - Milestone 6.1 Active)**: Multi-format parser (PDF, DOCX, Markdown, CSV, JSON, Code, Notes), recursive semantic chunker, SQLite FTS5 BM25 search, hybrid embedding vector tier, `DocumentAnalystAgent`, document lifecycle watcher, and sensitive data detection.
- **Browser Intelligence (`core/browser/`)**: Autonomous headless navigation, DOM element parser, structured web research scraper, screenshot capture, and web action proposals.
- **Local Voice Interface (`core/voice/`)**: Ultra-low-latency Apple Silicon Metal STT (Whisper), natural local speech synthesis (TTS), wake-word listener, and conversational voice loop.
- **Vision & Screen Understanding (`core/vision/`)**: Multi-display screenshot capture, visual UI element OCR, visual architecture diagram parsing, and UI mockup-to-code synthesis.
- **Device & macOS Control (`core/device/`)**: Native macOS notification bridge, system clipboard integration, calendar/reminders sync, and application launch management under Permission Ring boundaries.

---

## 6. Success Metrics & Invariants

1. **Alignment Fidelity**: $>90\%$ of generated daily recommendations directly map to active strategic goals.
2. **Context Cohesion**: 100% of reasoning queries synthesize user identity, active projects, and memory history.
3. **Zero Security Breaches**: 0 unauthorized filesystem writes, web submissions, or unapproved terminal executions outside Permission Rings.
4. **Sovereign Privacy**: 100% of personal memory, journal reflections, voice audio, and private data processed locally without external leakage.
5. **Architectural Backward Compatibility**: 100% test passing rate across all milestones without regressions.
