from pathlib import Path

from j_moshi_rag.audio_translation import (
    JapaneseMoshiRAGRoundTripPipeline,
    MockASRProvider,
    MockMoshiRAGAudioProvider,
    MockTTSProvider,
    MockTranslationProvider,
    inspect_wav,
)


FIXTURE = Path(__file__).parent / "fixtures" / "japanese_question.wav"


def test_mock_roundtrip_creates_valid_japanese_wav(tmp_path):
    pipeline = JapaneseMoshiRAGRoundTripPipeline(
        MockASRProvider("最近、不安で眠れません"),
        MockASRProvider(MockMoshiRAGAudioProvider.response_text),
        MockTranslationProvider(),
        MockTTSProvider(),
        MockTTSProvider(),
        MockMoshiRAGAudioProvider(),
        artifacts_directory=tmp_path / "artifacts",
    )
    output = tmp_path / "answer_ja.wav"
    result = pipeline.run(FIXTURE, output)
    info = inspect_wav(output)
    assert result.moshirag_english_transcript == MockMoshiRAGAudioProvider.response_text
    assert result.japanese_response_text.startswith("それはつらいですね")
    assert info.sample_rate == 24000
    assert info.channels == 1
    assert info.sample_width == 2
    assert result.timings["total_seconds"] >= 0

