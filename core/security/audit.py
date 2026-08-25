"""Security Audit Logger for tracking permission decisions and Ring elevations."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List
from pydantic import BaseModel, Field
from .permissions import PermissionEvaluation, PermissionRing

logger = logging.getLogger("raj.security.audit")


class SecurityAuditEvent(BaseModel):
    event_id: str
    action_id: str
    tool: str
    ring: PermissionRing
    is_allowed: bool
    requires_confirmation: bool
    reason: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SecurityAuditLogger:
    """Records security audit trails."""

    def __init__(self):
        self._events: List[SecurityAuditEvent] = []

    def log_evaluation(self, action_id: str, tool: str, eval_res: PermissionEvaluation) -> SecurityAuditEvent:
        event = SecurityAuditEvent(
            event_id=f"sec_{len(self._events)+1}",
            action_id=action_id,
            tool=tool,
            ring=eval_res.ring,
            is_allowed=eval_res.is_allowed,
            requires_confirmation=eval_res.requires_user_confirmation,
            reason=eval_res.audit_reason,
        )
        self._events.append(event)
        if not eval_res.is_allowed:
            logger.warning(f"Security Alert: Blocked action {action_id} ({tool}) on {eval_res.ring.value}: {eval_res.audit_reason}")
        else:
            logger.info(f"Security Audit: Approved action {action_id} ({tool}) on {eval_res.ring.value}")
        return event

    def get_events(self, limit: int = 50) -> List[SecurityAuditEvent]:
        return self._events[-limit:]
