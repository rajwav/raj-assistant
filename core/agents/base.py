"""Base class defining the contract for single-orchestrator specialized subagents."""

from abc import ABC, abstractmethod
import logging
import time
import uuid
from typing import Any, Dict, List, Optional
from ..security.permissions import PermissionRing
from .models import AgentProfile, AgentStatus, AgentType

logger = logging.getLogger("raj.agents.base")


class BaseAgent(ABC):
    """Abstract Base Worker Agent with bounded permissions and life cycle."""

    def __init__(
        self,
        name: str,
        agent_type: AgentType,
        purpose: str,
        allowed_capabilities: List[str],
        permission_ring: PermissionRing = PermissionRing.RING_1,
    ):
        self.id = f"agent_{uuid.uuid4().hex[:6]}"
        self.name = name
        self.agent_type = agent_type
        self.purpose = purpose
        self.allowed_capabilities = allowed_capabilities
        self.permission_ring = permission_ring
        self.status = AgentStatus.AVAILABLE
        self.created_at = time.time()

    def get_profile(self) -> AgentProfile:
        """Return agent metadata profile."""
        return AgentProfile(
            id=self.id,
            name=self.name,
            agent_type=self.agent_type,
            purpose=self.purpose,
            allowed_capabilities=self.allowed_capabilities,
            permission_ring=self.permission_ring,
            status=self.status,
            created_at=self.created_at,
        )

    @abstractmethod
    async def analyze(self, task: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Assess task complexity, parameters, and prerequisites."""
        pass

    @abstractmethod
    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> Any:
        """Perform specialized domain reasoning and synthesis."""
        pass

    @abstractmethod
    async def summarize(self, result: Any) -> str:
        """Render a concise markdown/text summary of the execution result."""
        pass

    async def shutdown(self) -> None:
        """Release ephemeral memory or connections."""
        self.status = AgentStatus.TERMINATED
        logger.info(f"Agent '{self.name}' ({self.id}) shut down.")
