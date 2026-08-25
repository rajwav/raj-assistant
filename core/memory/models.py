"""Memory data models, categories, and storage types for RAJ OS."""

from datetime import datetime, timezone
from enum import Enum
import time
import uuid
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class MemoryCategory(str, Enum):
    IDENTITY = "identity"          # Who the user is, role, bio
    PREFERENCE = "preference"      # Coding style, tool preferences, communication style
    GOAL = "goal"                  # High-level objectives and milestones
    PROJECT = "project"            # Codebase / project details, architecture
    KNOWLEDGE = "knowledge"        # Technical facts, concepts, snippets
    PROCEDURAL = "procedural"      # Workflows, recipes, skills
    TEMPORARY = "temporary"        # Ephemeral context, short-term tasks
    IGNORE = "ignore"              # Noise / uninformative filler


class StorageType(str, Enum):
    PERMANENT = "permanent"        # Never expires, protected from aggressive decay
    TEMPORARY = "temporary"        # Has explicit TTL/expiry or fast decay
    PROCEDURAL = "procedural"      # Reusable skill recipe
    EPISODIC = "episodic"          # Dialogue / action trajectory


class MemoryItem(BaseModel):
    """Unified memory record representing an item across all memory planes."""

    id: str = Field(default_factory=lambda: f"mem_{int(time.time()*1000)}_{uuid.uuid4().hex[:6]}")
    content: str
    category: MemoryCategory = MemoryCategory.KNOWLEDGE
    storage_type: StorageType = StorageType.PERMANENT
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    source_type: str = "manual"  # 'explicit_user', 'conversation', 'observed', 'cli'
    source_uri: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    expires_at: Optional[str] = None  # ISO timestamp if temporary
    access_count: int = 0
    is_archived: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def is_expired(self) -> bool:
        """Check if memory has passed its explicit expiration timestamp."""
        if not self.expires_at:
            return False
        try:
            exp_dt = datetime.fromisoformat(self.expires_at.replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            return now >= exp_dt
        except Exception:
            return False
