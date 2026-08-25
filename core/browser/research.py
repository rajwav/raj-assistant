"""Autonomous Web Research Service synthesizing structured insights with LLM attribution."""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from core.browser.models import SearchResponse, SearchResult
from core.browser.search import WebSearchEngine
from core.memory.database import DatabaseManager
from core.router.engine import CognitiveRouter
from core.router.types import ChatMessage, MessageRole

logger = logging.getLogger("raj.browser.research")


class WebResearchService:
    """Coordinates search, source content aggregation, LLM synthesis, and attribution."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        search_engine: Optional[WebSearchEngine] = None,
        router: Optional[CognitiveRouter] = None,
    ):
        self.db = db
        self.search_engine = search_engine or WebSearchEngine(db=db)
        self.router = router or CognitiveRouter(db=db)

    async def conduct_research(
        self,
        topic: str,
        limit: int = 5,
    ) -> Dict[str, Any]:
        """Perform end-to-end web research, source extraction, and grounded synthesis."""
        clean_topic = topic.strip()
        if not clean_topic:
            return {
                "topic": "",
                "synthesis": "No research topic provided.",
                "key_findings": [],
                "sources": [],
                "confidence": 0.0,
                "llm_synthesized": False,
            }

        # 1. Execute Search Query
        search_resp: SearchResponse = await self.search_engine.search(query=clean_topic, limit=limit)
        results = search_resp.results
        sources = [r.url for r in results if r.url]

        # If zero search results found
        if not results:
            return {
                "topic": clean_topic,
                "synthesis": f"No web sources found for '{clean_topic}'.",
                "key_findings": [],
                "sources": [],
                "confidence": 0.0,
                "llm_synthesized": False,
            }

        # 2. Extract Structured Source Context
        source_contexts = self._extract_source_contexts(results)

        # 3. Check LLM Provider Availability & Synthesize
        synthesis, key_findings, llm_synthesized = await self._synthesize_with_llm(clean_topic, source_contexts)

        # 4. Calculate Confidence Score
        confidence = self._calculate_confidence(results, llm_synthesized)

        # 5. Persist Research Insight to SQLite Database
        if self.db:
            try:
                import uuid
                insight_id = f"ri_{uuid.uuid4().hex[:8]}"
                await self.db.store_research_insight(
                    insight_id=insight_id,
                    query=clean_topic,
                    sources=sources,
                    findings=key_findings,
                    confidence=confidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record research insight to DB: {e}")

        return {
            "topic": clean_topic,
            "synthesis": synthesis,
            "key_findings": key_findings,
            "sources": sources,
            "confidence": confidence,
            "llm_synthesized": llm_synthesized,
        }

    def _extract_source_contexts(self, results: List[SearchResult]) -> List[Dict[str, str]]:
        """Format individual search results into clean source chunks for synthesis."""
        contexts = []
        for i, r in enumerate(results):
            title = (r.title or f"Source {i+1}").strip()
            url = r.url or ""
            domain = r.domain or ""
            snippet = (r.snippet or "").strip()
            contexts.append({
                "index": str(i + 1),
                "title": title,
                "url": url,
                "domain": domain,
                "snippet": snippet,
            })
        return contexts

    async def _synthesize_with_llm(
        self,
        topic: str,
        sources: List[Dict[str, str]],
    ) -> Tuple[str, List[str], bool]:
        """Synthesize source snippets into comprehensive key findings via LLM router."""
        # 1. Build Grounded Research Prompt
        sources_text_block = "\n\n".join(
            f"[{s['index']}] {s['title']} ({s['domain']})\nURL: {s['url']}\nSnippet: {s['snippet']}"
            for s in sources
        )

        system_instruction = (
            "You are the RAJ Assistant Web Research Analyst. Your task is to analyze retrieved web search sources "
            "and synthesize an objective, concrete, and highly informative research report on the user's topic.\n\n"
            "Rules:\n"
            "1. Base your synthesis and key findings ONLY on the provided sources below.\n"
            "2. Do NOT invent facts or hallucinate external claims.\n"
            "3. Format output strictly as follows:\n"
            "SYNTHESIS: <A comprehensive 2-3 sentence overview synthesizing the topic based on the sources>\n"
            "FINDINGS:\n"
            "1. <Concrete finding with detail> (Source: [Domain or Title])\n"
            "2. <Concrete finding with detail> (Source: [Domain or Title])\n"
            "3. <Concrete finding with detail> (Source: [Domain or Title])\n"
            "(Provide 3 to 6 key findings total)"
        )

        user_content = f"Research Topic: {topic}\n\nRetrieved Web Sources:\n{sources_text_block}"

        messages = [
            ChatMessage(role=MessageRole.SYSTEM, content=system_instruction),
            ChatMessage(role=MessageRole.USER, content=user_content),
        ]

        # 2. Check if a real LLM provider is available
        health = await self.router.health_checker.check_all()
        has_real_llm = any(
            h.available for name, h in health.items()
            if name in ("gemini", "anthropic", "openai", "ollama")
        )

        if not has_real_llm:
            # Fallback when LLM is offline: honest fallback findings directly from snippets
            return self._build_offline_fallback(sources)

        # 3. Call LLM Router
        try:
            resp = await self.router.generate(messages, temperature=0.2)
            content = resp.content.strip()

            # Verify response is not mock or empty
            if not content or "Provider is currently offline" in content or "Acknowledged" in content:
                return self._build_offline_fallback(sources)

            synthesis, findings = self._parse_llm_response(content, sources)
            if findings:
                return synthesis, findings, True
            else:
                return self._build_offline_fallback(sources)

        except Exception as e:
            logger.warning(f"LLM web research synthesis failed ({e}). Using offline fallback.")
            return self._build_offline_fallback(sources)

    def _parse_llm_response(self, text: str, sources: List[Dict[str, str]]) -> Tuple[str, List[str]]:
        """Parse structured SYNTHESIS and FINDINGS sections from LLM completion."""
        synthesis = ""
        findings = []

        synth_match = re.search(r"SYNTHESIS:\s*(.*?)(?=FINDINGS:|$)", text, re.DOTALL | re.IGNORECASE)
        if synth_match:
            synthesis = synth_match.group(1).strip()

        findings_match = re.search(r"FINDINGS:\s*(.*)", text, re.DOTALL | re.IGNORECASE)
        if findings_match:
            raw_findings = findings_match.group(1).strip()
            for line in raw_findings.split("\n"):
                line = line.strip()
                # Remove leading numbers/bullets like "1.", "•", "-"
                cleaned = re.sub(r"^(?:\d+[\.\)]|\*|-|•)\s*", "", line).strip()
                if cleaned and len(cleaned) > 10:
                    findings.append(cleaned)

        # Fallback if structure parsing didn't find clear sections
        if not synthesis and not findings:
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            if lines:
                synthesis = lines[0]
                for l in lines[1:]:
                    cleaned = re.sub(r"^(?:\d+[\.\)]|\*|-|•)\s*", "", l).strip()
                    if cleaned and len(cleaned) > 10:
                        findings.append(cleaned)

        if not synthesis:
            synthesis = f"Synthesized research based on {len(sources)} retrieved web sources."

        return synthesis, findings

    def _build_offline_fallback(self, sources: List[Dict[str, str]]) -> Tuple[str, List[str], bool]:
        """Produce an honest, grounded fallback when LLM is offline using direct source snippets."""
        synthesis = (
            f"Sources retrieved successfully ({len(sources)} sources), but deep synthesis is unavailable "
            f"because the LLM provider is offline."
        )
        findings = []
        for s in sources:
            if s["snippet"]:
                title_prefix = f"{s['title']}: " if s["title"] else ""
                domain_tag = f" (Source: {s['domain']})" if s["domain"] else ""
                findings.append(f"{title_prefix}{s['snippet']}{domain_tag}")

        if not findings:
            for s in sources:
                findings.append(f"{s['title']} — {s['url']}")

        return synthesis, findings[:6], False

    def _calculate_confidence(self, results: List[SearchResult], llm_synthesized: bool) -> float:
        """Calculate grounded confidence score based on source volume and LLM synthesis."""
        if not results:
            return 0.0
        score = 0.60
        if len(results) >= 2:
            score += 0.10
        if len(results) >= 3:
            score += 0.05
        if len(results) >= 5:
            score += 0.05
        if llm_synthesized:
            score += 0.10
        return min(0.95, round(score, 2))
