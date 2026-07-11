import asyncio

import numpy as np

from j_moshi_rag.translated_moshirag import (
    TranslatedMoshiRAGPipeline,
    decode_wav,
    encode_wav,
    resample_audio,
)


class MockASR:
    def transcribe(self, pcm, sample_rate):
        assert sample_rate == 16_000
        return "今日は天気について教えて"


class MockTranslator:
    def __init__(self):
        self.calls = []

    def translate(self, text, source_language, target_language):
        self.calls.append((text, source_language, target_language))
        if target_language == "English":
            return "Tell me about today's weather."
        return "今日は晴れです。"


class MockTTS:
    def __init__(self, value):
        self.value = value
        self.calls = []

    def synthesize(self, text):
        self.calls.append(text)
        return np.full(800, self.value, dtype=np.float32), 16_000


class MockMoshi:
    def __init__(self):
        self.calls = []

    async def ask(self, pcm, sample_rate):
        self.calls.append((pcm.copy(), sample_rate))
        return "It is sunny today."

    async def close(self):
        return None


def test_wav_round_trip_and_resample():
    source = np.linspace(-0.5, 0.5, 160, dtype=np.float32)

    decoded, rate = decode_wav(encode_wav(source, 16_000))
    resampled = resample_audio(decoded, rate, 24_000)

    assert rate == 16_000
    assert decoded.shape == source.shape
    assert resampled.shape == (240,)


def test_translated_pipeline_runs_all_stages_without_external_services():
    translator = MockTranslator()
    english_tts = MockTTS(0.1)
    japanese_tts = MockTTS(0.2)
    moshi = MockMoshi()
    pipeline = TranslatedMoshiRAGPipeline(
        MockASR(), translator, english_tts, japanese_tts, moshi
    )
    input_wav = encode_wav(np.zeros(1600, dtype=np.float32), 16_000)

    result = asyncio.run(pipeline.run_turn(input_wav))

    assert result.japanese_transcript == "今日は天気について教えて"
    assert result.english_query == "Tell me about today's weather."
    assert result.english_response == "It is sunny today."
    assert result.japanese_response == "今日は晴れです。"
    assert english_tts.calls == ["Tell me about today's weather."]
    assert japanese_tts.calls == ["今日は晴れです。"]
    assert moshi.calls[0][1] == 16_000
    assert decode_wav(result.japanese_audio_wav)[1] == 16_000


def test_turn_metadata_excludes_binary_audio():
    pipeline = TranslatedMoshiRAGPipeline(
        MockASR(), MockTranslator(), MockTTS(0.1), MockTTS(0.2), MockMoshi()
    )
    result = asyncio.run(
        pipeline.run_turn(encode_wav(np.zeros(160, dtype=np.float32), 16_000))
    )

    assert "japanese_audio_wav" not in result.metadata()
    assert result.metadata()["english_response"] == "It is sunny today."
