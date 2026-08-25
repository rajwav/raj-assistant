"""Pytest configuration and fixtures for RAJ OS."""

import os
from pathlib import Path
import pytest
from core.config import AppConfig, SystemSettings, MemorySettings
from core.memory.database import DatabaseManager


@pytest.fixture
def temp_data_dir(tmp_path: Path) -> Path:
    data_dir = tmp_path / ".raj"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


@pytest.fixture
def test_config(temp_data_dir: Path) -> AppConfig:
    return AppConfig(
        system=SystemSettings(data_dir=str(temp_data_dir)),
        memory=MemorySettings(sqlite_db_name="test_memory.db"),
    )


@pytest.fixture
async def test_db(temp_data_dir: Path):
    db_path = temp_data_dir / "test_memory.db"
    db_manager = DatabaseManager(db_path)
    await db_manager.initialize()
    yield db_manager
    await db_manager.close()
