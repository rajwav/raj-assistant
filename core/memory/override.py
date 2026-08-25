"""User Memory Override Subsystem for RAJ OS."""

from enum import Enum
import re
from typing import Optional, Tuple
from pydantic import BaseModel
from .lifecycle import MemoryLifecycleManager
from .models import MemoryCategory, MemoryItem, StorageType


class OverrideAction(str, Enum):
    REMEMBER_PERMANENT = "remember_permanent"
    REMEMBER_TEMPORARY = "remember_temporary"
    FORGET = "forget"
    UPDATE = "update"
    NONE = "none"


class OverrideResult(BaseModel):
    action: OverrideAction
    content: str = ""
    target: Optional[str] = None
    success: bool = False
    message: str = ""
    memory_item: Optional[MemoryItem] = None


class MemoryOverrideEngine:
    """Parses explicit natural language user commands to modify the memory lifecycle directly."""

    def __init__(self, lifecycle_mgr: MemoryLifecycleManager):
        self.lifecycle = lifecycle_mgr

    def parse_override_intent(self, text: str) -> Tuple[OverrideAction, Optional[str], Optional[int], Optional[str]]:
        """Returns (Action, Target/Content, ExpirySeconds, NewContent)."""
        clean_text = text.strip()

        # 1. Permanent Memory
        perm_match = re.match(
            r"^(?:remember permanently|always remember|permanent memory|remember forever)\s*[:=]?\s*(.+)$",
            clean_text,
            re.IGNORECASE,
        )
        if perm_match:
            return OverrideAction.REMEMBER_PERMANENT, perm_match.group(1).strip(), None, None

        # 2. Temporary Memory with explicit duration
        temp_duration_match = re.match(
            r"^remember for (\d+)\s*(hours?|days?)\s*[:=]?\s*(.+)$",
            clean_text,
            re.IGNORECASE,
        )
        if temp_duration_match:
            num = int(temp_duration_match.group(1))
            unit = temp_duration_match.group(2).lower()
            hours = num * 24 if "day" in unit else num
            return OverrideAction.REMEMBER_TEMPORARY, temp_duration_match.group(3).strip(), hours * 3600, None

        # 3. Temporary Memory default (24 hours)
        temp_match = re.match(
            r"^(?:remember temporarily|remember for now|temporary memory)\s*[:=]?\s*(.+)$",
            clean_text,
            re.IGNORECASE,
        )
        if temp_match:
            return OverrideAction.REMEMBER_TEMPORARY, temp_match.group(1).strip(), 86400, None

        # 4. Forget
        forget_match = re.match(
            r"^(?:forget this|forget that|delete memory about|remove memory regarding|forget)\s*[:=]?\s*(.+)$",
            clean_text,
            re.IGNORECASE,
        )
        if forget_match:
            return OverrideAction.FORGET, forget_match.group(1).strip(), None, None

        # 5. Memory Shift / Update
        shift_match = re.match(
            r"^(?:memory shift|update memory)\s*[:=]?\s*(?:change|from)\s+(.+?)\s+(?:to|into)\s+(.+)$",
            clean_text,
            re.IGNORECASE,
        )
        if shift_match:
            return OverrideAction.UPDATE, shift_match.group(1).strip(), None, shift_match.group(2).strip()

        return OverrideAction.NONE, None, None, None

    async def execute_override(self, user_input: str) -> OverrideResult:
        """Parse and execute a memory override if detected."""
        action, target, expiry_sec, new_content = self.parse_override_intent(user_input)

        if action == OverrideAction.NONE:
            return OverrideResult(action=OverrideAction.NONE, success=False, message="No memory override intent detected.")

        if action == OverrideAction.REMEMBER_PERMANENT:
            assert target is not None
            item = await self.lifecycle.create_memory(
                content=target,
                storage_type=StorageType.PERMANENT,
                source_type="user_override",
                is_explicit=True,
            )
            return OverrideResult(
                action=action,
                content=target,
                success=True,
                message=f"✓ Stored permanently in RAJ OS Memory: '{target}'",
                memory_item=item,
            )

        if action == OverrideAction.REMEMBER_TEMPORARY:
            assert target is not None
            item = await self.lifecycle.create_memory(
                content=target,
                storage_type=StorageType.TEMPORARY,
                expires_in_seconds=expiry_sec or 86400,
                source_type="user_override",
                is_explicit=True,
            )
            duration_str = f"{round((expiry_sec or 86400)/3600, 1)} hours"
            return OverrideResult(
                action=action,
                content=target,
                success=True,
                message=f"✓ Stored temporary context in RAJ OS Memory (TTL: {duration_str}): '{target}'",
                memory_item=item,
            )

        if action == OverrideAction.FORGET:
            assert target is not None
            count = await self.lifecycle.forget_matching(target)
            return OverrideResult(
                action=action,
                content=target,
                success=True,
                message=f"✓ Forgotten and removed {count} memory record(s) matching '{target}'.",
            )

        if action == OverrideAction.UPDATE:
            assert target is not None and new_content is not None
            # Forget old and create new
            await self.lifecycle.forget_matching(target)
            item = await self.lifecycle.create_memory(
                content=new_content,
                storage_type=StorageType.PERMANENT,
                source_type="user_override",
                is_explicit=True,
            )
            return OverrideResult(
                action=action,
                content=new_content,
                target=target,
                success=True,
                message=f"✓ Shifted memory from '{target}' ➔ '{new_content}'.",
                memory_item=item,
            )

        return OverrideResult(action=OverrideAction.NONE, success=False, message="Unhandled override action.")
