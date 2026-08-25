"""Learning Coach Agent guiding skill acquisition, syllabus structuring, and roadmap synthesis."""

import logging
from typing import Any, Dict, List, Optional
from ..goals.tracker import GoalTracker
from ..knowledge.graph import KnowledgeGraph
from ..memory.database import DatabaseManager
from ..security.permissions import PermissionRing
from .base import BaseAgent
from .models import AgentStatus, AgentType, LearningPathResult

logger = logging.getLogger("raj.agents.learning_coach")


class LearningCoachAgent(BaseAgent):
    """Specialized worker synthesizing structured personalized learning trajectories."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        goal_tracker: Optional[GoalTracker] = None,
        knowledge_graph: Optional[KnowledgeGraph] = None,
    ):
        super().__init__(
            name="Learning Coach Agent 📚",
            agent_type=AgentType.LEARNING_COACH,
            purpose="Personal learning intelligence, skill progression trees, and curriculum generation.",
            allowed_capabilities=["knowledge_read", "goals_read", "identity_read"],
            permission_ring=PermissionRing.RING_0,
        )
        self.db = db
        self.goal_tracker = goal_tracker or (GoalTracker(db) if db else None)
        self.knowledge_graph = knowledge_graph or (KnowledgeGraph(db) if db else None)

    async def analyze(self, task: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Determine learning goal scope and user background."""
        return {
            "target_domain": task.strip(),
            "evaluation_mode": "progressive_mastery",
        }

    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> LearningPathResult:
        """Construct personalized learning roadmap."""
        self.status = AgentStatus.BUSY
        domain = task.replace("learn", "").replace("Learn", "").replace("coach", "").replace("study", "").strip()

        # Check existing knowledge graph concepts
        known_concepts = []
        if self.knowledge_graph:
            concepts = await self.knowledge_graph.list_all_concepts()
            known_concepts = [c.name for c in concepts]

        # Determine level based on known concepts
        is_advanced = any(k.lower() in domain.lower() for k in known_concepts)
        curr_level = "Intermediate Python & Applied ML Foundations" if is_advanced else "Solid Software Engineering & Python Basics"

        # Construct curriculum stages
        if "deep learning" in domain.lower() or "ai" in domain.lower() or "transformer" in domain.lower():
            recommended_path = [
                {"stage": "Week 1: Fundamentals", "focus": "Multilayer Perceptrons, Backpropagation, and PyTorch Autograd from scratch."},
                {"stage": "Week 2: Convolution & Sequence", "focus": "CNN feature maps, RNNs, and Seq2Seq Encoder-Decoder mechanisms."},
                {"stage": "Week 3: Attention & Transformers", "focus": "Self-Attention, Multi-Head Query-Key-Value projections, and Positional encodings."},
                {"stage": "Week 4: Foundation Engineering", "focus": "Transformer fine-tuning, KV Caching, LoRA, and local quantized inference on Apple Silicon Metal."},
            ]
            milestones = [
                "Implement Linear layer + Backprop from scratch in NumPy",
                "Train a miniature Transformer on synthetic language data",
                "Deploy local LLM inference engine with KV caching",
            ]
        elif "system design" in domain.lower() or "distributed" in domain.lower() or "architecture" in domain.lower():
            recommended_path = [
                {"stage": "Week 1: Storage & Concurrency", "focus": "B-Trees, SQLite WAL mode, AsyncIO event loops, and lock-free data structures."},
                {"stage": "Week 2: Distributed State", "focus": "Raft/Paxos consensus, event sourcing, Pub/Sub messaging, and idempotency keys."},
                {"stage": "Week 3: Resilient Architecture", "focus": "Circuit breakers, bulkhead isolation, transaction journals, and multi-tenant sandboxing."},
            ]
            milestones = [
                "Build crash-resilient write-ahead transaction log",
                "Implement high-throughput event pub/sub with backpressure",
            ]
        else:
            recommended_path = [
                {"stage": "Week 1: Core Mechanics", "focus": f"Master fundamental principles, syntax, and mental models of {domain}."},
                {"stage": "Week 2: Advanced Patterns", "focus": f"Build non-trivial architectural components and handle edge cases in {domain}."},
                {"stage": "Week 3: Production Project", "focus": f"Deliver an end-to-end working system and write unit/integration tests."},
            ]
            milestones = [
                f"Complete hands-on implementation project in {domain}",
                f"Integrate {domain} capabilities into RAJ OS workflow",
            ]

        self.status = AgentStatus.AVAILABLE
        return LearningPathResult(
            goal=domain or "Technical Mastery",
            current_level=curr_level,
            recommended_path=recommended_path,
            estimated_weeks=len(recommended_path),
            key_milestones=milestones,
        )

    async def summarize(self, result: LearningPathResult) -> str:
        """Format learning path in markdown."""
        lines = [
            f"## 📚 Personalized Learning Roadmap: {result.goal}\n",
            f"**Current Level Assessment:** {result.current_level}\n",
            f"**Estimated Duration:** {result.estimated_weeks} Weeks\n",
            "### Recommended Curriculum:",
        ]
        for step in result.recommended_path:
            lines.append(f"- **{step['stage']}:** {step['focus']}")
        lines.append("\n### Key Actionable Milestones:")
        for m in result.key_milestones:
            lines.append(f"✓ {m}")
        return "\n".join(lines)
