"""Configuration loader for RAJ OS."""

import os
from pathlib import Path
from typing import Any, Dict, Optional
import yaml
from pydantic import BaseModel, Field

try:
    from dotenv import load_dotenv
    # Load .env from current directory and parent directory if present
    load_dotenv(Path.cwd() / ".env")
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass


class SystemSettings(BaseModel):
    name: str = "RAJ OS"
    version: str = "0.1.0"
    data_dir: str = "~/.raj"
    log_level: str = "INFO"

    @property
    def resolved_data_dir(self) -> Path:
        raw_path = self.data_dir
        if raw_path.startswith("~"):
            try:
                p = Path(os.path.expanduser(raw_path)).resolve()
                p.mkdir(parents=True, exist_ok=True)
                return p
            except (PermissionError, OSError):
                pass
        # Fallback to local workspace data directory
        p = (Path.cwd() / ".raj").resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p


class KernelSettings(BaseModel):
    heartbeat_interval_seconds: int = 30
    max_background_workers: int = 4
    graceful_shutdown_timeout_seconds: int = 5


class MemorySettings(BaseModel):
    sqlite_db_name: str = "raj_memory.db"
    wal_mode: bool = True
    decay_rate_lambda: float = 0.05
    vector_dimension: int = 384
    max_working_memory_items: int = 20


class RouterSettings(BaseModel):
    default_local_provider: str = "ollama"
    default_cloud_provider: str = "anthropic"
    fast_path_model: str = "gemini-3.6-flash"
    flagship_coding_model: str = "claude-3-7-sonnet-latest"
    local_fallback_model: str = "qwen2.5:7b-instruct"
    airgap_only: bool = False


class SecuritySettings(BaseModel):
    strict_pii_filtering: bool = True
    auto_rollback_enabled: bool = True
    max_rollback_journal_entries: int = 500


class VoiceSettings(BaseModel):
    stt_engine: str = "whisper.cpp"
    stt_model_size: str = "base.en"
    tts_engine: str = "say"
    tts_voice: str = "Samantha"
    sample_rate: int = 16000
    mic_device_index: Optional[int] = None
    confirmation_required_ring: int = 1


class AppConfig(BaseModel):
    system: SystemSettings = Field(default_factory=SystemSettings)
    kernel: KernelSettings = Field(default_factory=KernelSettings)
    memory: MemorySettings = Field(default_factory=MemorySettings)
    router: RouterSettings = Field(default_factory=RouterSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    voice: VoiceSettings = Field(default_factory=VoiceSettings)


def load_settings(config_path: Optional[str | Path] = None) -> AppConfig:
    """Load settings from yaml file or return defaults."""
    if config_path is None:
        # Check standard locations
        workspace_cfg = Path(__file__).parent.parent / "config" / "settings.yaml"
        user_cfg = Path(os.path.expanduser("~/.raj/settings.yaml"))
        if workspace_cfg.exists():
            config_path = workspace_cfg
        elif user_cfg.exists():
            config_path = user_cfg

    if config_path and Path(config_path).exists():
        with open(config_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
            return AppConfig(**data)

    return AppConfig()


def load_user_persona(persona_path: Optional[str | Path] = None) -> Dict[str, Any]:
    """Load user persona profile."""
    if persona_path is None:
        workspace_persona = Path(__file__).parent.parent / "config" / "user_persona.yaml"
        if workspace_persona.exists():
            persona_path = workspace_persona

    if persona_path and Path(persona_path).exists():
        with open(persona_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    return {"user": {"name": "Raj", "role": "AI Architect"}}
