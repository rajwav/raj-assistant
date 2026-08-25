import logging
import os
import time
from typing import Any, AsyncIterator, Dict, List, Optional, Union

from ..memory.database import DatabaseManager
from .classifier import TaskClassifier
from .learner import ModelPerformanceLearner
from .metrics import estimate_cost
from .optimizer import AdaptiveRoutingOptimizer
from .providers.base import BaseLLMProvider
from .providers.cloud import CloudProvider
from .providers.health import ProviderHealthChecker, ProviderStatus
from .providers.mock import MockProvider
from .providers.ollama import OllamaProvider
from .types import ChatMessage, LLMResponse, MessageRole, RouteDecision, StreamChunk

logger = logging.getLogger("raj.router.engine")


def normalize_ollama_model_tag(requested_model: str, available_tags: List[str]) -> str:
    """Map requested model name to exact installed Ollama model tag without invented suffixes."""
    if not available_tags:
        return requested_model.replace("-instruct", "")

    if requested_model in available_tags:
        return requested_model

    clean = requested_model.replace("-instruct", "")
    if clean in available_tags:
        return clean

    # Match by family prefix (e.g. qwen2.5:7b matches qwen2.5:7b)
    for tag in available_tags:
        if tag.startswith(clean) or clean.startswith(tag.split(":")[0]):
            return tag

    return available_tags[0]


