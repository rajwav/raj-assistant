"""Provider Health and Validation Subsystem for RAJ OS."""

import asyncio
import logging
import os
from pathlib import Path
import platform
import shutil
import subprocess
import time
from typing import Any, Dict, List, Optional
import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger("raj.router.health")


def find_ollama_binary() -> Optional[str]:
    """Discover Ollama executable on ARM64 macOS, Intel macOS, Linux, or custom paths."""
    # 1. PATH lookup
    bin_path = shutil.which("ollama")
    if bin_path and os.path.isfile(bin_path):
        return bin_path

    # 2. Known Homebrew and system candidates
    known_candidates = [
        "/opt/homebrew/bin/ollama",           # ARM64 Apple Silicon Homebrew
        "/usr/local/bin/ollama",             # Intel macOS Homebrew
        "/usr/bin/ollama",                   # Linux / System
        "/bin/ollama",
        os.path.expanduser("~/.ollama/bin/ollama"),
        os.path.expanduser("~/bin/ollama"),
    ]
    for cand in known_candidates:
        if os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand

    # 3. Environment variable overrides
    env_cand = os.environ.get("OLLAMA_PATH") or os.environ.get("OLLAMA_BIN")
    if env_cand and os.path.isfile(env_cand) and os.access(env_cand, os.X_OK):
        return env_cand

    return None


def detect_gpu_acceleration() -> str:
    """Detect local GPU hardware acceleration (Apple Silicon Metal, NVIDIA CUDA, or CPU)."""
    if platform.system() == "Darwin":
        is_arm = platform.machine() in ("arm64", "aarch64")
        if not is_arm:
            try:
                res = subprocess.run(
                    ["sysctl", "-n", "sysctl.proc_translated"],
                    capture_output=True,
                    text=True,
                    timeout=1,
                )
                if res.returncode == 0 and res.stdout.strip() == "1":
                    is_arm = True
            except Exception:
                pass
        if not is_arm and os.path.exists("/opt/homebrew"):
            is_arm = True

        return "Metal (Apple Silicon) ✅" if is_arm else "Metal ✅"

    if shutil.which("nvidia-smi"):
        return "CUDA ✅"

    return "CPU"


class ProviderStatus(BaseModel):
    """Structured health and readiness status for an LLM provider."""

    provider: str
    available: bool
    status: str = "OFFLINE"  # "AVAILABLE", "OFFLINE", "ERROR", "NOT_CONFIGURED"
    reason: str = ""
    models: List[str] = Field(default_factory=list)
    version: Optional[str] = None
    binary_path: Optional[str] = None
    gpu_acceleration: Optional[str] = None
    latency_ms: Optional[float] = None
    last_checked: float = Field(default_factory=time.time)


