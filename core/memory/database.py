"""SQLite Database Manager for RAJ OS Memory & State Engine.

Implements the relational schema in WAL mode with support for Goals, Sessions,
Action Proposals, Trajectories, Feedback Learning, and Procedural Skills.
"""

import asyncio
import json
import logging
from pathlib import Path
import re
import time
from typing import Any, Dict, List, Optional, Tuple
import aiosqlite
from ..kernel.health import ComponentHealth, HealthState

logger = logging.getLogger("raj.memory.database")

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- 1. Goals & Project Hierarchy (Strategic to Tactical)
CREATE TABLE IF NOT EXISTS goals (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'active', -- 'active', 'completed', 'paused'
    priority INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    goal_id TEXT REFERENCES goals(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    repo_path TEXT,
    status TEXT DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS milestones (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    is_completed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    milestone_id TEXT REFERENCES milestones(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'todo', -- 'todo', 'in_progress', 'done', 'blocked'
    assigned_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Sessions & Message Transcripts
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT DEFAULT 'active'
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    sender TEXT NOT NULL,
    content TEXT NOT NULL,
    model_used TEXT,
    tokens_in INTEGER DEFAULT 0,
    tokens_out INTEGER DEFAULT 0,
    cost_usd REAL DEFAULT 0.0,
    latency_ms INTEGER DEFAULT 0,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Action Proposals & Execution Log (Reasoning vs Execution Separation)
CREATE TABLE IF NOT EXISTS action_proposals (
    id TEXT PRIMARY KEY,
    session_id TEXT REFERENCES sessions(id),
    task_id TEXT REFERENCES tasks(id),
    agent_name TEXT NOT NULL,
    intent TEXT NOT NULL,
    target_tool TEXT NOT NULL,
    arguments JSON NOT NULL,
    risk_level TEXT NOT NULL, -- 'RING_0', 'RING_1', 'RING_2', 'RING_3', 'RING_4'
    status TEXT DEFAULT 'proposed', -- 'proposed', 'approved', 'rejected', 'executed', 'failed'
    execution_result JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Episodic Trajectories & Reflection
CREATE TABLE IF NOT EXISTS episodes (
    id TEXT PRIMARY KEY,
    session_id TEXT REFERENCES sessions(id),
    goal_summary TEXT NOT NULL,
    plan_dag JSON NOT NULL,
    actions_taken JSON NOT NULL,
    success BOOLEAN NOT NULL,
    importance_score REAL DEFAULT 0.5,
    reflection_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. Semantic Memory Store
CREATE TABLE IF NOT EXISTS semantic_memory (
    id TEXT PRIMARY KEY,
    content TEXT NOT NULL,
    source_type TEXT NOT NULL, -- 'file', 'conversation', 'doc', 'preference'
    source_uri TEXT,
    importance REAL DEFAULT 0.5,
    embedding_json JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 6. Model Performance Telemetry
CREATE TABLE IF NOT EXISTS model_metrics (
    id TEXT PRIMARY KEY,
    model_name TEXT NOT NULL,
    task_category TEXT NOT NULL,
    latency_ms INTEGER NOT NULL,
    tokens_in INTEGER NOT NULL,
    tokens_out INTEGER NOT NULL,
    cost_usd REAL NOT NULL,
    success BOOLEAN NOT NULL,
    user_feedback REAL, -- -1.0 to +1.0
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 7. Transaction Undo Journal
CREATE TABLE IF NOT EXISTS transaction_journal (
    id TEXT PRIMARY KEY,
    proposal_id TEXT REFERENCES action_proposals(id),
    action_type TEXT NOT NULL,
    target_path TEXT NOT NULL,
    before_hash TEXT,
    after_hash TEXT,
    backup_file_path TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. Human Feedback Learning & User Corrections
CREATE TABLE IF NOT EXISTS user_corrections (
    id TEXT PRIMARY KEY,
    session_id TEXT REFERENCES sessions(id),
    original_behavior TEXT NOT NULL,
    user_correction TEXT NOT NULL,
    category TEXT NOT NULL, -- 'coding_style', 'tone', 'tool_preference', 'fact'
    learned_rule TEXT NOT NULL,
    confidence REAL DEFAULT 1.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 9. Procedural Skill Library
CREATE TABLE IF NOT EXISTS procedural_skills (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    trigger_pattern TEXT NOT NULL,
    version INTEGER DEFAULT 1,
    recipe_yaml TEXT NOT NULL,
    success_count INTEGER DEFAULT 0,
    failure_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS skill_versions (
    id TEXT PRIMARY KEY,
    skill_id TEXT NOT NULL REFERENCES procedural_skills(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    recipe_yaml TEXT NOT NULL,
    change_summary TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 10. Multi-Horizon Strategic Goals Hierarchy
CREATE TABLE IF NOT EXISTS strategic_goals (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    horizon TEXT NOT NULL, -- 'life', 'yearly', 'quarterly', 'monthly', 'weekly', 'daily'
    parent_goal_id TEXT REFERENCES strategic_goals(id) ON DELETE SET NULL,
    priority INTEGER DEFAULT 5, -- 1 to 10
    progress REAL DEFAULT 0.0, -- 0.0 to 1.0
    status TEXT DEFAULT 'active', -- 'active', 'in_progress', 'completed', 'paused', 'abandoned'
    blockers_json JSON,
    tags_json JSON,
    target_date TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 11. Concept & Knowledge Graph Store
CREATE TABLE IF NOT EXISTS knowledge_concepts (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL, -- 'ai_ml', 'system_design', 'software_engineering', 'data_analysis', 'algorithms', 'founder_startup', 'general'
    summary TEXT NOT NULL,
    key_takeaways JSON,
    mastery_level REAL DEFAULT 0.5, -- 0.0 to 1.0
    review_interval_days INTEGER DEFAULT 1,
    last_reviewed_at TIMESTAMP,
    next_review_due TIMESTAMP,
    source_uri TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 12. Knowledge Graph Relationship Edges
CREATE TABLE IF NOT EXISTS knowledge_relationships (
    id TEXT PRIMARY KEY,
    source_concept_id TEXT NOT NULL REFERENCES knowledge_concepts(id) ON DELETE CASCADE,
    target_concept_id TEXT NOT NULL REFERENCES knowledge_concepts(id) ON DELETE CASCADE,
    relationship_type TEXT NOT NULL, -- 'related_to', 'prerequisite_for', 'subtopic_of', 'applied_in'
    weight REAL DEFAULT 1.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_concept_id, target_concept_id, relationship_type)
);

-- 13. Daily Executive Plans
CREATE TABLE IF NOT EXISTS daily_plans (
    id TEXT PRIMARY KEY,
    date_str TEXT NOT NULL UNIQUE, -- 'YYYY-MM-DD'
    top_priorities_json JSON NOT NULL,
    deep_work_blocks_json JSON,
    learning_tasks_json JSON,
    project_tasks_json JSON,
    avoided_tasks_json JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 14. Daily Reflections & Progress Tracking
CREATE TABLE IF NOT EXISTS daily_reflections (
    id TEXT PRIMARY KEY,
    date_str TEXT NOT NULL UNIQUE, -- 'YYYY-MM-DD'
    plan_id TEXT REFERENCES daily_plans(id),
    completed_tasks_json JSON NOT NULL,
    failed_tasks_json JSON,
    lessons_learned_json JSON,
    blockers_json JSON,
    consistency_score REAL DEFAULT 1.0, -- 0.0 to 1.0
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 15. Task Execution History
CREATE TABLE IF NOT EXISTS task_history (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    status TEXT NOT NULL, -- 'completed', 'deferred', 'failed'
    completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 16. Ephemeral Subagent Executions Log
CREATE TABLE IF NOT EXISTS agent_executions (
    id TEXT PRIMARY KEY,
    agent_name TEXT NOT NULL,
    task TEXT NOT NULL,
    permission_ring TEXT NOT NULL,
    status TEXT NOT NULL, -- 'running', 'completed', 'failed'
    result TEXT,
    latency_ms INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 17. Autonomous Background Events
CREATE TABLE IF NOT EXISTS autonomy_events (
    id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    payload JSON,
    source TEXT DEFAULT 'system',
    priority TEXT DEFAULT 'NORMAL',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 18. Scheduled Background Jobs
CREATE TABLE IF NOT EXISTS scheduled_jobs (
    id TEXT PRIMARY KEY,
    job_name TEXT NOT NULL UNIQUE,
    schedule TEXT NOT NULL,
    last_run TIMESTAMP,
    next_run TIMESTAMP,
    status TEXT DEFAULT 'ACTIVE' -- 'ACTIVE', 'PAUSED', 'DISABLED'
);

-- 19. Background Job Execution History
CREATE TABLE IF NOT EXISTS job_executions (
    id TEXT PRIMARY KEY,
    job_name TEXT NOT NULL,
    status TEXT NOT NULL, -- 'completed', 'failed', 'running'
    duration_ms INTEGER DEFAULT 0,
    result TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 20. Proactive System Notifications
CREATE TABLE IF NOT EXISTS system_notifications (
    id TEXT PRIMARY KEY,
    message TEXT NOT NULL,
    priority TEXT DEFAULT 'NORMAL', -- 'LOW', 'NORMAL', 'HIGH', 'URGENT'
    read INTEGER DEFAULT 0, -- 0 for unread, 1 for read
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 21. Indexed Documents Catalog
CREATE TABLE IF NOT EXISTS indexed_documents (
    id TEXT PRIMARY KEY,
    file_path TEXT NOT NULL UNIQUE,
    file_name TEXT NOT NULL,
    file_type TEXT NOT NULL, -- 'pdf', 'docx', 'markdown', 'csv', 'json', 'code', 'note'
    file_size_bytes INTEGER DEFAULT 0,
    file_hash_sha256 TEXT NOT NULL,
    total_chunks INTEGER DEFAULT 0,
    title TEXT,
    summary TEXT,
    is_sensitive INTEGER DEFAULT 0,
    permission_ring INTEGER DEFAULT 1,
    indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 22. Document Structured Text Chunks
CREATE TABLE IF NOT EXISTS document_chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES indexed_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    header_path TEXT,
    content TEXT NOT NULL,
    token_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 23. SQLite FTS5 Full-Text Search Virtual Table
CREATE VIRTUAL TABLE IF NOT EXISTS document_chunks_fts USING fts5(
    chunk_id UNINDEXED,
    document_id UNINDEXED,
    title,
    header_path,
    content,
    tokenize = 'porter'
);

-- 24. Future Dense Document Embeddings
CREATE TABLE IF NOT EXISTS document_embeddings (
    id TEXT PRIMARY KEY,
    chunk_id TEXT NOT NULL REFERENCES document_chunks(id) ON DELETE CASCADE,
    document_id TEXT NOT NULL REFERENCES indexed_documents(id) ON DELETE CASCADE,
    embedding_model TEXT NOT NULL,
    embedding_blob BLOB,
    dimension INTEGER DEFAULT 384,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 25. Document Security Reports & Credential Scans
CREATE TABLE IF NOT EXISTS document_security_reports (
    id TEXT PRIMARY KEY,
    document_id TEXT,
    file_path TEXT NOT NULL UNIQUE,
    sensitivity_level TEXT NOT NULL, -- 'SAFE', 'PRIVATE', 'SENSITIVE', 'CRITICAL'
    detected_patterns TEXT, -- JSON array of detected categories
    permission_ring INTEGER DEFAULT 1,
    redacted_preview TEXT,
    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 26. Document Directory Watchers
CREATE TABLE IF NOT EXISTS document_watchers (
    id TEXT PRIMARY KEY,
    watch_path TEXT NOT NULL UNIQUE,
    status TEXT DEFAULT 'ACTIVE', -- 'ACTIVE', 'PAUSED', 'STOPPED'
    recursive INTEGER DEFAULT 1,
    last_scan TIMESTAMP,
    file_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 27. Document to Semantic Memory Links
CREATE TABLE IF NOT EXISTS document_memory_links (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES indexed_documents(id) ON DELETE CASCADE,
    memory_id TEXT NOT NULL REFERENCES semantic_memory(id) ON DELETE CASCADE,
    concept TEXT NOT NULL,
    importance REAL DEFAULT 0.7,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 28. Browser Sessions
CREATE TABLE IF NOT EXISTS browser_sessions (
    id TEXT PRIMARY KEY,
    session_name TEXT NOT NULL,
    status TEXT DEFAULT 'ACTIVE', -- 'ACTIVE', 'CLOSED', 'CRASHED'
    total_pages_visited INTEGER DEFAULT 0,
    permission_ring INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMP
);

-- 29. Visited Web Pages & Extracted Content
CREATE TABLE IF NOT EXISTS browser_visited_pages (
    id TEXT PRIMARY KEY,
    session_id TEXT REFERENCES browser_sessions(id) ON DELETE SET NULL,
    url TEXT NOT NULL,
    title TEXT,
    domain TEXT NOT NULL,
    content_hash_sha256 TEXT NOT NULL,
    document_id TEXT REFERENCES indexed_documents(id) ON DELETE SET NULL,
    summary TEXT,
    trust_level TEXT DEFAULT 'UNVERIFIED', -- 'VERIFIED', 'OFFICIAL_DOCS', 'COMMUNITY', 'UNVERIFIED', 'UNTRUSTED'
    permission_ring INTEGER DEFAULT 1,
    visited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 30. Web Search History
CREATE TABLE IF NOT EXISTS browser_search_history (
    id TEXT PRIMARY KEY,
    query TEXT NOT NULL,
    engine TEXT DEFAULT 'duckduckgo',
    results_json TEXT, -- JSON array of [{title, url, snippet, rank}]
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 31. Web Research Insights
CREATE TABLE IF NOT EXISTS browser_research_insights (
    id TEXT PRIMARY KEY,
    query TEXT NOT NULL,
    sources_json TEXT, -- JSON array of URLs consulted
    findings_json TEXT, -- JSON array of extracted key findings
    confidence REAL DEFAULT 0.90,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 32. Web Domain Trust Catalog
CREATE TABLE IF NOT EXISTS browser_domain_trust (
    domain TEXT PRIMARY KEY,
    trust_level TEXT DEFAULT 'UNVERIFIED', -- 'OFFICIAL_DOCS', 'VERIFIED', 'COMMUNITY', 'UNVERIFIED', 'UNTRUSTED', 'MALICIOUS'
    category TEXT, -- 'DOCUMENTATION', 'RESEARCH', 'COMMUNITY_FORUM', 'NEWS', 'UNKNOWN'
    notes TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 33. Web Page Change Events
CREATE TABLE IF NOT EXISTS browser_change_events (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    domain TEXT NOT NULL,
    old_hash TEXT,
    new_hash TEXT NOT NULL,
    diff_summary TEXT,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 34. Personal Life Tasks
CREATE TABLE IF NOT EXISTS life_tasks (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    category TEXT DEFAULT 'PERSONAL', -- 'CAREER', 'HEALTH', 'FINANCE', 'PERSONAL', 'ERRAND', 'FAMILY', 'LEARNING', 'ADMIN', 'OTHER'
    status TEXT DEFAULT 'PENDING',    -- 'PENDING', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED', 'DEFERRED'
    priority INTEGER DEFAULT 3,       -- 1 (lowest) to 5 (highest/urgent)
    energy_level TEXT DEFAULT 'MEDIUM', -- 'LOW', 'MEDIUM', 'HIGH'
    estimated_minutes INTEGER DEFAULT 30,
    due_date TEXT,
    completed_at TIMESTAMP,
    parent_goal_id TEXT REFERENCES strategic_goals(id) ON DELETE SET NULL,
    permission_ring INTEGER DEFAULT 1,
    tags_json TEXT DEFAULT '[]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 35. Daily Personal Context & Energy Logs
CREATE TABLE IF NOT EXISTS daily_context (
    id TEXT PRIMARY KEY,
    date TEXT NOT NULL UNIQUE,        -- YYYY-MM-DD
    sleep_hours REAL,
    energy_rating INTEGER DEFAULT 7,  -- 1 to 10
    mood TEXT DEFAULT 'FOCUSED',      -- 'FOCUSED', 'OPTIMISTIC', 'CALM', 'ENERGETIC', 'TIRED', 'STRESSED', 'DISTRACTED', 'NEUTRAL'
    location TEXT DEFAULT 'Home Office',
    focus_areas_json TEXT DEFAULT '[]',
    notes TEXT,
    permission_ring INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 36. Habits & Discipline Tracking
CREATE TABLE IF NOT EXISTS habits (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    frequency TEXT DEFAULT 'DAILY',   -- 'DAILY', 'WEEKDAYS', 'WEEKENDS', 'WEEKLY', 'CUSTOM'
    target_time_of_day TEXT DEFAULT 'MORNING', -- 'MORNING', 'AFTERNOON', 'EVENING', 'ANYTIME'
    current_streak INTEGER DEFAULT 0,
    longest_streak INTEGER DEFAULT 0,
    total_completions INTEGER DEFAULT 0,
    last_completed_date TEXT,         -- YYYY-MM-DD
    is_active INTEGER DEFAULT 1,
    permission_ring INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 37. Calendar Events & Scheduled Focus Blocks
CREATE TABLE IF NOT EXISTS calendar_events (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    start_time TEXT NOT NULL,         -- ISO 8601 or YYYY-MM-DD HH:MM
    end_time TEXT NOT NULL,           -- ISO 8601 or YYYY-MM-DD HH:MM
    all_day INTEGER DEFAULT 0,
    category TEXT DEFAULT 'WORK',     -- 'WORK', 'MEETING', 'PERSONAL', 'FOCUS_BLOCK', 'REST', 'HEALTH', 'LEARNING'
    location TEXT,
    status TEXT DEFAULT 'SCHEDULED',  -- 'SCHEDULED', 'CONFIRMED', 'COMPLETED', 'CANCELLED'
    attendees_json TEXT DEFAULT '[]',
    permission_ring INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 38. Decisions & Strategic Outcomes Journal
CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    context TEXT NOT NULL,
    options_json TEXT DEFAULT '[]',
    chosen_option TEXT,
    rationale TEXT,
    confidence REAL DEFAULT 0.85,
    impact_level TEXT DEFAULT 'MEDIUM', -- 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
    status TEXT DEFAULT 'EVALUATING',   -- 'EVALUATING', 'DECIDED', 'EXECUTING', 'REVIEWED'
    expected_outcome TEXT,
    actual_outcome TEXT,
    quality_score REAL,
    lessons_json TEXT DEFAULT '[]',
    tags_json TEXT DEFAULT '[]',
    review_date TEXT,                   -- YYYY-MM-DD
    outcome_notes TEXT,
    permission_ring INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    decided_at TIMESTAMP,
    reviewed_at TIMESTAMP
);

-- 39. Synthesized Wisdom Principles
CREATE TABLE IF NOT EXISTS wisdom_principles (
    id TEXT PRIMARY KEY,
    principle TEXT NOT NULL,
    context TEXT,
    source_type TEXT DEFAULT 'DECISION_REVIEW', -- 'DECISION_REVIEW', 'RETROSPECTIVE', 'HABIT_INSIGHT', 'EXECUTION_PATTERN'
    applicability_json TEXT DEFAULT '[]',
    strength_score REAL DEFAULT 0.85,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


class DatabaseManager:
    """Async SQLite Database Engine with connection pooling and typed helpers."""

    def __init__(self, db_path: Path | str):
        self.db_path = Path(db_path)
        self._db: Optional[aiosqlite.Connection] = None
        self._lock = asyncio.Lock()

    async def initialize(self) -> None:
        """Create database parent directory, connect, and apply schema migrations."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(str(self.db_path))
        self._db.row_factory = aiosqlite.Row
        await self._db.executescript(SCHEMA_SQL)
        await self._db.commit()
        logger.info(f"Initialized RAJ OS Database at {self.db_path}")

    async def close(self) -> None:
        """Close the database connection gracefully."""
        if self._db:
            await self._db.close()
            self._db = None
            logger.info("Closed RAJ OS Database connection.")

    async def health_probe(self) -> ComponentHealth:
        """Health check probe for the database connection."""
        if not self._db:
            return ComponentHealth(
                name="sqlite_database",
                status=HealthState.UNHEALTHY,
                message="Database connection is not open",
            )
        try:
            async with self._db.execute("SELECT 1") as cursor:
                row = await cursor.fetchone()
                if row and row[0] == 1:
                    return ComponentHealth(
                        name="sqlite_database",
                        status=HealthState.HEALTHY,
                        message="Database operational in WAL mode",
                        details={"path": str(self.db_path)},
                    )
        except Exception as e:
            return ComponentHealth(
                name="sqlite_database",
                status=HealthState.UNHEALTHY,
                message=f"Database probe failed: {e}",
            )
        return ComponentHealth(name="sqlite_database", status=HealthState.DEGRADED)

    # ------------------ Goals & Projects CRUD ------------------

    async def create_goal(self, goal_id: str, title: str, description: str = "", priority: int = 1) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                "INSERT INTO goals (id, title, description, priority) VALUES (?, ?, ?, ?)",
                (goal_id, title, description, priority),
            )
            await self._db.commit()

    async def list_goals(self, status: str = "active") -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM goals WHERE status = ? ORDER BY priority DESC", (status,)) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def create_project(self, project_id: str, name: str, goal_id: Optional[str] = None, repo_path: str = "") -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                "INSERT INTO projects (id, goal_id, name, repo_path) VALUES (?, ?, ?, ?)",
                (project_id, goal_id, name, repo_path),
            )
            await self._db.commit()

    async def create_task(
        self,
        task_id: str,
        title: str,
        description: str = "",
        status: str = "todo",
        milestone_id: Optional[str] = None,
        assigned_agent: Optional[str] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO tasks (id, milestone_id, title, description, status, assigned_agent)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (task_id, milestone_id, title, description, status, assigned_agent),
            )
            await self._db.commit()

    async def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    # ------------------ Sessions & Messages ------------------

    async def create_session(self, session_id: str, title: str) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                "INSERT INTO sessions (id, title) VALUES (?, ?)",
                (session_id, title),
            )
            await self._db.commit()

    async def add_message(
        self,
        msg_id: str,
        session_id: str,
        sender: str,
        content: str,
        model_used: Optional[str] = None,
        tokens_in: int = 0,
        tokens_out: int = 0,
        cost_usd: float = 0.0,
        latency_ms: int = 0,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO messages 
                (id, session_id, sender, content, model_used, tokens_in, tokens_out, cost_usd, latency_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (msg_id, session_id, sender, content, model_used, tokens_in, tokens_out, cost_usd, latency_ms),
            )
            await self._db.commit()

    async def get_recent_messages(self, session_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM messages WHERE session_id = ? ORDER BY rowid DESC LIMIT ?",
            (session_id, limit),
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in reversed(rows)]

    # ------------------ Action Proposals ------------------

    async def record_action_proposal(
        self,
        proposal_id: str,
        session_id: Optional[str],
        task_id: Optional[str],
        agent_name: str,
        intent: str,
        target_tool: str,
        arguments: Dict[str, Any],
        risk_level: str,
        status: str = "proposed",
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO action_proposals
                (id, session_id, task_id, agent_name, intent, target_tool, arguments, risk_level, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    proposal_id,
                    session_id,
                    task_id,
                    agent_name,
                    intent,
                    target_tool,
                    json.dumps(arguments),
                    risk_level,
                    status,
                ),
            )
            await self._db.commit()

    # ------------------ Human Feedback Learning ------------------

    async def record_user_correction(
        self,
        correction_id: str,
        session_id: Optional[str],
        original_behavior: str,
        user_correction: str,
        category: str,
        learned_rule: str,
        confidence: float = 1.0,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO user_corrections
                (id, session_id, original_behavior, user_correction, category, learned_rule, confidence)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (correction_id, session_id, original_behavior, user_correction, category, learned_rule, confidence),
            )
            await self._db.commit()

    async def get_active_corrections(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        assert self._db is not None
        if category:
            query = "SELECT * FROM user_corrections WHERE category = ? ORDER BY created_at DESC"
            params: Tuple[Any, ...] = (category,)
        else:
            query = "SELECT * FROM user_corrections ORDER BY created_at DESC"
            params = ()
        async with self._db.execute(query, params) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    # ------------------ Procedural Skill Library ------------------

    async def save_skill(
        self,
        skill_id: str,
        name: str,
        description: str,
        trigger_pattern: str,
        recipe_yaml: str,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            # Check if skill exists to update version
            async with self._db.execute("SELECT version FROM procedural_skills WHERE id = ?", (skill_id,)) as cur:
                existing = await cur.fetchone()

            if existing:
                new_version = existing[0] + 1
                await self._db.execute(
                    """
                    UPDATE procedural_skills
                    SET description = ?, trigger_pattern = ?, version = ?, recipe_yaml = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (description, trigger_pattern, new_version, recipe_yaml, skill_id),
                )
                await self._db.execute(
                    "INSERT INTO skill_versions (id, skill_id, version, recipe_yaml) VALUES (?, ?, ?, ?)",
                    (f"ver_{skill_id}_{new_version}", skill_id, new_version, recipe_yaml),
                )
            else:
                await self._db.execute(
                    """
                    INSERT INTO procedural_skills
                    (id, name, description, trigger_pattern, version, recipe_yaml)
                    VALUES (?, ?, ?, ?, 1, ?)
                    """,
                    (skill_id, name, description, trigger_pattern, recipe_yaml),
                )
                await self._db.execute(
                    "INSERT INTO skill_versions (id, skill_id, version, recipe_yaml) VALUES (?, ?, 1, ?)",
                    (f"ver_{skill_id}_1", skill_id, recipe_yaml),
                )
            await self._db.commit()

    async def get_skills(self) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM procedural_skills ORDER BY name ASC") as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    # ------------------ Model Telemetry & Metrics ------------------

    async def record_model_metric(
        self,
        request_id: str,
        model_name: str,
        task_category: str,
        latency_ms: float,
        tokens_in: int,
        tokens_out: int,
        cost_usd: float,
        success: bool,
        fallback_triggered: bool = False,
        user_feedback: Optional[float] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO model_metrics
                (id, model_name, task_category, latency_ms, tokens_in, tokens_out, cost_usd, success, user_feedback)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request_id,
                    model_name,
                    task_category,
                    int(latency_ms),
                    tokens_in,
                    tokens_out,
                    cost_usd,
                    success,
                    user_feedback,
                ),
            )
            await self._db.commit()

    async def update_last_metric_feedback(self, feedback_score: float) -> bool:
        """Update the user feedback score on the most recent model interaction."""
        async with self._lock:
            assert self._db is not None
            # Find the most recent metric entry
            async with self._db.execute(
                "SELECT id FROM model_metrics ORDER BY timestamp DESC LIMIT 1"
            ) as cur:
                row = await cur.fetchone()
                if not row:
                    return False
                last_id = row[0]

            await self._db.execute(
                "UPDATE model_metrics SET user_feedback = ? WHERE id = ?",
                (feedback_score, last_id),
            )
            await self._db.commit()
            return True

    async def get_model_metrics(self, task_category: Optional[str] = None) -> List[Dict[str, Any]]:
        assert self._db is not None
        if task_category:
            query = "SELECT * FROM model_metrics WHERE task_category = ? ORDER BY timestamp DESC"
            params = (task_category,)
        else:
            query = "SELECT * FROM model_metrics ORDER BY timestamp DESC"
            params = ()

        async with self._db.execute(query, params) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    # ------------------ Transaction Undo Journal ------------------

    async def create_transaction(
        self,
        transaction_id: str,
        proposal_id: Optional[str],
        action_type: str,
        target_path: str,
        before_hash: Optional[str] = None,
        backup_file_path: Optional[str] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO transaction_journal
                (id, proposal_id, action_type, target_path, before_hash, backup_file_path)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (transaction_id, proposal_id, action_type, target_path, before_hash, backup_file_path),
            )
            await self._db.commit()

    async def commit_transaction(self, transaction_id: str, after_hash: str) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                "UPDATE transaction_journal SET after_hash = ? WHERE id = ?",
                (after_hash, transaction_id),
            )
            await self._db.commit()

    async def get_transaction_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM transaction_journal ORDER BY timestamp DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    # --- Strategic Goals Helpers ---

    async def create_strategic_goal(
        self,
        goal_id: str,
        title: str,
        description: Optional[str] = None,
        horizon: str = "quarterly",
        parent_goal_id: Optional[str] = None,
        priority: int = 5,
        progress: float = 0.0,
        status: str = "active",
        blockers: Optional[List[str]] = None,
        tags: Optional[List[str]] = None,
        target_date: Optional[str] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO strategic_goals
                (id, title, description, horizon, parent_goal_id, priority, progress, status, blockers_json, tags_json, target_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    goal_id,
                    title,
                    description,
                    horizon.lower(),
                    parent_goal_id,
                    priority,
                    progress,
                    status.lower(),
                    json.dumps(blockers or []),
                    json.dumps(tags or []),
                    target_date,
                ),
            )
            await self._db.commit()

    async def get_strategic_goal(self, goal_id: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM strategic_goals WHERE id = ?", (goal_id,)) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            res = dict(row)
            res["blockers"] = json.loads(res.get("blockers_json") or "[]")
            res["tags"] = json.loads(res.get("tags_json") or "[]")
            return res

    async def list_strategic_goals(
        self,
        horizon: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        assert self._db is not None
        query = "SELECT * FROM strategic_goals WHERE 1=1"
        params: List[Any] = []
        if horizon:
            query += " AND horizon = ?"
            params.append(horizon.lower())
        if status:
            query += " AND status = ?"
            params.append(status.lower())
        query += " ORDER BY priority DESC, created_at ASC"

        async with self._db.execute(query, tuple(params)) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["blockers"] = json.loads(d.get("blockers_json") or "[]")
                d["tags"] = json.loads(d.get("tags_json") or "[]")
                results.append(d)
            return results

    async def update_strategic_goal_progress(
        self,
        goal_id: str,
        progress: float,
        status: Optional[str] = None,
        blockers: Optional[List[str]] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            updates = ["progress = ?", "updated_at = CURRENT_TIMESTAMP"]
            params: List[Any] = [progress]
            if status:
                updates.append("status = ?")
                params.append(status.lower())
            if blockers is not None:
                updates.append("blockers_json = ?")
                params.append(json.dumps(blockers))
            params.append(goal_id)

            sql = f"UPDATE strategic_goals SET {', '.join(updates)} WHERE id = ?"
            await self._db.execute(sql, tuple(params))
            await self._db.commit()

    async def delete_strategic_goal(self, goal_id: str) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute("DELETE FROM strategic_goals WHERE id = ?", (goal_id,))
            await self._db.commit()

    # --- Knowledge Graph Helpers ---

    async def create_knowledge_concept(
        self,
        concept_id: str,
        name: str,
        category: str,
        summary: str,
        key_takeaways: Optional[List[str]] = None,
        mastery_level: float = 0.5,
        review_interval_days: int = 1,
        source_uri: Optional[str] = None,
        next_review_due: Optional[str] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO knowledge_concepts
                (id, name, category, summary, key_takeaways, mastery_level, review_interval_days, source_uri, next_review_due)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    summary = excluded.summary,
                    key_takeaways = excluded.key_takeaways,
                    mastery_level = excluded.mastery_level,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    concept_id,
                    name,
                    category.lower(),
                    summary,
                    json.dumps(key_takeaways or []),
                    mastery_level,
                    review_interval_days,
                    source_uri,
                    next_review_due,
                ),
            )
            await self._db.commit()

    async def get_knowledge_concept(self, concept_id_or_name: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM knowledge_concepts WHERE id = ? OR LOWER(name) = LOWER(?)",
            (concept_id_or_name, concept_id_or_name),
        ) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            res = dict(row)
            res["key_takeaways"] = json.loads(res.get("key_takeaways") or "[]")
            return res

    async def list_knowledge_concepts(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        assert self._db is not None
        query = "SELECT * FROM knowledge_concepts"
        params: List[Any] = []
        if category:
            query += " WHERE category = ?"
            params.append(category.lower())
        query += " ORDER BY mastery_level ASC, created_at DESC"

        async with self._db.execute(query, tuple(params)) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["key_takeaways"] = json.loads(d.get("key_takeaways") or "[]")
                results.append(d)
            return results

    async def update_concept_mastery(
        self,
        concept_id: str,
        mastery_level: float,
        review_interval_days: int,
        next_review_due: str,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                UPDATE knowledge_concepts
                SET mastery_level = ?, review_interval_days = ?, last_reviewed_at = CURRENT_TIMESTAMP, 
                    next_review_due = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (mastery_level, review_interval_days, next_review_due, concept_id),
            )
            await self._db.commit()

    async def add_knowledge_relationship(
        self,
        rel_id: str,
        source_id: str,
        target_id: str,
        relation_type: str = "related_to",
        weight: float = 1.0,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT OR IGNORE INTO knowledge_relationships
                (id, source_concept_id, target_concept_id, relationship_type, weight)
                VALUES (?, ?, ?, ?, ?)
                """,
                (rel_id, source_id, target_id, relation_type.lower(), weight),
            )
            await self._db.commit()

    async def get_concept_relationships(self, concept_id: str) -> List[Dict[str, Any]]:
        assert self._db is not None
        sql = """
            SELECT r.*, c.name as target_name, c.category as target_category, c.mastery_level as target_mastery
            FROM knowledge_relationships r
            JOIN knowledge_concepts c ON r.target_concept_id = c.id
            WHERE r.source_concept_id = ?
            UNION
            SELECT r.*, c.name as target_name, c.category as target_category, c.mastery_level as target_mastery
            FROM knowledge_relationships r
            JOIN knowledge_concepts c ON r.source_concept_id = c.id
            WHERE r.target_concept_id = ?
        """
        async with self._db.execute(sql, (concept_id, concept_id)) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def get_due_knowledge_reviews(self, limit: int = 10) -> List[Dict[str, Any]]:
        assert self._db is not None
        sql = """
            SELECT * FROM knowledge_concepts
            WHERE next_review_due IS NULL OR next_review_due <= CURRENT_TIMESTAMP
            ORDER BY mastery_level ASC, created_at ASC
            LIMIT ?
        """
        async with self._db.execute(sql, (limit,)) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["key_takeaways"] = json.loads(d.get("key_takeaways") or "[]")
                results.append(d)
            return results

    # --- Executive Daily Planning & Reflection Helpers ---

    async def create_or_update_daily_plan(
        self,
        plan_id: str,
        date_str: str,
        top_priorities: List[Dict[str, Any]],
        deep_work_blocks: Optional[List[str]] = None,
        learning_tasks: Optional[List[str]] = None,
        project_tasks: Optional[List[str]] = None,
        avoided_tasks: Optional[List[str]] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO daily_plans
                (id, date_str, top_priorities_json, deep_work_blocks_json, learning_tasks_json, project_tasks_json, avoided_tasks_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(date_str) DO UPDATE SET
                    top_priorities_json = excluded.top_priorities_json,
                    deep_work_blocks_json = excluded.deep_work_blocks_json,
                    learning_tasks_json = excluded.learning_tasks_json,
                    project_tasks_json = excluded.project_tasks_json,
                    avoided_tasks_json = excluded.avoided_tasks_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    plan_id,
                    date_str,
                    json.dumps(top_priorities),
                    json.dumps(deep_work_blocks or []),
                    json.dumps(learning_tasks or []),
                    json.dumps(project_tasks or []),
                    json.dumps(avoided_tasks or []),
                ),
            )
            await self._db.commit()

    async def get_daily_plan(self, date_str: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM daily_plans WHERE date_str = ?", (date_str,)) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            res = dict(row)
            res["top_priorities"] = json.loads(res.get("top_priorities_json") or "[]")
            res["deep_work_blocks"] = json.loads(res.get("deep_work_blocks_json") or "[]")
            res["learning_tasks"] = json.loads(res.get("learning_tasks_json") or "[]")
            res["project_tasks"] = json.loads(res.get("project_tasks_json") or "[]")
            res["avoided_tasks"] = json.loads(res.get("avoided_tasks_json") or "[]")
            return res

    async def create_daily_reflection(
        self,
        reflection_id: str,
        date_str: str,
        plan_id: Optional[str],
        completed_tasks: List[str],
        failed_tasks: Optional[List[str]] = None,
        lessons_learned: Optional[List[str]] = None,
        blockers: Optional[List[str]] = None,
        consistency_score: float = 1.0,
        notes: Optional[str] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO daily_reflections
                (id, date_str, plan_id, completed_tasks_json, failed_tasks_json, lessons_learned_json, blockers_json, consistency_score, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(date_str) DO UPDATE SET
                    completed_tasks_json = excluded.completed_tasks_json,
                    failed_tasks_json = excluded.failed_tasks_json,
                    lessons_learned_json = excluded.lessons_learned_json,
                    blockers_json = excluded.blockers_json,
                    consistency_score = excluded.consistency_score,
                    notes = excluded.notes
                """,
                (
                    reflection_id,
                    date_str,
                    plan_id,
                    json.dumps(completed_tasks),
                    json.dumps(failed_tasks or []),
                    json.dumps(lessons_learned or []),
                    json.dumps(blockers or []),
                    consistency_score,
                    notes or "",
                ),
            )
            await self._db.commit()

    async def get_daily_reflection(self, date_str: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM daily_reflections WHERE date_str = ?", (date_str,)) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            res = dict(row)
            res["completed_tasks"] = json.loads(res.get("completed_tasks_json") or "[]")
            res["failed_tasks"] = json.loads(res.get("failed_tasks_json") or "[]")
            res["lessons_learned"] = json.loads(res.get("lessons_learned_json") or "[]")
            res["blockers"] = json.loads(res.get("blockers_json") or "[]")
            return res

    async def list_recent_reflections(self, limit: int = 7) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM daily_reflections ORDER BY date_str DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["completed_tasks"] = json.loads(d.get("completed_tasks_json") or "[]")
                d["failed_tasks"] = json.loads(d.get("failed_tasks_json") or "[]")
                d["lessons_learned"] = json.loads(d.get("lessons_learned_json") or "[]")
                d["blockers"] = json.loads(d.get("blockers_json") or "[]")
                results.append(d)
            return results

    async def record_task_history(
        self,
        task_id: str,
        title: str,
        category: str,
        status: str = "completed",
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO task_history (id, title, category, status)
                VALUES (?, ?, ?, ?)
                """,
                (task_id, title, category, status),
            )
            await self._db.commit()

    # --- Ephemeral Subagent Execution Helpers ---

    async def record_agent_execution(
        self,
        exec_id: str,
        agent_name: str,
        task: str,
        permission_ring: str,
        status: str,
        result: str,
        latency_ms: int = 0,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO agent_executions
                (id, agent_name, task, permission_ring, status, result, latency_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (exec_id, agent_name, task, permission_ring, status, result, latency_ms),
            )
            await self._db.commit()

    async def list_agent_executions(self, limit: int = 20) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM agent_executions ORDER BY created_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    # --- Autonomous Background OS Layer Helpers ---

    async def record_autonomy_event(
        self,
        event_id: str,
        event_type: str,
        payload: Dict[str, Any],
        source: str = "system",
        priority: str = "NORMAL",
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO autonomy_events (id, event_type, payload, source, priority)
                VALUES (?, ?, ?, ?, ?)
                """,
                (event_id, event_type, json.dumps(payload), source, priority),
            )
            await self._db.commit()

    async def list_autonomy_events(self, limit: int = 20) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM autonomy_events ORDER BY created_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["payload"] = json.loads(d.get("payload") or "{}")
                results.append(d)
            return results

    async def upsert_scheduled_job(
        self,
        job_id: str,
        job_name: str,
        schedule: str,
        last_run: Optional[str] = None,
        next_run: Optional[str] = None,
        status: str = "ACTIVE",
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO scheduled_jobs (id, job_name, schedule, last_run, next_run, status)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_name) DO UPDATE SET
                    schedule = excluded.schedule,
                    last_run = COALESCE(excluded.last_run, scheduled_jobs.last_run),
                    next_run = COALESCE(excluded.next_run, scheduled_jobs.next_run),
                    status = excluded.status
                """,
                (job_id, job_name, schedule, last_run, next_run, status),
            )
            await self._db.commit()

    async def list_scheduled_jobs(self) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM scheduled_jobs ORDER BY job_name ASC") as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def record_job_execution(
        self,
        exec_id: str,
        job_name: str,
        status: str,
        duration_ms: int = 0,
        result: str = "",
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO job_executions (id, job_name, status, duration_ms, result)
                VALUES (?, ?, ?, ?, ?)
                """,
                (exec_id, job_name, status, duration_ms, result),
            )
            await self._db.commit()

    async def list_job_executions(self, limit: int = 20) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM job_executions ORDER BY created_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def create_system_notification(
        self,
        notif_id: str,
        message: str,
        priority: str = "NORMAL",
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO system_notifications (id, message, priority, read)
                VALUES (?, ?, ?, 0)
                """,
                (notif_id, message, priority),
            )
            await self._db.commit()

    async def list_system_notifications(self, unread_only: bool = False, limit: int = 20) -> List[Dict[str, Any]]:
        assert self._db is not None
        query = "SELECT * FROM system_notifications"
        params = []
        if unread_only:
            query += " WHERE read = 0"
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        async with self._db.execute(query, tuple(params)) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def mark_notification_read(self, notif_id: str) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                "UPDATE system_notifications SET read = 1 WHERE id = ?", (notif_id,)
            )
            await self._db.commit()

    # --- Document Intelligence Helpers ---

    async def upsert_indexed_document(
        self,
        doc_id: str,
        file_path: str,
        file_name: str,
        file_type: str,
        file_size_bytes: int,
        file_hash_sha256: str,
        total_chunks: int = 0,
        title: Optional[str] = None,
        summary: Optional[str] = None,
        is_sensitive: bool = False,
        permission_ring: int = 1,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO indexed_documents (
                    id, file_path, file_name, file_type, file_size_bytes,
                    file_hash_sha256, total_chunks, title, summary,
                    is_sensitive, permission_ring, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(file_path) DO UPDATE SET
                    file_name = excluded.file_name,
                    file_type = excluded.file_type,
                    file_size_bytes = excluded.file_size_bytes,
                    file_hash_sha256 = excluded.file_hash_sha256,
                    total_chunks = excluded.total_chunks,
                    title = excluded.title,
                    summary = excluded.summary,
                    is_sensitive = excluded.is_sensitive,
                    permission_ring = excluded.permission_ring,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    doc_id,
                    file_path,
                    file_name,
                    file_type,
                    file_size_bytes,
                    file_hash_sha256,
                    total_chunks,
                    title or file_name,
                    summary or "",
                    1 if is_sensitive else 0,
                    permission_ring,
                ),
            )
            await self._db.commit()

    async def get_indexed_document_by_path(self, file_path: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM indexed_documents WHERE file_path = ?", (file_path,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def get_indexed_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM indexed_documents WHERE id = ?", (doc_id,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def list_indexed_documents(self, limit: int = 50) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM indexed_documents ORDER BY updated_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def delete_indexed_document(self, doc_id: str) -> None:
        async with self._lock:
            assert self._db is not None
            # Delete from FTS5 table first
            await self._db.execute(
                "DELETE FROM document_chunks_fts WHERE document_id = ?", (doc_id,)
            )
            # Delete from document_chunks
            await self._db.execute(
                "DELETE FROM document_chunks WHERE document_id = ?", (doc_id,)
            )
            # Delete from indexed_documents
            await self._db.execute(
                "DELETE FROM indexed_documents WHERE id = ?", (doc_id,)
            )
            await self._db.commit()

    async def insert_document_chunks(
        self,
        document_id: str,
        doc_title: str,
        chunks: List[Dict[str, Any]],
    ) -> None:
        """Insert chunks into document_chunks and document_chunks_fts virtual table."""
        async with self._lock:
            assert self._db is not None
            # Clean old chunks for this document if any
            await self._db.execute("DELETE FROM document_chunks_fts WHERE document_id = ?", (document_id,))
            await self._db.execute("DELETE FROM document_chunks WHERE document_id = ?", (document_id,))

            for c in chunks:
                chunk_id = c["id"]
                chunk_idx = c.get("chunk_index", 0)
                header_path = c.get("header_path", "")
                content = c["content"]
                token_count = c.get("token_count", 0)

                await self._db.execute(
                    """
                    INSERT INTO document_chunks (id, document_id, chunk_index, header_path, content, token_count)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (chunk_id, document_id, chunk_idx, header_path, content, token_count),
                )
                await self._db.execute(
                    """
                    INSERT INTO document_chunks_fts (chunk_id, document_id, title, header_path, content)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (chunk_id, document_id, doc_title, header_path, content),
                )
            await self._db.commit()

    async def get_document_chunks(self, document_id: str) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM document_chunks WHERE document_id = ? ORDER BY chunk_index ASC",
            (document_id,),
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def search_document_chunks_fts(
        self,
        query_str: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Perform BM25 full-text search across document_chunks_fts."""
        assert self._db is not None
        stopwords = {"what", "is", "the", "in", "a", "an", "of", "for", "to", "and", "or", "how", "why", "who", "which", "where", "does", "do"}
        raw_words = [re.sub(r"[^\w]", "", w) for w in query_str.split()]
        filtered = [w for w in raw_words if len(w) > 1 and w.lower() not in stopwords]

        if not filtered:
            filtered = [w for w in raw_words if len(w) > 1]
        if not filtered:
            filtered = [query_str.strip()]

        fts_query = " OR ".join([f'"{w}"' for w in filtered if w])

        sql = """
        SELECT
            chunk_id,
            document_id,
            title,
            header_path,
            content,
            rank AS bm25_rank
        FROM document_chunks_fts
        WHERE document_chunks_fts MATCH ?
        ORDER BY rank
        LIMIT ?
        """
        try:
            async with self._db.execute(sql, (fts_query, limit)) as cur:
                rows = await cur.fetchall()
                if rows:
                    return [dict(r) for r in rows]
        except Exception:
            pass

        # Fallback to simple LIKE search if FTS syntax yields empty
        like_clauses = " OR ".join(["content LIKE ?" for _ in filtered[:4]])
        like_params = [f"%{w}%" for w in filtered[:4]]
        like_sql = f"""
        SELECT
            id AS chunk_id,
            document_id,
            '' AS title,
            header_path,
            content,
            0.0 AS bm25_rank
        FROM document_chunks
        WHERE {like_clauses}
        LIMIT ?
        """
        try:
            async with self._db.execute(like_sql, tuple(like_params + [limit])) as cur:
                rows = await cur.fetchall()
                return [dict(r) for r in rows]
        except Exception:
            return []

    async def upsert_document_security_report(
        self,
        report_id: str,
        file_path: str,
        sensitivity_level: str,
        detected_patterns: List[Dict[str, Any]],
        permission_ring: int,
        redacted_preview: str = "",
        document_id: Optional[str] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            patterns_json = json.dumps(detected_patterns)
            await self._db.execute(
                """
                INSERT INTO document_security_reports (
                    id, document_id, file_path, sensitivity_level,
                    detected_patterns, permission_ring, redacted_preview, scanned_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(file_path) DO UPDATE SET
                    sensitivity_level = excluded.sensitivity_level,
                    detected_patterns = excluded.detected_patterns,
                    permission_ring = excluded.permission_ring,
                    redacted_preview = excluded.redacted_preview,
                    scanned_at = CURRENT_TIMESTAMP
                """,
                (
                    report_id,
                    document_id,
                    file_path,
                    sensitivity_level,
                    patterns_json,
                    permission_ring,
                    redacted_preview,
                ),
            )
            await self._db.commit()

    async def get_document_security_report(self, file_path: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM document_security_reports WHERE file_path = ?", (file_path,)
        ) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            res = dict(row)
            if res.get("detected_patterns"):
                try:
                    res["detected_patterns"] = json.loads(res["detected_patterns"])
                except Exception:
                    pass
            return res

    async def list_document_security_reports(self, limit: int = 50) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM document_security_reports ORDER BY scanned_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                if d.get("detected_patterns"):
                    try:
                        d["detected_patterns"] = json.loads(d["detected_patterns"])
                    except Exception:
                        pass
                results.append(d)
            return results

    async def upsert_document_watcher(
        self,
        watcher_id: str,
        watch_path: str,
        status: str = "ACTIVE",
        recursive: bool = True,
        file_count: int = 0,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO document_watchers (
                    id, watch_path, status, recursive, file_count, last_scan
                )
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(watch_path) DO UPDATE SET
                    status = excluded.status,
                    recursive = excluded.recursive,
                    file_count = excluded.file_count,
                    last_scan = CURRENT_TIMESTAMP
                """,
                (watcher_id, watch_path, status, 1 if recursive else 0, file_count),
            )
            await self._db.commit()

    async def list_document_watchers(self) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM document_watchers ORDER BY created_at ASC") as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def update_document_watcher_scan(self, watch_path: str, file_count: int) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                "UPDATE document_watchers SET file_count = ?, last_scan = CURRENT_TIMESTAMP WHERE watch_path = ?",
                (file_count, watch_path),
            )
            await self._db.commit()

    async def delete_document_watcher(self, watch_path: str) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute("DELETE FROM document_watchers WHERE watch_path = ?", (watch_path,))
            await self._db.commit()

    async def link_document_memory(
        self,
        link_id: str,
        document_id: str,
        memory_id: str,
        concept: str,
        importance: float = 0.7,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO document_memory_links (id, document_id, memory_id, concept, importance)
                VALUES (?, ?, ?, ?, ?)
                """,
                (link_id, document_id, memory_id, concept, importance),
            )
            await self._db.commit()

    async def list_document_memory_links(self, document_id: str) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            """
            SELECT l.*, m.content AS memory_content, m.source_type
            FROM document_memory_links l
            JOIN semantic_memory m ON l.memory_id = m.id
            WHERE l.document_id = ?
            ORDER BY l.importance DESC
            """,
            (document_id,),
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def get_document_context(self, document_id: str, max_chunks: int = 5) -> Dict[str, Any]:
        """Fetch complete document metadata, top chunks, and memory links."""
        doc = await self.get_indexed_document(document_id)
        if not doc:
            return {}

        chunks = await self.get_document_chunks(document_id)
        links = await self.list_document_memory_links(document_id)

        return {
            "document": doc,
            "chunks": chunks[:max_chunks],
            "total_chunks": len(chunks),
            "memory_links": links,
        }

    async def add_semantic_memory(
        self,
        memory_id: str,
        content: str,
        source_type: str = "web_page",
        source_uri: Optional[str] = None,
        importance: float = 0.5,
        category: str = "knowledge",
        storage_type: str = "permanent",
        is_explicit: bool = False,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO semantic_memory (id, content, source_type, source_uri, importance)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    content = excluded.content,
                    importance = excluded.importance
                """,
                (memory_id, content, source_type, source_uri, importance),
            )
            await self._db.commit()

    # ==================== BROWSER INTELLIGENCE CRUD ====================

    async def create_browser_session(
        self,
        session_id: str,
        session_name: str,
        permission_ring: int = 1,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO browser_sessions (id, session_name, status, permission_ring, created_at)
                VALUES (?, ?, 'ACTIVE', ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    session_name = excluded.session_name,
                    permission_ring = excluded.permission_ring
                """,
                (session_id, session_name, permission_ring),
            )
            await self._db.commit()

    async def close_browser_session(self, session_id: str, status: str = "CLOSED") -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                UPDATE browser_sessions
                SET status = ?, closed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (status, session_id),
            )
            await self._db.commit()

    async def get_browser_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM browser_sessions WHERE id = ?", (session_id,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def list_browser_sessions(self, limit: int = 50) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM browser_sessions ORDER BY created_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def store_visited_page(
        self,
        page_id: str,
        url: str,
        domain: str,
        content_hash_sha256: str,
        session_id: Optional[str] = None,
        title: str = "",
        document_id: Optional[str] = None,
        summary: str = "",
        trust_level: str = "UNVERIFIED",
        permission_ring: int = 1,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO browser_visited_pages (
                    id, session_id, url, title, domain, content_hash_sha256,
                    document_id, summary, trust_level, permission_ring, visited_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    title = excluded.title,
                    content_hash_sha256 = excluded.content_hash_sha256,
                    document_id = excluded.document_id,
                    summary = excluded.summary,
                    trust_level = excluded.trust_level,
                    permission_ring = excluded.permission_ring,
                    visited_at = CURRENT_TIMESTAMP
                """,
                (
                    page_id,
                    session_id,
                    url,
                    title,
                    domain,
                    content_hash_sha256,
                    document_id,
                    summary,
                    trust_level,
                    permission_ring,
                ),
            )
            if session_id:
                await self._db.execute(
                    "UPDATE browser_sessions SET total_pages_visited = total_pages_visited + 1 WHERE id = ?",
                    (session_id,),
                )
            await self._db.commit()

    async def get_page_by_hash(self, content_hash_sha256: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM browser_visited_pages WHERE content_hash_sha256 = ? ORDER BY visited_at DESC LIMIT 1",
            (content_hash_sha256,),
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def get_page_by_url(self, url: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM browser_visited_pages WHERE url = ? ORDER BY visited_at DESC LIMIT 1",
            (url,),
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def list_visited_pages(self, limit: int = 50) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM browser_visited_pages ORDER BY visited_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def store_search_history(
        self,
        history_id: str,
        query: str,
        engine: str = "duckduckgo",
        results: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            results_json = json.dumps(results or [])
            await self._db.execute(
                """
                INSERT INTO browser_search_history (id, query, engine, results_json, created_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (history_id, query, engine, results_json),
            )
            await self._db.commit()

    async def list_search_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM browser_search_history ORDER BY created_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            res = []
            for r in rows:
                d = dict(r)
                if d.get("results_json"):
                    try:
                        d["results_json"] = json.loads(d["results_json"])
                    except Exception:
                        pass
                res.append(d)
            return res

    async def store_research_insight(
        self,
        insight_id: str,
        query: str,
        sources: Optional[List[str]] = None,
        findings: Optional[List[str]] = None,
        confidence: float = 0.90,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            sources_json = json.dumps(sources or [])
            findings_json = json.dumps(findings or [])
            await self._db.execute(
                """
                INSERT INTO browser_research_insights (
                    id, query, sources_json, findings_json, confidence, created_at
                )
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (insight_id, query, sources_json, findings_json, confidence),
            )
            await self._db.commit()

    async def list_research_insights(self, limit: int = 50) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM browser_research_insights ORDER BY created_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            res = []
            for r in rows:
                d = dict(r)
                if d.get("sources_json"):
                    try:
                        d["sources_json"] = json.loads(d["sources_json"])
                    except Exception:
                        pass
                if d.get("findings_json"):
                    try:
                        d["findings_json"] = json.loads(d["findings_json"])
                    except Exception:
                        pass
                res.append(d)
            return res

    async def upsert_domain_trust(
        self,
        domain: str,
        trust_level: str = "UNVERIFIED",
        category: str = "UNKNOWN",
        notes: str = "",
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO browser_domain_trust (domain, trust_level, category, notes, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(domain) DO UPDATE SET
                    trust_level = excluded.trust_level,
                    category = excluded.category,
                    notes = excluded.notes,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (domain.lower().strip(), trust_level, category, notes),
            )
            await self._db.commit()

    async def get_domain_trust(self, domain: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM browser_domain_trust WHERE domain = ?", (domain.lower().strip(),)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def list_domain_trust(self, limit: int = 100) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM browser_domain_trust ORDER BY domain ASC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def record_browser_change_event(
        self,
        event_id: str,
        url: str,
        domain: str,
        old_hash: Optional[str],
        new_hash: str,
        diff_summary: str = "",
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO browser_change_events (id, url, domain, old_hash, new_hash, diff_summary, detected_at)
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (event_id, url, domain, old_hash, new_hash, diff_summary),
            )
            await self._db.commit()

    async def list_browser_change_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM browser_change_events ORDER BY detected_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # Life Intelligence Storage CRUD Operations (`core/life/`)
    # =========================================================================

    # 1. Life Tasks
    async def create_life_task(
        self,
        task_id: str,
        title: str,
        description: str = "",
        category: str = "PERSONAL",
        status: str = "PENDING",
        priority: int = 3,
        energy_level: str = "MEDIUM",
        estimated_minutes: int = 30,
        due_date: Optional[str] = None,
        parent_goal_id: Optional[str] = None,
        permission_ring: int = 1,
        tags: Optional[List[str]] = None,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            tags_json = json.dumps(tags or [])
            await self._db.execute(
                """
                INSERT INTO life_tasks (
                    id, title, description, category, status, priority,
                    energy_level, estimated_minutes, due_date, parent_goal_id,
                    permission_ring, tags_json, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (
                    task_id, title, description, category, status, priority,
                    energy_level, estimated_minutes, due_date, parent_goal_id,
                    permission_ring, tags_json,
                ),
            )
            await self._db.commit()

    async def get_life_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM life_tasks WHERE id = ?", (task_id,)) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            d = dict(row)
            d["tags"] = json.loads(d.get("tags_json") or "[]")
            return d

    async def update_life_task(
        self,
        task_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        category: Optional[str] = None,
        status: Optional[str] = None,
        priority: Optional[int] = None,
        energy_level: Optional[str] = None,
        estimated_minutes: Optional[int] = None,
        due_date: Optional[str] = None,
        parent_goal_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> bool:
        async with self._lock:
            assert self._db is not None
            updates = []
            params = []
            if title is not None:
                updates.append("title = ?")
                params.append(title)
            if description is not None:
                updates.append("description = ?")
                params.append(description)
            if category is not None:
                updates.append("category = ?")
                params.append(category)
            if status is not None:
                updates.append("status = ?")
                params.append(status)
                if status == "COMPLETED":
                    updates.append("completed_at = CURRENT_TIMESTAMP")
            if priority is not None:
                updates.append("priority = ?")
                params.append(priority)
            if energy_level is not None:
                updates.append("energy_level = ?")
                params.append(energy_level)
            if estimated_minutes is not None:
                updates.append("estimated_minutes = ?")
                params.append(estimated_minutes)
            if due_date is not None:
                updates.append("due_date = ?")
                params.append(due_date)
            if parent_goal_id is not None:
                updates.append("parent_goal_id = ?")
                params.append(parent_goal_id)
            if tags is not None:
                updates.append("tags_json = ?")
                params.append(json.dumps(tags))

            if not updates:
                return False

            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(task_id)

            sql = f"UPDATE life_tasks SET {', '.join(updates)} WHERE id = ?"
            cur = await self._db.execute(sql, tuple(params))
            await self._db.commit()
            return cur.rowcount > 0

    async def complete_life_task(self, task_id: str) -> bool:
        return await self.update_life_task(task_id, status="COMPLETED")

    async def list_life_tasks(
        self,
        status: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        assert self._db is not None
        sql = "SELECT * FROM life_tasks"
        conditions = []
        params: List[Any] = []
        if status:
            conditions.append("status = ?")
            params.append(status)
        if category:
            conditions.append("category = ?")
            params.append(category)
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY priority DESC, created_at DESC LIMIT ?"
        params.append(limit)

        async with self._db.execute(sql, tuple(params)) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["tags"] = json.loads(d.get("tags_json") or "[]")
                results.append(d)
            return results

    async def delete_life_task(self, task_id: str) -> bool:
        async with self._lock:
            assert self._db is not None
            cur = await self._db.execute("DELETE FROM life_tasks WHERE id = ?", (task_id,))
            await self._db.commit()
            return cur.rowcount > 0

    # 2. Daily Context
    async def upsert_daily_context(
        self,
        context_id: str,
        date: str,
        sleep_hours: Optional[float] = None,
        energy_rating: int = 7,
        mood: str = "FOCUSED",
        location: str = "Home Office",
        focus_areas: Optional[List[str]] = None,
        notes: str = "",
        permission_ring: int = 1,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            focus_json = json.dumps(focus_areas or [])
            await self._db.execute(
                """
                INSERT INTO daily_context (
                    id, date, sleep_hours, energy_rating, mood, location,
                    focus_areas_json, notes, permission_ring, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                ON CONFLICT(date) DO UPDATE SET
                    sleep_hours = excluded.sleep_hours,
                    energy_rating = excluded.energy_rating,
                    mood = excluded.mood,
                    location = excluded.location,
                    focus_areas_json = excluded.focus_areas_json,
                    notes = excluded.notes,
                    permission_ring = excluded.permission_ring,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    context_id, date, sleep_hours, energy_rating, mood,
                    location, focus_json, notes, permission_ring,
                ),
            )
            await self._db.commit()

    async def get_daily_context(self, date: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM daily_context WHERE date = ?", (date,)) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            d = dict(row)
            d["focus_areas"] = json.loads(d.get("focus_areas_json") or "[]")
            return d

    async def list_daily_contexts(self, limit: int = 30) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM daily_context ORDER BY date DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["focus_areas"] = json.loads(d.get("focus_areas_json") or "[]")
                results.append(d)
            return results

    # 3. Habits
    async def create_habit(
        self,
        habit_id: str,
        title: str,
        description: str = "",
        frequency: str = "DAILY",
        target_time_of_day: str = "MORNING",
        is_active: bool = True,
        permission_ring: int = 1,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            await self._db.execute(
                """
                INSERT INTO habits (
                    id, title, description, frequency, target_time_of_day,
                    current_streak, longest_streak, total_completions,
                    is_active, permission_ring, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, 0, 0, 0, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (
                    habit_id, title, description, frequency, target_time_of_day,
                    1 if is_active else 0, permission_ring,
                ),
            )
            await self._db.commit()

    async def get_habit(self, habit_id: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def log_habit_completion(self, habit_id: str, date_str: str) -> bool:
        """Log a habit completion, increment streak, and record date."""
        async with self._lock:
            assert self._db is not None
            async with self._db.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)) as cur:
                row = await cur.fetchone()
                if not row:
                    return False
                habit = dict(row)

            # Check if already completed today
            if habit.get("last_completed_date") == date_str:
                return True

            new_streak = habit["current_streak"] + 1
            new_longest = max(habit["longest_streak"], new_streak)
            new_total = habit["total_completions"] + 1

            await self._db.execute(
                """
                UPDATE habits SET
                    current_streak = ?,
                    longest_streak = ?,
                    total_completions = ?,
                    last_completed_date = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (new_streak, new_longest, new_total, date_str, habit_id),
            )
            await self._db.commit()
            return True

    async def list_habits(self, active_only: bool = True) -> List[Dict[str, Any]]:
        assert self._db is not None
        sql = "SELECT * FROM habits"
        if active_only:
            sql += " WHERE is_active = 1"
        sql += " ORDER BY target_time_of_day ASC, created_at DESC"
        async with self._db.execute(sql) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def delete_habit(self, habit_id: str) -> bool:
        async with self._lock:
            assert self._db is not None
            cur = await self._db.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
            await self._db.commit()
            return cur.rowcount > 0

    # 4. Calendar Events
    async def create_calendar_event(
        self,
        event_id: str,
        title: str,
        start_time: str,
        end_time: str,
        description: str = "",
        all_day: bool = False,
        category: str = "WORK",
        location: Optional[str] = None,
        status: str = "SCHEDULED",
        attendees: Optional[List[str]] = None,
        permission_ring: int = 1,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            att_json = json.dumps(attendees or [])
            await self._db.execute(
                """
                INSERT INTO calendar_events (
                    id, title, description, start_time, end_time, all_day,
                    category, location, status, attendees_json,
                    permission_ring, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (
                    event_id, title, description, start_time, end_time,
                    1 if all_day else 0, category, location, status,
                    att_json, permission_ring,
                ),
            )
            await self._db.commit()

    async def get_calendar_event(self, event_id: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM calendar_events WHERE id = ?", (event_id,)) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            d = dict(row)
            d["attendees"] = json.loads(d.get("attendees_json") or "[]")
            d["all_day"] = bool(d.get("all_day", 0))
            return d

    async def update_calendar_event(
        self,
        event_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        status: Optional[str] = None,
        location: Optional[str] = None,
    ) -> bool:
        async with self._lock:
            assert self._db is not None
            updates = []
            params = []
            if title is not None:
                updates.append("title = ?")
                params.append(title)
            if description is not None:
                updates.append("description = ?")
                params.append(description)
            if start_time is not None:
                updates.append("start_time = ?")
                params.append(start_time)
            if end_time is not None:
                updates.append("end_time = ?")
                params.append(end_time)
            if status is not None:
                updates.append("status = ?")
                params.append(status)
            if location is not None:
                updates.append("location = ?")
                params.append(location)

            if not updates:
                return False

            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(event_id)

            sql = f"UPDATE calendar_events SET {', '.join(updates)} WHERE id = ?"
            cur = await self._db.execute(sql, tuple(params))
            await self._db.commit()
            return cur.rowcount > 0

    async def list_calendar_events(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        assert self._db is not None
        sql = "SELECT * FROM calendar_events"
        conditions = []
        params: List[Any] = []
        if start_date:
            conditions.append("start_time >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("end_time <= ?")
            params.append(end_date)
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY start_time ASC LIMIT ?"
        params.append(limit)

        async with self._db.execute(sql, tuple(params)) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["attendees"] = json.loads(d.get("attendees_json") or "[]")
                d["all_day"] = bool(d.get("all_day", 0))
                results.append(d)
            return results

    async def delete_calendar_event(self, event_id: str) -> bool:
        async with self._lock:
            assert self._db is not None
            cur = await self._db.execute("DELETE FROM calendar_events WHERE id = ?", (event_id,))
            await self._db.commit()
            return cur.rowcount > 0

    # 5. Decisions Journal
    async def create_decision(
        self,
        decision_id: str,
        title: str,
        context: str,
        options: Optional[List[str]] = None,
        chosen_option: Optional[str] = None,
        rationale: str = "",
        confidence: float = 0.85,
        impact_level: str = "MEDIUM",
        status: str = "EVALUATING",
        expected_outcome: Optional[str] = None,
        actual_outcome: Optional[str] = None,
        quality_score: Optional[float] = None,
        lessons: Optional[List[str]] = None,
        tags: Optional[List[str]] = None,
        review_date: Optional[str] = None,
        outcome_notes: Optional[str] = None,
        permission_ring: int = 1,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            options_json = json.dumps(options or [])
            lessons_json = json.dumps(lessons or [])
            tags_json = json.dumps(tags or [])
            await self._db.execute(
                """
                INSERT INTO decisions (
                    id, title, context, options_json, chosen_option, rationale,
                    confidence, impact_level, status, expected_outcome, actual_outcome,
                    quality_score, lessons_json, tags_json, review_date, outcome_notes,
                    permission_ring, created_at, decided_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
                """,
                (
                    decision_id, title, context, options_json, chosen_option, rationale,
                    confidence, impact_level, status, expected_outcome, actual_outcome,
                    quality_score, lessons_json, tags_json, review_date, outcome_notes,
                    permission_ring,
                    time.strftime("%Y-%m-%d %H:%M:%S") if status in ("DECIDED", "REVIEWED") else None,
                ),
            )
            await self._db.commit()

    async def get_decision(self, decision_id: str) -> Optional[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            d = dict(row)
            d["options"] = json.loads(d.get("options_json") or "[]")
            d["lessons"] = json.loads(d.get("lessons_json") or "[]")
            d["tags"] = json.loads(d.get("tags_json") or "[]")
            return d

    async def update_decision(
        self,
        decision_id: str,
        chosen_option: Optional[str] = None,
        rationale: Optional[str] = None,
        status: Optional[str] = None,
        expected_outcome: Optional[str] = None,
        actual_outcome: Optional[str] = None,
        quality_score: Optional[float] = None,
        lessons: Optional[List[str]] = None,
        tags: Optional[List[str]] = None,
        outcome_notes: Optional[str] = None,
        review_date: Optional[str] = None,
    ) -> bool:
        async with self._lock:
            assert self._db is not None
            updates = []
            params = []
            if chosen_option is not None:
                updates.append("chosen_option = ?")
                params.append(chosen_option)
            if rationale is not None:
                updates.append("rationale = ?")
                params.append(rationale)
            if status is not None:
                updates.append("status = ?")
                params.append(status)
                if status == "DECIDED":
                    updates.append("decided_at = CURRENT_TIMESTAMP")
                elif status == "REVIEWED":
                    updates.append("reviewed_at = CURRENT_TIMESTAMP")
            if expected_outcome is not None:
                updates.append("expected_outcome = ?")
                params.append(expected_outcome)
            if actual_outcome is not None:
                updates.append("actual_outcome = ?")
                params.append(actual_outcome)
            if quality_score is not None:
                updates.append("quality_score = ?")
                params.append(quality_score)
            if lessons is not None:
                updates.append("lessons_json = ?")
                params.append(json.dumps(lessons))
            if tags is not None:
                updates.append("tags_json = ?")
                params.append(json.dumps(tags))
            if outcome_notes is not None:
                updates.append("outcome_notes = ?")
                params.append(outcome_notes)
            if review_date is not None:
                updates.append("review_date = ?")
                params.append(review_date)

            if not updates:
                return False

            params.append(decision_id)
            sql = f"UPDATE decisions SET {', '.join(updates)} WHERE id = ?"
            cur = await self._db.execute(sql, tuple(params))
            await self._db.commit()
            return cur.rowcount > 0

    async def list_decisions(
        self,
        status: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        assert self._db is not None
        sql = "SELECT * FROM decisions"
        params: List[Any] = []
        if status:
            sql += " WHERE status = ?"
            params.append(status)
        sql += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        async with self._db.execute(sql, tuple(params)) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["options"] = json.loads(d.get("options_json") or "[]")
                d["lessons"] = json.loads(d.get("lessons_json") or "[]")
                d["tags"] = json.loads(d.get("tags_json") or "[]")
                results.append(d)
            return results

    async def delete_decision(self, decision_id: str) -> bool:
        async with self._lock:
            assert self._db is not None
            cur = await self._db.execute("DELETE FROM decisions WHERE id = ?", (decision_id,))
            await self._db.commit()
            return cur.rowcount > 0

    # 6. Wisdom Principles
    async def create_wisdom_principle(
        self,
        wisdom_id: str,
        principle: str,
        context: str = "",
        source_type: str = "DECISION_REVIEW",
        applicability: Optional[List[str]] = None,
        strength_score: float = 0.85,
    ) -> None:
        async with self._lock:
            assert self._db is not None
            app_json = json.dumps(applicability or [])
            await self._db.execute(
                """
                INSERT INTO wisdom_principles (
                    id, principle, context, source_type, applicability_json,
                    strength_score, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (wisdom_id, principle, context, source_type, app_json, strength_score),
            )
            await self._db.commit()

    async def list_wisdom_principles(self, limit: int = 50) -> List[Dict[str, Any]]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM wisdom_principles ORDER BY strength_score DESC, created_at DESC LIMIT ?",
            (limit,),
        ) as cur:
            rows = await cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["applicability"] = json.loads(d.get("applicability_json") or "[]")
                results.append(d)
            return results

    async def delete_wisdom_principle(self, wisdom_id: str) -> bool:
        async with self._lock:
            assert self._db is not None
            cur = await self._db.execute("DELETE FROM wisdom_principles WHERE id = ?", (wisdom_id,))
            await self._db.commit()
            return cur.rowcount > 0






