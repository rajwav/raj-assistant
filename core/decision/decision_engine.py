"""Personal Decision Intelligence Engine for personalized strategic recommendations."""

import logging
import time
from typing import Optional

from ..memory.database import DatabaseManager
from ..memory.lifecycle import MemoryLifecycleManager
from ..memory.models import MemoryCategory, StorageType
from ..router.engine import CognitiveRouter
from ..router.types import ChatMessage, MessageRole
from .decision_context import DecisionContextBuilder
from .decision_models import DecisionContext, DecisionRecommendation, DecisionScore
from .scorer import DecisionScorer

logger = logging.getLogger("raj.decision.engine")


class DecisionEngine:
    """Evaluates strategic and technical decisions aligned with Raj's personal reality."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        router: Optional[CognitiveRouter] = None,
    ):
        self.db = db
        self.router = router or CognitiveRouter(db=db)
        self.context_builder = DecisionContextBuilder(db=db)
        self.scorer = DecisionScorer()
        self.memory_mgr = MemoryLifecycleManager(db=db) if db else None

    async def decide(self, query: str) -> DecisionRecommendation:
        """
        Synthesize personal context, compute multidimensional score, formulate recommendation,
        and record procedural principle to memory.
        """
        # 1. Build Personal Decision Context
        context = await self.context_builder.build(query)

        # 2. Score Decision Fit
        score = self.scorer.score(context)

        # 3. Formulate Recommendation based on Context & Constraints
        recommendation = await self._synthesize_recommendation(context, score)

        # 4. Store Decision Principle as PROCEDURAL Memory
        if self.memory_mgr and recommendation.procedural_memory_entry:
            try:
                await self.memory_mgr.create_memory(
                    content=recommendation.procedural_memory_entry,
                    category=MemoryCategory.PROCEDURAL,
                    storage_type=StorageType.PERMANENT,
                    is_explicit=True,
                    source_type="decision_engine",
                )
            except Exception as e:
                logger.warning(f"Failed to record procedural memory for decision: {e}")

        return recommendation

    async def _synthesize_recommendation(
        self, context: DecisionContext, score: DecisionScore
    ) -> DecisionRecommendation:
        """Synthesize personalized decision, reasoning, tradeoffs, and concrete next actions."""
        q_lower = context.query.lower()

        # A. Specific scenario: Kubernetes / Heavy Infra for Startup
        if "kubernetes" in q_lower or "k8s" in q_lower:
            decision = "NO — Avoid Kubernetes for your early-stage startup. Use a single VPS (e.g. Hetzner/DigitalOcean) with Docker Compose or Render/Fly.io."
            reasoning = (
                f"Given your current reality ({context.constraints.hardware}, solo developer, 0 budget tolerance), "
                "Kubernetes introduces massive operational overhead (YAML configs, ingress controllers, cluster maintenance) "
                "that diverts valuable time from building core product features and achieving product-market fit."
            )
            tradeoffs = {
                "advantages": [
                    "Near-zero maintenance and instant deployment cycles",
                    "Lower monthly infrastructure cost ($5-$20/mo vs $100+/mo for managed k8s)",
                    "Simple local-first replication on MacBook M1 with Docker Compose",
                ],
                "disadvantages": [
                    "Requires vertical server scaling or manual multi-node migration later when traffic grows",
                    "Lacks automated out-of-the-box pod autoscaling",
                ],
            }
            next_action = "Scaffold a clean Dockerfile and docker-compose.yml for your service and deploy on a single virtual server."
            principle = f"Decision for startup infrastructure: Prefer simple Docker Compose/single VPS over Kubernetes during MVP stage."

        # B. Microservices vs Monolith
        elif "microservice" in q_lower:
            decision = "NO — Build a Modular Monolith first."
            reasoning = (
                "For a team of 1 developer, microservices create distributed debugging complexity, network latency, "
                "and deployment friction with zero scaling benefits at early stages."
            )
            tradeoffs = {
                "advantages": ["Single codebase, unified refactoring, fast local testing, instant shared types"],
                "disadvantages": ["Requires disciplined module boundaries within the monolithic codebase"],
            }
            next_action = "Organize code into isolated domain packages (e.g., core/auth, core/billing) within a single repository."
            principle = "Decision principle: Build modular monoliths before breaking into microservices."

        # C. General Strategic Query
        else:
            decision = f"Proceed with the simplest, most sovereign local-first approach for: {context.query}"
            reasoning = (
                f"Aligining with your goals ({len(context.active_goals)} active goals) and constraints "
                f"({context.constraints.hardware}, solo developer), prioritizing speed to value and sovereign execution."
            )
            tradeoffs = {
                "advantages": ["Fastest time to execution", "Low financial cost", "Full control and ownership"],
                "disadvantages": ["Requires intentional architectural discipline"],
            }
            next_action = "Define a minimal 1-week milestone and execute the highest-leverage task first."
            principle = f"Decision principle: Optimize for developer velocity and simple architectures on '{context.query[:50]}'."

        return DecisionRecommendation(
            query=context.query,
            decision=decision,
            reasoning=reasoning,
            tradeoffs=tradeoffs,
            next_action=next_action,
            score=score,
            procedural_memory_entry=principle,
        )
