"""Unified Data Models and Types for RAJ OS Intelligence Router."""

from enum import Enum
import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class ChatMessage(BaseModel):
    role: MessageRole
    content: str
    name: Optional[str] = None


class StreamChunk(BaseModel):
    delta: str
    finish_reason: Optional[str] = None
    model: str = ""


class LLMResponse(BaseModel):
    content: str
    model: str
    provider: str
    tokens_in: int = 0
    tokens_out: int = 0
    latency_ms: float = 0.0
    finish_reason: str = "stop"
    raw_response: Dict[str, Any] = Field(default_factory=dict)


class TaskDomain(str, Enum):
    GENERAL_CHAT = "general_chat"
    CODING = "coding"
    RESEARCH = "research"
    SYSTEM_AUTOMATION = "system_automation"
    PRIVATE_DATA = "private_data"


class RouteDecision(BaseModel):
    provider: str
    model: str
    domain: TaskDomain
    is_private: bool = False
    confidence: float = 1.0
    reason: str = ""
