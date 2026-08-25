"""Local Voice Interaction Engine for RAJ OS (`core/voice/voice_engine.py`).

Coordinates:
Microphone Audio -> Speech-To-Text (STT) -> Cognitive Orchestrator (Brain) -> Response -> Text-To-Speech (TTS)
With strict Permission Ring security verification.
"""

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.memory.database import DatabaseManager
from core.orchestrator.orchestrator import CognitiveOrchestrator
from core.security.permissions import PermissionRing
from core.voice.microphone import MicrophoneRecorder
from core.voice.models import (
    TranscriptionResult,
    TTSResult,
    VoiceCommand,
    VoiceEngineStatus,
)
from core.voice.speech_to_text import SpeechRecognizer
from core.voice.text_to_speech import SpeechSynthesizer

logger = logging.getLogger("raj.voice.engine")

DESTRUCTIVE_KEYWORDS = [
    "delete", "rm ", "drop ", "destroy", "wipe", "format", "truncate", "kill", "purge", "overwrite"
]


class VoiceEngine:
    """End-to-End Sovereign Local Voice Interface Engine."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        orchestrator: Optional[CognitiveOrchestrator] = None,
        stt: Optional[SpeechRecognizer] = None,
        tts: Optional[SpeechSynthesizer] = None,
        recorder: Optional[MicrophoneRecorder] = None,
    ):
        self.db = db
        self.orchestrator = orchestrator
        self.recorder = recorder or MicrophoneRecorder()
        self.stt = stt or SpeechRecognizer(recorder=self.recorder)
        self.tts = tts or SpeechSynthesizer()

    def evaluate_voice_command_security(self, text: str) -> VoiceCommand:
        """Evaluate a transcribed command against Permission Ring policy."""
        lowered = text.lower()
        is_destructive = any(k in lowered for k in DESTRUCTIVE_KEYWORDS)

        # Destructive actions require Ring 4 / explicit block or confirmation
        if is_destructive:
            ring = PermissionRing.RING_4
            requires_conf = True
        elif any(verb in lowered for verb in ["create", "write", "update", "modify", "plan"]):
            ring = PermissionRing.RING_2
            requires_conf = False
        else:
            ring = PermissionRing.RING_1
            requires_conf = False

        return VoiceCommand(
            raw_transcript=text,
            parsed_intent=text.strip(),
            confidence=0.95,
            permission_ring=ring,
            requires_confirmation=requires_conf,
            is_destructive=is_destructive,
        )

    async def process_audio(
        self,
        audio_path: str | Path,
        speak_output: bool = True,
    ) -> Dict[str, Any]:
        """Process an audio recording through the full STT -> Brain -> TTS pipeline."""
        # 1. Transcribe speech
        transcription: TranscriptionResult = await self.stt.transcribe(audio_path)
        transcript = transcription.text.strip()

        if not transcript:
            return {
                "transcription": transcription,
                "command": None,
                "response_text": "I didn't hear any speech.",
                "tts_result": None,
            }

        # 2. Security Evaluation
        cmd: VoiceCommand = self.evaluate_voice_command_security(transcript)

        # 3. If destructive or requires confirmation, ask for confirmation before executing
        if cmd.is_destructive:
            response_text = f"Warning: The command '{transcript}' contains destructive operations and requires explicit user confirmation."
            tts_res = await self.tts.speak(response_text) if speak_output else None
            return {
                "transcription": transcription,
                "command": cmd,
                "response_text": response_text,
                "tts_result": tts_res,
                "status": "REQUIRES_CONFIRMATION",
            }

        # 4. Route into RAJ OS Brain / Orchestrator if present
        response_text = ""
        orchestrator_result = None
        if self.orchestrator:
            try:
                res = await self.orchestrator.orchestrate(transcript)
                orchestrator_result = res
                response_text = res.message if hasattr(res, "message") and res.message else f"Executed: {transcript}"
            except Exception as e:
                logger.error(f"Orchestrator voice processing error: {e}")
                response_text = f"Processing error: {e}"
        else:
            response_text = f"Acknowledged: {transcript}"

        # 5. Synthesize speech response
        tts_res: Optional[TTSResult] = None
        if speak_output and response_text:
            tts_res = await self.tts.speak(response_text)

        return {
            "transcription": transcription,
            "command": cmd,
            "response_text": response_text,
            "orchestrator_result": orchestrator_result,
            "tts_result": tts_res,
            "status": "COMPLETED",
        }

    async def listen_and_process(
        self,
        duration_seconds: float = 3.0,
        speak_output: bool = True,
    ) -> Dict[str, Any]:
        """Record live from microphone and process through the voice pipeline."""
        audio_file = await self.recorder.record_to_wav(duration_seconds=duration_seconds)
        try:
            return await self.process_audio(audio_file, speak_output=speak_output)
        finally:
            if audio_file.exists():
                try:
                    os.remove(audio_file)
                except Exception:
                    pass

    async def speak(self, text: str, wait: bool = True) -> TTSResult:
        """Direct text-to-speech output."""
        return await self.tts.speak(text, wait=wait)

    def test_subsystems(self) -> VoiceEngineStatus:
        """Run complete diagnostic inspection of Mic, STT, and TTS subsystems."""
        mic_info = self.recorder.check_availability()
        stt_info = self.stt.check_engine_status()
        tts_info = self.tts.check_availability()

        mic_ok = mic_info.get("available", False)
        stt_ok = stt_info.get("loaded", False)
        tts_ok = tts_info.get("available", False)

        ready = mic_ok and stt_ok and tts_ok
        return VoiceEngineStatus(
            mic_available=mic_ok,
            mic_device_name=mic_info.get("device_name", "Microphone"),
            stt_engine=stt_info.get("active_engine", "whisper.cpp"),
            stt_loaded=stt_ok,
            tts_engine=tts_info.get("active_engine", "say"),
            tts_available=tts_ok,
            system_ready=ready,
            message="All local voice subsystems verified and ready." if ready else "Some voice components degraded.",
        )
