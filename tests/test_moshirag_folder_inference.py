import subprocess
from pathlib import Path

import pytest

from j_moshi_rag.audio_translation import MoshiRAGFolderInference
from j_moshi_rag.audio_translation.audio_format import silence, write_pcm16_wav


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "japanese_question.wav"


def test_folder_inference_dry_run_builds_official_command(tmp_path):
    adapter = MoshiRAGFolderInference(ROOT / "third_party" / "moshi-rag")
    result = adapter.run(FIXTURE, tmp_path)
    assert result.command[:3] == ["python", "-m", "moshi.run_inference"]
    assert "--input-dir" in result.command
    assert "--output-dir" in result.command
    assert "--max-consecutive-silence-frames" in result.command
    assert result.stdout.startswith("dry-run")


def test_folder_inference_copies_generated_wav_and_json(tmp_path):
    def fake_runner(command, **kwargs):
        output_dir = Path(command[command.index("--output-dir") + 1])
        input_dir = Path(command[command.index("--input-dir") + 1])
        stem = next(input_dir.glob("*.wav")).stem
        write_pcm16_wav(output_dir / f"{stem}.wav", silence(0.1, 24000), 24000)
        (output_dir / f"{stem}.json").write_text("{}", encoding="utf-8")
        assert kwargs["shell"] is False
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    adapter = MoshiRAGFolderInference(
        ROOT / "third_party" / "moshi-rag", execute_real=True, runner=fake_runner
    )
    result = adapter.run(FIXTURE, tmp_path)
    assert result.output_audio_path.is_file()
    assert result.output_json_path is not None and result.output_json_path.is_file()


def test_folder_inference_rejects_missing_output_wav(tmp_path):
    def fake_runner(command, **kwargs):
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    adapter = MoshiRAGFolderInference(
        ROOT / "third_party" / "moshi-rag", execute_real=True, runner=fake_runner
    )
    with pytest.raises(RuntimeError, match="did not create expected WAV"):
        adapter.run(FIXTURE, tmp_path)


def test_folder_inference_reports_timeout(tmp_path):
    def fake_runner(command, **kwargs):
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    adapter = MoshiRAGFolderInference(
        ROOT / "third_party" / "moshi-rag",
        execute_real=True,
        timeout_seconds=1,
        runner=fake_runner,
    )
    with pytest.raises(RuntimeError, match="timed out after 1.0s"):
        adapter.run(FIXTURE, tmp_path)

