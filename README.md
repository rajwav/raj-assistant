# ⚡ RAJ Assistant

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Tests Passing](https://img.shields.io/badge/tests-266%20passed-brightgreen.svg)](tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub Repository](https://img.shields.io/badge/GitHub-rajwav%2Fraj--assistant-blue.svg)](https://github.com/rajwav/raj-assistant)

> **A local-first personal AI assistant with persistent memory, web research, document intelligence, multi-provider LLM support, and permission-controlled local actions.**

---

## 📖 What is RAJ Assistant?

RAJ Assistant is a local-first, command-line personal AI assistant designed for developers and builders who need a persistent conversational workspace. Instead of treating every conversation as an isolated session, it maintains a local SQLite database of your personal facts, long-term goals, and technical preferences.

The project combines conversational reasoning with local document ingestion, structured web research, and a 5-tier permission system for local system operations.

### Local vs. External Architecture Boundary

RAJ Assistant maintains an explicit boundary between what runs on your machine and what connects externally:

* **Local Components**:
  * Persistent memory storage and search via SQLite WAL mode (`~/.raj/raj_memory.db`).
  * Document parsing and local FTS5 indexing for PDFs, markdown notes, code files, and CSVs.
  * 5-tier Permission Ring security engine, audit logs, and transaction rollback journals.
  * Local workspace analyzer, task prioritization, and life intelligence routines.
  * Local voice fallback engines (macOS `say`, optional local whisper/faster-whisper STT).

* **External / Optional Components**:
  * Cloud LLM reasoning APIs (Google Gemini, Anthropic Claude, OpenAI).
  * Local LLM inference endpoints (Ollama).
  * Web search connectivity and browser DOM extraction for web research.

---

## 🎯 Why It Exists

Standard AI chat tools lose context across sessions, separate memory from local tooling, and force developers to manually switch between terminal commands, browser windows, document viewers, and chat interfaces.

RAJ Assistant bridges these workflows into a single CLI tool while ensuring your personal memory, execution journals, and documents remain stored locally on your machine.

---

## 📊 Capabilities & Implementation Status

| Capability | What It Does | Status |
| :--- | :--- | :--- |
| **Conversational AI** | Natural-language chat and streaming responses via configured LLM providers | **Working** |
| **Persistent Memory** | Detects and stores explicit user facts, goals, and preferences in local SQLite | **Working** |
| **Memory Retrieval** | Recalls relevant stored facts and injects them into LLM prompt context | **Working** |
| **Web Research** | Queries search sources, extracts text, and returns structured findings with sources | **Working** |
| **Document Intelligence** | Ingests PDFs, code, markdown, and text files; supports local hybrid keyword search | **Working** |
| **Life & Task Intelligence** | Task prioritization, morning briefings, habit streak logging, and retrospectives | **Working** |
| **Local Action Gateway** | Sandboxed command execution governed by Permission Rings and transaction journals | **Working** |
| **Multi-Provider LLM** | Cloud (Gemini, Claude, OpenAI) and local (Ollama) with automatic health-based fallback | **Provider-dependent** |
| **Voice Interface** | Local macOS `say` TTS and optional `whisper.cpp`/`faster-whisper` STT | **Partial / Platform-dependent** |

---

## 📸 Screenshots

### Main Assistant
![Main Assistant](docs/screenshots/01_main_assistant.png)

### Cognitive Memory Dashboard
![Cognitive Memory Dashboard](docs/screenshots/02_memory_dashboard.png)

### Autonomous Web Research
![Autonomous Web Research](docs/screenshots/03_web_research.png)

### System Architecture & Runtime
![System Architecture & Runtime](docs/screenshots/04_system_architecture.png)

### Health & Capability Status
![Health & Capability Status](docs/screenshots/05_health_status.png)

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    User([User]) --> CLI[RAJ Assistant CLI]
    CLI --> Router[Cognitive Intent Router]

    Router --> LLM[LLM Provider Gateway\nGemini / Claude / OpenAI / Ollama]
    Router --> Mem[Memory Engine\nSQLite WAL + Retrieval]
    Router --> Web[Web Research\nSearch + Page Parser]
    Router --> Docs[Document Brain\nParsers + FTS5 Search]
    Router --> Life[Life Intelligence\nTasks, Habits, Briefings]
    Router --> Act[Action Orchestrator\nSandboxed Execution]

    Act --> Security[Permission Ring Engine\nRing 0 to Ring 4]
    Security --> System[(Local System & Workspace)]
```

### Core Subsystems

* **Cognitive Router (`core/router/`)**: Inspects query intent, verifies provider health, and routes requests to the optimal available model (e.g. Gemini, Claude, Ollama, or local fallback).
* **Memory Lifecycle (`core/memory/`)**: Extracts explicit intents (`remember...`, `save this...`, `my goal is...`), assigns categories (`IDENTITY`, `GOAL`, `PREFERENCE`, etc.), and persists them in SQLite with recency and importance ranking.
* **Web Engine (`core/browser/`)**: Fetches search results and web content, generating structured research notes linked to source URLs.
* **Document Brain (`core/documents/`)**: Parses supported formats (PDF, DOCX, Markdown, Code, CSV, JSON) and indexes chunks for retrieval.
* **Security & Action Gateway (`core/security/`, `core/tools/`)**: Validates system commands against permission rings, blocking path traversals, unapproved binaries, and destructive operations without user confirmation.

---

## 🧠 Memory Architecture

RAJ Assistant treats memory as a first-class citizen. Rather than relying on transient conversational history, explicit memory commands are extracted and written directly to local SQLite tables before reaching the LLM prompt layer:

```text
User Input: "remember that I want to build InnoSphere"
   │
   ▼
MemoryExtractionService (Intent & Entity Detection)
   │
   ▼
Category Classification (e.g., GOAL, Importance: 0.90, Storage: PERMANENT)
   │
   ▼
SQLite Persistence (semantic_memory table in WAL mode)
   │
   ▼
Future Query Assembly (ContextAssembler retrieves top-k relevant memories)
```

### Real Example

```text
Raj ❯ remember that I want to build InnoSphere

🧠 Saved to memory
Category: GOAL
Memory: I want to build InnoSphere
Storage: Permanent
```

When you later ask a question such as *"What projects should I focus on?"*, relevant memories are automatically injected into the conversation context.

---

## 🌐 Web Research

When you request research on a topic, the assistant triggers the dedicated research workflow:

```text
Research Query ──▶ Search Query Execution ──▶ Content Extraction ──▶ Structured Synthesis with Source Attribution
```

```text
Raj ❯ research the latest humanoid robotics developments

🔬 RAJ OS AUTONOMOUS WEB RESEARCH SYNTHESIS
Topic: the latest humanoid robotics developments
Confidence Score: 85%  │  Sources Consulted: 5
Key Findings:
  1. Actuator Dynamics: High-torque electric motors replacing hydraulics.
  2. Foundation Models: Vision-Language-Action (VLA) architectures.
Sources Consulted:
  • https://en.wikipedia.org/wiki/...
```

> **Note on Verification**: Source attribution and structured retrieval are used to reduce unsupported claims; LLM output should still be independently verified for critical decisions.

---

## 🛡️ Security Model

Local actions and tool executions are regulated by a 5-tier Permission Ring model:

| Ring | Scope | Operations | Default Policy |
| :--- | :--- | :--- | :--- |
| **Ring 0** | Internal Reasoning | Memory queries, state inspection, planning | Auto-Approved |
| **Ring 1** | Read-Only | File reading, environment checks, status probes | Auto-Approved |
| **Ring 2** | Local Workspace | Workspace file writes, project scaffolding | Logged & Approved |
| **Ring 3** | Network / External | External API calls, outbound HTTP requests | Logged & Audited |
| **Ring 4** | OS & Destructive | File deletion, system configuration, destructive commands | **Explicit Confirmation Required** |

For reversible file changes, an audit journal records transaction IDs and before/after hashes to support rollbacks.

---

## ⚙️ Installation

### 1. Prerequisites
* Python `>= 3.11`
* Git

### 2. Setup

```bash
# Clone the repository
git clone https://github.com/rajwav/raj-assistant.git
cd raj-assistant

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install in editable mode
pip install -e .
```

### 3. Environment Configuration

```bash
# Copy example configuration template
cp .env.example .env
```

Edit `.env` to configure your keys:

```bash
# Primary Cloud LLM Provider (Google Gemini)
GEMINI_API_KEY=your_gemini_api_key_here

# Optional Alternative Cloud Providers
ANTHROPIC_API_KEY=your_anthropic_api_key_here
OPENAI_API_KEY=your_openai_api_key_here

# Optional Local LLM Endpoint (Ollama)
OLLAMA_BASE_URL=http://localhost:11434

# Data Directory (Defaults to ~/.raj)
# RAJ_DATA_DIR=~/.raj
```

> **Important**: Never commit `.env` or personal API keys. `.env` is excluded in `.gitignore`.

---

## 🚀 Quick Start

Launch the interactive assistant:

```bash
raj
```

### Common Interactions

**1. Everyday Chat & Planning**
```text
Raj ❯ help me plan today's work
Jarvis ❯ Here is a recommended execution schedule based on your active goals...
```

**2. Save Permanent Memory**
```text
Raj ❯ remember that I want to build InnoSphere
🧠 Saved to memory
Category: GOAL
Memory: I want to build InnoSphere
Storage: Permanent
```

**3. Recall Stored Memory**
```text
Raj ❯ what do you remember about my goals?
Jarvis ❯ You have 1 permanent strategic goal recorded: building InnoSphere.
```

**4. Autonomous Web Research**
```text
Raj ❯ research the latest humanoid robotics developments
🔬 RAJ OS AUTONOMOUS WEB RESEARCH SYNTHESIS
...
```

**5. System Health Check**
```bash
raj status
```
```text
RAJ ASSISTANT
──────────────────────────────────────
LLM            ✓ Gemini (Cloud)
Memory         ✓ SQLite (Active)
Web            ✓ Available
Documents      ✓ Available
Voice          ✓ Available
Security       ✓ Active (Ring 0-4)
──────────────────────────────────────
Status: READY
```

---

## 🕹️ Command Reference

### Interactive Slash Commands

| Command | Purpose |
| :--- | :--- |
| `/help` | Display interactive command reference |
| `/status` | Inspect assistant readiness and service health |
| `/memory` | Open Cognitive Memory Dashboard (`/memory search <q>` or `stats`) |
| `/research <topic>` | Conduct structured multi-source web research |
| `/tasks` | View prioritized tasks and energy schedule |
| `/life <subcmd>` | Access personal routines (`morning`, `tasks`, `habits`, `review`) |
| `/doc <index\|search>` | Ingest and query Document Brain |
| `/clear` | Clear terminal screen |
| `/exit` | Graceful shutdown |

### CLI Subcommands

| CLI Command | Purpose |
| :--- | :--- |
| `raj` / `raj start` | Launch interactive assistant REPL |
| `raj status` | Output subsystem health diagnostic table |
| `raj memory` | Display memory dashboard (or `raj memory search "<q>"`) |
| `raj web research "<topic>"` | Run standalone web research from terminal |
| `raj life morning` | Display morning briefing and pacing recommendation |
| `raj life tasks` | View prioritized task list |
| `raj doc index <path>` | Index a document or folder into Document Brain |
| `raj doc search "<query>"` | Search indexed local documents |
| `raj voice test` | Test microphone, STT, and TTS subsystems |
| `raj --help` | Display CLI help menu |

---

## 🧪 Testing

Run the full automated test suite:

```bash
# Run all unit, integration, and scenario tests
pytest -v tests/
```

**Current Verification**: **266 passed tests** covering memory extraction, cognitive routing, document indexing, web research synthesis, permission enforcement, and recovery routines.

---

## 📁 Project Structure

```text
raj-assistant/
├── apps/                 # CLI entry points and Rich terminal UI
│   └── cli/              # Main REPL, dashboard renderers, and formatters
├── core/                 # Core assistant subsystems
│   ├── browser/          # Web search, DOM extraction, and research engine
│   ├── context/          # Context assembler, dynamic budgeting, and persona
│   ├── documents/        # File parsers, chunking, indexing, and FTS5 search
│   ├── life/             # Routines, morning briefings, habits, and tasks
│   ├── memory/           # SQLite database, extraction, and retrieval services
│   ├── router/           # Cognitive router, provider health, and fallback cascade
│   ├── security/         # Permission rings, security scanners, and policies
│   ├── tools/            # Sandboxed terminal executor and transaction journal
│   └── voice/            # Speech-to-Text and Text-to-Speech engines
├── docs/                 # Architectural specifications and design records
├── tests/                # Unit, integration, and capability test suites
│   ├── integration/      # End-to-end reasoning and tool workflow tests
│   └── unit/             # Subsystem-specific test files
├── .env.example          # Environment configuration template
├── pyproject.toml        # Build configuration and dependencies
├── requirements.txt      # Python dependencies list
├── Makefile              # Helper build and test recipes
├── LICENSE               # MIT License
└── README.md             # Project documentation
```

---

## 🗺️ Roadmap

### Working Today (v1.0)
* [x] Persistent SQLite memory with explicit natural intent extraction and retrieval.
* [x] Multi-provider LLM support with graceful health fallback (Gemini, Claude, OpenAI, Ollama).
* [x] Autonomous web research with structured source attribution.
* [x] Local document indexing and hybrid search (PDF, DOCX, Code, MD, CSV, JSON).
* [x] 5-tier Permission Ring system with transaction rollback journals.
* [x] Executive life intelligence (morning briefings, task prioritization, habit streaks).

### Planned
* [ ] Multi-turn interactive terminal tool execution with step-by-step confirmation prompts.
* [ ] Native local embedding model support for semantic vector search alongside FTS5.
* [ ] Expanded voice integration for Linux / Windows environments.
* [ ] Extended export and sync options for external calendars and task backends.

---

## ⚠️ Known Limitations

* **External Provider Availability**: If using cloud providers (Gemini, Anthropic, OpenAI), an active internet connection and valid API key are required. If providers fail or are unconfigured, the assistant falls back to offline status notifications or local Ollama instances if running.
* **Voice Subsystem**: TTS defaults to macOS `say` and STT prefers `whisper.cpp`. Windows/Linux systems require `pyttsx3` and local whisper dependencies installed separately.
* **Local Action Boundaries**: The permission engine blocks destructive patterns and unapproved binaries, but terminal commands that modify external system state should always be reviewed before execution.
* **Model Accuracy**: Web summaries and reasoning outputs depend on the underlying LLM; critical technical and financial decisions should always be verified against primary sources.

---

## 🤝 Contributing

Contributions are welcome. Please follow these guidelines:

1. **Fork** the repository and create a feature branch (`git checkout -b feature/my-feature`).
2. Ensure any new dependencies or configuration changes are documented in `.env.example` and `pyproject.toml`.
3. Add unit tests for new functionality under `tests/unit/`.
4. Run the full test suite (`pytest -v tests/`) to ensure all tests pass.
5. Submit a **Pull Request** with a clear explanation of your changes.

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
