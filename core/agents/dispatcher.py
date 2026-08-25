"""Agent Dispatcher delegating tasks from Cognitive Orchestrator to specialized workers."""

import logging
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple
from ..memory.database import DatabaseManager
from .base import BaseAgent
from .memory_sync import AgentMemorySync
from .models import AgentTaskExecution, AgentType
from .registry import AgentRegistry

logger = logging.getLogger("raj.agents.dispatcher")


class AgentDispatcher:
    """Orchestrates dynamic agent selection, permission validation, execution, and execution logging."""

    def __init__(
        self,
        registry: AgentRegistry,
        db: Optional[DatabaseManager] = None,
        memory_sync: Optional[AgentMemorySync] = None,
    ):
        self.registry = registry
        self.db = db
        self.memory_sync = memory_sync or (AgentMemorySync(db) if db else None)

    def select_agent_for_task(self, task: str) -> Optional[BaseAgent]:
        """Infer best specialized subagent based on query intent."""
        t_lower = task.lower().strip()

        # 1. Audit triggers
        if any(w in t_lower for w in ["audit", "system health", "diagnose", "check health", "integrity", "verify system"]):
            return self.registry.get("auditor")

        # 2. Learning / Coach triggers
        if any(w in t_lower for w in ["how to learn", "how should i learn", "how should i study", "coach", "roadmap", "curriculum", "study plan", "learn deep learning", "learn python"]):
            return self.registry.get("learning_coach")

        # 3. Research triggers
        if any(w in t_lower for w in ["research", "investigate", "explore", "literature", "what is", "survey", "overview of"]):
            return self.registry.get("researcher")

        # Default fallback to researcher
        return self.registry.get("researcher")

    async def dispatch(
        self,
        task: str,
        agent_type_or_name: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Any, str]:
        """
        Execute task through the appropriate agent:
        1. Select suitable agent.
        2. Execute within permission ring boundaries.
        3. Record execution to SQLite agent_executions table.
        4. Sync important findings to semantic memory.
        5. Return (raw_result, formatted_summary).
        """
        agent = self.registry.get(agent_type_or_name) if agent_type_or_name else self.select_agent_for_task(task)
        if not agent:
            raise ValueError(f"No suitable subagent found for task: '{task}'")

        exec_id = f"exec_{uuid.uuid4().hex[:8]}"
        start_time = time.time()
        logger.info(f"Dispatching task to '{agent.name}' (Ring: {agent.permission_ring.value})...")

        try:
            raw_result = await agent.execute(task, context)
            summary = await agent.summarize(raw_result)
            latency_ms = int((time.time() - start_time) * 1000)
            status = "completed"

            # 1. Record execution audit in SQLite
            if self.db:
                await self.db.record_agent_execution(
                    exec_id=exec_id,
                    agent_name=agent.name,
                    task=task,
                    permission_ring=agent.permission_ring.value,
                    status=status,
                    result=summary[:500],
                    latency_ms=latency_ms,
                )

            # 2. Sync to long-term semantic memory
            if self.memory_sync:
                await self.memory_sync.sync_result(agent.name, task, raw_result)

            logger.info(f"Agent '{agent.name}' completed task in {latency_ms}ms.")
            return raw_result, summary

        except Exception as e:
            latency_ms = int((time.time() - start_time) * 1000)
            logger.error(f"Agent '{agent.name}' execution failed: {e}")
            if self.db:
                await self.db.record_agent_execution(
                    exec_id=exec_id,
                    agent_name=agent.name,
                    task=task,
                    permission_ring=agent.permission_ring.value,
                    status="failed",
                    result=str(e),
                    latency_ms=latency_ms,
                )
            raise e
