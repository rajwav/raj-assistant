"""Action Proposal Validator for safety constraints and syntax rules."""

from pathlib import Path
import re
from typing import Tuple
from .models import ActionProposal

FORBIDDEN_COMMAND_PATTERNS = [
    re.compile(r"\brm\s+-(?:r|rf|fr)\s+/(?:\s|$)", re.IGNORECASE),
    re.compile(r"\bmkfs\b", re.IGNORECASE),
    re.compile(r"\bdd\s+if=", re.IGNORECASE),
    re.compile(r"\bshutdown\b", re.IGNORECASE),
    re.compile(r"\breboot\b", re.IGNORECASE),
    re.compile(r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:", re.IGNORECASE),  # Fork bomb
]

RESTRICTED_PATHS = ["/etc", "/sys", "/System", "/Library/SystemConfiguration", "~/.ssh"]


class ActionValidator:
    """Validates ActionProposal safety constraints before permission evaluation."""

    def validate(self, proposal: ActionProposal) -> Tuple[bool, str]:
        if not proposal.tool or "." not in proposal.tool:
            return False, f"Invalid tool format '{proposal.tool}'. Must be 'category.action'."

        domain, verb = proposal.tool.split(".", 1)

        # 1. Filesystem validation
        if domain == "filesystem":
            if "path" not in proposal.arguments:
                return False, "Filesystem action missing required 'path' argument."
            
            target_path = str(proposal.arguments["path"])
            # Check restricted OS paths
            for rp in RESTRICTED_PATHS:
                if target_path.startswith(rp):
                    return False, f"Access to restricted system path '{target_path}' is forbidden."

        # 2. Terminal execution validation
        elif domain == "terminal":
            if "command" not in proposal.arguments:
                return False, "Terminal action missing required 'command' argument."
            
            cmd = str(proposal.arguments["command"])
            for pat in FORBIDDEN_COMMAND_PATTERNS:
                if pat.search(cmd):
                    return False, f"Dangerous command pattern detected: '{cmd}'. Blocked by safety validator."

        return True, "Action proposal validated successfully."