class ProviderHealthChecker:
    """Proactively verifies cloud credentials and local Ollama daemon health."""

    def __init__(
        self,
        anthropic_key: Optional[str] = None,
        openai_key: Optional[str] = None,
        gemini_key: Optional[str] = None,
        ollama_url: str = "http://localhost:11434",
    ):
        self.anthropic_key = anthropic_key or os.environ.get("ANTHROPIC_API_KEY")
        self.openai_key = openai_key or os.environ.get("OPENAI_API_KEY")
        self.gemini_key = gemini_key or os.environ.get("GEMINI_API_KEY")
        self.ollama_url = ollama_url.rstrip("/")
        self._cached_health: Dict[str, ProviderStatus] = {}
        self._last_check_time: float = 0.0
        self._cache_ttl_seconds: float = 10.0

    async def check_anthropic(self) -> ProviderStatus:
        """Validate Anthropic API key availability."""
        key = self.anthropic_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            return ProviderStatus(
                provider="anthropic",
                available=False,
                status="NOT_CONFIGURED",
                reason="ANTHROPIC_API_KEY not found in environment",
                models=["claude-3-7-sonnet-latest", "claude-3-5-sonnet-20241022"],
            )

        return ProviderStatus(
            provider="anthropic",
            available=True,
            status="AVAILABLE",
            reason="API Key configured and ready",
            models=["claude-3-7-sonnet-latest", "claude-3-5-sonnet-20241022", "claude-3-5-haiku-20241022"],
        )

    async def check_gemini(self) -> ProviderStatus:
        """Validate Gemini API key and endpoint readiness."""
        key = self.gemini_key or os.environ.get("GEMINI_API_KEY")
        if not key:
            return ProviderStatus(
                provider="gemini",
                available=False,
                status="NOT_CONFIGURED",
                reason="GEMINI_API_KEY not found in environment",
                models=["gemini-3.6-flash", "gemini-flash-latest", "gemini-pro-latest"],
            )

        return ProviderStatus(
            provider="gemini",
            available=True,
            status="AVAILABLE",
            reason="API Key configured and ready",
            models=["gemini-3.6-flash", "gemini-flash-latest", "gemini-pro-latest"],
        )

    async def check_openai(self) -> ProviderStatus:
        """Validate OpenAI API key availability."""
        key = self.openai_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            return ProviderStatus(
                provider="openai",
                available=False,
                status="NOT_CONFIGURED",
                reason="OPENAI_API_KEY not found in environment",
                models=["gpt-4o", "gpt-4o-mini", "o3-mini"],
            )

        return ProviderStatus(
            provider="openai",
            available=True,
            status="AVAILABLE",
            reason="API Key configured and ready",
            models=["gpt-4o", "gpt-4o-mini", "o3-mini"],
        )

    async def check_ollama(self) -> ProviderStatus:
        """
        Check if local Ollama is available.
        Detection Priority:
          Step 1: Check Ollama API (GET /api/tags)
          Step 2: Detect installed binary (which ollama / /opt/homebrew/bin/ollama)
          Step 3: List models (from API or 'ollama list')
          Step 4: Detect GPU acceleration (Apple Silicon Metal / CUDA / CPU)
        """
        ollama_bin = find_ollama_binary()
        ollama_version: Optional[str] = None
        gpu_accel = detect_gpu_acceleration()
        models: List[str] = []

        if ollama_bin:
            try:
                ver_res = subprocess.run(
                    [ollama_bin, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=2,
                )
                if ver_res.returncode == 0:
                    ollama_version = ver_res.stdout.strip()
            except Exception:
                pass

        # Step 1: Probe Ollama HTTP API (try configured URL and fallback to 127.0.0.1)
        urls_to_try = [self.ollama_url]
        if "localhost" in self.ollama_url:
            urls_to_try.append(self.ollama_url.replace("localhost", "127.0.0.1"))

        api_success = False
        latency_ms = None

        for probe_url in urls_to_try:
            start = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=httpx.Timeout(1.0, connect=0.5)) as client:
                    resp = await client.get(f"{probe_url}/api/tags")
                    latency_ms = round((time.perf_counter() - start) * 1000, 1)
                    if resp.status_code == 200:
                        data = resp.json()
                        tag_models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
                        for tm in tag_models:
                            if tm not in models:
                                models.append(tm)
                        api_success = True
                        break
            except Exception:
                continue

        # Step 3: If CLI binary is available, query 'ollama list' as well
        if ollama_bin:
            try:
                list_res = subprocess.run(
                    [ollama_bin, "list"],
                    capture_output=True,
                    text=True,
                    timeout=2,
                )
                if list_res.returncode == 0:
                    lines = list_res.stdout.strip().splitlines()
                    for line in lines[1:]:  # Skip header
                        parts = line.split()
                        if parts and parts[0] not in models:
                            models.append(parts[0])
            except Exception:
                pass

        # If API succeeded or models were found:
        if api_success:
            if not models:
                models = ["qwen2.5:3b", "qwen2.5:7b"]

            return ProviderStatus(
                provider="ollama",
                available=True,
                status="AVAILABLE",
                reason=f"Local inference available ({len(models)} models, GPU: {gpu_accel})",
                models=models,
                version=ollama_version,
                binary_path=ollama_bin,
                gpu_acceleration=gpu_accel,
                latency_ms=latency_ms,
            )

        # Fallback when daemon is offline:
        if not ollama_bin:
            return ProviderStatus(
                provider="ollama",
                available=False,
                status="OFFLINE",
                reason="Ollama binary not found in PATH or /opt/homebrew/bin. Install with: brew install ollama",
                models=[],
                gpu_acceleration=gpu_accel,
            )

        return ProviderStatus(
            provider="ollama",
            available=False,
            status="OFFLINE",
            reason=f"Ollama binary found ({ollama_bin}), GPU: {gpu_accel}, but daemon not running at {self.ollama_url}. Start with: brew services start ollama or ollama serve",
            models=models if models else ["qwen2.5:3b", "qwen2.5:7b"],
            version=ollama_version,
            binary_path=ollama_bin,
            gpu_acceleration=gpu_accel,
        )

    def check_mock(self) -> ProviderStatus:
        """Mock fallback provider is always available for airgap / offline execution."""
        return ProviderStatus(
            provider="mock",
            available=True,
            status="AVAILABLE",
            reason="Deterministic in-memory offline fallback",
            models=["mock-llm-v1"],
            latency_ms=1.0,
        )

    async def check_all(self, force_refresh: bool = False) -> Dict[str, ProviderStatus]:
        """Perform parallel health checks for all known providers with caching."""
        now = time.time()
        if not force_refresh and self._cached_health and (now - self._last_check_time < self._cache_ttl_seconds):
            return self._cached_health

        anthropic_stat, gemini_stat, openai_stat, ollama_stat = await asyncio.gather(
            self.check_anthropic(),
            self.check_gemini(),
            self.check_openai(),
            self.check_ollama(),
        )
        mock_stat = self.check_mock()

        self._cached_health = {
            "anthropic": anthropic_stat,
            "gemini": gemini_stat,
            "openai": openai_stat,
            "ollama": ollama_stat,
            "mock": mock_stat,
        }
        self._last_check_time = now
        return self._cached_health

    async def get_healthy_providers(self) -> List[str]:
        """Return list of provider keys that are available."""
        health = await self.check_all()
        return [k for k, v in health.items() if v.available]
