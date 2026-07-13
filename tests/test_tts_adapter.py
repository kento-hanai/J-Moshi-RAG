from j_moshi_rag.audio_translation import MockTTSProvider, inspect_wav


def test_mock_tts_creates_non_empty_mono_pcm_wav(tmp_path):
    output = tmp_path / "nested" / "speech.wav"
    result = MockTTSProvider(sample_rate=24000).synthesize("hello", output)
    info = inspect_wav(output)
    assert result.output_path == output
    assert info.channels == 1
    assert info.sample_width == 2
    assert info.sample_rate == 24000
    assert info.duration_seconds > 0
