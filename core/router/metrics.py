"""Model interaction telemetry and cost estimation for RAJ OS."""

from datetime import datetime, timezone
import time
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field

# Pricing per million tokens (Input / Output in USD)
MODEL_PRICING: Dict[str, Dict[str, float]] = {
    "claude-3-7-sonnet-latest": {"input": 3.00, "output": 15.00},
    "claude-3-5-sonnet-20241022": {"input": 3.00, "output": 15.00},
    "gemini-3.6-flash": {"input": 0.075, "output": 0.30},
    "gemini-3.7-flash": {"input": 0.075, "output": 0.30},
    "gemini-flash-latest": {"input": 0.075, "output": 0.30},
    "gemini-pro-latest": {"input": 1.25, "output": 5.00},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "qwen2.5:3b": {"input": 0.00, "output": 0.00},  # Local Ollama is Free
    "qwen2.5:7b": {"input": 0.00, "output": 0.00},  # Local Ollama is Free
    "qwen2.5:7b-instruct": {"input": 0.00, "output": 0.00},  # Local Ollama is Free
    "qwen2.5-coder:7b": {"input": 0.00, "output": 0.00},
    "mock-model": {"input": 0.00, "output": 0.00},
    "mock-llm-v1": {"input": 0.00, "output": 0.00},
}


def estimate_cost(model_name: str, tokens_in: int, tokens_out: int) -> float:
    """Calculate estimated cost in USD for a given token usage."""
    pricing = MODEL_PRICING.get(model_name.lower(), {"input": 0.50, "output": 2.00})
    cost = (tokens_in / 1_000_000 * pricing["input"]) + (tokens_out / 1_000_000 * pricing["output"])
    return round(cost, 6)


class ModelInteractionMetric(BaseModel):
    """Telemetry envelope for a single LLM request/response execution."""

    request_id: str = Field(default_factory=lambda: f"req_{int(time.time()*1000)}")
    model_name: str
    provider: str = "cloud"
    task_domain: str = "general_chat"
    latency_ms: float = 0.0
    tokens_input: int = 0
    tokens_output: int = 0
    estimated_cost: float = 0.0
    success_status: bool = True
    fallback_triggered: bool = False
    user_feedback_score: Optional[float] = None  # -1.0 to +1.0
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = Field(default_factory=dict)
