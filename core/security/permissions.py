"""Permission Ring Security Definitions for RAJ OS."""

from enum import Enum
from typing import Optional
from pydantic import BaseModel


class PermissionRing(str, Enum):
    RING_0 = "RING_0"  # Internal reasoning, memory queries, state evaluation (AUTO APPROVE)
    RING_1 = "RING_1"  # Read-only operations (filesystem.read, status checks) (AUTO APPROVE)
    RING_2 = "RING_2"  # Local workspace modification (filesystem.write, git commit) (LOG + APPROVE)
    RING_3 = "RING_3"  # External communication / network APIs / web requests (CONFIRM/LOG)
    RING_4 = "RING_4"  # Critical OS operations / root / destructive commands (EXPLICIT USER BLOCK/CONFIRM)


class PermissionEvaluation(BaseModel):
    """Result of evaluating an ActionProposal against Permission Rings."""

    ring: PermissionRing
    is_allowed: bool = True
    requires_user_confirmation: bool = False
    audit_reason: str = ""
