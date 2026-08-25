"""Adaptive Routing Optimizer combining rule priors with learned empirical performance and provider health."""

from typing import Dict, List, Optional, Tuple
from .classifier import TaskDomain
from .learner import ModelPerformanceLearner
from .types import RouteDecision

# Domain candidate models: model_name -> (provider_type, vendor_name, prior_compatibility)
# Strategy:
#   Fast / General tasks -> qwen2.5:3b (Low latency, high throughput)
#   Complex / Coding / Architecture / Reasoning -> qwen2.5:7b (High precision)
CANDIDATE_MODELS: Dict[TaskDomain, Dict[str, Tuple[str, str, float]]] = {
    TaskDomain.CODING: {
        "claude-3-7-sonnet-latest": ("cloud", "anthropic", 0.98),
        "gemini-3.6-flash": ("cloud", "gemini", 0.92),
        "gemini-flash-latest": ("cloud", "gemini", 0.92),
        "gemini-pro-latest": ("cloud", "gemini", 0.95),
        "gemini-1.5-flash": ("cloud", "gemini", 0.90),
        "gemini-2.0-flash": ("cloud", "gemini", 0.90),
        "gpt-4o": ("cloud", "openai", 0.92),
        "qwen2.5:7b": ("ollama", "ollama", 0.92),
        "qwen2.5:3b": ("ollama", "ollama", 0.70),
        "mock-llm-v1": ("mock", "mock", 0.40),
    },
    TaskDomain.RESEARCH: {
        "gemini-3.6-flash": ("cloud", "gemini", 0.98),
        "gemini-flash-latest": ("cloud", "gemini", 0.98),
        "gemini-pro-latest": ("cloud", "gemini", 0.97),
        "gemini-1.5-flash": ("cloud", "gemini", 0.98),
        "gemini-2.0-flash": ("cloud", "gemini", 0.98),
        "claude-3-7-sonnet-latest": ("cloud", "anthropic", 0.92),
        "gpt-4o": ("cloud", "openai", 0.88),
        "qwen2.5:7b": ("ollama", "ollama", 0.88),
        "qwen2.5:3b": ("ollama", "ollama", 0.80),
        "mock-llm-v1": ("mock", "mock", 0.40),
    },
    TaskDomain.SYSTEM_AUTOMATION: {
        "claude-3-7-sonnet-latest": ("cloud", "anthropic", 0.96),
        "gemini-3.6-flash": ("cloud", "gemini", 0.92),
        "gemini-flash-latest": ("cloud", "gemini", 0.92),
        "gemini-1.5-flash": ("cloud", "gemini", 0.90),
        "gemini-2.0-flash": ("cloud", "gemini", 0.90),
        "gpt-4o": ("cloud", "openai", 0.94),
        "qwen2.5:7b": ("ollama", "ollama", 0.90),
        "qwen2.5:3b": ("ollama", "ollama", 0.72),
        "mock-llm-v1": ("mock", "mock", 0.40),
    },
    TaskDomain.PRIVATE_DATA: {
        "qwen2.5:7b": ("ollama", "ollama", 0.98),
        "qwen2.5:3b": ("ollama", "ollama", 0.88),
        "mock-llm-v1": ("mock", "mock", 0.60),
    },
    TaskDomain.GENERAL_CHAT: {
        "gemini-3.6-flash": ("cloud", "gemini", 0.98),
        "gemini-flash-latest": ("cloud", "gemini", 0.98),
        "gemini-1.5-flash": ("cloud", "gemini", 0.96),
        "gemini-2.0-flash": ("cloud", "gemini", 0.95),
        "claude-3-7-sonnet-latest": ("cloud", "anthropic", 0.90),
        "qwen2.5:3b": ("ollama", "ollama", 0.95),  # Fast default local model
        "qwen2.5:7b": ("ollama", "ollama", 0.82),
        "mock-llm-v1": ("mock", "mock", 0.40),
    },
}


class AdaptiveRoutingOptimizer:
    """Optimizes model selection by filtering for healthy providers and ranking empirical performance."""

    def __init__(self, learner: ModelPerformanceLearner):
        self.learner = learner

    def _compute_latency_score(self, avg_latency_ms: float) -> float:
        if avg_latency_ms <= 500:
            return 1.0
        return max(0.1, round(1.0 - (avg_latency_ms - 500) / 4500, 3))

    def _compute_cost_score(self, avg_cost_usd: float) -> float:
        if avg_cost_usd <= 0.00001:
            return 1.0
        return max(0.1, round(1.0 - min(avg_cost_usd / 0.05, 0.9), 3))

    async def rank_candidates(
        self,
        domain: TaskDomain,
        local_only: bool = False,
        healthy_vendors: Optional[List[str]] = None,
    ) -> List[Tuple[str, str, float, str]]:
        """
        Returns ranked list of: (model_name, provider_type, final_score, reasoning).
        Filters out models belonging to unhealthy/unconfigured providers.
        """
        candidates = CANDIDATE_MODELS.get(domain, CANDIDATE_MODELS[TaskDomain.GENERAL_CHAT])
        ranked: List[Tuple[str, str, float, str]] = []

        allowed_vendors = set(healthy_vendors) if healthy_vendors is not None else None

        for model_name, (provider_type, vendor_name, prior_compat) in candidates.items():
            # 1. Check local_only flag
            if local_only and provider_type not in ("ollama", "mock"):
                continue

            # 2. Check provider health whitelist
            if allowed_vendors is not None:
                if vendor_name not in allowed_vendors and vendor_name != "mock":
                    continue

            stats = await self.learner.get_stats_for_model(domain=domain.value, model_name=model_name)
            
            compat_score = prior_compat
            success_score = stats.success_rate * stats.user_satisfaction
            latency_score = self._compute_latency_score(stats.average_latency_ms)
            cost_score = self._compute_cost_score(stats.average_cost_usd)

            final_score = (
                0.50 * compat_score
                + 0.25 * success_score
                + 0.15 * latency_score
                + 0.10 * cost_score
            )
            final_score = round(final_score, 3)

            reason = (
                f"Adaptive score: {final_score} (Vendor: {vendor_name}, Compat: {compat_score}, "
                f"Success: {stats.success_rate:.0%}, Lat: {stats.average_latency_ms:.0f}ms)"
            )
            ranked.append((model_name, provider_type, final_score, reason))

        # Sort by final score descending
        ranked.sort(key=lambda x: x[2], reverse=True)
        return ranked

    async def select_optimal_route(
        self,
        domain: TaskDomain,
        base_reason: str,
        local_only: bool = False,
        healthy_vendors: Optional[List[str]] = None,
    ) -> RouteDecision:
        """Select the best candidate among healthy providers and construct a RouteDecision."""
        ranked = await self.rank_candidates(
            domain=domain,
            local_only=local_only,
            healthy_vendors=healthy_vendors,
        )
        
        if not ranked:
            # Absolute fallback to mock provider
            return RouteDecision(
                domain=domain,
                provider="mock",
                model="mock-llm-v1",
                confidence=0.50,
                reason=f"{base_reason}. No healthy remote or local providers available; routed to offline mock fallback.",
            )

        best_model, best_provider, best_score, best_reason = ranked[0]
        full_reason = f"{base_reason}. {best_reason}"

        return RouteDecision(
            domain=domain,
            provider=best_provider,
            model=best_model,
            confidence=best_score,
            reason=full_reason,
        )
