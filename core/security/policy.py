"""Security Policy Manager for evaluating Permission Rings on Action Proposals."""

import re
from typing import Dict
from ..actions.models import ActionProposal
from .permissions import PermissionEvaluation, PermissionRing

TOOL_RING_MAPPING: Dict[str, PermissionRing] = {
    # Ring 0: Internal reasoning
    "reasoning.plan": PermissionRing.RING_0,
    "memory.retrieve": PermissionRing.RING_0,
    
    # Ring 1: Read-only operations
    "filesystem.read": PermissionRing.RING_1,
    "filesystem.list": PermissionRing.RING_1,
    "terminal.info": PermissionRing.RING_1,
    "git.status": PermissionRing.RING_1,
    
    # Ring 2: Local workspace modification
    "filesystem.write": PermissionRing.RING_2,
    "filesystem.mkdir": PermissionRing.RING_2,
    "git.commit": PermissionRing.RING_2,
    "terminal.exec": PermissionRing.RING_2,
    
    # Ring 3: Network & External APIs
    "network.fetch": PermissionRing.RING_3,
    "api.call": PermissionRing.RING_3,
    
    # Ring 4: Critical OS & Root
    "terminal.sudo": PermissionRing.RING_4,
    "os.delete": PermissionRing.RING_4,
    "system.reboot": PermissionRing.RING_4,
}


class SecurityPolicyManager:
    """Evaluates security permissions and enforces user authorization gates."""

    def __init__(self, max_auto_approve_ring: PermissionRing = PermissionRing.RING_2):
        self.max_auto_approve_ring = max_auto_approve_ring

    def resolve_ring(self, tool_name: str, arguments: dict) -> PermissionRing:
        """Resolve the exact Permission Ring for a given tool and arguments."""
        if tool_name in TOOL_RING_MAPPING:
            base_ring = TOOL_RING_MAPPING[tool_name]
        else:
            # Fallback heuristic based on verb
            if any(tool_name.endswith(s) for s in [".read", ".list", ".status", ".get"]):
                base_ring = PermissionRing.RING_1
            elif any(tool_name.endswith(s) for s in [".write", ".mkdir", ".edit", ".create"]):
                base_ring = PermissionRing.RING_2
            elif any(tool_name.startswith(p) for p in ["network.", "http.", "browser."]):
                base_ring = PermissionRing.RING_3
            else:
                base_ring = PermissionRing.RING_2

        # Check for command elevation in terminal commands
        if "command" in arguments:
            cmd = str(arguments["command"]).strip()
            if cmd.startswith("sudo ") or "rm -rf" in cmd:
                return PermissionRing.RING_4

        return base_ring

    def evaluate(self, proposal: ActionProposal) -> PermissionEvaluation:
        """Evaluate an ActionProposal and return permission verdict."""
        resolved_ring = self.resolve_ring(proposal.tool, proposal.arguments)

        # Ring 0 & Ring 1: Auto Approve
        if resolved_ring in (PermissionRing.RING_0, PermissionRing.RING_1):
            return PermissionEvaluation(
                ring=resolved_ring,
                is_allowed=True,
                requires_user_confirmation=False,
                audit_reason=f"Auto-approved {resolved_ring.value} read-only/internal operation.",
            )

        # Ring 2: Local modification (Auto-approved if <= max_auto_approve_ring)
        if resolved_ring == PermissionRing.RING_2:
            return PermissionEvaluation(
                ring=resolved_ring,
                is_allowed=True,
                requires_user_confirmation=False,
                audit_reason="Approved local workspace modification with audit journaling.",
            )

        # Ring 3: Network / API operations
        if resolved_ring == PermissionRing.RING_3:
            return PermissionEvaluation(
                ring=resolved_ring,
                is_allowed=True,
                requires_user_confirmation=True,
                audit_reason="Requires confirmation for external communication/network egress.",
            )

        # Ring 4: Critical OS / destructive operations (Blocked by default)
        return PermissionEvaluation(
            ring=resolved_ring,
            is_allowed=False,
            requires_user_confirmation=True,
            audit_reason="BLOCKED: Critical OS / destructive operation requires explicit override.",
        )
