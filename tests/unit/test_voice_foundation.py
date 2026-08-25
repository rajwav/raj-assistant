"""Unit tests for RAJ OS Phase 6.4.1 Local Voice Interface Foundation (`core/voice/`)."""

from pathlib import Path
import pytest

from core.memory.database import DatabaseManager
from core.security.permissions import PermissionRing
from core.voice import (
    MicrophoneRecorder,
    SpeechRecognizer,
    SpeechSynthesizer,
    STTEngineType,
    TranscriptionResult,
    TTSEngineType,
    TTSResult,
    VoiceCommand,
    VoiceEngine,
    VoiceEngineStatus,
)
from apps.cli.main import build_voice_argparser, main


def test_voice_models_creation():
    """Verify data model instantiations and field validations."""
    tr = TranscriptionResult(
        text="execute daily plan",
        confidence=0.98,
        duration_seconds=1.2,
        engine_used=STTEngineType.WHISPER_CPP,
    )
    assert tr.text == "execute daily plan"
    assert tr.confidence == 0.98
    assert tr.engine_used == STTEngineType.WHISPER_CPP

    tts = TTSResult(
        success=True,
        text="Plan executed successfully.",
        engine_used=TTSEngineType.MACOS_SAY,
        voice="Samantha",
    )
    assert tts.success is True
    assert tts.engine_used == TTSEngineType.MACOS_SAY

    cmd = VoiceCommand(
        raw_transcript="delete all memory",
        parsed_intent="delete all memory",
        permission_ring=PermissionRing.RING_4,
        requires_confirmation=True,
        is_destructive=True,
    )
    assert cmd.is_destructive is True
    assert cmd.permission_ring == PermissionRing.RING_4

    status = VoiceEngineStatus(
        mic_available=True,
        stt_loaded=True,
        tts_available=True,
        system_ready=True,
    )
    assert status.system_ready is True


def test_microphone_availability_and_permissions():
    """Verify MicrophoneRecorder checks hardware availability and ring 2 permission."""
    mic = MicrophoneRecorder()
    assert mic.permission_ring == PermissionRing.RING_2

    status = mic.check_availability()
    assert "available" in status
    assert status["available"] is True
    assert "driver" in status


@pytest.mark.asyncio
async def test_microphone_record_to_wav(tmp_path: Path):
    """Verify MicrophoneRecorder generates valid WAV file container."""
    mic = MicrophoneRecorder(sample_rate=16000, channels=1)
    target_wav = tmp_path / "test_rec.wav"

    out_path = await mic.record_to_wav(duration_seconds=0.1, output_path=target_wav)
    assert out_path.exists()
    assert out_path.stat().st_size > 44  # Valid WAV header size


def test_stt_engine_discovery_and_fallbacks(monkeypatch):
    """Verify STT engine correctly identifies whisper.cpp, faster-whisper, and mock fallback."""
    # 1. With mock binary
    stt_cpp = SpeechRecognizer(whisper_cpp_binary="/usr/bin/true")
    assert stt_cpp.active_engine == STTEngineType.WHISPER_CPP

    # 2. Without whisper.cpp binary -> fallback
    stt_fb = SpeechRecognizer(whisper_cpp_binary=None)
    assert stt_fb.active_engine in (STTEngineType.FASTER_WHISPER, STTEngineType.MOCK)


@pytest.mark.asyncio
async def test_stt_transcription(tmp_path: Path):
    """Verify SpeechRecognizer transcribes audio file."""
    stt = SpeechRecognizer()
    mic = MicrophoneRecorder()
    wav_file = await mic.record_to_wav(duration_seconds=0.1, output_path=tmp_path / "sample.wav")

    res: TranscriptionResult = await stt.transcribe(wav_file)
    assert res is not None
    assert isinstance(res.text, str)
    assert len(res.text) > 0


def test_tts_engine_discovery():
    """Verify SpeechSynthesizer discovers macOS say or pyttsx3."""
    tts = SpeechSynthesizer()
    info = tts.check_availability()
    assert info["available"] is True
    assert info["active_engine"] in (TTSEngineType.MACOS_SAY.value, TTSEngineType.PYTTSX3.value, TTSEngineType.MOCK.value)


@pytest.mark.asyncio
async def test_tts_synthesis():
    """Verify SpeechSynthesizer synthesizes speech text."""
    tts = SpeechSynthesizer()
    res = await tts.speak("Test speech synthesis", wait=True)
    assert res.success is True
    assert res.text == "Test speech synthesis"


def test_voice_security_permission_evaluation():
    """Verify VoiceEngine enforces Ring 1 confirmation for destructive voice commands."""
    engine = VoiceEngine()

    # 1. Normal query -> Ring 1, No Confirmation
    cmd_safe = engine.evaluate_voice_command_security("What is my morning briefing?")
    assert cmd_safe.permission_ring == PermissionRing.RING_1
    assert cmd_safe.requires_confirmation is False
    assert cmd_safe.is_destructive is False

    # 2. Destructive command -> Ring 4, Confirmation Required
    cmd_destr = engine.evaluate_voice_command_security("delete all database files and wipe memory")
    assert cmd_destr.permission_ring == PermissionRing.RING_4
    assert cmd_destr.requires_confirmation is True
    assert cmd_destr.is_destructive is True


@pytest.mark.asyncio
async def test_voice_engine_pipeline_end_to_end(tmp_path: Path, test_db: DatabaseManager):
    """Verify VoiceEngine runs full STT -> Brain -> TTS pipeline."""
    engine = VoiceEngine(db=test_db)
    mic = MicrophoneRecorder()
    wav_file = await mic.record_to_wav(duration_seconds=0.1, output_path=tmp_path / "voice_cmd.wav")

    # Process standard query
    result = await engine.process_audio(wav_file, speak_output=True)
    assert result["transcription"] is not None
    assert result["command"] is not None
    assert result["response_text"] is not None
    assert result["status"] == "COMPLETED"


@pytest.mark.asyncio
async def test_voice_engine_destructive_command_blocking(monkeypatch):
    """Verify VoiceEngine intercepts destructive commands and requests confirmation."""
    engine = VoiceEngine()

    # Mock STT to return destructive command
    class MockSTT:
        async def transcribe(self, path):
            return TranscriptionResult(
                text="rm -rf /path/to/project and delete everything",
                confidence=0.99,
                engine_used=STTEngineType.MOCK,
            )

    engine.stt = MockSTT()

    res = await engine.process_audio(Path("/tmp/fake.wav"), speak_output=False)
    assert res["status"] == "REQUIRES_CONFIRMATION"
    assert "destructive" in res["response_text"].lower()


def test_voice_engine_test_subsystems():
    """Verify test_subsystems returns diagnostic status."""
    engine = VoiceEngine()
    status = engine.test_subsystems()
    assert status.mic_available is True
    assert status.stt_loaded is True
    assert status.tts_available is True
    assert status.system_ready is True


def test_cli_voice_test_subcommand(capsys):
    """Verify `raj voice test` CLI command parser and execution."""
    parser = build_voice_argparser()
    args = parser.parse_args(["test"])
    assert args.action == "test"

    # Run main(["voice", "test"])
    main(["voice", "test"])
    captured = capsys.readouterr()
    assert "Microphone:" in captured.out
    assert "STT:" in captured.out
    assert "TTS:" in captured.out
