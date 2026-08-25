"""Unit tests for Provider Health System and Healthy Routing Filtering."""

import pytest
from core.router.classifier import TaskDomain
from core.router.engine import CognitiveRouter
from core.router.optimizer import AdaptiveRoutingOptimizer
from core.router.providers.cloud import CloudProvider
from core.router.providers.health import ProviderHealthChecker, ProviderStatus
from core.router.types import ChatMessage, MessageRole


@pytest.mark.asyncio
async def test_provider_health_check_all():
    checker = ProviderHealthChecker(
        anthropic_key="mock-ant-key",
        gemini_key="mock-gem-key",
        openai_key=None,
    )
    health = await checker.check_all(force_refresh=True)

    assert "anthropic" in health
    assert "gemini" in health
    assert "openai" in health
    assert "ollama" in health
    assert "mock" in health

    assert health["anthropic"].available is True
    assert health["gemini"].available is True
    assert health["openai"].available is False
    assert health["mock"].available is True


@pytest.mark.asyncio
async def test_ollama_offline_diagnostic():
    checker = ProviderHealthChecker(ollama_url="http://localhost:9999")
    ollama_stat = await checker.check_ollama()

    assert ollama_stat.available is False
    assert ollama_stat.status == "OFFLINE"
    assert "Ollama" in ollama_stat.reason


@pytest.mark.asyncio
async def test_router_never_selects_unhealthy_provider(test_db):
    router = CognitiveRouter(db=test_db)
    # Configure mock health checker where only Gemini and Mock are healthy
    router.health_checker.anthropic_key = None
    router.health_checker.openai_key = None
    router.health_checker.gemini_key = "test-gemini-key"

    # For a coding task that usually prefers Claude:
    decision = await router.decide_route("Write an async python database connection pool")
    # Should route to Gemini (healthy cloud) or Mock, NOT Anthropic or Ollama!
    assert decision.model in ("gemini-pro-latest", "gemini-3.6-flash", "gemini-flash-latest", "gemini-1.5-flash", "gemini-2.0-flash", "mock-llm-v1")
    assert decision.provider in ("cloud", "mock")


@pytest.mark.asyncio
async def test_cloud_gemini_native_request_construction():
    cloud = CloudProvider(gemini_key="test-key-123")
    assert cloud._determine_vendor("gemini-3.6-flash") == "gemini"
    assert cloud._determine_vendor("gemini-flash-latest") == "gemini"
    assert cloud._determine_vendor("gemini-2.0-flash") == "gemini"
    assert cloud._determine_vendor("claude-3-7-sonnet-latest") == "anthropic"
    assert cloud._determine_vendor("gpt-4o") == "openai"


@pytest.mark.asyncio
async def test_gemini_provider_mock_generation(monkeypatch):
    """Verify Gemini native generation parses response and maps legacy models."""
    cloud = CloudProvider(gemini_key="test-gemini-key")

    class MockResponse:
        status_code = 200
        def json(self):
            return {
                "candidates": [{
                    "content": {"parts": [{"text": "Hello from Gemini 3.6 Flash"}]},
                    "finishReason": "STOP"
                }],
                "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 8}
            }
        def raise_for_status(self):
            pass

    async def mock_post(*args, **kwargs):
        return MockResponse()

    monkeypatch.setattr("httpx.AsyncClient.post", mock_post)

    messages = [ChatMessage(role=MessageRole.USER, content="Hello Gemini")]
    resp = await cloud.generate(messages, model="gemini-1.5-flash")
    assert resp.content == "Hello from Gemini 3.6 Flash"
    assert resp.model == "gemini-3.6-flash"
    assert resp.provider == "gemini"
    assert resp.tokens_in == 10
    assert resp.tokens_out == 8


def test_find_ollama_binary_discovery():
    from core.router.providers.health import find_ollama_binary
    ollama_bin = find_ollama_binary()
    if ollama_bin:
        assert "ollama" in ollama_bin


