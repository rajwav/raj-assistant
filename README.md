# ⚡ RAJ Assistant v1.0

> **A simple, genuinely useful, deploy-ready personal AI assistant.**

RAJ Assistant is a local-first personal AI assistant built for builders, developers, and thinkers. It gives you persistent personal memory, honest LLM connectivity, fast web research, document intelligence, and safe local task execution without cloud vendor lock-in.

---

## 🎯 What RAJ Assistant Does

1. **Conversational Assistant & Reasoning**: Everyday chat, planning, coding guidance, and advice powered by modern LLMs (Google Gemini, Anthropic Claude, OpenAI, or local Ollama).
2. **Persistent Cognitive Memory**: Remembers your identity, long-term goals, project details, and preferences across sessions in an encrypted local SQLite database.
3. **Autonomous Web Research**: Directly investigates topics, queries web search, and provides structured findings with sources without hallucinating.
4. **Document Brain**: Indexes and answers questions over local PDFs, code files, and markdown notes.
5. **Safe Local Action Execution**: Governed by a 5-tier Permission Ring model with atomic writes and transaction rollback journals.

---

## 🏗️ High-Level Architecture

```text
┌────────────────────────────────────────────────────────┐
│               RAJ Assistant CLI (raj)                  │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│             Cognitive Core & Intent Router             │
├────────────────────┬───────────────────┬───────────────┤
│ 🧠 Memory Engine   │ 🌐 Web Research   │ 🤖 LLM Router │
│ - SQLite Database  │ - WebSearchEngine │ - Gemini      │
│ - Identity Profile │ - Brave CDP DOM   │ - Ollama      │
│ - Goal Hierarchy   │ - Brain Sync      │ - Claude      │
└────────────────────┴───────────────────┴───────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│           Security & Permission Ring Engine            │
│  Ring 0: Read-only  │  Ring 1: Safe Read  │  Ring 4: OS │
└────────────────────────────────────────────────────────┘
```

---

## 🚀 Installation & Quick Start

### 1. Prerequisites
- Python `>= 3.11`
- Git

### 2. Setup

```bash
# 1. Clone repository
git clone https://github.com/raj/raj-os.git
cd "RAJ OS"

# 2. Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install package
pip install -e .
# Or via requirements.txt:
# pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
```

### 3. Configure API Keys

Edit `.env`:

```bash
# Primary Cloud Provider
GEMINI_API_KEY=your_actual_gemini_api_key_here

# Optional Alternative Providers
ANTHROPIC_API_KEY=your_anthropic_api_key_here
OPENAI_API_KEY=your_openai_api_key_here

# Local Ollama endpoint (Optional)
OLLAMA_BASE_URL=http://localhost:11434
```

---

## 💬 Usage Examples

Simply launch the assistant:

```bash
raj
```

### Natural Conversations

```text
Raj ❯ hi
Jarvis ❯ Hello Raj! How can I assist you with your projects today?

Raj ❯ what should I work on tonight?
Jarvis ❯ 🎯 Recommended Focus:
1. Continue building the perception module for InnoSphere (90 mins).
Reason: Highest alignment with your life goal and current milestone.
```

### Permanent Memory

```text
Raj ❯ remember that I want to build InnoSphere

🧠 Saved to memory
Category: GOAL
Memory: I want to build InnoSphere
Storage: Permanent

Raj ❯ remember my birthday is 28/11/2004

🧠 Saved to memory
Category: IDENTITY
Memory: My birthday is 28/11/2004
Storage: Permanent

Raj ❯ what do you remember about me?
```

### Autonomous Web Research

```text
Raj ❯ research the latest humanoid robotics developments

🔬 RAJ OS AUTONOMOUS WEB RESEARCH SYNTHESIS
Topic: the latest humanoid robotics developments
Confidence Score: 85%  │  Sources Consulted: 5
...
```

---

## 🕹️ Available Commands

Within the interactive assistant or directly from your terminal:

| Interactive Command | CLI Command | Description |
| :--- | :--- | :--- |
| `/help` | `raj --help` | Show command reference |
| `/status` | `raj status` | Check LLM, Memory, Web, and Security health |
| `/memory` | `raj memory` | Open Cognitive Memory Dashboard |
| `/research <topic>` | `raj web research <q>` | Conduct autonomous multi-source web research |
| `/tasks` | `raj life tasks` | View prioritized tasks and energy schedule |
| `/life <subcmd>` | `raj life morning` | Personal routines (morning, tasks, habits, review) |
| `/doc <index\|search>`| `raj doc index <path>` | Ingest and query Document Brain |
| `/exit` | — | Gracefully exit assistant |

---

## 🛡️ Security & Privacy

- **Local-First**: All memories, sessions, and telemetry are stored in an encrypted local SQLite database (`~/.raj/raj_memory.db`).
- **No Secret Leakage**: API keys and environment variables are strictly loaded from `.env` and never committed or transmitted.
- **Permission Rings**: System actions are constrained by 5 security tiers (Ring 0 to Ring 4). Destructive operations (such as file deletions or system commands) always require explicit confirmation.
- **Transactional Undo**: Modifications record before/after snapshots for instant rollback.

---

## 🧪 Testing

Run the automated test suite:

```bash
# Run all tests
.venv/bin/pytest -v tests/

# Run core product scenario tests
.venv/bin/pytest -v tests/unit/test_assistant_product.py
```

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
