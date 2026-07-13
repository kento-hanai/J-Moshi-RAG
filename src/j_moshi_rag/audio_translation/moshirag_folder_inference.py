"""Safe adapter for MoshiRAG's official folder inference entry point."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Sequence

from .audio_format import validate_wav


@dataclass(frozen=True)
class MoshiRAGInferenceResult:
    input_audio_path: Path
    output_audio_path: Path
    output_json_path: Path | None
    command: list[str]
    return_code: int
    elapsed_seconds: float
    stdout: str
    stderr: str
    intermediate_directory: Path | None = None


Runner = Callable[..., subprocess.CompletedProcess[str]]


class MoshiRAGFolderInference:
    """Run ``moshi.run_inference`` without modifying the third-party checkout."""

    def __init__(
        self,
        moshirag_root: Path,
        *,
        python_executable: str = "python",
        timeout_seconds: float = 600.0,
        keep_intermediate: bool = False,
        execute_real: bool = False,
        module_name: str = "moshi.run_inference",
        extra_args: Sequence[str] = (),
        environment: Mapping[str, str] | None = None,
        runner: Runner = subprocess.run,
    ):
        self.root = Path(moshirag_root).resolve()
        self.python_executable = python_executable
        self.timeout_seconds = timeout_seconds
        self.keep_intermediate = keep_intermediate
        self.execute_real = execute_real
        self.module_name = module_name
        self.extra_args = list(extra_args)
        self.environment = dict(environment or {})
        self.runner = runner

    def build_command(self, input_dir: Path, output_dir: Path) -> list[str]:
        return [
            self.python_executable,
            "-m",
            self.module_name,
            "--input-dir",
            str(input_dir),
            "--output-dir",
            str(output_dir),
            "--max-consecutive-silence-frames",
            "40",
            *self.extra_args,
        ]

    def run(self, input_audio_path: Path, output_directory: Path) -> MoshiRAGInferenceResult:
        input_audio_path = Path(input_audio_path).resolve()
        validate_wav(input_audio_path)
        output_directory = Path(output_directory).resolve()
        output_directory.mkdir(parents=True, exist_ok=True)

        if not (self.root / "moshi" / "moshi" / "run_inference.py").is_file():
            raise FileNotFoundError(
                f"MoshiRAG run_inference.py was not found under {self.root / 'moshi' / 'moshi'}"
            )

        if not self.execute_real:
            planned_input = output_directory / "_moshirag_input" / input_audio_path.name
            planned_output = output_directory / "_moshirag_output"
            return MoshiRAGInferenceResult(
                input_audio_path=planned_input,
                output_audio_path=output_directory / "moshirag_response_en.wav",
                output_json_path=output_directory / "moshirag_response_en.json",
                command=self.build_command(planned_input.parent, planned_output),
                return_code=0,
                elapsed_seconds=0.0,
                stdout="dry-run: MoshiRAG was not executed",
                stderr="",
            )

        staging = Path(tempfile.mkdtemp(prefix="moshirag-roundtrip-", dir=output_directory))
        input_dir = staging / "input"
        raw_output_dir = staging / "output"
        input_dir.mkdir()
        raw_output_dir.mkdir()
        stem = f"request-{uuid.uuid4().hex}"
        staged_input = input_dir / f"{stem}.wav"
        shutil.copy2(input_audio_path, staged_input)
        command = self.build_command(input_dir, raw_output_dir)
        env = os.environ.copy()
        env.update(self.environment)
        package_root = str(self.root / "moshi")
        env["PYTHONPATH"] = package_root + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        started = time.perf_counter()
        try:
            completed = self.runner(
                command,
                cwd=self.root,
                env=env,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                shell=False,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                f"MoshiRAG folder inference timed out after {self.timeout_seconds:.1f}s; "
                f"command={self._display_command(command)}"
            ) from exc
        elapsed = time.perf_counter() - started
        stdout = self._truncate(completed.stdout or "")
        stderr = self._truncate(completed.stderr or "")
        if completed.returncode != 0:
            raise RuntimeError(
                f"MoshiRAG folder inference failed with exit code {completed.returncode}; "
                f"command={self._display_command(command)}; stderr={stderr or '<empty>'}"
            )
        generated_wav = raw_output_dir / f"{stem}.wav"
        generated_json = raw_output_dir / f"{stem}.json"
        if not generated_wav.is_file():
            raise RuntimeError(
                f"MoshiRAG exited successfully but did not create expected WAV: {generated_wav}"
            )
        validate_wav(generated_wav)
        final_wav = output_directory / "moshirag_response_en.wav"
        final_json = output_directory / "moshirag_response_en.json"
        shutil.copy2(generated_wav, final_wav)
        json_result: Path | None = None
        if generated_json.is_file():
            shutil.copy2(generated_json, final_json)
            json_result = final_json
        result = MoshiRAGInferenceResult(
            input_audio_path=staged_input,
            output_audio_path=final_wav,
            output_json_path=json_result,
            command=command,
            return_code=completed.returncode,
            elapsed_seconds=elapsed,
            stdout=stdout,
            stderr=stderr,
            intermediate_directory=staging if self.keep_intermediate else None,
        )
        if not self.keep_intermediate:
            shutil.rmtree(staging, ignore_errors=True)
        return result

    @staticmethod
    def _truncate(value: str, limit: int = 4000) -> str:
        return value if len(value) <= limit else value[:limit] + "\n...[truncated]"

    @staticmethod
    def _display_command(command: Sequence[str]) -> str:
        return " ".join(command)

