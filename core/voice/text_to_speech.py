"""Local Text-To-Speech Synthesis Engine for RAJ OS (`core/voice/text_to_speech.py`).

Supports:
- macOS: system `say` command with custom voice profiles
- Fallback: pyttsx3 offline synthesizer
- Mock / Simulated fallback for test and CI environments
"""

import asyncio
import logging
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, Optional

from core.voice.models import TTSEngineType, TTSResult

logger = logging.getLogger("raj.voice.tts")


class SpeechSynthesizer:
    """Local Text-to-Speech synthesizer utilizing macOS native speech and pyttsx3."""

    def __init__(
        self,
        preferred_engine: TTSEngineType = TTSEngineType.MACOS_SAY,
        voice: str = "Samantha",
        rate: int = 190,
    ):
        self.preferred_engine = preferred_engine
        self.voice = voice
        self.rate = rate
        self.active_engine = self._determine_active_engine()

    def _determine_active_engine(self) -> TTSEngineType:
        """Determine the most reliable local TTS engine for the current host OS."""
        if sys.platform == "darwin" and shutil.which("say"):
            return TTSEngineType.MACOS_SAY

        try:
            import pyttsx3
            return TTSEngineType.PYTTSX3
        except ImportError:
            pass

        return TTSEngineType.MOCK

    def check_availability(self) -> Dict[str, Any]:
        """Check TTS subsystem availability and voice drivers."""
        return {
            "active_engine": self.active_engine.value,
            "macos_say_available": sys.platform == "darwin" and shutil.which("say") is not None,
            "pyttsx3_available": self._check_pyttsx3_import(),
            "voice": self.voice,
            "available": True,
        }

    def _check_pyttsx3_import(self) -> bool:
        try:
            import pyttsx3
            return True
        except ImportError:
            return False

    async def speak(self, text: str, wait: bool = True) -> TTSResult:
        """Synthesize text into audible speech locally."""
        if not text or not text.strip():
            return TTSResult(
                success=True,
                text="",
                engine_used=self.active_engine,
                duration_seconds=0.0,
                voice=self.voice,
            )

        clean_text = text.strip()
        start_time = time.time()

        # 1. macOS native `say` command
        if self.active_engine == TTSEngineType.MACOS_SAY and shutil.which("say"):
            try:
                cmd = ["say", "-v", self.voice, "-r", str(self.rate), clean_text]
                if wait:
                    proc = await asyncio.create_subprocess_exec(
                        *cmd,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                    )
                    await proc.communicate()
                else:
                    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                dur = time.time() - start_time
                return TTSResult(
                    success=True,
                    text=clean_text,
                    engine_used=TTSEngineType.MACOS_SAY,
                    duration_seconds=round(dur, 3),
                    voice=self.voice,
                )
            except Exception as e:
                logger.warning(f"macOS say error: {e}. Falling back...")

        # 2. pyttsx3 offline synthesis
        if self.active_engine in (TTSEngineType.MACOS_SAY, TTSEngineType.PYTTSX3) and self._check_pyttsx3_import():
            try:
                import pyttsx3
                loop = asyncio.get_running_loop()

                def _run_pyttsx3():
                    engine = pyttsx3.init()
                    engine.setProperty("rate", self.rate)
                    engine.say(clean_text)
                    engine.runAndWait()

                if wait:
                    await loop.run_in_executor(None, _run_pyttsx3)
                else:
                    loop.run_in_executor(None, _run_pyttsx3)

                dur = time.time() - start_time
                return TTSResult(
                    success=True,
                    text=clean_text,
                    engine_used=TTSEngineType.PYTTSX3,
                    duration_seconds=round(dur, 3),
                    voice=self.voice,
                )
            except Exception as e:
                logger.warning(f"pyttsx3 error: {e}. Falling back to mock TTS...")

        # 3. Mock fallback
        dur = time.time() - start_time
        return TTSResult(
            success=True,
            text=clean_text,
            engine_used=TTSEngineType.MOCK,
            duration_seconds=round(dur, 3),
            voice="Mock Voice",
        )
