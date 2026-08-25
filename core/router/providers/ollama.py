"""Ollama Local LLM Provider for RAJ OS with robust connection timeouts and clear diagnostics."""

import json
import logging
from pathlib import Path
import shutil
import time
from typing import Any, AsyncIterator, Dict, List, Optional
import httpx
from .base import BaseLLMProvider
from ..types import ChatMessage, LLMResponse, StreamChunk

logger = logging.getLogger("raj.router.ollama")

# Ultra-fast connection timeout: 0.4s connect, 30s read
OLLAMA_TIMEOUT = httpx.Timeout(timeout=30.0, connect=0.4)


class OllamaProvider(BaseLLMProvider):
    """Local LLM Provider running via Ollama daemon."""

    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url.rstrip("/")

    @property
    def name(self) -> str:
        return "ollama"

    async def is_available(self) -> bool:
        """Check if local Ollama daemon is reachable on localhost:11434 within 400ms."""
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(0.4)) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except Exception:
            return False

    async def check_readiness(self) -> tuple[bool, str]:
        """Perform diagnostic check returning readiness boolean and helpful message."""
        from .health import find_ollama_binary
        ollama_bin = find_ollama_binary()
        if not ollama_bin:
            return False, "Ollama binary not found. Install via: brew install ollama"
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(0.4)) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                if resp.status_code == 200:
                    models = resp.json().get("models", [])
                    return True, f"Ollama daemon ready ({len(models)} models available)"
                return False, f"Ollama daemon returned HTTP {resp.status_code}"
        except Exception:
            return False, f"Ollama daemon not running at {self.base_url}. Start with: brew services start ollama or ollama serve"

    async def generate(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        start_time = time.perf_counter()
        payload = {
            "model": model,
            "messages": [{"role": m.role.value, "content": m.content} for m in messages],
            "stream": False,
            "options": {"temperature": temperature},
        }
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens

        try:
            async with httpx.AsyncClient(timeout=OLLAMA_TIMEOUT) as client:
                resp = await client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.ConnectError:
            ready, msg = await self.check_readiness()
            raise ConnectionError(f"Ollama connection failed: {msg}")

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        content = data.get("message", {}).get("content", "")
        tokens_in = data.get("prompt_eval_count", 0)
        tokens_out = data.get("eval_count", 0)

        return LLMResponse(
            content=content,
            model=model,
            provider=self.name,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            finish_reason="stop",
            raw_response=data,
        )

    async def stream(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[StreamChunk]:
        payload = {
            "model": model,
            "messages": [{"role": m.role.value, "content": m.content} for m in messages],
            "stream": True,
            "options": {"temperature": temperature},
        }
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens

        try:
            async with httpx.AsyncClient(timeout=OLLAMA_TIMEOUT) as client:
                async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as resp:
                    resp.raise_for_status()
                    async for line in resp.aiter_lines():
                        if not line:
                            continue
                        try:
                            chunk_data = json.loads(line)
                            delta = chunk_data.get("message", {}).get("content", "")
                            done = chunk_data.get("done", False)
                            yield StreamChunk(
                                delta=delta,
                                finish_reason="stop" if done else None,
                                model=model,
                            )
                        except Exception as e:
                            logger.error(f"Error parsing Ollama stream chunk: {e}")
        except httpx.ConnectError:
            ready, msg = await self.check_readiness()
            raise ConnectionError(f"Ollama streaming connection failed: {msg}")
