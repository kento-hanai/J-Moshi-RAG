from pathlib import Path

import pytest

from j_moshi_rag.audio_translation import AudioFormatError, convert_wav, inspect_wav


FIXTURE = Path(__file__).parent / "fixtures" / "japanese_question.wav"


def test_convert_wav_creates_moshirag_format(tmp_path):
    output = tmp_path / "converted.wav"
    info = convert_wav(FIXTURE, output, target_sample_rate=24000)
    assert info.sample_rate == 24000
    assert info.channels == 1
    assert info.sample_width == 2


def test_invalid_audio_is_rejected(tmp_path):
    invalid = tmp_path / "not-a-wav.wav"
    invalid.write_text("not audio", encoding="utf-8")
    with pytest.raises(AudioFormatError, match="Invalid WAV"):
        inspect_wav(invalid)
