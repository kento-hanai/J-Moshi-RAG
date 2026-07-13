import importlib.util

import pytest
from urllib.error import URLError

from j_moshi_rag.audio_translation import (
    FasterWhisperASRProvider,
    LLMTranslationProvider,
    OpenAICompatibleTTSProvider,
)
from j_moshi_rag.audio_translation import translator as translator_module
from j_moshi_rag.audio_translation import tts as tts_module


def test_faster_whisper_is_lazy():
    provider = FasterWhisperASRProvider("small", device="cuda", compute_type="float16")
    assert provider._model is None


def test_translation_provider_requires_api_key():
    with pytest.raises(ValueError, match="API key"):
        LLMTranslationProvider("https://example.invalid/v1", "", "model")


def test_real_provider_import_check_does_not_load_model():
    importlib.util.find_spec("faster_whisper")
    provider = FasterWhisperASRProvider()
    assert provider._model is None


def test_translation_error_does_not_expose_api_key(monkeypatch):
    secret = "translation-secret-value"
    provider = LLMTranslationProvider(
        "https://example.invalid/v1", secret, "model", retries=0
    )
    monkeypatch.setattr(translator_module, "urlopen", lambda *args, **kwargs: (_ for _ in ()).throw(URLError("offline")))
    with pytest.raises(RuntimeError) as exc:
        provider.translate("hello", "en", "ja")
    assert secret not in str(exc.value)


def test_tts_error_does_not_expose_api_key(monkeypatch, tmp_path):
    secret = "tts-secret-value"
    provider = OpenAICompatibleTTSProvider(
        "https://example.invalid/v1", secret, "model", retries=0
    )
    monkeypatch.setattr(tts_module, "urlopen", lambda *args, **kwargs: (_ for _ in ()).throw(URLError("offline")))
    with pytest.raises(RuntimeError) as exc:
        provider.synthesize("hello", tmp_path / "out.wav")
    assert secret not in str(exc.value)
