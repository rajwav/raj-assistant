# RAJ OS Changelog

All notable changes, architectural milestones, and stability guarantees for RAJ OS will be documented in this file.

---

# RAJ OS v0.1.0 (Stability Snapshot)

**Release Date**: August 2026  
**Git Tag**: `v0.1.0-stable`  
**Status**: Stable & Verified (81/81 Automated Tests Passing)

---

## Major Features

- **Cognitive Orchestrator**: High-agency central coordinator handling intent classification (`INFO_ONLY`, `PLAN_ONLY`, `ACTION_PROPOSAL`), DAG goal planning, and skill workflow execution.
- **Memory Engine**: 8-category classification (Identity, Preference, Goal, Project, Knowledge, Procedural, Temporary, Ignore), exponential decay retention, user overrides, and SQLite permanent persistence.
- **Reflection System**: Self-identity synthesis, intent detection, and retrospective reasoning for user vision, active goals, and past decisions.
- **Decision Intelligence**: Multi-dimensional Personal Fit Score evaluating technical quality, goal alignment, and constraints fit while penalizing unnecessary architectural complexity.
- **Workspace Intelligence**: Automated directory scanner, framework/database discovery, layered architecture analyzer, git status tracking, and workspace health monitoring.
- **Skill Learning Engine**: Automatic multi-step workflow pattern extractor ($\ge 3$ occurrences), semantic trigger matcher, and procedural memory synchronization.
- **Filesystem Execution**: Atomic file writing, directory creation, safe file reading, and pre-modification rollback snapshots.
- **Sandboxed Terminal**: Non-shell subprocess execution with 30s timeout, strict command whitelisting (`python`, `pip`, `git`, `pytest`, `ls`, `cat`, `mkdir`, `echo`), and path traversal defense.
- **Provider Routing**: Empirical performance learning, Apple Silicon Metal GPU acceleration detection, local Ollama model tiering (`qwen2.5:3b` vs `qwen2.5:7b`), and native Cloud routing (Gemini, Claude).

---

## Architecture Guarantees

1. **Permission Controlled Execution**: 5-tier Permission Rings (Ring 0 to Ring 4). The AI proposes; the Kernel authorizes.
2. **SQLite Persistent Memory**: All state, sessions, goals, skills, telemetry, and permanent memories are stored in local SQLite tables with WAL mode and foreign keys.
3. **Modular Core Architecture**: Single-orchestrator coordinator directing clean, decoupled subsystems (`kernel`, `memory`, `context`, `router`, `orchestrator`, `decision`, `workspace`, `skills`, `reflection`, `tools`).
4. **Rollback Capable Filesystem Changes**: Every file modification records a `before_hash` snapshot in the transaction undo journal for instant 1-command restoration.

---

## Test Status

- **Current Suite**: **81/81 Unit & Integration Tests Passing** (`.venv/bin/pytest -v tests/`)
- **Execution Time**: ~4.5 seconds
- **Subsystems Verified**: Kernel, Memory Lifecycle, Context Budgeting, Router Telemetry, Provider Health, Decision Engine, Workspace Scanner, Git Intelligence, Skill Learning, Reflection Layer, Filesystem Rollback, Terminal Sandbox.

---

## Known Limitations

- **No Autonomous Git Modification**: Git intelligence is currently read-only; automated commits, branching, and PR generation are planned for Phase 5.
- **No Browser Automation**: Web research is currently API-based; headless browser execution is planned for Phase 6.
- **No Voice / Vision**: Multimodal audio and screen understanding pipelines are planned for Phase 6.
- **Memory Retrieval Tuning**: Semantic vector search / hybrid embeddings can further improve complex associative identity recall.

---

## Git Tag Preparation Instructions

To create and push the stability release snapshot tag on your local git repository:

```bash
# 1. Ensure working directory is clean
git status

# 2. Stage all documentation and changelog updates
git add docs/ README.md

# 3. Commit the stability snapshot
git commit -m "chore(release): RAJ OS v0.1.0 stability snapshot"

# 4. Create annotated tag
git tag -a v0.1.0-stable -m "RAJ OS v0.1.0 Stability Release — 81/81 tests passing"

# 5. Push commit and tags to origin (when remote repository is configured)
# git push origin main --tags
```
