"""Unit tests for the Environment Awareness Subsystem."""

import pytest
from core.environment import EnvironmentScanner


@pytest.mark.asyncio
async def test_environment_scanner():
    scanner = EnvironmentScanner()
    profile = await scanner.scan()

    assert profile.hardware.os_name in ("Darwin", "Linux", "Windows")
    assert profile.hardware.cpu_count >= 1
    assert isinstance(profile.tools.python, bool)
    assert profile.tools.python is True  # Python must be available to run tests

    summary = profile.summary()
    assert "CPUs:" in summary
    assert "Ollama:" in summary
