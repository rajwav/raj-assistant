"""Cloud LLM Provider for Anthropic, OpenAI, and Gemini Native APIs with granular timeouts."""

import json
import logging
import os
import time
from typing import Any, AsyncIterator, Dict, List, Optional
import httpx
from .base import BaseLLMProvider
from ..types import ChatMessage, LLMResponse, MessageRole, StreamChunk

logger = logging.getLogger("raj.router.cloud")

# Fast connect timeout: 2.0s connect, 30.0s read
CLOUD_TIMEOUT = httpx.Timeout(timeout=30.0, connect=2.0)


class CloudProvider(BaseLLMProvider):
    """Unified Cloud Provider handling Anthropic, OpenAI, and Native Gemini endpoints."""

    def __init__(
        self,
        anthropic_key: Optional[str] = None,
        openai_key: Optional[str] = None,
        gemini_key: Optional[str] = None,
    ):
        self.anthropic_key = anthropic_key or os.environ.get("ANTHROPIC_API_KEY")
        self.openai_key = openai_key or os.environ.get("OPENAI_API_KEY")
        self.gemini_key = gemini_key or os.environ.get("GEMINI_API_KEY")

    @property
    def name(self) -> str:
        return "cloud"

    async def is_available(self) -> bool:
        return bool(self.anthropic_key or self.openai_key or self.gemini_key)

    def _determine_vendor(self, model: str) -> str:
        model_lower = model.lower()
        if "claude" in model_lower:
            return "anthropic"
        if "gemini" in model_lower:
            return "gemini"
        return "openai"

    async def generate(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        vendor = self._determine_vendor(model)
        if vendor == "anthropic":
            return await self._generate_anthropic(messages, model, temperature, max_tokens or 4096)
        elif vendor == "gemini":
            return await self._generate_gemini_native(messages, model, temperature, max_tokens or 4096)
        else:
            return await self._generate_openai(messages, model, temperature, max_tokens or 4096)

    async def _generate_anthropic(
        self, messages: List[ChatMessage], model: str, temperature: float, max_tokens: int
    ) -> LLMResponse:
        if not self.anthropic_key:
            raise ValueError("ANTHROPIC_API_KEY is not configured.")

        start_time = time.perf_counter()
        headers = {
            "x-api-key": self.anthropic_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        
        system_prompt = "\n".join([m.content for m in messages if m.role == MessageRole.SYSTEM])
        user_assistant_msgs = [
            {"role": "user" if m.role == MessageRole.USER else "assistant", "content": m.content}
            for m in messages
            if m.role != MessageRole.SYSTEM
        ]

        payload: Dict[str, Any] = {
            "model": model,
            "messages": user_assistant_msgs,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if system_prompt:
            payload["system"] = system_prompt

        async with httpx.AsyncClient(timeout=CLOUD_TIMEOUT) as client:
            resp = await client.post("https://api.anthropic.com/v1/messages", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        content_blocks = data.get("content", [])
        text = "".join([b.get("text", "") for b in content_blocks if b.get("type") == "text"])
        usage = data.get("usage", {})

        return LLMResponse(
            content=text,
            model=model,
            provider="anthropic",
            tokens_in=usage.get("input_tokens", 0),
            tokens_out=usage.get("output_tokens", 0),
            latency_ms=latency_ms,
            finish_reason=data.get("stop_reason", "stop"),
            raw_response=data,
        )

    async def _generate_openai(
        self, messages: List[ChatMessage], model: str, temperature: float, max_tokens: int
    ) -> LLMResponse:
        if not self.openai_key:
            raise ValueError("OPENAI_API_KEY is not configured.")

        start_time = time.perf_counter()
        headers = {
            "Authorization": f"Bearer {self.openai_key}",
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {
            "model": model,
            "messages": [{"role": m.role.value, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        async with httpx.AsyncClient(timeout=CLOUD_TIMEOUT) as client:
            resp = await client.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        choice = data.get("choices", [{}])[0]
        content = choice.get("message", {}).get("content", "")
        usage = data.get("usage", {})

        return LLMResponse(
            content=content,
            model=model,
            provider="openai",
            tokens_in=usage.get("prompt_tokens", 0),
            tokens_out=usage.get("completion_tokens", 0),
            latency_ms=latency_ms,
            finish_reason=choice.get("finish_reason", "stop"),
            raw_response=data,
        )

    async def _generate_gemini_native(
        self, messages: List[ChatMessage], model: str, temperature: float, max_tokens: int
    ) -> LLMResponse:
        """Native Google Generative AI REST API format."""
        api_key = self.gemini_key or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")

        start_time = time.perf_counter()

        # Map legacy/deprecated model names to active supported endpoints
        model_aliases = {
            "gemini-1.5-flash": "gemini-3.6-flash",
            "gemini-2.0-flash": "gemini-3.6-flash",
            "gemini-2.5-flash": "gemini-3.6-flash",
            "gemini-1.5-pro": "gemini-pro-latest",
            "gemini-2.0-pro": "gemini-pro-latest",
            "gemini-2.5-pro": "gemini-pro-latest",
        }

        # Clean model name (e.g. remove prefix if passed)
        raw_clean = model.replace("models/", "")
        clean_model = model_aliases.get(raw_clean, raw_clean)
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:generateContent?key={api_key}"

        # Structure contents & system instruction
        system_text = "\n".join([m.content for m in messages if m.role == MessageRole.SYSTEM])
        contents = []
        for m in messages:
            if m.role == MessageRole.SYSTEM:
                continue
            role = "user" if m.role == MessageRole.USER else "model"
            contents.append({"role": role, "parts": [{"text": m.content}]})

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if system_text:
            payload["system_instruction"] = {"parts": [{"text": system_text}]}

        headers = {"Content-Type": "application/json"}

        async with httpx.AsyncClient(timeout=CLOUD_TIMEOUT) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code == 404:
                logger.warning(f"Gemini model '{clean_model}' returned 404 Not Found. Attempting fallback chain...")
                fallbacks = ["gemini-3.6-flash", "gemini-flash-latest", "gemini-3.5-flash", "gemini-2.5-flash-lite"]
                for fb_model in fallbacks:
                    if fb_model == clean_model:
                        continue
                    fb_url = f"https://generativelanguage.googleapis.com/v1beta/models/{fb_model}:generateContent?key={api_key}"
                    resp = await client.post(fb_url, json=payload, headers=headers)
                    if resp.status_code == 200:
                        clean_model = fb_model
                        break

            resp.raise_for_status()
            data = resp.json()

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        candidates = data.get("candidates", [{}])
        first_cand = candidates[0] if candidates else {}
        parts = first_cand.get("content", {}).get("parts", [])
        text = "".join([p.get("text", "") for p in parts])
        usage = data.get("usageMetadata", {})

        return LLMResponse(
            content=text,
            model=clean_model,
            provider="gemini",
            tokens_in=usage.get("promptTokenCount", 0),
            tokens_out=usage.get("candidatesTokenCount", 0),
            latency_ms=latency_ms,
            finish_reason=first_cand.get("finishReason", "stop"),
            raw_response=data,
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
            yield StreamChunk(
                delta=(word + " ") if i < len(words) - 1 else word,
                finish_reason="stop" if i == len(words) - 1 else None,
                model=model,
            )
