"""File-based audio translation adapters for MoshiRAG experiments."""

from .asr import ASRProvider, FasterWhisperASRProvider, MockASRProvider
from .audio_format import AudioFormatError, convert_wav, inspect_wav, validate_wav
from .models import (
    AudioInput,
    PipelineResult,
    SynthesisResult,
    TranscriptionResult,
    TranslationResult,
)
from .pipeline import JapaneseToEnglishAudioPipeline
from .response_pipeline import EnglishToJapaneseAudioPipeline
from .translator import LLMTranslationProvider, MockTranslationProvider, TranslationProvider
from .tts import MockTTSProvider, SystemTTSProvider, TTSProvider

__all__ = [
    "ASRProvider",
    "AudioFormatError",
    "AudioInput",
    "EnglishToJapaneseAudioPipeline",
    "FasterWhisperASRProvider",
    "JapaneseToEnglishAudioPipeline",
    "LLMTranslationProvider",
    "MockASRProvider",
    "MockTTSProvider",
    "MockTranslationProvider",
    "PipelineResult",
    "SynthesisResult",
    "SystemTTSProvider",
    "TTSProvider",
    "TranscriptionResult",
    "TranslationProvider",
    "TranslationResult",
    "convert_wav",
    "inspect_wav",
    "validate_wav",
]
