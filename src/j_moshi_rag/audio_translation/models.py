"""Shared result models for the file-based translation pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class AudioInput:
    path: Path
    sample_rate: int
    channels: int
    language: str
    duration_seconds: float


@dataclass(frozen=True)
class TranscriptionResult:
    text: str
    language: str
    duration_seconds: float
    provider: str
    confidence: float | None = None


@dataclass(frozen=True)
class TranslationResult:
    source_text: str
    translated_text: str
    source_language: str
    target_language: str
    provider: str


@dataclass(frozen=True)
class SynthesisResult:
    text: str
    output_path: Path
    sample_rate: int
    duration_seconds: float
    provider: str


@dataclass(frozen=True)
class PipelineResult:
    input_audio: AudioInput
    transcription: TranscriptionResult
    translation: TranslationResult
    synthesis: SynthesisResult
    timings: dict[str, float] = field(default_factory=dict)
