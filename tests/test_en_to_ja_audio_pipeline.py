from pathlib import Path

from j_moshi_rag.audio_translation import (
    EnglishToJapaneseAudioPipeline,
    MockASRProvider,
    MockTTSProvider,
    MockTranslationProvider,
    inspect_wav,
)


FIXTURE = Path(__file__).parent / "fixtures" / "japanese_question.wav"


def test_response_pipeline_mock_skeleton_runs(tmp_path):
    pipeline = EnglishToJapaneseAudioPipeline(
        MockASRProvider("I feel anxious and cannot sleep."),
        MockTranslationProvider(),
        MockTTSProvider(),
    )
    result = pipeline.run(FIXTURE, tmp_path / "answer_ja.wav")
    assert result.translation.target_language == "ja"
    assert inspect_wav(result.synthesis.output_path).channels == 1
