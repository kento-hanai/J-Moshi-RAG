from pathlib import Path

from scripts import run_moshirag_roundtrip


FIXTURE = Path(__file__).parent / "fixtures" / "japanese_question.wav"


def test_mock_cli_hides_transcripts_by_default(tmp_path, capsys):
    output = tmp_path / "answer.wav"
    code = run_moshirag_roundtrip.main(
        [
            "--input", str(FIXTURE),
            "--output", str(output),
            "--artifacts-dir", str(tmp_path / "artifacts"),
        ]
    )
    text = capsys.readouterr().out
    assert code == 0
    assert output.is_file()
    assert "最近、不安で眠れません" not in text
    assert "That sounds difficult" not in text


def test_show_transcripts_prints_text(tmp_path, capsys):
    run_moshirag_roundtrip.main(
        [
            "--input", str(FIXTURE),
            "--output", str(tmp_path / "answer.wav"),
            "--artifacts-dir", str(tmp_path / "artifacts"),
            "--show-transcripts",
        ]
    )
    text = capsys.readouterr().out
    assert "最近、不安で眠れません" in text
    assert "That sounds difficult" in text


def test_real_dry_run_does_not_require_api_keys(capsys):
    code = run_moshirag_roundtrip.main(
        [
            "--input", str(FIXTURE),
            "--output", "artifacts/answer.wav",
            "--asr-provider", "faster-whisper",
            "--translation-provider", "llm",
            "--tts-provider", "openai-compatible",
            "--moshirag-provider", "real",
            "--dry-run",
        ]
    )
    assert code == 0
    assert "does not load models" in capsys.readouterr().out

