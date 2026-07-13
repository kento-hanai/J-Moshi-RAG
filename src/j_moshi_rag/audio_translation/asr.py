"""Japanese/English speech-recognition adapters."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from .audio_format import validate_wav
from .models import TranscriptionResult


class ASRProvider(Protocol):
    def transcribe(self, audio_path: Path, language: str = "ja") -> TranscriptionResult: ...


class MockASRProvider:
    def __init__(self, text: str = "最近、不安で眠れません"):
        self.text = text

    def transcribe(self, audio_path: Path, language: str = "ja") -> TranscriptionResult:
        info = validate_wav(audio_path)
        return TranscriptionResult(
            text=self.text,
            language=language,
            duration_seconds=info.duration_seconds,
            provider="mock",
            confidence=1.0,
        )


class FasterWhisperASRProvider:
    """Lazy faster-whisper adapter; model loading starts on the first call only."""

    def __init__(
        self,
        model_name: str = "small",
        *,
        device: str = "cpu",
        compute_type: str = "int8",
        task: str = "transcribe",
    ):
        if task not in {"transcribe", "translate"}:
            raise ValueError("task must be 'transcribe' or 'translate'")
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type
        self.task = task
        self._model = None

    def _get_model(self):
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise RuntimeError(
                    "faster-whisper is not installed. Run `python -m pip install -e .[asr]` "
                    "before using --asr-provider faster-whisper."
                ) from exc
            self._model = WhisperModel(
                self.model_name,
                device=self.device,
                compute_type=self.compute_type,
            )
        return self._model

    def transcribe(self, audio_path: Path, language: str = "ja") -> TranscriptionResult:
        info = validate_wav(audio_path)
        try:
            segments, metadata = self._get_model().transcribe(
                str(audio_path), language=language, task=self.task, vad_filter=True, beam_size=3
            )
            text = "".join(segment.text for segment in segments).strip()
        except Exception as exc:
            raise RuntimeError(
                f"faster-whisper transcription failed (model={self.model_name}, "
                f"device={self.device}, compute_type={self.compute_type}): {exc}"
            ) from exc
        if not text:
            raise RuntimeError(f"Whisper returned no speech for {audio_path}")
        probability = getattr(metadata, "language_probability", None)
        return TranscriptionResult(
            text=text,
            language="en" if self.task == "translate" else language,
            duration_seconds=info.duration_seconds,
            provider="faster-whisper",
            confidence=float(probability) if probability is not None else None,
        )
