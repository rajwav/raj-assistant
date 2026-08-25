"""Unit tests for Workspace Scanner and Architecture Analyzer."""

import os
from pathlib import Path
import pytest
from core.workspace import ArchitectureAnalyzer, WorkspaceProfile, WorkspaceScanner


def test_detect_python_project():
    """Verify WorkspaceScanner detects Python language, pyproject.toml, and entry points."""
    scanner = WorkspaceScanner()
    profile = scanner.scan()

    assert profile.primary_language == "Python"
    assert "Python" in profile.languages
    assert profile.total_files > 10
    assert any("main.py" in ep for ep in profile.entry_points)
    assert any("pyproject.toml" in cf for cf in profile.config_files)


def test_detect_dependencies_and_frameworks():
    """Verify WorkspaceScanner detects frameworks and databases."""
    scanner = WorkspaceScanner()
    profile = scanner.scan()

    assert "SQLite" in profile.databases or "AsyncIO" in profile.frameworks
    assert any("pip" in pm for pm in profile.package_managers)


def test_generate_architecture_summary():
    """Verify ArchitectureAnalyzer maps directory structure to layered architecture."""
    scanner = WorkspaceScanner()
    analyzer = ArchitectureAnalyzer(scanner)
    arch = analyzer.analyze()

    assert arch.project_name == "RAJ OS"
    assert len(arch.layers) >= 3
    assert any("CLI" in layer for layer in arch.layers)
    assert any("Core" in layer for layer in arch.layers)
    assert "Interface Layer" in arch.module_breakdown
    assert "Kernel & Lifecycle" in arch.module_breakdown
