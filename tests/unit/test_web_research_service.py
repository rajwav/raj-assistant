"""Unit tests for WebResearchService: source extraction, LLM synthesis, attribution, and offline fallback."""

from unittest.mock import AsyncMock, MagicMock
import pytest

from core.browser.models import SearchResponse, SearchResult, TrustLevel
from core.browser.research import WebResearchService
from core.browser.search import WebSearchEngine
from core.memory.database import DatabaseManager
from core.router.engine import CognitiveRouter
from core.router.providers.health import ProviderStatus
from core.router.types import LLMResponse


@pytest.fixture
def mock_search_results():
    return [
        SearchResult(
            rank=1,
            title="Humanoid Robotics Advances 2026",
            url="https://robotics-journal.org/humanoid-2026",
            snippet="High-torque electric actuators and planetary gearboxes are replacing hydraulic power packs.",
            domain="robotics-journal.org",
            trust_level=TrustLevel.VERIFIED,
        ),
        SearchResult(
            rank=2,
            title="Vision-Language-Action Models in Manipulation",
            url="https://arxiv.org/abs/2601.99999",
            snippet="End-to-end VLA architectures demonstrate generalizable dexterous grasping across unseen objects.",
            domain="arxiv.org",
            trust_level=TrustLevel.VERIFIED,
        ),
        SearchResult(
            rank=3,
            title="Sim-to-Real Locomotion Transfer",
            url="https://nature.com/articles/robotics-locomotion",
            snippet="Reinforcement learning trained across billion-scale simulated environments enables robust rough-terrain traversal.",
            domain="nature.com",
            trust_level=TrustLevel.VERIFIED,
        ),
    ]


@pytest.mark.asyncio
async def test_web_research_source_extraction(mock_search_results):
    """Verify source contexts are extracted cleanly with indices, domains, and snippets."""
    service = WebResearchService()
    contexts = service._extract_source_contexts(mock_search_results)

    assert len(contexts) == 3
    assert contexts[0]["index"] == "1"
    assert contexts[0]["title"] == "Humanoid Robotics Advances 2026"
    assert contexts[0]["domain"] == "robotics-journal.org"
    assert "High-torque electric actuators" in contexts[0]["snippet"]
    assert contexts[1]["domain"] == "arxiv.org"


@pytest.mark.asyncio
async def test_web_research_offline_fallback_when_llm_unavailable(mock_search_results, test_db: DatabaseManager):
    """Verify service returns honest fallback findings when LLM providers are offline."""
    search_engine = WebSearchEngine(db=test_db)
    # Mock search engine to return known results
    search_engine.search = AsyncMock(return_value=SearchResponse(
        query="latest developments in humanoid robotics",
        results=mock_search_results,
        total_results=len(mock_search_results),
    ))

    router = CognitiveRouter(db=test_db)
    # Ensure health checker reports cloud & local offline
    router.health_checker.check_all = AsyncMock(return_value={
        "gemini": ProviderStatus(provider="gemini", available=False, status="OFFLINE"),
        "anthropic": ProviderStatus(provider="anthropic", available=False, status="OFFLINE"),
        "openai": ProviderStatus(provider="openai", available=False, status="OFFLINE"),
        "ollama": ProviderStatus(provider="ollama", available=False, status="OFFLINE"),
    })

    service = WebResearchService(db=test_db, search_engine=search_engine, router=router)
    res = await service.conduct_research("latest developments in humanoid robotics")

    assert res["topic"] == "latest developments in humanoid robotics"
    assert "LLM provider is offline" in res["synthesis"]
    assert res["llm_synthesized"] is False
    assert len(res["key_findings"]) == 3
    assert "Humanoid Robotics Advances 2026" in res["key_findings"][0]
    assert "Source: robotics-journal.org" in res["key_findings"][0]
    assert len(res["sources"]) == 3
    assert res["confidence"] > 0.60


@pytest.mark.asyncio
async def test_web_research_llm_synthesis_success(mock_search_results, test_db: DatabaseManager):
    """Verify service parses LLM synthesis, produces grounded findings, and attributes sources."""
    search_engine = WebSearchEngine(db=test_db)
    search_engine.search = AsyncMock(return_value=SearchResponse(
        query="latest developments in humanoid robotics",
        results=mock_search_results,
        total_results=len(mock_search_results),
    ))

    router = CognitiveRouter(db=test_db)
    # Mock healthy Gemini provider
    router.health_checker.check_all = AsyncMock(return_value={
        "gemini": ProviderStatus(provider="gemini", available=True, status="HEALTHY"),
        "ollama": ProviderStatus(provider="ollama", available=False, status="OFFLINE"),
    })

    llm_output_text = (
        "SYNTHESIS: Recent developments in humanoid robotics center on electric actuation, "
        "vision-language-action (VLA) foundation models, and scalable reinforcement learning in simulation.\n\n"
        "FINDINGS:\n"
        "1. Electric high-torque motors are displacing hydraulic actuators for enhanced efficiency and control. (Source: robotics-journal.org)\n"
        "2. End-to-end VLA architectures allow zero-shot dexterous grasping across novel tools. (Source: arxiv.org)\n"
        "3. Massive sim-to-real reinforcement learning achieves robust bipedal locomotion over rough terrain. (Source: nature.com)\n"
    )

    router.generate = AsyncMock(return_value=LLMResponse(
        content=llm_output_text,
        model="gemini-3.6-flash",
        provider="cloud",
        tokens_in=250,
        tokens_out=120,
    ))

    service = WebResearchService(db=test_db, search_engine=search_engine, router=router)
    res = await service.conduct_research("latest developments in humanoid robotics")

    assert res["topic"] == "latest developments in humanoid robotics"
    assert "Recent developments in humanoid robotics center on" in res["synthesis"]
    assert res["llm_synthesized"] is True
    assert len(res["key_findings"]) == 3
    assert "Electric high-torque motors" in res["key_findings"][0]
    assert "(Source: robotics-journal.org)" in res["key_findings"][0]
    assert "(Source: arxiv.org)" in res["key_findings"][1]
    assert len(res["sources"]) == 3
    assert res["confidence"] >= 0.85

    # Verify insight persisted in SQLite
    insights = await test_db.list_research_insights(limit=1)
    assert len(insights) >= 1
    assert "humanoid robotics" in insights[0]["query"]
    assert len(insights[0]["findings_json"]) == 3


@pytest.mark.asyncio
async def test_web_research_empty_or_zero_results(test_db: DatabaseManager):
    """Verify graceful handling when search yields empty query or zero results."""
    service = WebResearchService(db=test_db)
    
    # 1. Empty topic
    res_empty = await service.conduct_research("   ")
    assert res_empty["topic"] == ""
    assert res_empty["key_findings"] == []
    assert res_empty["confidence"] == 0.0

    # 2. Zero results
    service.search_engine.search = AsyncMock(return_value=SearchResponse(
        query="nonexistent_quantum_foo_12345",
        results=[],
        total_results=0,
    ))
    res_zero = await service.conduct_research("nonexistent_quantum_foo_12345")
    assert "No web sources found" in res_zero["synthesis"]
    assert res_zero["key_findings"] == []
    assert res_zero["confidence"] == 0.0