def test_ollama_gpu_acceleration_detection():
    from core.router.providers.health import detect_gpu_acceleration
    import platform
    gpu = detect_gpu_acceleration()
    if platform.system() == "Darwin":
        assert "Metal" in gpu
    else:
        assert gpu in ("CUDA ✅", "CPU")


@pytest.mark.asyncio
async def test_ollama_model_discovery_3b_and_7b():
    checker = ProviderHealthChecker(ollama_url="http://localhost:9999")
    status = await checker.check_ollama()
    assert "qwen2.5:3b" in status.models or len(status.models) == 0
    assert status.gpu_acceleration is not None


@pytest.mark.asyncio
async def test_router_dynamic_local_model_selection(test_db):
    router = CognitiveRouter(db=test_db)
    # Enable Ollama as healthy vendor
    healthy = ["ollama", "mock"]

    # 1. Fast general task -> qwen2.5:3b
    decision_fast = await router.optimizer.select_optimal_route(
        domain=TaskDomain.GENERAL_CHAT,
        base_reason="Chat query",
        local_only=True,
        healthy_vendors=healthy,
    )
    assert decision_fast.model == "qwen2.5:3b"
    assert decision_fast.provider == "ollama"

    # 2. Heavy coding task -> qwen2.5:7b
    decision_code = await router.optimizer.select_optimal_route(
        domain=TaskDomain.CODING,
        base_reason="Coding task",
        local_only=True,
        healthy_vendors=healthy,
    )
    assert decision_code.model == "qwen2.5:7b"
    assert decision_code.provider == "ollama"

@pytest.mark.asyncio
async def test_running_ollama_detected(monkeypatch):
    """Verify that when Ollama HTTP API is reachable, status is AVAILABLE."""
    checker = ProviderHealthChecker(ollama_url="http://localhost:11434")

    # Mock successful HTTP 200 /api/tags response
    async def mock_get(*args, **kwargs):
        class MockResponse:
            status_code = 200
            def json(self):
                return {
                    "models": [
                        {"name": "qwen2.5:3b"},
                        {"name": "qwen2.5:7b"},
                    ]
                }
        return MockResponse()

    import httpx
    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)

    status = await checker.check_ollama()
    assert status.available is True
    assert status.status == "AVAILABLE"
    assert "qwen2.5:3b" in status.models
    assert "qwen2.5:7b" in status.models
    assert status.gpu_acceleration is not None


@pytest.mark.asyncio
async def test_model_discovery(monkeypatch):
    """Verify discovery of 3b and 7b models."""
    checker = ProviderHealthChecker(ollama_url="http://localhost:11434")

    async def mock_get(*args, **kwargs):
        class MockResponse:
            status_code = 200
            def json(self):
                return {"models": [{"name": "qwen2.5:3b"}, {"name": "qwen2.5:7b"}]}
        return MockResponse()

    import httpx
    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)

    status = await checker.check_ollama()
    assert "qwen2.5:3b" in status.models
    assert "qwen2.5:7b" in status.models


@pytest.mark.asyncio
async def test_router_selects_local_model(test_db):
    """Verify router dynamically chooses local models (3b for fast, 7b for complex)."""
    router = CognitiveRouter(db=test_db)
    healthy = ["ollama", "mock"]

    # Fast task -> 3b
    decision_fast = await router.optimizer.select_optimal_route(
        domain=TaskDomain.GENERAL_CHAT,
        base_reason="Chat",
        local_only=True,
        healthy_vendors=healthy,
    )
    assert decision_fast.model == "qwen2.5:3b"

    # Coding task -> 7b
    decision_code = await router.optimizer.select_optimal_route(
        domain=TaskDomain.CODING,
        base_reason="Code",
        local_only=True,
        healthy_vendors=healthy,
    )
    assert decision_code.model == "qwen2.5:7b"
