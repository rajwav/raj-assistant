"""Context Assembler for RAJ OS Intelligence Engine."""

import os
from pathlib import Path
import subprocess
from typing import Any, Dict, List, Optional

from ..memory.database import DatabaseManager
from ..router.types import ChatMessage, MessageRole
from .persona import PersonaManager, UserProfile
from .token_budget import TokenBudgetManager
from .types import AssembledContext, ContextSection, TokenBudget

CORE_SYSTEM_DIRECTIVE = """You are RAJ OS (Personal AI Operating System) — an autonomous, high-agency intelligence runtime.
You think rigorously, optimize for developer velocity, deliver production-grade code, and respect the user's explicit preferences and goals."""


class ContextAssembler:
    """Dynamically gathers and synthesizes multi-tier context before every model call."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        persona_path: Optional[Path | str] = None,
        token_budget: Optional[TokenBudget] = None,
    ):
        self.db = db
        self.persona_mgr = PersonaManager(persona_path)
        self.budget_mgr = TokenBudgetManager(token_budget or TokenBudget())

    def _get_project_context(self) -> str:
        """Inspect active project, technologies, files, frameworks, and git status."""
        try:
            from ..workspace.scanner import WorkspaceScanner
            from ..workspace.git_intelligence import GitAnalyzer

            cwd = Path.cwd()
            scanner = WorkspaceScanner(cwd)
            profile = scanner.scan()
            git_analyzer = GitAnalyzer(cwd)
            git_info = git_analyzer.analyze()

            fws = ", ".join(profile.frameworks) if profile.frameworks else "None"
            dbs = ", ".join(profile.databases) if profile.databases else "None"
            entries = ", ".join(profile.entry_points[:3]) if profile.entry_points else "None"

            git_str = f"Branch: {git_info.branch}"
            if git_info.has_uncommitted_changes:
                git_str += f" ({len(git_info.modified_files)} modified files)"
            elif git_info.is_git_repo:
                git_str += " (Clean)"

            return (
                f"### ACTIVE WORKSPACE CONTEXT (PROJECT INTELLIGENCE)\n"
                f"- Project: {profile.name}\n"
                f"- Primary Language: {profile.primary_language}\n"
                f"- Frameworks: {fws}\n"
                f"- Database: {dbs}\n"
                f"- Files: {profile.total_files} files across {profile.total_directories} directories\n"
                f"- Entry Points: {entries}\n"
                f"- Git Status: {git_str}\n"
                f"- Working Directory: {cwd}\n"
            )
        except Exception:
            cwd = Path.cwd()
            return f"### ACTIVE WORKSPACE CONTEXT\n- Current Working Directory: {cwd}\n"

    async def _get_goals_context(self) -> str:
        """Fetch active strategic goals and milestones from SQLite database."""
        if not self.db:
            return ""
        try:
            goals = await self.db.list_goals(status="active")
            if not goals:
                return ""
            lines = ["### ACTIVE STRATEGIC GOALS"]
            for g in goals[:3]:
                desc = f" ({g['description']})" if g.get("description") else ""
                lines.append(f"- [Priority {g['priority']}] {g['title']}{desc}")
            return "\n".join(lines) + "\n"
        except Exception:
            return ""

    async def _get_corrections_context(self) -> str:
        """Fetch active user corrections and learned preferences from SQLite."""
        if not self.db:
            return ""
        try:
            corrections = await self.db.get_active_corrections()
            if not corrections:
                return ""
            lines = ["### LEARNED USER CORRECTIONS & RULES"]
            for c in corrections[:5]:
                lines.append(f"- Rule [{c['category']}]: {c['learned_rule']}")
            return "\n".join(lines) + "\n"
        except Exception:
            return ""

    async def _get_memories_context(self, user_query: str) -> str:
        """Retrieve relevant semantic memories matching the user query."""
        if not self.db or not self.db._db:
            return ""
        try:
            from ..memory.retrieval_service import MemoryRetrievalService
            retrieval_service = MemoryRetrievalService(self.db)
            memories = await retrieval_service.retrieve_relevant_context(user_query, top_k=5, min_relevance=0.20)
            return retrieval_service.format_context_block(memories)
        except Exception:
            return ""

    async def assemble(
        self,
        user_query: str,
        history: Optional[List[ChatMessage]] = None,
        session_id: Optional[str] = None,
    ) -> AssembledContext:
        """Assemble the complete context payload for a user query."""
        sections: List[ContextSection] = []

        # 1. Core Operating Directive (Priority 1)
        sections.append(ContextSection(title="Core Directive", content=CORE_SYSTEM_DIRECTIVE, priority=1))

        # 2. User Persona (Priority 1)
        persona_snippet = self.persona_mgr.to_system_prompt_snippet()
        sections.append(ContextSection(title="User Persona", content=persona_snippet, priority=1))

        # 3. Active Goals (Priority 2)
        goals_snippet = await self._get_goals_context()
        if goals_snippet:
            sections.append(ContextSection(title="Active Goals", content=goals_snippet, priority=2))

        # 4. Learned Corrections (Priority 2)
        corrections_snippet = await self._get_corrections_context()
        if corrections_snippet:
            sections.append(ContextSection(title="Learned Rules", content=corrections_snippet, priority=2))

        # 5. Relevant Cognitive Memories (Priority 2)
        memories_snippet = await self._get_memories_context(user_query)
        if memories_snippet:
            sections.append(ContextSection(title="Cognitive Memories", content=memories_snippet, priority=2))

        # 6. Project & Workspace State (Priority 3)
        project_snippet = self._get_project_context()
        sections.append(ContextSection(title="Project State", content=project_snippet, priority=3))

        # Assemble system prompt within allocated system token budget
        system_prompt, included_sections = self.budget_mgr.assemble_sections_within_budget(
            sections, self.budget_mgr.budget.system_prompt_budget
        )

        # 6. Assemble History Messages
        raw_history = list(history or [])
        # If session_id provided and history is empty, fetch from database
        if not raw_history and self.db and session_id:
            try:
                db_messages = await self.db.get_recent_messages(session_id, limit=20)
                for m in db_messages:
                    raw_history.append(ChatMessage(role=MessageRole(m["sender"]), content=m["content"]))
            except Exception:
                pass

        # Trim conversation history to history budget
        trimmed_history = self.budget_mgr.trim_history(raw_history, self.budget_mgr.budget.history_budget)

        # Final message payload: System Message + Trimmed History + Current Query
        final_messages: List[ChatMessage] = [
            ChatMessage(role=MessageRole.SYSTEM, content=system_prompt)
        ]
        final_messages.extend(trimmed_history)
        final_messages.append(ChatMessage(role=MessageRole.USER, content=user_query))

        # Compute total token estimate
        total_tokens = sum(self.budget_mgr.estimate_tokens(m.content) for m in final_messages)

        return AssembledContext(
            system_prompt=system_prompt,
            messages=final_messages,
            total_tokens_estimated=total_tokens,
            sections=included_sections,
            metadata={
                "included_sections_count": len(included_sections),
                "history_turns": len(trimmed_history),
                "user_name": self.persona_mgr.current.name,
            },
        )
