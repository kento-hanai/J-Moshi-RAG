"""Replaceable speech-synthesis adapters."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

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

    def __init__(self, sample_rate: int = 24_000, voice: str = "", rate: int | None = None):
        self.sample_rate = sample_rate
        self.voice = voice
        self.rate = rate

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
        if self.rate is not None:
            engine.setProperty("rate", self.rate)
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


class OpenAICompatibleTTSProvider:
    """OpenAI-compatible TTS API adapter requesting WAV output."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        *,
        english_voice: str = "alloy",
        japanese_voice: str = "alloy",
        speed: float = 1.0,
        sample_rate: int = 24_000,
        timeout: float = 60.0,
        retries: int = 2,
    ):
        if not api_key:
            raise ValueError("TTS API key is required")
        if not 0.25 <= speed <= 4.0:
            raise ValueError("TTS speed must be between 0.25 and 4.0")
        self.endpoint = base_url.rstrip("/") + "/audio/speech"
        self.api_key = api_key
        self.model = model
        self.english_voice = english_voice
        self.japanese_voice = japanese_voice
        self.speed = speed
        self.sample_rate = sample_rate
        self.timeout = timeout
        self.retries = max(0, retries)

    def synthesize(self, text: str, output_path: Path, language: str = "en") -> SynthesisResult:
        if not text.strip():
            raise ValueError("TTS input must not be empty")
        voice = self.japanese_voice if language == "ja" else self.english_voice
        payload = {
            "model": self.model,
            "input": text,
            "voice": voice,
            "response_format": "wav",
            "speed": self.speed,
        }
        request = Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        audio = self._post_with_retry(request)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path = output_path.with_name(output_path.stem + ".api.wav")
        raw_path.write_bytes(audio)
        try:
            convert_wav(raw_path, output_path, target_sample_rate=self.sample_rate)
        except Exception as exc:
            raise RuntimeError(
                "TTS API response was not a valid PCM WAV; configure an endpoint that supports response_format=wav"
            ) from exc
        finally:
            raw_path.unlink(missing_ok=True)
        info = inspect_wav(output_path)
        return SynthesisResult(
            text=text,
            output_path=output_path,
            sample_rate=info.sample_rate,
            duration_seconds=info.duration_seconds,
            provider="tts-openai-compatible",
        )

    def _post_with_retry(self, request: Request) -> bytes:
        for attempt in range(self.retries + 1):
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    data = response.read()
                if not data:
                    raise RuntimeError("TTS API returned an empty response")
                return data
            except HTTPError as exc:
                detail = exc.read(512).decode("utf-8", errors="replace")
                if (exc.code == 429 or exc.code >= 500) and attempt < self.retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise RuntimeError(f"TTS API HTTP {exc.code}: {detail or exc.reason}") from exc
            except (URLError, TimeoutError) as exc:
                if attempt < self.retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise RuntimeError(f"TTS API connection failed: {exc}") from exc
        raise AssertionError("unreachable")
