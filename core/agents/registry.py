"""Subagent Registry managing active worker instances and capabilities."""

import logging
from typing import Any, Dict, List, Optional
from .base import BaseAgent
from .models import AgentProfile, AgentStatus, AgentType

logger = logging.getLogger("raj.agents.registry")


class AgentRegistry:
    """Central registry tracking initialized worker subagents."""

    def __init__(self):
        self._agents: Dict[str, BaseAgent] = {}

    def register(self, agent: BaseAgent) -> None:
        """Register an agent instance."""
        self._agents[agent.name.lower()] = agent
        self._agents[agent.agent_type.value.lower()] = agent
        logger.info(f"Registered Subagent: '{agent.name}' (Type: {agent.agent_type.value})")

    def get(self, name_or_type: str) -> Optional[BaseAgent]:
        """Look up agent by name or type."""
        key = name_or_type.strip().lower()
        return self._agents.get(key)

    def list_agents(self) -> List[BaseAgent]:
        """Return list of distinct agent instances."""
        unique_agents = {}
        for a in self._agents.values():
            unique_agents[a.id] = a
        return list(unique_agents.values())

    def list_profiles(self) -> List[AgentProfile]:
        """Return list of distinct agent profiles."""
        return [a.get_profile() for a in self.list_agents()]
