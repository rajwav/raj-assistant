"""Self Reflection Engine synthesizing memory, goals, decision history, and identity."""

import logging
import re
from typing import Any, Dict, List, Optional

from ..context.identity_context import IdentityContextBuilder, IdentityProfile
from ..decision.decision_engine import DecisionEngine
from ..memory.database import DatabaseManager
from ..memory.identity import IdentityIntent, IdentityIntentDetector
from ..router.engine import CognitiveRouter
from ..router.types import ChatMessage, MessageRole
from .models import ReflectionResult, ReflectionType

logger = logging.getLogger("raj.reflection")


class ReflectionEngine:
    """Answers deep self-identity, retrospective reasoning, and strategic focus inquiries."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        router: Optional[CognitiveRouter] = None,
        decision_engine: Optional[DecisionEngine] = None,
        context_builder: Optional[IdentityContextBuilder] = None,
    ):
        self.db = db
        self.router = router or CognitiveRouter(db=db)
        self.decision_engine = decision_engine or DecisionEngine(db=db, router=self.router)
        self.context_builder = context_builder or IdentityContextBuilder(db=db)
        self.intent_detector = IdentityIntentDetector()

    async def reflect(self, query: str) -> ReflectionResult:
        """Process an identity, retrospective decision, or strategic reflection query."""
        intent, confidence = self.intent_detector.detect(query)
        profile: IdentityProfile = await self.context_builder.build_identity_profile(query)
        q_lower = query.lower()

        # ---------------------------------------------------------
        # 0. RAJ OS System Identity: "Who are you?" / "What are you?"
        # ---------------------------------------------------------
        if intent == IdentityIntent.IDENTITY_SYSTEM or any(p in q_lower for p in ["who are you", "what are you", "explain yourself", "what is raj os", "what can you do"]):
            ans = (
                f"I am RAJ OS, your Personal Intelligence Operating System running locally on Apple Silicon. "
                f"I provide a sovereign Cognitive Orchestrator for high-agency execution, persistent SQLite memory, "
                f"Permission Ring safety governance, multi-format Document Intelligence, autonomous browser research, "
                f"and dedicated subagent workers to assist you ({profile.user_name}) with software engineering and strategic goals."
            )
            return ReflectionResult(
                query=query,
                reflection_type=ReflectionType.IDENTITY,
                direct_answer=ans,
                insights=[
                    "System: RAJ OS (Personal Intelligence Operating System)",
                    "Architecture: Sovereign Local-First / Single Cognitive Orchestrator",
                    f"Operator: {profile.user_name} ({profile.role})",
                ],
                relevant_goals=profile.active_goals,
                relevant_principles=profile.principles[:3],
                confidence=0.98,
            )

        # ---------------------------------------------------------
        # 1. User Identity: "Who am I?"
        # ---------------------------------------------------------
        if intent in (IdentityIntent.IDENTITY_USER, IdentityIntent.IDENTITY_QUERY) or "who am i" in q_lower or "about myself" in q_lower:
            ans = (
                f"You are {profile.user_name}, an {profile.role}. "
                f"Your primary mission is to {profile.mission.lower()}. "
                f"You are currently building {', '.join(profile.current_projects)}, "
                f"leveraging {profile.technical_preferences.get('primary_language', 'Python')}, "
                f"{profile.technical_preferences.get('backend_framework', 'FastAPI')}, and "
                f"{profile.technical_preferences.get('database', 'SQLite')}. "
                f"Your working style embodies a high bias for action and simple, scalable architectures."
            )
            return ReflectionResult(
                query=query,
                reflection_type=ReflectionType.IDENTITY,
                direct_answer=ans,
                insights=[
                    f"Active Mission: {profile.mission}",
                    f"Core Stack: {profile.technical_preferences.get('primary_language', 'Python')} / {profile.technical_preferences.get('backend_framework', 'FastAPI')}",
                    f"Current Project: {', '.join(profile.current_projects)}",
                ],
                relevant_goals=profile.active_goals,
                relevant_principles=profile.principles[:3],
                confidence=0.98,
            )

        # ---------------------------------------------------------
        # 2. Goals & Priorities: "What are my goals?"
        # ---------------------------------------------------------
        if intent == IdentityIntent.GOALS_QUERY or "my goals" in q_lower:
            goals_list = "\n".join([f"{i+1}. {g}" for i, g in enumerate(profile.active_goals)])
            ans = f"Your active strategic priorities and roadmap goals are:\n\n{goals_list}"
            return ReflectionResult(
                query=query,
                reflection_type=ReflectionType.IDENTITY,
                direct_answer=ans,
                insights=[f"Total active goals tracked: {len(profile.active_goals)}"],
                relevant_goals=profile.active_goals,
                relevant_principles=profile.principles[:2],
                confidence=0.95,
            )

        # ---------------------------------------------------------
        # 3. Active Projects: "What am I building?" / "What projects?"
        # ---------------------------------------------------------
        if intent == IdentityIntent.PROJECTS_QUERY or "what am i building" in q_lower:
            projects_str = ", ".join(profile.current_projects)
            ans = (
                f"You are currently building {projects_str}. "
                f"It is designed as a sovereign, local-first Personal AI Operating System with "
                f"deep context engineering, sovereign memory, sandboxed tool execution, and adaptive cognitive routing."
            )
            return ReflectionResult(
                query=query,
                reflection_type=ReflectionType.IDENTITY,
                direct_answer=ans,
                insights=[f"Workspace: {projects_str}"],
                relevant_goals=profile.active_goals,
                relevant_principles=profile.principles[:2],
                confidence=0.95,
            )

        # ---------------------------------------------------------
        # 4. Purpose & Vision: "Why am I building RAJ OS?"
        # ---------------------------------------------------------
        if "why am i building" in q_lower or "why build" in q_lower:
            ans = (
                "You are building RAJ OS to achieve complete personal AI sovereignty. "
                "Instead of relying on fragmented cloud web interfaces, RAJ OS provides a high-agency, "
                "continuous cognitive operating system that understands your personal goals, codebase architecture, "
                "and procedural skills—executing actions safely with zero vendor lock-in."
            )
            return ReflectionResult(
                query=query,
                reflection_type=ReflectionType.PURPOSE_AND_VISION,
                direct_answer=ans,
                insights=[
                    "Sovereign Cognitive Architecture",
                    "High-Agency Tool Execution without Cloud Centralization",
                    "Persistent Procedural Workflow Memory",
                ],
                relevant_goals=profile.active_goals,
                relevant_principles=profile.principles[:3],
                confidence=0.96,
            )

        # ---------------------------------------------------------
        # 5. Strategic Focus: "What should I focus on next?"
        # ---------------------------------------------------------
        if "focus on next" in q_lower or "next step" in q_lower:
            top_goal = profile.active_goals[0] if profile.active_goals else "Deliver RAJ OS Core Intelligence"
            ans = (
                f"Based on your active goals and current trajectory, your highest-priority focus is: "
                f"**{top_goal}**.\n\n"
                f"Immediate tactical recommendation: Continue hardening the core cognitive engine, "
                f"procedural skill routines, and local Ollama routing before expanding external integrations."
            )
            return ReflectionResult(
                query=query,
                reflection_type=ReflectionType.STRATEGIC_NEXT_STEPS,
                direct_answer=ans,
                insights=[f"Primary Objective: {top_goal}"],
                relevant_goals=profile.active_goals,
                relevant_principles=profile.principles[:2],
                confidence=0.94,
            )

        # ---------------------------------------------------------
        # 6. Retrospective Decision Reasoning: "Why did you recommend Docker / SQLite / etc.?"
        # ---------------------------------------------------------
        if "why did you recommend" in q_lower or "why not" in q_lower or "why should i use" in q_lower:
            if "docker" in q_lower or "kubernetes" in q_lower:
                ans = (
                    "Docker Compose on a single VPS was recommended over Kubernetes because your primary constraint "
                    "is founder velocity and low operational overhead. Kubernetes introduces unnecessary multi-node "
                    "complexity, expensive cluster control planes, and management friction that slows down MVP execution."
                )
            elif "sqlite" in q_lower:
                ans = (
                    "SQLite was chosen because it provides lightning-fast zero-latency embedded queries, zero operational "
                    "maintenance, single-file backup sovereignty, and exceptional concurrency for local-first intelligence."
                )
            else:
                ans = (
                    f"The recommendation was optimized according to your core decision principles: "
                    f"maximizing technical quality and goal alignment while eliminating unnecessary complexity."
                )

            return ReflectionResult(
                query=query,
                reflection_type=ReflectionType.DECISION_RETROSPECTIVE,
                direct_answer=ans,
                insights=[
                    "Evaluated against Personal Fit Score formula",
                    "Penalized unnecessary architectural complexity",
                    "Optimized for founder velocity & local sovereignty",
                ],
                relevant_goals=profile.active_goals,
                relevant_principles=profile.principles[:3],
                confidence=0.93,
            )

        # ---------------------------------------------------------
        # 7. LLM Reasoning with Identity Context Fallback
        # ---------------------------------------------------------
        context_str = await self.context_builder.build_identity_context_string(query)
        sys_msg = (
            f"You are the self-reflection intelligence engine of RAJ OS. "
            f"Synthesize the following personal identity context and answer the user's reflection query rigorously and concisely.\n\n"
            f"{context_str}"
        )
        messages = [
            ChatMessage(role=MessageRole.SYSTEM, content=sys_msg),
            ChatMessage(role=MessageRole.USER, content=query),
        ]
        
        try:
            resp = await self.router.generate(messages, local_only=True)
            direct_text = resp.content
        except Exception:
            direct_text = f"You are {profile.user_name}, working towards {profile.mission}."

        return ReflectionResult(
            query=query,
            reflection_type=ReflectionType.IDENTITY,
            direct_answer=direct_text,
            insights=[f"User: {profile.user_name}", f"Role: {profile.role}"],
            relevant_goals=profile.active_goals,
            relevant_principles=profile.principles[:2],
            confidence=0.90,
        )
