from pathlib import Path

from j_moshi_rag.audio_translation import MockASRProvider


FIXTURE = Path(__file__).parent / "fixtures" / "japanese_question.wav"


def test_mock_asr_returns_japanese_without_loading_a_model():
    result = MockASRProvider().transcribe(FIXTURE)
    assert result.text == "最近、不安で眠れません"
    assert result.language == "ja"
    assert result.provider == "mock"
