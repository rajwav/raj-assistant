"""Document Analyst Agent for document Q&A, comparison, and literature synthesis."""

import logging
from typing import Any, Dict, List, Optional
from ..documents.retriever import DocumentRetriever
from ..memory.database import DatabaseManager
from ..router.engine import CognitiveRouter
from ..security.permissions import PermissionRing
from .base import BaseAgent
from .models import AgentStatus, AgentType, DocumentAnalysisResult

logger = logging.getLogger("raj.agents.document_analyst")


class DocumentAnalystAgent(BaseAgent):
    """Ephemeral specialist analyzing ingested documents, comparing sources, and answering queries."""

    def __init__(
        self,
        retriever: DocumentRetriever,
        db: Optional[DatabaseManager] = None,
        router: Optional[CognitiveRouter] = None,
    ):
        super().__init__(
            name="document_analyst",
            agent_type=AgentType.DOCUMENT_ANALYST,
            purpose="Analyzes multi-format indexed documents, compares literature, and answers technical questions.",
            allowed_capabilities=[
                "document_qa",
                "document_summarization",
                "literature_comparison",
                "chunk_retrieval",
            ],
            permission_ring=PermissionRing.RING_1,
        )
        self.retriever = retriever
        self.db = db
        self.router = router

    async def analyze(self, task: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Assess task complexity and identify relevant keywords."""
        words = [w.strip() for w in task.split() if len(w) > 3]
        return {
            "task_type": "document_qa",
            "keywords": words[:5],
            "requires_retrieval": True,
        }

    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> DocumentAnalysisResult:
        """Execute document analysis or Q&A query using DocumentRetriever."""
        self.status = AgentStatus.BUSY
        try:
            # 1. Retrieve top matching chunks
            matches = await self.retriever.search(task, limit=6)
            consulted_docs = list(dict.fromkeys([m.file_name for m in matches]))

            if not matches:
                return DocumentAnalysisResult(
                    query=task,
                    documents_consulted=[],
                    key_findings=["No indexed documents match the query."],
                    synthesis="No relevant context found in current document brain.",
                    direct_answer="No matching document passages found.",
                    relevance_score=0.0,
                )

            # 2. Extract key findings from top chunks
            findings = []
            for m in matches[:4]:
                first_sent = m.content.split(".")[0].strip()
                if len(first_sent) > 15:
                    findings.append(f"[{m.file_name}]: {first_sent}.")

            # 3. Formulate direct answer and synthesis
            top_chunk = matches[0]
            direct_answer = top_chunk.content[:400]
            synthesis = (
                f"Synthesized from {len(consulted_docs)} sources ({', '.join(consulted_docs)}). "
                f"Primary relevance from {top_chunk.file_name} ({int(top_chunk.relevance_score*100)}% match)."
            )

            avg_score = sum(m.relevance_score for m in matches) / max(1, len(matches))

            res = DocumentAnalysisResult(
                query=task,
                documents_consulted=consulted_docs,
                key_findings=findings,
                synthesis=synthesis,
                direct_answer=direct_answer,
                relevance_score=round(avg_score, 2),
            )
            return res

        finally:
            self.status = AgentStatus.AVAILABLE

    async def summarize(self, result: Any) -> str:
        """Render markdown summary of document analysis."""
        if isinstance(result, DocumentAnalysisResult):
            lines = [
                f"### Document Analysis: {result.query}",
                f"**Sources Consulted**: {', '.join(result.documents_consulted)}",
                f"**Confidence**: {int(result.relevance_score * 100)}%\n",
                f"**Direct Answer**:\n{result.direct_answer}\n",
                "**Key Findings**:",
            ]
            for f in result.key_findings:
                lines.append(f"- {f}")
            return "\n".join(lines)
        return str(result)
