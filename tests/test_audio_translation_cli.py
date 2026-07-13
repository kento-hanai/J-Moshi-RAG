import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_mock_cli_demo_creates_wav(tmp_path):
    output = tmp_path / "moshirag_input_en.wav"
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "run_ja_to_en_audio_demo.py"),
            "--input",
            str(ROOT / "tests" / "fixtures" / "japanese_question.wav"),
            "--output",
            str(output),
            "--asr-provider",
            "mock",
            "--translation-provider",
            "mock",
            "--tts-provider",
            "mock",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert output.exists()
    assert "[Japanese Transcript]" in completed.stdout
    assert "[English Translation]" in completed.stdout
