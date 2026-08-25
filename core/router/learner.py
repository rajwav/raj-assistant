"""Performance Learning Engine for RAJ OS Intelligence Router."""

from collections import defaultdict
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from ..memory.database import DatabaseManager

logger = logging.getLogger("raj.router.learner")


class ModelPerformanceStats(BaseModel):
    model_name: str
    task_domain: str
    sample_count: int = 0
    success_count: int = 0
    success_rate: float = 1.0
    average_latency_ms: float = 0.0
    average_cost_usd: float = 0.0
    user_satisfaction: float = 1.0  # 0.0 to 1.0
    failure_frequency: float = 0.0


class ModelPerformanceLearner:
    """Analyzes historical model interactions to compute empirical success rates, latency, and costs."""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db

    async def compute_performance(self, task_domain: Optional[str] = None) -> Dict[str, Dict[str, ModelPerformanceStats]]:
        """Compute aggregated statistics grouped by domain and model name."""
        if not self.db or not self.db._db:
            return {}

        metrics = await self.db.get_model_metrics(task_category=task_domain)
        if not metrics:
            return {}

        # Group by (domain, model)
        grouped = defaultdict(list)
        for m in metrics:
            key = (m["task_category"], m["model_name"])
            grouped[key].append(m)

        results: Dict[str, Dict[str, ModelPerformanceStats]] = defaultdict(dict)

        for (domain, model), entries in grouped.items():
            total = len(entries)
            successes = sum(1 for e in entries if e["success"])
            latencies = [e["latency_ms"] for e in entries]
            costs = [e["cost_usd"] for e in entries]
            feedbacks = [e["user_feedback"] for e in entries if e["user_feedback"] is not None]

            success_rate = round(successes / total, 3) if total > 0 else 1.0
            avg_latency = round(sum(latencies) / total, 1) if total > 0 else 0.0
            avg_cost = round(sum(costs) / total, 6) if total > 0 else 0.0
            
            # Normalize feedback: -1.0..+1.0 -> 0.0..1.0
            if feedbacks:
                norm_feedbacks = [(f + 1.0) / 2.0 for f in feedbacks]
                user_sat = round(sum(norm_feedbacks) / len(norm_feedbacks), 3)
            else:
                user_sat = 1.0

            stats = ModelPerformanceStats(
                model_name=model,
                task_domain=domain,
                sample_count=total,
                success_count=successes,
                success_rate=success_rate,
                average_latency_ms=avg_latency,
                average_cost_usd=avg_cost,
                user_satisfaction=user_sat,
                failure_frequency=round(1.0 - success_rate, 3),
            )
            results[domain][model] = stats

        return results

    async def get_stats_for_model(self, domain: str, model_name: str) -> ModelPerformanceStats:
        """Get performance stats for a specific model in a domain, or return reasonable default."""
        all_stats = await self.compute_performance(task_domain=domain)
        if domain in all_stats and model_name in all_stats[domain]:
            return all_stats[domain][model_name]
        
        # Default baseline if no empirical data exists yet
        return ModelPerformanceStats(
            model_name=model_name,
            task_domain=domain,
            sample_count=0,
            success_count=0,
            success_rate=0.95,
            average_latency_ms=1500.0,
            average_cost_usd=0.001,
            user_satisfaction=1.0,
        )
