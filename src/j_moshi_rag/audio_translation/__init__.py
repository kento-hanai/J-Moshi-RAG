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
from .moshirag_folder_inference import MoshiRAGFolderInference, MoshiRAGInferenceResult
from .response_pipeline import EnglishToJapaneseAudioPipeline
from .roundtrip_pipeline import (
    JapaneseMoshiRAGRoundTripPipeline,
    MockMoshiRAGAudioProvider,
    RoundTripPipelineResult,
)
from .translator import LLMTranslationProvider, MockTranslationProvider, TranslationProvider
from .tts import MockTTSProvider, OpenAICompatibleTTSProvider, SystemTTSProvider, TTSProvider

__all__ = [
    "ASRProvider",
    "AudioFormatError",
    "AudioInput",
    "EnglishToJapaneseAudioPipeline",
    "FasterWhisperASRProvider",
    "JapaneseToEnglishAudioPipeline",
    "JapaneseMoshiRAGRoundTripPipeline",
    "LLMTranslationProvider",
    "MockASRProvider",
    "MockTTSProvider",
    "MockMoshiRAGAudioProvider",
    "MockTranslationProvider",
    "PipelineResult",
    "MoshiRAGFolderInference",
    "MoshiRAGInferenceResult",
    "OpenAICompatibleTTSProvider",
    "RoundTripPipelineResult",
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
