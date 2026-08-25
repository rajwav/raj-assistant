"""Context engineering data models and types for RAJ OS."""

import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from ..router.types import ChatMessage


class ContextSection(BaseModel):
    """A modular section of the injected context."""

    title: str
    content: str
    priority: int = 1  # 1 = Highest (Persona), 2 = Goals, 3 = Project, 4 = Memories
    token_estimate: int = 0


class TokenBudget(BaseModel):
    """Defines token allocations across prompt segments."""

    max_total_tokens: int = 8192
    system_prompt_budget: int = 2048
    history_budget: int = 4096
    response_reserve: int = 2048


class AssembledContext(BaseModel):
    """The finalized packaged context ready for model ingestion."""

    system_prompt: str
    messages: List[ChatMessage] = Field(default_factory=list)
    total_tokens_estimated: int = 0
    sections: List[ContextSection] = Field(default_factory=list)
    assembled_at: float = Field(default_factory=time.time)
    metadata: Dict[str, Any] = Field(default_factory=dict)
