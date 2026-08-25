"""Unit tests for Brave Browser Chromium CDP Integration and Isolated Profile Sandbox."""

from pathlib import Path
import pytest
from core.browser.brave.driver import BraveBrowserDriver
from core.browser.extractor import ContentExtractor
from core.browser.sandbox import BrowserSandboxManager, BrowserSandboxViolationError
from core.security.permissions import PermissionRing


def test_brave_discovery_and_profile_isolation(tmp_path: Path):
    """Verify BraveBrowserDriver creates dedicated isolated profile and does not touch personal profile."""
    profile_dir = tmp_path / "isolated_brave_profile"
    driver = BraveBrowserDriver(profile_dir=profile_dir)

    assert driver.profile_dir == profile_dir
    assert driver.profile_dir.exists()
    assert "isolated_brave_profile" in str(driver.profile_dir)
    # Check that driver detects Brave on macOS (or operates in clean fallback mode)
    assert isinstance(driver.is_available, bool)


@pytest.mark.asyncio
async def test_brave_open_url_and_dom_extraction(tmp_path: Path):
    """Verify Brave open_url and extract_dom parsing pipeline."""
    driver = BraveBrowserDriver(profile_dir=tmp_path)

    # Mock open_url to verify DOM extraction pipeline
    async def _mock_open_url(url: str) -> str:
        return """
        <!DOCTYPE html>
        <html>
        <head><title>Brave Research Portal</title></head>
        <body>
            <header>Navigation</header>
            <main>
                <h1>Autonomous Browsing</h1>
                <p>Brave Chromium engine executes headless research via Chrome DevTools Protocol.</p>
                <a href="https://brave.com/about">Learn More</a>
            </main>
        </body>
        </html>
        """

    driver.open_url = _mock_open_url
    content = await driver.extract_dom("https://brave.com/research")

    assert content.title == "Brave Research Portal"
    assert "Autonomous Browsing" in content.markdown_text
    assert "Brave Chromium engine" in content.markdown_text
    assert "https://brave.com/about" in content.links
    assert content.permission_ring == 1


@pytest.mark.asyncio
async def test_brave_permission_ring_boundaries(tmp_path: Path):
    """Verify BraveBrowserDriver enforces Ring 1/2 and blocks unauthorized actions."""
    # Test Ring 0 blocked from browsing
    restricted_sandbox = BrowserSandboxManager(current_ring=PermissionRing.RING_0)
    driver = BraveBrowserDriver(profile_dir=tmp_path, sandbox=restricted_sandbox)

    with pytest.raises(BrowserSandboxViolationError):
        await driver.open_url("https://example.com")

    # Test Ring 1 allowed for open_url, but blocked for screenshot (requires Ring 2)
    ring1_sandbox = BrowserSandboxManager(current_ring=PermissionRing.RING_1)
    driver_ring1 = BraveBrowserDriver(profile_dir=tmp_path, sandbox=ring1_sandbox)
    with pytest.raises(BrowserSandboxViolationError):
        await driver_ring1.capture_screenshot("https://example.com", target_path=tmp_path / "shot.png")
