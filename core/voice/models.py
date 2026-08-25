"""Data models for RAJ OS Local Voice Interface Subsystem (`core/voice/`)."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, Field
from core.security.permissions import PermissionRing


class STTEngineType(str, Enum):
    WHISPER_CPP = "whisper.cpp"
    FASTER_WHISPER = "faster-whisper"
    MOCK = "mock"


class TTSEngineType(str, Enum):
    MACOS_SAY = "say"
    PYTTSX3 = "pyttsx3"
    MOCK = "mock"


class TranscriptionResult(BaseModel):
    """Result of Speech-To-Text transcription."""

    text: str
    confidence: float = Field(default=0.95, ge=0.0, le=1.0)
    duration_seconds: float = Field(default=0.0, ge=0.0)
    engine_used: STTEngineType = STTEngineType.WHISPER_CPP
    language: str = "en"
    raw_segments: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class TTSResult(BaseModel):
    """Result of Text-To-Speech synthesis."""

    success: bool
    text: str
    engine_used: TTSEngineType = TTSEngineType.MACOS_SAY
    duration_seconds: float = Field(default=0.0, ge=0.0)
    voice: str = "Samantha"
    error: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class VoiceCommand(BaseModel):
    """Parsed voice command structure with permission evaluation."""

    id: str = Field(default_factory=lambda: f"vcmd_{uuid.uuid4().hex[:8]}")
    raw_transcript: str
    parsed_intent: str
    confidence: float = Field(default=0.95, ge=0.0, le=1.0)
    permission_ring: PermissionRing = PermissionRing.RING_1
    requires_confirmation: bool = False
    is_destructive: bool = False
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class VoiceEngineStatus(BaseModel):
    """Diagnostic health status for Voice Subsystems."""

    mic_available: bool = False
    mic_device_name: str = "Default Microphone"
    stt_engine: str = "whisper.cpp"
    stt_loaded: bool = False
    tts_engine: str = "say"
    tts_available: bool = False
    system_ready: bool = False
    message: str = ""
