"""Action Proposal Registry for persisting and querying proposed actions."""

import json
import logging
import time
from typing import Dict, List, Optional
from ..memory.database import DatabaseManager
from .models import ActionProposal, ActionStatus

logger = logging.getLogger("raj.actions.registry")


class ActionRegistry:
    """Registry maintaining active and historical ActionProposals."""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db
        self._in_memory: Dict[str, ActionProposal] = {}

    async def register(self, proposal: ActionProposal) -> ActionProposal:
        """Register a new action proposal."""
        self._in_memory[proposal.id] = proposal

        if self.db and self.db._db:
            try:
                await self.db.record_action_proposal(
                    proposal_id=proposal.id,
                    session_id=None,
                    task_id=proposal.task_id,
                    agent_name="CognitiveOrchestrator",
                    intent=proposal.intent,
                    target_tool=proposal.tool,
                    arguments=proposal.arguments,
                    risk_level=proposal.risk_level,
                    status=proposal.status.value,
                )
            except Exception as e:
                logger.error(f"Failed to record action proposal in database: {e}")

        return proposal

    async def get(self, action_id: str) -> Optional[ActionProposal]:
        return self._in_memory.get(action_id)

    async def list_proposals(self, status: Optional[ActionStatus] = None) -> List[ActionProposal]:
        if status:
            return [p for p in self._in_memory.values() if p.status == status]
        return list(self._in_memory.values())

    async def update_status(
        self, action_id: str, new_status: ActionStatus, result: Optional[Dict] = None
    ) -> Optional[ActionProposal]:
        if action_id in self._in_memory:
            prop = self._in_memory[action_id]
            prop.status = new_status
            if new_status == ActionStatus.EXECUTED:
                prop.executed_at = time.time()
            if result:
                prop.result = result
            return prop
        return None
