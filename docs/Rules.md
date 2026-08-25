# RAJ OS — Project Constitution & Development Rules

These rules represent the foundational invariants of RAJ OS. Every AI agent, contributor, and subsystem must adhere to these principles without exception.

---

## 1. Architectural Rules

1. **Single Intelligent Orchestrator Architecture**:
   - Do NOT create 10 disconnected agents, unnecessary agent-to-agent chatter, or distributed complexity.
   - Maintain one central intelligence coordinator (`CognitiveOrchestrator`) directing specialized subsystems (`memory`, `router`, `decision`, `workspace`, `skills`, `tools`).
2. **Never Break Existing Subsystems**:
   - Backward compatibility across all milestones is strictly mandatory.
   - Any refactoring must preserve existing interfaces, schemas, and test suite green status.
3. **Local-First Sovereignty & Fallback Safety**:
   - Private user data and internal memories must remain on local providers (`ollama`) whenever possible.
   - Local routing must NEVER silently fallback to external cloud providers without explicit user configuration and logging.
4. **Zero Unnecessary Dependencies**:
   - Standard library and existing lightweight packages (`pydantic`, `aiosqlite`, `httpx`, `rich`, `pytest`, `cryptography`) are preferred over bloated external frameworks.

---

## 2. Coding Standards

1. **Strict Python Type Hints**:
   - All function arguments, return types, and class attributes must have explicit type annotations.
   - Use `typing` primitives (`Optional`, `Union`, `List`, `Dict`, `Tuple`, `AsyncIterator`) and Pydantic models.
2. **Async-First Execution**:
   - All I/O operations (SQLite queries, HTTP client requests, subprocess terminal runs, filesystem operations) must be `async` and non-blocking.
3. **Documentation & Comment Integrity**:
   - Maintain docstrings on all public classes, methods, and functions.
   - Preserve existing code comments and explanations unless explicitly directed otherwise.
4. **Robust Error Handling**:
   - Handle exceptions gracefully with clean logging and informative fallback messages rather than unhandled crashes.

---

## 3. AI Agent Invariants

Before modifying any code in RAJ OS, every AI agent MUST:
1. **Inspect Before Changing**: Read and understand existing files, database schemas, and dependencies using read tools before writing code.
2. **No Blind Architectural Rewrites**: Extend and enhance existing patterns; do not arbitrarily replace working architectures.
3. **Write Tests with Every Feature**: Add corresponding unit and integration tests under `tests/unit/` and `tests/integration/` for every newly implemented subsystem.
4. **Verify Complete Test Suite**: Always execute `.venv/bin/pytest -v tests/` and ensure 100% of all unit and integration tests pass before completing a task.

An AI agent MUST NEVER:
- ❌ Delete or weaken the Permission Ring security layer.
- ❌ Bypass the `ActionProposal` protocol or execute actions directly without kernel validation.
- ❌ Disable the SQLite transaction undo journal.
- ❌ Silently route local private prompts to third-party cloud endpoints.

---

## 4. Security & Safety Rules

1. **The AI Never Directly Executes Actions**:
   - The AI only proposes structured `ActionProposal`s. The Kernel and Security Policy Engine decide execution permission.
2. **Permission Rings Enforcement**:
   - **RING_0**: Internal cognitive reasoning, memory inspection (Auto Approve).
   - **RING_1**: Read-only operations (`filesystem.read`, health checks) (Auto Approve).
   - **RING_2**: Local workspace changes (`filesystem.write`, local terminal commands) (Pre-snapshot + Journal + Log).
   - **RING_3**: External network and API communications (Confirm + Audit Log).
   - **RING_4**: Root, destructive, or irreversible OS commands (Explicit User Confirmation required).
3. **Shell Execution Security**:
   - Terminal execution MUST use `asyncio.create_subprocess_exec` with `shell=False`.
   - Strictly reject pipes (`|`), redirects (`>`, `>>`), command chaining (`&&`, `;`), command substitutions (`$( )`), and path traversal (`../`).
   - Limit execution to strict whitelisted binaries: `python`, `pip`, `git`, `pytest`, `ls`, `cat`, `mkdir`, `echo`.
   - Enforce a strict 30-second timeout on all subprocess execution.
4. **Transactional Undo Guarantee**:
   - All file modifications must record a `before_hash` snapshot in `transaction_journal` before modification to enable instant 1-command rollback.