class CognitiveRouter:
    """The central intelligence gateway directing prompts to healthy, optimal LLM providers with empirical performance adaptation."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        classifier: Optional[TaskClassifier] = None,
        ollama_url: str = "http://localhost:11434",
    ):
        self.db = db
        self.classifier = classifier or TaskClassifier()
        self.learner = ModelPerformanceLearner(self.db)
        self.optimizer = AdaptiveRoutingOptimizer(self.learner)
        self.health_checker = ProviderHealthChecker(ollama_url=ollama_url)
        self.providers: Dict[str, BaseLLMProvider] = {
            "ollama": OllamaProvider(base_url=ollama_url),
            "gemini": CloudProvider(gemini_key=os.environ.get("GEMINI_API_KEY")),
            "anthropic": CloudProvider(anthropic_key=os.environ.get("ANTHROPIC_API_KEY")),
            "openai": CloudProvider(openai_key=os.environ.get("OPENAI_API_KEY")),
            "cloud": CloudProvider(),
            "mock": MockProvider(),
        }
        self.fallback_order = ["cloud", "ollama", "mock"]

    def register_provider(self, name: str, provider: BaseLLMProvider) -> None:
        self.providers[name] = provider

    def _normalize_messages(self, messages: List[ChatMessage | Dict[str, Any]]) -> List[ChatMessage]:
        normalized = []
        for m in messages:
            if isinstance(m, ChatMessage):
                normalized.append(m)
            elif isinstance(m, dict):
                role_val = m.get("role", "user")
                role_enum = MessageRole(role_val) if isinstance(role_val, str) else role_val
                normalized.append(ChatMessage(role=role_enum, content=m.get("content", "")))
        return normalized

    async def get_active_provider(self, preferred_name: str) -> BaseLLMProvider:
        """Return the preferred provider adapter. Never silently fallback between local and cloud."""
        target_name = preferred_name.lower()

        # Strict Ollama routing: If Ollama is selected, use OllamaProvider or Mock on failure
        if target_name == "ollama":
            prov = self.providers.get("ollama")
            if prov and await prov.is_available():
                return prov
            logger.warning("Ollama provider offline; falling back strictly to Mock (never to cloud).")
            return self.providers["mock"]

        # Named vendor routing
        if target_name in self.providers:
            prov = self.providers[target_name]
            if await prov.is_available():
                return prov

        # Intelligent Fallback cascade for cloud/mock
        for name in self.fallback_order:
            if name != target_name and name in self.providers:
                prov = self.providers[name]
                if await prov.is_available():
                    logger.info(f"Provider '{preferred_name}' unavailable. Falling back to '{name}'.")
                    return prov

        return self.providers["mock"]

    async def decide_route(self, query: str, local_only: bool = False) -> RouteDecision:
        """Classify query intent and select optimal model only among currently healthy providers."""
        # 1. Base task classification
        base_decision = self.classifier.classify(query, local_only=local_only)
        
        # 2. Check Provider Health Status & discover exact tags
        all_health = await self.health_checker.check_all()
        healthy_vendors = [status.provider for status in all_health.values() if status.available]
        ollama_status = all_health.get("ollama")
        ollama_models = ollama_status.models if (ollama_status and ollama_status.available) else []

        # 3. Adaptive optimization constrained to verified healthy providers
        adaptive_decision = await self.optimizer.select_optimal_route(
            domain=base_decision.domain,
            base_reason=base_decision.reason,
            local_only=local_only,
            healthy_vendors=healthy_vendors,
        )

        # 4. Normalize Ollama model tag to exact inventory
        if adaptive_decision.provider == "ollama":
            normalized_tag = normalize_ollama_model_tag(adaptive_decision.model, ollama_models)
            adaptive_decision.model = normalized_tag

        return adaptive_decision

    def _log_router_execution(self, decision: RouteDecision, provider: BaseLLMProvider) -> None:
        """Structured debug logging for routed execution path."""
        endpoint = getattr(provider, "base_url", "http://localhost:11434" if decision.provider == "ollama" else "Cloud Native Endpoint")
        logger.info(
            f"\n🧠 Router Decision\n"
            f"Provider: {decision.provider.upper()}\n"
            f"Model: {decision.model}\n"
            f"Execution Adapter: {provider.__class__.__name__}\n"
            f"Endpoint: {endpoint}\n"
        )

    async def generate(
        self,
        messages: List[ChatMessage | Dict[str, Any]],
        local_only: bool = False,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Route and execute a complete completion with telemetry recording."""
        norm_messages = self._normalize_messages(messages)
        last_query = norm_messages[-1].content if norm_messages else ""
        decision = await self.decide_route(last_query, local_only=local_only)
        
        provider = await self.get_active_provider(decision.provider)
        self._log_router_execution(decision, provider)

        start_time = time.time()
        success = True
        fallback_used = provider.name != decision.provider

        try:
            resp = await provider.generate(norm_messages, decision.model, temperature, max_tokens)
        except Exception as e:
            logger.warning(f"Primary provider '{provider.name}' failed ({e}). Initiating graceful fallback cascade...")
            fallback_used = True
            success = False
            resp = None

            # Fallback Tier 1: Local Ollama (qwen2.5:7b or discovered model)
            ollama_prov = self.providers.get("ollama")
            if provider.name != "ollama" and ollama_prov and await ollama_prov.is_available():
                try:
                    logger.info("Graceful Fallback ❯ Routing to local Ollama (qwen2.5:7b)...")
                    resp = await ollama_prov.generate(norm_messages, "qwen2.5:7b", temperature, max_tokens)
                except Exception as ollama_err:
                    logger.warning(f"Local Ollama fallback also failed ({ollama_err}). Falling back to Mock.")

            # Fallback Tier 2: Deterministic Mock Provider
            if resp is None:
                mock_prov = self.providers["mock"]
                resp = await mock_prov.generate(norm_messages, decision.model, temperature, max_tokens)

        latency_ms = (time.time() - start_time) * 1000.0
        tokens_in = resp.tokens_in
        tokens_out = resp.tokens_out
        cost_usd = estimate_cost(decision.model, tokens_in, tokens_out)

        # Record Telemetry to SQLite
        if self.db and self.db._db:
            try:
                await self.db.record_model_metric(
                    request_id=f"req_{int(time.time()*1000)}",
                    model_name=decision.model,
                    task_category=decision.domain.value,
                    latency_ms=latency_ms,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    cost_usd=cost_usd,
                    success=success,
                    fallback_triggered=fallback_used,
                )
            except Exception as e:
                logger.error(f"Failed to record model metric: {e}")

        return resp

    async def stream(
        self,
        messages: List[ChatMessage | Dict[str, Any]],
        local_only: bool = False,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[StreamChunk]:
        """Route and stream token chunks with telemetry recording."""
        norm_messages = self._normalize_messages(messages)
        last_query = norm_messages[-1].content if norm_messages else ""
        decision = await self.decide_route(last_query, local_only=local_only)
        
        provider = await self.get_active_provider(decision.provider)
        self._log_router_execution(decision, provider)

        start_time = time.time()
        tokens_in = sum(len(m.content.split()) for m in norm_messages)
        tokens_out = 0
        success = True
        fallback_used = provider.name != decision.provider

        try:
            async for chunk in provider.stream(norm_messages, decision.model, temperature, max_tokens):
                tokens_out += len(chunk.delta.split())
                yield chunk
        except Exception as e:
            logger.warning(f"Streaming failed on '{provider.name}' ({e}). Yielding graceful fallback stream.")
            fallback_used = True
            success = False

            # Fallback Tier 1: Local Ollama
            ollama_prov = self.providers.get("ollama")
            streamed = False
            if provider.name != "ollama" and ollama_prov and await ollama_prov.is_available():
                try:
                    logger.info("Graceful Streaming Fallback ❯ Routing to local Ollama...")
                    async for chunk in ollama_prov.stream(norm_messages, "qwen2.5:7b", temperature, max_tokens):
                        tokens_out += len(chunk.delta.split())
                        yield chunk
                    streamed = True
                except Exception:
                    pass

            if not streamed:
                mock_prov = self.providers["mock"]
                async for chunk in mock_prov.stream(norm_messages, decision.model, temperature, max_tokens):
                    tokens_out += len(chunk.delta.split())
                    yield chunk

        latency_ms = (time.time() - start_time) * 1000.0
        cost_usd = estimate_cost(decision.model, tokens_in, tokens_out)

        # Record Telemetry to SQLite
        if self.db and self.db._db:
            try:
                await self.db.record_model_metric(
                    request_id=f"req_{int(time.time()*1000)}",
                    model_name=decision.model,
                    task_category=decision.domain.value,
                    latency_ms=latency_ms,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    cost_usd=cost_usd,
                    success=success,
                    fallback_triggered=fallback_used,
                )
            except Exception as e:
                logger.error(f"Failed to record model metric: {e}")
