"""Deterministic Mock / Simulated LLM Provider for offline testing and fallback."""

import asyncio
import time
from typing import AsyncIterator, List, Optional
from .base import BaseLLMProvider
from ..types import ChatMessage, LLMResponse, StreamChunk


class MockProvider(BaseLLMProvider):
    """Deterministic provider used for unit testing and offline sandbox demonstration."""

    def __init__(self, name: str = "mock"):
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    async def is_available(self) -> bool:
        return True

    async def generate(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        start = time.perf_counter()
        last_msg = messages[-1].content if messages else "Hello"
        content = (
            f"[RAJ Assistant ({model})]: Provider is currently offline or unconfigured. "
            f"Query: '{last_msg}'. Please check GEMINI_API_KEY in .env or start Ollama."
        )
        latency = round((time.perf_counter() - start) * 1000, 2)

        return LLMResponse(
            content=content,
            model=model,
            provider=self.name,
            tokens_in=len(last_msg.split()),
            tokens_out=len(content.split()),
            latency_ms=latency,
            finish_reason="stop",
        )

    async def stream(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[StreamChunk]:
        resp = await self.generate(messages, model, temperature, max_tokens)
        words = resp.content.split(" ")
        for i, word in enumerate(words):
            await asyncio.sleep(0.01)  # Simulate real token arrival
            yield StreamChunk(
                delta=(word + " ") if i < len(words) - 1 else word,
                finish_reason="stop" if i == len(words) - 1 else None,
                model=model,
            )
