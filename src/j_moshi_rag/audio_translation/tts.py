"""Replaceable speech-synthesis adapters."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from .audio_format import convert_wav, inspect_wav, silence, write_pcm16_wav
from .models import SynthesisResult


class TTSProvider(Protocol):
    def synthesize(
        self, text: str, output_path: Path, language: str = "en"
    ) -> SynthesisResult: ...


class MockTTSProvider:
    def __init__(self, sample_rate: int = 24_000, duration_seconds: float = 0.5):
        self.sample_rate = sample_rate
        self.duration_seconds = duration_seconds

    def synthesize(self, text: str, output_path: Path, language: str = "en") -> SynthesisResult:
        if not text.strip():
            raise ValueError("TTS input must not be empty")
        info = write_pcm16_wav(
            output_path,
            silence(self.duration_seconds, self.sample_rate),
            self.sample_rate,
        )
        return SynthesisResult(
            text=text,
            output_path=Path(output_path),
            sample_rate=info.sample_rate,
            duration_seconds=info.duration_seconds,
            provider="mock",
        )


class SystemTTSProvider:
    """Optional pyttsx3 provider, normalized to the MoshiRAG input format."""

    def __init__(self, sample_rate: int = 24_000, voice: str = ""):
        self.sample_rate = sample_rate
        self.voice = voice

    def synthesize(self, text: str, output_path: Path, language: str = "en") -> SynthesisResult:
        if not text.strip():
            raise ValueError("TTS input must not be empty")
        try:
            import pyttsx3
        except ImportError as exc:
            raise RuntimeError(
                "pyttsx3 is not installed. Install it explicitly before using --tts-provider system."
            ) from exc
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = output_path.with_name(output_path.stem + ".system.wav")
        engine = pyttsx3.init()
        if self.voice:
            engine.setProperty("voice", self.voice)
        engine.save_to_file(text, str(temporary))
        engine.runAndWait()
        if not temporary.exists():
            raise RuntimeError("System TTS did not create a WAV file")
        convert_wav(temporary, output_path, target_sample_rate=self.sample_rate)
        temporary.unlink(missing_ok=True)
        info = inspect_wav(output_path)
        return SynthesisResult(
            text=text,
            output_path=output_path,
            sample_rate=info.sample_rate,
            duration_seconds=info.duration_seconds,
            provider="system-pyttsx3",
        )
