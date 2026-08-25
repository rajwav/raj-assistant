"""Abstract Base Provider for LLM Backends in RAJ OS."""

from abc import ABC, abstractmethod
from typing import AsyncIterator, List, Optional
from ..types import ChatMessage, LLMResponse, StreamChunk


class BaseLLMProvider(ABC):
    """Abstract interface for all local and cloud LLM providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider identifier (e.g. 'ollama', 'anthropic', 'openai')."""
        pass

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if provider endpoint or API credentials are ready."""
        pass

    @abstractmethod
    async def generate(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a complete completion response."""
        pass

    @abstractmethod
    async def stream(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[StreamChunk]:
        """Stream token chunks asynchronously."""
        pass
