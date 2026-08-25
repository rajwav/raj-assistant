"""Unit tests for the Cognitive Router and Task Classifier."""

import pytest
from core.router.classifier import TaskClassifier
from core.router.engine import CognitiveRouter
from core.router.providers.mock import MockProvider
from core.router.types import ChatMessage, MessageRole, TaskDomain


def test_task_classifier_precision():
    classifier = TaskClassifier()

    # 1. Coding: "Build a React dashboard"
    d1 = classifier.classify("Build a React dashboard")
    assert d1.domain == TaskDomain.CODING
    assert d1.confidence >= 0.85
    assert "react" in d1.reason.lower() or "build" in d1.reason.lower()

    # 2. Coding: "Build a modern FastAPI router for managing personal tasks"
    d2 = classifier.classify("Build a modern FastAPI router for managing personal tasks")
    assert d2.domain == TaskDomain.CODING
    assert d2.confidence >= 0.88
    assert "fastapi" in d2.reason.lower() or "router" in d2.reason.lower()

    # 3. Research: "Analyze this research paper"
    d3 = classifier.classify("Analyze this research paper on transformers")
    assert d3.domain == TaskDomain.RESEARCH
    assert d3.confidence >= 0.85
    assert "research" in d3.reason.lower() or "analyze" in d3.reason.lower()

    # 4. System Automation: "Open VS Code and create file"
    d4 = classifier.classify("Open VS Code and create file")
    assert d4.domain == TaskDomain.SYSTEM_AUTOMATION
    assert d4.confidence >= 0.85
    assert "open" in d4.reason.lower() or "vs code" in d4.reason.lower()

    # 5. Personal Memory / Privacy: "Remember my preference"
    d5 = classifier.classify("Remember my preference for clean Python code")
    assert d5.domain == TaskDomain.PRIVATE_DATA
    assert d5.is_private is True
    assert d5.provider == "ollama"
    assert d5.confidence >= 0.90

    # 6. Strict PII regex detection
    d6 = classifier.classify("My api_key is sk-proj-123456789")
    assert d6.domain == TaskDomain.PRIVATE_DATA
    assert d6.is_private is True
    assert d6.provider == "ollama"
    assert d6.confidence >= 0.95

    # 7. General conversational chat
    d7 = classifier.classify("Hello, how are you today?")
    assert d7.domain == TaskDomain.GENERAL_CHAT
    assert d7.is_private is False


@pytest.mark.asyncio
async def test_mock_provider_generation_and_streaming():
    provider = MockProvider()
    messages = [ChatMessage(role=MessageRole.USER, content="System check test")]

    # Test generation
    resp = await provider.generate(messages, model="mock-model")
    assert resp.model == "mock-model"
    assert "System check test" in resp.content
    assert resp.tokens_out > 0

    # Test streaming
    chunks = []
    async for chunk in provider.stream(messages, model="mock-model"):
        chunks.append(chunk.delta)

    streamed_text = "".join(chunks)
    assert "System check test" in streamed_text


@pytest.mark.asyncio
async def test_cognitive_router_fallback():
    router = CognitiveRouter()
    # Force mock provider for deterministic test
    router.register_provider("mock", MockProvider())
    router.fallback_order = ["mock"]

    messages = [ChatMessage(role=MessageRole.USER, content="Hello RAJ OS")]
    resp = await router.generate(messages)
    assert resp is not None
    assert "Hello RAJ OS" in resp.content


@pytest.mark.asyncio
async def test_router_uses_existing_ollama_model_tag(monkeypatch):
    """Verify router normalizes model tag to exact installed Ollama inventory."""
    from core.router.providers.health import ProviderStatus

    router = CognitiveRouter()

    async def mock_check_all(self, force_refresh=False):
        return {
            "ollama": ProviderStatus(
                provider="ollama",
                available=True,
                status="AVAILABLE",
                models=["qwen2.5:3b", "qwen2.5:7b"],
                reason="Running",
            )
        }

    monkeypatch.setattr(router.health_checker, "check_all", mock_check_all.__get__(router.health_checker))

    decision = await router.decide_route("Refactor this python async function", local_only=True)
    assert decision.provider == "ollama"
    assert decision.model in ("qwen2.5:7b", "qwen2.5:3b")
    assert "-instruct" not in decision.model


@pytest.mark.asyncio
async def test_ollama_provider_called_for_ollama_route(monkeypatch):
    """Verify that when router selects Ollama, OllamaProvider is strictly invoked."""
    from core.router.providers.health import ProviderStatus
    from core.router.providers.ollama import OllamaProvider
    from core.router.types import LLMResponse

    router = CognitiveRouter()

    async def mock_check_all(self, force_refresh=False):
        return {
            "ollama": ProviderStatus(
                provider="ollama",
                available=True,
                status="AVAILABLE",
                models=["qwen2.5:7b"],
                reason="Running",
            )
        }

    called_provider = []

    async def mock_ollama_generate(self, messages, model, temperature=0.7, max_tokens=None):
        called_provider.append("ollama")
        return LLMResponse(content="Response from Ollama", provider="ollama", model=model, tokens_in=5, tokens_out=10)

    async def mock_ollama_is_available(self):
        return True

    monkeypatch.setattr(router.health_checker, "check_all", mock_check_all.__get__(router.health_checker))
    monkeypatch.setattr(OllamaProvider, "is_available", mock_ollama_is_available)
    monkeypatch.setattr(OllamaProvider, "generate", mock_ollama_generate)

    # Send a private/coding query that routes to Ollama
    messages = [ChatMessage(role=MessageRole.USER, content="Write code with my private key sk-12345")]
    resp = await router.generate(messages, local_only=True)

    assert "ollama" in called_provider
    assert resp.content == "Response from Ollama"
    assert resp.model == "qwen2.5:7b"


@pytest.mark.asyncio
async def test_no_cloud_fallback_when_ollama_available(monkeypatch):
    """Verify that local Ollama route never silently falls back to cloud."""
    from core.router.providers.health import ProviderStatus
    from core.router.providers.ollama import OllamaProvider
    from core.router.providers.cloud import CloudProvider

    router = CognitiveRouter()

    async def mock_check_all(self, force_refresh=False):
        return {
            "ollama": ProviderStatus(
                provider="ollama",
                available=True,
                status="AVAILABLE",
                models=["qwen2.5:7b"],
                reason="Running",
            )
        }

    cloud_called = []

    async def mock_cloud_generate(self, messages, model, temperature=0.7, max_tokens=None):
        cloud_called.append(True)
        raise RuntimeError("Cloud should not have been called!")

    async def mock_ollama_is_available(self):
        return True

    monkeypatch.setattr(router.health_checker, "check_all", mock_check_all.__get__(router.health_checker))
    monkeypatch.setattr(OllamaProvider, "is_available", mock_ollama_is_available)
    monkeypatch.setattr(CloudProvider, "generate", mock_cloud_generate)

    # Provider chosen for local task
    active_prov = await router.get_active_provider("ollama")
    assert isinstance(active_prov, OllamaProvider)
    assert active_prov.name == "ollama"
    assert len(cloud_called) == 0

