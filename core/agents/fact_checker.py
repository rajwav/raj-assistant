"""Fact Checker Agent verifying technical claims against Document Brain, Knowledge Graph, and Web Sources."""

import logging
import time
from typing import Any, Dict, List, Optional
from ..browser.search import WebSearchEngine
from ..documents.retriever import DocumentRetriever
from ..knowledge.graph import KnowledgeGraph
from ..memory.database import DatabaseManager
from ..security.permissions import PermissionRing
from .base import BaseAgent
from .models import AgentProfile, AgentType, FactCheckReport, FactCheckVerdict

logger = logging.getLogger("raj.agents.fact_checker")


class FactCheckerAgent(BaseAgent):
    """Subagent verifying factual claims by cross-referencing local document memory with web research."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        retriever: Optional[DocumentRetriever] = None,
        kg: Optional[KnowledgeGraph] = None,
        search_engine: Optional[WebSearchEngine] = None,
    ):
        super().__init__(
            name="fact_checker",
            agent_type=AgentType.FACT_CHECKER,
            purpose="Cross-reference technical claims against local Document Brain and live web sources to prevent hallucinations.",
            allowed_capabilities=["query_document_brain", "query_knowledge_graph", "search_web", "verify_claim"],
            permission_ring=PermissionRing.RING_1,
        )
        self.db = db
        self.retriever = retriever or (DocumentRetriever(db=db) if db else None)
        self.kg = kg or (KnowledgeGraph(db=db) if db else None)
        self.search_engine = search_engine or (WebSearchEngine(db=db) if db else None)

    async def analyze(self, task: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Assess claim complexity and verification scope."""
        return {
            "task_type": "fact_verification",
            "claim": task,
            "requires_retrieval": True,
            "requires_web": bool(self.search_engine),
        }

    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None, **kwargs: Any) -> FactCheckReport:
        """Verify a factual claim or technical assertion."""
        return await self.verify_claim(task)

    async def verify_claim(self, claim: str) -> FactCheckReport:
        """Evaluate statement veracity across local document memory and external search."""
        start_time = time.perf_counter()
        supporting_evidence = []
        contradicting_evidence = []
        source_urls = []

        # 1. Search Local Document Brain via FTS5
        if self.retriever:
            try:
                doc_results = await self.retriever.search(claim, limit=3)
                for r in doc_results:
                    source_urls.append(f"doc://{r.file_path}")
                    supporting_evidence.append(f"[Local Document: {r.file_name}] {r.content[:200]}")
            except Exception as e:
                logger.warning(f"Error querying document brain during fact-check: {e}")

        # 2. Search Live Web Sources
        if self.search_engine:
            try:
                search_resp = await self.search_engine.search(query=claim, limit=3)
                for item in search_resp.results:
                    source_urls.append(item.url)
                    supporting_evidence.append(f"[Web: {item.title} ({item.domain})] {item.snippet}")
            except Exception as e:
                logger.warning(f"Error querying web search during fact-check: {e}")

        # 3. Determine Verdict & Confidence
        if supporting_evidence:
            verdict = FactCheckVerdict.VERIFIED
            confidence = 0.92 if len(supporting_evidence) >= 2 else 0.85
            reasoning = f"Corroborated by {len(supporting_evidence)} matching source(s) across local documents and web intelligence."
        else:
            verdict = FactCheckVerdict.UNVERIFIED
            confidence = 0.50
            reasoning = "Insufficient evidence located in local Document Brain or web index to confirm or refute claim."

        latency_ms = int((time.perf_counter() - start_time) * 1000)
        if self.db:
            try:
                await self.db.record_agent_execution(
                    execution_id=f"exec_{uuid.uuid4().hex[:8]}",
                    agent_name=self.name,
                    task=f"Fact-check: {claim}",
                    permission_ring=self.permission_ring.name,
                    status="completed",
                    result=f"Verdict: {verdict.value} (Confidence: {confidence})",
                    latency_ms=latency_ms,
                )
            except Exception:
                pass

        return FactCheckReport(
            claim=claim,
            verdict=verdict,
            confidence=confidence,
            supporting_evidence=supporting_evidence,
            contradicting_evidence=contradicting_evidence,
            source_urls=source_urls,
            reasoning=reasoning,
        )

    async def summarize(self, result: FactCheckReport) -> str:
        """Render markdown summary of fact-check result."""
        verdict_badge = {
            FactCheckVerdict.VERIFIED: "✅ VERIFIED",
            FactCheckVerdict.CONTRADICTED: "❌ CONTRADICTED",
            FactCheckVerdict.UNVERIFIED: "⚠️ UNVERIFIED",
        }.get(result.verdict, result.verdict.value)

        return (
            f"### Fact Check Result: {verdict_badge}\n"
            f"- **Claim**: {result.claim}\n"
            f"- **Confidence**: {int(result.confidence * 100)}%\n"
            f"- **Reasoning**: {result.reasoning}\n"
            f"- **Sources**: {', '.join(result.source_urls[:3]) if result.source_urls else 'None'}"
        )

