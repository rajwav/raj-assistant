"""Unit tests for Git Intelligence Subsystem."""

from pathlib import Path
import pytest
from core.workspace import GitAnalyzer, GitStatusInfo


def test_git_status_detection_and_safety(monkeypatch):
    """Test git status parsing and mock branch detection."""
    analyzer = GitAnalyzer()

    # If in a non-git directory or git disabled, gracefully returns is_git_repo=False
    info = analyzer.analyze()
    assert isinstance(info, GitStatusInfo)

    # Test with mocked subprocess execution
    def mock_subprocess_run(cmd, *args, **kwargs):
        class MockResult:
            returncode = 0
            if "rev-parse" in cmd:
                stdout = "true\n"
            elif "branch" in cmd:
                stdout = "main\n"
            elif "log" in cmd:
                stdout = "a1b2c3d4e5|feat: workspace intelligence|Raj\n"
            elif "status" in cmd:
                stdout = " M core/workspace/scanner.py\n?? tests/unit/test_git.py\n"
            else:
                stdout = ""
        return MockResult()

    import subprocess
    monkeypatch.setattr(subprocess, "run", mock_subprocess_run)
    monkeypatch.setattr(Path, "exists", lambda self: True)

    mocked_info = analyzer.analyze()
    assert mocked_info.is_git_repo is True
    assert mocked_info.branch == "main"
    assert mocked_info.latest_commit_hash == "a1b2c3d4e5"
    assert mocked_info.latest_commit_message == "feat: workspace intelligence"
    assert mocked_info.latest_commit_author == "Raj"
    assert "core/workspace/scanner.py" in mocked_info.modified_files
    assert "tests/unit/test_git.py" in mocked_info.untracked_files
    assert mocked_info.has_uncommitted_changes is True
