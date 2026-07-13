from pathlib import Path

from j_moshi_rag.audio_translation import (
    JapaneseToEnglishAudioPipeline,
    MockASRProvider,
    MockTTSProvider,
    MockTranslationProvider,
    inspect_wav,
)


FIXTURE = Path(__file__).parent / "fixtures" / "japanese_question.wav"


def test_pipeline_creates_english_moshirag_wav_and_timings(tmp_path):
    output = tmp_path / "new" / "moshirag_input_en.wav"
    pipeline = JapaneseToEnglishAudioPipeline(
        MockASRProvider(), MockTranslationProvider(), MockTTSProvider()
    )
    result = pipeline.run(FIXTURE, output)
    info = inspect_wav(output)
    assert result.transcription.text.startswith("最近")
    assert result.translation.translated_text.startswith("I have")
    assert result.synthesis.output_path == output
    assert info.sample_rate == 24000
    assert set(result.timings) == {
        "asr_seconds",
        "translation_seconds",
        "tts_seconds",
        "total_seconds",
    }
    assert all(value >= 0 for value in result.timings.values())
