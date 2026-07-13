from pathlib import Path

from j_moshi_rag.audio_translation.models import AudioInput, PipelineResult


def test_audio_input_and_pipeline_models_are_dataclasses():
    audio = AudioInput(Path("input.wav"), 16000, 1, "ja", 1.0)
    assert audio.language == "ja"
    assert "transcription" in PipelineResult.__dataclass_fields__
